using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M04Pilings
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m04", Number = 4, Act = 1, Title = "Pilings", Subtitle = "The town that would not leave", Location = "Pilings", Time = "Dusk", ChartPos = new Vector2(0.6f, 0.36f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("pilings", "Pilings has been asked to leave eleven times. It is still considering its reply."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("nan", "Three pump houses. Lose one and we're thirsty. Lose all three and we're a museum."),
                new DialogueLine("brakka", "He'll come from the side you look at least."),
                new DialogueLine("nan", "Then look at all of them, dear."),
            },
            Goals = new[] { "Hold the pump houses through the night", "Raise defences between attacks", "Keep at least one pump house standing" }, Optional = "Keep all three pump houses",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("nan", "Who was the girl on the radio?"),
                new DialogueLine("oda", "Someone frightened."),
                new DialogueLine("nan", "Frightened people with numbers. They're usually right."),
            },
            Outro = new List<StoryPanel>(),
            Squad = new[] { "kestrel", "bulwark", "lamprey", "anvil" }, SquadSize = 4, Required = new[] { "anvil" }, Unlocks = new[] { "sandpiper" }, DeckGunCharges = 2, ParTime = 600,
            Ambience = new Ambience { GlobalLight = new Color(0.96f, 0.70f, 0.50f), LightIntensity = 0.80f, Tint = new Color(1f, 0.92f, 0.84f), Saturation = -2, Dust = 0.08f, Fog = 0.10f, HeadlightIntensity = 0.7f, Wind = new Vector2(1.0f, 0.3f), MusicId = "pilings", AmbientLoop = "amb_town" },
            Create = () => new M04Pilings()
        };
    }
}
