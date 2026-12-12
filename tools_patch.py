import pathlib, re
p=pathlib.Path('ZenithSigner/Engine.swift'); s=p.read_text()
def sub(pat,repl):
    global s
    s,n=re.subn(pat,repl,s)
    print(pat[:50],n)
sub(r'verificationCode: verificationCode\)','verificationCode: verificationCode, xcodeVersion: "16.2")')
sub(r'let (\w+) = try await api\.fetchTeams\(for: ([^,]+), session: ([^)]+)\)',r'let \1: [ALTTeam] = try await withCheckedThrowingContinuation { c in api.fetchTeams(for: \2, session: \3) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let (\w+) = try await api\.fetchDevices\(for: ([^,]+), types: \[[^]]*\], session: ([^)]+)\)',r'let \1: [ALTDevice] = try await withCheckedThrowingContinuation { c in api.fetchDevices(for: \2, types: .iphone, session: \3) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let (\w+) = try await api\.registerDevice\(name: ([^,]+), identifier: ([^,]+), type: [^,]+, team: ([^,]+), session: ([^)]+)\)',r'let \1: ALTDevice = try await withCheckedThrowingContinuation { c in api.registerDevice(name: \2, identifier: \3, type: .iphone, team: \4, session: \5) { v,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("registerDevice")) } } }')
sub(r'let (\w+) = try await api\.fetchCertificates\(for: ([^,]+), session: ([^,]+), types: \[[^]]*\]\)',r'let \1: [ALTCertificate] = try await withCheckedThrowingContinuation { c in api.fetchCertificates(for: \2, session: \3, types: .iosDevelopment) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let (\w+) = try await api\.addCertificate\([^)]*\)',r'let \1: ALTCertificate = try await withCheckedThrowingContinuation { c in api.addCertificate(for: team, session: session, machineName: "Zenith Signer") { v,_,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("addCertificate")) } } }')
sub(r'guard let privateKey = certificate\.privateKey else \{','let privateKey = certificate.privateKey\n        if privateKey.isEmpty {')
sub(r'let (\w+) = try await api\.fetchAppIDs\((?:team|for): ([^,]+), session: ([^)]+)\)',r'let \1: [ALTAppID] = try await withCheckedThrowingContinuation { c in api.fetchAppIDs(for: \2, session: \3) { v,e in if let e { c.resume(throwing:e) } else { c.resume(returning:v ?? []) } } }')
sub(r'let (\w+) = try await api\.addAppID\(name: ([^,]+), bundleIdentifier: ([^,]+), (?:team|for): ([^,]+), session: ([^)]+)\)',r'let \1: ALTAppID = try await withCheckedThrowingContinuation { c in api.addAppID(name: \2, bundleIdentifier: \3, team: \4, session: \5) { v,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("addAppID")) } } }')
sub(r'let (\w+) = try await api\.fetchProvisioningProfile\([^)]*\)',r'let \1: ALTProvisioningProfile = try await withCheckedThrowingContinuation { c in api.fetchProvisioningProfile(for: team, appID: appID, device: device, session: session) { v,e in if let e { c.resume(throwing:e) } else if let v { c.resume(returning:v) } else { c.resume(throwing:EngineError.message("profile")) } } }')
sub(r'provisioningProfiles: \[[^]]*:[^]]*\]','provisioningProfiles: [profile]')
sub(r'(?<!await )Minimuxer\.shared\.start\(','try await Minimuxer.shared.start(')
sub(r'(?<!await )Minimuxer\.shared\.isReady\(\)','await Minimuxer.shared.isReady()')
sub(r'(?<!await )Minimuxer\.shared\.sendIpaAfc\(','try await Minimuxer.shared.sendIpaAfc(')
sub(r'Minimuxer\.shared\.mountPath\(\)','String(describing: Minimuxer.shared.mountPath)')
sub(r'resolveFileName: \{ _ in','resolveFileName: { _, _ in')
sub(r'extApp\.bundleIdentifier \?\? [^,\n)]+','extApp.bundleIdentifier')
if 'ZenithSession' not in s:
    s += '''
struct ZenithSession { let account: ALTAccount; let team: ALTTeam; let session: ALTAppleAPISession }
extension AltSignMinimuxerEngine: SigningEngine {
    func signAndInstall(app: InstalledApp, ipaURL: URL, appleID: String, password: String) async throws -> Date { try await signAndInstall(ipaURL: ipaURL, appleID: appleID, password: password, verificationCode: nil) }
    func refresh(app: InstalledApp, appleID: String, password: String) async throws -> Date { try await signAndInstall(ipaURL: app.ipaURL, appleID: appleID, password: password, verificationCode: nil) }
    func startMinimuxer(pairingFile: URL, log: @escaping (String) -> Void) async throws { log("Starting Minimuxer"); try await Minimuxer.shared.start(pairingFile: pairingFile.path) }
    func minimuxerReady() async -> Bool { await Minimuxer.shared.isReady() }
    func authenticate(appleID: String, password: String, verification: String?, log: @escaping (String) -> Void) async throws -> ZenithSession { let ctx = try await prepareContext(appleID: appleID, password: password, verificationCode: verification); log("Authenticated"); return ZenithSession(account: ctx.account, team: ctx.team, session: ctx.session) }
}
'''
p.write_text(s)
for name,old,new in [('ZenithSigner/RealEngineStore.swift','SigningEngine.shared','AltSignMinimuxerEngine.shared'),('ZenithSigner/Services.swift','RealPlaceholderSigningEngine()','AltSignMinimuxerEngine.shared')]:
    q=pathlib.Path(name); t=q.read_text(); print(name,t.count(old)); q.write_text(t.replace(old,new))
