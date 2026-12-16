#!/bin/bash
# Type-check all game scripts in a few seconds without opening Unity. Needs one prior `tools/unity.sh _base Dev`.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; VER=$(awk '/m_EditorVersion:/{print $2}' "$ROOT/game/ProjectSettings/ProjectVersion.txt")
C="/Applications/Unity/Hub/Editor/$VER/Unity.app/Contents/Resources/Scripting"; BASE="$ROOT/.work/_base"; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT; RC=0
for pair in "Ebbfall.Runtime:Scripts" "Ebbfall.Editor:Editor"; do
  ASM=${pair%%:*}; DIR=${pair##*:}; RSP=$(ls -t "$BASE"/Library/Bee/artifacts/*E.dag/$ASM.rsp 2>/dev/null | head -1); [ -n "$RSP" ] || { echo "no rsp for $ASM; run tools/unity.sh _base Dev first"; exit 3; }
  grep -v -E '^"?Assets/.*\.cs"?$|^-out:|^-refout:|^/out:|^-analyzer|^/analyzer|additionalfile|^-generatedfilesout' "$RSP" | sed -E "s#Library/Bee/artifacts/[^/]*/Ebbfall.Runtime(\.ref)?\.dll#$TMP/Ebbfall.Runtime.dll#" > "$TMP/$ASM.rsp"
  echo "-out:$TMP/$ASM.dll" >> "$TMP/$ASM.rsp"; find "$ROOT/game/Assets/Ebbfall/$DIR" -name '*.cs' | sed 's/.*/"&"/' >> "$TMP/$ASM.rsp"
  (cd "$BASE" && "$C/NetCoreRuntime/dotnet" exec "$C/DotNetSdkRoslyn/csc.dll" -nologo -noconfig "@$TMP/$ASM.rsp" 2>&1) | sed "s#$ROOT/##" | grep -E "error|warning CS0(10[58]|16[28]|219|414|649)" | sort -u > "$TMP/out"; cat "$TMP/out" | head -60; grep -q error "$TMP/out" && RC=1
  [ $RC = 0 ] || break
done
[ $RC = 0 ] && echo "check: OK" || echo "check: FAILED"; exit $RC
