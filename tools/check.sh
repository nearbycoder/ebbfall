#!/bin/bash
# Type-check all game scripts in a few seconds without opening Unity. Needs one prior `tools/unity.sh _base Dev`.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; VER=$(awk '/m_EditorVersion:/{print $2}' "$ROOT/game/ProjectSettings/ProjectVersion.txt")
SDK="/Applications/Unity/Hub/Editor/$VER/Unity.app/Contents/Resources/Scripting/DotNetSdk"; CSC=$(ls "$SDK"/sdk/*/Roslyn/bincore/csc.dll | head -1); BASE="$ROOT/.work/_base"; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; RC=0
for pair in "Ebbfall.Runtime:Scripts" "Ebbfall.Editor:Editor"; do
  ASM=${pair%%:*}; DIR=${pair##*:}
  python3 - "$BASE" "$ASM" "$TMP" <<'PY' || { echo "no build data for $ASM; run tools/unity.sh _base Dev first"; exit 3; }
import sys, json, glob, os
base, asm, tmp = sys.argv[1:]
dll = glob.glob(f'{base}/Library/MSBuild/obj/*/Release/{asm}.dll'); refs = open(os.path.join(os.path.dirname(dll[0]), 'Unity.ReferencePaths.txt')).read().split('\n') if dll else []
if not refs:  # a workspace that never compiled the scripts itself: the project file says what they need
    for p in json.load(open(f'{base}/Library/MSBuild/ProjectData/EditorRelease.json'))['projects']:
        if p['name'] == asm: refs = list(p['referencePaths']) + [f'{base}/Library/ScriptAssemblies/{n}.dll' for n in p['referencedAssemblyNames']]
    if not refs: sys.exit(1)
defs = []
for p in json.load(open(f'{base}/Library/MSBuild/ProjectData/EditorRelease.json'))['projects']:
    if asm in json.dumps({k: v for k, v in p.items() if isinstance(v, str)}): defs = p['defines']; break
out = ['-target:library', '-nostdlib+', '-langversion:latest', '-deterministic', '-define:' + ';'.join(defs)]
for r in refs:
    if not r.strip(): continue
    if '/.work/' in r: r = os.path.join(base, r.split('/.work/', 1)[1].split('/', 1)[1])      # the workspace may have been built under another name and swapped in
    if os.path.basename(r) == 'Ebbfall.Runtime.dll': r = f'{tmp}/Ebbfall.Runtime.dll'
    elif os.path.isabs(r) and not os.path.exists(r):  # Unity clears old package builds out of its shared cache; the workspace's own copy, or any other build of the same package, does for a type-check
        own = os.path.join(base, 'Library/ScriptAssemblies', os.path.basename(r)); same = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(r)), '*', os.path.basename(r))), key=os.path.getmtime)
        r = own if os.path.exists(own) else same[-1] if same else r
    out.append(f'-r:"{r if os.path.isabs(r) else os.path.join(base, r)}"')
open(f'{tmp}/{asm}.rsp', 'w').write('\n'.join(out) + '\n')
PY
  echo "-out:$TMP/$ASM.dll" >> "$TMP/$ASM.rsp"; find "$ROOT/game/Assets/Ebbfall/$DIR" -name '*.cs' | sed 's/.*/"&"/' >> "$TMP/$ASM.rsp"
  "$SDK/dotnet" exec "$CSC" -nologo -noconfig "@$TMP/$ASM.rsp" 2>&1 | sed "s#$ROOT/##" | grep -E "error|warning CS0(10[58]|16[28]|219|414|618)" | sort -u > "$TMP/out"; head -60 "$TMP/out"; grep -q error "$TMP/out" && RC=1
  [ $RC = 0 ] || break
done
[ $RC = 0 ] && echo "check: OK" || echo "check: FAILED"; exit $RC
