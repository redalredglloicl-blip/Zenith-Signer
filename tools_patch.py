
sub('ZenithSigner/Services.swift', 'struct PlaceholderSigningEngine', 'struct PendingSigningEngine')
sub('ZenithSigner/Services.swift', 'PlaceholderSigningEngine()', 'RealSigningEngine()')
sub('ZenithSigner/Services.swift', 'private let engine: SigningEngine = PendingSigningEngine()', 'private let engine: SigningEngine = RealSigningEngine()')
sub('ZenithSigner/Engine.swift', 'final class SigningEngine', 'final class AltSignMinimuxerEngine')
sub('ZenithSigner/Engine.swift', 'static let shared = SigningEngine()', 'static let shared = AltSignMinimuxerEngine()')
sub('ZenithSigner/Engine.swift', 'pairingFile.plist', 'pairing.plist')
sub('ZenithSigner/Services.swift', 'if case .blockedNoSlots = decision(for: app.bundleID) { throw ZenithError.noSlots }', 'if case .blockedNoSlots = decision(for: app.bundleID), (UserDefaults.standard.string(forKey: "zenith.reuseBundleID") ?? "").isEmpty, !app.isSelf { throw ZenithError.noSlots }')
content = read('ZenithSigner/ContentView.swift')
controls = '''Section(header: Text("محرك التوقيع الفعلي")) {
TextField("رمز التحقق من Apple (6 أرقام)", text: $verificationCode)
.keyboardType(.numberPad)
Button("إرسال رمز التحقق") { store.submitVerificationCode(verificationCode) }
TextField("Bundle ID لخانة موجودة لإعادة استخدامها", text: $reuseBundleID)
.autocapitalization(.none).disableAutocorrection(true)
Toggle("السماح بإنشاء App ID جديد", isOn: $allowCreateAppID)
Text("الافتراضي: إعادة استخدام خانة موجودة فقط، دون استهلاك App IDs جديدة.")
.font(.caption).foregroundColor(.secondary)
Button("اقتران لاسلكي عبر minimuxer") { store.wirelessPairReal() }
}
'''
content = content.replace('Section(header: Text("الاقتران"))', controls + 'Section(header: Text("الاقتران"))', 1)
write('ZenithSigner/ContentView.swift', content)
write('ZenithSigner/RealEngineStore.swift', '''import Foundation
import UIKit
import AltSign

final class VerificationBridge {
static let shared = VerificationBridge()
var handler: ((String?) -> Void)?
func request(handler: @escaping (String?) -> Void) { self.handler = handler }
func submit(_ code: String?) { let h = handler; handler = nil; h?(code) }
}

struct RealSigningEngine: SigningEngine {
func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date {
let log: EngineLog = { text in print("[Zenith] " + text) }
let documents = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
let pairing = documents.appendingPathComponent("pairing.plist")
try AltSignMinimuxerEngine.shared.startMinimuxer(pairingFile: pairing, log: log)
try await AltSignMinimuxerEngine.shared.waitForMinimuxer(log: log)
let udid = try await AltSignMinimuxerEngine.shared.deviceUDID(log: log)
let auth = try await AltSignMinimuxerEngine.shared.authenticate(appleID: appleID, password: password, verification: { handler in VerificationBridge.shared.request(handler: handler) }, log: log)
_ = try await AltSignMinimuxerEngine.shared.ensureDevice(udid: udid, name: UIDevice.current.name, auth: auth, log: log)
let certificate = try await AltSignMinimuxerEngine.shared.ensureCertificate(auth: auth, log: log)
if app.isSelf {
_ = try await AltSignMinimuxerEngine.shared.selfRefresh(auth: auth, certificate: certificate, log: log)
return Date()
}
let reuse = UserDefaults.standard.string(forKey: "zenith.reuseBundleID") ?? ""
let allowCreate = UserDefaults.standard.bool(forKey: "zenith.allowCreateAppID")
_ = try await AltSignMinimuxerEngine.shared.signAndInstall(ipa: ipaURL, auth: auth, certificate: certificate, reuseBundleID: reuse, allowCreateAppID: allowCreate, log: log)
return Date()
}
}

extension AppStore {
func submitVerificationCode(_ code: String) {
VerificationBridge.shared.submit(code.trimmingCharacters(in: .whitespacesAndNewlines))
statusMessage = "تم إرسال رمز التحقق"
}
func checkLoopbackReal() async {
do {
let documents = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
try AltSignMinimuxerEngine.shared.startMinimuxer(pairingFile: documents.appendingPathComponent("pairing.plist")) { _ in }
loopbackUp = AltSignMinimuxerEngine.shared.minimuxerReady()
} catch { loopbackUp = false }
await checkLoopback()
}
func wirelessPairReal() {
statusMessage = "بدأ الاقتران اللاسلكي"
Task { @MainActor in
do {
let url = try await AltSignMinimuxerEngine.shared.wirelessPair(pinHandler: { pin in
Task { @MainActor in self.statusMessage = "رمز الاقتران: " + pin }
}, log: { _ in })
self.pairingImported = FileManager.default.fileExists(atPath: url.path)
self.statusMessage = "اكتمل الاقتران اللاسلكي"
await self.checkLoopbackReal()
} catch { self.statusMessage = error.localizedDescription }
}
}
}
''')
print('correction ok')
import pathlib
read = lambda p: pathlib.Path(p).read_text()
write = lambda p, t: pathlib.Path(p).write_text(t)
sub = lambda p, a, b: write(p, read(p).replace(a, b))
sub('ZenithSigner/Engine.swift', 'KeychainStore', 'CertKeychain')
sub('ZenithSigner/Services.swift', 'struct SigningEngine', 'struct PlaceholderSigningEngine')
sub('ZenithSigner/Services.swift', 'SigningEngine()', 'PlaceholderSigningEngine()')
sub('ZenithSigner/RealEngineStore.swift', 'import UIKit', 'import UIKit\nimport AltSign')
sub('ZenithSigner/ContentView.swift', 'store.refresh()', 'store.selfRefreshReal()')
sub('ZenithSigner/ContentView.swift', 'store.checkLoopback()', 'store.checkLoopbackReal()')
sub('ZenithSigner/ZenithSignerApp.swift', 'store.refresh()', 'store.selfRefreshReal()')
write('project.yml', '''name: ZenithSigner
bundleIdPrefix: com.zenith
deploymentTarget:
  iOS: "17.0"
packages:
  AltSign:
    url: https://github.com/SideStore/AltSign
    branch: develop
  Minimuxer:
    url: https://github.com/SideStore/minimuxer
    branch: develop
  ZIPFoundation:
    url: https://github.com/weichsel/ZIPFoundation
    from: 0.9.19
targets:
  ZenithSigner:
    type: application
    platform: iOS
    deploymentTarget: "17.0"
    sources:
      - ZenithSigner
    dependencies:
      - package: AltSign
        product: AltSign-Static
      - package: Minimuxer
        product: Minimuxer
      - package: ZIPFoundation
        product: ZIPFoundation
    info:
      path: ZenithSigner/Info.plist
      properties:
        CFBundleDisplayName: Zenith Signer
        CFBundleShortVersionString: "1.1.0"
        CFBundleVersion: "2"
        UILaunchStoryboardName: ""
        UIApplicationSceneManifest:
          UIApplicationSupportsMultipleScenes: false
        UISupportedInterfaceOrientations:
          - UIInterfaceOrientationPortrait
        NSLocalNetworkUsageDescription: "Local network is used by minimuxer for loopback install and refresh on this device."
        NSBonjourServices:
          - _apple-mobdev2._tcp
          - _remotepairing._tcp
          - _companion-link._tcp
        UIBackgroundModes:
          - fetch
          - processing
          - remote-notification
        BGTaskSchedulerPermittedIdentifiers:
          - com.zenith.signer.refresh
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: com.zenith.signer
        TARGETED_DEVICE_FAMILY: "1,2"
        SWIFT_VERSION: "5.0"
        CODE_SIGNING_ALLOWED: NO
        CODE_SIGNING_REQUIRED: NO
        CODE_SIGN_IDENTITY: ""
        DEVELOPMENT_TEAM: ""
        ENABLE_USER_SCRIPT_SANDBOXING: NO
        OTHER_LDFLAGS: "$(inherited) -ObjC"
''')
content = read('ZenithSigner/ContentView.swift')
content = content.replace('@State private var showingPairingImporter = false', '@State private var showingPairingImporter = false\n@State private var verificationCode = ""\n@AppStorage("zenith.reuseBundleID") private var reuseBundleID = ""\n@AppStorage("zenith.allowCreateAppID") private var allowCreateAppID = false', 1)
content = content.replace('accountSection', 'accountSection\nengineSection', 1)
engine_section = '''private var engineSection: some View {
Section(header: Text("محرك التوقيع الفعلي")) {
TextField("رمز التحقق من Apple (6 أرقام)", text: $verificationCode)
.keyboardType(.numberPad)
Button("إرسال رمز التحقق") { store.submitVerificationCode(verificationCode) }
TextField("Bundle ID لخانة موجودة لإعادة استخدامها", text: $reuseBundleID)
.autocapitalization(.none)
Toggle("السماح بإنشاء App ID جديد", isOn: $allowCreateAppID)
Text("الافتراضي: إعادة استخدام خانة موجودة فقط، دون استهلاك App IDs جديدة.")
.font(.caption).foregroundColor(.secondary)
Button("اقتران لاسلكي عبر minimuxer") { store.wirelessPairReal() }
Button("تحديث ذاتي الآن") { store.selfRefreshReal() }
ForEach(store.apps) { app in
Button("توقيع وتثبيت: " + app.name) { store.signAndInstallReal(app: app) }
}
}
}
'''
content = content.replace('private var pairingSection', engine_section + 'private var pairingSection', 1)
write('ZenithSigner/ContentView.swift', content)
write('NOTICE.md', '''# Third-party notices\n\nZenith Signer integrates AltSign (SideStore fork) and minimuxer, both licensed under AGPL-3.0. Source: https://github.com/SideStore/AltSign and https://github.com/SideStore/minimuxer . ZIPFoundation is MIT licensed. This project is distributed under AGPL-3.0; see LICENSE.\n''')
sub('docs/index.html', '1.0.0', '1.1.0')
sub('scripts/install.sh', '1.0.0', '1.1.0')
print('patch ok')
