using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M03TheLongHaul
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m03", Number = 3, Act = 1, Title = "The Long Haul", Subtitle = "Sixty kilometres, and weather coming", Location = "The Flats to Pilings", Time = "Storm noon", ChartPos = new Vector2(0.47f, 0.44f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("storm", "Four tankers, sixty kilometres, and weather coming. Nobody said it was a good plan."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("oda", "The Lamprey's yours. It welds, it winches, it complains. Like me."),
                new DialogueLine("jory", "Two roads at the Ribs. One's short."),
                new DialogueLine("brakka", "Short one's mined."),
                new DialogueLine("oda", "Then you'll want to choose before the storm does it for you."),
            },
            Goals = new[] { "Escort the tankers to Pilings", "Choose a road at the Ribs", "Keep at least one tanker rolling" }, Optional = "Bring all four tankers through",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("nan", "You're late."),
                new DialogueLine("oda", "Hello, Nan."),
                new DialogueLine("nan", "I put the kettle on when I saw your lights. I'd like to fill it now."),
            },
            Outro = new List<StoryPanel>(),
            Squad = new[] { "kestrel", "bulwark", "lamprey" }, SquadSize = 3, Required = new[] { "lamprey" }, Unlocks = new[] { "anvil" }, DeckGunCharges = 1, ParTime = 360,
            Ambience = new Ambience { GlobalLight = new Color(1f, 0.90f, 0.76f), LightIntensity = 1.1f, Tint = new Color(1f, 0.97f, 0.90f), Saturation = 2, Contrast = 12, Dust = 0.26f, Wind = new Vector2(3.2f, -2.5f), MusicId = "storm", AmbientLoop = "amb_storm" },
            Create = () => new M03TheLongHaul()
        };
    }
}
