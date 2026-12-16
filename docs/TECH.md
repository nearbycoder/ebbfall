# EBBFALL - Technical guide

Unity **7000.0.0b1** (Unity 7 beta; tag `unity-6.3` is the last state on 6000.3.29f1), URP 2D 17.7, Input System 7, UI Toolkit. Linear colour. CoreCLR on desktop, IL2CPP on the web.
Target: WebGL2 in desktop browsers at 60 fps, plus macOS (Apple silicon), Windows and Linux. Published on GitHub Pages: no file may reach 100 MB, and the host cannot send the headers web threads need.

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
- `tools/play.sh <workspace> -mission sandbox -autopilot -seconds 30 -shotdir "$PWD/shots/<you>" -shotevery 5` - headless run with screenshots and a `DEVRESULT {...}` summary. `-screen Campaign` etc. for menus. See DevBoot.cs for flags. **Look at the screenshots.** Work is not done until it looks right in the running game.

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

## Code rules
- Namespace `Ebbfall`. Public surface in `Types.cs`, `GameEvents.cs`, `Unit.cs`, `World.cs`, `MissionScript.cs`, `SquadController.cs`, `Fx.cs`, `AudioDirector.cs` is a contract: you may add members, never change or remove them.
- Only edit files you own. If you need something from another module, add it on your side, or describe it in your final report.
- No per-frame allocations in hot paths. Pool projectiles and effects. WebGL is single threaded: budget ~6 ms of script per frame with 40 units alive.
- Everything loads via `Resources.Load`. No Addressables, no third-party packages, no reflection tricks (IL2CPP strips them). Runtime shaders live in `Assets/Ebbfall/Shaders` and are force-included by ProjectSetup.
- Game time uses `Time.deltaTime`; pause is `timeScale = 0`; UI animation uses unscaled time.
- Static state must be safe across mission reloads (clear pools of destroyed objects).
- Comments explain why, briefly. No TODOs left behind.
- Original work only. Never copy art, audio, text, level layouts or code from other games. Third-party: only OFL fonts, with their licence files.
