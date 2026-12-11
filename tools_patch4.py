import os, pathlib, re
R = pathlib.Path('.')
for p in R.rglob('*'):
    if not p.is_file() or '.git' in p.parts or p.name == 'tools_patch4.py':
        continue
    if p.suffix.lower() not in {'.swift','.yml','.yaml','.md','.html','.sh','.plist','.txt'}:
        continue
    s = p.read_text(encoding='utf-8', errors='ignore')
    o = s
    s = s.replace('com.zenith.signer', 'com.redmod').replace('com.zenith', 'com.redmod')
    if s != o:
        p.write_text(s, encoding='utf-8')
        print('bundle fixed', p)
p = R / 'scripts' / 'install.sh'
s = p.read_text(encoding='utf-8')
s = s.replace('IPA_URL="${1:-${ZENITH_IPA_URL:-}}"', 'IPA_URL="${1:-${ZENITH_IPA_URL:-https://github.com/redalredglloicl-blip/Zenith-Signer/releases/latest/download/ZenithSigner-unsigned.ipa}}"')
lines = [ln for ln in s.splitlines() if 'repo is private' not in ln and 'المستودع خاص' not in ln]
s = '\n'.join(lines) + '\n'
p.write_text(s, encoding='utf-8')
os.chmod(p, 0o755)
p = R / '.github' / 'workflows' / 'build-ipa.yml'
s = p.read_text(encoding='utf-8')
s = s.replace('macos-14', 'macos-latest')
p.write_text(s, encoding='utf-8')
p = R / 'docs' / 'index.html'
s = p.read_text(encoding='utf-8')
if 'a-Shell' not in s:
    extra = '''<h2>على الآيفون نفسه</h2>
<p>ثبّت <b>a-Shell</b> من App Store، ثم الصق في الطرفية:</p>
<code>curl -fsSL https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/scripts/install.sh | bash</code>
<p>أو نزّل IPA أعلاه وافتحه في SideStore/AltStore ووقّعه بحسابك. بعد التثبيت فعّل وضع المطوّر ووثّق الشهادة من الإعدادات.</p>
'''
    s = s.replace('</main>', extra + '</main>')
    p.write_text(s, encoding='utf-8')
print('patch4 ok')
