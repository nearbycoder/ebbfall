using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class Tidewatch
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "tidewatch", Number = 0, Act = 0, Title = "Tidewatch", Subtitle = "Keep the light until the tide turns", Location = "Corrigal's Light", Time = "All night", ChartPos = new Vector2(0.12f, 0.62f),
            Intro = new List<StoryPanel>(),
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("nan", "Come on, then. I've buried better weather than you."),
            },
            Goals = new[] { "Keep the light standing", "Last as many waves as you can" }, Optional = "",
            Debrief = new List<DialogueLine>(),
            Outro = new List<StoryPanel>(),
            Squad = new[] { "kestrel", "bulwark", "lamprey", "anvil" }, SquadSize = 4, Required = System.Array.Empty<string>(), Unlocks = System.Array.Empty<string>(), DeckGunCharges = 2, ParTime = 0, IsSkirmish = true,
            Ambience = new Ambience { GlobalLight = new Color(0.78f, 0.80f, 0.86f), LightIntensity = 0.86f, Saturation = -6, Dust = 0.04f, Fog = 0.06f, HeadlightIntensity = 0.5f, Wind = new Vector2(2.0f, 0.6f), MusicId = "pilings", AmbientLoop = "amb_water" },
            Create = () => new Tidewatch()
        };
    }
}
