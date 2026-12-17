#!/bin/bash
# Build the Android app, sign it, and check what came out.
#   tools/android.sh <workspace-name> [output.apk]        default: .work/<workspace-name>/Builds/android/ebbfall.apk
#   tools/android.sh --check <file.apk>                   only the checks
# The key that signs it is made once and lives in .keys/ (never in the repository). KEEP A COPY OF THAT FOLDER: a phone takes an update only when
# it is signed with the same key, so without it every player would have to remove the game, and their saved game, before the next version goes on.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; VER=$(awk '/m_EditorVersion:/{print $2}' "$ROOT/game/ProjectSettings/ProjectVersion.txt")
DROID="${ANDROID_PLAYER:-/Applications/Unity/Hub/Editor/$VER/PlaybackEngines/AndroidPlayer}"; export JAVA_HOME="$DROID/OpenJDK"; TOOLS=$(ls -d "$DROID"/SDK/build-tools/* | sort -V | tail -1)
KEYS="$ROOT/.keys"; KEY="$KEYS/ebbfall.keystore"; PASS="$KEYS/ebbfall.pass"
[ -x "$JAVA_HOME/bin/keytool" ] || { echo "Unity $VER has no Android support here: install it in the Unity Hub (Add modules, Android Build Support with SDK, NDK and OpenJDK)"; exit 1; }

check() {
  local apk="$1" bad=0 info manifest; [ -f "$apk" ] || { echo "no such file: $apk"; return 1; }
  info=$("$TOOLS/aapt2" dump badging "$apk"); manifest=$("$TOOLS/aapt2" dump xmltree --file AndroidManifest.xml "$apk")
  echo "$info" | sed -nE "s/^package: name='([^']*)' versionCode='([^']*)' versionName='([^']*)'.*/package      \1\nversion      \3 (code \2)/p"
  echo "$info" | sed -nE "s/^(minSdkVersion|targetSdkVersion):'([^']*)'.*/\1 \2/p"
  echo "ABIs        $(echo "$info" | sed -nE 's/^native-code://p')"
  echo "permissions"; echo "$info" | sed -nE "s/^uses-permission: name='([^']*)'.*/  \1/p"; echo "size         $(($(stat -f %z "$apk" 2>/dev/null || stat -c %s "$apk") / 1048576)) MB"
  echo "sha256       $(shasum -a 256 "$apk" | cut -d' ' -f1)"
  echo "$info" | grep -q "android.permission.INTERNET" && { echo "PROBLEM: asks for the internet"; bad=1; }
  echo "$manifest" | grep -q "debuggable.*=true" && { echo "PROBLEM: debuggable"; bad=1; }
  local sign; sign=$("$TOOLS/apksigner" verify --verbose --print-certs "$apk" 2>&1) || { echo "$sign" | tail -5; echo "PROBLEM: the signature does not verify"; return 1; }
  echo "$sign" | grep -E "^Verified using v[234] |certificate (DN|SHA-256)" ; echo "$sign" | grep -q "v2 scheme (APK Signature Scheme v2): true" || { echo "PROBLEM: no v2 signature"; bad=1; }
  echo "$sign" | grep -q "CN=Ebbfall" || { echo "PROBLEM: not signed with the release key"; bad=1; }
  # Phones that work in 16 KB pages (Android 15 and later) start nothing whose libraries are laid out for 4 KB.
  "$TOOLS/zipalign" -c -P 16 4 "$apk" >/dev/null && echo "alignment    fine for 16 KB pages" || { echo "PROBLEM: not aligned for 16 KB pages"; bad=1; }
  local own; own=$(unzip -p "$apk" | LC_ALL=C grep -caF "$HOME/" || true); [ "$own" = 0 ] || { echo "PROBLEM: folder names of this computer are in the file"; bad=1; }
  return $bad
}
if [ "${1:-}" = "--check" ]; then check "$2"; exit; fi
[ -n "${1:-}" ] || { sed -n '2,6p' "$0"; exit 1; }

umask 077; mkdir -p "$KEYS"
if [ ! -f "$KEY" ]; then
  [ -f "$PASS" ] || LC_ALL=C tr -dc 'A-Za-z0-9' < /dev/urandom | head -c 40 > "$PASS" || true; chmod 600 "$PASS"; [ "$(wc -c < "$PASS")" -ge 40 ] || { echo "no password made"; exit 1; }
  "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$KEY" -storetype PKCS12 -alias ebbfall -keyalg RSA -keysize 4096 -sigalg SHA256withRSA -validity 10958 -dname "CN=Ebbfall, O=Halyard Company" -storepass:file "$PASS" -keypass:file "$PASS"; chmod 600 "$KEY"
  echo "new release key in $KEYS: keep a copy of that folder somewhere safe"
fi
umask 022; export EBBFALL_KEYSTORE="$KEY" EBBFALL_KEYPASS="$(cat "$PASS")"; OUT="${2:-$ROOT/.work/$1/Builds/android/ebbfall.apk}"
"$ROOT/tools/unity.sh" "$1" Android "$OUT"; echo; check "$OUT"
