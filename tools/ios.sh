#!/bin/bash
# Make the iPhone and iPad app: Unity writes an Xcode project, Xcode makes the app, the app is packed as an UNSIGNED .ipa.
#   tools/ios.sh <workspace-name>          .work/<name>/Builds/ios/ebbfall-unsigned.ipa
#   tools/ios.sh <workspace-name> sim      .work/<name>/Builds/ios-sim/Ebbfall.app for the iOS simulator (arm64), to try it on a Mac without a phone
#   SKIP_UNITY=1 tools/ios.sh ...          only the Xcode part again
# No certificate, Apple account or keychain is used. Whoever installs it signs it: AltStore or Sideloadly do that with a free Apple ID, or open the Xcode project
# (.work/<name>/Builds/ios/Unity-iPhone.xcodeproj), choose your own team under Signing & Capabilities, and press Run.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; NAME="${1:?usage: tools/ios.sh <workspace-name> [sim]}"; WS="$ROOT/.work/$NAME"
if [ "${2:-}" = sim ]; then METHOD=IOSSim; OUT="$WS/Builds/ios-sim"; SDK=iphonesimulator; DEST='generic/platform=iOS Simulator'; else METHOD=IOS; OUT="$WS/Builds/ios"; SDK=iphoneos; DEST='generic/platform=iOS'; fi
[ -n "${SKIP_UNITY:-}" ] || "$ROOT/tools/unity.sh" "$NAME" "$METHOD" "$OUT"

DD="$WS/xcode-$SDK"; LOG="$WS/xcode-$SDK.log"; APPS="$DD/Build/Products/Release-$SDK"; rm -rf "$APPS"
xcodebuild -project "$OUT/Unity-iPhone.xcodeproj" -scheme Unity-iPhone -configuration Release -destination "$DEST" -derivedDataPath "$DD" ARCHS=arm64 ONLY_ACTIVE_ARCH=NO \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY= DEVELOPMENT_TEAM= COMPILER_INDEX_STORE_ENABLE=NO build > "$LOG" 2>&1 < /dev/null \
  || { grep -E "error:|\*\* BUILD" "$LOG" | sort -u | head -20; echo "xcodebuild failed, log=$LOG"; exit 1; }
APP=$(find "$APPS" -maxdepth 1 -name '*.app' | head -1); [ -d "$APP" ] || { echo "Xcode made no app, log=$LOG"; exit 1; }
# Local symbols and the debug map are for us, and they carry the paths of this computer.
find "$APP" -type f -perm -u+x | while read -r F; do file -b "$F" | grep -q Mach-O && xcrun strip -Sx "$F" 2>/dev/null || true; done
# The simulator only starts apps with a seal; the empty one of '-' belongs to nobody. The phone app stays without.
[ "$SDK" = iphoneos ] || { for F in "$APP"/Frameworks/*; do codesign --force --sign - "$F" 2>/dev/null; done; codesign --force --sign - "$APP" 2>/dev/null; }

say() { /usr/libexec/PlistBuddy -c "Print :$1" "$APP/Info.plist" 2>/dev/null | tr -d '\n' || printf MISSING; }
BIN="$APP/$(say CFBundleExecutable)"; echo "app      $(say CFBundleIdentifier) $(say CFBundleShortVersionString) ($(say CFBundleVersion)), $(lipo -archs "$BIN"), iOS $(say MinimumOSVersion) or newer"
echo "screen   $(/usr/libexec/PlistBuddy -c Print "$APP/Info.plist" | grep -o 'UIInterfaceOrientation[A-Z][A-Za-z]*' | sort -u | sed 's/UIInterfaceOrientation//' | tr '\n' ' ')full screen: $(say UIRequiresFullScreen)"
echo "answers  encryption: $(say ITSAppUsesNonExemptEncryption) controllers: $(say GCSupportsControllerUserInteraction) asks for: $(/usr/libexec/PlistBuddy -c Print "$APP/Info.plist" | grep -o 'NS[A-Za-z]*UsageDescription' | tr '\n' ' ' || true)"
echo "icons    $(xcrun assetutil --info "$APP/Assets.car" 2>/dev/null | grep -o '"PixelWidth" : [0-9]*' | awk '{print $3}' | sort -nu | tr '\n' ' ')"
# Unity's engine library carries a few made-up paths of its own (/Users/dev/unity/..., the examples in its unit tests); those are nobody's.
BAD=$(grep -rhao "/Users/[A-Za-z0-9._/@+ -]*" "$APP" | grep -v "^/Users/dev/" | sort | uniq -c | sort -rn || true); if [ -n "$BAD" ]; then echo "Paths of this computer are inside the app:"; echo "$BAD" | head -10; grep -rla "${BAD##* }" "$APP" | sed "s#$APP/##" | head; exit 1; fi

if [ "$SDK" = iphoneos ]; then
  BOX="$WS/ipa"; rm -rf "$BOX"; mkdir -p "$BOX/Payload"; cp -R "$APP" "$BOX/Payload/"; rm -rf "$BOX"/Payload/*.app/_CodeSignature "$BOX"/Payload/*.app/embedded.mobileprovision
  (cd "$BOX" && zip -qry -X ebbfall-unsigned.ipa Payload); mv -f "$BOX/ebbfall-unsigned.ipa" "$OUT/ebbfall-unsigned.ipa"; rm -rf "$BOX"; ls -la "$OUT/ebbfall-unsigned.ipa" | awk '{printf "%.0f MB  %s\n", $5/1e6, $9}'
else rm -rf "$OUT/Ebbfall.app"; cp -R "$APP" "$OUT/Ebbfall.app"; du -sh "$OUT/Ebbfall.app"; fi
