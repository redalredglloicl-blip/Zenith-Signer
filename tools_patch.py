import pathlib
p = pathlib.Path("ZenithSigner/Engine.swift")
t = p.read_text()
repls = [
    ("let session = try await authenticate(appleID: appleID, password: password)\n        let team = try await fetchTeam(session: session)", "let auth = try await authenticate(appleID: appleID, password: password)\n        let session = auth.session\n        let team = try await fetchTeam(account: auth.account, session: session)"),
    ("private func authenticate(appleID: String, password: String) async throws -> ALTAppleAPISession {", "private func authenticate(appleID: String, password: String) async throws -> (account: ALTAccount, session: ALTAppleAPISession) {"),
    ("completionHandler: { _, session, error in\n                if let session { continuation.resume(returning: session) }", "completionHandler: { account, session, error in\n                if let account, let session { continuation.resume(returning: (account: account, session: session)) }"),
    ("private func fetchTeam(session: ALTAppleAPISession) async throws -> ALTTeam {", "private func fetchTeam(account: ALTAccount, session: ALTAppleAPISession) async throws -> ALTTeam {"),
    ("ALTAppleAPI.shared.fetchTeams(for: session) { teams, error in", "ALTAppleAPI.shared.fetchTeams(for: account, session: session) { teams, error in"),
    ("ALTAppleAPI.shared.fetchDevices(for: team, session: session) { devices, error in", "ALTAppleAPI.shared.fetchDevices(for: team, types: [.iphone], session: session) { devices, error in"),
    ("ALTAppleAPI.shared.fetchProvisioningProfile(for: appID, team: team, session: session) { profile, error in", "ALTAppleAPI.shared.fetchProvisioningProfile(for: appID, deviceType: .iphone, team: team, session: session, completionHandler: { profile, error in"),
]
for old, new in repls:
    assert t.count(old) == 1, (old, t.count(old))
    t = t.replace(old, new)
# close the explicit completionHandler parenthesis in fetchProfile
old = "else { continuation.resume(throwing: error ?? EngineError.message(\"تعذر جلب ملف التوفير.\")) }\n            }\n        }"
new = "else { continuation.resume(throwing: error ?? EngineError.message(\"تعذر جلب ملف التوفير.\")) }\n            })\n        }"
assert t.count(old) == 1, t.count(old)
t = t.replace(old, new)
p.write_text(t)
print("patched signatures OK")
