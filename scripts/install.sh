#!/bin/sh
# Zenith Signer — first-install bootstrap for a-Shell.
# Original script. It never asks for your Apple password.
# Sign-in happens only inside the signer app on your device.
#
# Usage (in a-Shell):
#   curl -fsSL <RAW_URL_OF_THIS_SCRIPT> -o install.sh
#   sh install.sh [IPA_URL] [EXPECTED_SHA256]
#
# While the repository is private, raw/release URLs need your GitHub
# sign-in, so pass a download URL you obtained while signed in, or
# copy ZenithSigner-unsigned.ipa into a-Shell's Documents first.
set -eu

IPA_URL="${1:-${ZENITH_IPA_URL:-https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa}}"
EXPECTED_SHA256="${2:-${ZENITH_IPA_SHA256:-}}"
DEST="${HOME}/Documents/ZenithSigner-unsigned.ipa"
mkdir -p "${HOME}/Documents"

echo "Zenith Signer — التثبيت الأول"
echo "لا تحديث إجباري أبداً. لا تُدخل كلمة مرور Apple هنا ولا في أي محادثة."

if [ -n "$IPA_URL" ]; then
  echo "جارٍ تنزيل IPA..."
  curl -fL "$IPA_URL" -o "$DEST"
elif [ -f "$DEST" ]; then
  echo "وجدت IPA موجوداً مسبقاً: $DEST"
else
  echo "لم يُعطَ رابط تنزيل ولم يوجد IPA في Documents." >&2
  echo "نزّل ZenithSigner-unsigned.ipa من إصدارات المستودع (وأنت مسجّل الدخول إلى GitHub) وضعه في مجلد a-Shell Documents، أو مرّر الرابط كوسيط أول." >&2
  exit 1
fi

if [ -n "$EXPECTED_SHA256" ]; then
  echo "جارٍ التحقق من SHA-256..."
  ACTUAL=$(python3 -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$DEST")
  if [ "$ACTUAL" != "$EXPECTED_SHA256" ]; then
    echo "بصمة SHA-256 غير مطابقة! أوقف التثبيت." >&2
    echo "المتوقعة: $EXPECTED_SHA256" >&2
    echo "الفعلية:  $ACTUAL" >&2
    exit 1
  fi
  echo "البصمة مطابقة."
fi

# LocalDevVPN loopback reachability (best effort; python3 ships with a-Shell).
python3 - <<'PY' || true
import socket
s = socket.socket()
s.settimeout(3)
try:
    s.connect(("10.7.0.1", 62078))
    print("LocalDevVPN: متصل (10.7.0.1:62078)")
except Exception:
    print("LocalDevVPN: غير متصل بعد — فعّله قبل التوقيع/التثبيت/التجديد.")
finally:
    s.close()
PY

cat <<'EOF'

الخطوات التالية (التثبيت الأول فقط):
1. فعّل Developer Mode: الإعدادات ← الخصوصية والأمان ← وضع المطوّر، ثم أعد التشغيل.
2. فعّل LocalDevVPN وابقِه متصلاً.
3. وقّع ZenithSigner-unsigned.ipa مرة واحدة بالموقّع الحالي لديك،
   مستخدماً نفس الـ Bundle ID: com.redmod
   - خانات App ID لديك 0: لا تنشئ Bundle ID جديداً.
   - يمكن التضحية بـ ZenithTestApp / ZenithSigner التجريبيين إن لزم.
   - لا تحذف Zenith Studio ولا E-Sign.
4. افتح Zenith Signer، استورد ملف الاقتران، وسجّل الدخول بحساب Apple
   على الجهاز فقط. بعدها يجدّد التطبيق نفسه قبل انتهاء الأيام السبعة
   بنفس الخانة، دون تحديث إجباري أبداً.
EOF

echo "تم. ملف IPA جاهز في: $DEST"
