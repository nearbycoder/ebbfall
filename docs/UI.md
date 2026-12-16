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
2. **Every readout is an object** from a salvage crew's world: rope, flags, brass, glass floats, chain, paper puppets, buoys, gulls.
3. **Water means something.** In play, water in the glass is damage. In menus, the waterline is the cursor.
4. **At rest, three things on screen:** flags, porthole, crew floats. Everything else arrives, says its piece and leaves. Only one message shows at a time; the rest queue.
5. **It moves like it has weight.** Ropes are simulated, cloth reads the mission's wind, water sloshes when you are hit. Honour reduced motion (Fewer flashes / Camera shake settings).
6. Hold Tab (or the view button) to see everything at once: all job names, the sea chart, crew names, salvage.

## In play
| Job | Object |
|---|---|
| Objectives | Signal flags hoisted on a halyard across the top left. New job: flag goes up, its name is painted beneath for about 2.5 s. Done: the flag snaps down. Optional jobs are small pennants. The rope sags with what is left to do. |
| Hull | Brass porthole, bottom left. Water rises as you take damage, sloshes on hits, the glass cracks below 40%. |
| Ability | A rope collar winds round the porthole; it turns bright when ready. Gun and secondary reloads live on the crosshair. |
| Squad | Glass fishing floats roped to the porthole, numbered 2-4, each with its own water level. Swapping rigs swaps the glass. Lost rigs sink. |
| Where to go | A gull flies toward the job, distance painted under it, and circles the spot when you are close. Several jobs: one gull each, at most three. |
| Radio | The speaker's face surfaces behind a salt-fogged pane, lit by a lamp that flickers with the voice; words run along a strip of punched signal tape. Authority voices come on a white form strip instead. |
| Boss | Health is a chain across the top. Links strain, shear and fall. Old Marrow shows bucket teeth that drop out. |
| Deck gun | Brass shells hung on the halyard, only in missions that have them. |
| Salvage | Bits fly into the porthole with the amount painted beside the rig, then gone. |
| Squad order | A semaphore figure pops up over the rig for a second. |
| Checkpoint | A ship's bell swings once at the top and a ripple crosses the screen. |
| Mission title | Painted huge on the ground, alone, then washed off by a wave. |

## Out of play
- **Title:** key art with the waterline as cursor; a bell buoy floats beside the choice; words below are under water but readable.
- **Pause:** the sea rises over the battlefield and the choices bob on it.
- **Campaign:** keep the sea chart, full screen. Missions are bottles with a note inside; picking one uncorks it and the briefing unrolls. Tides and gulls move on the chart.
- **Briefing:** the speakers' lamplit portraits over the story still. Pick your crew by hooking rigs onto a rope.
- **Garage:** the rig hangs on chains in the ferry's car deck. Upgrades are luggage tags tied to the actual part they change; pulling a tag bolts it on.
- **Debrief:** three real bells to ring. Losing brings the Authority's form, stamped "Repossessed" (keep it: paper is the Authority's thing, not ours).
- **Settings:** sliders are sounding lines with knots; toggles are brass cleats.

## Must not break
Full keyboard, mouse and gamepad use, text at least 24 px at 1080p, contrast of 4.5:1 for painted words (dark stain behind), UI scale setting, 720p to ultrawide, no per-frame allocations, about 1.5 ms per frame on the web.
