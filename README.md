# Zenith Signer

موقّع IPA يعمل على الجهاز نفسه بحساب Apple الخاص بالمالك (مطوّر مجاني)، بواجهة عربية RTL كاملة. كود أصلي بالكامل — لم يُنسخ أي كود من AppleJr / E-Sign أو غيره.

## وعود ثابتة

- **لا تحديث إجباري أبداً**: لن يُحظر استخدام التطبيق بانتظار تحديث.
- **كلمة مرور Apple على الجهاز فقط**: لا تُطلب في أي محادثة، ولا تغادر الجهاز إلا إلى Apple عند المصادقة، وتُحفظ اختيارياً في Keychain هذا الجهاز فقط.
- **وعي بخانات App ID**: التجديد يعيد استخدام نفس الـ Bundle ID فلا يستهلك خانة جديدة، ويُحذَّر بوضوح عند بقاء 0 خانات قبل أي محاولة تستهلك خانة.

## ما هو منفّذ الآن

- واجهة SwiftUI عربية RTL: التطبيقات / التوقيع / الحساب / حول.
- قائمة تطبيقات مثبتة مع تاريخ انتهاء الصلاحية (7 أيام) والأيام المتبقية وزر توقيع/تجديد، بما فيها التجديد الذاتي لـ Zenith Signer نفسه (`com.redmod`).
- تنبيهات تجديد قبل يومين ويوم واحد من الانتهاء.
- استيراد IPA وقراءة الـ Bundle ID والاسم والإصدار الحقيقيين من `Info.plist` داخل الـ IPA (قارئ zip أصلي).
- منطق خانات App ID (`AppIDSlotPolicy`): إعادة استخدام خانة موجودة، أو استهلاك خانة جديدة مع تحذير، أو الحظر عند 0 خانات لـ Bundle ID جديد.
- فحص LocalDevVPN loopback فعلي عبر TCP إلى `10.7.0.1:62078` (usbmuxd).
- استيراد ملف اقتران وضع المطوّر والتحقق منه وحفظه داخل التطبيق.
- حساب Apple على الجهاز + Keychain اختياري.
- سكربت تثبيت أول عبر a-Shell: `scripts/install.sh` (تنزيل/تحقق SHA-256/فحص loopback/خطوات).
- صفحة تثبيت عربية RTL: `docs/index.html` (جاهزة لـ GitHub Pages من مجلد `docs/`).
- بناء IPA غير موقّع عبر GitHub Actions ونشره في Releases مع بصمة SHA-256: `.github/workflows/build-ipa.yml`.

## ما لم يُدمج بعد (بصراحة)

محرك التوقيع الفعلي خلف واجهة `SigningEngine` في `ZenithSigner/Services.swift` لم يُدمج بعد، لذا زر التوقيع/التجديد يتحقق من كل الشروط (الخانات، الاقتران، الحساب، loopback) ثم يفشل برسالة واضحة بدل ادّعاء نجاح كاذب. المراحل الأربع المطلوبة:

1. مصادقة Apple Developer لحساب المالك المجاني (SRP + anisette).
2. شهادة + ملف provisioning + تسجيل App ID بوعي بالخانات.
3. توقيع Mach-O للـ IPA مع تضمين ملف الـ provisioning.
4. التثبيت/التجديد عبر نفق LocalDevVPN loopback (مفاهيم usbmux/lockdown كما في libimobiledevice؛ SideStore يستخدم minimuxer).

### ملاحظة تراخيص

AltSign (من AltStore) وSideStore/minimuxer مرخّصة بـ AGPL-3.0، وlibimobiledevice بـ LGPL. إعادة استخدامها مشروعة فقط مع قبول تبعات تراخيصها على العمل المدمج؛ هذا قرار المالك، لذا لم يُنسخ أو يُربط أي كود خارجي حتى الآن. الكود الحالي أصلي.

## حالة جهاز المالك

- iOS 27.3، خانات App ID المتبقية: **0**.
- يمكن التضحية بـ ZenithTestApp / ZenithSigner التجريبيين إن لزم.
- يُحافَظ على Zenith Studio وE-Sign.
- لذلك يجب أن يعيد أول تثبيت استخدام Bundle ID موجود (`com.redmod`) وألا ينشئ خانة جديدة.

## التثبيت الأول

راجع `docs/index.html` و`scripts/install.sh`. باختصار: فعّل Developer Mode، فعّل LocalDevVPN، وقّع الـ IPA غير الموقّع مرة واحدة بالموقّع الحالي بنفس الـ Bundle ID، ثم افتح Zenith Signer واستورد ملف الاقتران وسجّل الدخول على الجهاز فقط.

- المستودع عام بقرار المالك حتى تعمل صفحة التثبيت وروابط التنزيل، ولا يُعاد خاصاً.

## البناء

```sh
brew install xcodegen
xcodegen generate
xcodebuild -project ZenithSigner.xcodeproj -scheme ZenithSigner -configuration Release -sdk iphoneos CODE_SIGNING_ALLOWED=NO build
```

أو ادفع إلى `main` فيبني GitHub Actions الـ IPA غير الموقّع وينشره في Releases.
# Zenith-Signer
Zenith Signer — موقّع IPA على الجهاز بواجهة عربية RTL، بدون تحديث إجباري أبداً

## صفحة التثبيت

- https://redalredglloicl-blip.github.io/Zenith-Signer/
- معرّف الحزمة: `com.redmod`
- تنزيل آخر IPA: https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa

- المثبّت خطوة بخطوة: https://redalredglloicl-blip.github.io/Zenith-Signer/installer.html
- أمر a-Shell ينزّل IPA بشريط تقدّم ويفتح المثبّت المحلي: `curl -fsSL https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/scripts/install.sh | sh`
