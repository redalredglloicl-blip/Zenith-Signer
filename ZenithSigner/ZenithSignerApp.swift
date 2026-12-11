import SwiftUI

@main
struct ZenithSignerApp: App {
    @StateObject private var store = AppStore()

    init() {
        RefreshScheduler.requestAuthorization()
    }

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(store)
                .environment(\.layoutDirection, .rightToLeft)
                .environment(\.locale, Locale(identifier: "ar"))
        }
    }
}
