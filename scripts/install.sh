#!/bin/sh
# Zenith Signer (com.redmod) installer v3 - first-install flow for a-Shell.
# Downloads the unsigned IPA, then opens the installer page:
#   Setup -> Pair -> Account -> Sign -> Install
# It never asks for your Apple password. Sign-in happens only inside
# the Zenith Signer app on your device.
# Usage: curl -fsSL https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/scripts/install.sh?v=3 | sh
set -eu
IPA_URL="${1:-${ZENITH_IPA_URL:-https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa}}"
PAGE_URL="https://redalredglloicl-blip.github.io/Zenith-Signer/installer.html"
INSTALLER_URL="https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/docs/installer.html"
BASE="${HOME}/Documents/ZenithSigner"
mkdir -p "$BASE"
IPA="$BASE/ZenithSigner-unsigned.ipa"
PAGE="$BASE/installer.html"
PAIRING="$BASE/pairing.mobiledevicepairing"
echo ""
echo "  Zenith Signer - com.redmod (installer v3)"
echo "  موقّع IPA على الجهاز · بدون تحديث إجباري أبداً"
echo ""
echo "[1/4] جارٍ تنزيل ZenithSigner-unsigned.ipa ..."
curl -fL --progress-bar "$IPA_URL" -o "$IPA"
echo "✓ اكتمل التنزيل: $IPA"
if [ -f "$PAIRING" ]; then
  echo "✓ ملف الاقتران محفوظ مسبقاً: $PAIRING"
else
  echo "• ملف الاقتران غير موجود بعد — ستختاره وتحفظه في خطوة Pair:"
  echo "  $PAIRING"
fi
echo "[2/4] جارٍ تجهيز صفحة المثبّت ..."
curl -fsSL "$INSTALLER_URL" -o "$PAGE" || echo "تعذّر تنزيل نسخة الصفحة المحلية، لا مشكلة."
echo "✓ نسخة الصفحة المحلية: $PAGE"
echo "[3/4] فحص اتصال LocalDevVPN (اختياري) ..."
python3 - <<'PY' || true
import socket
s = socket.socket(); s.settimeout(3)
try:
    s.connect(("10.7.0.1", 62078)); print("✓ LocalDevVPN متصل (10.7.0.1:62078)")
except Exception:
    print("• LocalDevVPN غير متصل بعد — فعّله قبل التوقيع/التثبيت/التجديد.")
finally:
    s.close()
PY
echo "[4/4] فتح صفحة المثبّت الآن (v3) ..."
echo "  $PAGE_URL"
echo "إذا لم تُفتح الصفحة تلقائياً، انسخ الرابط أعلاه وافتحه في متصفح a-Shell."
# v3 approach: no local HTTP server, no background job, no python
# subprocess/threading - all of those hung at [4/4] on device.
# The installer page is a static guide with no local manifest/IPA link,
# so open the hosted copy of the same docs/installer.html directly with
# a-Shell's own browser command. `open` opens files, not URLs;
# `internalbrowser` opens a URL in a-Shell's browser window and
# `openurl` is the fallback (Safari). The script then exits cleanly
# instead of leaving a server running in the terminal.
internalbrowser "$PAGE_URL" || openurl "$PAGE_URL" || true
echo "✓ انتهى السكربت. تابع الخطوات في صفحة المثبّت: Setup ← Pair ← Account ← Sign ← Install"
echo "تذكير: كلمة مرور Apple تُدخل فقط داخل تطبيق Zenith Signer على جهازك."
