using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Four waves from changing sides against three pump houses. Every side has its bell and a line of red lamps; between attacks
    /// there are a few kits for nine pads. Dusk, evening, lamps out, deep night, morning.
    /// </summary>
    public partial class M04Pilings : MissionScript
    {
        public override IEnumerator[] Stages() => new[] { Arrive(), NorthWave(), PondWave(), AirWave(), Everything(), Morning() };
        public override float StartHeading(int stage) => stage == 0 ? 95 : 60;

        // ---- the pump houses: a building with an unseen hull that the enemy can shoot at ----
        class Pump { public string Id, Name, Lost; public Prop House; public Unit Hull; public Vector2 Stand; public float Hurt, Cry; public bool Up => Hull != null && Hull.Alive; }
        readonly List<Pump> _pumps = new List<Pump>(); static float PumpHp => Balance.Level == Difficulty.Squall ? 900 : 1150;
        Pump Find(string id) => _pumps.Find(p => p.Id == id); int Standing { get { int n = 0; foreach (var p in _pumps) if (p.Up) n++; return n; } }
        Waves _w; Lamps _l; string _threat; bool _night, _lull; int _raised;

        // ---- what a checkpoint remembers; without it (a cold start at a stage) a fair guess is used ----
        [System.Serializable] class Held { public string Pads; public int Kits; public float[] Pumps; public bool Mast; } static readonly Held[] _held = new Held[6];
        public override string Pack(int stage) => JsonUtility.ToJson(_held[stage]); public override void Unpack(int stage, string notes) => _held[stage] = JsonUtility.FromJson<Held>(notes);
        static readonly string[] Guess = { "", "gate_gun,gate_buoy", "gate_gun,gate_buoy,pond_gun", "gate_gun,gate_buoy,pond_gun,pond_buoy,quay_gun", "gate_gun,gate_buoy,pond_gun,pond_buoy,quay_gun,pans_gun,pans_wall", "gate_gun,gate_buoy,pond_gun,pond_buoy,quay_gun,pans_gun,pans_wall" };
        void Remember(int next, string label)
        {
            var h = new Held { Pads = Plinth.Save(), Kits = Plinth.Kits, Pumps = new float[3], Mast = MastDown }; for (int i = 0; i < 3; i++) h.Pumps[i] = _pumps[i].Up ? _pumps[i].Hull.Hp01 : 0; _held[next] = h; Checkpoint(next, label);
        }
        bool MastDown => World.Tagged("spotter").Count == 0;

        public override void Prepare(int stage)
        {
            if (stage == 0) System.Array.Clear(_held, 0, _held.Length); var held = stage < _held.Length ? _held[stage] : null;
            _pumps.Add(MakePump("gate", "Gate pump", "That's the gate pump gone. Two left.", "gate")); _pumps.Add(MakePump("pond", "Pond pump", "They've got the pond pump.", "pond")); _pumps.Add(MakePump("pans", "Pans pump", "The pans pump's down.", "pans"));
            _w = Waves.Here; _w.AddSide("north", V(58.2f, 74.2f), V(51, 66), new[] { V(53.4f, 96), V(55.6f, 90.5f), V(57.6f, 85), V(59, 79.6f) }, V(49.4f, 99.6f), V(52.2f, 99.4f));
            _w.AddSide("pond", V(87, 52.8f), V(79, 46.5f), new[] { V(109, 52.6f), V(103.5f, 51.8f), V(98, 50.8f), V(92.6f, 49.6f) }, V(113, 50), V(113, 48.2f)); _w.AddSide("sky", V(41.6f, 29), V(38, 37), new[] { V(12, 8.4f), V(19.6f, 17.4f), V(28, 25.4f), V(34.6f, 28.6f) }, V(3, 4), V(11, 2), V(2, 14)); _w.AddSide("west", V(29.4f, 42), V(38, 38), new[] { V(5.5f, 50), V(12.5f, 51), V(19.5f, 51.6f), V(26, 51) }, V(2.6f, 47.6f), V(2.6f, 45.4f));
            Plinth.Place("gate_gun", PlinthKind.Gun, V(48.6f, 76.2f), 90); Plinth.Place("gate_wall", PlinthKind.Wall, V(54.2f, 79.4f), 90); Plinth.Place("gate_buoy", PlinthKind.Buoy, V(51, 62)); Plinth.Place("pond_gun", PlinthKind.Gun, V(86, 46), 0); Plinth.Place("quay_gun", PlinthKind.Gun, V(88, 61.6f), 0); Plinth.Place("pond_buoy", PlinthKind.Buoy, V(75.6f, 45.4f));
            Plinth.Place("pans_gun", PlinthKind.Gun, V(28, 44), 180); Plinth.Place("pans_wall", PlinthKind.Wall, V(22.4f, 47.6f), 180); Plinth.Place("pans_buoy", PlinthKind.Buoy, V(42.3f, 35.6f));
            Plinth.Load(held != null ? held.Pads : Guess[Mathf.Min(stage, 5)]); Plinth.Kits = held?.Kits ?? 0; Plinth.Raised += p => { _raised++; };
            HangLamps(); Chimneys(); if (stage > 0) { _l.Light(null, Square, 0); _night = true; World.FadeAmbience(Look(stage), 0); }
            if (held != null) for (int i = 0; i < 3; i++) if (held.Pumps[i] <= 0) Fell(_pumps[i], true); else _pumps[i].Hull.Hp = Mathf.Max(0.45f, held.Pumps[i]) * PumpHp;
            if (held != null ? held.Mast : stage > 3) foreach (var m in World.Tagged("spotter").ToArray()) Sites.Ruin(m);
            if (stage < 4 && !MastDown) { Group("mast", Order.Guard(Mast + V(5, -2), 9), Mast + V(5, -2), 3, "bailiff", "bailiff"); Enemy("tollgun", Mast + V(5.4f, 1.6f), 0, "mast"); }
            if (stage < 3) foreach (var m in World.Tagged("spotter")) m.OnDestroyed += _ => MastFell();
            Lay.Salvage(stage, V(41.5f, 16.5f), 25); Lay.Salvage(stage, V(14, 33.4f), 25); Lay.Salvage(stage, V(95, 64.5f), 20); Lay.Salvage(stage, V(66.5f, 70), 15); Lay.Salvage(stage, V(95, 27), 30);
            if (stage > 0) Goal("hold", "Hold the pump houses", Danger); Goal("all", "Keep all three pump houses", () => Marks(p => p.Up && p.Hull.Hp01 < 0.6f), 0, true); if (Standing < 3) FailGoal("all");
        }
        Pump MakePump(string id, string name, string lost, string zone)
        {
            var house = World.Tagged("pump_" + id)[0]; house.Hp = 1e6f; var p = new Pump { Id = id, Name = name, Lost = lost, House = house, Stand = World.Zone(zone).Center };
            var u = Unit.Spawn("marrow_leg", house.Position, 90, Team.Halyard, "pump"); if (u.Brain != null) { Object.Destroy(u.Brain); u.Brain = null; } u.Label = name; u.MaxHp = u.Hp = PumpHp; u.BodyRadius = 2.9f; u.OnDestroyed += (_, d) => Fell(p, false); p.Hull = u; return p;
        }
        void Fell(Pump p, bool quiet)
        {
            _l.Douse(p.Id, p.House.Position, quiet ? 0 : 18); if (quiet) { p.Hull.Despawn(); Sites.Ruin(p.House); return; }
            Vector2 at = p.House.Position; p.House.TakeDamage(new DamageInfo { Amount = 1e7f, Kind = DamageKind.Script, Point = at }); Fx.Play("explosion_boss", at, 0, 0.8f, 1); Fx.Play("water_burst", at, 0, 2.2f); Fx.Loop("steam", at + V(1.2f, 0), 1.6f, 40); Fx.Loop("fire_loop", at + V(-1.4f, 0.4f), 1.2f, 60); Fx.Shake(0.8f, at); AudioDirector.Play("explosion_boss", at); AudioDirector.Play("splash_large", at);
            FailGoal("all"); if (Standing == 0) { Lose("All three pump houses are gone."); return; } Chatter("nan", p.Lost);
            foreach (var u in Unit.All) if (u.Team == Team.Authority && u.Tag != "mast" && u.Brain != null && (u.Brain.Order.Point - p.Stand).sqrMagnitude < 400) u.Brain.SetOrder(Order.AttackMove(Near(u.Position).Stand));
        }
        Pump Near(Vector2 at) { Pump best = null; float bd = 1e9f; foreach (var p in _pumps) { float d = (p.House.Position - at).sqrMagnitude; if (p.Up && d < bd) { bd = d; best = p; } } return best ?? _pumps[0]; }
        /// <summary>The pump a side goes for: its own, or the nearest one still standing.</summary>
        Vector2 Aim(string pump) { var p = Find(pump); return p.Up ? p.Stand : Near(p.House.Position).Stand; }

        // ---- where you are needed: the pump with the enemy closest to it, otherwise the side whose bell rang ----
        IEnumerable<Vector2> Danger()
        {
            if (_lull) yield break; Pump worst = null; float bs = 0; foreach (var p in _pumps) { if (!p.Up) continue; float s = (p.Id == _threat ? 2.5f : 0) + (Time.time - p.Hull.LastHitAt < 4 ? 3 : 0); foreach (var u in Unit.All) if (u.Team == Team.Authority && u.Tag != "mast") { float d = (u.Position - p.House.Position).magnitude; if (d < 24) s += u.Def.Threat * (1.4f - d / 24); } if (s > bs) { bs = s; worst = p; } }
            if (worst == null && !_night) worst = Near(Squad.Active != null ? Squad.Active.Position : Square); if (worst != null) { yield return worst.Stand; yield break; }
            Vector2 me = Squad.Active != null ? Squad.Active.Position : Square; Unit last = Unit.Nearest(me, 200, u => u.Team == Team.Authority && u.Tag != "mast"); if (last != null) yield return last.Position;
        }
        IEnumerable<Vector2> Marks(System.Func<Pump, bool> f) { foreach (var p in _pumps) if (f(p)) yield return p.Stand; }

        float _mend; public override void Tick()
        {
            Waves.SaveSmoke(); if ((_mend -= Time.deltaTime) > 0) return; _mend = 0.5f;
            foreach (var p in _pumps)
            {
                if (!p.Up) continue; var u = p.Hull; if (u.Hp < p.Hurt - 1 && Time.time > p.Cry && u.Hp01 < 0.75f) { p.Cry = Time.time + 30; GameEvents.RaiseToast(p.Name + " under fire", ToastKind.Bad); if (Director.CurrentLine == null && u.Hp01 < 0.45f) Chatter("nan", "The " + p.Name.ToLowerInvariant() + " won't take much more of that."); } p.Hurt = u.Hp;
                // The town's own menders, when nobody is shooting.
                if (u.Hp < u.MaxHp && Time.time - u.LastHitAt > 8) { u.Heal(PumpHp * 0.008f); if (Random.value < 0.5f) Fx.Play("weld_spark", u.Position + new Vector2(Random.Range(-2, 2), -1.7f), 0, 1, Random.Range(0.4f, 2)); }
            }
        }
        void MastFell() { Complete("mast"); GameEvents.RaiseToast("Spotter mast down", ToastKind.Good); Battle.Ensure().Pickups.Drop(Mast + V(2, -1), 60); Chatter("brakka", "Mast's down. He's guessing now."); }

        // ---- the night, in six looks ----
        Ambience Look(int stage)
        {
            var a = Def.Ambience.Clone(); switch (stage)
            {
                case 0: a.GlobalLight = new Color(1, 0.72f, 0.5f); a.LightIntensity = 0.66f; a.HeadlightIntensity = 0.6f; break;
                case 1: a.GlobalLight = new Color(0.98f, 0.68f, 0.55f); a.LightIntensity = 0.62f; a.HeadlightIntensity = 0.7f; break;
                case 2: a.GlobalLight = new Color(0.76f, 0.68f, 0.82f); a.LightIntensity = 0.58f; a.HeadlightIntensity = 0.8f; a.Tint = new Color(0.97f, 0.93f, 0.95f); break;
                case 3: a.GlobalLight = new Color(0.5f, 0.62f, 0.95f); a.LightIntensity = 0.5f; a.HeadlightIntensity = 1; a.Tint = new Color(0.9f, 0.95f, 1); a.Vignette = 0.3f; break;
                case 4: a.GlobalLight = new Color(0.62f, 0.64f, 0.9f); a.LightIntensity = 0.54f; a.HeadlightIntensity = 0.9f; a.Tint = new Color(0.95f, 0.95f, 1); a.Vignette = 0.28f; a.Dust = 0.14f; break;
                default: a.GlobalLight = new Color(1, 0.86f, 0.74f); a.LightIntensity = 0.88f; a.HeadlightIntensity = 0.15f; a.Tint = new Color(1, 0.96f, 0.93f); a.Fog = 0.25f; a.Dust = 0; break;
            }
            return a;
        }
        void HangLamps()
        {
            _l = Lamps.Here; Vector2 c = Square; foreach (var p in World.AllProps) if (p.HasLamp) _l.Adopt(p, p.Position.x > 66 ? "pond" : p.Position.y > 61 ? "gate" : p.Position.x < 42 ? "pans" : "town");
            // Over the square, from the water tower and between the awnings.
            _l.String(V(44.4f, 50), V(53, 57.4f), 3.6f, 3.2f, "town").String(V(53, 57.4f), V(61.6f, 52.2f), 3.2f, 3.2f, "town", 0.9f, 1.3f, true).String(V(44.4f, 50), V(53.4f, 42.8f), 3.6f, 3.2f, "town").String(V(53.4f, 42.8f), V(61.6f, 47.4f), 3.2f, 3.2f, "town", 0.9f, 1.3f, true);
            _l.Glow(Square, 12, 0.75f, "town").Glow(V(64, 56), 9, 0.6f, "town").Glow(V(62, 38), 9, 0.6f, "town").Glow(V(52, 33), 8, 0.5f, "town").Glow(V(79, 61), 9, 0.6f, "pond").Glow(V(80, 47), 10, 0.7f, "pond").Glow(V(76, 34), 9, 0.6f, "pond").Glow(V(48, 67), 9, 0.6f, "gate").Glow(V(60, 68), 8, 0.5f, "gate").Glow(V(36, 36), 9, 0.6f, "pans").Glow(V(34, 52), 9, 0.55f, "pans").Glow(V(95, 45), 9, 0.35f, "pond");
            // Along the boards, both edges.
            Edge(Quay, 2.7f, "town"); Edge(NorthPier, 2.3f, "pond"); Edge(SouthPier, 2.3f, "pond"); foreach (var (a, b) in new[] { (V(73, 42.8f), V(88.7f, 42.8f)), (V(88.7f, 42.8f), V(88.7f, 54.7f)), (V(74, 54.7f), V(88.7f, 54.7f)), (V(84, 65.2f), V(91.2f, 65.2f)), (V(91.2f, 58), V(91.2f, 65)), (V(80, 29.2f), V(87.2f, 29.2f)), (V(87.2f, 29.2f), V(87.2f, 36)) }) Row(a, b, 2, "pond"); Row(V(41, 73.2f), V(52, 73.2f), 2.2f, "gate"); Row(V(41, 64.2f), V(46, 64.2f), 2, "gate"); Row(V(29.3f, 30.8f), V(41, 30.8f), 2.2f, "pans"); Row(V(29.3f, 32), V(29.3f, 40), 2, "pans");
            foreach (var h in World.Tagged("house")) { Vector2 p = h.Position; string g = p.x > 66 ? "pond" : p.y > 61 ? "gate" : p.x < 42 ? "pans" : "town"; _l.Bulb(p + V(-2.3f, -2.1f), 1.5f, g).Bulb(p + V(2.4f, -2.1f), 1.5f, g).Bulb(p + V(-1, -2.2f), 1.4f, g).Bulb(p + V(1.2f, -2.2f), 1.4f, g).Bulb(p + V(0.4f, 0), 6.2f, g, null, 0.8f); }
            foreach (var boat in World.Tagged("boat")) _l.Bulb(boat.Position + V(0.7f, 0.1f), 1, "pond", Lamps.Paraffin, 1.15f);
            // Net floats out on the pond, each with a candle in a jar.
            for (int i = 0; i < 26; i++) { float a = i * 2.4f; Vector2 p = V(95, 45) + new Vector2(Mathf.Cos(a) * 1.0f, Mathf.Sin(a) * 1.35f) * (2.2f * Mathf.Sqrt(i + 0.5f)); if (World.Map.DepthAt(p) > 0.1f) _l.Bulb(p, 0.25f, "pond", i % 4 == 0 ? Lamps.Tide : Lamps.Oil, 0.8f); }
            _l.String(V(48.6f, 71.4f), V(57.4f, 68), 3, 3.4f, "gate", 0.8f, 1.2f, true).String(V(33, 46), V(39.6f, 44.6f), 3, 3, "pans", 0.7f, 1.2f, true);
        }
        void Edge(Vector2[] line, float off, string g) { float len = Relief.Length(line); for (float d = 1; d < len; d += 2.3f) for (int s = -1; s <= 1; s += 2) { Vector2 p = Convoy.PointAt(line, d, out float h) + Proj.Dir(h + 90 * s) * off; if (World.Map.SurfaceAt(p) != Surface.Deck && World.PropAt(p, 0.4f) == null) _l.Bulb(p, 0.8f, g, null, 0.85f); } }
        void Row(Vector2 a, Vector2 b, float gap, string g) { int n = Mathf.RoundToInt((b - a).magnitude / gap); for (int i = 0; i <= n; i++) { var p = Vector2.Lerp(a, b, i / (float)n); if (World.PropAt(p, 0.3f) == null) _l.Bulb(p, 0.8f, g, null, 0.85f); } }

        // ---- the stages ----
        IEnumerator Arrive()
        {
            Welcome(); Goal("town", "Drive into Pilings", At("square")); Chatter("nan", "That's my town. Mind the boards, they're older than I am.");
            yield return Until(() => Squad.Active != null && Squad.Active.Position.y > 15); World.FadeAmbience(Look(0), 14); _l.Light(null, V(57, 12), 7.5f);
            yield return Wait(3.5f); Chatter("jory", "There must be three hundred lamps."); Chatter("nan", "Three hundred and twelve. We count them in the morning.");
            yield return Until(() => SquadIn("square") || Director.Elapsed > 60); Complete("town"); _night = true;
            // Let them finish: the clock must not run while the welcome is still being said, and each thing is explained as it happens.
            for (float t = 0; t < 9 && (Director.CurrentLine != null || Director.LinesWaiting > 0); t += Time.deltaTime) yield return null;
            yield return Build(2, 36, "north", "There's timber and two good kits in the shed. Park on a pad and we'll put one up.", "Every side has its bell. When one rings, look where the red lamps run."); Remember(1, "The north road");
        }

        /// <summary>The quiet between attacks: kits, the next bell, a clock on the objective. Ends early once every kit is up.</summary>
        IEnumerator Build(int kits, float seconds, string next, string line = null, string bell = null)
        {
            _lull = true; Plinth.Kits += kits; Plinth.Offer(true); int had = _raised, want = Plinth.Kits; var o = Goal("raise", want == 1 ? "Raise one more" : "Raise defences", Plinth.Markers, want); o.State = ObjectiveState.Active; o.Count = 0; if (line != null) Chatter("nan", line);
            if (next != null) { _threat = next == "north" ? "gate" : next == "pond" ? "pond" : "pans"; } bool rung = false;
            for (float t = seconds; t > 0; t -= Time.deltaTime)
            {
                o.SecondsLeft = t; if (_raised - had != o.Count && o.State == ObjectiveState.Active) Progress("raise", _raised - had);
                if (!rung && t < seconds - 7) { rung = true; if (next != null) _w.Warn(next, 2); if (bell != null) Chatter("nan", bell); } if (o.State == ObjectiveState.Done && t > 9) t = 9; yield return null;
            }
            Plinth.Offer(false); if (o.State == ObjectiveState.Active) { o.SecondsLeft = -1; Director.CompleteObjective("raise"); } _lull = false; if (Director.Find("hold") == null) Goal("hold", "Hold the pump houses", Danger);
        }
        /// <summary>The next lot waits for this one to be finished with, but not for ever: a fast defence is not left standing about.</summary>
        IEnumerator Lull(string tag, float least, float most) { if (Balance.Level == Difficulty.Squall) { least *= 0.75f; most *= 0.75f; } for (float t = 0; t < least || t < most && _w.Left(tag) > 0; t += Time.deltaTime) yield return null; }
        IEnumerator Until(string tag, float most, int leftover = 0) { float t = 0; while (_w.Left(tag) > leftover && t < most) { t += Time.deltaTime; yield return null; } }

        /// <summary>Choppy brings the extra ones once, Squall three times, Calm not at all.</summary>
        static string[] More(string[] all, params string[] extra) { var l = new List<string>(all); for (int i = 0; i < (Balance.Level == Difficulty.Calm ? 0 : Balance.Level == Difficulty.Squall ? 3 : 1); i++) l.AddRange(extra); return l.ToArray(); }
        IEnumerator NorthWave()
        {
            _threat = "gate"; Indoors(); World.FadeAmbience(Look(1), 10); _w.Warn("north", 3, "North road"); yield return Wait(2.5f); Chatter("brakka", "North road. Cars in front, tanks behind. That's the drill book.");
            _w.Send("north", "w1", 1.4f, i => Order.AttackMove(Aim("gate")), More(new[] { "bailiff", "bailiff", "assessor" }, "bailiff")); yield return Lull("w1", 9, 17); _w.Send("north", "w1", 2.2f, i => Order.AttackMove(Aim("gate")), More(new[] { "assessor", "bailiff", "bailiff", "assessor" }, "bailiff", "bailiff", "assessor"));
            // The first proof of what Brakka said: while everybody looks north, the other bell.
            if (Balance.Level != Difficulty.Calm) { yield return Wait(9); _w.Warn("west", 2); Chatter("jory", "That's a different bell! West side!"); _w.Send("west", "w1", 1.8f, i => Order.AttackMove(Aim("pans")), More(new[] { "bailiff", "bailiff" }, "bailiff", "assessor")); }
            yield return Until("w1", 110); _w.Quiet("north"); _w.Quiet("west"); yield return Wait(1.5f); Chatter("nan", "That's the polite one over with.");
            yield return Build(1, 25, "pond"); Remember(2, "Across the pond");
        }
        IEnumerator PondWave()
        {
            _threat = "pond"; World.FadeAmbience(Look(2), 12); _w.Warn("pond", 3, "Across the pond"); yield return Wait(2); Chatter("jory", "They float?"); Chatter("nan", "So do we, dear. Mostly.");
            _w.Send("pond", "w2", 1.3f, i => Order.AttackMove(i == 2 ? V(88, 60) : Aim("pond")), More(new[] { "usher", "usher", "usher" }, "usher")); yield return Lull("w2", 9, 19); _w.Send("pond", "w2", 1.3f, i => Order.AttackMove(i == 0 ? V(84, 33) : Aim("pond")), More(new[] { "usher", "usher", "notary", "notary", "notary" }, "usher", "usher", "summons")); if (Balance.Level != Difficulty.Calm) { yield return Wait(8); _w.Ring(_w.Find("north")); _w.Send("north", "w2", 1.6f, i => Order.AttackMove(Aim("gate")), More(new[] { "bailiff", "bailiff" }, "assessor", "assessor")); }
            yield return Until("w2", 110); _w.Quiet("pond"); yield return Wait(1.2f); if (!MastDown) { Chatter("brakka", "There's a mast on the west ridge. That's how he counts our lamps."); Goal("mast", "Take down the spotter mast", () => MastDown ? new Vector2[0] : new[] { Mast }, 0, true); Lay.Beckon("spotter"); } else Chatter("nan", "Is anyone hurt? Good. Is anyone hungry? Tough.");
            yield return Build(2, 30, "sky"); Remember(3, "Lamps out");
        }
        IEnumerator AirWave()
        {
            _threat = "pans"; _w.Warn("sky", 3, "From the air"); yield return Wait(1.5f); Chatter("nan", "Lamps out, everyone. Let him look for us."); yield return Wait(1.8f); _w.Quiet("sky"); _l.Douse(null, V(34, 30), 24); World.FadeAmbience(Look(3), 5); yield return Wait(3.5f);
            bool blind = MastDown; _w.Send("sky", "w3", 0.7f, i => Order.AttackMove(Aim("pans")), More(new[] { "notary", "notary", "notary", "notary" }, "notary", "notary")); yield return Wait(5); _w.Send("sky", "w3", 2, i => Order.AttackMove(Aim("pans")), More(new[] { "summons" }, "notary"));
            yield return Lull("w3", 8, 15); _w.Send("sky", "w3", 0.7f, i => Order.AttackMove(Aim(i % 2 == 0 ? "gate" : "pond")), More(new[] { "notary", "notary", "notary", "notary" }, "summons", "notary")); if (!blind) { yield return Wait(3); Chatter("jory", "Second gunship! It knows right where we are!"); _w.Send("sky", "w3", 1, i => Order.AttackMove(Aim("gate")), new[] { "summons" }); }
            yield return Until("w3", 110); FailGoal("mast"); yield return Wait(2.2f); Chatter("nan", "Lamps."); yield return Wait(1); _l.Light(null, Square, 11); foreach (var p in _pumps) if (!p.Up) _l.Douse(p.Id, p.House.Position, 0); World.FadeAmbience(Look(4), 8);
            yield return Wait(3); Chatter("oda", "Pilings, I can see you from the ridge again. Don't do that to me."); yield return Build(2, 30, "west"); Remember(4, "Everything he has");
        }
        IEnumerator Everything()
        {
            _threat = "gate"; yield return Say("stroud", "Warden, I have the greatest respect for your town. Please step out of it."); Chatter("nan", "No."); yield return Wait(1.5f);
            foreach (var s in new[] { "north", "pond", "west", "sky" }) { _w.Warn(s, 3); yield return Wait(0.45f); } GameEvents.RaiseToast("Every side", ToastKind.Bad); yield return Wait(2);
            _w.Send("north", "w4", 1.5f, i => Order.AttackMove(Aim("gate")), More(new[] { "bailiff", "bailiff", "assessor" }, "assessor", "bailiff", "assessor")); yield return Wait(9); _w.Send("pond", "w4", 1.4f, i => Order.AttackMove(Aim("pond")), More(new[] { "usher", "usher" }, "usher", "usher"));
            yield return Wait(13); Chatter("brakka", "Collector on the west road. Go round it, not at it."); _w.Send("west", "w4", 2, i => Order.AttackMove(Aim("pans")), More(new[] { "collector", "bailiff", "bailiff" }, "assessor", "assessor"));
            yield return Wait(15); yield return Stranger(); yield return Wait(3);
            _w.Send("sky", "w4", 0.8f, i => Order.AttackMove(Aim("pans")), More(new[] { "notary", "notary", "notary", "notary", "summons" }, "notary", "notary")); yield return Wait(9); Chatter("jory", "Another one, north road!"); _w.Send("north", "w4", 2.4f, i => Order.AttackMove(Aim("gate")), More(new[] { "collector", "assessor" }, "assessor", "bailiff"));
            yield return Wait(8); _threat = null; yield return Until("w4", 120, 1); _w.Withdraw("w4", "north"); _w.QuietAll(); yield return Wait(1); yield return Say("stroud", "That's enough. Bring them home. They've earned the night."); Remember(5, "Morning");
        }
        /// <summary>A voice nobody knows, through heavy static; every lamp in town flickers while it lasts.</summary>
        IEnumerator Stranger()
        {
            while (Director.CurrentLine != null) yield return null; for (int i = 0; i < 3; i++) { AudioDirector.PlayUi(i % 2 == 0 ? "radio_on" : "radio_off", 0.9f); yield return Wait(0.16f); }
            yield return Say("ilse", "My name is Quennell. I'm a hydrologist. They're blocking me, so listen. The sea is not gone."); for (int i = 0; i < 4; i++) { AudioDirector.PlayUi(i % 2 == 0 ? "radio_off" : "radio_on", 1 - i * 0.2f); yield return Wait(0.09f); } yield return Wait(1.2f); Chatter("jory", "Who was that?");
        }
        IEnumerator Morning()
        {
            Complete("hold"); if (Standing == 3) Complete("all"); else FailGoal("all"); AudioDirector.Music("pilings", 5); World.FadeAmbience(Look(5), 9); yield return Wait(2.5f); Outdoors(); Goal("count", "Meet Nan in the square", At("square"));
            float t = 0; while (!SquadIn("square") && t < 45) { t += Time.deltaTime; yield return null; } Complete("count"); Run(Ebbfall.Look.Toward(V(64, 49), 0.8f, 17, 7)); _l.Douse(null, Square, 6); yield return Wait(1.5f);
            int lamps = 312 - (3 - Standing) * 41 - Director.RigsLost; yield return Say("nan", lamps == 312 ? "Three hundred and twelve." : Number(lamps) + ". We'll hang the rest again."); yield return Wait(2.2f);
        }
        static readonly string[] Ones = { "", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen" }, Tens = { "", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety" };
        static string Number(int n) { int h = n / 100, r = n % 100; string s = h == 3 ? "Three hundred" : h == 2 ? "Two hundred" : "One hundred"; return r == 0 ? s : s + " and " + (r < 20 ? Ones[r] : Tens[r / 10] + (r % 10 > 0 ? "-" + Ones[r % 10] : "")); }
    }
}
