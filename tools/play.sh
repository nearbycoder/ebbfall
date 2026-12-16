#!/bin/bash
# Run the headless test harness on a dev build. See game/Assets/Ebbfall/Scripts/Dev/DevBoot.cs for flags.
#   tools/play.sh <workspace-name> [-mission m01 -autopilot -god -seconds 60 -shotdir shots/x -shotevery 10 ...]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; NAME="$1"; shift
BIN="$ROOT/.work/$NAME/Builds/Ebbfall.app/Contents/MacOS/Ebbfall"; LOG="$ROOT/.work/$NAME/play-$$.log"
set +e; "$BIN" -batchmode -logFile "$LOG" "$@" | grep -a DEVRESULT; RC=${PIPESTATUS[0]}; set -e
grep -a -q DEVRESULT "$LOG" 2>/dev/null && grep -a DEVRESULT "$LOG"; echo "exit=$RC log=$LOG"; exit $RC
