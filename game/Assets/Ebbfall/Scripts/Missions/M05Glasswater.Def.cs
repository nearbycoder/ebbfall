using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M05Glasswater
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m05", Number = 5, Act = 2, Title = "Glasswater", Subtitle = "One scientist, reading in the dark", Location = "Survey Station Nine", Time = "Moonless night", ChartPos = new Vector2(0.7f, 0.54f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("night_station", "Station Nine measures the height of the sea. It is eighty kilometres from any water. She thought that was odd."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("oda", "One scientist. Glasswater station. She says she'll be by the dome, reading."),
                new DialogueLine("jory", "Reading?"),
                new DialogueLine("oda", "In the dark. So they can't see the light."),
            },
            Goals = new[] { "Slip past the searchlights", "Reach the survey dome", "Recover the tide charts", "Get Dr Quennell out" }, Optional = "Raise no alarm before the dome",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("ilse", "The wall is failing. When it goes, it goes all at once. Everything below the old shoreline."),
                new DialogueLine("oda", "How long?"),
                new DialogueLine("ilse", "I stopped counting in years."),
            },
            Outro = new List<StoryPanel>
            {
                new StoryPanel("chart", "Forty-one years of tides, measured twice a day, behind a wall. None of it had stopped."),
            },
            Squad = new[] { "sandpiper", "kestrel" }, SquadSize = 2, Required = new[] { "sandpiper" }, Unlocks = System.Array.Empty<string>(), DeckGunCharges = 0, ParTime = 270,
            Ambience = new Ambience { GlobalLight = new Color(0.36f, 0.46f, 0.62f), LightIntensity = 0.54f, Tint = new Color(0.90f, 0.97f, 1f), Saturation = -4, Dust = 0, Fog = 0.18f, HeadlightIntensity = 0.8f, Wind = new Vector2(0.3f, 0.1f), MusicId = "night", AmbientLoop = "amb_night" },
            Create = () => new M05Glasswater()
        };
    }
}
