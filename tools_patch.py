import pathlib
swift = r'''import Foundation
import AltSign
import Minimuxer
import ZIPFoundation

enum EngineError: LocalizedError {
    case message(String)
    var errorDescription: String? {
        switch self { case .message(let text): return text }
    }
}

final class AltSignMinimuxerEngine: SigningEngine {
    static let shared = AltSignMinimuxerEngine()
    private init() {}

    private var documents: URL {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    }

    func minimuxerReady() async -> Bool {
        do {
            try await ensureMinimuxer()
            return true
        } catch {
            return false
        }
    }

    func refresh(app: InstalledApp, appleID: String, password: String) async throws -> Date {
        let ipa = documents.appendingPathComponent("IPAs").appendingPathComponent(app.ipaFileName)
        guard FileManager.default.fileExists(atPath: ipa.path) else {
            throw EngineError.message("ملف IPA الأصلي غير موجود على الجهاز، أعد استيراده أولاً.")
        }
        return try await signAndInstall(app: app, ipaURL: ipa, appleID: appleID, password: password)
    }

    func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date {
        try await ensureMinimuxer()
        let udid = try await Minimuxer.shared.core.fetchUDID()
        let session = try await authenticate(appleID: appleID, password: password)
        let team = try await fetchTeam(session: session)
        try await ensureDevice(udid: udid, team: team, session: session)
        let certificate = try await ensureCertificate(team: team, session: session)

        let work = FileManager.default.temporaryDirectory.appendingPathComponent("ZenithSign-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: work, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: work) }

        let appURL = try unzipIPA(ipaURL, to: work)
        guard let application = ALTApplication(fileURL: appURL) else {
            throw EngineError.message("تعذر قراءة التطبيق داخل ملف IPA.")
        }
        let bundleID = application.bundleIdentifier
        let appID = try await ensureAppID(name: application.name, bundleID: bundleID, team: team, session: session)
        var profiles = [try await fetchProfile(appID: appID, team: team, session: session)]
        for ext in application.appExtensions {
            let extID = try await ensureAppID(name: ext.name, bundleID: ext.bundleIdentifier, team: team, session: session)
            profiles.append(try await fetchProfile(appID: extID, team: team, session: session))
        }

        let signer = ALTSigner(team: team, certificate: certificate)
        try await sign(signer: signer, appURL: appURL, profiles: profiles)

        let signedIPA = work.appendingPathComponent("signed.ipa")
        try zipApp(appURL, to: signedIPA)
        let bytes = try Data(contentsOf: signedIPA)
        try await Minimuxer.shared.core.sendIpaAfc(bundleId: bundleID, ipaBytes: bytes)
        try await Minimuxer.shared.core.installIpa(bundleId: bundleID)
        return profiles.map(\.expirationDate).min() ?? Date().addingTimeInterval(7 * 24 * 3600)
    }

    // MARK: - Minimuxer

    private func ensureMinimuxer() async throws {
        if case .success(true) = await Minimuxer.shared.core.isReady() { return }
        let candidates = ["pairing.plist", "pairing.mobiledevicepairing"]
        guard let pairing = candidates.map({ documents.appendingPathComponent($0) }).first(where: { FileManager.default.fileExists(atPath: $0.path) }) else {
            throw EngineError.message("ملف الاقتران غير موجود. استورده من الإعدادات وفعّل LocalDevVPN.")
        }
        let mount = documents.appendingPathComponent("DeveloperDiskImage")
        try FileManager.default.createDirectory(at: mount, withIntermediateDirectories: true)
        try await Minimuxer.shared.core.start(pairingFile: pairing.path, mountPath: mount.path)
        if case .success(true) = await Minimuxer.shared.core.isReady() { return }
        throw EngineError.message("تعذر الاتصال بالجهاز عبر LocalDevVPN. تأكد من تفعيله ثم حاول مجدداً.")
    }

    // MARK: - Apple account (local only; password never leaves the device except to Apple)

    private func authenticate(appleID: String, password: String) async throws -> ALTAppleAPISession {
        let anisette = try await fetchAnisette()
        return try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.authenticate(appleID: appleID, password: password, anisetteData: anisette, xcodeVersion: "16.2", verificationHandler: { completion in
                // The UI collects the password only; a 2FA code can be appended
                // to the password by the user if Apple requests one.
                completion(nil)
            }, completionHandler: { _, session, error in
                if let session { continuation.resume(returning: session) }
                else { continuation.resume(throwing: error ?? EngineError.message("فشل تسجيل الدخول إلى Apple ID.")) }
            })
        }
    }

    private func fetchAnisette() async throws -> ALTAnisetteData {
        // Anisette data only; the Apple ID password is never sent to this server.
        let url = URL(string: "https://ani.sidestore.io/")!
        let (data, _) = try await URLSession.shared.data(from: url)
        guard let json = try JSONSerialization.jsonObject(with: data) as? [String: String],
              let machineID = json["X-Apple-I-MD-M"],
              let oneTimePassword = json["X-Apple-I-MD"],
              let routingInfo = json["X-Apple-I-MD-RINFO"],
              let deviceUniqueIdentifier = json["X-Mme-Device-Id"],
              let deviceSerialNumber = json["X-Apple-I-SRL-NO"] else {
            throw EngineError.message("تعذر الحصول على بيانات Anisette اللازمة لتسجيل الدخول.")
        }
        let formatter = ISO8601DateFormatter()
        let date = json["X-Apple-I-Client-Time"].flatMap { formatter.date(from: $0) } ?? Date()
        return ALTAnisetteData(machineID: machineID, oneTimePassword: oneTimePassword, localUserID: "", routingInfo: UInt64(routingInfo) ?? 0, deviceUniqueIdentifier: deviceUniqueIdentifier, deviceSerialNumber: deviceSerialNumber, deviceDescription: json["X-Mme-Client-Info"] ?? "<MacBookPro18,3> <macOS;15.2;24C101> <com.apple.AOSKit/282 (com.apple.dt.Xcode/16.2)>", date: date, locale: Locale(identifier: json["X-Apple-Locale"] ?? "en_US"), timeZone: TimeZone(identifier: json["X-Apple-I-TimeZone"] ?? "UTC") ?? .current)
    }

    // MARK: - AltSign operations (exact develop-branch signatures)

    private func fetchTeam(session: ALTAppleAPISession) async throws -> ALTTeam {
        let teams: [ALTTeam] = try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.fetchTeams(for: session) { teams, error in
                if let teams { continuation.resume(returning: teams) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر جلب فريق Apple ID.")) }
            }
        }
        guard let team = teams.first(where: { $0.type == .individual }) ?? teams.first else {
            throw EngineError.message("لا يوجد فريق تطوير مرتبط بهذا الحساب.")
        }
        return team
    }

    private func ensureDevice(udid: String, team: ALTTeam, session: ALTAppleAPISession) async throws {
        let devices: [ALTDevice] = try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.fetchDevices(for: team, session: session) { devices, error in
                if let devices { continuation.resume(returning: devices) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر جلب الأجهزة المسجلة.")) }
            }
        }
        if devices.contains(where: { $0.identifier == udid }) { return }
        let _: ALTDevice = try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.registerDevice(name: "iPhone", identifier: udid, type: .iphone, team: team, session: session) { device, error in
                if let device { continuation.resume(returning: device) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر تسجيل هذا الجهاز.")) }
            }
        }
    }

    private func ensureCertificate(team: ALTTeam, session: ALTAppleAPISession) async throws -> ALTCertificate {
        let defaults = UserDefaults.standard
        let existing: [ALTX509Certificate] = try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.fetchCertificates(for: team, session: session) { certificates, error in
                if let certificates { continuation.resume(returning: certificates) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر جلب الشهادات.")) }
            }
        }
        if let serial = defaults.string(forKey: "zenith.certificate.serial"),
           let keyData = defaults.data(forKey: "zenith.certificate.privateKey"),
           let match = existing.first(where: { $0.serialNumber == serial }) {
            return ALTCertificate(x509: match, privateKey: keyData)
        }
        let certificate: ALTCertificate = try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.addCertificate(machineName: "Zenith Signer", to: team, session: session) { certificate, error in
                if let certificate { continuation.resume(returning: certificate) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر إنشاء شهادة توقيع.")) }
            }
        }
        defaults.set(certificate.serialNumber, forKey: "zenith.certificate.serial")
        defaults.set(certificate.privateKey, forKey: "zenith.certificate.privateKey")
        return certificate
    }

    private func ensureAppID(name: String, bundleID: String, team: ALTTeam, session: ALTAppleAPISession) async throws -> ALTAppID {
        let existing: [ALTAppID] = try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.fetchAppIDs(for: team, session: session) { appIDs, error in
                if let appIDs { continuation.resume(returning: appIDs) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر جلب معرفات التطبيقات.")) }
            }
        }
        if let match = existing.first(where: { $0.bundleIdentifier == bundleID }) { return match }
        let safeName = name.filter { $0.isLetter || $0.isNumber || $0 == " " }
        return try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.addAppID(withName: safeName.isEmpty ? "Zenith App" : safeName, bundleIdentifier: bundleID, team: team, session: session) { appID, error in
                if let appID { continuation.resume(returning: appID) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر إنشاء معرف التطبيق.")) }
            }
        }
    }

    private func fetchProfile(appID: ALTAppID, team: ALTTeam, session: ALTAppleAPISession) async throws -> ALTProvisioningProfile {
        try await withCheckedThrowingContinuation { continuation in
            ALTAppleAPI.shared.fetchProvisioningProfile(for: appID, team: team, session: session) { profile, error in
                if let profile { continuation.resume(returning: profile) }
                else { continuation.resume(throwing: error ?? EngineError.message("تعذر جلب ملف التوفير.")) }
            }
        }
    }

    private func sign(signer: ALTSigner, appURL: URL, profiles: [ALTProvisioningProfile]) async throws {
        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            _ = signer.signApp(at: appURL, provisioningProfiles: profiles, completionHandler: { success, error in
                if success { continuation.resume() }
                else { continuation.resume(throwing: error ?? EngineError.message("فشل توقيع التطبيق.")) }
            })
        }
    }

    // MARK: - IPA archive handling

    private func unzipIPA(_ ipaURL: URL, to work: URL) throws -> URL {
        guard let archive = Archive(url: ipaURL, accessMode: .read) else {
            throw EngineError.message("ملف IPA غير صالح.")
        }
        for entry in archive {
            let destination = work.appendingPathComponent(entry.path)
            if entry.type == .directory {
                try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
            } else {
                try FileManager.default.createDirectory(at: destination.deletingLastPathComponent(), withIntermediateDirectories: true)
                _ = try archive.extract(entry, to: destination)
            }
        }
        let payload = work.appendingPathComponent("Payload")
        let contents = try FileManager.default.contentsOfDirectory(at: payload, includingPropertiesForKeys: nil)
        guard let app = contents.first(where: { $0.pathExtension == "app" }) else {
            throw EngineError.message("لا يوجد تطبيق داخل مجلد Payload في ملف IPA.")
        }
        return app
    }

    private func zipApp(_ appURL: URL, to ipaURL: URL) throws {
        guard let archive = Archive(url: ipaURL, accessMode: .create) else {
            throw EngineError.message("تعذر إنشاء ملف IPA الموقّع.")
        }
        let base = appURL.deletingLastPathComponent()
        let enumerator = FileManager.default.enumerator(at: appURL, includingPropertiesForKeys: [.isDirectoryKey])
        while let file = enumerator?.nextObject() as? URL {
            let isDirectory = (try? file.resourceValues(forKeys: [.isDirectoryKey]).isDirectory) ?? false
            if isDirectory { continue }
            let relative = "Payload/" + String(file.path.dropFirst(base.path.count + 1))
            try archive.addEntry(with: relative, fileURL: file)
        }
    }
}
'''
path = pathlib.Path("ZenithSigner/Engine.swift")
old = path.read_text()
assert "AltSignMinimuxerEngine" in old, "unexpected Engine.swift"
path.write_text(swift)
text = path.read_text()
for needle in ["addCertificate(machineName:", "to: team", "addAppID(withName:", "fetchCertificates(for: team", "[ALTX509Certificate]", "signApp(at: appURL, provisioningProfiles: profiles, completionHandler:", "Minimuxer.shared.core.start(pairingFile:", "sendIpaAfc(bundleId:", "installIpa(bundleId:"]:
    assert needle in text, needle
for bad in ["verificationCode", "RealPlaceholderSigningEngine", "SideStore", "AltStore"]:
    assert bad not in text, bad
print("Engine.swift rewritten:", len(text.splitlines()), "lines")
