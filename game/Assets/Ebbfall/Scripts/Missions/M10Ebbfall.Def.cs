using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M10Ebbfall
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m10", Number = 10, Act = 3, Title = "Ebbfall", Subtitle = "Nine sluices, in order, by hand", Location = "The Cordon Gates", Time = "Before dawn", ChartPos = new Vector2(0.93f, 0.86f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("gates", "Nine sluices. Open them one at a time and it comes in as a tide. Miss one and it comes in as an ending."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("oda", "The Constancy's moving. First time in forty-one years. I've been bailing and swearing."),
                new DialogueLine("brakka", "Stroud will be on the causeway."),
                new DialogueLine("jory", "I want to see it. I want to be standing there when it comes in."),
            },
            Goals = new[] { "Land below the Gates", "Break the Foreclosure", "Hold the control house", "Open nine sluices" }, Optional = "Lose no more than one rig",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("ilse", "Nine. In order."),
                new DialogueLine("oda", "Marshal. Look down. Your wheels are wet."),
            },
            Outro = new List<StoryPanel>
            {
                new StoryPanel("sluices", "Nine gates, in order, by hand."),
                new StoryPanel("tide", "It came in at walking pace."),
                new StoryPanel("float", "A little after six, the Constancy remembered what it was."),
                new StoryPanel("shore", "Jory stood in it up to the ankles, and for once had nothing to say."),
            },
            Squad = new[] { "bulwark", "sandpiper", "lamprey", "anvil" }, SquadSize = 4, Required = System.Array.Empty<string>(), Unlocks = System.Array.Empty<string>(), DeckGunCharges = 4, ParTime = 690,
            Ambience = new Ambience { GlobalLight = new Color(0.62f, 0.68f, 0.78f), LightIntensity = 0.94f, Tint = new Color(0.95f, 0.98f, 1f), Saturation = -8, Contrast = 14, Dust = 0, Rain = 0.9f, Lightning = 0.6f, Fog = 0.12f, HeadlightIntensity = 0.9f, Wind = new Vector2(5.5f, -2.2f), MusicId = "finale", AmbientLoop = "amb_storm" },
            Create = () => new M10Ebbfall()
        };
    }
}
