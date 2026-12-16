"""Does every sound the game asks for exist? python3 check_ids.py

Reads the C# for ids handed to AudioDirector (and the id-carrying fields), follows the alias table in AudioDirector.Bank.cs and
looks for the files in Resources/Audio. Ids built at run time are listed so a person can look at them.
"""
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'game/Assets/Ebbfall'))
src = {}
for d, _, fs in os.walk(os.path.join(ROOT, 'Scripts')):
    for f in fs:
        if f.endswith('.cs'):
            src[os.path.relpath(os.path.join(d, f), ROOT)] = open(os.path.join(d, f), encoding='utf-8').read()
bank = src['Scripts/Audio/AudioDirector.Bank.cs']
alias = dict(re.findall(r'\["(\w+)"\]\s*=\s*"(\w+)"', bank)) or dict(re.findall(r'\{\s*"(\w+)",\s*"(\w+)"\s*\}', bank))
sfx = {re.sub(r'_\d+$', '', f.rsplit('.', 1)[0]) for f in os.listdir(os.path.join(ROOT, 'Resources/Audio/Sfx')) if not f.endswith('.meta')}
music = {re.sub(r'_(calm|combat)$', '', f.rsplit('.', 1)[0]) for f in os.listdir(os.path.join(ROOT, 'Resources/Audio/Music')) if not f.endswith('.meta')}


def args(text, at):
    """The text of the call's argument list starting at the opening bracket."""
    depth = 0
    for i in range(at, len(text)):
        depth += {'(': 1, ')': -1}.get(text[i], 0)
        if depth == 0:
            return text[at + 1:i]
    return ''


def first(a):
    depth = 0
    for i, c in enumerate(a):
        depth += {'(': 1, ')': -1, '[': 1, ']': -1}.get(c, 0)
        if c == ',' and depth == 0:
            return a[:i]
    return a


want, dynamic = {}, set()
for f, t in src.items():
    if f.startswith('Scripts/Audio/'):
        continue
    for m in re.finditer(r'AudioDirector\.(Play|PlayUi|Music|Ambient)\(', t):
        a = first(args(t, m.end() - 1))
        kind = 'music' if m[1] == 'Music' else 'sfx'
        lit = [x for x in re.findall(r'(?<!=)"(\w+)"', re.sub(r'(==|!=)\s*"\w*"|(StartsWith|EndsWith|Contains)\("\w*"\)', '', a))]
        for x in lit:
            want.setdefault((kind, x), f)
        if '$"' in a or '+' in a or not lit:
            dynamic.add((f, a.strip()[:90]))
    for m in re.finditer(r'\b(FireSfx|EngineSfx|AmbientLoop|MusicId)\s*=\s*"(\w+)"', t):
        want.setdefault(('music' if m[1] == 'MusicId' else 'sfx', m[2]), f)
missing = [(k, i, f) for (k, i), f in sorted(want.items()) if alias.get(i, i) not in (music if k == 'music' else sfx) and not (i.endswith('_') and any(x.startswith(i[:-1]) for x in sfx))]
print(f'{len(want)} ids asked for, {len(alias)} aliases, {len(sfx)} sounds and {len(music)} tracks on disk')
for x in sorted(dynamic):
    print('  built at run time:', *x)
for x in missing:
    print('  MISSING', *x)
print('ids: ' + ('FAILED' if missing else 'OK'))
sys.exit(bool(missing))
