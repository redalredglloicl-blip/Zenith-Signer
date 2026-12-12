import Foundation

extension AppStore {
    func checkLoopbackReal() async { loopbackUp = await AltSignMinimuxerEngine.shared.minimuxerReady() }
    func refresh(app: InstalledApp, password: String) async {
        
        do { _ = try await AltSignMinimuxerEngine.shared.refresh(app: app, appleID: appleID, password: password); statusMessage = "تم تجديد التوقيع بنجاح" } catch { statusMessage = error.localizedDescription }
    }
}
