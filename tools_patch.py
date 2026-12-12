import pathlib, re
p=pathlib.Path('ZenithSigner/Engine.swift'); s=p.read_text()
def sub(pat,repl,flags=0):
    global s
    s,n=re.subn(pat,repl,s,flags=flags); print(pat[:60],n)
sub(r'anisetteData: anisette, verificationHandler:','anisetteData: anisette, xcodeVersion: "16.2", verificationHandler:')
sub(r'let teams = try await ALTAppleAPI\.shared\.fetchTeams\(for: result\.0, session: result\.1\)','let teams: [ALTTeam] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchTeams(for: result.0, session: result.1) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let devices = try await ALTAppleAPI\.shared\.fetchDevices\(team: auth\.team,.*?session: auth\.session\)','let devices: [ALTDevice] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchDevices(for: auth.team, types: .iphone, session: auth.session) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }',re.S)
sub(r'return try await ALTAppleAPI\.shared\.registerDevice\(name: name, udid: udid,.*?session: auth\.session\)','return try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.registerDevice(name: name, identifier: udid, type: .iphone, team: auth.team, session: auth.session) { v,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("registerDevice")) } } }',re.S)
sub(r'let certificates = try await ALTAppleAPI\.shared\.fetchCertificates\(team: auth\.team, session: auth\.session, types: \[\.iosDevelopment\]\)','let certificates: [ALTCertificate] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchCertificates(for: auth.team, session: auth.session, types: .iosDevelopment) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let certificate = try await ALTAppleAPI\.shared\.addCertificate\(machineName: "Zenith Signer", team: auth\.team, session: auth\.session\)','let certificate: ALTCertificate = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.addCertificate(for: auth.team, session: auth.session, machineName: "Zenith Signer") { v,_,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("addCertificate")) } } }')
sub(r'if let privateKey = certificate\.privateKey \{','let privateKey = certificate.privateKey; if !privateKey.isEmpty {')
sub(r'let appIDs = try await ALTAppleAPI\.shared\.fetchAppIDs\(team: auth\.team, session: auth\.session\)','let appIDs: [ALTAppID] = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.fetchAppIDs(for: auth.team, session: auth.session) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let appID = try await ALTAppleAPI\.shared\.addAppID\(\s*name: ([^,]+), bundleIdentifier: ([^,]+), team: auth\.team, session: auth\.session\)',r'let appID: ALTAppID = try await withCheckedThrowingContinuation { c in ALTAppleAPI.shared.addAppID(name: \1, bundleIdentifier: \2, team: auth.team, session: auth.session) { v,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("addAppID")) } } }')
sub(r'func startMinimuxer\(pairingFile: URL, log: @escaping \(String\) -> Void\) throws','func startMinimuxer(pairingFile: URL, log: @escaping (String) -> Void) async throws')
sub(r'(?<!await )Minimuxer\.shared\.network\.start\(\)','await Minimuxer.shared.network.start()')
sub(r'mountPath: mount\.path, preferred: true','mountPath: mount, preferred: true')
sub(r'func minimuxerReady\(\) -> Bool','func minimuxerReady() async -> Bool')
sub(r'switch Minimuxer\.shared\.core\.isReady','switch await Minimuxer.shared.core.isReady')
sub(r'if let extID = extApp\.bundleIdentifier \{','let extID = extApp.bundleIdentifier; if true {')
sub(r'provisioningProfiles: \[ownID: profile\]','provisioningProfiles: [profile]')
sub(r'try await signer\.signApp\(at: ([^,]+), provisioningProfiles: ([^)]+)\)',r'_ = try await withCheckedThrowingContinuation { (c: CheckedContinuation<Bool, Error>) in _ = signer.signApp(at: \1, provisioningProfiles: \2) { ok,e in if let e { c.resume(throwing:e) } else { c.resume(returning:ok) } } }')
sub(r'try Minimuxer\.shared\.core\.sendIpaAfc\(','try await Minimuxer.shared.core.sendIpaAfc(')
if 'extension AltSignMinimuxerEngine: SigningEngine' not in s:
    s += '''
extension AltSignMinimuxerEngine: SigningEngine {
    func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date { try await signAndInstall(ipaURL: ipaURL, appleID: appleID, password: password, verificationCode: nil) }
    func refresh(app: InstalledApp, appleID: String, password: String) async throws -> Date { let url = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0].appendingPathComponent("IPAs").appendingPathComponent(app.ipaFileName); return try await signAndInstall(ipaURL: url, appleID: appleID, password: password, verificationCode: nil) }
}
'''
p.write_text(s)
q=pathlib.Path('ZenithSigner/RealEngineStore.swift'); t=q.read_text()
t=re.sub(r'\bmessage\b','statusMessage',t); t=t.replace('loopbackReady','loopbackUp'); t=t.replace('signedApps','apps')
t=t.replace('= AltSignMinimuxerEngine.shared.minimuxerReady()','= await AltSignMinimuxerEngine.shared.minimuxerReady()')
t=t.replace('try AltSignMinimuxerEngine.shared.startMinimuxer','try await AltSignMinimuxerEngine.shared.startMinimuxer')
q.write_text(t)
m=pathlib.Path('ZenithSigner/Models.swift'); u=m.read_text()
if 'typealias SignedApp' not in u: m.write_text(u+'\ntypealias SignedApp = InstalledApp\n')
print('done')
