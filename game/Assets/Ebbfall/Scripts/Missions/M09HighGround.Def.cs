using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M09HighGround
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m09", Number = 9, Act = 3, Title = "High Ground", Subtitle = "Low ones first", Location = "Sexton Ridge", Time = "Storm light", ChartPos = new Vector2(0.66f, 0.8f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("flood", "The first gate went at four in the morning. Nobody was told. Everybody heard."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("ilse", "The low basin floods in about nine minutes. Then the middle. Then it won't matter."),
                new DialogueLine("oda", "Four hamlets, four haulers each way. Low ones first."),
                new DialogueLine("jory", "I can hear it. Oda, it does sound like breathing."),
            },
            Goals = new[] { "Reach the hamlets before the water", "Bring the haulers to the ridge", "Open the last bridge" }, Optional = "Fetch the thirty off the Authority roof",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("oda", "Forty-one thousand by last light. The rest are walking."),
                new DialogueLine("ilse", "One gate is a flood. Nine gates is a wall of water. We have to open them in order. By hand."),
                new DialogueLine("nan", "Then why are you still sitting here?"),
            },
            Outro = new List<StoryPanel>
            {
                new StoryPanel("ridge", "They stood and watched it cover the road, and the wells, and the place where the school was."),
            },
            Squad = new[] { "sandpiper", "bulwark", "lamprey", "petrel" }, SquadSize = 4, Required = System.Array.Empty<string>(), Unlocks = System.Array.Empty<string>(), DeckGunCharges = 1, ParTime = 660,
            Ambience = new Ambience { GlobalLight = new Color(0.70f, 0.76f, 0.84f), LightIntensity = 0.84f, Tint = new Color(0.96f, 0.98f, 1f), Saturation = -8, Contrast = 12, Dust = 0, Rain = 0.45f, Lightning = 0.25f, Fog = 0.08f, HeadlightIntensity = 0.6f, Wind = new Vector2(4.2f, -1.6f), MusicId = "flood", AmbientLoop = "amb_rain" },
            Create = () => new M09HighGround()
        };
    }
}
