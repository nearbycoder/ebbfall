# EBBFALL - The Long Tide (campaign script)

The story and the key lines live here so ten missions sound like one book. Lines in quotes are final: use them word for word. Write the connecting
lines yourself in the same voice. Everything is original; keep it that way.

## Voice
- **Oda**: dry, exact, counts things. Never raises her voice. Warmth comes out as logistics ("Eat something.").
- **Jory**: quick, curious, runs on. Asks the question everyone else has stopped asking. Gets quieter as the story goes on, then not.
- **Brakka**: four words where others use twelve. Knows how the Authority thinks because he used to do it. (he)
- **Ilse**: precise, guilty. Gives numbers when frightened.
- **Nan**: seventy years of not being moved. Funny without smiling.
- **Dispatch**: bright, scripted, human underneath. Every sentence is a form. By mission 9 the script runs out.
- **Stroud**: courteous, sporting, sincerely believes in order. Never insults. Gets more honest each time.
- **Lyle**: calm, tired, kind-sounding. Says the worst things softly. Never a cackle.
- Pronouns: Oda she, Jory they, Brakka he, Ilse she, Nan she, Lyle she, Stroud he, Dispatch they, the Marshal is only "you" or "Marshal".
- Max 110 characters a line, 3 lines in a row at most before something happens. No line while the player is in heavy trouble. Nobody jokes about the dead.
- Lead by doing: no line may explain a control the screen is already showing. Teach with one short prompt, once, then trust the player.

## How every mission must play
- A first run of about 5 to 12 minutes (the par times below are for good ones), 4 to 7 stages, a checkpoint at each stage start, a new situation every 60 to 90 seconds, and one set piece people would tell a friend about.
- The place must look like itself in a single screenshot: its own ground, light, weather, landmark and colour of sky. Compose the map around one huge landmark.
- There is always a second way in: a flank, a ford, a wall you can breach, a battery you can smoke. Enemies come from somewhere sensible, never out of thin air in view.
- Quiet moments matter: a drive, a view, two voices. Then pressure. Then release.
- Salvage lies where curiosity leads (side wrecks, hidden ponds). Roughly 350 to 700 a mission.
- Every Goal has Markers so the gull, the minimap and the autopilot can find it. Retrying any checkpoint must work from nothing. What a script keeps in statics for a retry (the road taken, trucks lost) also goes through `Pack` and `Unpack`, or it is gone when the game was closed in between.

---

## ACT I - THE EBB

### 1. Salt and Rust (`m01`) - the Scour Flats, first light
Squad kestrel + bulwark. Music `flats`. Low gold-grey dawn, long shadows, thin ground mist that burns off. Landmark: the freighter *Ada Merrow*, broken in three, ribs showing.
Unlocks: nothing. Deck gun: one shell, given near the end. Par 4:30.
**Intro:** `ebb_a` "Forty-one years ago the sea went out and did not come back. They call it the Ebb." / `ebb_b` "So people moved in. Ships make good houses, if you don't mind the floor sloping." / `halyard` "Halyard Company hauls what the Freeholds need. Today that is water."
**Briefing:** Oda "Three condensers in the Ada Merrow. They make water out of morning. Pilings is down to nine days." / Jory "Nobody's touched that wreck in years. Why not?" / Oda "Because it's on the Authority's list. Go early."
**Play**
1. Drive out alone in the Kestrel through kelp stumps and tyre ruts. Jory talks about the sea they have never seen. Shoot an old fuel drum off the track; the chain of barrels opens the hull.
2. Bulwark grinds up behind. Swap. The holds are blocked by plate: the cannon opens them. Hook condenser one, then two (stop beside it; it winches onto the hauler).
3. Dispatch: "Good morning! You are removing registered salvage. Please remain still for collection." Two Bailiffs over the dune, then Notaries. Jory "Is it always this friendly?" Brakka "Wait."
4. Third condenser lies in the open on a salt pan (optional: bring all three). An Assessor comes: turn the Bulwark's front to it.
5. Run the hauler home along the old channel. The Constancy rises out of the haze, huge, lamps lit. Last pursuit breaks under Oda's deck gun: "Marshal. Put a mark on them. I've been saving this one."
**End:** Dispatch "Your fine has been calculated. Have a lovely day." **Debrief:** Oda "Two gets you my thanks. Three gets you soup." / Jory "Oda, what did it sound like? The sea?" / Oda "Like someone breathing in the next room."

### 2. Toll Road (`m02`) - the Meridin Causeway, hard noon
Squad 2. Deck gun 2. Music `causeway`. White hot glare, heat haze, salt pans on both sides. Landmark: the causeway itself, a raised road with three toll stations, pipes and pylons marching to the horizon.
Unlocks lamprey. Par 4:30.
**Intro:** `toll` "Water costs what the Authority says it costs. This morning it says double."
**Briefing:** Oda "They've impounded a Freehold convoy. Four tankers, eleven people, one dog." / Brakka "Three stations. Toll gun at each. I used to stand at the second one." / Jory "Did you ever let anyone through?" / Brakka "Once."
**Play**
1. Station One: one Toll gun facing down the road. Drive down the ramp and round through the salt pan to its blind side. Break the barrier.
2. Station Two has a gun, Bailiffs and a radio mast calling help. Take the mast first and the patrol never comes. Brakka goes quiet here; a booth stands with its lamp still on.
3. Stroud, first contact: "Captain Stroud, Cordon Authority. You drive well. I'd like you to stop." and "I will send four. I think that's fair."
4. Station Three is a fortified yard: two Toll guns, a wall, the tankers behind it. Breach the wall, use the deck gun on the guns, or come through the pipe gap. Keep the tankers whole (optional: lose none).
5. Column arrives from the gate end: hold the mouth of the causeway until the tankers are clear.
**End:** Stroud "Four wasn't enough. I'll remember that." **Debrief:** Oda "Eleven people. And the dog." / Brakka "Second station. They've painted over my name."

### 3. The Long Haul (`m03`) - the Flats to Pilings, salt storm
Squad 3, lamprey required. Deck gun 1. Music `storm`. Begins in brown haze; the storm front rolls over the map part way, headlights come on, sight drops. Landmark: a dead whale-sized leviathan skeleton the road runs through.
Unlocks anvil. Par 6:00.
**Intro:** `storm` "Four tankers, sixty kilometres, and weather coming. Nobody said it was a good plan."
**Briefing:** Oda "The Lamprey's yours. It welds, it winches, it complains. Like me." / Jory "Two roads at the Ribs. One's short." / Brakka "Short one's mined." / Oda "Then you'll want to choose before the storm does it for you."
**Play**
1. Form up. Four tankers with names painted on them (*Patience, Second Patience, Mabel, The Dog*). They keep to the road and wait for you when trouble shows.
2. First ambush at a wrecked barge; storm wall visible, growing.
3. The fork at the Ribs: park the lead rig on one road to choose. **Short:** the gorge, mines and Toll guns, 2 min. **Long:** open salt, wind, Bailiffs circling in the dust like wolves, 4 min, dry wells with salvage. Both must be good.
4. The storm hits. Visibility falls; enemy lamps are all you see. A tanker breaks down: hold round it while the Lamprey welds. Jory, quiet: "I can't see the ground." Oda: "Follow the one in front. That's all anyone does."
5. The stilts of Pilings appear, lamps swinging. Last rush at the gate. Optional: all four tankers.
**Debrief:** Nan "You're late." / Oda "Hello, Nan." / Nan "I put the kettle on when I saw your lights. I'd like to fill it now."

### 4. Pilings (`m04`) - the stilt town, dusk into evening
Squad 4, anvil required. Deck gun 2. Music `pilings`. Amber dusk falling to blue; hundreds of small lamps. Landmark: the stilt town on its piers over a tidal pond.
Unlocks sandpiper. Par 8:30.
**Intro:** `pilings` "Pilings has been asked to leave eleven times. It is still considering its reply."
**Briefing:** Nan "Three pump houses. Lose one and we're thirsty. Lose all three and we're a museum." / Brakka "He'll come from the side you look at least." / Nan "Then look at all of them, dear."
**Play:** hold three pump houses through four waves from changing sides. Between waves, 25 s to place help: park on a marked plinth to raise a gun, a wall or a repair buoy (three choices, never enough for all). Tell the player the next side with lamps and bells, not a wall of text.
1. North road: Bailiffs and Assessors. 2. Across the pond: Ushers, hover, where the walls don't help. 3. From the air: Summons and Notaries; the lamps go out. 4. Everything, with Collectors. Stroud commands in person from far off: "Warden, I have the greatest respect for your town. Please step out of it."
Mid-wave four a stranger breaks in on the radio: "My name is Quennell. I'm a hydrologist. They're blocking me, so listen. The sea is not gone." Cut off.
Optional: all three pump houses standing.
**Debrief:** Nan "Who was the girl on the radio?" / Oda "Someone frightened." / Nan "Frightened people with numbers. They're usually right."

---

## ACT II - THE SURVEY

### 5. Glasswater (`m05`) - flooded survey station, night
Squad 2, sandpiper required. Deck gun 0. Music `night`. Moonless blue-black, still water that mirrors searchlights. Landmark: the survey dome glowing in the middle of the lake.
Unlocks nothing. Par 4:30. **No alarm is the good way; being seen is survivable.**
**Intro:** `night_station` "Station Nine measures the height of the sea. It is eighty kilometres from any water. She thought that was odd."
**Briefing:** Oda "One scientist. Glasswater station. She says she'll be by the dome, reading." / Jory "Reading?" / Oda "In the dark. So they can't see the light."
**Play**
1. Slip past the shore lights. Ledger beams sweep in readable rhythms; smoke, wrecks and reeds hide you. Cut the generator (substation) and one bank of lights dies.
2. The Sandpiper crosses brine that nobody guards. The Kestrel goes round and opens the causeway gate from inside.
3. The dome. Ilse: "You're Halyard? You're smaller than your fines suggest." She will not leave without the tide charts: two more huts to visit.
4. She tells you while you drive, in the dark, quietly: "It didn't drain. They closed the Gates. Forty-one years ago, on a Tuesday, with a vote." Jory: "Who voted?" Ilse: "It was minuted."
5. Out. The alarm goes up no matter what; a run across open water with every lamp on you. Optional: never raise the alarm before the dome.
**Debrief:** `chart` as the outro still. Ilse "The wall is failing. When it goes, it goes all at once. Everything below the old shoreline." / Oda "How long?" / Ilse "I stopped counting in years."

### 6. Old Marrow (`m06`) - the bedrock cut beneath Pilings, red afternoon
Squad 4. Deck gun 2. Music `marrow`. Iron-red dust, a terraced open pit. Landmark: the machine. It is visible from the first second and it is always working.
Unlocks petrel. Par 5:00.
**Intro:** `marrow` "They are digging up the floor of the world to hold back the sea. The machine is called Old Marrow. It has never been switched off."
**Briefing:** Ilse "It eats bedrock. They barge it to the Gates as ballast. Pilings is standing on its next meal." / Brakka "Legs first." / Jory "That thing has legs?"
**Play**
1. Down the terraces against pickets. The wheel takes bites out of the map as it walks (land it has crossed is cut).
2. It turns toward you. Four crawlers to break; between legs it throws rock, and drones pour out of its belly.
3. Two legs down: it drags itself at the pump house of Pilings. Slow it: shoot the conveyor, drop a gantry crane on it.
4. The heart opens. Get under the boom into the cut and finish it. It falls slowly, over about eight seconds, and the whole pit shakes, then there is no sound at all for the first time in years.
Optional: no building in Pilings lost.
**Debrief:** Nan "Listen." / Jory "I can't hear anything." / Nan "No. Isn't it something."

### 7. Thermals (`m07`) - the Pumping Canyons, gold evening
Squad 3, petrel required. Deck gun 0. Music `thermals`. High warm light, deep blue canyon shade, cloud shadows crossing below. Landmark: a forest of pumping masts down a canyon, and at its end the Gates.
Par 5:30.
**Intro:** `thermals` "The Petrel was built from a crop sprayer, two wardrobes and an argument. It flies beautifully."
**Briefing:** Ilse "The masts pull ballast slurry to the wall. Stop them and Lyle has to answer somebody." / Jory "Can I fly it?" / Oda "You can drive under it."
**Play**
1. Fly. Let the player simply enjoy it for half a minute: thermals lift you over ridges, gulls scatter.
2. Six pumping masts, Tariff batteries between them. Ravines give cover from missiles; Updraft breaks locks. Ground rigs can clear batteries from below. Any order.
3. Jory is hit and goes down on a mesa. The radio is empty for four seconds. Then: "I'm all right. The buggy's a bit... shorter." Fly cover while the Lamprey or the winch gets them out.
4. A Summons pair comes out of the sun. Win the sky.
5. Climb the last ridge. The camera pulls out: the Gates, colossal, cracked, weeping. No enemies. No music for a moment. Ilse: "There. That's all of it. That's what's holding." Optional: all six masts.
**Outro:** `gates` "Behind it, higher than the tallest ship in the Basin, was the sea."
**Debrief:** Jory "It's still there. It was there the whole time." / Brakka "I guarded it nine years. They told us it was weather."

### 8. Load-Bearing (`m08`) - Sill Works, overcast, then dark
Squad 4. Deck gun 2. Music `causeway`. Flat grey industrial light that fails sector by sector as you work. Landmark: three substations round a central switchyard under a ridge of pylons. Wide map, any order.
Par 7:30.
**Intro:** `pylons` "To open the sluices by hand, somebody must first turn off the machine that keeps them shut."
**Briefing:** Ilse "Three substations feed the locks. Each one you drop, something else stops working too." / Brakka "Theirs or ours?" / Ilse "Yes."
**Play:** each substation changes the map. **East:** the lights go out (night falls on that side; Ledgers die; stealth opens up). **West:** the drone pads die (no more Notaries or Summons). **North:** a lock valve opens and the dry canal floods (hover road for you, barrier for tanks). The garrison answers with more each time. Finish at the switchyard with whatever you have left standing.
Lyle calls herself, after the second: "Marshal. Hesper Lyle. I thought one of us should be polite enough to ring." / "There are two hundred and six thousand people in the Basin. I can move nineteen thousand. I have done the sum every morning for six years." / "So I bought them mornings. What are you going to buy them?"
Optional: finish without a rig lost.
**Outro:** `lyle_office` "She did not sound like a liar. She sounded like someone who had run out of columns."
**Debrief:** Oda "We can move more than nineteen thousand." / Nan "How many more?" / Oda "I've made a list."

---

## ACT III - THE FLOOD

### 9. High Ground (`m09`) - four hamlets below Sexton Ridge, storm light
Squad 4. Deck gun 1. Music `flood`. Bruised sky, wind, first rain anyone here has seen in years. Landmark: Sexton Ridge and its line of lanterns. **The water is real and rising all mission.**
Par 9:00.
**Intro:** `flood` "The first gate went at four in the morning. Nobody was told. Everybody heard."
**Briefing:** Ilse "The low basin floods in about nine minutes. Then the middle. Then it won't matter." / Oda "Four hamlets, four haulers each way. Low ones first." / Jory "I can hear it. Oda, it does sound like breathing."
**Play**
1. Low hamlet: load the hauler (stay near while people climb on, about 60 each), race the water up the wadi.
2. Routes drown behind you. What was a road is a ford, then a lake. Hover rigs become kings; tracked rigs must think ahead. Wrecks lift off the mud and drift.
3. The Authority's own outpost is stranded. Dispatch, off script for the first time: "This is... I don't have a form for this. There are thirty of us on the roof." Choosing to fetch them is the optional objective. If you do: "My name is Perrin. I thought you should have it."
4. Last hamlet, last road, Authority units still under orders to hold the only bridge. Some of them, seeing the water, stop shooting and drive for the ridge: let them.
5. The ridge. Count read out by Oda. It is nearly everyone.
**Outro:** `ridge` "They stood and watched it cover the road, and the wells, and the place where the school was."
**Debrief:** Oda "Forty-one thousand by last light. The rest are walking." / Ilse "One gate is a flood. Nine gates is a wall of water. We have to open them in order. By hand." / Nan "Then why are you still sitting here?"

### 10. Ebbfall (`m10`) - the Gatehouse, storm, then dawn
Squad 4, the player's choice. Deck gun 4. Music `finale`. Black rain, lightning, spray over the wall. Landmark: the Cordon Gates across the whole top of the map.
Par 11:30.
**Intro:** `gates` "Nine sluices. Open them one at a time and it comes in as a tide. Miss one and it comes in as an ending."
**Briefing:** Oda "The Constancy's moving. First time in forty-one years. I've been bailing and swearing." / Brakka "Stroud will be on the causeway." / Jory "I want to see it. I want to be standing there when it comes in."
**Play**
1. The shore: land through surf and wire under lightning, bunkers on the rise.
2. The causeway: *Foreclosure*. Stroud: "Marshal. I asked for this one. I hope you don't mind." At 40% hull it tears open. Stroud: "My orders say nothing about the water. I did ask." When it falls he lives and says: "The control house is yours. The handle sticks. Pull it left."
3. The control house: Ilse works the sluices one by one, nine of them, the water below rising with each. Hold against what remains of the garrison while the arena itself floods and shrinks.
4. Sluice six jams. Someone must drive out along the wall and shoot the pin. (Player does it, in the open, with the sea on one side.)
5. Lyle on the radio, alone at her desk: "Are you opening them in order?" Ilse: "Yes." Lyle: "Good. I never found anyone who would." She does not leave.
6. Nine. The guns stop. The rain thins. Water comes over the sill, flat and grey and then gold. Control stays with the player: drive down to meet it.
**Epilogue (Outro):** `sluices` "Nine gates, in order, by hand." / `tide` "It came in at walking pace." / `float` "A little after six, the Constancy remembered what it was." / `shore` "Jory stood in it up to the ankles, and for once had nothing to say." / `title_key` "EBBFALL"

## Tidewatch (`tidewatch`) - endless
Any four rigs. An atoll of salt flats around one Freehold light tower. Waves bought from a budget of Threat; between waves the water rises or falls by a step the player is shown in advance (a tide board, rendered as a painted
gauge pole in the world), so the same ground is a causeway, a ford, then open water. Every fourth wave is a storm wave, every eighth a boss. Salvage buys buoys, guns and repairs on plinths. Nan keeps the light: "Come on, then. I've buried better weather than you."
Best wave and longest watch are saved.
