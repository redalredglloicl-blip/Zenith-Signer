import Foundation
import Network
import Security
import UserNotifications
import Compression

// MARK: - Errors

enum ZenithError: LocalizedError {
    case backendNotIntegrated
    case loopbackUnavailable
    case pairingMissing
    case accountMissing
    case noSlots
    case invalidIPA

    var errorDescription: String? {
        switch self {
        case .backendNotIntegrated:
            return "محرك التوقيع الفعلي (مصادقة Apple Developer + توقيع Mach-O + التثبيت عبر loopback) لم يُدمج بعد في هذا البناء. الواجهة ومنطق الخانات والاقتران وفحص LocalDevVPN جاهزة، لكن التوقيع لن يكتمل حتى يُدمج المحرك المرخّص."
        case .loopbackUnavailable:
            return "تعذّر الوصول إلى LocalDevVPN على 10.7.0.1:62078. فعّل LocalDevVPN ثم حاول مجدداً."
        case .pairingMissing:
            return "ملف الاقتران (pairing file) غير مستورد بعد. استورده من تبويب الحساب بعد تفعيل وضع المطوّر."
        case .accountMissing:
            return "أدخل حساب Apple الخاص بك على هذا الجهاز فقط من تبويب الحساب. لا تشارك كلمة المرور في أي محادثة."
        case .noSlots:
            return "لا توجد خانات App ID متبقية (0) وهذا الـ Bundle ID جديد. أعد استخدام Bundle ID موجود أو انتظر انتهاء خانات قديمة."
        case .invalidIPA:
            return "تعذّرت قراءة ملف IPA أو العثور على Info.plist داخله."
        }
    }
}

// MARK: - Signing engine boundary

/// The real on-device signing pipeline has four stages:
/// 1. Apple Developer auth for the user's own free account (SRP + anisette data).
/// 2. Certificate + provisioning profile + App ID registration (slot-aware).
/// 3. Mach-O code signing of the IPA with the profile embedded.
/// 4. Install / refresh over the LocalDevVPN loopback tunnel
///    (usbmux/lockdown concepts as in libimobiledevice; SideStore uses minimuxer).
///
/// AltStore's AltSign and SideStore/minimuxer are AGPL-3.0. Reusing them is
/// legitimate only if this project accepts AGPL-3.0 for the combined work;
/// that licensing decision is the owner's, so no third-party code is copied
/// or linked here yet. Implement this protocol to plug the chosen backend in.
protocol SigningEngine {
    func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date
}

struct PendingSigningEngine: SigningEngine {
    func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date {
        throw ZenithError.backendNotIntegrated
    }
}

// MARK: - LocalDevVPN loopback check

enum LoopbackChecker {
    /// LocalDevVPN exposes the device to itself at 10.7.0.1;
    /// usbmuxd listens on 62078. A successful TCP connect means the
    /// tunnel is up and install/refresh traffic can flow on-device.
    static func check(host: String = "10.7.0.1", port: UInt16 = 62078) async -> Bool {
        await withCheckedContinuation { continuation in
            let connection = NWConnection(host: NWEndpoint.Host(host),
                                          port: NWEndpoint.Port(rawValue: port)!,
                                          using: .tcp)
            let box = ResumeOnceBox(continuation)
            connection.stateUpdateHandler = { state in
                switch state {
                case .ready:
                    box.resume(true)
                    connection.cancel()
                case .failed, .cancelled:
                    box.resume(false)
                default:
                    break
                }
            }
            connection.start(queue: .global(qos: .userInitiated))
            DispatchQueue.global().asyncAfter(deadline: .now() + 3) {
                box.resume(false)
                connection.cancel()
            }
        }
    }
}

private final class ResumeOnceBox {
    private var continuation: CheckedContinuation<Bool, Never>?
    private let lock = NSLock()
    init(_ continuation: CheckedContinuation<Bool, Never>) { self.continuation = continuation }
    func resume(_ value: Bool) {
        lock.lock()
        let pending = continuation
        continuation = nil
        lock.unlock()
        pending?.resume(returning: value)
    }
}

// MARK: - Keychain (device only)

enum KeychainStore {
    private static let service = "com.redmod.appleid"

    static func savePassword(_ password: String, account: String) {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
        ]
        SecItemDelete(query as CFDictionary)
        var attributes = query
        attributes[kSecValueData as String] = Data(password.utf8)
        attributes[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        SecItemAdd(attributes as CFDictionary, nil)
    }

    static func password(account: String) -> String? {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne,
        ]
        var item: CFTypeRef?
        guard SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data else { return nil }
        return String(data: data, encoding: .utf8)
    }

    static func deletePassword(account: String) {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
        ]
        SecItemDelete(query as CFDictionary)
    }
}

// MARK: - Minimal IPA (zip) Info.plist reader — original implementation

enum IPAInspector {
    struct Info {
        var name: String
        var bundleID: String
        var version: String
    }

    static func inspect(ipaURL: URL) throws -> Info {
        let data = try Data(contentsOf: ipaURL)
        guard let plistData = extractInfoPlist(from: data),
              let object = try? PropertyListSerialization.propertyList(from: plistData, format: nil),
              let dict = object as? [String: Any],
              let bundleID = dict["CFBundleIdentifier"] as? String else {
            throw ZenithError.invalidIPA
        }
        let name = (dict["CFBundleDisplayName"] as? String)
            ?? (dict["CFBundleName"] as? String)
            ?? ipaURL.deletingPathExtension().lastPathComponent
        let version = (dict["CFBundleShortVersionString"] as? String) ?? "1.0"
        return Info(name: name, bundleID: bundleID, version: version)
    }

    private static func extractInfoPlist(from data: Data) -> Data? {
        let bytes = [UInt8](data)
        func u16(_ offset: Int) -> Int { Int(bytes[offset]) | (Int(bytes[offset + 1]) << 8) }
        func u32(_ offset: Int) -> Int { u16(offset) | (u16(offset + 2) << 16) }
        guard bytes.count > 22 else { return nil }
        // Find End Of Central Directory record.
        var eocd = -1
        var i = bytes.count - 22
        while i >= 0 {
            if u32(i) == 0x06054b50 { eocd = i; break }
            i -= 1
        }
        guard eocd >= 0 else { return nil }
        var cursor = u32(eocd + 16) // central directory offset
        let entries = u16(eocd + 10)
        for _ in 0..<entries {
            guard cursor + 46 <= bytes.count, u32(cursor) == 0x02014b50 else { return nil }
            let method = u16(cursor + 10)
            let compressedSize = u32(cursor + 20)
            let nameLength = u16(cursor + 28)
            let extraLength = u16(cursor + 30)
            let commentLength = u16(cursor + 32)
            let localOffset = u32(cursor + 42)
            let nameStart = cursor + 46
            let name = String(bytes: bytes[nameStart..<(nameStart + nameLength)], encoding: .utf8) ?? ""
            if name.hasPrefix("Payload/") && name.hasSuffix(".app/Info.plist") {
                guard localOffset + 30 <= bytes.count, u32(localOffset) == 0x04034b50 else { return nil }
                let localName = u16(localOffset + 26)
                let localExtra = u16(localOffset + 28)
                let start = localOffset + 30 + localName + localExtra
                let end = min(start + compressedSize, bytes.count)
                let payload = Data(bytes[start..<end])
                if method == 0 { return payload }
                if method == 8 { return inflate(payload) }
                return nil
            }
            cursor = nameStart + nameLength + extraLength + commentLength
        }
        return nil
    }

    private static func inflate(_ data: Data) -> Data? {
        let capacity = max(data.count * 8, 65_536)
        var output = Data(count: capacity)
        let decoded = output.withUnsafeMutableBytes { dst -> Int in
            data.withUnsafeBytes { src -> Int in
                guard let dstBase = dst.bindMemory(to: UInt8.self).baseAddress,
                      let srcBase = src.bindMemory(to: UInt8.self).baseAddress else { return 0 }
                return compression_decode_buffer(dstBase, capacity, srcBase, data.count, nil, COMPRESSION_ZLIB)
            }
        }
        guard decoded > 0 else { return nil }
        output.count = decoded
        return output
    }
}

// MARK: - Refresh reminders (self-refresh before the 7-day expiry)

enum RefreshScheduler {
    static func requestAuthorization() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .badge, .sound]) { _, _ in }
    }

    static func scheduleReminders(for apps: [InstalledApp]) {
        let center = UNUserNotificationCenter.current()
        center.removeAllPendingNotificationRequests()
        for app in apps {
            guard let expiresAt = app.expiresAt else { continue }
            for daysBefore in [2, 1] {
                guard let fireDate = Calendar.current.date(byAdding: .day, value: -daysBefore, to: expiresAt),
                      fireDate > Date() else { continue }
                let content = UNMutableNotificationContent()
                content.title = "تجديد \(app.name)"
                content.body = "تنتهي صلاحية التوقيع خلال \(daysBefore) يوم. افتح Zenith Signer وفعّل LocalDevVPN للتجديد قبل الانتهاء."
                content.sound = .default
                let trigger = UNCalendarNotificationTrigger(
                    dateMatching: Calendar.current.dateComponents([.year, .month, .day, .hour, .minute], from: fireDate),
                    repeats: false)
                let request = UNNotificationRequest(identifier: "refresh-\(app.id)-\(daysBefore)",
                                                    content: content, trigger: trigger)
                center.add(request)
            }
        }
    }
}

// MARK: - App store

@MainActor
final class AppStore: ObservableObject {
    @Published var apps: [InstalledApp] = []
    @Published var slots: [AppIDSlot] = []
    /// Owner-reported state: 0 App ID slots left. Editable in the UI and
    /// re-synced from the developer account once the backend is integrated.
    @Published var slotsRemaining: Int = 0
    @Published var appleID: String = ""
    @Published var pairingImported: Bool = false
    @Published var loopbackUp: Bool? = nil
    @Published var statusMessage: String? = nil

    private let engine: SigningEngine = AltSignMinimuxerEngine.shared
    private let defaults = UserDefaults.standard

    init() { load() }

    private var documents: URL {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    }
    var ipaDirectory: URL { documents.appendingPathComponent("IPAs", isDirectory: true) }
    var pairingURL: URL { let handed = documents.appendingPathComponent("../Library/Application Support/rp_pairing_file.plist"); return FileManager.default.fileExists(atPath: handed.path) ? handed : documents.appendingPathComponent("pairing.plist") }

    func load() {
        appleID = defaults.string(forKey: "appleID") ?? ""
        slotsRemaining = defaults.integer(forKey: "slotsRemaining")
        pairingImported = FileManager.default.fileExists(atPath: pairingURL.path)
        if let data = defaults.data(forKey: "apps"),
           let decoded = try? JSONDecoder().decode([InstalledApp].self, from: data) {
            apps = decoded
        }
        if let data = defaults.data(forKey: "slots"),
           let decoded = try? JSONDecoder().decode([AppIDSlot].self, from: data) {
            slots = decoded
        }
        if !apps.contains(where: { $0.isSelf }) {
            apps.insert(InstalledApp(name: ZenithIdentity.selfName,
                                     bundleID: ZenithIdentity.selfBundleID,
                                     version: "1.0.0", ipaFileName: "",
                                     signedAt: Date(), isSelf: true), at: 0)
        }
    }

    func save() {
        defaults.set(appleID, forKey: "appleID")
        defaults.set(slotsRemaining, forKey: "slotsRemaining")
        if let data = try? JSONEncoder().encode(apps) { defaults.set(data, forKey: "apps") }
        if let data = try? JSONEncoder().encode(slots) { defaults.set(data, forKey: "slots") }
        RefreshScheduler.scheduleReminders(for: apps)
    }

    func decision(for bundleID: String) -> SlotDecision {
        AppIDSlotPolicy.decide(bundleID: bundleID, existing: slots, slotsRemaining: slotsRemaining)
    }

    func importIPA(from url: URL) {
        do {
            let scoped = url.startAccessingSecurityScopedResource()
            defer { if scoped { url.stopAccessingSecurityScopedResource() } }
            let info = try IPAInspector.inspect(ipaURL: url)
            try FileManager.default.createDirectory(at: ipaDirectory, withIntermediateDirectories: true)
            let destination = ipaDirectory.appendingPathComponent(url.lastPathComponent)
            if FileManager.default.fileExists(atPath: destination.path) {
                try FileManager.default.removeItem(at: destination)
            }
            try FileManager.default.copyItem(at: url, to: destination)
            let decision = decision(for: info.bundleID)
            if let warning = AppIDSlotPolicy.warning(for: decision) {
                statusMessage = warning
            }
            if let index = apps.firstIndex(where: { $0.bundleID == info.bundleID }) {
                apps[index].name = info.name
                apps[index].version = info.version
                apps[index].ipaFileName = destination.lastPathComponent
            } else {
                apps.append(InstalledApp(name: info.name, bundleID: info.bundleID,
                                         version: info.version,
                                         ipaFileName: destination.lastPathComponent))
            }
            save()
        } catch {
            statusMessage = error.localizedDescription
        }
    }

    func importPairing(from url: URL) {
        do {
            let scoped = url.startAccessingSecurityScopedResource()
            defer { if scoped { url.stopAccessingSecurityScopedResource() } }
            let data = try Data(contentsOf: url)
            guard (try? PropertyListSerialization.propertyList(from: data, format: nil)) != nil else {
                statusMessage = "ملف الاقتران غير صالح (ليس plist)."
                return
            }
            try data.write(to: pairingURL, options: .atomic)
            pairingImported = true
            statusMessage = "تم استيراد ملف الاقتران بنجاح."
        } catch {
            statusMessage = error.localizedDescription
        }
    }

    func checkLoopback() async {
        loopbackUp = await LoopbackChecker.check()
    }

    /// Sign / install / refresh one app, enforcing slot, pairing,
    /// loopback and account preconditions before touching the backend.
    func refresh(_ app: InstalledApp, password: String) async {
        do {
            if case .blockedNoSlots = decision(for: app.bundleID), (UserDefaults.standard.string(forKey: "zenith.reuseBundleID") ?? "").isEmpty, !app.isSelf { throw ZenithError.noSlots }
            guard pairingImported else { throw ZenithError.pairingMissing }
            guard !appleID.isEmpty, !password.isEmpty else { throw ZenithError.accountMissing }
            guard await LoopbackChecker.check() else { throw ZenithError.loopbackUnavailable }
            let ipaURL = ipaDirectory.appendingPathComponent(app.ipaFileName)
            let signedAt = try await engine.signAndInstall(app: app, ipaURL: ipaURL,
                                                           appleID: appleID, password: password)
            if let index = apps.firstIndex(where: { $0.id == app.id }) {
                apps[index].signedAt = signedAt
            }
            if !slots.contains(where: { $0.bundleID == app.bundleID }) {
                slots.append(AppIDSlot(bundleID: app.bundleID, name: app.name,
                                       expiresAt: Calendar.current.date(byAdding: .day, value: 7, to: signedAt)))
                slotsRemaining = max(0, slotsRemaining - 1)
            }
            save()
            statusMessage = "تم توقيع وتثبيت \(app.name)."
        } catch {
            statusMessage = error.localizedDescription
        }
    }

    func remove(_ app: InstalledApp) {
        guard !app.isSelf else { return }
        apps.removeAll { $0.id == app.id }
        save()
    }
}
