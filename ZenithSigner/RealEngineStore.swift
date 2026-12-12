import Foundation

extension AppStore {
    func checkLoopbackReal() async { loopbackUp = await AltSignMinimuxerEngine.shared.minimuxerReady() }
    func refresh(app: InstalledApp, password: String) async {
        
        do { let expiry = try await AltSignMinimuxerEngine.shared.refresh(app: app, appleID: appleID, password: password); if let i = apps.firstIndex(where: { $0.id == app.id }) { apps[i].expiresAt = expiry; save() }; statusMessage = "تم تجديد التوقيع بنجاح" } catch { statusMessage = error.localizedDescription }
    }
}
