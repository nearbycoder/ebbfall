using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M06OldMarrow
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m06", Number = 6, Act = 2, Title = "Old Marrow", Subtitle = "It has never been switched off", Location = "The Bedrock Cut", Time = "Red afternoon", ChartPos = new Vector2(0.63f, 0.24f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("marrow", "They are digging up the floor of the world to hold back the sea. The machine is called Old Marrow. It has never been switched off."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("ilse", "It eats bedrock. They barge it to the Gates as ballast. Pilings is standing on its next meal."),
                new DialogueLine("brakka", "Legs first."),
                new DialogueLine("jory", "That thing has legs?"),
            },
            Goals = new[] { "Fight down into the cut", "Break Old Marrow's four crawlers", "Stop its heart" }, Optional = "Lose no building in Pilings",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("nan", "Listen."),
                new DialogueLine("jory", "I can't hear anything."),
                new DialogueLine("nan", "No. Isn't it something."),
            },
            Outro = new List<StoryPanel>(),
            Squad = new[] { "bulwark", "kestrel", "lamprey", "anvil" }, SquadSize = 4, Required = System.Array.Empty<string>(), Unlocks = new[] { "petrel" }, DeckGunCharges = 3, ParTime = 540,
            Ambience = new Ambience { GlobalLight = new Color(1f, 0.74f, 0.58f), LightIntensity = 0.94f, Tint = new Color(1f, 0.90f, 0.82f), Saturation = -4, Contrast = 12, Dust = 0.26f, Wind = new Vector2(1.8f, -0.8f), MusicId = "marrow", AmbientLoop = "amb_wind" },
            Create = () => new M06OldMarrow()
        };
    }
}
