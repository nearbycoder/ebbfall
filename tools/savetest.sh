#!/bin/bash
# Is "Progress saved" true? Plays to checkpoints, closes the game in the middle, starts it again and carries on, with the dev build of a workspace.
# It saves for real, under a name of its own (-savekey): the save of whoever owns this Mac is neither read nor written. About three minutes.
#   tools/savetest.sh <workspace> [part ...]      parts: first again killed leave over won lost other watch new old notes later calm hands (all of them, in this order)
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; WS="$1"; shift; OUT="$ROOT/.work/$WS/savetest"; mkdir -p "$OUT"; KEY="savetest-$WS"; DOMAIN=com.halyardcompany.ebbfall; BAD=0; ALL=${*:-first again killed leave over won lost other watch new old notes later calm hands}
# play NAME flags...: one start of the game. What it said is in $OUT/NAME.log.
play() {
  local n=$1; shift; "$ROOT/tools/play.sh" "$WS" -savekey "$KEY" -uiscale 1 -seconds 1500 "$@" > "$OUT/$n.txt" 2>&1; local rc=$? log; log=$(sed -n 's/.*log=//p' "$OUT/$n.txt" | tail -1); mv "$log" "$OUT/$n.log"
  if [ $rc = 0 ] && grep -aq "UIKEYS quit" "$OUT/$n.log"; then echo "ok    $n"; else echo "FAIL  $n"; grep -aE "UIKEYS FAIL|Exception" "$OUT/$n.log" | cut -c1-300 | head -4; BAD=$((BAD + 1)); fi
}
wipe() { play wipe -screen Title -keys "w:1 wipe quit" > /dev/null; }
give() { defaults write $DOMAIN "ebbfall.test.$KEY" -string "$1"; }       # start from a save written by hand
# A save with one job half done: mission, stage, notes, crew
half() { give "{\"Version\":1,\"Difficulty\":$5,\"Salvage\":120,\"Missions\":[$(for i in 1 2 3 4 5 6 7 8 9; do printf '{"Id":"m0%s","Bells":2,"BestTime":300}' $i; [ $i = 9 ] || printf ,; done)],\"Run\":{\"Mission\":\"$1\",\"Label\":\"Half way\",\"Notes\":\"$3\",\"Stage\":$2,\"Salvage\":33,\"Time\":77.5,\"Squad\":[$4],\"Difficulty\":$5}}"; }
BOT="-autopilot -god"; GO="w:6 at:Carry_on k:Enter until:Playing,60"
for part in $ALL; do case $part in
  first) wipe; play first -screen Title $BOT -keys "w:5 half:none at:New_campaign k:Enter w:2 k:Enter until:Briefing w:3 k:Escape w:3 at:Head_out k:Enter until:Playing,60 in:m01,0,kestrel,bulwark half:none stage:1,300 half:m01,1,kestrel,bulwark quit";;
  again) half m01 1 "" '"bulwark","kestrel"' 2; play again-1 -screen Title $BOT -keys "$GO in:m01,1,bulwark,kestrel stage:2,300 half:m01,2,bulwark,kestrel quit"; play again-2 -screen Title -keys "$GO in:m01,2,bulwark,kestrel say quit";;
  # A phone ends an app without asking it: here the process is killed as soon as a checkpoint has rung.
  killed) half m04 1 "" '"kestrel","bulwark","lamprey"' 1; L="$OUT/killed-1.log"; rm -f "$L"; "$ROOT/.work/$WS/Builds/Ebbfall.app/Contents/MacOS/Ebbfall" -batchmode -logFile "$L" -savekey "$KEY" -uiscale 1 -seconds 1500 -screen Title $BOT -keys "$GO stage:2,900 w:600" > /dev/null 2>&1 & PID=$!
          for _ in $(seq 900); do sleep 0.2; grep -aqE "UIKEYS ok m04,2|UIKEYS FAIL" "$L" 2>/dev/null && break; done; kill -9 $PID; wait $PID 2>/dev/null; was=$(sed -n 's/.*UIKEYS ok m04,2.*notes \[\(.*\)\], .*/\1/p' "$L"); play killed-2 -screen Title -keys "$GO in:m04,2,kestrel,bulwark,lamprey quit"
          have=$(sed -n 's/.*UIKEYS ok running.*notes \[\(.*\)\]$/\1/p' "$OUT/killed-2.log"); [ -n "$was" ] && [ "$have" = "$was" ] || { echo "FAIL  killed: had $was, have $have"; BAD=$((BAD + 1)); };;
  # Leaving the job keeps the checkpoint, the pause page's own "Last checkpoint" too.
  leave) half m01 2 "" '"kestrel","bulwark"' 1; play leave -screen Title -keys "$GO w:3 k:Escape w:2 is:PauseOverlay k:DownArrow w:.5 at:Last_checkpoint k:Enter w:2 k:DownArrow w:.5 at:Go_back k:Enter w:3 until:Playing,60 in:m01,2,kestrel,bulwark half:m01,2,kestrel,bulwark w:3 k:Escape w:2 k:DownArrow w:.5 k:DownArrow w:.5 k:DownArrow w:.5 k:DownArrow w:.5 at:Leave_the_job k:Enter w:2 k:DownArrow w:.5 at:Leave k:Enter until:Campaign,60 w:3 half:m01,2,kestrel,bulwark k:Escape until:Title w:6 at:Carry_on quit";;
  over) half m01 2 "" '"kestrel","bulwark"' 1; play over-1 -screen Title -keys "$GO w:3 k:Escape w:2 k:DownArrow w:.5 k:DownArrow w:.5 at:Start_over k:Enter w:2 k:DownArrow w:.5 at:Start_over k:Enter w:3 until:Playing,60 in:m01,0,kestrel,bulwark half:none quit"; play over-2 -screen Title -keys "w:6 half:none at:Continue quit"
        half m01 2 "" '"kestrel","bulwark"' 1; play over-3 -screen Title -progress 0 -keys "w:6 at:Carry_on k:DownArrow w:1 at:The_chart k:Enter until:Campaign w:4 k:Enter until:Briefing w:3 at:Head_out k:Enter w:2 is:HalfDoneOverlay at:Carry_on k:DownArrow w:1 at:Start_afresh k:Enter until:Playing,60 in:m01,0,kestrel,bulwark half:none quit";;
  won) half m01 5 "" '"bulwark","kestrel"' 1; play won-1 -screen Title -progress 0 $BOT -keys "$GO in:m01,5,bulwark,kestrel until:Debrief,600 half:none say quit"; play won-2 -screen Title -keys "w:6 half:none at:Continue say quit";;
  lost) half m01 3 "" '"kestrel","bulwark"' 1; play lost-1 -screen Title -ui lost -keys "$GO until:Debrief,60 w:3 half:m01,3,kestrel,bulwark quit"; play lost-2 -screen Title -keys "$GO in:m01,3,kestrel,bulwark quit";;
  # Heading out in another job asks first, and only then lets go.
  other) half m05 2 "lit heard" '"kestrel","sandpiper"' 1; play other -screen Title -progress 3 -keys "w:6 at:Carry_on k:DownArrow w:1 k:Enter until:Campaign w:5 k:Enter w:4 until:Briefing w:3 k:Escape w:3 at:Head_out k:Enter w:2 is:HalfDoneOverlay at:Carry_on k:DownArrow w:1 at:Head_out half:m05,2,kestrel,sandpiper k:Enter until:Playing,60 half:none quit";;
  watch) half m01 2 "" '"kestrel","bulwark"' 1; play watch -screen Title -keys "w:6 k:DownArrow w:.5 k:DownArrow w:.5 k:DownArrow w:.5 at:Tidewatch k:Enter until:Briefing w:4 k:Escape w:3 at:Head_out k:Enter until:Playing,60 w:3 half:m01,2,kestrel,bulwark quit";;
  new) half m01 2 "" '"kestrel","bulwark"' 1; play new -screen Title -keys "w:6 k:DownArrow w:.5 k:DownArrow w:.5 at:New_campaign k:Enter w:2 is:ConfirmOverlay at:Keep_my_game half:m01,2,kestrel,bulwark k:DownArrow w:1 k:Enter w:3 is:DifficultyOverlay k:Enter until:Briefing half:none quit";;
  # Saves of 1.0.0 know nothing of all this.
  old) give '{"Version":1,"Difficulty":2,"Salvage":345,"SkirmishBest":7,"SeenEnding":false,"UnlockedRigs":["kestrel","bulwark","sandpiper"],"Missions":[{"Id":"m01","Bells":3,"BestTime":251.5},{"Id":"m02","Bells":1,"BestTime":400.0}],"Upgrades":[{"RigId":"kestrel","Levels":[1,0,2,0]}],"Settings":{"Master":0.5,"Music":0.7,"Sfx":0.9,"Radio":0.9,"ScreenShake":1.0,"Subtitles":true,"DamageNumbers":true,"HighContrastMarkers":false,"ReduceFlashes":false,"Fullscreen":false,"UiScale":1.0,"Quality":2,"Vibration":0.8,"AimAssist":1.0,"TouchScale":1.0,"SwapSticks":false}}'
       play old -screen Title -keys "w:6 half:none at:Continue say quit"; grep -aq "Squall, 2 done, 345 salvage" "$OUT/old.log" || { echo "FAIL  old: not the same save"; BAD=$((BAD + 1)); };;
  # What some jobs remember beside the stage: the road taken, trucks lost, pads raised, whether the alarm was raised, houses lost. The last three remember nothing and only have to start.
  notes) for c in 'm03|2|0,4|"kestrel","bulwark","lamprey"' 'm04|3|{\"Pads\":\"gate_gun,pond_buoy\",\"Kits\":1,\"Pumps\":[0.5,0.0,1.0],\"Mast\":true}|"kestrel","bulwark","lamprey"' 'm05|2|cut heard|"kestrel","sandpiper"' 'm08|4|called|"kestrel","bulwark","anvil"' 'm09|3|01001|"kestrel","bulwark","sandpiper"' 'm06|2|2|"kestrel","bulwark","lamprey"' 'm02|3||"kestrel","bulwark"' 'm07|3||"kestrel","petrel","lamprey"' 'm10|4||"kestrel","bulwark","sandpiper","lamprey"'; do
      IFS='|' read -r m s n q <<< "$c"; half "$m" "$s" "$(printf %s "$n" | sed 's/"/\\"/g; s/\\\\"/\\"/g')" "$q" 1; play "notes-$m" -screen Title -keys "$GO in:$m,$s,$(printf %s "$q" | tr -d '"') w:2 quit"; have=$(sed -n 's/.*UIKEYS ok running.*notes \[\(.*\)\]$/\1/p' "$OUT/notes-$m.log"); want=$(printf %s "$n" | tr -d '\\'); [ "$have" = "$want" ] || { echo "FAIL  notes-$m: wanted $want, have $have"; BAD=$((BAD + 1)); }
    done;;
  # What happens after the checkpoint and would not be undone by a retry is written down when the game is closed: here the call in Load-Bearing.
  later) half m08 4 silent '"kestrel","bulwark","anvil"' 1; play later-1 -screen Title -god -keys "$GO in:m08,4,kestrel,bulwark,anvil w:15 in:m08,4,kestrel,bulwark,anvil quit"; play later-2 -screen Title -keys "w:6 half:m08,4,kestrel,bulwark,anvil quit"; grep -aq "notes \[called\]" "$OUT/later-2.log" || { echo "FAIL  later: the call is forgotten"; BAD=$((BAD + 1)); };;
  # The weather of the job is the one it was left in.
  calm) half m01 2 "" '"kestrel","bulwark"' 0; play calm -screen Title -keys "$GO say quit"; grep -aq "UIKEYS .*Calm, " "$OUT/calm.log" || { echo "FAIL  calm"; BAD=$((BAD + 1)); };;
  # With a controller, a mouse and a thumb; the thumb also takes the long way round, over the chart and the briefing. The pictures are for looking at.
  hands) half m01 2 "" '"kestrel","bulwark"' 1; D="$OUT/shots"; rm -rf "$D"; play hands-pad -screen Title -device pad -keys "w:6 p:DpadDown w:1 at:The_chart p:DpadUp w:1 at:Carry_on p:South until:Playing,60 in:m01,2,kestrel,bulwark quit"
         play hands-mouse -screen Title -res 1920x1080 -shotdir "$D/desk" -shotevery 9999 -keys "w:6 shot:title m:.11,.70 m:.11,.53 w:1 at:The_chart m:.11,.45 w:1 at:Carry_on c:.11,.45 until:Playing,60 in:m01,2,kestrel,bulwark quit"
         play hands-touch -screen Title -progress 0 -device touch -res 2400x1080 -shotdir "$D/phone" -shotevery 9999 -keys "w:6 shot:title t:.09,.53 until:Campaign w:4 shot:chart t:.196,.77 until:Briefing w:4 shot:briefing t:.86,.76 w:2 is:HalfDoneOverlay shot:half t:.955,.95 w:2 is:BriefingScreen t:.86,.76 w:2 is:HalfDoneOverlay t:.1,.54 until:Playing,60 in:m01,2,kestrel,bulwark quit";;
  *) echo "no part called $part"; BAD=$((BAD + 1));;
esac; done
wipe; defaults read $DOMAIN "ebbfall.test.$KEY" > /dev/null 2>&1 && { echo "FAIL  the test's save is still there"; BAD=$((BAD + 1)); }
[ $BAD = 0 ] && echo "savetest: OK" || echo "savetest: $BAD FAILED, logs in $OUT"; exit $((BAD > 0))
