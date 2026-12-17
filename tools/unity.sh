#!/bin/bash
# Run Unity headlessly against a private clone of the project, so several people or jobs can build at once.
#   tools/unity.sh <workspace-name> <Setup|Dev|Web|Mac|Windows|Linux|Android|IOS|IOSSim> [output path]
#   UNITY_ARGS="-quick" tools/unity.sh <workspace-name> Web     a faster, less optimised web build for trying things
# Workspaces live in .work/<name>; Assets/Packages/ProjectSettings are synced in from game/, Library is kept.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; NAME="$1"; METHOD="$2"; OUT="${3:-}"
VER=$(awk '/m_EditorVersion:/{print $2}' "$ROOT/game/ProjectSettings/ProjectVersion.txt")
UNITY="${UNITY:-/Applications/Unity/Hub/Editor/$VER/Unity.app/Contents/MacOS/Unity}"
WS="$ROOT/.work/$NAME"; mkdir -p "$ROOT/.work"
LOCK="$WS.lock"; for _ in $(seq 600); do mkdir "$LOCK" 2>/dev/null && break; sleep 1; done; trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT
if [ ! -d "$WS" ]; then mkdir -p "$WS"; if [ -d "$ROOT/.work/_base/Library" ] && [ "$NAME" != "_base" ]; then cp -cR "$ROOT/.work/_base/Library" "$WS/Library" 2>/dev/null || cp -R "$ROOT/.work/_base/Library" "$WS/Library"; fi; fi
# Files come and go while others work in the tree: a copy that tripped over one is simply made again.
pull() { for _ in 1 2 3 4; do rsync -a --delete --checksum "$ROOT/game/$1/" "$WS/$1/" 2>"$WS/rsync.err" && return 0; sleep 3; done; cat "$WS/rsync.err" >&2; return 1; }
for d in Assets Packages ProjectSettings; do pull "$d"; done
[ -n "$OUT" ] || case "$METHOD" in Dev) OUT="$WS/Builds/Ebbfall.app";; Web) OUT="$WS/Builds/web";; Mac) OUT="$WS/Builds/mac/Ebbfall.app";; Windows) OUT="$WS/Builds/windows/Ebbfall.exe";; Linux) OUT="$WS/Builds/linux/Ebbfall.x86_64";; Android) OUT="$WS/Builds/android/ebbfall.apk";; IOS) OUT="$WS/Builds/ios";; IOSSim) OUT="$WS/Builds/ios-sim";; *) OUT="$WS/Builds/$METHOD";; esac
LOG="$WS/unity-$METHOD.log"; TGT=""; [ "$METHOD" = Web ] && TGT="-buildTarget WebGL"; case "$METHOD" in Dev|Mac) TGT="-buildTarget StandaloneOSX";; Windows) TGT="-buildTarget Win64";; Linux) TGT="-buildTarget Linux64";; Android) TGT="-buildTarget Android";; IOS|IOSSim) TGT="-buildTarget iOS";; esac
set +e; "$UNITY" -batchmode -quit -projectPath "$WS" $TGT -executeMethod "Ebbfall.EditorTools.BuildScript.$METHOD" -out "$OUT" ${UNITY_ARGS:-} -logFile "$LOG"; RC=$?; set -e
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
