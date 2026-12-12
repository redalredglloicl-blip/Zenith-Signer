import pathlib
p = pathlib.Path('docs/index.html')
s = p.read_text(encoding='utf-8')
if 'installer.html' not in s:
    s = s.replace('<a class="btn ghost" href="#steps">خطوات التثبيت</a>', '<a class="btn ghost" href="installer.html">فتح المثبّت خطوة بخطوة</a><a class="btn ghost" href="#steps">خطوات التثبيت</a>')
    s = s.replace('في a-Shell على الآيفون، أو في الطرفية على الحاسوب مع توصيل الجهاز — انسخ والصق:', 'في a-Shell على الآيفون: الأمر ينزّل IPA بشريط تقدّم، يحفظ موضع ملف الاقتران، ثم يفتح صفحة مثبّت محلية (Setup ← Pair ← Account ← Sign ← Install). انسخ والصق:')
    p.write_text(s, encoding='utf-8')
p = pathlib.Path('README.md')
s = p.read_text(encoding='utf-8')
if 'installer.html' not in s:
    s += '\n- المثبّت خطوة بخطوة: https://redalredglloicl-blip.github.io/Zenith-Signer/installer.html\n- أمر a-Shell ينزّل IPA بشريط تقدّم ويفتح المثبّت المحلي: `curl -fsSL https://raw.githubusercontent.com/redalredglloicl-blip/Zenith-Signer/main/scripts/install.sh | sh`\n'
    p.write_text(s, encoding='utf-8')
print('installer linked')
