#!/bin/bash
# Run Unity headlessly against a private clone of the project, so several people or jobs can build at once.
#   tools/unity.sh <workspace-name> <Setup|Dev|Web|Mac|Windows|Linux> [output path]
# Workspaces live in .work/<name>; Assets/Packages/ProjectSettings are synced in from game/, Library is kept.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; NAME="$1"; METHOD="$2"; OUT="${3:-}"
VER=$(awk '/m_EditorVersion:/{print $2}' "$ROOT/game/ProjectSettings/ProjectVersion.txt")
UNITY="${UNITY:-/Applications/Unity/Hub/Editor/$VER/Unity.app/Contents/MacOS/Unity}"
WS="$ROOT/.work/$NAME"; mkdir -p "$ROOT/.work"
LOCK="$WS.lock"; for _ in $(seq 600); do mkdir "$LOCK" 2>/dev/null && break; sleep 1; done; trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
if [ ! -d "$WS" ]; then mkdir -p "$WS"; if [ -d "$ROOT/.work/_base/Library" ] && [ "$NAME" != "_base" ]; then cp -cR "$ROOT/.work/_base/Library" "$WS/Library" 2>/dev/null || cp -R "$ROOT/.work/_base/Library" "$WS/Library"; fi; fi
for d in Assets Packages ProjectSettings; do rsync -a --delete --checksum "$ROOT/game/$d/" "$WS/$d/"; done
[ -n "$OUT" ] || case "$METHOD" in Dev) OUT="$WS/Builds/Ebbfall.app";; Web) OUT="$WS/Builds/web";; *) OUT="$WS/Builds/$METHOD/Ebbfall";; esac
LOG="$WS/unity-$METHOD.log"; TGT=""; [ "$METHOD" = Web ] && TGT="-buildTarget WebGL"; [ "$METHOD" = Dev ] && TGT="-buildTarget StandaloneOSX"
set +e; "$UNITY" -batchmode -quit -projectPath "$WS" $TGT -executeMethod "Ebbfall.EditorTools.BuildScript.$METHOD" -out "$OUT" -logFile "$LOG"; RC=$?; set -e
# Keep .meta files (asset GUIDs) stable: bring newly generated ones home without overwriting existing ones.
rsync -a --ignore-existing --include='*/' --include='*.meta' --exclude='*' --prune-empty-dirs "$WS/Assets/" "$ROOT/game/Assets/"
# Drop metas whose asset is gone.
find "$ROOT/game/Assets" -name '*.meta' | while read -r m; do [ -e "${m%.meta}" ] || rm -f "$m"; done
if [ "$METHOD" = Setup ]; then
  for d in Settings Scenes; do rsync -a "$WS/Assets/Ebbfall/$d/" "$ROOT/game/Assets/Ebbfall/$d/"; done
  rsync -a "$WS/Assets/Ebbfall/Resources/UI/" "$ROOT/game/Assets/Ebbfall/Resources/UI/"
  find "$WS/Assets" -maxdepth 1 -type f | while read -r f; do cp "$f" "$ROOT/game/Assets/"; done
  rsync -a "$WS/ProjectSettings/" "$ROOT/game/ProjectSettings/"; cp "$WS/Packages/packages-lock.json" "$ROOT/game/Packages/" 2>/dev/null || true
fi
grep -E "error CS[0-9]+|^BUILD |Shader error|EBBFALL setup|Scripts have compiler errors|executeMethod" "$LOG" | sort -u | head -40 || true
echo "unity exit=$RC log=$LOG out=$OUT"; exit $RC
