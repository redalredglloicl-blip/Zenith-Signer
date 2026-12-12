import pathlib, re
for name in ('docs/index.html', 'docs/installer.html'):
    p = pathlib.Path(name)
    s = p.read_text(encoding='utf-8')
    s = s.replace('افتح الملف في SideStore أو AltStore ووقّعه بحسابك، أو شغّل أمر التثبيت بالأسفل.', 'فعّل LocalDevVPN ثم شغّل أمر a-Shell بالأسفل، وسيفتح المثبّت المحلي خطوة بخطوة.')
    s = s.replace('عندي SideStore أو AltStore، أو سأثبّت من الحاسوب', 'ثبّت a-Shell وLocalDevVPN، وفعّلت LocalDevVPN')
    s = s.replace('أنشئه من SideStore (الإعدادات ← Pairing File) أو من الحاسوب، ثم عد واختره هنا.', 'أنشئه مرة واحدة من الحاسوب، ثم عد واختره هنا ليُحفظ على الجهاز.')
    s = s.replace('وقّع ملف Zenith Signer بحسابك عبر SideStore أو AltStore، أو نزّله وافتحه فيهما:', 'فعّل LocalDevVPN، ثم شغّل أمر a-Shell التالي. التوقيع يتم بحسابك محلياً على الجهاز:')
    s = re.sub(r'<a class="btn" href="sidestore://[^"]*">[^<]*</a>', '', s)
    s = s.replace('<p style="margin-top:16px">من الحاسوب أو a-Shell:</p>', '<p style="margin-top:16px">في a-Shell:</p>')
    s = s.replace('محرك AltSign + Minimuxer يوقّع ويثبّت مباشرة من آيفونك.', 'محرك توقيع على الجهاز مع Minimuxer وLocalDevVPN يوقّع ويثبّت مباشرة من آيفونك.')
    assert 'SideStore' not in s and 'AltStore' not in s and 'sidestore' not in s, name
    p.write_text(s, encoding='utf-8')
    print('cleaned', name)
