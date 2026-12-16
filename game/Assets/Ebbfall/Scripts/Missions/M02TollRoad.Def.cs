using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M02TollRoad
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m02", Number = 2, Act = 1, Title = "Toll Road", Subtitle = "Four tankers, eleven people, one dog", Location = "Meridin Causeway", Time = "Hard noon", ChartPos = new Vector2(0.34f, 0.3f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("toll", "Water costs what the Authority says it costs. This morning it says double."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("oda", "They've impounded a Freehold convoy. Four tankers, eleven people, one dog."),
                new DialogueLine("brakka", "Three stations. Toll gun at each. I used to stand at the second one."),
                new DialogueLine("jory", "Did you ever let anyone through?"),
                new DialogueLine("brakka", "Once."),
            },
            Goals = new[] { "Break Station One", "Break Station Two", "Free the convoy at Station Three", "Hold the causeway until it is clear" }, Optional = "Lose no tankers",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("oda", "Eleven people. And the dog."),
                new DialogueLine("brakka", "Second station. They've painted over my name."),
            },
            Outro = new List<StoryPanel>(),
            Squad = new[] { "kestrel", "bulwark" }, SquadSize = 2, Required = System.Array.Empty<string>(), Unlocks = new[] { "lamprey" }, DeckGunCharges = 2, ParTime = 480,
            Ambience = new Ambience { GlobalLight = new Color(1f, 0.97f, 0.90f), LightIntensity = 1.08f, Tint = new Color(1f, 0.99f, 0.95f), Saturation = -8, Contrast = 12, Dust = 0.10f, Wind = new Vector2(0.6f, 0.1f), MusicId = "causeway", AmbientLoop = "amb_wind" },
            Create = () => new M02TollRoad()
        };
    }
}
