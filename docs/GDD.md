# EBBFALL - Game design bible

*Forty-one years ago the sea left. Now it is coming back.*

EBBFALL is an original single-player 2D vehicle-tactics action game made in Unity.
You lead Halyard Company, a squad of patched-together salvage rigs, across the bed
of a vanished sea. You drive one rig at a time, swap between them instantly, and
the rest of the squad fights alongside you.

Everything here (world, names, characters, art, music, maps, text) is original to this
project and released under the MIT licence. Do not borrow names, plots, likenesses,
layouts, melodies, or logos from any existing game, film or book.

## 1. Tone

Dry, humane, a bit funny. Working people with a job to do. The enemy is a water
utility with an army: polite, procedural, frightening. No real nations, no real
militaries, no nuclear weapons, no rogue computers. Nobody quips during a death.
Dialogue lines are short (max ~110 characters), spoken over radio, in plain words.

## 2. World

- **The Meridin Basin**: a sea that drained in one season, 41 years ago. People call it **the Ebb**.
- **The Freeholds**: towns on the exposed seabed, built inside grounded ships and on old pier
  pilings. They live on salvage, salt, and metered water.
- **The Cordon Authority**: sells the water. White ceramic armour, cobalt markings, forms in triplicate.
  Its machines are named after paperwork.
- **The Cordon Gates**: the Authority's great sea-wall at Sill Strait, officially a "weather barrier".
- **Halyard Company**: haulers and convoy escorts. Children of harbour-tug crews. Rigs named after shorebirds
  and ship's tools. Rust orange, cream, teal. Home is the **Constancy**, a car ferry grounded on the flats.

### The truth (revealed across the campaign)
The sea did not drain through a fault. The Authority's founders *closed the Gates* and sold the seabed.
The Gates have not been maintained since and they are failing. When they burst, the ocean comes back as a wall
and everyone in the Basin drowns. Comptroller Lyle knows. She is strip-mining the Basin's bedrock for
ballast to buy time and saying nothing, because saying it ends the Authority. There is a third way: evacuate
the Basin to high ground, then open the sluices *in sequence* so the sea returns as a tide, not a wave. Grounded
ships will float again.

## 3. Cast (id - name - role)

| id | Name | Who |
|---|---|---|
| `marshal` | The Marshal | The player. Never named, never voiced. Others call them "Marshal". |
| `oda` | Oda Fennimore | Quartermaster, 60s. Was third engineer on the Constancy the day the sea left. Dry, exact, warm underneath. |
| `jory` | Jory Tamsett | Scout driver, 19. Has never seen the sea. Fast, hungry, talks too much. |
| `brakka` | Brakka Tull | Heavy driver, 40s. Ex-Authority toll enforcer who walked away. Few words. |
| `ilse` | Dr Ilse Quennell | Authority hydrologist. Defects with the tide charts. Precise, guilty, brave. |
| `nan` | Nan Corrigal | Warden of Pilings, the stilt town. 70s, immovable. |
| `lyle` | Comptroller Hesper Lyle | Runs the Authority. Calm, actuarial. Truly believes silence is the kindest number. |
| `stroud` | Captain Dacre Stroud | Authority field commander. Proud, sporting, commands the landship *Foreclosure*. |
| `dispatch` | Cordon Dispatch | Automated-sounding (human) radio clerk. Comic relief: fines you while shooting at you. |

## 4. Halyard rigs (player)

| id | Rig | Move | Primary | Secondary | Ability (Space) |
|---|---|---|---|---|---|
| `kestrel` | Kestrel scout buggy | wheeled, fastest | twin autocannon | dumbfire rocket pair | **Dash**: burst of speed, rams light units |
| `bulwark` | Bulwark heavy crawler | tracked, slow, tough | 90 mm cannon | coaxial machine gun | **Brace**: frontal plate, -75% damage 4 s |
| `sandpiper` | Sandpiper hovercraft | hover, crosses water | rocket pods | flak burst (good vs air) | **Skip**: jump dash + chaff breaks missile lock |
| `anvil` | Anvil siege truck | wheeled, slow | siege mortar (indirect, min range) | smoke shell (blocks enemy sight) | **Dig in**: toggles +40% range and fire rate, immobile |
| `lamprey` | Lamprey engineer rig | tracked | arc welder (short-range chain zap) | drop mine | **Weld**: pulse-repairs nearby allies 35% |
| `petrel` | Petrel gyrocopter | air | nose gun | bomb stick | **Updraft**: climb, untargetable 2.5 s |

Upgrades bought with **salvage** between missions. Four tracks x 3 levels per rig: Armour, Engine, Primary, Special.

**Support call-in** (X): *Constancy's deck gun*, a ship's-gun barrage on the cursor. Limited charges per mission.
**Squad orders** (F): Follow / Hold here / Free fire.

## 5. Authority units (enemy)

| id | Unit | Role |
|---|---|---|
| `notary` | Notary drone | air, tiny quadcopter, swarms |
| `bailiff` | Bailiff armoured car | light wheeled, machine gun, flanks |
| `assessor` | Assessor tank | medium tracked, cannon |
| `collector` | Collector heavy tank | twin cannon, slow, thick front |
| `auditor` | Auditor missile truck | long range homing missiles, fragile, keeps distance |
| `usher` | Usher hover skiff | hover, flak and guns, crosses water |
| `summons` | Summons gunship | air, strafing rockets |
| `tollgun` | Toll gun | static turret |
| `tariff` | Tariff battery | static missile tower |
| `ledger` | Ledger searchlight | static searchlight tower, raises alarm |
| `old_marrow` | Old Marrow | BOSS: bucket-wheel excavator |
| `foreclosure` | Foreclosure | BOSS: Stroud's landship |

Neutral / allied: `tanker` (water truck), `hauler` (evacuee flatbed), `ferry` (Constancy, scenery that floats in the ending).

## 6. Campaign - "The Long Tide" (10 missions, 3 acts)

Each mission has one new idea. 6-12 minutes each. Map look must differ between missions.

**Act I - The Ebb**
1. **Salt and Rust** - *Tutorial.* Dawn. Jory and the Marshal strip a wreck for water condensers. Bailiffs arrive to "repossess" them.
   New idea: driving, shooting, swapping Kestrel <-> Bulwark. Ends by dragging the condensers home to the Constancy.
2. **Toll Road** - *Assault.* The Authority doubles the water toll and impounds a Freehold convoy. Break three toll stations along a
   causeway; free the tankers. New idea: turrets, flanking, deck-gun support. Stroud introduced, courteous on the radio.
3. **The Long Haul** - *Escort.* Bring four tankers across open flats in a salt storm to Pilings. Ambushes, mines, a fork in the route
   (short and dangerous / long and dry). New idea: escort + route choice. Lamprey joins.
4. **Pilings** - *Defence.* Stroud comes for the stilt town. Hold the three pump houses through waves from changing sides.
   New idea: defend + sentry placements between waves. Anvil joins. Ilse makes contact during the last wave.

**Act II - The Survey**
5. **Glasswater** - *Night infiltration.* Slip past searchlights around a flooded survey station, get Ilse and her tide charts out.
   New idea: light and stealth; Sandpiper crosses brine. She tells you the sea was shut out, not lost.
6. **Old Marrow** - *Boss.* A bucket-wheel excavator the size of a street is eating the bedrock beneath Pilings. Break its legs, then its heart.
7. **Thermals** - *Air.* Petrel joins. Hit pumping masts across a canyon field, dodge flak, then cover a downed crew.
   New idea: flight. You see the Gates for the first time. They are cracked and weeping.
8. **Load-Bearing** - *Open sabotage.* Wide map, three power sub-stations in any order; each one you drop changes the map (lights out, drones
   grounded, sluice valve unlocked) and the response. Lyle calls you herself and tells you the truth about the number.

**Act III - The Flood**
9. **High Ground** - *Evacuation against rising water.* The first gate goes. The sea comes in across the map for real: the playable land shrinks.
   Get haulers from four hamlets to the ridge. New idea: rising water changes pathing; hover rigs become kings.
10. **Ebbfall** - *Finale.* Amphibious assault on the Gatehouse in a storm. Duel Stroud's *Foreclosure* on the causeway, then hold the control
    house while Ilse opens the sluices one by one. Lyle stays at her desk. The water comes in as a tide. The Constancy floats.

Epilogue panels + credits.

**Tidewatch** - endless skirmish: survive waves on a tidal map where the water rises and falls between waves, changing the battlefield.

Ratings per mission: time, rigs lost, optional objective -> up to 3 "bells".
Difficulties: **Calm**, **Choppy**, **Squall**.

## 7. Art direction

Two linked looks:

**In-game**: pre-rendered sprites from Blender. Sun-bleached, tactile, chunky toy-like machines with readable silhouettes. Strong key light
from the **north-west (upper left)**, shadows fall to the **south-east**. Weathering: chipped paint, salt crust, rust streaks. Halyard rigs look
repaired by hand (mismatched panels, ropes, fenders, lifebuoys, jerrycans, pennants). Authority machines look issued: rounded white ceramic
shells, cobalt stripes, serial numbers, lamp strips.

**Interface and story art**: two-and-a-half-colour *harbour poster / risograph print*. Flat shapes, heavy shadow masses, halftone, slight misregistration,
paper grain. Think tide tables, shipping forms, signal flags, chart contour lines.

### Palette
| token | hex | use |
|---|---|---|
| ink | `#14202B` | text on paper, dark panels |
| deep | `#0D1620` | backgrounds |
| salt | `#F1E9DA` | paper, light text |
| bone | `#D9CDB6` | secondary paper |
| rust | `#D9532C` | Halyard, primary action, danger |
| brass | `#E0A33A` | highlights, salvage |
| tide | `#1E8C8A` | water, friendly, success |
| foam | `#8FD3C8` | light water accent |
| cobalt | `#3E5BD9` | the Authority |
| ceramic | `#E8EDF2` | Authority armour |

Fonts (OFL, bundled): **Big Shoulders** (display), **Barlow** / **Barlow Condensed** (UI/body), **Spline Sans Mono** (readouts).

## 8. Sound direction

Original synthesised score: low brass-like swells, plucked strings, bowed metal, buoy bells, ship-hull percussion, sea-shanty-shaped
modal melodies (Dorian/Mixolydian) that slowly arrive whole by the ending. Main motif ("the Tide motif"): five notes, rising then falling a step.
Adaptive: calm layer + combat layer in sync. Radio voices are per-character synth murmur blips, not speech.
