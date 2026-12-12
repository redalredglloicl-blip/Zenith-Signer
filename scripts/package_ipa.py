import os, plistlib, stat, zipfile
app = os.path.join('Payload', 'ZenithSigner.app')
assert os.path.isdir(app), os.listdir('Payload')
with open(os.path.join(app, 'Info.plist'), 'rb') as f:
    info = plistlib.load(f)
print('Info.plist keys:', {k: info.get(k) for k in ('CFBundleIdentifier', 'CFBundleExecutable', 'CFBundleName', 'CFBundlePackageType', 'CFBundleShortVersionString')})
assert info.get('CFBundleIdentifier') == 'com.redmod', info
exe = info.get('CFBundleExecutable')
assert exe and os.path.isfile(os.path.join(app, exe)), exe
assert info.get('CFBundlePackageType') == 'APPL', info
with zipfile.ZipFile('ZenithSigner-unsigned.ipa', 'w', zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk('Payload', followlinks=True):
        dirs.sort()
        for name in sorted(files):
            if name == '.DS_Store':
                continue
            path = os.path.join(root, name)
            zi = zipfile.ZipInfo(path.replace(os.sep, '/'))
            zi.external_attr = (stat.S_IMODE(os.stat(path).st_mode) | stat.S_IFREG) << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            with open(path, 'rb') as f:
                z.writestr(zi, f.read())
with zipfile.ZipFile('ZenithSigner-unsigned.ipa') as z:
    names = z.namelist()
    print(chr(10).join(names))
    assert z.testzip() is None
    assert all(n.startswith('Payload/') for n in names)
    assert 'Payload/ZenithSigner.app/Info.plist' in names
    assert 'Payload/ZenithSigner.app/' + exe in names
    assert not any('__MACOSX' in n or n.endswith('/') for n in names)
    assert not any(stat.S_ISLNK(i.external_attr >> 16) for i in z.infolist())
    print('IPA OK', len(names), 'entries')
