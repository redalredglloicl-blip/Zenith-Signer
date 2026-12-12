import pathlib
p=pathlib.Path('ZenithSigner/Engine.swift'); s=p.read_text()
s=s.replace('let extID = extApp.bundleIdentifier; if true {','let extID = extApp.bundleIdentifier, true {')
p.write_text(s)
print('done')





