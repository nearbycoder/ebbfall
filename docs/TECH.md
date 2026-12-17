# EBBFALL - Technical guide

Unity **7000.0.0b1** (Unity 7 beta; tag `unity-6.3` is the last state on 6000.3.29f1), URP 2D 17.7, Input System 7, UI Toolkit. Linear colour. CoreCLR on desktop, IL2CPP on the web.
Target: WebGL2 in browsers at 60 fps (phones too, with their own picture file), plus macOS (Apple silicon), Windows and Linux. Published on GitHub Pages: no file may reach 100 MB, and the host cannot send the headers web threads need.

Unity 7 features we use or may use: custom shaders on interface elements (`style.unityMaterial = new MaterialDefinition(mat)`, HLSL on `UnityUIE.cginc` in the editor's `CGIncludes`), interface filters
(`FilterFunctionDefinition`, `backdropFilter`, `boxShadow`), PhysicsCore2D (`Unity.U2D.Physics`, incl. `PhysicsDestructor`). API docs: the `*.xml` files in `<editor>/Unity.app/Contents/Resources/Scripting/Managed/UnityEngine/`.
Always prove a new feature in a real web build too before depending on it.

## Layout
```
game/            Unity project (all content under Assets/Ebbfall)
  Scripts/Core      Types, events, save data, Game (state machine)
  Scripts/Data      Plain C# catalogs: units, weapons, upgrades, characters
  Scripts/World     MapData, MapBuilder, World (terrain, water, props, weather), NavGrid
  Scripts/Units     Unit (partial class), projectiles, pickups
  Scripts/AI        UnitBrain and archetypes
  Scripts/Player    Input, SquadController
  Scripts/Missions  MissionScript DSL, MissionDirector, one file per mission
  Scripts/FX        Fx (effects), CameraRig
  Scripts/Audio     AudioDirector
  Scripts/UI        UI Toolkit screens and HUD
  Scripts/Dev       DevBoot (headless harness), Autopilot
  Resources/        Everything loaded by name at runtime
art-src/blender  Sprite generators (ebbkit.py is the shared kit)
art-src/print    Portraits, story panels, icons, logo
art-src/audio    Music and sound synthesis
site/            Marketing site (GitHub Pages)
tools/           Build, check and playtest scripts
```

`docs/GDD.md` is the design bible, `docs/MISSIONS.md` the campaign script, `docs/UI.md` the interface direction.

## Everyday commands (run from the repo root)
- `tools/check.sh` - type-check all C# in ~1 s. Run it after every edit.
- `tools/unity.sh <workspace> Dev` - real build (about 1 min) in a private clone `.work/<workspace>`. Safe to run in parallel with other workspaces. Use your own workspace name. Never open Unity on `game/` directly.
- `tools/play.sh <workspace> -mission sandbox -autopilot -seconds 30 -shotdir "$PWD/shots/<you>" -shotevery 5` - headless run with screenshots and a `DEVRESULT {...}` summary. `-screen Campaign` etc. for menus. **Look at the screenshots.** Work is not done until it looks right in the running game.
- Flags: `-mission m01..m10|tidewatch|sandbox [-stage N] [-squad a,b,c] [-difficulty ..]`, `-screen Title|Campaign|Briefing|Garage|Debrief|Epilogue|Credits`, `-autopilot [-god] [-profile]`, `-seconds S`, `-shotdir DIR -shotevery S [-shotfrom S]`, `-res WxH -fps 60`, `-nohud`, `-device touch|pad|key`, `-uiscale 1` (otherwise the size saved on this machine counts), `-nodebris`. `-mission sandbox -stage 10` runs the in-game checks (about 7 minutes). With `-mission` or `-screen` time runs in fixed steps, so nothing is saved and the Fidelity ladder rests.
- `-savekey NAME` saves for real, under a name of its own, so the player's save on this machine is neither read nor written. `tools/savetest.sh <workspace>` uses it: it plays to checkpoints, closes or kills the game, starts it again and carries on (`-keys` steps `stage:`, `half:`, `in:`, `quit`, `wipe`, see `Dev/UiKeys.cs`).
- The same flags work in the browser: `?dev=-mission+m03+-autopilot`. `?pack=phone` or `?pack=desk` overrules which pictures are fetched.
- `node tools/webtest.mjs <build dir> <out prefix> ...` plays a web build in a private headless Chrome: time to play, frame times, graphics memory by format, pictures, keys, touches (`--tap`, `--drag`, `--turn`), slow lines (`--mbps`, `--cpu`), other chips (`--mask s3tc,bptc` is a phone), a subfolder (`--sub ebbfall/play`). The options are listed at its top.
- `swift tools/safaritest.swift <build dir> <out prefix> ...` does the same in Safari's engine, off screen, and prints what the page's process holds.
- `tools/check.sh` compiles against `.work/_base`. After a change to `Packages/manifest.json` run `tools/unity.sh _base Dev` again, or code that uses a removed module passes the check and fails in the build.

## World conventions
- 1 world unit ~ 1 metre. Ground plane = world XY, 1:1 on screen. Height z is drawn as +Y * 0.7002 (`Proj.HeightToY`).
- Headings: degrees, 0 = east (+X), counter-clockwise.
- Light from the upper left; shadows fall to the lower right (direction (0.72, -0.69) on the ground, length ~0.9 x height).
- Sorting layers back to front: Ground, Decal, Shadow, World, Air, Fx, Overlay. World layer sprites use `Layers.SortY(groundY)`.
- The camera shows ~21 units vertically at rest. At 1080p that is ~51 px per unit; sprites are authored at 64 px per unit.

## Art file formats (Resources/Art)
**Units/** from `ebbkit.export_unit`: `<id>_hull.png`, `<id>_shadow.png` (half resolution), optional `<id>_turret.png`, and `<id>.json`:
`{id, ppu, headings:32, cols:8, hull:{cell,lift}, turret:{cell,lift}, mount:[x,y,z], muzzles:[[x,y,z],...], ...extra}`. Sheets are 8 x 4 cells, row-major from the top-left;
frame i faces i*11.25 deg CCW from east. The cell centre is the unit origin raised by `lift` units, so the sprite pivot in a cell is (0.5, 0.5 - lift/cell).
Turret sprite position = hull position + rotate(mount.xy, heading) + (0, mount.z*0.7002). Muzzle world = turret position + rotate(muzzle.xy, turretHeading) + (0, muzzle.z*0.7002).
At runtime pick the nearest frame and rotate the sprite by the remaining (at most 5.6 deg) so turning looks continuous.
Optional extra sheets: `<id>_rotor.png` etc, declared in the json by the artist (`"rotor": {"cell":..,"frames":..}`).
Wrecks: `<id>_wreck.png` single image 1 cell, plus `"wreck":{"cell":..,"lift":..}`.
**Props/** from `ebbkit.export_prop`: `<id>.png`, `<id>_shadow.png` (half res) and `<id>.json` `{id, ppu, w, h, lift, solid, hp, states, flat}`. Pivot (0.5, 0.5 - lift/h). Variants: `<id>2.png`...; states: `<id>_<state>.png`.
Props are not rotated at runtime except `flat` ones (decals) since light is baked; the `Rot` value picks a variant or mirrors nothing.
**Ground/** tileable 1024 px textures covering 12 x 12 units: `silt, salt, cracked, road, rock, deck` as `<name>.png` (colour) + `<name>_n.png` (normal, OpenGL Y+), `water_n.png`, `foam.png`.
**FX/** flipbook strips: `<id>.png` + `<id>.json` `{id, cols, rows, frames, fps, ppu, additive, pivotY}`; soft particles `p_smoke, p_spark, p_dust, p_glow, p_ring, p_debris` (single 256 px, white, alpha).
**Portraits/** `<character>.png` 768 x 960, transparent outside the bust shape allowed. **Story/** `<id>.png` 1920 x 1080.
**Audio/Music/** `<id>_calm`, `<id>_combat` equal-length loops (OGG/WAV 44.1k stereo) or a single `<id>`. **Audio/Sfx/** `<id>.wav` mono, variants `<id>_1.wav`, `<id>_2.wav`...; `voice_<character>_<n>.wav`; `amb_*` stereo loops.
Loading code must tolerate missing files (fallback shape or silence, one warning) so modules can land in any order.

## Effects and speed
- **Debris** (`FX/DebrisField*.cs`): the picture of whatever dies is cut up by `PhysicsDestructor`; each piece is a body in a private PhysicsCore2D world seen from above, with height, tumbling and floating added. At most 300 pieces; resting ones cost nothing. Without the module, plain shards take over.
- **Fidelity** (`FX/Fidelity.cs`): the quality setting is the ceiling. While frames come late the picture goes down one rung at a time (grain, fine bloom, render scale 0.88, effects grade, then down to scale 0.5), and up again after a long steady stretch. World and effects code reads `Fidelity.Grade`, never the setting.

## The web build
`tools/unity.sh <ws> Web` (`UNITY_ARGS=-quick` for a fast, larger one without the phone file). Read the `BUILD web pack` lines and `size-report-WebGL*.txt` beside the build.
- **Two picture files, one code base.** `Editor/WebTextures.cs` builds twice. Computers get crunched DXT and BC7. Phones cannot read those: the player would unpack every sheet to four bytes a pixel (566 MB of graphics memory in m03 instead of 222). They get ASTC with the sheets at 0.7 and the painted pages at 0.8, because the page renders at most 900 lines there (about 150 MB). `Fit` is called last in every import rule and turns the web settings into phone settings; a sheet that code cuts by pixel numbers must be listed there as `whole`. The pack step stops if the two builds do not share the same code.
- **Packing** (`Editor/WebPack.cs`, `Editor/WebAudio.cs`): GitHub Pages cannot announce a Content-Encoding, so data and code are cut into gzipped pieces named after their contents. The page fetches them side by side, unpacks them with `DecompressionStream` and keeps them in the browser's cache. Sounds are encoded again with `afconvert`, so make releases on a Mac.
- **The page** (`WebGLTemplates/Ebbfall/index.html`) picks the file (ASTC on handhelds and wherever DXT or BC7 is missing), waits for a tap on phones, holds the game while a phone is upright, keeps clear of the notch, and wakes the sound. It also works around two faults, both explained there: `invalidateFramebuffer` is kept from Safari (it cost 20 ms a frame), and Chrome's `WebAssembly.promising` is hidden from the engine (7000.0.0b1 stopped at the first touch). Try without them after every Unity update.

## Phones
- `tools/android.sh <workspace>` builds and signs the `.apk`, `tools/ios.sh <workspace>` an unsigned `.ipa`. What only phones need is in `Scripts/Core/Phone.cs`.
- Test flags reach the Android app too: `adb shell "am start -n com.halyardcompany.ebbfall/com.unity3d.player.UnityPlayerGameActivity -e unity '-mission m01 -stage 1 -autopilot'"`.
- The Android emulator on a Mac now draws through KosmicKrisp, and there the battlefield comes out green or magenta, in other places and colours from one start to the next. It is that driver: MoltenVK, lavapipe and OpenGL ES on top of KosmicKrisp itself all draw it correctly, and so does the game without Unity's bloom and colour grading. Start the emulator with `ANDROID_EMU_VK_ICD=moltenvk ANDROID_EMU_VK_SELECT_ICD=moltenvk`.
- Do not put OpenGL ES before Vulkan in the Android settings: a device that only has ES 3.0 then refuses to start the game, even when it has Vulkan.

## Releasing
`tools/release.sh 1.0.0` on a Mac builds everything in `.work/release` (about 20 minutes) and writes `dist/ebbfall-1.0.0-{mac,windows,linux}.zip` (game, README.txt, licences), `dist/SHA256SUMS.txt` and `dist/pages`, which is the website with the game in `play/`. `PLATFORMS="Web"` builds only some, `PLATFORMS=none` only packs. It refuses files GitHub would refuse. The Mac app is sealed without a certificate, which macOS needs in order to offer "Open Anyway". Publishing is done by hand.

## Code rules
- Namespace `Ebbfall`. Public surface in `Types.cs`, `GameEvents.cs`, `Unit.cs`, `World.cs`, `MissionScript.cs`, `SquadController.cs`, `Fx.cs`, `AudioDirector.cs` is a contract: you may add members, never change or remove them.
- Only edit files you own. If you need something from another module, add it on your side, or describe it in your final report.
- No per-frame allocations in hot paths. Pool projectiles and effects. WebGL is single threaded: budget ~6 ms of script per frame with 40 units alive.
- Everything loads via `Resources.Load`. No Addressables, no third-party packages, no reflection tricks (IL2CPP strips them). Runtime shaders live in `Assets/Ebbfall/Shaders` and are force-included by ProjectSetup.
- Game time uses `Time.deltaTime`; pause is `timeScale = 0`; UI animation uses unscaled time.
- Static state must be safe across mission reloads (clear pools of destroyed objects).
- Comments explain why, briefly. No TODOs left behind.
- Original work only. Never copy art, audio, text, level layouts or code from other games. Third-party: only OFL fonts, with their licence files.
