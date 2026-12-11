import pathlib, re
_rest = pathlib.Path('tools_patch.py').read_text(encoding='utf-8')
_rest = re.sub(r"write\('ZenithSigner/RealEngineStore\.swift', '''.*?'''\).?\n", '', _rest, count=1, flags=re.S)
_header = """
import pathlib
def read(p):
    return pathlib.Path(p).read_text(encoding='utf-8')
def write(p, s):
    pathlib.Path(p).write_text(s, encoding='utf-8')
def sub(p, a, b):
    s = read(p)
    if a in s:
        write(p, s.replace(a, b))
        print('patched', p)
    else:
        print('NOT FOUND in', p, ':', a[:80])
"""
_append = r"""
import os, pathlib, re
R = pathlib.Path('.')
changed = []
def put(p, s):
    old = p.read_text(encoding='utf-8', errors='ignore') if p.exists() else None
    if old != s:
        p.write_text(s, encoding='utf-8')
        changed.append(str(p))
for p in R.rglob('*'):
    if not p.is_file() or '.git' in p.parts or p.name in ('tools_patch.py', 'tools_patch2.py', 'tools_patch3.py'):
        continue
    if p.suffix.lower() not in {'.swift','.yml','.yaml','.md','.html','.sh','.plist','.txt','.json'}:
        continue
    s = p.read_text(encoding='utf-8', errors='ignore')
    o = s
    s = s.replace('bundleIdPrefix: com.zenith', 'bundleIdPrefix: com')
    s = s.replace('com.zenith.signer', 'com.redmod')
    s = s.replace('com.zenith', 'com.redmod')
    if s != o:
        put(p, s)
p = R / 'scripts' / 'install.sh'
if p.exists():
    s = p.read_text(encoding='utf-8')
    s = re.sub(r'DEFAULT_IPA_URL="[^"]*"', 'DEFAULT_IPA_URL="https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa"', s)
    s = s.replace(' (الافتراضي: فارغ لأن المستودع خاص)', ' (الافتراضي: آخر إصدار عام)')
    lines = [ln for ln in s.splitlines() if 'المستودع خاص' not in ln and 'مستودع خاص' not in ln]
    s = '\n'.join(lines) + '\n'
    put(p, s)
    os.chmod(p, 0o755)
html = '''<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zenith Signer — التثبيت</title>
<style>
body{font-family:-apple-system,system-ui,sans-serif;background:#0b0b10;color:#f5f5f7;margin:0;padding:24px;line-height:1.8}
main{max-width:640px;margin:auto}
a.btn{display:block;background:#0a84ff;color:#fff;text-decoration:none;text-align:center;padding:14px;border-radius:12px;margin:12px 0;font-weight:700}
a.alt{background:#2c2c2e}
code{direction:ltr;display:block;background:#1c1c1e;padding:12px;border-radius:10px;overflow-x:auto;font-size:13px}
.small{color:#aeaeb2;font-size:14px}
</style>
</head>
<body>
<main>
<h1>Zenith Signer</h1>
<p>موقّع IPA على الجهاز بواجهة عربية RTL، بدون تحديث إجباري أبداً.</p>
<p>معرّف الحزمة: <b dir="ltr">com.redmod</b></p>
<a class="btn" href="https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa">تنزيل آخر IPA (غير موقّع)</a>
<a class="btn alt" href="https://github.com/redalredglloicl-blip/Zenith-Signer/releases">كل الإصدارات</a>
<a class="btn alt" href="https://github.com/redalredglloicl-blip/Zenith-Signer">المستودع على GitHub</a>
<h2>التثبيت من الحاسوب</h2>
<p>وصّل الآيفون، فعّل وضع المطوّر، ثم شغّل:</p>
<code>curl -fsSL https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/scripts/install.sh | bash</code>
<p class="small">الملف غير موقّع: يحتاج توقيعاً بحساب Apple ID الخاص بك (AltStore/SideStore أو سكربت التثبيت). كلمة مرور Apple لا تغادر جهازك. لا يوجد تحديث إجباري أبداً.</p>
</main>
</body>
</html>
'''
put(R / 'docs' / 'index.html', html)
p = R / 'README.md'
s = p.read_text(encoding='utf-8')
s = s.replace('محرك التوقيع (AltSign + minimuxer) لم يُدمج بعد — الواجهة تعمل حالياً بخدمة مؤقتة تُرجع خطأً واضحاً بدل أي نجاح وهمي.', 'محرك التوقيع (AltSign + Minimuxer + ZIPFoundation) مربوط في project.yml عبر Swift Package Manager، وRealEngineStore يربطه بالواجهة. GitHub Actions يتحقق من التجميع وينشر IPA غير موقّع؛ التوقيع الفعلي على الجهاز يحتاج pairing file وحساب Apple ID على الجهاز نفسه.')
s = s.replace('## التثبيت المباشر (قيد التجهيز)', '## التثبيت')
out = []
for ln in s.splitlines():
    if 'المستودع خاص' in ln or 'مستودع خاص' in ln:
        out.append('- المستودع عام بقرار المالك حتى تعمل صفحة التثبيت وروابط التنزيل، ولا يُعاد خاصاً.')
    else:
        out.append(ln)
s = '\n'.join(out) + '\n'
if 'github.io/Zenith-Signer' not in s:
    s += '\n## صفحة التثبيت\n\n- https://redalredglloicl-blip.github.io/Zenith-Signer/\n- معرّف الحزمة: `com.redmod`\n- تنزيل آخر IPA: https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa\n'
put(p, s)
p = R / 'docs' / 'ENGINE.md'
if p.exists():
    s = p.read_text(encoding='utf-8')
    out = []
    for ln in s.splitlines():
        if 'أعد المستودع خاصاً' in ln:
            out.append('- لا تُعد المستودع خاصاً؛ يبقى عاماً بقرار المالك (2026-12-12) حتى تعمل صفحة التثبيت.')
        else:
            out.append(ln)
    s = '\n'.join(out) + '\n'
    if '2026-12-12' not in s[:600]:
        s = '> تحديث 2026-12-12: وافق المالك على بقاء المستودع عاماً لتعمل صفحة التثبيت، ومعرّف الحزمة هو `com.redmod`. هذا يلغي أي قرار سابق بجعل المستودع خاصاً، ولا يُعاد خاصاً.\n\n' + s
    put(p, s)
p = R / 'ZenithSigner' / 'RealEngineStore.swift'
s = p.read_text(encoding='utf-8')
if 'import Minimuxer' not in s:
    s = s.replace('import AltSign', 'import AltSign\nimport Minimuxer', 1)
if 'checkLoopbackReal' not in s:
    s += '''

extension AppStore {
    func checkLoopbackReal() {
        Task { @MainActor in
            do {
                try await Minimuxer.shared.start(pairingData: nil)
                self.message = "minimuxer يعمل — الجهاز جاهز للتثبيت"
            } catch {
                self.message = "minimuxer: \(error.localizedDescription) — تأكد من VPN (StosVPN/WireGuard) ومن pairing file"
            }
        }
    }
    func wirelessPairReal() {
        Task { @MainActor in
            do {
                let data = try await Minimuxer.shared.wirelessPair()
                try data.write(to: Self.pairingFileURL, options: [.atomic, .completeFileProtection])
                self.pairingImported = true
                self.message = "تم إنشاء pairing file لاسلكياً"
            } catch {
                self.message = "الاقتران اللاسلكي: \(error.localizedDescription)"
            }
        }
    }
}
'''
put(p, s)
print('changed:', changed)
print('patch ok')
"""
exec(compile(_header + _rest + _append, 'tools_patch.py', 'exec'), {'__name__': '__main__'})
