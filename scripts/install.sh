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
  # a-Shell: `open` opens FILES in other apps, it does not open URLs.
  # The URL command is `openurl`, and `internalbrowser` opens the URL in
  # a-Shell's own browser window, so this terminal (and the local server
  # below) keeps running instead of being suspended in the background.
  # Serve + open from ONE foreground python3 process: a backgrounded
  # `python3 -m http.server ... &` never reliably returns in a-Shell, so
  # the old script hung at [4/4] before it could open anything.
  python3 -u - "$BASE" <<'PY'
import functools
import http.server
import os
import subprocess
import sys
import threading
import time
import urllib.request

base = sys.argv[1]


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = None
for port in range(8765, 8786):
    try:
        server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", port), functools.partial(Handler, directory=base))
        break
    except OSError:
        continue
if server is None:
    print("تعذّر بدء الخادم المحلي على أي منفذ 8765-8785.")
    sys.exit(1)

url = "http://127.0.0.1:%d/installer.html" % server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()

# Do not open the browser before the server actually answers.
for _ in range(40):
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            if response.status == 200:
                break
    except Exception:
        time.sleep(0.25)

print("  " + url, flush=True)
opened = False
attempts = [
    (["internalbrowser", url], None),
    (["openurl", url], dict(os.environ, BROWSER="internalbrowser")),
    (["openurl", url], None),
]
for command, env in attempts:
    try:
        if subprocess.run(command, env=env, timeout=15).returncode == 0:
            opened = True
            break
    except Exception:
        continue
if opened:
    print("✓ فُتحت صفحة المثبّت في متصفح a-Shell.", flush=True)
else:
    print("افتح هذا الرابط يدوياً في متصفح a-Shell: " + url, flush=True)
print("أبقِ a-Shell مفتوحاً حتى ينتهي التثبيت، ثم اضغط Ctrl-C لإيقاف الخادم.", flush=True)
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    server.shutdown()
    server.server_close()
PY
else
  echo "  افتح الملف: $PAGE"
fi
echo ""
echo "تذكير: كلمة مرور Apple تُدخل فقط داخل تطبيق Zenith Signer على جهازك."
