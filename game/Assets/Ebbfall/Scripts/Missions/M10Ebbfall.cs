using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// The last one. A beach, a duel, a house on a hill with the sea climbing the hill, a drive along the foot of the wall, a last stand,
    /// and then nobody shoots at anybody and the water comes in at walking pace. Control never leaves the player.
    /// </summary>
    public partial class M10Ebbfall : MissionScript
    {
        /// <summary>The sea when each stage opens, and where it stands with n sluices open.</summary>
        static readonly float[] LevelAt = { -0.15f, -0.1f, -0.05f, 1.12f, 1.36f, 1.85f }, SeaWith = { -0.05f, 0.16f, 0.4f, 0.66f, 0.9f, 1.12f, 1.36f, 1.55f, 1.7f, 1.85f };
        static readonly int[] GatesAt = { 0, 0, 0, 5, 6, 9 };
        /// <summary>Where the driven rig is, or last was: for a second after the last one burns there is none, and the script is still running.</summary>
        Vector2 Lead => Squad.Active != null ? _lead = Squad.Active.Position : _lead; Vector2 _lead;
        static bool Hard => Balance.Level == Difficulty.Squall; static bool Easy => Balance.Level == Difficulty.Calm; static float Wind => Easy ? 13 : Hard ? 16 : 15;
        Tide _tide; int _open; bool _held; Unit _ship;

        public override IEnumerator[] Stages() => new[] { Shore(), Causeway(), Hold(), Six(), LastThree(), Dawn() };
        public override float StartHeading(int stage) => stage == 0 ? 100 : stage == 1 ? 90 : stage == 5 ? 270 : 250;
        public override void Prepare(int stage)
        {
            foreach (var p in World.Tagged("constancy")) p.SetState("float"); _tide = Tide.Here.Set(LevelAt[stage]).DrownLamps(0.9f); _tide.Minding = true; if (stage < 5) _tide.MarkLine(12);
            foreach (var p in World.Tagged("floater")) _tide.Float(p, 0.3f, new Vector2(Random.Range(-0.2f, 0.2f), Random.Range(0.1f, 0.3f))); foreach (var p in World.Tagged("floater_big")) _tide.Float(p, 0.9f, new Vector2(Random.Range(-0.12f, 0.12f), Random.Range(0.05f, 0.2f)));
            for (int i = 0; i < GatesAt[stage]; i++) Gate(i, true); _open = GatesAt[stage]; if (stage < 5) { var six = Sites.Here.Add("pin", "pin"); six.Toughness(Easy ? 360 : 520); six.Wanted = false; if (stage > 3) Sites.Here.Fall(six, true); } else foreach (var p in World.Tagged("pin").ToArray()) Sites.Ruin(p);
            if (stage >= 2) { Battle.PlaceWreck("foreclosure", new Vector2(69, 96), 250, stage < 5); Stroud(new Vector2(73.5f, 99.5f)); }
            if (stage >= 1) for (int i = 0; i < 3; i++) Battle.PlaceWreck(i == 1 ? "assessor" : "bailiff", new Vector2(64 + i * 9, 45 - i * 2), 200 + i * 40);
            Waves.Here.AddSide("west", new Vector2(57.5f, 127.2f), new Vector2(68, 126), new[] { Relief.At(WestRoad, 0.3f) + new Vector2(0, -4), Relief.At(WestRoad, 0.52f) + new Vector2(0, -4), Relief.At(WestRoad, 0.74f) + new Vector2(0, -4) }, new Vector2(4, 118.6f), new Vector2(8, 119.5f), new Vector2(5, 122));
            Waves.Here.AddSide("east", new Vector2(86.5f, 127.4f), new Vector2(76, 126), new[] { Relief.At(EastRoad, 0.3f) + new Vector2(0, -4), Relief.At(EastRoad, 0.52f) + new Vector2(0, -4), Relief.At(EastRoad, 0.74f) + new Vector2(0, -4) }, new Vector2(139, 115.2f), new Vector2(135, 116.8f), new Vector2(138, 119));
            Waves.Here.AddSide("strand", new Vector2(66, 115.4f), new Vector2(72, 124), new Vector2[0], new Vector2(72, 72), new Vector2(68, 76), new Vector2(76, 76));
            Waves.Here.AddSide("sea", new Vector2(80, 115.2f), new Vector2(72, 125), new Vector2[0], new Vector2(30, 96), new Vector2(114, 92), new Vector2(24, 106), new Vector2(120, 104));
            foreach (var s in new[] { (0, 44, 33.5f, 20), (0, 13.5f, 39.5f, 35), (0, 118, 26, 30), (1, 22, 70.5f, 35), (1, 108.5f, 79, 30), (2, 47, 119, 25), (2, 97, 139.5f, 25), (3, 29.5f, 158, 25), (3, 98, 157.2f, 35) }) Lay.Salvage(s.Item1, new Vector2(s.Item2, s.Item3), s.Item4);
            if (stage < 2) foreach (var p in World.Tagged("strand_lamp")) if (stage == 1) Sites.Here.Douse(p, -1);
        }
        void Bet() { if (Director.Find("whole") == null) Goal("whole", "Lose no more than one rig", null, 0, true); }
        public override void Tick() { var o = Director.Find("whole"); if (o != null && o.State == ObjectiveState.Active && Director.RigsLost > 1) FailGoal("whole"); if (_roar.Count > 0) Roar(); }

        // ---- the sluices ----
        readonly List<Vector2> _roar = new List<Vector2>(); float _roarT; int _roarI;
        void Gate(int i, bool already)
        {
            var g = World.Tagged("sluice" + i); if (g.Count > 0) g[0].SetState("open"); var foot = new Vector2(SluiceX(i), 160.6f); _roar.Add(foot); if (already) return;
            AudioDirector.Play("impact_metal", foot); AudioDirector.Play("splash_large", CameraRig.I.Center + Vector2.ClampMagnitude(foot - CameraRig.I.Center, 9)); AudioDirector.Play("thunder", foot); Fx.Shake(0.55f, CameraRig.I.Center); for (int k = 0; k < 7; k++) Fx.Play("water_burst", foot + Random.insideUnitCircle * 3.4f, 270, 1.9f); Fx.Play("splash_big", foot, 0, 3); Fx.Play("shockwave", foot, 0, 1.6f);
        }
        /// <summary>Open gates never stop: spray at whichever of them is near the picture, taking turns.</summary>
        void Roar() { if ((_roarT -= Time.deltaTime) > 0) return; _roarT = 0.05f; var p = _roar[_roarI++ % _roar.Count]; var v = CameraRig.I.View; if (p.y > v.yMax + 4 || p.x < v.xMin - 5 || p.x > v.xMax + 5) return; Fx.Play("spray", p + new Vector2(Random.Range(-3.6f, 3.6f), Random.Range(-1.6f, 1.2f)), 270, Random.Range(1.2f, 2.1f)); if (Random.value < 0.25f) Fx.Play("splash_big", p + new Vector2(Random.Range(-3, 3), Random.Range(-1.5f, 0)), 0, Random.Range(1.2f, 2)); if (Random.value < 0.06f) AudioDirector.Play("splash_large", p, 0.5f); }
        static readonly string[] Count = { "One.", "Two.", "Three. Somebody has oiled this. Recently.", "Four.", "Five.", "Six.", "Seven.", "Eight." };
        bool Crowded() { foreach (var u in Unit.All) if (u.Team == Team.Authority && !u.Untargetable && (u.Position - (House + new Vector2(0, -5))).sqrMagnitude < (u.IsAir ? 64 : 170)) return true; return false; }
        /// <summary>Wind one sluice by hand. The wheel only turns while nobody hostile is in the yard.</summary>
        IEnumerator WindOpen(int i, float seconds)
        {
            var o = Director.Find("sluices"); float t = 0, click = 0, moan = 0; while (t < seconds)
            {
                if (Squad.Rigs.Count == 0) { yield return null; continue; }
                bool stop = Crowded(); if (!stop) { t += Time.deltaTime; if ((click -= Time.deltaTime) <= 0) { click = 0.9f; AudioDirector.Play("mine_arm", House, 0.5f); } } else if ((moan -= Time.deltaTime) <= 0) { moan = 22; Aside("ilse", Random.value < 0.5f ? "They're in the yard. I can't turn it and duck." : "It's stopped. I've stopped. Get them off the hill."); }
                if (o != null) o.Progress01 = t / seconds; yield return null;
            }
            if (o != null) o.Progress01 = -1; Gate(i, false); _open = i + 1; Progress("sluices", _open); _tide.Hurry(SeaWith[_open], 12); if (i < Count.Length) Cue("ilse", Count[i]);
        }
        void Inside(float delay) { var p = People.Here.Add(new Vector2(70, 125.5f), 1, 90); p.Speed = 2.4f; People.Here.Walk(p, x => People.Here.Remove(x), new Vector2(71, 127.6f), new Vector2(72, 129.6f)); }
        void Stroud(Vector2 at) { var p = People.Here.Add(at, People.Stroud, 270); p.Heading = 250; _stroud = p; } People.Person _stroud;

        // ---- 1. the shore ----
        IEnumerator Shore()
        {
            Bet(); Goal("shore", "Land below the Gates", At("rise")); AudioDirector.Play("impact_metal", new Vector2(86, 15)); AudioDirector.Play("splash_large", new Vector2(84, 15)); Fx.Shake(0.5f, CameraRig.I.Center); for (int i = 0; i < 5; i++) Fx.Play("water_burst", new Vector2(82.5f, 9 + i * 2), 180, 1.7f);
            void Put(string id, float x, float y, float face = 270) { var u = Enemy(id, World.Nav.NearestWalkable(new Vector2(x, y), UnitCatalog.Get(id).Move, UnitCatalog.Get(id).Radius), face, "shore"); u.Brain.SetOrder(Order.Guard(u.Position, 7)); }
            Put("ledger", 54, 40.6f, 250); Put("ledger", 91.5f, 40, 290); Put("tollgun", 61.5f, 39.4f); Put("tollgun", 83.5f, 39.6f); Put("bailiff", 52, 36); Put("bailiff", 92, 36); Put("assessor", 71.5f, 43); Put("auditor", 66, 60); if (!Easy) { Put("assessor", 25, 59); Put("bailiff", 112, 69); Put("auditor", 79, 61); Put("bailiff", 64, 35); } if (!Easy) { Put("tollgun", 50, 41); Put("tollgun", 96, 41.4f); } if (Hard) { Put("collector", 72, 60); Put("tollgun", 72, 62); }
            yield return Wait(1.2f); Chatter("oda", "That's as far up the beach as she goes. Out, all of you. Wheels first."); Chatter("brakka", "Two guns on the rise, and lamps. The road goes straight between them. The gully on the left doesn't.");
            float go = Time.time + 9; yield return Until(() => Time.time > go || Lead.y > 31); foreach (var u in Group("shore", Order.AttackMove(new Vector2(76, 24)), new Vector2(72, 46), 2.4f, Hard ? new[] { "bailiff", "bailiff", "bailiff", "assessor" } : Easy ? new[] { "bailiff", "bailiff" } : new[] { "bailiff", "bailiff", "bailiff" })) { } Waves.Here.Send("strand", "shore", 0.6f, i => Order.AttackMove(new Vector2(76, 26)), new[] { "notary", "notary", "notary", "notary" });
            yield return Until(() => Lead.y > 38 || SquadIn("rise")); Aside("jory", "I can see all nine. They're so much bigger than the drawing.");
            yield return Until(() => Lead.y > 49.5f && Near("shore", 19) == 0); Complete("shore"); Checkpoint(1, "Over the rise"); PatchUp(); yield return Wait(1);
        }
        int Near(string tag, float r) { int n = 0; foreach (var u in Unit.All) if (u.Tag == tag && (u.Position - Lead).sqrMagnitude < r * r) n++; return n; }

        // ---- 2. the duel ----
        IEnumerator Causeway()
        {
            Bet(); foreach (var u in Unit.WithTag("shore")) if (u.Brain != null && u.Position.y < 60) u.Brain.SetOrder(Order.Guard(u.Position, 6)); Goal("ship", "Break the Foreclosure", () => _ship != null && _ship.Alive ? new[] { _ship.Position } : new[] { P("landship") });
            var lamps = World.Tagged("strand_lamp").ToArray(); for (int i = 0; i < lamps.Length; i++) Sites.Here.Douse(lamps[i], 0.4f + (lamps.Length - i) * 0.3f); yield return Wait(1.4f); Chatter("brakka", "Somebody's put the lamps out.");
            _ship = Unit.Spawn("foreclosure", P("landship"), 270, Team.Authority, "ship"); var b = (ForeclosureBrain)_ship.Brain; b.Ground = new Rect(58, 64, 28, 48); _ship.HoldFire = _ship.Untargetable = _ship.Invulnerable = true; _ship.Frozen = true; _ship.Hp = _ship.MaxHp *= Easy ? 1 : Hard ? 1.75f : 1.45f;
            yield return Until(() => Lead.y > 70); yield return Until(() => Director.LinesWaiting == 0 && Director.CurrentLine == null); AudioDirector.Play("horn", _ship.Position, 1, 0); Fx.Shake(0.35f, CameraRig.I.Center); Run(LookAt(P("landship") + new Vector2(0, -5), 3.6f, 12)); yield return Wait(0.5f); Wake(); yield return Say("stroud", "Marshal. I asked for this one. I hope you don't mind.");
            _ship.HoldFire = _ship.Untargetable = _ship.Invulnerable = false; _ship.Frozen = false; b.Alert(Lead); GameEvents.RaiseBossChanged(_ship.Label, "Captain Stroud's landship"); b.Charging += () => { if (_rams++ == 0) Cue("brakka", "It's going to run at you. Get out of the light."); }; b.StuckFast += () => { if (_stuck++ == 0) Cue("brakka", "It's dug itself in. Now. Everything you have."); }; b.Breached += () => { Cue("stroud", "My orders say nothing about the water. I did ask."); Run(Escort(Hard ? 4 : 2)); };
            if (!Easy) Run(FirstEscort()); var at = _ship.Position; while (_ship.Alive) { at = _ship.Position; yield return null; } foreach (var u in Unit.WithTag("escort")) { if (u.IsAir) u.Brain.SetOrder(Order.Retreat(new Vector2(72, 170))); else Turn(u); } AudioDirector.SetIntensity(0);
            yield return Wait(3.2f); GameEvents.RaiseBossChanged(null, null); Stroud(at + new Vector2(at.x > 72 ? -4.2f : 4.2f, -1.4f)); yield return Wait(1.2f); yield return Say("stroud", "The control house is yours. The handle sticks. Pull it left."); Complete("ship"); Checkpoint(2, "The causeway is open"); PatchUp(0.6f); yield return Wait(0.5f);
        }
        int _rams, _stuck;
        /// <summary>Its lamps come up in pairs, from the ground to the bridge.</summary>
        void Wake() { for (int i = 0; i < 3; i++) Fx.Light(_ship.Position + new Vector2(0, -3 - i * 2), new Color(1, 0.86f, 0.62f), 9 + i * 3, 1.1f, 4.5f, 1); Fx.Play("smoke_column", _ship.Position, 90, 1, 3); }
        IEnumerator FirstEscort() { yield return Until(() => !_ship.Alive || _ship.Hp01 < 0.68f); if (_ship.Alive) yield return Escort(Hard ? 3 : 2); }
        IEnumerator Escort(int n) { for (int i = 0; i < n && _ship.Alive; i++) { var u = Enemy(i % 2 == 0 ? "bailiff" : "notary", World.Nav.NearestWalkable(new Vector2(i % 2 == 0 ? 66 : 78, 116), MoveKind.Wheeled, 1), 270, "escort"); u.Brain.SetOrder(Order.AttackMove(Lead)); yield return Wait(1.2f); } }

        // ---- 3. the house on the hill ----
        IEnumerator Hold()
        {
            Bet(); var w = Waves.Here; Goal("house", "Hold the control house", At("house")); yield return Until(() => SquadIn("house")); Inside(0); yield return Wait(1.6f); Chatter("ilse", "Nine wheels on one wall, all labelled. She must have done the labels herself."); Goal("sluices", "Open nine sluices", null, 9); Plinths(); yield return Wait(4); Chatter("brakka", "They'll come up both roads until there aren't any roads. Keep them off the hill.");
            string[][] west = { new[] { "bailiff", "bailiff", "bailiff", "assessor" }, new[] { "notary", "notary", "notary" }, new[] { "assessor", "bailiff", "assessor", "bailiff" }, new[] { "bailiff", "bailiff", "auditor" }, new[] { "summons" } }, east = { null, new[] { "assessor", "bailiff", "bailiff", "assessor" }, new[] { "notary", "notary", "auditor", "bailiff" }, new[] { "collector", "bailiff", "assessor" }, new[] { "assessor", "bailiff" } };
            for (int i = 0; i < 5; i++)
            {
                string tag = "g" + i; if (west[i] != null) Run(Attack("west", tag, Trim(west[i]), 2)); if (east[i] != null) Run(Attack("east", tag, Trim(east[i]), west[i] != null ? 7 : 2)); if (i == 4) Run(Skiffs(tag, Easy ? 2 : Hard ? 4 : 3)); if (i == 3 && !Easy) Run(Skiffs(tag, 1));
                yield return Wait(7); yield return WindOpen(i, Wind); if (i == 0) Aside("jory", "It's on the flats already. It's just... walking in."); if (i == 2) Aside("dispatch", "Garrison, your access roads are reported wet. I've never had to say that word on this channel."); if (i == 3) Aside("brakka", "That's the roads gone. Now it's only what floats, and what flies.");
                float cap = Time.time + (Hard ? 5 : 12); yield return Until(() => w.Left(tag) <= 1 || Time.time > cap); w.QuietAll();
            }
            Complete("house"); yield return Until(() => !Crowded()); Checkpoint(3, "Five sluices open"); PatchUp(); yield return Wait(0.8f);
        }
        static string[] Trim(string[] ids) { if (!Easy || ids.Length < 3) return ids; var l = new List<string>(ids); l.RemoveAt(l.Count - 1); return l.ToArray(); }
        IEnumerator Attack(string side, string tag, string[] ids, float wait) { yield return Wait(wait); yield return Waves.Here.Warn(side, 2); Waves.Here.Send(side, tag, 1.1f, ids); }
        IEnumerator Skiffs(string tag, int n) { yield return Wait(3); Waves.Here.Ring(Waves.Here.Find("sea")); var l = new string[n]; for (int i = 0; i < n; i++) l[i] = "usher"; Waves.Here.Send("sea", tag, 1.6f, l); }
        void Plinths() { if (Plinth.All.Count > 0) return; Plinth.Place("left", PlinthKind.Gun, new Vector2(61.5f, 128.5f), 190); Plinth.Place("right", PlinthKind.Gun, new Vector2(82.8f, 128.3f), 350); Plinth.Place("well", PlinthKind.Buoy, new Vector2(72, 120.6f)); Plinth.Kits = Easy ? 3 : 2; Plinth.Offer(true); }

        // ---- 4. sluice six ----
        IEnumerator Six()
        {
            Bet(); Again(5); var pin = Sites.Here.Find("pin"); float t = 0; AudioDirector.Play("impact_metal", House); Chatter("ilse", "Six won't move. The wheel turns and the gate doesn't."); Chatter("oda", "There's a safety pin. It's on the outside. It would be."); Chatter("ilse", "Somebody has to drive out along the foot of the wall and shoot it.");
            pin.Wanted = true; Goal("sluices", "Shoot the pin out of sluice six", pin.Markers, 9); Lay.Beckon("pin"); Run(Sites.Teach(PlayerAction.Primary, "shoot the pin", null, pin));
            void Put(string id, float x, float y, float face) { var u = Enemy(id, World.Nav.NearestWalkable(new Vector2(x, y), UnitCatalog.Get(id).Move, UnitCatalog.Get(id).Radius), face, "ledge"); u.Brain.SetOrder(Order.Guard(u.Position, 5)); }
            Put("tollgun", 57, 156.6f, 180); Put("bailiff", 34, 156.4f, 180); Put("bailiff", 37, 157, 180); Put("assessor", 82, 156.4f, 180); if (!Easy) { Put("bailiff", 26, 149.5f, 60); Put("ledger", 70, 157.8f, 190); } if (Hard) Put("tollgun", 92, 157, 180);
            yield return Until(() => pin.Down || (Lead - new Vector2(28, 152)).sqrMagnitude < 190); Run(Harass()); if (!pin.Down) Aside("jory", "Don't look left. I looked left.");
            while (!pin.Down) { t += Time.deltaTime; yield return null; } yield return Wait(0.5f); Gate(5, false); Fx.Shake(1, CameraRig.I.Center); _open = 6; Progress("sluices", 6); _tide.Hurry(SeaWith[6], 12); Cue("ilse", "Six."); Checkpoint(4, "Six sluices open"); PatchUp(Easy ? 0.5f : 0.3f); yield return Wait(1.5f);
        }
        void Again(int open) { if (Director.Find("sluices") == null) { Goal("sluices", "Open nine sluices", null, 9); Progress("sluices", open); } }
        IEnumerator Harass() { yield return Wait(3); var ids = Easy ? new[] { "notary", "notary", "notary" } : Hard ? new[] { "summons", "notary", "notary", "usher", "usher" } : new[] { "summons", "notary", "notary", "usher" }; foreach (var id in ids) { if (Director.Over) yield break; var v = CameraRig.I.View; var def = UnitCatalog.Get(id); var u = Enemy(id, World.Nav.NearestWalkable(new Vector2(Mathf.Min(138, v.xMax + 5), 151), def.Move, def.Radius), 180, "ledge"); u.Brain.SetOrder(Order.AttackMove(Lead)); yield return Wait(2.2f); }
            // They keep after whoever is on the ledge instead of hanging about on the dry side of the wall.
            while (_open < 6 && !Director.Over) { yield return Wait(5); if (_open < 6 && Squad.Active != null) foreach (var u in Unit.WithTag("ledge")) if (u.IsAir || u.Def.Move == MoveKind.Hover) u.Brain.SetOrder(Order.AttackMove(Lead)); } }

        // ---- 5. the last three ----
        IEnumerator LastThree()
        {
            Bet(); Again(6); Goal("sluices", "Hold the control house until nine", At("house"), 9); Perception.StandDown(); foreach (var u in Unit.WithTag("ledge")) if (u.IsAir) u.Brain.SetOrder(Order.Retreat(new Vector2(140, 170)));
            // Nobody attacks while Lyle talks. The drive back along the wall is hers.
            AudioDirector.SetIntensity(0); yield return Wait(1.6f); yield return Say("lyle", "Are you opening them in order?"); yield return Wait(0.5f); yield return Say("ilse", "Yes."); yield return Wait(0.7f); yield return Say("lyle", "Good. I never found anyone who would."); yield return Wait(2.2f);
            yield return Until(() => SquadIn("house") && !Crowded()); AudioDirector.SetIntensity(1); Chatter("brakka", "Here's everyone who's left. They've nowhere else to stand either."); Plinths(); Run(Last("last7", 0)); yield return Wait(4); yield return WindOpen(6, Wind); Run(Last("last8", 1)); yield return WindOpen(7, Wind + 2); Run(Last("last9", 2)); Aside("jory", "One more. One more, one more, one more.");
            yield return WindOpen(8, Wind + 4); Complete("sluices"); Checkpoint(5, "Nine"); Silence();
        }
        IEnumerator Last(string tag, int k)
        {
            var w = Waves.Here; if (k == 0) { w.Warn("sea", 2); w.Send("sea", tag, 1.4f, Easy ? new[] { "usher", "usher" } : Hard ? new[] { "usher", "usher", "usher", "usher", "usher" } : new[] { "usher", "usher", "usher", "usher" }); yield return Wait(Easy ? 7 : 4); w.Send("strand", tag, 0.8f, Easy ? new[] { "notary", "notary", "bailiff" } : Hard ? new[] { "bailiff", "bailiff", "collector", "assessor", "assessor", "auditor", "notary", "notary" } : new[] { "bailiff", "bailiff", "assessor", "assessor", "assessor", "auditor", "notary", "notary" }); }
            else if (k == 1) { w.Warn("strand", 2); w.Send("strand", tag, 1.8f, Easy ? new[] { "assessor", "bailiff" } : Hard ? new[] { "collector", "assessor", "assessor", "bailiff", "auditor", "auditor" } : new[] { "collector", "assessor", "assessor", "bailiff", "auditor" }); yield return Wait(5); w.Send("sea", tag, 3, Easy ? new[] { "summons" } : Hard ? new[] { "summons", "usher", "usher", "usher" } : new[] { "summons", "usher", "usher", "usher" }); }
            else { w.Warn("strand", 2); w.Send("strand", tag, 2, Easy ? new[] { "assessor", "assessor" } : Hard ? new[] { "collector", "collector", "assessor", "bailiff", "auditor", "auditor" } : new[] { "collector", "assessor", "collector", "bailiff", "bailiff", "auditor" }); yield return Wait(4); w.Send("sea", tag, 2.2f, Easy ? new[] { "usher", "notary", "notary" } : Hard ? new[] { "summons", "summons", "usher", "usher", "notary", "notary" } : new[] { "summons", "usher", "usher", "usher", "notary", "notary", "notary" }); }
        }

        // ---- 6. nine ----
        /// <summary>The guns stop. Engines idle, somebody switches a searchlight off, a few of them get out to look.</summary>
        void Silence()
        {
            foreach (var t in new[] { "last7", "last8", "last9" }) Waves.Here.Cancel(t); Waves.Here.QuietAll(); Battle.I.Pickups.SendHome(); Director.HushLines(); AudioDirector.Music(null, 1.2f); AudioDirector.SetIntensity(0); int n = 0; foreach (var u in new List<Unit>(Unit.All)) if (u.Team == Team.Authority) { if (u.Def.Move == MoveKind.Air) { u.Team = Team.Neutral; u.HoldFire = u.Untargetable = true; u.Brain.SetOrder(Order.Retreat(new Vector2(u.Position.x < 72 ? -6 : 150, 172))); } else { Turn(u); if (n++ < 6 && u.Def.Move != MoveKind.Static) { var p = People.Here.Add(u.Position + new Vector2(0, -1.7f), People.Crewman, 270); People.Here.Walk(p, null, u.Position + new Vector2(Random.Range(-1.5f, 1.5f), -3.2f)); } } }
        }
        static void Turn(Unit u) { u.Team = Team.Neutral; u.HoldFire = u.Untargetable = true; u.Tag = "turned"; if (u.Brain != null) u.Brain.SetOrder(new Order { Kind = OrderKind.Idle }); u.Frozen = true; }

        /// <summary>Where the water's edge is on the causeway right now, and where it will be.</summary>
        float EdgeY => Mathf.Lerp(58, 116, Mathf.InverseLerp(1.7f, 3.05f, _tide.Level));
        IEnumerator Dawn()
        {
            Bet(); Again(9); if (_open < 9) { for (int i = _open; i < 9; i++) Gate(i, true); _open = 9; } AudioDirector.Music(null, 1); AudioDirector.SetIntensity(0); Squad.InputEnabled = true; _tide.MarkLine(0); _tide.Minding = false; foreach (var r in Squad.Rigs) r.Invulnerable = true;
            // Nothing for a moment. Rain on hulls. Then the light, in three slow steps.
            Run(Light()); yield return Wait(4.5f); AudioDirector.Music("ending", 0.5f); yield return Wait(1.2f); Goal("meet", "Go down and meet it", () => new[] { new Vector2(Relief.At(StrandRoad, Mathf.InverseLerp(60, 120, EdgeY)).x, Mathf.Clamp(EdgeY + 0.5f, 62, 112)) }); _tide.Hurry(Mathf.Max(_tide.Level, 1.86f), 1).Rise(2.74f, 54);
            Run(Walkers()); Run(Constancy()); Run(Birds()); yield return Wait(2); Chatter("dispatch", "All units. That's the last of my orders. I've looked in the drawer.");
            // Wheels wet, wherever that happens. If they stay on the hill it comes to them.
            float wet = 0, limit = Time.time + 75; while (wet < 1.2f && Time.time < limit) { foreach (var r in Squad.Rigs) if (r == Squad.Active && World.Map.DepthAt(r.Position) > 0.03f && World.Map.DepthAt(r.Position) < 2) wet += Time.deltaTime; yield return null; }
            Complete("meet"); Park(); if (Director.RigsLost <= 1) Complete("whole"); if (_jory != null && (_jory.At - Lead).sqrMagnitude < 500) Run(Lean(() => _jory.At, 7, 7.6f)); yield return Wait(1.5f); Goal("home", "See the Constancy come in", () => _ship2 != null && !_passed ? new[] { _ship2.Position + new Vector2(0, 9) } : new Vector2[0]); Chatter("brakka", "Jory. You've gone quiet."); yield return Wait(5); Chatter("oda", "Let her."); _hushed = true; float stay = Time.time + 20; yield return Until(() => Time.time > stay && _passed || Time.time > stay + 45); Complete("home"); yield return Wait(4);
        }
        /// <summary>The others pull up either side of whoever is driving, and switch off. Nobody has to be anywhere.</summary>
        void Park() { int k = 0; foreach (var r in Squad.Rigs) if (r != Squad.Active && r.Brain != null) { var at = Lead + new Vector2(k == 0 ? -6 : k == 1 ? 6.5f : -11.5f, k == 2 ? 2.5f : 4); k++; r.Brain.SetOrder(Order.MoveTo(World.Nav.NearestWalkable(at, r.Def.Move, r.Def.Radius))); } }
        bool _hushed; Prop _ship2;
        IEnumerator Light()
        {
            var a = World.Ambience.Clone(); a.Rain = 0.35f; a.Lightning = 0; a.Wind = new Vector2(2.2f, -0.8f); a.GlobalLight = new Color(0.60f, 0.66f, 0.76f); a.LightIntensity = 0.8f; a.AmbientLoop = "amb_rain"; a.Fog = 0.14f; a.MusicId = null; World.FadeAmbience(a, 12); yield return Wait(12.2f);
            a = a.Clone(); a.Rain = 0; a.GlobalLight = new Color(0.92f, 0.76f, 0.68f); a.LightIntensity = 0.96f; a.Saturation = 2; a.Tint = new Color(1, 0.965f, 0.93f); a.Fog = 0.10f; a.HeadlightIntensity = 0.45f; a.AmbientLoop = "amb_water"; a.WaterShallow = new Color(0.52f, 0.56f, 0.57f); a.WaterDeep = new Color(0.22f, 0.32f, 0.39f); World.FadeAmbience(a, 20); yield return Wait(20.2f);
            a = a.Clone(); a.GlobalLight = new Color(1, 0.86f, 0.68f); a.LightIntensity = 1.28f; a.Saturation = 6; a.Bloom = 0.55f; a.Tint = new Color(1, 0.975f, 0.92f); a.Fog = 0.02f; a.HeadlightIntensity = 0; a.Wind = new Vector2(1.1f, -0.2f); a.WaterShallow = new Color(0.50f, 0.66f, 0.72f); a.WaterDeep = new Color(0.17f, 0.36f, 0.50f); World.FadeAmbience(a, 24);
        }
        /// <summary>Jory goes down to it on foot. Others stop where the road does.</summary>
        IEnumerator Walkers()
        {
            yield return Wait(3); var j = People.Here.Add(new Vector2(75, 112), People.Jory, 270); j.Speed = 2.4f; People.Here.Walk(j, null, new Vector2(75.5f, 108), new Vector2(76, 98), new Vector2(77.2f, 90), new Vector2(77.8f, 70)); _jory = j; Run(Ankles(j)); foreach (var c in new[] { new Vector3(66, 121, 4), new Vector3(79, 119.5f, 5), new Vector3(60, 124, 3) }) People.Here.Crowd(c, 1.9f, (int)c.z, 270); var i = People.Here.Add(new Vector2(72, 129.4f), 1, 270); People.Here.Walk(i, null, new Vector2(71.4f, 124), new Vector2(70.5f, 118)); yield return Wait(5); var o = People.Here.Add(new Vector2(73, 121), 2, 270); People.Here.Walk(o, null, new Vector2(73.4f, 112), new Vector2(73.2f, 104));
        }
        /// <summary>Up to the ankles and no further.</summary>
        IEnumerator Ankles(People.Person j) { while (World.Map.DepthAt(j.At) < 0.1f) yield return null; j.Way = null; j.Heading = 270; }
        People.Person _jory; bool _leaning;
        /// <summary>The picture leans toward something for a while. The wheel stays in the player's hands.</summary>
        IEnumerator Lean(System.Func<Vector2> to, float seconds, float size) { _leaning = true; for (float t = 0; t < seconds; t += Time.deltaTime) { float k = Mathf.SmoothStep(0, 1, Mathf.Min(t, seconds - t) / 1.6f); CameraRig.I.Focus = Lead + Vector2.ClampMagnitude((to() - Lead) * 0.62f, 4.5f) * k; CameraRig.I.FocusSize = Mathf.Lerp(CameraRig.I.BaseSize, size, k); yield return null; } CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; _leaning = false; }
        IEnumerator Birds() { yield return Wait(19); var g = World.Weather.GetComponentInChildren<GullFlock>(); for (int i = 0; i < 9 && g != null; i++) { g.Release(CameraRig.I.View, World.Ambience.Wind); yield return Wait(i < 3 ? 6 : 8); } }
        /// <summary>
        /// The Constancy comes over the drowned beach road with every lamp lit. The picture leans toward her and opens out, but the wheel stays in the player's hands.
        /// </summary>
        IEnumerator Constancy()
        {
            var ship = World.Tagged("constancy"); if (ship.Count == 0) { _passed = true; yield break; } var s = ship[0]; yield return Until(() => !Waves.Seen(s.Position, 20)); Vector2 at = new Vector2(12, 63.5f); s.MoveTo(at, false); yield return Wait(14); float late = Time.time + 45; yield return Until(() => _hushed || Time.time > late); _ship2 = s; Chatter("oda", "She's off the bottom. I can feel it through my boots.");
            float v = 0, t = 0, bow = 0; bool horn = false; s.Hp = 1e9f; while (at.x < 131)
            {
                float dt = Time.deltaTime; t += dt; v = Mathf.MoveTowards(v, 3, dt * 0.5f); at.x += v * dt; s.MoveTo(at + new Vector2(0, Mathf.Sin(t * 0.5f) * 0.12f), false); if (!horn && at.x > 38) { horn = true; AudioDirector.Play("horn", CameraRig.I.Center, 1, 0); Run(Again()); }
                if (Random.value < dt * 5) Fx.Play("spray", at + new Vector2(17 - Random.value * 3, -2.5f), 0, 1.3f); if (Random.value < dt * 5) Fx.Play("spray", at + new Vector2(-15.5f + Random.value * 2, -2.6f + Random.value * 1.2f), 180, 1.1f); if (Random.value < dt * 4) Fx.Play("smoke_pop", at + new Vector2(4, 8), 90, 0.5f, 1);
                var lead = Lead; float near = Mathf.InverseLerp(52, 26, Mathf.Abs(at.x - lead.x)) * Mathf.InverseLerp(46, 30, lead.y - at.y); if (_leaning) { yield return null; continue; } if (near > 0.02f) { var f = Vector2.Lerp(lead, new Vector2(Mathf.Lerp(lead.x, at.x, 0.4f), at.y + 5.5f), 0.82f * Mathf.SmoothStep(0, 1, near)); CameraRig.I.Focus = new Vector2(f.x, Mathf.Clamp(f.y, lead.y - 12.5f, lead.y + 12.5f)); CameraRig.I.FocusSize = Mathf.Lerp(CameraRig.I.BaseSize, 16.5f, Mathf.SmoothStep(0, 1, near)); } else if (CameraRig.I.Focus.HasValue) { CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; }
                if ((bow -= dt) <= 0) { bow = 0.3f; World.SplashProps(at + new Vector2(17.5f, -1.5f), 4.6f, 900, DamageKind.Ram, null); } if (at.x > 98) _passed = true; yield return null;
            }
            CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; _passed = true;
        }
        bool _passed; IEnumerator Again() { yield return Wait(3.4f); AudioDirector.Play("horn", CameraRig.I.Center, 0.8f, 0); }
    }
}
