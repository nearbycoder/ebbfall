using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class M01SaltAndRust
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "m01", Number = 1, Act = 1, Title = "Salt and Rust", Subtitle = "Three condensers, one quiet wreck", Location = "Scour Flats", Time = "First light", ChartPos = new Vector2(0.18f, 0.22f),
            Intro = new List<StoryPanel>
            {
                new StoryPanel("ebb_a", "Forty-one years ago the sea went out and did not come back. They call it the Ebb."),
                new StoryPanel("ebb_b", "So people moved in. Ships make good houses, if you don't mind the floor sloping."),
                new StoryPanel("halyard", "Halyard Company hauls what the Freeholds need. Today that is water."),
            },
            Briefing = new List<DialogueLine>
            {
                new DialogueLine("oda", "Three condensers in the Ada Merrow. They make water out of morning. Pilings is down to nine days."),
                new DialogueLine("jory", "Nobody's touched that wreck in years. Why not?"),
                new DialogueLine("oda", "Because it's on the Authority's list. Go early."),
            },
            Goals = new[] { "Open the wreck of the Ada Merrow", "Winch the condensers onto the hauler", "Bring the hauler home to the Constancy" }, Optional = "Bring all three condensers",
            Debrief = new List<DialogueLine>
            {
                new DialogueLine("oda", "Two and you'd have had my thanks. Three and you'll have soup."),
                new DialogueLine("jory", "Oda, what did it sound like? The sea?"),
                new DialogueLine("oda", "Like someone breathing in the next room."),
            },
            Outro = new List<StoryPanel>(),
            Squad = new[] { "kestrel", "bulwark" }, SquadSize = 2, Required = new[] { "kestrel", "bulwark" }, Unlocks = System.Array.Empty<string>(), DeckGunCharges = 1, ParTime = 240,
            Ambience = new Ambience { GlobalLight = new Color(1f, 0.86f, 0.69f), LightIntensity = 1.12f, Tint = new Color(1f, 0.97f, 0.92f), Saturation = 2, Contrast = 12, Dust = 0.10f, Fog = 0.42f, HeadlightIntensity = 0.5f, Wind = new Vector2(0.9f, -0.15f), MusicId = "flats", AmbientLoop = "amb_wind" },
            Create = () => new M01SaltAndRust()
        };
    }
}
