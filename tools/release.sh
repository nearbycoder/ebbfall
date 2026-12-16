#!/bin/bash
# Build every platform and pack the downloads. Publishing stays a separate, deliberate step.
#   tools/release.sh <version>          writes dist/ebbfall-<version>-{mac,windows,linux}.zip and dist/pages (the website with the game in play/)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; V="$1"; DIST="$ROOT/dist"; WS=release; mkdir -p "$DIST"; B="$ROOT/.work/$WS/Builds"
for P in ${PLATFORMS:-Web Mac Windows Linux}; do "$ROOT/tools/unity.sh" "$WS" "$P"; done
# Debug symbols are for us, not for players.
pack() { local dir="$1" name="$2"; [ -d "$dir" ] || return 0; (cd "$dir" && ditto -c -k --sequesterRsrc --keepParent "$3" "$DIST/$name"); ls -la "$DIST/$name" | awk '{printf "%.0f MB  %s\n", $5/1e6, $9}'; }
pack "$B/mac" "ebbfall-$V-mac.zip" Ebbfall.app
for P in windows linux; do
  [ -d "$B/$P" ] || continue; STAGE="$DIST/stage-$P/Ebbfall"; mkdir -p "$STAGE"; rsync -a --delete --exclude '*DoNotShip*' --exclude '*BackUpThisFolder*' "$B/$P/" "$STAGE/"; cp "$ROOT/LICENSE" "$STAGE/LICENSE.txt"
  (cd "$DIST/stage-$P" && zip -qry -X "$DIST/ebbfall-$V-$P.zip.new" Ebbfall && mv -f "$DIST/ebbfall-$V-$P.zip.new" "$DIST/ebbfall-$V-$P.zip"); ls -la "$DIST/ebbfall-$V-$P.zip" | awk '{printf "%.0f MB  %s\n", $5/1e6, $9}'
done
PAGES="$DIST/pages"; mkdir -p "$PAGES/play"; rsync -a --delete --exclude play --exclude '*.py' "$ROOT/site/" "$PAGES/"; rsync -a --delete "$B/web/" "$PAGES/play/"; touch "$PAGES/.nojekyll"
BIG=$(find "$PAGES" -type f -size +99M); [ -z "$BIG" ] || { echo "GitHub will refuse these files (100 MB limit):"; echo "$BIG"; exit 1; }
du -sh "$PAGES" | awk '{print $1 "  website and browser game"}'
