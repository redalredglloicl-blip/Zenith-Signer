import Foundation
import UIKit
import Security
import AltSign
import Minimuxer
import ZIPFoundation

// Zenith Signer signing engine.
// AltSign (SideStore fork, AGPL-3.0) + minimuxer (AGPL-3.0).
// Apple password is used only on this device and is never stored.

struct ZenithSession {
let account: ALTAccount
let session: ALTAppleAPISession
let team: ALTTeam
}

enum EngineError: LocalizedError {
case message(String)
var errorDescription: String? {
switch self { case .message(let text): return text }
}
}

typealias EngineLog = (String) -> Void
typealias VerificationHandler = (@escaping (String?) -> Void) -> Void
enum CertKeychain {
static func save(_ data: Data, account: String) {
let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
kSecAttrAccount as String: account, kSecValueData as String: data,
kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlock]
SecItemDelete(query as CFDictionary)
SecItemAdd(query as CFDictionary, nil)
}
static func load(account: String) -> Data? {
let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
kSecAttrAccount as String: account, kSecReturnData as String: true,
kSecMatchLimit as String: kSecMatchLimitOne]
var item: CFTypeRef?
let status = SecItemCopyMatching(query as CFDictionary, &item)
return status == errSecSuccess ? item as? Data : nil
}
}

final class AltSignMinimuxerEngine {
static let shared = AltSignMinimuxerEngine()
private var minimuxerStarted = false
private init() {}

func fetchAnisetteData(log: EngineLog) async throws -> ALTAnisetteData {
let servers = ["https://ani.sidestore.io/", "https://ani3.sidestore.io/",
"https://new.ani.sidestore.io/", "https://mac-ani.sidestore.io/"]
var lastError: Error = EngineError.message("Anisette servers unreachable")
for server in servers {
guard let url = URL(string: server) else { continue }
do {
var request = URLRequest(url: url)
request.timeoutInterval = 20
let (data, response) = try await URLSession.shared.data(for: request)
if let http = response as? HTTPURLResponse, http.statusCode != 200 { continue }
guard let json = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { continue }
func value(_ keys: [String]) -> String {
for key in keys { if let text = json[key] as? String, !text.isEmpty { return text } }
return ""
}
let machineID = value(["X-Apple-I-MD-M", "machineID"])
let otp = value(["X-Apple-I-MD", "oneTimePassword"])
if machineID.isEmpty || otp.isEmpty { continue }
let dateText = value(["X-Apple-I-Client-Time", "date"])
let formatter = ISO8601DateFormatter()
let date = formatter.date(from: dateText) ?? Date()
log("Anisette data received")
return ALTAnisetteData(machineID: machineID, oneTimePassword: otp,
localUserID: value(["X-Apple-I-MD-LU", "localUserID"]),
routingInfo: UInt64(value(["X-Apple-I-MD-RINFO", "routingInfo"])) ?? 0,
deviceUniqueIdentifier: value(["X-Mme-Device-Id", "deviceUniqueIdentifier"]),
deviceSerialNumber: value(["X-Apple-I-SRL-NO", "deviceSerialNumber"]),
deviceDescription: value(["X-MMe-Client-Info", "deviceDescription"]),
date: date, locale: Locale.current, timeZone: TimeZone.current)
} catch { lastError = error }
}
throw lastError
}
func authenticate(appleID: String, password: String,
verification: @escaping VerificationHandler,
log: EngineLog) async throws -> ZenithSession {
let anisette = try await fetchAnisetteData(log: log)
log("Authenticating with Apple")
let result: (ALTAccount, ALTAppleAPISession) = try await withCheckedThrowingContinuation { continuation in
ALTAppleAPI.shared.authenticate(appleID: appleID, password: password,
anisetteData: anisette, xcodeVersion: "16.2", verificationHandler: { handler in
verification(handler)
}) { account, session, error in
if let account = account, let session = session {
continuation.resume(returning: (account, session))
} else {
continuation.resume(throwing: error ?? EngineError.message("Apple authentication failed"))
}
}
}
let teams: [ALTTeam] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchTeams(for: result.0, session: result.1) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }
guard let team = teams.first(where: { $0.type == .free }) ?? teams.first else {
throw EngineError.message("No developer team found for this Apple ID")
}
log("Team: " + team.name + " (" + team.identifier + ")")
return ZenithSession(account: result.0, session: result.1, team: team)
}

func ensureDevice(udid: String, name: String, auth: ZenithSession,
log: EngineLog) async throws -> ALTDevice {
let devices: [ALTDevice] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchDevices(for: auth.team, types: .iphone, session: auth.session) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }
}

func ensureCertificate(auth: ZenithSession,
log: EngineLog) async throws -> ALTCertificate {
let existing: [String: ALTCertificate] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchCertificates(for: auth.team, session: auth.session, types: .iosDevelopment) { (v: [String: ALTCertificate]?, e: Error?) in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? [:]) } } }
if let serialData = CertKeychain.load(account: "zenith.cert.serial"),
let serial = String(data: serialData, encoding: .utf8),
let privateKey = CertKeychain.load(account: "zenith.cert.privateKey"),
let match = existing.first(where: { $0.serialNumber == serial }) {
log("Reusing existing certificate " + serial)
return match
}
log("Creating a new development certificate")
let certificate: ALTCertificate = try await withCheckedThrowingContinuation { continuation in
ALTAppleAPI.shared.addCertificate(machineName: "Zenith Signer",
team: auth.team, session: auth.session) { certificate, error in
if let certificate = certificate {
continuation.resume(returning: certificate)
} else {
continuation.resume(throwing: error ?? EngineError.message("Certificate creation failed"))
}
}
}
let privateKey = certificate.privateKey; if true {
CertKeychain.save(privateKey, account: "zenith.cert.privateKey")
}
CertKeychain.save(Data(certificate.serialNumber.utf8),
account: "zenith.cert.serial")
log("Certificate ready: " + certificate.serialNumber)
return certificate
}
func fetchAppIDs(auth: ZenithSession) async throws -> [ALTAppID] {
return try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchAppIDs(for: auth.team, session: auth.session) { (v: [ALTAppID]?, e: Error?) in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }
}

func resolveAppID(targetBundleID: String, appName: String,
reuseBundleID: String, allowCreate: Bool, auth: ZenithSession,
log: EngineLog) async throws -> ALTAppID {
let appIDs = try await fetchAppIDs(auth: auth)
log("App IDs on team: " + String(appIDs.count))
if let exact = appIDs.first(where: { $0.bundleIdentifier == targetBundleID }) {
log("Reusing exact App ID slot: " + exact.bundleIdentifier)
return exact
}
let reuse = reuseBundleID.trimmingCharacters(in: .whitespacesAndNewlines)
if !reuse.isEmpty,
let slot = appIDs.first(where: { $0.bundleIdentifier == reuse }) {
log("Reusing selected bundle slot: " + slot.bundleIdentifier)
return slot
}
if allowCreate {
let safeName = appName.filter { $0.isLetter || $0.isNumber || $0 == " " }
log("Creating App ID: " + targetBundleID)
return try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.addAppID(name: safeName.isEmpty ? "Zenith App" : safeName, bundleIdentifier: targetBundleID, team: auth.team, session: auth.session) { v,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("addAppID")) } } }
}
let available = appIDs.map { $0.bundleIdentifier }.joined(separator: ", ")
throw EngineError.message("No matching App ID slot and creation is disabled " +
"to preserve quota. Existing slots: " + available)
}

func fetchProfile(appID: ALTAppID, auth: ZenithSession,
log: EngineLog) async throws -> ALTProvisioningProfile {
let profile = try await ALTAppleAPI.shared.fetchProvisioningProfile(
for: appID, deviceType: .iphone, team: auth.team, session: auth.session)
log("Provisioning profile expires: " + String(describing: profile.expirationDate))
return profile
}

func startMinimuxer(pairingFile: URL, log: EngineLog) throws {
let contents = try String(contentsOf: pairingFile, encoding: .utf8)
let mount = FileManager.default.urls(for: .documentDirectory,
in: .userDomainMask)[0].appendingPathComponent("minimuxer-mount")
try FileManager.default.createDirectory(at: mount,
withIntermediateDirectories: true)
Task { await Minimuxer.shared.network.start() }
try Minimuxer.shared.core.start(pairingFile: contents,
mountPath: mount.path, preferred: true)
minimuxerStarted = true
log("minimuxer started (loopback)")
}

func minimuxerReady() async -> Bool {
if !minimuxerStarted { return false }
switch await Minimuxer.shared.core.isReady(withNetworkCheck: true) {
case .success(let ready): return ready
case .failure: return false
}
}

func waitForMinimuxer(log: EngineLog) async throws {
for _ in 0..<30 {
if await minimuxerReady() { log("minimuxer ready"); return }
try await Task.sleep(nanoseconds: 1_000_000_000)
}
throw EngineError.message("minimuxer not ready. Enable LocalDevVPN, " +
"check the pairing file, then retry.")
}

func deviceUDID(log: EngineLog) async throws -> String {
let udid = try await Minimuxer.shared.core.fetchUDID()
log("Device UDID: " + udid)
return udid
}
func unzipIPA(_ ipa: URL, log: EngineLog) throws -> URL {
let work = FileManager.default.temporaryDirectory
.appendingPathComponent("zenith-" + UUID().uuidString)
try FileManager.default.createDirectory(at: work,
withIntermediateDirectories: true)
try FileManager.default.unzipItem(at: ipa, to: work)
let payload = work.appendingPathComponent("Payload")
let apps = try FileManager.default.contentsOfDirectory(at: payload,
includingPropertiesForKeys: nil).filter { $0.pathExtension == "app" }
guard let app = apps.first else {
throw EngineError.message("IPA has no Payload/*.app")
}
log("Unzipped: " + app.lastPathComponent)
return app
}

func rewriteBundleID(app: URL, original: String, target: String,
log: EngineLog) throws {
if original == target { return }
let plistURL = app.appendingPathComponent("Info.plist")
let data = try Data(contentsOf: plistURL)
var plist = try PropertyListSerialization.propertyList(from: data,
format: nil) as? [String: Any] ?? [:]
plist["CFBundleIdentifier"] = target
let output = try PropertyListSerialization.data(fromPropertyList: plist,
format: .binary, options: 0)
try output.write(to: plistURL)
log("Bundle ID: " + original + " -> " + target)
let plugins = app.appendingPathComponent("PlugIns")
if let extensions = try? FileManager.default.contentsOfDirectory(
at: plugins, includingPropertiesForKeys: nil) {
for ext in extensions where ext.pathExtension == "appex" {
let extPlistURL = ext.appendingPathComponent("Info.plist")
if let extData = try? Data(contentsOf: extPlistURL),
var extPlist = try? PropertyListSerialization.propertyList(
from: extData, format: nil) as? [String: Any],
let extID = extPlist["CFBundleIdentifier"] as? String,
extID.hasPrefix(original) {
extPlist["CFBundleIdentifier"] = target + String(extID.dropFirst(original.count))
if let out = try? PropertyListSerialization.data(
fromPropertyList: extPlist, format: .binary, options: 0) {
try? out.write(to: extPlistURL)
}
}
}
}
}

func zipApp(_ app: URL, log: EngineLog) throws -> URL {
let payloadParent = app.deletingLastPathComponent()
.deletingLastPathComponent()
let destination = FileManager.default.temporaryDirectory
.appendingPathComponent("ZenithSigned-" + UUID().uuidString + ".ipa")
try FileManager.default.zipItem(at: payloadParent
.appendingPathComponent("Payload"), to: destination,
shouldKeepParent: true)
log("Signed IPA packaged")
return destination
}

func signAndInstall(ipa: URL, auth: ZenithSession,
certificate: ALTCertificate, reuseBundleID: String,
allowCreateAppID: Bool, log: EngineLog) async throws -> Date {
let app = try unzipIPA(ipa, log: log)
let application = ALTApplication(fileURL: app)
guard let originalID = application?.bundleIdentifier else {
throw EngineError.message("Cannot read app bundle identifier")
}
let appName = application?.name ?? app.deletingPathExtension().lastPathComponent
let appID = try await resolveAppID(targetBundleID: originalID,
appName: appName, reuseBundleID: reuseBundleID,
allowCreate: allowCreateAppID, auth: auth, log: log)
try rewriteBundleID(app: app, original: originalID,
target: appID.bundleIdentifier, log: log)
var profiles: [String: ALTProvisioningProfile] = [:]
let mainProfile = try await fetchProfile(appID: appID, auth: auth, log: log)
profiles[appID.bundleIdentifier] = mainProfile
let plugins = app.appendingPathComponent("PlugIns")
if let extensions = try? FileManager.default.contentsOfDirectory(
at: plugins, includingPropertiesForKeys: nil) {
for ext in extensions where ext.pathExtension == "appex" {
if let extApp = ALTApplication(fileURL: ext),
true { let extID = extApp.bundleIdentifier;
let extAppID = try await resolveAppID(targetBundleID: extID,
appName: appName + " Extension", reuseBundleID: "",
allowCreate: allowCreateAppID, auth: auth, log: log)
profiles[extID] = try await fetchProfile(appID: extAppID,
auth: auth, log: log)
}
}
}
log("Signing Mach-O binaries with AltSign")
let signer = ALTSigner(team: auth.team, certificate: certificate)
_ = try await withCheckedThrowingContinuation { (c: CheckedContinuation<Bool, Error>) in _ = signer.signApp(at: app, provisioningProfiles: Array(profiles.values)) { ok,e in if let e { c.resume(throwing:e) } else { c.resume(returning:ok) } } }
let signedIPA = try zipApp(app, log: log)
try await waitForMinimuxer(log: log)
log("Installing via minimuxer loopback")
let bytes = try Data(contentsOf: signedIPA)
try await Minimuxer.shared.core.sendIpaAfc(
bundleId: appID.bundleIdentifier, ipaBytes: bytes)
try await Minimuxer.shared.core.installIpa(
bundleId: appID.bundleIdentifier)
log("Install requested for " + appID.bundleIdentifier)
return mainProfile.expirationDate
}
func selfRefresh(auth: ZenithSession, certificate: ALTCertificate,
log: EngineLog) async throws -> Date {
guard let ownID = Bundle.main.bundleIdentifier else {
throw EngineError.message("Own bundle identifier missing")
}
log("Self-refresh reusing own bundle slot: " + ownID)
let work = FileManager.default.temporaryDirectory
.appendingPathComponent("zenith-self-" + UUID().uuidString)
let payload = work.appendingPathComponent("Payload")
try FileManager.default.createDirectory(at: payload,
withIntermediateDirectories: true)
let appCopy = payload.appendingPathComponent(
Bundle.main.bundleURL.lastPathComponent)
try FileManager.default.copyItem(at: Bundle.main.bundleURL, to: appCopy)
let signature = appCopy.appendingPathComponent("_CodeSignature")
try? FileManager.default.removeItem(at: signature)
let profileFile = appCopy.appendingPathComponent("embedded.mobileprovision")
try? FileManager.default.removeItem(at: profileFile)
let appID = try await resolveAppID(targetBundleID: ownID,
appName: "Zenith Signer", reuseBundleID: ownID,
allowCreate: false, auth: auth, log: log)
let profile = try await fetchProfile(appID: appID, auth: auth, log: log)
let signer = ALTSigner(team: auth.team, certificate: certificate)
try await signer.signApp(at: appCopy,
provisioningProfiles: [profile])
let ipa = FileManager.default.temporaryDirectory
.appendingPathComponent("ZenithSelf-" + UUID().uuidString + ".ipa")
try FileManager.default.zipItem(at: payload, to: ipa,
shouldKeepParent: true)
try await waitForMinimuxer(log: log)
let bytes = try Data(contentsOf: ipa)
try await Minimuxer.shared.core.sendIpaAfc(bundleId: ownID, ipaBytes: bytes)
try await Minimuxer.shared.core.installIpa(bundleId: ownID)
log("Self-refresh install requested")
return profile.expirationDate
}

func installProfileOnly(auth: ZenithSession, bundleID: String,
log: EngineLog) async throws -> Date {
let appID = try await resolveAppID(targetBundleID: bundleID,
appName: "Zenith", reuseBundleID: bundleID,
allowCreate: false, auth: auth, log: log)
let profile = try await fetchProfile(appID: appID, auth: auth, log: log)
try await waitForMinimuxer(log: log)
try await Minimuxer.shared.core.installProvisioningProfile(
profile: profile.data)
log("Provisioning profile installed")
return profile.expirationDate
}

func wirelessPair(pinHandler: @escaping (String) -> Void,
log: EngineLog) async throws -> URL {
let documents = FileManager.default.urls(for: .documentDirectory,
in: .userDomainMask)[0]
let pairingURL = documents.appendingPathComponent("pairing.plist")
Task { await Minimuxer.shared.network.start() }
return try await withCheckedThrowingContinuation { continuation in
var finished = false
Minimuxer.shared.wirelessPair.onPinReceived = { pin in
pinHandler(pin)
log("Wireless pairing PIN shown on device")
}
Minimuxer.shared.wirelessPair.start(outPath: pairingURL.path,
resolveFileName: { _, _ in pairingURL.lastPathComponent }) { result in
if finished { return }
finished = true
switch result {
case .success:
continuation.resume(returning: pairingURL)
case .failure(let error):
continuation.resume(throwing: error)
}
}
}
}
}

extension AltSignMinimuxerEngine: SigningEngine {
    func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date { try await signAndInstall(app: app, ipaURL: ipaURL, appleID: appleID, password: password, verificationCode: "") }
    func refresh(app: InstalledApp, appleID: String, password: String) async throws -> Date { let url = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("IPAs").appendingPathComponent(app.ipaFileName); return try await signAndInstall(app: app, ipaURL: url, appleID: appleID, password: password, verificationCode: "") }
}
