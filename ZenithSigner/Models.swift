import Foundation

/// Zenith Signer — original code. No forced update, ever:
/// this app never blocks use behind an update prompt.

struct InstalledApp: Identifiable, Codable, Equatable {
    var id: UUID = UUID()
    var name: String
    var bundleID: String
    var version: String
    /// File name of the stored IPA inside Documents/IPAs.
    var ipaFileName: String
    var signedAt: Date?
    var isSelf: Bool = false

    /// Free Apple Developer provisioning profiles live 7 days.
    var expiresAt: Date? {
        guard let signedAt else { return nil }
        return Calendar.current.date(byAdding: .day, value: 7, to: signedAt)
    }

    var daysRemaining: Int? {
        guard let expiresAt else { return nil }
        let seconds = expiresAt.timeIntervalSinceNow
        return Int(ceil(seconds / 86_400))
    }

    var isExpired: Bool {
        guard let expiresAt else { return false }
        return expiresAt < Date()
    }

    /// Refresh is due when less than 2 days remain (or already expired).
    var needsRefresh: Bool {
        guard let daysRemaining else { return true }
        return daysRemaining <= 2
    }
}

/// One App ID registered on the user's free developer team.
struct AppIDSlot: Identifiable, Codable, Equatable {
    var id: String { bundleID }
    var bundleID: String
    var name: String
    var expiresAt: Date?
}

enum SlotDecision: Equatable {
    /// The bundle ID already owns a slot: reuse it, consuming nothing.
    case reuseExisting(bundleID: String)
    /// A free slot exists for a brand-new bundle ID.
    case consumeNewSlot(remainingAfter: Int)
    /// No slots left and this bundle ID is new: signing would fail.
    case blockedNoSlots
}

/// App ID slot awareness for free accounts (10 App IDs / 7 days, 3 active apps).
/// Pure logic, deliberately independent of any signing backend.
enum AppIDSlotPolicy {
    static let freeAccountAppIDLimit = 10
    static let freeAccountActiveAppLimit = 3

    static func decide(bundleID: String, existing: [AppIDSlot], slotsRemaining: Int) -> SlotDecision {
        if existing.contains(where: { $0.bundleID == bundleID }) {
            return .reuseExisting(bundleID: bundleID)
        }
        if slotsRemaining > 0 {
            return .consumeNewSlot(remainingAfter: slotsRemaining - 1)
        }
        return .blockedNoSlots
    }

    static func warning(for decision: SlotDecision) -> String? {
        switch decision {
        case .reuseExisting:
            return nil
        case .consumeNewSlot(let remaining):
            return "سيستهلك هذا التطبيق خانة App ID جديدة. المتبقي بعدها: \(remaining)."
        case .blockedNoSlots:
            return "لا توجد خانات App ID متبقية (0). أعد استخدام Bundle ID موجود أصلاً، أو انتظر انتهاء خانات قديمة، أو احذف تطبيقات اختبارية لا تحتاجها. لن نستهلك خانة جديدة."
        }
    }
}

/// Suggested bundle ID for Zenith Signer itself so self-refresh reuses
/// the same slot forever instead of burning a new one each week.
enum ZenithIdentity {
    static let selfBundleID = "com.redmod"
    static let selfName = "Zenith Signer"
}

typealias SignedApp = InstalledApp
