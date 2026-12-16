using System.Collections;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Small test range used by developers and automated checks: every surface, water, cliffs and a few enemies.</summary>
    public class SandboxMission : MissionScript
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "sandbox", Number = 0, Title = "Sandbox", Subtitle = "Test range", Location = "Nowhere", Time = "Noon",
            Squad = new[] { "kestrel", "bulwark", "sandpiper", "anvil" }, SquadSize = 4, DeckGunCharges = 3, Create = () => new SandboxMission()
        };
        public override void BuildMap(MapBuilder b)
        {
            b.Size(96, 96, 7).Base(Surface.Silt).Dunes(0.35f, 14).Patches(Surface.Salt, 11, 0.42f).Patches(Surface.Cracked, 9, 0.34f, 3)
             .Ellipse(new Vector2(66, 34), 15, 11, -2.2f, 8).Water(-0.6f)
             .Poly(new[] { new Vector2(14, 62), new Vector2(34, 58), new Vector2(40, 74), new Vector2(20, 82) }, 3f, 1.6f, Surface.Rock)
             .Road(new[] { new Vector2(8, 20), new Vector2(30, 26), new Vector2(46, 46), new Vector2(60, 66), new Vector2(88, 78) }, 5)
             .Rim()
             .Point("start", 24, 24).Point("foe", 58, 64).Zone("exit", 84, 76, 6)
             .ScatterAll(new[] { "rock_a", "rock_b", "coral_a", "barrel" }, 60, 4)
             .Prop("wreck_trawler", 44, 24, 20).Prop("wreck_tug", 74, 58, 130);
        }
        public override IEnumerator[] Stages() => new[] { Fight() };
        public override float StartHeading(int stage) => 45;
        IEnumerator Fight()
        {
            Goal("kill", "Clear the test range", TagMarkers("foe"));
            Group("foe", Order.Guard(P("foe")), P("foe"), 8, "assessor", "bailiff", "bailiff", "notary", "notary", "notary", "auditor", "tollgun");
            yield return Say("oda", "Test range is live, Marshal. Try not to dent anything we own.");
            yield return Until(() => Unit.CountTag("foe") == 0);
            Complete("kill");
        }
    }
}
