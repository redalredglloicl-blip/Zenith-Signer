import pathlib, re
p=pathlib.Path('ZenithSigner/Engine.swift'); s=p.read_text()
def sub(pat,repl):
    global s
    s,n=re.subn(pat,repl,s); print(pat[:60],n)
sub(r', xcodeVersion: "16\.2"','')
sub(r'addCertificate\(for: auth\.team, session: auth\.session, machineName: "Zenith Signer"\) \{ v,_,e in','addCertificate(for: auth.team, session: auth.session, machineName: "Zenith Signer") { v,e in')
sub(r'fetchAppIDs\(for: auth\.team, session: auth\.session\) \{ v,e in','fetchAppIDs(for: auth.team, session: auth.session) { (v: [ALTAppID]?, e: Error?) in')
sub(r'if !privateKey\.isEmpty \{','if true {')
sub(r'mountPath: mount, preferred: true','mountPath: mount.path, preferred: true')
sub(r'await Minimuxer\.shared\.network\.start\(\)','Task { await Minimuxer.shared.network.start() }')
sub(r'switch await Minimuxer\.shared\.core\.isReady','switch await Minimuxer.shared.core.isReady')
sub(r'(resolveFileName:\s*)\{ _ in',r'\1{ _, _ in')
sub(r'(resolveFileName:\s*)\{ name in',r'\1{ name, _ in')
p.write_text(s)
pathlib.Path('ZenithSigner/RealEngineStore.swift').write_text('''import Foundation\n\nextension AppStore {\n    func checkLoopbackReal() async { loopbackUp = await AltSignMinimuxerEngine.shared.minimuxerReady() }\n    func refresh(app: InstalledApp, password: String) async {\n        isBusy = true; defer { isBusy = false }\n        do { let expiry = try await engine.refresh(app: app, appleID: appleID, password: password); if let i = apps.firstIndex(where: { $0.id == app.id }) { apps[i].expiresAt = expiry; saveApps() }; statusMessage = "تم تجديد التوقيع بنجاح" } catch { statusMessage = error.localizedDescription }\n    }\n}\n''')
print('done')
