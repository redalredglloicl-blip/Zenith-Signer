#!/usr/bin/env python3
"""Adapt the pinned siboot/BariStore a-Shell engine (MIT, see
THIRD_PARTY_NOTICES.md in the engine zip) into the Zenith Signer local
installer: Zenith is the default app, updates come from this repository,
and the pairing record is handed to the Zenith app after install.

Usage: patch_engine.py <path-to-cloned-ashell-dir>
Every required anchor must match exactly once or the build fails, so an
upstream change can never silently produce a wrong installer.
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1])
ZENITH_REPO = "redalredglloicl-blip/Zenith-Signer"


def patch(rel, old, new, count=1, required=True):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    found = text.count(old)
    if found != count:
        if required:
            raise SystemExit("anchor %r in %s: found %d, want %d" % (old[:80], rel, found, count))
        print("skip (optional) %s: %r x%d" % (rel, old[:60], found))
        return
    path.write_text(text.replace(old, new), encoding="utf-8")
    print("patched %s: %r" % (rel, old[:60]))


def replace_all(rel, old, new):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    if old in text:
        path.write_text(text.replace(old, new), encoding="utf-8")
        print("replaced all %r in %s" % (old[:60], rel))


# --- identity / self-update source -------------------------------------
patch("siboot/__init__.py", 'REPOSITORY = "FrizzleM/siboot"',
      'REPOSITORY = "%s"' % ZENITH_REPO)
patch("siboot/__init__.py", 'VERSION = "2.3.0"', 'VERSION = "2.3.0-zenith.5"',
      required=False)
for rel in ("build.py", "install.sh"):
    replace_all(rel, "FrizzleM/siboot", ZENITH_REPO)

# --- catalog: Zenith Signer as a first-class, default app --------------
c = "siboot/catalog.py"
patch(c, "SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM = (",
      "ZENITH, SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM = (\n    \"zenith\",")
patch(c, "ALL = (SIDEINSTALLER, SIDESTORE, LIVECONTAINER, MADEIRA, ALTSTORE, CUSTOM)",
      "ALL = (ZENITH, CUSTOM)  # Zenith Signer (com.redmod) is the only offered app; CUSTOM = own IPA")
patch(c, "NAMES = {SIDEINSTALLER:", 'NAMES = {ZENITH: "Zenith Signer", SIDEINSTALLER:')
patch(c, "REPOS = {SIDEINSTALLER:", 'REPOS = {ZENITH: "%s", SIDEINSTALLER:' % ZENITH_REPO)
patch(c, "ASSETS = {SIDEINSTALLER:",
      'ASSETS = {ZENITH: "ZenithSigner-unsigned.ipa", SIDEINSTALLER:')
patch(c, "BUNDLE_IDS = {SIDEINSTALLER:", 'BUNDLE_IDS = {ZENITH: "com.redmod", SIDEINSTALLER:')
patch(c, "URL_SCHEMES = {SIDEINSTALLER:", "URL_SCHEMES = {ZENITH: None, SIDEINSTALLER:")
patch(c, "STEMS = {SIDEINSTALLER:", 'STEMS = {ZENITH: "ZenithSigner", SIDEINSTALLER:')

# --- default selection --------------------------------------------------
for rel in ("siboot/app.py", "siboot/web.py"):
    replace_all(rel, '"app": catalog.SIDEINSTALLER', '"app": catalog.ZENITH')
    replace_all(rel, "build=catalog.SIDEINSTALLER", "build=catalog.ZENITH")

# --- pairing handoff into the Zenith app --------------------------------
# Same placement SideInstaller gets: Library/Application Support/
# rp_pairing_file.plist inside the installed app's container, written
# automatically after install. Zenith reads that path (PairingStore).
patch("siboot/handoff.py", "if build == catalog.SIDEINSTALLER:",
      "if build in (catalog.SIDEINSTALLER, catalog.ZENITH):")

# --- page branding (best effort; flow text stays upstream-tested) -------
replace_all("siboot/web.html", "<title>siboot</title>",
            "<title>Zenith Signer</title>")

print("engine patched for Zenith Signer")


# --- Zenith branding: Arabic RTL, no siboot/SideInstaller/Frizzle shown --
# Internal package name, paths and env vars stay untouched; only
# user-visible strings are rebranded. A `zenith` command alias is added
# next to the internal launcher so users never type the upstream name.
import re as _re

def _brand(rel, pairs):
    path = ROOT / rel
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print("branded", rel)

# Local installer page: Arabic RTL + Zenith identity everywhere visible.
_page = ROOT / "siboot/web.html"
_html = _page.read_text(encoding="utf-8")
_html = _html.replace('<html lang="en">', '<html lang="ar" dir="rtl">')
_html = _html.replace("<title>Zenith Signer</title>",
                      "<title>Zenith Signer — com.redmod</title>")
_html = _html.replace(
    "brand('SibootLogo','siboot',null,'SideInstaller, from a terminal')",
    "brand('SibootLogo','Zenith Signer',null,"
    "'Zenith Signer (com.redmod) — المثبّت المحلي على الجهاز')")
_html = _html.replace("Type siboot in a-Shell", "اكتب zenith في a-Shell")
_html = _html.replace("type siboot", "اكتب zenith")
# Standalone visible words only (identifiers like SibootLogo,
# SideInstallerLogo, by_siboot and asset paths are left alone).
_html = _re.sub(r"(?<![A-Za-z0-9_/.-])siboot(?![A-Za-z0-9_.-])",
                "Zenith Signer", _html)
_html = _re.sub(r"(?<![A-Za-z0-9_/.-])SideInstaller(?![A-Za-z0-9_.-])",
                "Zenith Signer", _html)
_html = _html.replace("FrizzleM", "Zenith Signer")
_html = _html.replace("Frizzle", "Zenith Signer")
_page.write_text(_html, encoding="utf-8")
print("branded siboot/web.html (ar RTL)")

# Terminal / install-line strings.
_brand("install.sh", [
    ('echo "Downloading siboot $VERSION..."',
     'echo "جارٍ تنزيل Zenith Signer (com.redmod) $VERSION..."'),
    ('"siboot %s is installed."', '"Zenith Signer %s مثبّت."'),
    ('echo "siboot can\'t write in $DOCS."',
     'echo "Zenith Signer: تعذّرت الكتابة في $DOCS."'),
    ('echo "Next time, just type siboot."',
     'cp "$DOCS/bin/siboot" "$DOCS/bin/zenith" 2>/dev/null || true\n'
     '    echo "في المرة القادمة اكتب: zenith"'),
    ('echo "Couldn\'t download siboot. Check the internet"',
     'echo "تعذّر تنزيل Zenith Signer. تحقق من الإنترنت"'),
    ("FrizzleM", "Zenith Signer"),
])
_brand("siboot/update.py", [
    ("Downloading siboot", "جارٍ تنزيل Zenith Signer"),
    ("Couldn't update siboot", "تعذّر تحديث Zenith Signer"),
    ("siboot runs from", "Zenith Signer يعمل من"),
    ("FrizzleM", "Zenith Signer"),
])
_brand("siboot/command.py", [
    ("siboot isn't installed yet", "Zenith Signer غير مثبّت بعد"),
    ("https://raw.githubusercontent.com/FrizzleM/siboot/main/ashell/install.sh",
     "https://redalredglloicl-blip.github.io/Zenith-Signer/install.sh"),
    ("FrizzleM", "Zenith Signer"),
])
for _rel in ("siboot/app.py", "siboot/web.py", "siboot/main.py",
             "siboot/launcher.py"):
    _brand(_rel, [
        ('"siboot ', '"Zenith Signer '),
        ("'siboot ", "'Zenith Signer "),
        ('"SideInstaller', '"Zenith Signer'),
        ("'SideInstaller", "'Zenith Signer"),
        ("FrizzleM", "Zenith Signer"),
    ])

# `zenith` command alias: same launcher, Zenith name.
_brand("siboot/update.py", [
    ("os.replace(tmp, command_path())",
     "os.replace(tmp, command_path())\n"
     "    try:\n"
     "        _alias = os.path.join(os.path.dirname(command_path()), 'zenith')\n"
     "        with open(command_path(), encoding='utf-8') as _f:\n"
     "            _src = _f.read()\n"
     "        with open(_alias, 'w', encoding='utf-8') as _f:\n"
     "            _f.write(_src)\n"
     "    except OSError:\n"
     "        pass"),
])
print("zenith branding done: Zenith Signer (com.redmod), ar RTL, default")


# install.sh header comments + remaining visible echoes.
_sh = ROOT / "install.sh"
_text = _sh.read_text(encoding="utf-8")
_text = _text.replace('echo "siboot runs in a-Shell',
                      'echo "Zenith Signer يعمل في a-Shell')
_text = _re.sub(r"(?m)^#.*$",
                lambda m: m.group(0).replace("'siboot update'", "'zenith update'")
                .replace("siboot", "Zenith Signer")
                .replace("BariStore", "Zenith Signer")
                .replace("SideInstaller", "Zenith Signer")
                .replace("FrizzleM", "Zenith Signer"),
                _text)
_sh.write_text(_text, encoding="utf-8")
print("branded install.sh comments")


# Fail the build on any syntax/indentation error in the patched engine.
import compileall as _compileall  # noqa: F401 (compileall gate below)
import sys as _sys
for _py in sorted(ROOT.rglob('*.py')):
    compile(_py.read_text(encoding='utf-8'), str(_py), 'exec')
print("compileall OK: all engine python files compile")


# --- Pairing reliability + functional Arabic steps -----------------------
# Settings must show the same name the page tells the user to tap.
_brand("siboot/pairing/flow.py", [
    ('DISPLAY_NAME = "siboot"', 'DISPLAY_NAME = "Zenith Signer"'),
    ("TRIES = 3", "TRIES = 5"),
    # Clear stale pairing record before announcing: a leftover record
    # from a failed attempt makes Settings reject the code
    # (Wrong code / Connection invalidated). Keep a .bak copy.
    ("ann = announcer.Announcer(state.home(), DISPLAY_NAME,",
     "_stale = record_path()\n"
     "    try:\n"
     "        if os.path.exists(_stale):\n"
     "            os.replace(_stale, _stale + '.bak')\n"
     "    except OSError:\n"
     "        pass\n"
     "    ann = announcer.Announcer(state.home(), DISPLAY_NAME,"),
])
# Wrong-code status stays prefixed (page JS checks startsWith).
_brand("siboot/app.py", [
    ("Wrong code. New code in Picture in Picture.",
     "Wrong code — رمز خاطئ: أدخل الرمز الجديد من PiP فقط، ولا تعيد القديم"),
    ("Connection invalidated", "Connection invalidated — انقطع الاتصال: أبقِ PiP ظاهرة وLocalDevVPN/WireGuard متصلاً ثم أعد الاقتران"),
])
# Functional Arabic steps on the real controls (not a guide page):
# 1 Setup (VPN/loopback card) 2 Pair (popup+PiP) 3 Account (Apple ID)
# 4 Sign + 5 Install (install button/progress). Code stays LTR in RTL.
_brand("siboot/web.html", [
    (".bigcode {", ".bigcode { direction:ltr; unicode-bidi:isolate;"),
    ("'Pair this iPhone'", "'الخطوة ٢: الاقتران Pair — هذا iPhone'"),
    ("'Open Settings on this iPhone'",
     "'الخطوة ١ الإعداد: وصّل LocalDevVPN أو نفق WireGuard المحلي، ثم افتح الإعدادات Settings — أبقِ نافذة PiP ظاهرة ولا تغلق a-Shell'"),
    ("'General, then VPN & Device Management'",
     "'عام General ثم VPN وإدارة الجهاز VPN & Device Management'"),
    ("'Under Developer Mode, tap Pair with Zenith Signer'",
     "'في وضع المطوّر Developer Mode اضغط Pair with Zenith Signer'"),
    ("'Enter the code below'",
     "'أدخل الرمز التالي كما يظهر من اليسار إلى اليمين — إذا ظهر Wrong code انتظر الرمز الجديد في PiP'"),
    ("sectionTitle('Apple ID')", "sectionTitle('الخطوة ٣: الحساب Account — Apple ID')"),
    ("'My apps'", "'تطبيقاتي'"),
    ("'Tools'", "'الأدوات'"),
    ("'About'", "'حول Zenith Signer'"),
])
print("pairing reliability + functional Arabic steps done")
for _py in sorted(ROOT.rglob('*.py')):
    compile(_py.read_text(encoding='utf-8'), str(_py), 'exec')
print("compileall OK after pairing patch")

_brand("install.sh", [
    ('echo "جارٍ تنزيل Zenith Signer (com.redmod) $VERSION..."',
     'echo "Zenith Signer (com.redmod) — الخطوات: ١ الإعداد Setup ٢ الاقتران Pair ٣ الحساب Account ٤ التوقيع Sign ٥ التثبيت Install"\n    echo "جارٍ تنزيل Zenith Signer (com.redmod) $VERSION..."'),
])
print("terminal Arabic steps done")


# --- Host visibility in Settings > Other Devices ------------------------
# Announcement is mDNS over Wi-Fi (LocalDevVPN loopback reaches nothing
# for discovery). Upstream DEFAULT used only 3 of 11 proven ways; use
# every proven Wi-Fi way so one blocked path cannot hide the host, and
# announce fast for the whole pairing wait. Fresh identity per run is
# already upstream; stale record was cleared above.
_brand("siboot/pairing/ways.py", [
    ('DEFAULT = ("uni-wifi", "bc-subnet", "uni6")',
     'DEFAULT = ("uni-wifi", "uni-wifi-5353", "uni-wifi-srcbound", '
     '"uni-wifi-connect", "bc-subnet", "bc-5353", "bc-subnet-srcbound", '
     '"bc-subnet-connect", "bc-subnet-boundif", "uni6", "uni6-global")'),
])
_brand("siboot/pairing/announcer.py", [
    ("FAST_FOR = 30.0", "FAST_FOR = 600.0"),
])
_brand("siboot/web.html", [
    ("'في وضع المطوّر Developer Mode اضغط Pair with Zenith Signer'",
     "'في وضع المطوّر Developer Mode ابحث تحت Other Devices عن Zenith Signer واضغطه — لا تضغط SideInstaller القديم المقترن. إذا لم يظهر: تأكد أن Wi-Fi متصل فعلاً (الإعلان عبر Wi-Fi لا عبر VPN) ثم اخرج من الصفحة وعد إليها'"),
])
print("mDNS host visibility done: all proven ways, fast announce")
for _py in sorted(ROOT.rglob('*.py')):
    compile(_py.read_text(encoding='utf-8'), str(_py), 'exec')
print("compileall OK after mDNS patch")
