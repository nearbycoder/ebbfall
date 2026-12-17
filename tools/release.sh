#!/bin/bash
# Build every platform and pack the downloads. Publishing stays a separate, deliberate step.
#   tools/release.sh <version>       writes dist/ebbfall-<version>-{mac,windows,linux}.zip, -android.apk and -ios-unsigned.ipa, dist/SHA256SUMS.txt and dist/pages (the website with the game in play/)
#   PLATFORMS="Web Mac" tools/release.sh <version>     builds only those again and packs everything that has been built
#   PLATFORMS=none tools/release.sh <version>          only packs, for instance after a change to the website
# Run it on a Mac: the web sounds are packed with afconvert, the Mac app is signed with codesign, the iPhone app is made by Xcode. The workspace is .work/release.
# The version must be the one in Editor/ProjectSetup.cs. Versions and file sizes on the website and in the README are filled in here.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; V="${1:?usage: tools/release.sh <version>}"; DIST="$ROOT/dist"; WS=release; mkdir -p "$DIST"; B="$ROOT/.work/$WS/Builds"
grep -q "Version = \"$V\"" "$ROOT/game/Assets/Ebbfall/Editor/ProjectSetup.cs" || { echo "The game says it is another version: change Version in Editor/ProjectSetup.cs to $V first."; exit 1; }
for P in ${PLATFORMS:-Web Mac Windows Linux Android iOS}; do case "$P" in none) ;; Android) "$ROOT/tools/android.sh" "$WS";; iOS) "$ROOT/tools/ios.sh" "$WS";; *) "$ROOT/tools/unity.sh" "$WS" "$P";; esac; done

readme() {
  echo "EBBFALL $V for $1"; echo; echo "$2"; echo
  cat <<'TXT'
Plug in an Xbox controller, or use keyboard and mouse: WASD drives, the mouse aims and fires,
Space is the rig's ability, Q and E swap rigs, Esc pauses. The game shows every other button as
you need it. Progress is saved on this computer at every checkpoint.

Free and open source (MIT, see LICENSE.txt). The typefaces are under the SIL Open Font License,
see FONT-LICENSES.txt. Website and source code: https://github.com/nearbycoder/ebbfall
TXT
}
# The same folder for everybody: the game, how to start it, the licences. Debug symbols are for us, not for players.
stage() {
  S="$DIST/stage/$1/Ebbfall"; mkdir -p "$S"; rsync -a --delete --exclude '*DoNotShip*' --exclude '*BackUpThisFolder*' --exclude 'size-report*' --exclude '.DS_Store' "$B/$1/" "$S/"; cp "$ROOT/LICENSE" "$S/LICENSE.txt"
  for f in "$ROOT"/game/Assets/Ebbfall/Resources/UI/Fonts/OFL-*.txt; do cat "$f"; printf '\n\n'; done > "$S/FONT-LICENSES.txt"; readme "$2" "$3" > "$S/README.txt"; [ "$1" != windows ] || perl -pi -e 's/\n/\r\n/' "$S"/*.txt
}
done_zip() { mv -f "$DIST/$1.new" "$DIST/$1"; ls -la "$DIST/$1" | awk '{printf "%.0f MB  %s\n", $5/1e6, $9}'; }

if [ -d "$B/mac/Ebbfall.app" ]; then
  stage mac "Mac (Apple silicon, M1 or newer)" "Drag Ebbfall into your Applications folder and open it.

The first time, macOS says that Apple could not verify the app. That is because this free game has
no paid Apple certificate. To open it all the same, on macOS 15 or newer:
  1. Open Ebbfall once and click Done.
  2. Open System Settings, Privacy & Security, and scroll down to Security.
  3. Next to the line about Ebbfall, click Open Anyway, then confirm with your password.
On macOS 14 or older: hold Control, click the app, choose Open, then Open again.
You only have to do this once. If you would rather use Terminal, this one line does the same:
  xattr -dr com.apple.quarantine /Applications/Ebbfall.app"
  # An app whose seal is broken is called 'damaged' and cannot be allowed at all, so it is sealed again after packing up (without a certificate) and checked.
  xattr -cr "$S/Ebbfall.app"; codesign --force --deep --sign - "$S/Ebbfall.app" 2>/dev/null; codesign --verify --deep --strict "$S/Ebbfall.app"
  (cd "$DIST/stage/mac" && rm -f "$DIST/ebbfall-$V-mac.zip.new" && zip -qry -X "$DIST/ebbfall-$V-mac.zip.new" Ebbfall); done_zip "ebbfall-$V-mac.zip"
fi
if [ -d "$B/windows" ]; then
  stage windows "Windows 10 or 11 (64-bit)" "Unpack the whole zip first (right-click it, Extract All), then start Ebbfall.exe in the folder.

Windows may show a blue box, 'Windows protected your PC', because this free game has no paid
certificate. Click More info, then Run anyway. You only have to do this once."
  (cd "$DIST/stage/windows" && rm -f "$DIST/ebbfall-$V-windows.zip.new" && zip -qry -X "$DIST/ebbfall-$V-windows.zip.new" Ebbfall); done_zip "ebbfall-$V-windows.zip"
fi
if [ -d "$B/linux" ]; then
  stage linux "Linux (64-bit x86)" "Unpack the zip and start Ebbfall.x86_64, or from a terminal in this folder:
  ./Ebbfall.x86_64
If your unpacker dropped the permission to run it:  chmod +x Ebbfall.x86_64"
  chmod +x "$S/Ebbfall.x86_64"; (cd "$DIST/stage/linux" && rm -f "$DIST/ebbfall-$V-linux.zip.new" && zip -qry -X "$DIST/ebbfall-$V-linux.zip.new" Ebbfall); done_zip "ebbfall-$V-linux.zip"
fi
# Phones get the file itself: a zip round it would only be one more thing to open on a small screen.
[ ! -f "$B/android/ebbfall.apk" ] || { cp "$B/android/ebbfall.apk" "$DIST/ebbfall-$V-android.apk.new"; done_zip "ebbfall-$V-android.apk"; }
[ ! -f "$B/ios/ebbfall-unsigned.ipa" ] || { cp "$B/ios/ebbfall-unsigned.ipa" "$DIST/ebbfall-$V-ios-unsigned.ipa.new"; done_zip "ebbfall-$V-ios-unsigned.ipa"; }
(cd "$DIST" && ls ebbfall-"$V"-* | grep -E '\.(zip|apk|ipa)$' | xargs shasum -a 256 > SHA256SUMS.txt)
for F in "$ROOT/site/index.html" "$ROOT/README.md"; do perl -pi -e 's#releases/download/v[\d.]+/ebbfall-[\d.]+-#releases/download/v'"$V"'/ebbfall-'"$V"'-#g' "$F"; done
for K in mac.zip windows.zip linux.zip android.apk ios-unsigned.ipa; do [ ! -f "$DIST/ebbfall-$V-$K" ] || MB=$(($(stat -f %z "$DIST/ebbfall-$V-$K") / 1000000)) K="$K" perl -pi -e 's/\d+ MB/$ENV{MB} MB/ if /-\Q$ENV{K}\E/' "$ROOT/site/index.html" "$ROOT/README.md"; done

if [ -d "$B/web" ]; then
  PAGES="$DIST/pages"; mkdir -p "$PAGES/play"; rsync -a --delete --exclude play --exclude '*.py' --exclude '.DS_Store' "$ROOT/site/" "$PAGES/"; rsync -a --delete "$B/web/" "$PAGES/play/"; touch "$PAGES/.nojekyll"
  grep -q '"phone":' "$PAGES/play/index.html" || { echo "The browser game has no pictures for phones: build it without -quick."; exit 1; }
  BIG=$(find "$PAGES" -type f -size +99M); [ -z "$BIG" ] || { echo "GitHub will refuse these files (100 MB limit):"; echo "$BIG"; exit 1; }
  du -sh "$PAGES" | awk '{print $1 "  website and browser game"}'
fi
