import SwiftUI
import UniformTypeIdentifiers

struct ContentView: View {
    @EnvironmentObject private var store: AppStore
    @State private var password: String = ""

    var body: some View {
        TabView {
            AppsView(password: $password)
                .tabItem { Label("التطبيقات", systemImage: "square.grid.2x2") }
            SignView(password: $password)
                .tabItem { Label("التوقيع", systemImage: "signature") }
            AccountView(password: $password)
                .tabItem { Label("الحساب", systemImage: "person.crop.circle") }
            AboutView()
                .tabItem { Label("حول", systemImage: "info.circle") }
        }
        .environment(\.layoutDirection, .rightToLeft)
        .environment(\.locale, Locale(identifier: "ar"))
        .alert("Zenith Signer", isPresented: Binding(
            get: { store.statusMessage != nil },
            set: { if !$0 { store.statusMessage = nil } }
        )) {
            Button("حسناً", role: .cancel) { store.statusMessage = nil }
        } message: {
            Text(store.statusMessage ?? "")
        }
        .task { await store.checkLoopbackReal() }
    }
}

private func expiryText(for app: InstalledApp) -> String {
    guard let expiresAt = app.expiresAt, let days = app.daysRemaining else {
        return "لم يُوقَّع بعد"
    }
    let formatter = DateFormatter()
    formatter.locale = Locale(identifier: "ar")
    formatter.dateStyle = .medium
    if app.isExpired { return "انتهت الصلاحية في \(formatter.string(from: expiresAt))" }
    return "ينتهي في \(formatter.string(from: expiresAt)) (متبقٍ \(days) يوم)"
}

struct AppsView: View {
    @EnvironmentObject private var store: AppStore
    @Binding var password: String

    var body: some View {
        NavigationStack {
            List {
                Section {
                    HStack {
                        Image(systemName: store.loopbackUp == true ? "checkmark.circle.fill" : "exclamationmark.triangle.fill")
                            .foregroundColor(store.loopbackUp == true ? .green : .orange)
                        Text(store.loopbackUp == true
                             ? "LocalDevVPN متصل (10.7.0.1)"
                             : "LocalDevVPN غير متصل — فعّله قبل التوقيع أو التجديد")
                        Spacer()
                        Button("فحص") { Task { await store.checkLoopbackReal() } }
                    }
                    HStack {
                        Text("خانات App ID المتبقية")
                        Spacer()
                        Text("\(store.slotsRemaining)")
                            .foregroundColor(store.slotsRemaining == 0 ? .red : .primary)
                            .bold()
                    }
                    if store.slotsRemaining == 0 {
                        Text("تحذير: لا توجد خانات متبقية. التجديد يعيد استخدام نفس الـ Bundle ID فلا يستهلك خانة، لكن أي تطبيق جديد بـ Bundle ID جديد سيُرفض حتى تنتهي خانات قديمة.")
                            .font(.footnote)
                            .foregroundColor(.red)
                    }
                }
                Section("التطبيقات المثبتة") {
                    ForEach(store.apps) { app in
                        VStack(alignment: .leading, spacing: 6) {
                            HStack {
                                Text(app.name).bold()
                                if app.isSelf {
                                    Text("هذا التطبيق")
                                        .font(.caption)
                                        .padding(.horizontal, 6)
                                        .background(Color.blue.opacity(0.2))
                                        .cornerRadius(6)
                                }
                                Spacer()
                                Text("v\(app.version)").foregroundColor(.secondary)
                            }
                            Text(app.bundleID)
                                .font(.caption)
                                .foregroundColor(.secondary)
                                .environment(\.layoutDirection, .leftToRight)
                            Text(expiryText(for: app))
                                .font(.footnote)
                                .foregroundColor(app.needsRefresh ? .orange : .secondary)
                            if let warning = AppIDSlotPolicy.warning(for: store.decision(for: app.bundleID)), !app.isSelf {
                                Text(warning).font(.footnote).foregroundColor(.red)
                            }
                            HStack {
                                Button(app.isSelf ? "تجديد ذاتي" : "توقيع / تجديد") {
                                    Task { await store.refresh(app, password: password) }
                                }
                                .buttonStyle(.borderedProminent)
                                if !app.isSelf {
                                    Button("حذف", role: .destructive) { store.remove(app) }
                                        .buttonStyle(.bordered)
                                }
                            }
                        }
                        .padding(.vertical, 4)
                    }
                }
            }
            .navigationTitle("Zenith Signer")
        }
    }
}

struct SignView: View {
    @EnvironmentObject private var store: AppStore
    @Binding var password: String
    @State private var importingIPA = false

    var body: some View {
        NavigationStack {
            Form {
                Section("استيراد IPA") {
                    Button {
                        importingIPA = true
                    } label: {
                        Label("اختيار ملف IPA", systemImage: "doc.badge.plus")
                    }
                    Text("يقرأ Zenith Signer الـ Bundle ID الحقيقي من داخل الـ IPA، فإذا كانت له خانة App ID موجودة أصلاً أعاد استخدامها دون استهلاك خانة جديدة.")
                        .font(.footnote).foregroundColor(.secondary)
                }
                Section("قبل التوقيع") {
                    Label("فعّل وضع المطوّر (Developer Mode) في الإعدادات", systemImage: "hammer")
                    Label("فعّل LocalDevVPN وابقِه متصلاً أثناء التثبيت والتجديد", systemImage: "network")
                    Label("استورد ملف الاقتران من تبويب الحساب", systemImage: "link")
                    Label("سجّل الدخول بحساب Apple الخاص بك على هذا الجهاز فقط", systemImage: "person.crop.circle.badge.checkmark")
                }
                Section {
                    Text("التجديد الذاتي: يُجدَّد Zenith Signer نفسه قبل انتهاء الأيام السبعة بنفس الـ Bundle ID (\(ZenithIdentity.selfBundleID))، مع تنبيهات قبل يومين ويوم واحد من الانتهاء.")
                        .font(.footnote).foregroundColor(.secondary)
                }
            }
            .navigationTitle("التوقيع")
            .fileImporter(isPresented: $importingIPA,
                          allowedContentTypes: [.data]) { result in
                switch result { case .success(let url): store.importIPA(from: url); case .failure: store.statusMessage = "تعذّر اختيار الملف. اختر ملف .ipa الأصلي وحاول مرة أخرى." }
            }
        }
    }
}

struct AccountView: View {
    @EnvironmentObject private var store: AppStore
    @Binding var password: String
    @State private var rememberPassword = false
    @State private var importingPairing = false

    var body: some View {
        NavigationStack {
            Form {
                Section("حساب Apple (على الجهاز فقط)") {
                    TextField("Apple ID", text: $store.appleID)
                        .textContentType(.username)
                        .autocapitalization(.none)
                        .environment(\.layoutDirection, .leftToRight)
                    SecureField("كلمة المرور", text: $password)
                        .textContentType(.password)
                        .environment(\.layoutDirection, .leftToRight)
                    Toggle("حفظ كلمة المرور في Keychain هذا الجهاز", isOn: $rememberPassword)
                    Button("حفظ") {
                        store.save()
                        if rememberPassword && !store.appleID.isEmpty {
                            KeychainStore.savePassword(password, account: store.appleID)
                        }
                        store.statusMessage = "حُفظ الحساب على هذا الجهاز فقط. لا تشارك كلمة المرور في أي محادثة أبداً."
                    }
                    Text("تسجيل الدخول يتم على جهازك فقط. لا يُطلب منك إرسال كلمة المرور في أي محادثة، ولا تغادر الجهاز إلا إلى خوادم Apple عند المصادقة.")
                        .font(.footnote).foregroundColor(.secondary)
                }
                Section("خانات App ID") {
                    Stepper("المتبقية: \(store.slotsRemaining)", value: $store.slotsRemaining, in: 0...10)
                        .onChange(of: store.slotsRemaining) { _ in store.save() }
                    if store.slots.isEmpty {
                        Text("لا توجد خانات مسجلة محلياً بعد.").foregroundColor(.secondary)
                    }
                    ForEach(store.slots) { slot in
                        VStack(alignment: .leading) {
                            Text(slot.name)
                            Text(slot.bundleID).font(.caption).foregroundColor(.secondary)
                                .environment(\.layoutDirection, .leftToRight)
                        }
                    }
                }
                Section("الاقتران ووضع المطوّر") {
                    HStack {
                        Text("ملف الاقتران")
                        Spacer()
                        Text(store.pairingImported ? "مستورد" : "غير مستورد")
                            .foregroundColor(store.pairingImported ? .green : .orange)
                    }
                    Button("استيراد ملف الاقتران") { importingPairing = true }
                    Text("فعّل Developer Mode من: الإعدادات ← الخصوصية والأمان ← وضع المطوّر، ثم أعد تشغيل الجهاز. ملف الاقتران يُولَّد مرة واحدة بأداة اقتران على كمبيوتر أو عبر a-Shell، ويُحفظ داخل التطبيق.")
                        .font(.footnote).foregroundColor(.secondary)
                }
            }
            .navigationTitle("الحساب")
            .fileImporter(isPresented: $importingPairing, allowedContentTypes: [.data]) { result in
                if case .success(let url) = result { store.importPairing(from: url) }
            }
            .onAppear {
                if password.isEmpty, !store.appleID.isEmpty,
                   let saved = KeychainStore.password(account: store.appleID) {
                    password = saved
                    rememberPassword = true
                }
            }
        }
    }
}

struct AboutView: View {
    var body: some View {
        NavigationStack {
            List {
                Section("Zenith Signer") {
                    Text("الإصدار 1.0.0")
                    Text("موقّع IPA يعمل على الجهاز نفسه بحساب Apple الخاص بك (مطوّر مجاني)، عبر LocalDevVPN وملف اقتران وضع المطوّر.")
                }
                Section("وعدنا") {
                    Label("لا تحديث إجباري أبداً — لن يُحظر استخدام التطبيق بانتظار تحديث.", systemImage: "checkmark.shield")
                    Label("كلمة مرور Apple تبقى على جهازك ولا تُطلب في المحادثات.", systemImage: "lock.shield")
                    Label("التجديد يعيد استخدام نفس خانة App ID فلا يحرق خانات جديدة.", systemImage: "arrow.triangle.2.circlepath")
                }
            }
            .navigationTitle("حول")
        }
    }
}
