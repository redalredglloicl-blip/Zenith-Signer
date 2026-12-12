#!/bin/sh
# Zenith Signer (com.redmod) — original first-install flow for a-Shell / macOS.
# Downloads the unsigned IPA with a progress bar, saves the pairing file
# location, then opens a local installer page:
#   Setup -> Pair -> Account -> Sign -> Install
# It never asks for your Apple password. Sign-in happens only inside
# the Zenith Signer app on your device.
# Usage: curl -fsSL https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/scripts/install.sh | sh
set -eu
IPA_URL="${1:-${ZENITH_IPA_URL:-https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa}}"
INSTALLER_URL="https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/docs/installer.html"
BASE="${HOME}/Documents/ZenithSigner"
mkdir -p "$BASE"
IPA="$BASE/ZenithSigner-unsigned.ipa"
PAGE="$BASE/installer.html"
PAIRING="$BASE/pairing.mobiledevicepairing"
echo ""
echo "  ✦ Zenith Signer — com.redmod"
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
echo "[2/4] جارٍ تجهيز صفحة المثبّت المحلية ..."
curl -fsSL "$INSTALLER_URL" -o "$PAGE" || echo "تعذّر تنزيل الصفحة؛ افتح: https://redalredglloicl-blip.github.io/Zenith-Signer/installer.html"
echo "✓ الصفحة المحلية: $PAGE"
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
echo "[4/4] فتح المثبّت: Setup ← Pair ← Account ← Sign ← Install"
if command -v python3 >/dev/null 2>&1; then
  (cd "$BASE" && python3 -m http.server 8765 >/dev/null 2>&1 &)
  sleep 1
  echo "  http://127.0.0.1:8765/installer.html"
  if command -v open >/dev/null 2>&1; then
    open "http://127.0.0.1:8765/installer.html" || true
  fi
else
  echo "  افتح الملف: $PAGE"
fi
echo ""
echo "تذكير: كلمة مرور Apple تُدخل فقط داخل تطبيق Zenith Signer على جهازك."
