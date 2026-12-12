import Foundation

extension AppStore {
    func checkLoopbackReal() async { loopbackUp = await AltSignMinimuxerEngine.shared.minimuxerReady() }
    func refresh(app: InstalledApp, password: String) async {
        isBusy = true; defer { isBusy = false }
        do { let expiry = try await engine.refresh(app: app, appleID: appleID, password: password); if let i = apps.firstIndex(where: { $0.id == app.id }) { apps[i].expiresAt = expiry; saveApps() }; statusMessage = "تم تجديد التوقيع بنجاح" } catch { statusMessage = error.localizedDescription }
    }
}
