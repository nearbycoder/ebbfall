using System.Collections;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Small test range used by developers and automated checks: every surface, water, cliffs and a few enemies.
    /// Stages are separate scenarios (-stage N): 0 mixed fight, 1 armour, 2 air, 3 hover and water, 4 searchlights at night,
    /// 5 convoy, 6 balance duel (Bulwark against two Assessors and two Bailiffs), 7 forty-unit load test, 8 bosses, 9 minefield, 10 measured rule checks,
    /// 11 Old Marrow alone, 12 Foreclosure alone, 13 every machine on parade (to look at the art).
    /// Each one ends the mission when it is finished.
    /// </summary>
    public class SandboxMission : MissionScript
    {
        public static readonly MissionDef Definition = new MissionDef
        {
            Id = "sandbox", Number = 0, Title = "Sandbox", Subtitle = "Test range", Location = "Nowhere", Time = "Noon",
            Squad = new[] { "kestrel", "bulwark", "sandpiper", "anvil" }, SquadSize = 4, DeckGunCharges = 3, Create = () => new SandboxMission()
        };
        static readonly Vector2[] Haul = { new Vector2(14, 22), new Vector2(30, 26), new Vector2(46, 46), new Vector2(60, 66), new Vector2(82, 75) };
        public override void BuildMap(MapBuilder b)
        {
            b.Size(96, 96, 7).Base(Surface.Silt).Dunes(0.35f, 14).Patches(Surface.Salt, 11, 0.42f).Patches(Surface.Cracked, 9, 0.34f, 3)
             .Ellipse(new Vector2(66, 34), 15, 11, -2.2f, 8).Water(-0.6f)
             .Poly(new[] { new Vector2(14, 62), new Vector2(34, 58), new Vector2(40, 74), new Vector2(20, 82) }, 3f, 1.6f, Surface.Rock)
             .Road(new[] { new Vector2(8, 20), new Vector2(30, 26), new Vector2(46, 46), new Vector2(60, 66), new Vector2(88, 78) }, 5)
             .Rim()
             .Point("start", 24, 24).Point("start3", 46, 32).Point("start4", 20, 30).Point("start6", 34, 34).Point("start8", 30, 34).Point("foe", 58, 64).Point("lake", 68, 36).Point("duel", 50, 50).Point("camp", 48, 52).Point("shore", 80, 46).Zone("exit", 84, 76, 6)
             .Path("haul", Haul)
             .ScatterAll(new[] { "rock_a", "rock_b", "coral_a", "barrel" }, 60, 4)
             .Prop("wreck_trawler", 44, 24, 20).Prop("wreck_tug", 74, 58, 130);
        }
        public override float StartHeading(int stage) => stage == 3 ? 0 : 45;
        public override void Prepare(int stage)
        {
            if (stage != 4) return; var a = World.Ambience.Clone(); a.GlobalLight = new Color(0.42f, 0.52f, 0.78f); a.LightIntensity = 0.32f; a.HeadlightIntensity = 1; a.Saturation = -12; a.Bloom = 0.6f; a.Dust = 0.1f; World.FadeAmbience(a, 0.01f);
        }
        public override IEnumerator[] Stages() => new[] { Only(Mixed()), Only(Armour()), Only(Air()), Only(Hover()), Only(Night()), Only(Convoy()), Only(Duel()), Only(Load()), Only(Bosses()), Only(Mines()), Checks(), Only(OldMarrow()), Only(Foreclosure()), Only(LineUp()) };
        /// <summary>Run one scenario and finish, instead of rolling on into the next.</summary>
        IEnumerator Only(IEnumerator s) { while (s.MoveNext()) yield return s.Current; Director.Finish(true, null); }
        IEnumerator Clear(string text) { Goal("kill", text, TagMarkers("foe")); yield return null; yield return Until(() => Unit.CountTag("foe") == 0); Complete("kill"); }

        IEnumerator Mixed()
        {
            Group("foe", Order.Guard(P("foe")), P("foe"), 8, "assessor", "bailiff", "bailiff", "notary", "notary", "notary", "auditor", "tollgun");
            Chatter("oda", "Test range is live, Marshal. Try not to dent anything we own."); var c = Clear("Clear the test range"); while (c.MoveNext()) yield return c.Current;
        }
        IEnumerator Armour()
        {
            Group("foe", Order.Guard(P("duel"), 12), P("duel"), 7, "assessor", "collector", "assessor"); Group("foe", Order.Guard(P("foe"), 12), P("foe"), 8, "collector", "assessor", "assessor", "auditor"); var c = Clear("Break the armour"); while (c.MoveNext()) yield return c.Current;
        }
        IEnumerator Air()
        {
            Group("foe", Order.AttackMove(P("start")), P("duel"), 6, "notary", "notary", "notary", "notary", "notary", "notary"); Group("foe", Order.AttackMove(P("start")), P("foe"), 8, "summons"); yield return Wait(12); Group("foe", Order.AttackMove(P("start")), P("foe"), 8, "summons", "notary", "notary", "notary"); var c = Clear("Clear the sky"); while (c.MoveNext()) yield return c.Current;
        }
        IEnumerator Hover()
        {
            Group("foe", Order.Guard(P("lake"), 14), P("lake"), 7, "usher", "usher", "usher"); Group("foe", Order.Guard(P("shore"), 10), P("shore"), 6, "bailiff", "assessor", "tariff"); var c = Clear("Clear the lake"); while (c.MoveNext()) yield return c.Current;
        }
        IEnumerator Night()
        {
            Enemy("ledger", new Vector2(42, 40), 200, "foe"); Enemy("ledger", new Vector2(60, 58), 220, "foe"); var g = Group("foe", null, P("camp"), 9, "bailiff", "bailiff", "assessor"); g[0].Brain.SetOrder(Order.Patrol(new Vector2(40, 50), new Vector2(54, 42), new Vector2(58, 54))); g[1].Brain.SetOrder(Order.Patrol(new Vector2(62, 64), new Vector2(48, 58), new Vector2(52, 70))); g[2].Brain.SetOrder(Order.Guard(new Vector2(56, 62), 10));
            Goal("slip", "Reach the far side", At("exit")); yield return Until(() => SquadIn("exit")); Complete("slip");
        }
        IEnumerator Convoy()
        {
            var path = World.Path("haul"); var l = new System.Collections.Generic.List<Unit>(); for (int i = 0; i < 4; i++) { var u = Unit.Spawn(i % 2 == 0 ? "tanker" : "hauler", Haul[0] + (Haul[1] - Haul[0]).normalized * (3 - i) * 4.2f, 14, Team.Halyard, "convoy"); u.Label = "Tanker " + (i + 1); u.Brain.SetOrder(Order.FollowPath(path)); u.Brain.EscortRange = 24; u.Brain.StopForEnemies = i == 0; u.Brain.StopRange = 9; l.Add(u); }
            Goal("haul", "Bring the convoy across", () => { foreach (var u in l) if (u.Alive && !u.Brain.Arrived) return new[] { u.Position + u.Forward * 5 }; return new Vector2[0]; }, 4); bool a = false, b = false;
            while (true)
            {
                if (!a && l[0].Alive && l[0].Position.x > 34) { a = true; Group("foe", Order.AttackMove(l[0].Position), new Vector2(52, 58), 5, "bailiff", "bailiff", "notary", "notary", "notary"); } if (!b && l[0].Alive && l[0].Position.x > 54) { b = true; Group("foe", Order.AttackMove(l[0].Position), new Vector2(74, 62), 5, "assessor", "bailiff", "bailiff"); }
                int home = 0, alive = 0; foreach (var u in l) { if (u.Alive) alive++; if (u.Alive && u.Brain.Arrived) home++; } Progress("haul", home); if (alive == 0) { Lose("The convoy is gone."); yield break; } if (home == alive) break; yield return null;
            }
            Complete("haul");
        }
        IEnumerator Duel() { Squad.SetDeckGunCharges(0); Group("foe", Order.AttackMove(P("start6")), P("duel"), 7, "assessor", "bailiff", "assessor", "bailiff"); var c = Clear("Win the duel"); while (c.MoveNext()) yield return c.Current; }
        IEnumerator Load()
        {
            for (int i = 0; i < 4; i++) Group("foe", Order.AttackMove(P("start")), new Vector2(50 + i * 8, 48 + i * 7), 7, "assessor", "bailiff", "bailiff", "notary", "notary", "notary", "auditor", "collector", "usher"); var c = Clear("Survive the crowd"); while (c.MoveNext()) yield return c.Current;
        }
        IEnumerator Boss(string id, Vector2 at, Order order, string title)
        {
            var f = Enemy(id, at, 225, "foe"); f.Brain.SetOrder(order); GameEvents.RaiseBossChanged(f.Label, title); Goal("kill", "Break the machine", TagMarkers("foe")); yield return Until(() => !f.Alive); GameEvents.RaiseBossChanged(null, null); yield return Wait(5); Complete("kill");
        }
        IEnumerator Foreclosure() => Boss("foreclosure", new Vector2(56, 60), Order.AttackMove(P("start8")), "Foreclosure");
        IEnumerator OldMarrow() => Boss("old_marrow", new Vector2(60, 64), Order.MoveTo(new Vector2(40, 44)), "Old Marrow");
        IEnumerator Bosses() { var f = Foreclosure(); while (f.MoveNext()) yield return f.Current; var m = OldMarrow(); while (m.MoveNext()) yield return m.Current; }
        /// <summary>Every machine on parade, turning on the spot, then as wrecks. For looking at the art in the real light.</summary>
        IEnumerator LineUp()
        {
            Squad.SetOrder(SquadOrder.Hold); foreach (var r in Squad.Rigs) { r.Invulnerable = r.HoldFire = r.Frozen = r.Untargetable = r.Hidden = true; } var ids = new[] { "kestrel", "bulwark", "sandpiper", "anvil", "lamprey", "petrel", "tanker", "hauler", "notary", "bailiff", "assessor", "collector", "auditor", "usher", "summons", "tollgun", "tariff", "ledger" };
            var row = new System.Collections.Generic.List<Unit>(); Vector2 mid = new Vector2(32, 37); for (int i = 0; i < Squad.Rigs.Count; i++) Squad.Rigs[i].Position = mid;
            for (int i = 0; i < ids.Length; i++) { var u = Unit.Spawn(ids[i], mid + new Vector2((i % 6 - 2.5f) * 4.7f, (1 - i / 6) * 4.6f), 20, UnitCatalog.Get(ids[i]).Team, "parade"); u.Invulnerable = u.Untargetable = u.HoldFire = true; if (u.Brain != null) { Object.Destroy(u.Brain); u.Brain = null; } row.Add(u); }
            Battle.PlaceMine(mid + new Vector2(-3, 7.6f), Team.Neutral); Battle.PlaceMine(mid + new Vector2(-1, 7.6f), Team.Halyard); Battle.I.Fields.AddRepair(mid + new Vector2(2, 7.4f), 2.5f, 15, Team.Halyard, 0.1f); Battle.I.Pickups.Drop(mid + new Vector2(6.5f, 7.6f), 90);
            for (float t = 0; t < 16; t += Time.deltaTime) { foreach (var u in row) { u.Control = default; u.Heading = 20 + t * 22.5f; u.TurretHeading = 20 + t * 45; u.Velocity = Vector2.zero; } foreach (var r in Squad.Rigs) r.Position = mid; yield return null; }
            foreach (var u in row) { u.Invulnerable = false; u.Kill(default); } yield return Wait(10);
            // Both bosses: whole, crawlers going one at a time, torn open, wrecked.
            foreach (var r in Squad.Rigs) r.Position = new Vector2(62, 15); var big = new[] { Unit.Spawn("old_marrow", new Vector2(56, 18), 0, Team.Authority, "parade"), Unit.Spawn("foreclosure", new Vector2(70, 14), 20, Team.Authority, "parade") }; foreach (var u in big) { u.Invulnerable = u.Untargetable = u.HoldFire = true; Object.Destroy(u.Brain); u.Brain = null; }
            for (float t = 0; t < 14; t += Time.deltaTime)
            {
                foreach (var u in big) { u.Control = default; u.Velocity = Vector2.zero; } big[0].Heading = t % 4 < 2 ? 0 : 180; big[1].Heading = 20 + t * 25; big[1].TurretHeading = 20 + t * 40; if (t > 4) big[0].Dress?.BreakLeg((int)Mathf.Min(3, (t - 4) * 1.2f)); if (t > 9) foreach (var u in big) if (u.Dress != null) u.Dress.Open = true; yield return null;
            }
            foreach (var u in big) { u.Invulnerable = false; u.Kill(default); } yield return Wait(8);
        }
        IEnumerator Checks()
        {
            Squad.SetOrder(SquadOrder.Hold); foreach (var r in Squad.Rigs) { r.Invulnerable = r.HoldFire = r.Frozen = r.Untargetable = true; } Squad.InputEnabled = false; var c = new Ebbfall.Dev.CombatChecks(); yield return Run(c.Run());
            Debug.Log($"CHECKS {c.Passed} ok, {c.Failed} failed"); Director.Finish(c.Failed == 0, c.FirstFailure);
        }
        IEnumerator Mines()
        {
            for (int i = 0; i < 14; i++) Battle.PlaceMine(new Vector2(31 + i % 5 * 5f, 31 + i / 5 * 5f + i % 2 * 2f), Team.Authority); Group("foe", Order.Guard(P("duel"), 8), P("duel"), 5, "bailiff", "assessor", "bailiff"); var c = Clear("Cross the minefield"); while (c.MoveNext()) yield return c.Current;
        }
    }
}
