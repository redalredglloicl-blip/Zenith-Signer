import Foundation
import UIKit
import AltSign
import Minimuxer

final class VerificationBridge {
static let shared = VerificationBridge()
var handler: ((String?) -> Void)?
var onRequest: (() -> Void)?
func request(handler: @escaping (String?) -> Void) {
self.handler = handler
onRequest?()
}
func submit(_ code: String?) {
let current = handler
handler = nil
current?(code)
}
}

extension AppStore {
func engineLog(_ text: String) {
Task { @MainActor in self.statusMessage = text }
}
func submitVerificationCode(_ code: String) {
let trimmed = code.trimmingCharacters(in: .whitespacesAndNewlines)
VerificationBridge.shared.submit(trimmed.isEmpty ? nil : trimmed)
statusMessage = "Verification code submitted"
}
func pairingFileURL() -> URL {
let documents = FileManager.default.urls(for: .documentDirectory,
in: .userDomainMask)[0]
return documents.appendingPathComponent("pairingFile.plist")
}
func startMinimuxerFromPairing() throws {
let url = pairingFileURL()
guard FileManager.default.fileExists(atPath: url.path) else {
throw EngineError.statusMessage("Pairing file missing. Import it or use wireless pairing.")
}
try await AltSignMinimuxerEngine.shared.startMinimuxer(pairingFile: url) { text in
self.engineLog(text)
}
loopbackUp = await AltSignMinimuxerEngine.shared.minimuxerReady()
}
func authenticatedSession() async throws -> ZenithSession {
let email = account.email.trimmingCharacters(in: .whitespacesAndNewlines)
guard !email.isEmpty else {
throw EngineError.statusMessage("Enter your Apple ID first")
}
guard let password = KeychainStore.password(), !password.isEmpty else {
throw EngineError.statusMessage("Enter your Apple password on this device first")
}
VerificationBridge.shared.onRequest = { [weak self] in
Task { @MainActor in
self?.statusMessage = "Enter the 6-digit Apple verification code below"
}
}
let auth = try await AltSignMinimuxerEngine.shared.authenticate(
appleID: email, password: password, verification: { handler in
VerificationBridge.shared.request(handler: handler)
}, log: { text in self.engineLog(text) })
account.isSignedIn = true
account.teamName = auth.team.name
saveState()
return auth
}
func prepareDeviceAndCertificate(auth: ZenithSession) async throws -> ALTCertificate {
try startMinimuxerFromPairing()
try await AltSignMinimuxerEngine.shared.waitForMinimuxer { text in
self.engineLog(text)
}
loopbackUp = true
let udid = try await AltSignMinimuxerEngine.shared.deviceUDID { text in
self.engineLog(text)
}
UserDefaults.standard.set(udid, forKey: "zenith.udid")
_ = try await AltSignMinimuxerEngine.shared.ensureDevice(udid: udid,
name: UIDevice.current.name, auth: auth) { text in
self.engineLog(text)
}
return try await AltSignMinimuxerEngine.shared.ensureCertificate(auth: auth) { text in
self.engineLog(text)
}
}
}
extension AppStore {
func signAndInstallReal(app: SignedApp) {
if isRefreshing { return }
isRefreshing = true
statusMessage = "Signing and installing " + app.name
Task { @MainActor in
defer { self.isRefreshing = false }
do {
let auth = try await self.authenticatedSession()
let certificate = try await self.prepareDeviceAndCertificate(auth: auth)
let documents = FileManager.default.urls(for: .documentDirectory,
in: .userDomainMask)[0]
let ipa = documents.appendingPathComponent("ImportedIPAs")
.appendingPathComponent(app.fileName)
guard FileManager.default.fileExists(atPath: ipa.path) else {
throw EngineError.statusMessage("Imported IPA file missing: " + app.fileName)
}
let reuse = UserDefaults.standard.string(forKey: "zenith.reuseBundleID") ?? ""
let allowCreate = UserDefaults.standard.bool(forKey: "zenith.allowCreateAppID")
let expiry = try await AltSignMinimuxerEngine.shared.signAndInstall(
ipa: ipa, auth: auth, certificate: certificate,
reuseBundleID: reuse, allowCreateAppID: allowCreate) { text in
self.engineLog(text)
}
if let index = self.apps.firstIndex(where: { $0.id == app.id }) {
self.apps[index].expiryDate = expiry
self.apps[index].status = .active
}
self.saveState()
self.statusMessage = "Signed and installed: " + app.name
} catch {
self.statusMessage = error.localizedDescription
}
}
}
func selfRefreshReal() {
if isRefreshing { return }
isRefreshing = true
statusMessage = "Self-refresh started"
Task { @MainActor in
defer { self.isRefreshing = false }
do {
let auth = try await self.authenticatedSession()
let certificate = try await self.prepareDeviceAndCertificate(auth: auth)
let expiry = try await AltSignMinimuxerEngine.shared.selfRefresh(
auth: auth, certificate: certificate) { text in
self.engineLog(text)
}
UserDefaults.standard.set(expiry, forKey: "zenith.selfExpiry")
self.statusMessage = "Self-refresh requested, profile expires " +
String(describing: expiry)
} catch {
self.statusMessage = error.localizedDescription
}
}
}
func wirelessPairReal() {
statusMessage = "Wireless pairing started"
Task { @MainActor in
do {
let url = try await AltSignMinimuxerEngine.shared.wirelessPair(
pinHandler: { pin in
Task { @MainActor in
self.statusMessage = "Pairing PIN: " + pin
}
}, log: { text in self.engineLog(text) })
self.pairing.fileName = url.lastPathComponent
self.pairing.isPaired = true
self.pairing.lastChecked = Date()
self.saveState()
try self.startMinimuxerFromPairing()
self.checkLoopback()
self.statusMessage = "Wireless pairing complete"
} catch {
self.statusMessage = error.localizedDescription
}
}
}
func checkLoopbackReal() {
do {
try startMinimuxerFromPairing()
loopbackUp = await AltSignMinimuxerEngine.shared.minimuxerReady()
statusMessage = loopbackUp ? "minimuxer ready" :
"minimuxer started, enable LocalDevVPN and retry"
} catch {
statusMessage = error.localizedDescription
}
}
}
