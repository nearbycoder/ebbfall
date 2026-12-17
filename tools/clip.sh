#!/bin/bash
# Film the real game with the bot at the wheel, for the website's cinema.
#   tools/clip.sh film <workspace-name> <clip id> <mission> <stage> <from second> <length in seconds> [more play.sh flags, e.g. -nohud -squad kestrel,bulwark]
#     Writes a long take to .work/film/<id>.mp4. The bot never plays the same way twice, so film long and cut afterwards.
#   tools/clip.sh cut <clip id> <from second of the take> <length in seconds>
#     Writes site/clips/<id>.mp4 (1280x720, 30 frames a second, no sound) and site/clips/<id>.webp (its first frame).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; WHAT="$1"; shift; mkdir -p "$ROOT/.work/film" "$ROOT/site/clips"
if [ "$WHAT" = film ]; then
  WS="$1"; ID="$2"; MISSION="$3"; STAGE="$4"; FROM="$5"; LEN="$6"; shift 6
  TMP="$(mktemp -d)"; END=$(awk "BEGIN{print $FROM+$LEN}")
  "$ROOT/tools/play.sh" "$WS" -mission "$MISSION" -stage "$STAGE" -autopilot -god -fps 30 -seconds "$END" -shotfrom "$FROM" -shotevery 0.001 -shotdir "$TMP" -res 1600x900 "$@" | tail -1
  ffmpeg -y -loglevel error -framerate 30 -i "$TMP/shot_%03d.png" -c:v libx264 -preset fast -crf 12 -pix_fmt yuv420p -an "$ROOT/.work/film/$ID.mp4"
  echo "take: $(ls "$TMP" | wc -l | tr -d ' ') frames in .work/film/$ID.mp4"
else
  ID="$1"; FROM="$2"; LEN="$3"; OUT="$ROOT/site/clips/$ID"
  ffmpeg -y -loglevel error -ss "$FROM" -i "$ROOT/.work/film/$ID.mp4" -t "$LEN" -vf "scale=1280:720:flags=lanczos" -c:v libx264 -preset slow -crf "${CRF:-25}" -pix_fmt yuv420p -movflags +faststart -an "$OUT.mp4"
  ffmpeg -y -loglevel error -i "$OUT.mp4" -frames:v 1 -update 1 "$ROOT/.work/film/$ID.png"
  uv run -q --with pillow python -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], quality=78, method=6)" "$ROOT/.work/film/$ID.png" "$OUT.webp"
  ls -la "$OUT.mp4" "$OUT.webp" | awk '{print $5, $9}'
fi
