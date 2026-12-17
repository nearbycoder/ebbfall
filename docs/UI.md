# EBBFALL - Interface direction: "The sea is the interface"

Open `art-src/ui-prototype` (run `python3 build.py`, then open index.html) to see it move. It replaces every panel-based screen.

## Look (v2: gritty and realistic)
Nothing is drawn flat. Every object is a photograph of a thing: rendered in Blender with the same light and grime as the game (`art-src/blender/grit.py`), then animated. Brass is verdigrised and
dented, glass is scratched and salt-crusted, rope is frayed and tarred, flags are sun-rotted cloth with stitched patches, paper is stained and creased, lettering is stencilled or chalked on by hand and
has flaked. The sea is dark, heavy and silty, never a cartoon wave. No thick outlines: words get their contrast from a soft dark stain behind the paint, like wet ink in wood. Colour is muted; the only
bright things are the ones that matter right now. Puppets become lamplit crew portraits behind a salt-fogged pane.

## Bright and readable (the client asked for this: "really hard to see... very dull")
The world is grimy; **the interface is the bright thing in it.** Grit lives in texture (flaked paint, frayed edges), never in low contrast.
- Words: full-strength cream `#FFF4DA`, amber `#FFC65C`, coral `#FF8A5E` on a tight dark stain. At least 4.5:1 measured against the real background, 7:1 for job names. Job names 44 px, distances 38 px,
  menu items 70 px or more at 900 px tall. Wear may flake letters but never swallow one.
- Menu: the chosen word is lit orange by the buoy's lamp; words under water glow sea-green `#B8FFE0` like plankton. Nothing selectable is ever dimmed.
- Objects: exposure lifted about 40% over the game sprites, a soft pool of shade behind each cluster, lit glass in the floats, sea-green water with a hard pale waterline, signal flags in full colour.

## Rules
1. **No panels.** No rectangles behind text, no cards, no left-edge accent bars, no pill badges, no grids of boxes. Words are painted straight onto the world, stencilled and worn, over a soft dark stain, or printed on a physical thing.
2. **Every readout is an object** from a salvage crew's world: rope, flags, brass, glass floats, chain, lamplit portraits behind salted glass, buoys, gulls.
3. **Water means something.** In play, water in the glass is damage. In menus, the waterline is the cursor.
4. **At rest, three things on screen:** flags, porthole, crew floats. Everything else arrives, says its piece and leaves. Only one message shows at a time; the rest queue.
5. **It moves like it has weight.** Ropes are simulated, cloth reads the mission's wind, water sloshes when you are hit. Honour reduced motion (Fewer flashes / Camera shake settings).
6. Hold Tab (View on the controller, two fingers on touch) to see everything at once: all job names, the sea chart, crew names, salvage.

## In play
| Job | Object |
|---|---|
| Objectives | Signal flags hoisted on a halyard across the top left. New job: flag goes up, its name is painted beneath for about 2.5 s. Done: the flag snaps down. Optional jobs are small pennants. The rope sags with what is left to do. |
| Hull | Brass porthole, bottom left. Water rises as you take damage, sloshes on hits, the glass cracks below 40%. What is left is painted on its lower rim in per cent, coral when low. |
| Ability | A rope collar winds round the porthole; it turns bright when ready. Gun and secondary reloads live on the crosshair. |
| Squad | Glass fishing floats roped to the porthole, numbered 2-4, each with its own water level. Swapping rigs swaps the glass. Lost rigs sink. |
| Where to go | A gull flies toward the job, distance painted under it, and circles the spot when you are close. Several jobs: one gull each, at most three; jobs at one spot share a gull, and small pictures get fewer. |
| Radio | The speaker's face surfaces behind a salt-fogged pane, lit by a lamp that flickers with the voice; words run along a strip of punched signal tape. Authority voices come on a white form strip instead. |
| Boss | Health is a chain across the top. Links strain, shear and fall. Old Marrow shows bucket teeth that drop out. |
| Deck gun | Brass shells hung on the halyard, only in missions that have them. |
| Salvage | Bits fly into the porthole with the amount painted beside the rig, then gone. |
| Squad order | A semaphore figure pops up over the rig for a second. |
| Checkpoint | A ship's bell swings once at the top and a ripple crosses the screen. |
| Mission title | Painted huge on the ground, alone, then washed off by a wave. |
| What to press | A worn key cap, mouse or pad button over the rig with two or three bright words, gone as soon as it was used. A mission hint nobody acted on comes back twice at most; "hold to see everything" is said once and makes way for anybody who speaks. |
| Trouble | Coral words beside the rig: Hull low, Stunned, Missile!, Taking on water. Hits smear red paint on the side they came from. |
| Everything | Hold Tab, View or the chart button: sea chart, all job names, crew and machine names, salvage. Let go and it is gone. |

## Out of play
- **Title:** key art with the waterline as cursor; a bell buoy floats beside the choice; words below are under water but readable.
- **Pause:** the sea rises over the battlefield and the choices bob on it.
- **Campaign:** keep the sea chart, full screen. Missions are bottles with a note inside; picking one uncorks it and the briefing unrolls. Tides and gulls move on the chart.
- **Briefing:** the speakers' lamplit portraits over the story still. Pick your crew by hooking rigs onto a rope.
- **Garage:** the rig hangs on chains in the ferry's car deck. Upgrades are luggage tags tied to the actual part they change; pulling a tag bolts it on.
- **Debrief:** three real bells to ring. Losing brings the Authority's form, stamped "Repossessed" (keep it: paper is the Authority's thing, not ours).
- **Settings:** sliders are sounding lines with knots; toggles are brass cleats.

## Controls: Xbox controller, keyboard and mouse, touch (the client asked for all three, shown properly)
"Make sure it has touch controls, keyboard and mouse controls, as well as gamepad controls. Use the Xbox controller scheme and design for the in-game controls to show."

**One scheme, three ways in.** The game always shows the controls of the device touched last, and changes over at once, mid-sentence if need be.

| Action | Xbox controller | Keyboard and mouse | Touch |
|---|---|---|---|
| Drive | Left stick | WASD or arrows | Left thumb, anywhere on the left half |
| Aim | Right stick | Mouse | Right thumb, anywhere on the right half |
| Main gun | RT | Left button | Push the right thumb past the ring and it fires |
| Second weapon | LT | Right button | LT button |
| Ability | A | Space | A button |
| Deck gun | X | X | X button (only there when shells are left) |
| Squad order | Y | F | Y button |
| Swap rig | LB, RB | Q, E | Tap a crew float |
| Pick rig 1-4 | D-pad up, right, down, left | 1 2 3 4 | Tap a crew float |
| See everything (hold) | View | Tab | Two-finger press |
| Pause | Menu | Esc or P | Menu button, top right |
| Menus | Left stick or D-pad, A selects, B goes back | Arrows or mouse, Enter, Esc | Tap |

**Never write a control as text** ("D-UP", "LMB", "SPACE"). Always show its picture:
- `new ControlGlyph(PlayerAction.Ability, 56)` is a VisualElement showing the real button for the device in use: green A, red B, blue X, yellow Y, bumpers, triggers, sticks, D-pad with the right arm lit, key caps, a mouse with
  the right button lit, touch rings. It redraws itself when the device changes. `Held = true` presses it in; `Pulse()` makes it bounce. 44 px is the smallest size allowed at 1080p; 56 to 72 in prompts.
- `ControlArt.Get(PlayerAction.Ability)` gives the same picture as a Sprite, for SeaPen or for the ground. `ControlArt.Changed` fires when pictures must be refreshed.
- `PlayerInput.Device` is `Keyboard`, `Gamepad` or `Touch`; `PlayerInput.UsingTouch`, `UsingGamepad`; `PlayerInput.DeviceChanged`. `PlayerInput.Peek` is true while "see everything" is held.
- The glyphs are bright, glossy and undamaged on purpose: they are the one thing that must be read in a tenth of a second.

**Menus:** every screen shows its two or three controls along the bottom edge as glyph + painted word ("A Select", "B Back", "Y Reset"), and each of those pairs is itself clickable and tappable, so touch players always have a way back.
Anything you can tap is at least 88 px tall at 1080p with 12 px between neighbours. No hover-only information. Lists scroll by dragging.

**On touch in play** `Scripts/UI/Controls/TouchControls.cs` draws the thumb rings and the LT, A, X, Y and Menu buttons by itself (do not draw them again). The HUD must make room: while `PlayerInput.UsingTouch` nothing but those lives in the
bottom 45% of the screen; the hull porthole and crew floats move to the top centre at 80% size, ability collar stays on the porthole. Crew floats take taps: give each `pickingMode = Position` and call `SquadController.I.SwapTo(slot)` on pointer down.
Any finger that lands on an element that can be picked is left alone by the thumb sticks, so leave full-screen layers and everything that is only to look at on `PickingMode.Ignore`, or the sticks go dead there.
Beside each button, on the far side from the thumb, stands a small stencil of what it does right now: the rig's second weapon, its own trick, a shell, a signaller. `ControlArt.Deed(action, rig)` gives it; the pictures are drawn by `art-src/ui-sea/deeds.py`. Two round arrows beside the crew floats say that they can be tapped.
The layout is measured in thumb rings from the edges of the safe area (`TouchControls.Stick`, `FanWide`, `FanTall`, `MenuSize`); `TouchInput.Inset` says what a notch takes, the web build asks the browser for it and takes off what the page itself already keeps clear (`Plugins/WebGL/EbbScreen.jslib`). To see it without a phone: `-device touch -res 1688x780 -notch 94,0,94,42`. The controls wait until the loading water has run off them (`UiRoot.Flooded`), and their small pictures until the mission's name has been read.
The Menu button sits in the top right corner (about 130 units square inside the safe area): keep it free while `PlayerInput.UsingTouch`. LT, A, X and Y only appear while they would do something, A and LT show their own recharge, X shows how many shells are left.

**Settings** gets a Controls page: a large drawing of the Xbox controller with each control named at the end of a painted line, a tab each for keyboard and mouse and for touch. Picture: `ControlArt.Pad` (Sprite, 1600x1176), with `ControlArt.PadSpots[PlayerAction.Primary]` and so on giving
each control's place as 0..1 from the top left corner (`Slot1` is the middle of the D-pad). For the other tabs use `new ControlGlyph(action, 64, InputDeviceKind.Keyboard)`: the third argument pins a glyph to one device.
Settings to offer, all in `SaveSystem.Data.Settings`: Vibration (`Vibration`, slider 0..1), Aim assist (`AimAssist`, slider 0..1), Touch control size (`TouchScale`, 0.75..1.35), Swap sticks for left-handers (`SwapSticks`). After changing Swap sticks call `ControlArt.Refresh()` so the glyphs follow. Moving the Vibration slider should call `Haptics.Push(0.6f, 0.4f, 0.2f)` so the player feels it.
All of this code exists now (`Scripts/UI/Controls/`, `Scripts/Player/TouchInput.cs`, `Haptics.cs`).

## Must not break
Full keyboard, mouse and gamepad use, text at least 24 px at 1080p, contrast of 4.5:1 for painted words (dark stain behind), UI scale setting, 720p to ultrawide, no per-frame allocations, about 1.5 ms per frame on the web.

## Kit
The parts every screen is made of. Code in `Scripts/UI/Sea`, art in `Resources/UI/Sea`, shaders `SeaInk`, `SeaTide`, `SeaWave.hlsl`. See all of it moving: `tools/play.sh <ws> -screen Title -ui lab -labpage N`, or `?ui=lab&labpage=N`
on the web (0 words, 1 glass and gear, 2 paper and tags, 3 settings rows, 4 tide menu; left and right turn the page). `SeaLab.cs` and `SeaScene` in it are meant to be copied from.

**How it works.** Every part is a `SeaThing`: a `VisualElement` that ticks itself while it is on screen, draws with `Paint(SeaPen)`, and does nothing else per frame. All of them, words included, share one material and one 2048x4096 atlas, so a
whole HUD is a few draws. Sizes are interface units (1080 tall at scale 1). Things are placed like any element: `thing.At(x, y)`, or styles.

### Words
```csharp
var job = new SeaWord("Break the toll stations", 50);                       // cream stencil paint on its own dark stain
var count = new SeaWord("2 of 3", 42, SeaPaint.Amber);                      // Cream, Amber, Coral, Dim, Glow
var line = new SeaWord(text, 40, null, SeaFace.Plain) { Wrap = 700 };       // long text. SeaFace.Form is the Authority's typewriter
job.Lit = true;                // chosen: glows like lamp light
job.Wet = true;                // obeys the waterline of the screen: turns plankton green where it is under
paper.Add(new SeaWord("Salt and Rust", 66).Printed());                      // ink on paper. Printed(SeaPaint.Stamp) red, Printed(SeaPaint.Cobalt) blue
body.Even();                                                                // wrapped text: lines of about the same length, no word left alone
y += title.TextHeight + title.Tail;                                         // room under a big word whose g or y hangs down
line.Type("I can see the first one from here.", 40);                        // types itself; Finish(), Done
```
Use 40 or more for anything that matters and never under 24. Words need no box, shade or outline of their own: every paint measures 4.6:1 or better on bare salt and on dark water.

### The tide
```csharp
_tide = new SeaTide { Behind = art, PictureAbove = true, Dusk = 0.8f };     // title: a picture above and below the water. Add it FIRST, under everything
_tide.Jump(1.2f); _tide.Level = 0.5f;                                       // start drowned, then fall to half way. 0 foot, 1 top; LevelY takes units from the top
_tide.Splash(30); _tide.Drown(() => Game.I.SetState(next));                 // leave a page under water
var pause = new SeaTide { Dim = 0.25f }; Root.Add(pause); pause.Snapshot(); pause.Jump(-0.05f); pause.Level = 0.7f;    // over the running game
```
`Snapshot()` photographs the mission once, so call it when the page opens and not every frame. `-ui flood` in a mission shows it. One tide per page. `LineAt(x)` says where the surface is.

### Pages and the wave between them
Every change from one page to another is washed over by a wave, by itself: `Game.I.SetState(GameState.Garage)` is enough. Anything else that has to happen out of sight goes under the same wave:
```csharp
Host.Wash(() => Game.I.StartMission(def, squad));        // the sea closes, then this runs. Starting, retrying and leaving a mission all need it
class MyPage : UiScreen {
    protected override void Build() {
        Water = new SeaTide { Behind = art, PictureAbove = true }; Water.Jump(Again ? 0.4f : 1.2f); Root.Add(Water);     // tell the page which sea is its own and the wave rises out of it. Set Level from Tick
        Root.Add(Hints((PlayerAction.Confirm, "Select", Choose), (PlayerAction.Back, "Back", () => Back())));            // the pair or two of controls along the foot, clickable
    }
    protected internal override void Resized() => Rebuild();         // window or interface size changed: build again, highlight kept. Again is true meanwhile
    protected internal override void Covered(bool on) { }            // an overlay opened on this page (true) or closed (false): get the words out of its way
}
```
Overlays: `Borrow()` hands you the sea of the page below (or brings one over the running game), `Below` is that page, `OwnWater` says which it was, and `Drain()` returns the seconds the water needs to run off while the overlay closes.
`Host.Washing` is true while the sea is closing: no key reaches the old page and its `Tick` stops. `new ConfirmOverlay(title, body, yes, act, no)` asks before anything is lost. `menu.Hold()` gives a `SeaMenu` the waterline back after `Release()`.
`UiStoryPlayer(panels, done, skip)` plays story stills: add it, call its `Tick`, pass on `Advance` and `End`. It brings its own water. A caption goes at the lower left. Where somebody stands there, give that picture a line in `UiStoryPlayer.Places`: the free space for the words, and the height in the picture where the sea should stand.

`Ui.TitleArt` is the picture for the title and everything that has no still of its own (a wider one on wide screens). `SeaTide.PictureX`, `PictureY` and `Slack` say where a point of the picture behind the water is on screen and how far the picture can be moved, which is how the title's first waterline lies on the picture's horizon.

**Playing it from a script.** `-keys "w:1 k:DownArrow k:Enter w:2 is:SettingsOverlay p:East c:.3,.5 t:.5,.5 shot:name burst:8,0.1 until:Playing say"` presses real keys, pad buttons, mouse and touch on any page, also while the game is paused. `td:.4,.5,.6,.5` drags a finger; after `play:1` the fingers are for the thumb controls of a running mission. All commands are in `Dev/UiKeys.cs`.

### Menus and focus
```csharp
var menu = new SeaMenu(_tide); menu.Add("Continue", Go, "Next job: Toll Road"); Root.Add(menu); Root.Add(menu.Buoy); FirstFocus = menu.First;
```
The waterline is the cursor. For anything else that can be chosen, wrap it: `new SeaItem(act, tag)` and react in `HotChanged += on => tag.Hot = on`. Keyboard, pad and mouse share that one highlight, sounds included, and a click on open water does not lose it; `SeaFocus` finds the next thing in the
direction pushed. Return `true` from `Steer` to keep left and right. `-screen Title -ui check` plays 25 input tests (`SEACHECK` in the log).

### Settings rows
```csharp
col.Add(new SoundingLine("Music", v, 0, 1, 0.1f, x => Mathf.RoundToInt(x * 100) + "%", x => Set(x)));      // slider
col.Add(new CleatSwitch("Radio subtitles", on, x => Set(x)));                                              // toggle
```

### In play
```csharp
_flags = new Halyard(880); _flags.Hoist(o.Id, SeaFlags.For(o), o.Text, "1 of 3", o.Optional); _flags.Say(id, text, tally); _flags.Lower(id, failed); _flags.ShowNames = peek;
_hull = new Porthole(134); _hull.Rig = UnitArt.Get(u.Def); _hull.Full = u.Hp01; _hull.Charge = u.AbilityReady01;      // water, slosh and cracks follow by themselves
_radio = new Porthole(190) { Charge = -1 }; _radio.Portrait = Ui.Portrait(id); _radio.Talk = 1;  // a face in the lamplight; Faces.Frame in SeaGlass.cs says where each head is and how much light it needs
_crew = new CrewFloats(3); _crew.Moor = new Vector2(-70, 46); _crew.Set(i, art, hp01, lost); _crew.Call(i);
_gull = new Gull(); _gull.Target = screenPoint; _gull.Face = angle; _gull.Circle = 84; _gull.Label = "180 m"; _gull.Away = true;
_tape = new SignalTape(1080) { Tuck = 90 };      // Tuck: how much the radio porthole covers
_tape.Say("Jory", text, 40, official: false); _tape.Finish(); _tape.Roll();
_chain = new ChainBar(); _chain.Announce("Foreclosure", "Captain Stroud's landship"); _chain.Full = boss.Hp01;       // links strain, shear and fall: add it before the radio, or they drop in front of the words
_bell = new SeaBell(150); _bell.Ring();
```

### How the play interface is put together (`Sea/Hud*.cs`)
`Hud.cs` places everything; `HudHalyard` flags and shells, `HudGulls`, `HudCrew` porthole and floats, `HudVoices` radio, Authority slip and notices, `HudNear` what gathers round the rig (prompt, warning, damage, squad order, words in the world), `HudAim` crosshair, `HudTitle`, `HudPeek`, and `HudFloor` the queue. Its own pictures are in `Resources/UI/Hud` (`art-src/blender/ui_hud.py`, then `art-src/ui-sea/hud.py`).
- **One message at a time.** Ask `HudFloor` for the floor before saying anything, with a `HudVoice` for how much it matters; a radio line in the queue waits up to 3 s for a notice that is being read (`MissionDirector.HoldLine`).
- **Nothing lies on top of anything.** `HudView.Keep` is a table of the places taken this frame (flags, radio, thumbs, menu, names, prompt...). Whatever floats asks `HudView.Clear(rect)` and moves if the answer is no. A new part must fill in its own entry.
- Words in the world go through `Fx.Text`, machine names through `HudNear.Sign`: both come out at full size and crisp at every zoom.
- Below 900 units of height (interface size 1.2 and up on a 16:9 picture) or with touch, `UiHud.Layout` moves the radio, bunches the floats and uses one gull.
- Try it without playing: `-ui hud` (every part in turn), `-ui boss`, `-ui order`, `-ui trouble`; `-keys "h:Tab:3"` holds the chart open. Code: `Dev/HudDemo.cs`.

### On shore
```csharp
var page = new SeaSheet(SeaSheetKind.Paper, 560, 720, tilt: -2).Unroll(); page.Add(word);       // Paper, Form (the Authority), Scrap
var tag = new LuggageTag("Long barrel", "350 salvage", 320); tag.Hot = true; tag.Pull();        // hangs from (0, 0)
var note = new BottleNote(250); note.Open(); note.Set(BottleNote.State.Empty);
new SeaLantern(130); new RopeLine(a, b, 16, 1.06f, hawser: true) { FinishEnd = true }; new Buoy { Afloat = false, X = 900, Y = 400 };
```

### Between missions
Code in `Scripts/UI/Shore`, pictures in `Resources/UI/Shore` (loaded when a page needs them), shader `SeaChart`. Four pages use them: `CampaignScreen`, `BriefingScreen`, `GarageScreen`, `DebriefScreen`.
```csharp
var chart = new SeaChart { Level = 0.17f, Rough = 0.4f }; chart.Fit(Host.Size); chart.ToPage(new Vector2(1044, 322));   // real water on a paper chart; places are chart units, 1920x1080
chart.Lantern = site; chart.Beam = 1; chart.BeamAngle += dt; chart.Bore();                                             // Bore: a wave crosses the whole sheet, read BoreAt
var talk = new LampTalk(m.Briefing, Host.Size, h * 0.375f, h * 0.215f, done);                                         // a talk through portholes: Tick, Advance, End
Shore.Hung(pen, "kestrel", 0, 0, 350); var rig = new HungRig("kestrel"); rig.Fit(track, level); rig.Paint(pen, w, ghost, shine, down);   // a rig on chains, with the parts that are fitted
var sparks = new SparkShower(); sparks.Burst(at, 54); Shore.Chalked("Open the wreck", 46); new ChalkPlan(MapPlan.For(def), 400, wait: 0.7f);
```
- Goals, crew and the way back: `BriefingScreen.Known(def, crew)` opens a job without its story and with that crew on the rope. `GarageScreen.ReturnTo` says where Back leads.
- Arrows and stick on the chart go through `CampaignScreen.Walk`: the next or previous job on the twine wins, then whatever lies nearest that way. If a place in `ChartSites` moves, check that every bottle can still be reached.
- Pages scale with `Mathf.Min(h / 1080, w / 1720)`, so a 4:3 tablet works too. Build them from `Host.Size` and let `Resized` rebuild.

### Making a new part
```csharp
class Hook : SeaThing {
    readonly SeaPiece _p = SeaArt.Get("hook"); Swing _s;                                        // look pieces up once
    public Hook() => Fix(80, 120);
    protected override bool Step(float dt) { _s.Step(dt, 5, 1.2f); return true; }               // true: repaint
    protected override void Paint(SeaPen pen) { pen.Around(40, 0, _s.Angle); pen.Shadow(_p, 6, 9, 80, 0, 0.5f, 0); pen.Pic(_p, 0, 0, 80, 0, 0.5f, 0); pen.Home(); }
}
```
The pen also has `Rope`, `RopeEnd`, `Cloth`, `Water`, `Face`, `Rig`, `Image`, `Pool` (shade, or light with `light: 1`), `Nine`, `Text`, and `Cut` for things behind round glass. Weight comes from `Swing`, `SeaRope`, `Slosh` and `Sea.Ease`.
Pieces: bell block bottle bottle_empty bottle_open buoy cleat cleat_rope cork crack crack2 flag_{dare find hold home kill light move spare tank toll} float_net form glass gull0-7 hawser hook knot lantern lantern_off lead link link_cut
link_edge paper porthole ring rope rope_end scrap shell tag tag2 tag3 tally1-4 tape.

### Traps
- **Behind the interface there is no picture.** `backdropFilter` works in the web build but costs an extra copy of the screen and shows nothing in the test harness, so the tide uses a snapshot instead. `filter` works everywhere; nothing here needs it.
- **There is no style sheet to lean on.** `Resources/UI/Ebbfall.uss` holds only the font of plain labels and the full-bleed `layer`. Everything is placed in code, and `Ui` (`UiKit.cs`) keeps the few helpers that are left: `Layer Show Move IgnorePicking Tex Story Portrait Num Metres Clock Pretty`, and `UiMotion.Play` for one-off movement.
- A parent of `Wet` words must not carry `UsageHints.DynamicTransform` or `GroupTransform` either: the words then miss its movement and change colour at the wrong height.
- Custom shaders get world positions from the element's own transform. Do not put `UsageHints.GroupTransform` on a parent, and do not give a thing a second material: it breaks the batch.
- Parts of a hidden page stop only when the page is taken off the panel or the part itself is hidden (`display: none` on it). `UiScreen` pages clear themselves on Exit.
- Per frame, no string building and no lambdas that capture locals. Set `Text`, `Label` or a tally only when the number changes.
- Reduced motion: use `Sea.Motion` for idle movement, `Sea.Calm` before anything that flickers, `Sea.Jolt` for hits, `Sea.Lamp` for lamps.
- `-seaperf` (or `?seaperf`) logs what the parts cost every 240 frames. `-uiscale 1.4` sets the interface size, `-calm` turns on reduced motion, `-progress 3` marks jobs as done, `-ui pause` and friends open a page: `Dev/UiSwitches.cs`.

### Rebuilding the art
Renders: `art-src/blender/ui_sea.py`, cloth and flags: `art-src/ui-sea/cloth.py`, lettering sheet: `font.py`, finished pictures in `art-src/ui-sea/pieces`, then `python3 art-src/ui-sea/pack.py art-src/ui-sea/pieces game/Assets/Ebbfall/Resources/UI/Sea`. The atlas is full (4085 of 4096 rows): a large new piece needs
another one to shrink.
Pages between missions: `art-src/blender/ui_shore.py` renders the hung rigs and every upgrade part (`rig:kestrel`, `parts:kestrel`), the hull, the car deck and the things on the chart; `art-src/ui-shore/chart.py` draws the chart and digs the sea bed at the same
places as `ChartSites`; then `python3 art-src/ui-shore/pack.py <renders> <parts> <chart work> game/Assets/Ebbfall/Resources/UI/Shore`. A changed rig model needs its `rig:` and `parts:` jobs run again.
