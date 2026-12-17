using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M08LoadBearing
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m08", Number = 8, Act = 2, Title = "Load-Bearing", Subtitle = "Turn off the machine that keeps them shut", Location = "Sill Works", Time = "Overcast", ChartPos = new Vector2(0.86f, 0.5f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("pylons", "To open the sluices by hand, somebody must first turn off the machine that keeps them shut."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("ilse", "Three substations feed the locks. Each one you drop, something else stops working too."),
                new DialogueLine("brakka", "Theirs or ours?"),
                new DialogueLine("ilse", "Yes."),
            },
            Goals = new[] { "Cut the east substation", "Cut the west substation", "Cut the north substation", "Take the switchyard" }, Optional = "Finish without losing a rig",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("oda", "We can move more than nineteen thousand."),
                new DialogueLine("nan", "How many more?"),
                new DialogueLine("oda", "I've made a list."),
            },
            Outro = new List<StoryPanel>
            {
                new StoryPanel("lyle_office", "She did not sound like a liar. She sounded like someone who had run out of columns."),
            },
            Squad = new[] { "bulwark", "sandpiper", "anvil", "petrel" }, SquadSize = 4, Required = System.Array.Empty<string>(), Unlocks = System.Array.Empty<string>(), DeckGunCharges = 2, ParTime = 450,
            Ambience = new Ambience { GlobalLight = new Color(0.76f, 0.84f, 0.94f), LightIntensity = 0.74f, HeadlightIntensity = 0.3f, Contrast = 13, Tint = new Color(0.97f, 0.99f, 1f), Saturation = -6, Dust = 0.04f, Fog = 0.10f, Wind = new Vector2(1.2f, -0.5f), MusicId = "causeway", AmbientLoop = "amb_machinery" },
            Create = () => new M08LoadBearing()
        };
    }
}
