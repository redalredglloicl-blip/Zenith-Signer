import pathlib
read = lambda p: pathlib.Path(p).read_text()
write = lambda p, t: pathlib.Path(p).write_text(t)
sub = lambda p, a, b: write(p, read(p).replace(a, b))
exec(compile(read('tools_patch.py'), 'tools_patch.py', 'exec'))
sub('ZenithSigner/Services.swift', 'struct PlaceholderSigningEngine', 'struct PendingSigningEngine')
sub('ZenithSigner/Services.swift', 'PlaceholderSigningEngine()', 'RealSigningEngine()')
sub('ZenithSigner/Services.swift', 'private let engine: SigningEngine = PendingSigningEngine()', 'private let engine: SigningEngine = RealSigningEngine()')
print('patch2 ok')
