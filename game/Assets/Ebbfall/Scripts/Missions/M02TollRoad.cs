using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using static Ebbfall.Lay;

namespace Ebbfall
{
    public partial class M02TollRoad : MissionScript
    {
        static readonly string[] Names = { "Low Tide", "Margaret", "Forty Winks", "Plain Sailing" }; static readonly Vector2[] Berths = { new Vector2(164, 92.2f), new Vector2(164, 96.2f), new Vector2(172.5f, 92.2f), new Vector2(172.5f, 96.2f) };
        readonly List<Unit> _held = new List<Unit>(); Hook _clamps;

        public override IEnumerator[] Stages() => new[] { One(), Two(), Four(), Three(), Mouth() };
        public override void Prepare(int stage)
        {
            if (stage >= 1) Gone("gate1"); if (stage >= 2) { Gone("gate2"); Gone("mast"); } if (stage >= 3) Gone("booth2"); if (stage >= 4) { Gone("gate3"); Gone("barrels"); }
            Stencil("ONE", V(64, 34.2f), 2.7f, 0, 0.34f); Stencil("TWO", V(124, 69.2f), 2.7f, 0, 0.34f); Stencil("THREE", V(143.4f, 94), 2.1f, 0, 0.34f); Stencil("HAVE YOUR TOLL READY", V(64, 32), 0.56f, 0, 0.4f); Stencil("HAVE YOUR TOLL READY", V(124, 67), 0.56f, 0, 0.4f); Stencil("HAVE YOUR TOLL READY", V(143.4f, 92.1f), 0.56f, 0, 0.4f);
            foreach (var c in new[] { (0, 18.6f, 52.6f, 35), (0, 30, 43.4f, 35), (0, 44, 12, 25), (0, 40.5f, 80.6f, 40), (1, 93.4f, 37.6f, 35), (1, 79, 92.6f, 40), (1, 98, 11.6f, 45), (1, 104.6f, 89.6f, 30), (3, 151, 43.6f, 40), (3, 187, 30.6f, 60), (3, 184.6f, 101, 40), (3, 156.4f, 81.4f, 30) }) Salvage(c.Item1, V(c.Item2, c.Item3), c.Item4);
            if (stage < 4) for (int i = 0; i < 4; i++) { var t = Unit.Spawn("tanker", Berths[i], 180, Team.Neutral, "held"); t.Label = Names[i]; t.Frozen = t.Untargetable = t.Invulnerable = true; _held.Add(t); }
            // The lamp in his booth has burned in daylight for nine years.
            if (stage < 3) Run(Lamp());
        }
        IEnumerator Lamp()
        {
            var g = Proc.Renderer("his lamp", World.transform, Proc.Glow, Proc.Additive, Layers.World, Layers.SortY(73.4f, 3)); g.transform.position = new Vector3(120, 74.1f, 0); g.transform.localScale = Vector3.one * 2; while (Booth() && g != null) { g.color = new Color(1, 0.56f, 0.2f, 0.85f - 0.2f * Mathf.PerlinNoise(Time.time * 3, 2)); yield return null; } if (g != null) Object.Destroy(g.gameObject);
        }
        bool Booth() { var l = World.Tagged("booth2"); return l.Count > 0 && !l[0].Destroyed; }
        int Foes(string tag) => Unit.CountTag(tag);
        bool Near(Vector2 p, float r) => Squad.Active != null && (Squad.Active.Position - p).sqrMagnitude < r * r;
        bool Seen(string tag) { foreach (var u in Unit.All) if (u.Tag == tag && Waves.Seen(u.Position, -1)) return true; return false; }
        List<Vector2> Marks(string tag) { var l = new List<Vector2>(); foreach (var u in Unit.All) if (u.Tag == tag) l.Add(u.Position); return l; }
        static string[] Pick(string[] calm, string[] choppy, string[] squall) => Balance.Level == Difficulty.Calm ? calm : Balance.Level == Difficulty.Squall ? squall : choppy;
        static string[] L(params string[] s) => s;

        // ---------------------------------------------------------------- 0: one gun, facing the road
        IEnumerator One()
        {
            var gun = Toll.Gun(P("gun1"), 270, 60, "gun1"); Group("post1", Order.Guard(V(64, 49), 10), V(64, 49), 2, Pick(L("bailiff"), L("bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff")));
            var rig = Squad.Active; rig.Position = V(2, 22); yield return Look.DriveIn(rig, new[] { V(8, 22), V(16, 22) }, V(22, 25), 12.5f, 0.9f);
            int round = 0; Run(Plate(gun)); Goal("one", "Break Station One", () =>
            {
                if (gun == null || !gun.Alive) return new List<Vector2> { V(64, 48) }; var me = Squad.Active; if (me == null || round >= 2 || !((TollBrain)gun.Brain).Covers(me.Position) && Near(gun.Position, 13)) return new List<Vector2> { gun.Position };
                if (round == 0 && (Near(V(38, 31), 5) || me.Position.y > 34 && me.Position.x < 58)) round = 1; if (Near(V(56.5f, 57), 5)) round = 2; return new List<Vector2> { round == 0 ? V(38, 31) : V(56.5f, 57) };
            }); yield return Wait(0.8f);
            Chatter("brakka", "First gun looks down the road. Thick plate in front, and it's bolted. It can't look behind."); Aside("jory", "So we don't use the road."); yield return Until(() => Near(V(38, 28), 8) || Near(V(60, 26), 12) || !gun.Alive);
            if (gun.Alive && Near(V(38, 30), 10)) Aside("jory", "Why is it pink?", "oda", "Salt, and something that likes salt. Don't drink it."); yield return Until(() => gun == null || !gun.Alive || SquadIn("gate1"));
            if (gun == null || !gun.Alive) Cue("brakka", "One."); yield return Until(() => SquadIn("gate1") || Foes("post1") == 0 && !gun.Alive); Blast("gate1", V(64, 40)); Complete("one"); Checkpoint(1, "Station One"); PatchUp(0.4f);
        }

        /// <summary>A station gun wears its plate on the side the road is on. From there most of it bounces, and you can see it bounce.</summary>
        IEnumerator Plate(Unit gun)
        {
            var b = (TollBrain)gun.Brain; float hp = gun.Hp, next = 0; while (gun != null && gun.Alive)
            {
                var me = Squad.Active; bool front = me != null && b.Covers(me.Position); gun.DamageTakenMultiplier = front ? 0.45f : 1; if (front && gun.Hp < hp && Time.time > next) { next = Time.time + 0.25f; Vector2 at = gun.Position + Proj.Dir(b.Facing) * 1.1f; Fx.Play("sparks", at, b.Facing, 0.7f, 0.5f); AudioDirector.Play("ricochet", at, 0.6f); } hp = gun.Hp; yield return null;
            }
        }

        // ---------------------------------------------------------------- 1: the second station, and who used to stand there
        IEnumerator Two()
        {
            var gun = Toll.Gun(P("gun2"), 270, 60, "gun2"); Run(Plate(gun)); Group("post2", Order.Guard(V(118, 84), 12), V(122, 85), 3, Pick(L("bailiff"), L("bailiff", "bailiff"), L("bailiff", "bailiff", "assessor"))); Group("mastmen", Order.Guard(V(97, 84), 9), V(97, 83), 3, Pick(L("notary", "notary"), L("bailiff", "notary", "notary"), L("bailiff", "bailiff", "notary", "notary")));
            Prop mast = World.Tagged("mast").Count > 0 ? World.Tagged("mast")[0] : null; bool Up() => mast != null && !mast.Destroyed; int calls = 0;
            Goal("two", "Break Station Two", () => { var l = new List<Vector2>(); if (Up() && calls == 0) l.Add(mast.Position); if (gun != null && gun.Alive) l.Add(gun.Position); else if (Foes("post2") + Foes("patrol") > 0) { l.AddRange(Marks("post2")); l.AddRange(Marks("patrol")); } else l.Add(P("start2")); return l; }); Beckon("mast");
            yield return Wait(1.5f); Chatter("brakka", "Next one has a radio. Tall mast, left of the road. Break it and nobody comes."); Run(Calling()); if (Squad.DeckGunCharges > 0) Aside("oda", "The deck gun reaches that far. Two shells. I counted.");
            IEnumerator Calling()
            {
                yield return Until(() => !Up() || Near(gun != null ? gun.Position : P("gun2"), 17) || Foes("post2") < 2 && Near(V(118, 84), 24) || mast.Hp < 120); float heat = 0; Transform at = new GameObject("calling").transform; at.SetParent(World.transform, false);
                while (Up() && calls < (Balance.Level == Difficulty.Calm ? 1 : 2) && (Foes("gun2") + Foes("post2") > 0))
                {
                    heat += 1; Run(Pulse(mast.Position + V(0.2f, 5.6f))); AudioDirector.Play("missile_lock", mast.Position, 0.6f); if (heat == 2) Cue("dispatch", "Station Two reports a discourtesy. A patrol is on its way to you."); yield return Wait(1.1f); if (heat < 9) continue; heat = -26; calls++;
                    if (Up()) { Group("patrol", Order.AttackMove(V(120, 86)), V(150, 70), 3, Pick(L("bailiff", "bailiff"), L("bailiff", "bailiff", "assessor"), L("bailiff", "bailiff", "assessor", "bailiff"))); }
                }
                if (!Up() && calls == 0) Cue("jory", "Mast's down! Nobody's coming!", "brakka", "Good.");
            }
            yield return Until(() => Foes("gun2") + Foes("post2") == 0); yield return Until(() => Foes("patrol") == 0 && Near(V(124, 78), 13)); Blast("gate2", V(124, 75)); Complete("two"); yield return Wait(0.8f);
            Director.HushLines(); if (Booth()) { Run(Look.Toward(V(121.5f, 74.5f), 0.75f, 11.5f, 7)); yield return Say("jory", "The lamp's on in that booth. In broad daylight."); yield return Say("brakka", "I left it on."); } else { yield return Say("jory", "Sorry about the booth. Was it anybody's?"); yield return Say("brakka", "Mine."); } Checkpoint(2, "Station Two"); PatchUp(0.4f); yield return Wait(1);
        }
        IEnumerator Pulse(Vector2 at)
        {
            var r = Proc.Renderer("call", World.transform, Proc.Ring(0.05f, 0), Proc.Additive, Layers.Overlay, -60); r.transform.position = at; for (float t = 0; t < 1; t += Time.deltaTime / 0.9f) { r.transform.localScale = Vector3.one * Mathf.Lerp(0.4f, 7, t); r.color = new Color(1, 0.32f, 0.18f, (1 - t) * 0.8f); yield return null; } Object.Destroy(r.gameObject);
        }

        // ---------------------------------------------------------------- 2: four, because that is fair
        IEnumerator Four()
        {
            yield return Wait(1); Goal("four", "Beat the Captain's four", () => Foes("four") > 0 ? Marks("four") : new List<Vector2> { V(138, 93) }, 4); Director.HushLines(); yield return Say("stroud", "Captain Stroud, Cordon Authority. You drive well. I'd like you to stop."); yield return Wait(0.8f); yield return Say("stroud", "I will send four. I think that's fair.");
            var four = new List<Unit>(); var ids = Pick(L("bailiff", "assessor", "bailiff", "bailiff"), L("assessor", "bailiff", "bailiff", "assessor"), L("assessor", "bailiff", "assessor", "assessor")); var from = new[] { V(146, 68), V(141, 66), V(151, 70), V(146, 62) };
            for (int i = 0; i < 4; i++) four.AddRange(Group("four", Order.AttackMove(V(128, 90)), from[i], 0, ids[i])); int down() => 4 - Foes("four");
            yield return Until(() => Seen("four") || down() > 0); Aside("jory", "He said four. It's four.", "brakka", "He doesn't lie. That's the trouble with him."); while (Foes("four") > 0) { Progress("four", Mathf.Min(3, down())); yield return null; } Complete("four"); Checkpoint(3, "The Captain's four"); PatchUp(0.5f); yield return Wait(1.5f);
        }

        // ---------------------------------------------------------------- 3: the yard
        IEnumerator Three()
        {
            var a = Toll.Gun(P("gun3a"), 180, 62, "gun3"); var c = Toll.Gun(P("gun3b"), 180, 62, "gun3"); Group("yard", Order.Guard(V(168, 88), 14), V(168, 87), 4, Pick(L("bailiff", "bailiff"), L("assessor", "bailiff", "bailiff"), L("assessor", "bailiff", "bailiff"))); Group("yard", Order.Guard(V(178, 100), 12), V(178, 100), 3, Pick(L("notary", "notary"), L("notary", "notary"), L("notary", "notary", "notary"))); int charges = Squad.DeckGunCharges;
            _clamps = Hook.At(P("clamps"), 4.6f, 8); _clamps.Slip = 0.1f; _clamps.Cable(Berths[2], 0.8f); Goal("three", "Free the convoy at Station Three", () => { var l = new List<Vector2>(); if (!SquadIn("yard") && (Foes("gun3") > 0 || Shut())) { l.Add(WayIn()); l.AddRange(Marks("gun3")); } else if (_clamps != null && !_clamps.Done) l.AddRange(_clamps.Markers()); else l.AddRange(Marks("yard")); return l; }); Beckon("weak"); Run(Crates());
            Cue("brakka", "Two guns on the gate. The south wall's patched, past the pipe. I signed for the patch."); if (charges > 0) Run(Hint.Show(PlayerAction.DeckGun, "deck gun, on the guns", () => Squad.DeckGunCharges < charges || Foes("gun3") < 2, 12, 5));
            yield return Until(() => SquadIn("yard") && (Near(V(168, 94), 13) || Foes("gun3") == 0) || _clamps.Done); Cue("jory", "I can see them! Four tankers, and, oh. There's a dog.", "oda", "Clamps on the wheels. Stop in the middle and cut them."); yield return Until(() => _clamps.Done); if (Foes("yard") > 1) { Goal("three", "Clear the yard", () => Marks("yard")); yield return Until(() => Foes("yard") <= 1); }
            // The people those trucks belong to.
            Vector2 door = V(160, 102.3f); int aboard = 0; Goal("three", "Let the crews out of the lock-up", () => new List<Vector2> { V(160.5f, 99.6f) }); Cue("oda", "The crews are in the lock-up, north side of the yard. Eleven. Knock."); yield return Until(() => Near(V(160.5f, 99.6f), 5)); AudioDirector.Play("ram", door, 0.8f); Fx.Play("dust_land", door, 0, 0.8f);
            People.Here.Board(() => Berths[aboard % 4], new[] { door }, 11, 12, p => { aboard++; }); Goal("three", "Cover the crews", () => Foes("late") > 0 ? Marks("late") : new List<Vector2> { V(168, 98) }, 11); Group("late", Order.AttackMove(V(166, 95)), V(200, 94), 2, Pick(L("bailiff"), L("bailiff", "bailiff"), L("bailiff", "bailiff"))); Aside("jory", "Nine, ten, eleven. And the dog. The dog went first.");
            float t0 = Time.time; bool more = false; while (aboard < 11 && Time.time - t0 < 30) { Progress("three", Mathf.Min(10, aboard)); if (!more && aboard > 2) { more = true; Group("late", Order.AttackMove(V(166, 98)), V(197, 112), 2, Pick(L("notary"), L("notary", "notary"), L("notary", "notary", "notary"))); } yield return null; } yield return Until(() => Foes("late") <= 1); Blast("gate3", V(156, 94)); Complete("three"); Checkpoint(4, "Wheels free"); PatchUp(0.5f); yield return Wait(0.5f);
        }

        /// <summary>Is the gate still stacked with crates?</summary>
        bool Shut() => World.Tagged("gate3").FindAll(p => !p.Destroyed).Count > 2;
        /// <summary>With the guns up: through the break in the pipe and in by the patch. With the guns down the crates in the gate are nearer, for anybody on the road.</summary>
        Vector2 WayIn()
        {
            var me = Squad.Active; Vector2 p = me != null ? me.Position : P("start3"); if (p.x >= 166 && p.y < 90) return World.Tagged("weak").FindAll(w => !w.Destroyed).Count < 2 ? P("clamps") : V(182, 79); return Foes("gun3") == 0 && p.y > 79 ? V(150.6f, 94) : V(167, 69);
        }
        IEnumerator Crates() { yield return Until(() => Foes("gun3") == 0); if (!Shut() || SquadIn("yard")) yield break; Beckon("gate3"); yield return Hint.Show(PlayerAction.Primary, "shoot the crates", () => SquadIn("yard") || !Shut(), 9999, 3); }

        // ---------------------------------------------------------------- 4: the mouth of the causeway
        static readonly Vector2[] West = Curve(2.5f, V(172, 94.2f), V(150, 94), V(135, 94), V(127, 92), V(124, 86), V(124, 69), V(121, 60.5f), V(112, 58), V(94, 58), V(75, 58));
        IEnumerator Mouth()
        {
            Gone("booth2"); if (_held.Count == 0) for (int i = 0; i < 4; i++) { var t = Unit.Spawn("tanker", Berths[i], 180, Team.Neutral, "held"); t.Label = Names[i]; t.Frozen = true; _held.Add(t); } var foes = new[] { V(203, 94), V(203, 92), V(203, 96) };
            var convoy = Convoy.Spawn(West, 0); convoy.EscortRange = 0; convoy.StopRange = 0; convoy.Speed = 0.72f; convoy.Armour = 0.5f; convoy.Mends = 9; bool lost = false; foreach (var t in _held) t.OnDestroyed += (x, d) => { if (!lost) FailGoal("whole"); lost = true; Cue("oda", x.Label + " is gone."); if (!_held.Exists(h => h != null && h != x && h.Alive)) Lose("Every tanker is gone."); };
            foreach (var t in _held) { t.Untargetable = t.Invulnerable = false; t.Team = Team.Halyard; t.DamageTakenMultiplier = 0.5f; }
            Goal("hold", "Hold the causeway until it is clear", () => Foes("column") > 0 ? Marks("column") : new List<Vector2> { V(176, 94) }, 4); Goal("whole", "Lose no tankers", convoy.Markers, 0, true); Run(Column(foes)); Cue("oda", "Eleven aboard. They go one at a time, the engines are cold. Keep the gate.");
            for (int i = 0; i < 4; i++) { yield return Wait(i == 0 ? 4 : 9); if (_held[i] != null && _held[i].Alive) { _held[i].Frozen = false; convoy.Add(_held[i], Names[i]); AudioDirector.Play("horn", _held[i].Position); } }
            // Clear means past the second station, where nobody behind can reach them.
            bool Clear(Convoy.Truck t) => t.Alive && t.Brain.Progress > (_spent && Foes("column") == 0 ? 20 : 78); int clear; do { clear = 0; foreach (var t in convoy.Trucks) if (Clear(t)) clear++; if (clear < convoy.Alive) Progress("hold", clear); yield return null; } while (clear < convoy.Alive || convoy.Alive == 0); if (!lost) Complete("whole"); _done = true;
            Goal("hold", "Break the last of the column", () => Marks("column"), 0); yield return Until(() => Foes("column") == 0); Complete("hold"); foreach (var r in Squad.Rigs) r.Invulnerable = true; AudioDirector.Play("horn", convoy.Head); yield return Wait(1); Director.HushLines(); yield return Say("stroud", "Four wasn't enough. I'll remember that."); yield return Wait(0.8f);
        }
        bool _done, _spent;
        IEnumerator Column(Vector2[] from)
        {
            var waves = Balance.Level == Difficulty.Calm ? new[] { L("bailiff", "bailiff"), L("assessor", "bailiff"), L("notary", "notary", "notary", "bailiff"), L("assessor", "assessor") } : Balance.Level == Difficulty.Squall ? new[] { L("bailiff", "bailiff", "bailiff"), L("assessor", "bailiff", "bailiff"), L("notary", "notary", "notary", "notary", "bailiff"), L("collector", "bailiff") } : new[] { L("bailiff", "bailiff"), L("assessor", "bailiff", "bailiff"), L("notary", "notary", "notary", "notary", "bailiff"), L("collector", "bailiff", "bailiff") };
            for (int w = 0; w < waves.Length && !_done; w++)
            {
                yield return Wait(w == 0 ? 3 : 5); if (w == 0) Cue("dispatch", "A column is on its way to assist you with your departure."); if (w == 3) Cue("brakka", "That last one's a Collector. Get behind it, or get Oda.");
                for (int i = 0; i < waves[w].Length; i++) { Group("column", Order.AttackMove(V(168, 94)), from[i % 3], 0, waves[w][i]); yield return Wait(0.8f); } float t = 0; while (!_done && Foes("column") > 1 && t < 17) { t += Time.deltaTime; yield return null; }
            }
            _spent = true;
        }
    }
}
