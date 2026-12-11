import pathlib
p = pathlib.Path('project.yml')
s = p.read_text(encoding='utf-8')
s = s.replace('  Minimuxer:\n    url: https://github.com/SideStore/minimuxer\n    branch: develop', '  Minimuxer:\n    path: Dependencies/minimuxer')
p.write_text(s, encoding='utf-8')
p = pathlib.Path('.github/workflows/build-ipa.yml')
s = p.read_text(encoding='utf-8')
step = '''      - name: Clone minimuxer (local package)\n        run: |\n          git clone --depth 1 --branch develop https://github.com/SideStore/minimuxer Dependencies/minimuxer\n          git -C Dependencies/minimuxer submodule update --init --recursive || true\n'''
if 'Clone minimuxer' not in s:
    s = s.replace('      - name: Install XcodeGen', step + '      - name: Install XcodeGen', 1)
    p.write_text(s, encoding='utf-8')
print('patch5 ok')
