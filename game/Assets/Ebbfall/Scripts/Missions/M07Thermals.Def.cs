using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M07Thermals
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m07", Number = 7, Act = 2, Title = "Thermals", Subtitle = "A crop sprayer, two wardrobes and an argument", Location = "The Pumping Canyons", Time = "Gold evening", ChartPos = new Vector2(0.8f, 0.68f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("thermals", "The Petrel was built from a crop sprayer, two wardrobes and an argument. It flies beautifully."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("ilse", "The masts pull ballast slurry to the wall. Stop them and Lyle has to answer somebody."),
                new DialogueLine("jory", "Can I fly it?"),
                new DialogueLine("oda", "You can drive under it."),
            },
            Goals = new[] { "Bring down the pumping masts", "Cover the downed crew", "Climb the last ridge" }, Optional = "Bring down all six masts",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("jory", "It's still there. It was there the whole time."),
                new DialogueLine("brakka", "I guarded it nine years. They told us it was weather."),
            },
            Outro = new List<StoryPanel>
            {
                new StoryPanel("gates", "Behind it, higher than the tallest ship in the Basin, was the sea."),
            },
            Squad = new[] { "petrel", "kestrel", "lamprey" }, SquadSize = 3, Required = new[] { "petrel" }, Unlocks = System.Array.Empty<string>(), DeckGunCharges = 0, ParTime = 330,
            Ambience = new Ambience { GlobalLight = new Color(1f, 0.86f, 0.66f), LightIntensity = 1.02f, Tint = new Color(1f, 0.97f, 0.90f), Saturation = 0, Dust = 0.06f, Wind = new Vector2(2.2f, 1.2f), MusicId = "thermals", AmbientLoop = "amb_wind" },
            Create = () => new M07Thermals()
        };
    }
}
