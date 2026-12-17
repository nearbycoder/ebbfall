using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Old Marrow. Down the steps, four crawlers, a race up the cut to Pilings, then the heart and the fall.</summary>
    public partial class M06OldMarrow : MissionScript
    {
        public override IEnumerator[] Stages() => new[] { Descent(), Crawlers(), Drag(), Heart() };
        public override float StartHeading(int stage) => stage == 0 ? 178 : 60;
        Unit _boss, _pump; MarrowBrain _m; int _houses; bool _ending, _named; readonly List<Topple> _down = new List<Topple>();
        static int _lostHouses; Vector2 Entry(string z) => World.Zone(z).Center;
        public override string Pack(int stage) => _lostHouses.ToString(); public override void Unpack(int stage, string notes) => _lostHouses = int.Parse(notes);

        public override void Prepare(int stage)
        {
            if (stage == 0) _lostHouses = 0; bool west = stage == 0 || stage == 3; Vector2 at = stage == 0 ? V(72, 38.6f) : stage == 1 ? V(56, 45) : stage == 2 ? V(62, 59) : V(62, 79);
            _boss = Enemy("old_marrow", at, west ? 180 : 0, "boss"); _m = (MarrowBrain)_boss.Brain; _boss.MaxHp = _boss.Hp = _boss.Def.MaxHp * (Balance.Level == Difficulty.Calm ? 1.8f : Balance.Level == Difficulty.Squall ? 2.5f : 2.4f); _m.LegBroken += LegGone; _m.BeltBroken += () => Chatter("jory", "Conveyor's gone! It's dragging its own dirt!"); _ = Dig.Here;
            if (stage > 0) Trench(stage == 1 ? V(81, 37) : V(81, 37), V(50, 39)); if (stage > 1) { Trench(V(50, 45), V(74, 47)); Trench(V(67, 48), V(67, 59)); } if (stage > 2) Trench(V(56.6f, 60), V(56.6f, 78));
            if (stage == 2) _m.Break(1, 3); if (stage == 3) { _m.OpenWhen = Beneath; _m.Break(0, 1, 2, 3); }
            if (_named = stage > 0) GameEvents.RaiseBossChanged("Old Marrow", "It has never been switched off");
            var house = World.Tagged("pump")[0]; house.Hp = 1e6f; _pump = Unit.Spawn("marrow_leg", house.Position, 90, Team.Halyard, "pump"); if (_pump.Brain != null) { Object.Destroy(_pump.Brain); _pump.Brain = null; } _pump.Label = "Pump house"; _pump.MaxHp = _pump.Hp = 1000; _pump.BodyRadius = 2.9f; _pump.OnDestroyed += (_, d) => PumpLost(house);
            foreach (var h in World.Tagged("house").ToArray()) { h.Hp = 260; h.OnDestroyed += _ => { if (_ending) return; _lostHouses++; FailGoal("town"); Chatter("nan", "That was somebody's kitchen."); }; } foreach (var g in World.Tagged("gantry")) { g.Hp = 330; var it = g; g.OnDestroyed += _ => Drop(it); }
            Goal("town", "Lose no building in Pilings", () => new Vector2[0], 0, true); if (_lostHouses > 0) FailGoal("town");
            if (stage == 0) Pickets(); if (stage < 3) Townsfolk(); var l = Lamps.Here; foreach (var p in World.Tagged("house")) l.Bulb(p.Position + V(1.6f, -2.2f), 2.2f, "town").Bulb(p.Position + V(-1.4f, -2.2f), 2.4f, "town"); l.String(V(47, 97.4f), V(55.4f, 97.8f), 3.4f, 3.6f, "town", 0.8f, 1.3f, true).String(V(68, 98), V(77, 98.4f), 3.6f, 3.4f, "town", 0.8f, 1.3f, true); l.Light("town", PumpHouse, 0);
            Sites.Here.Wires(new[] { V(33, 9.4f), V(68.5f, 8.4f), V(104, 20), V(114, 40) }, 5.6f, null, 0.5f);
            Lay.Salvage(stage, V(103, 12.4f), 35); Lay.Salvage(stage, V(30.2f, 38.4f), 30); Lay.Salvage(stage, V(11, 52), 30); Lay.Salvage(stage, V(47, 31), 25); Lay.Salvage(stage, V(94, 64), 30); Lay.Salvage(stage, V(112, 47.6f), 25);
        }
        /// <summary>With the machine near, the picture steps back far enough to hold it.</summary>
        public override void Tick()
        {
            Waves.SaveSmoke(); var cam = CameraRig.I; var a = Squad.Active; if (cam == null || a == null) return; bool near = _boss != null && _boss.Alive && (a.Position - _boss.Position).sqrMagnitude < 30 * 30; cam.BaseSize = Mathf.MoveTowards(cam.BaseSize, near ? _m.Haul != null ? 13.8f : 12.8f : 10.5f, Time.deltaTime * 0.9f);
            // Lean toward it, so the fight is with a machine and not with the edge of the screen. It stands under the bunting otherwise: up needs more than sideways.
            Vector2 to = near && !_ending ? _boss.Position + V(0, 1.5f) - a.Position : default; cam.Lean = Vector2.MoveTowards(cam.Lean, V(Mathf.Clamp(to.x * 0.42f, -8, 8), Mathf.Clamp(to.y * 0.5f, -5.6f, 7)), Time.deltaTime * 7); Glow();
        }
        // ---- its lamps: it has worked three shifts a day for forty-one years, and lights its own way ----
        UnityEngine.Rendering.Universal.Light2D _flood; readonly List<SpriteRenderer> _bulbs = new List<SpriteRenderer>(); float _lit;
        static readonly Vector3[] Bulbs = { new Vector3(0.5f, 5.1f, 1.5f), new Vector3(3.4f, 0.1f, 1), new Vector3(5.2f, 2.6f, 0.9f), new Vector3(-3.5f, 2.9f, 0.9f), new Vector3(-7.4f, 1.1f, 0.9f), new Vector3(-1.9f, 0.3f, 0.8f) };
        void Glow()
        {
            if (_boss == null || !_boss.Alive || _ending) { if (_flood != null) { _lit = Mathf.MoveTowards(_lit, 0, Time.deltaTime * 2.2f); Shine(_flood.transform.position, 1); if (_lit <= 0) { Object.Destroy(_flood.gameObject); foreach (var b in _bulbs) Object.Destroy(b.gameObject); _bulbs.Clear(); _flood = null; } } return; }
            if (_flood == null)
            {
                _flood = new GameObject("marrow lamps").AddComponent<UnityEngine.Rendering.Universal.Light2D>(); _flood.transform.SetParent(World.transform, false); _flood.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point; _flood.color = new Color(1, 0.84f, 0.62f); _flood.pointLightInnerRadius = 3.5f; _flood.pointLightOuterRadius = 12; _flood.falloffIntensity = 0.55f; _flood.shadowsEnabled = false;
                foreach (var b in Bulbs) { var r = Proc.Renderer("lamp", World.transform, Proc.Glow, Proc.Additive, Layers.Air, 20); r.transform.localScale = Vector3.one * b.z; _bulbs.Add(r); }
            }
            _lit = Mathf.MoveTowards(_lit, _m.Dazed ? Mathf.PerlinNoise(Time.time * 9, 3) * 0.7f : 1, Time.deltaTime * 5); Shine(_boss.Position, _m.West ? -1 : 1);
        }
        void Shine(Vector2 at, int side)
        {
            if (!_ending) _flood.transform.position = at + V(0, 0.6f); _flood.intensity = 1.15f * _lit; for (int i = 0; i < _bulbs.Count; i++) { if (!_ending) _bulbs[i].transform.position = at + V(Bulbs[i].x * side, Bulbs[i].y); _bulbs[i].color = new Color(1, 0.8f, 0.5f, 0.75f * _lit * (i == 0 ? 0.55f + 0.45f * Mathf.Sin(Time.time * 3.2f) : 1)); }
        }
        void Trench(Vector2 a, Vector2 z) { float l = (z - a).magnitude; for (float d = 0; d <= l; d += 1.2f) Dig.Here.Bite(Vector2.Lerp(a, z, d / l), 2.1f, 0.8f); }
        void Pickets()
        {
            Group("rim", Order.Guard(V(40, 15), 10), V(40, 15), 3, "bailiff", "bailiff"); Group("w1", Order.Guard(V(17, 42), 9), V(17, 42), 3, "notary", "notary", "notary"); Enemy("tollgun", V(13, 37.4f), 60, "w1"); Enemy("assessor", V(17.4f, 55), 250, "w2"); Group("w2", Order.Guard(V(22, 62), 9), V(22, 62), 2, "bailiff"); Group("w3", Order.Guard(V(39, 67), 10), V(40, 67.6f), 3, "bailiff", "bailiff"); Enemy("tollgun", V(33, 65.6f), 110, "w3");
            Enemy("tollgun", V(96.6f, 22.6f), 200, "e1"); Group("e1", Order.Guard(V(98, 28), 9), V(98, 28), 2, "bailiff"); Enemy("assessor", V(101, 36), 110, "e2"); Group("e2", Order.Guard(V(101, 38), 9), V(102, 40), 3, "bailiff"); Enemy("tollgun", V(92, 41), 130, "e3"); Group("e3", Order.Guard(V(92, 47), 9), V(91, 46), 3, "notary", "notary", "notary");
        }
        void Townsfolk()
        {
            var p = People.Here; foreach (var c in p.Crowd(V(51, 98.6f), 3, 7, 270)) c.Speed *= 1; p.Crowd(V(74, 99.4f), 2.6f, 6, 265); p.Crowd(V(62, 99.6f), 2.2f, 5, 270); p.Crowd(V(38, 97), 2, 4, 285);
        }

        // ---- 0: down the steps ----
        IEnumerator Descent()
        {
            _m.Working = true; _m.Gait = 0.62f; _boss.Brain.SetOrder(Order.FollowPath(new[] { V(46, 43), V(47, 49), V(79, 48), V(77, 41) }, true)); bool fresh = Director.Elapsed < 2; Goal("down", "Fight down into the cut", () => new[] { Entry("west"), Entry("east") });
            if (fresh) { Run(Look.DriveIn(Squad.Active, Relief.Line(V(72, 12.2f), V(62, 12.4f)), V(65, 39), 12.2f, 0.5f)); Run(Reveal()); Fx.Shake(0.5f, _boss.Position); yield return Wait(4.4f); } Chatter("jory", "That's it? That's one machine?"); Chatter("brakka", "Nine years I heard it through a wall. Never saw it stop."); yield return Wait(8);
            Chatter("oda", "Haul road goes down the west side. The east ramp's shorter, and they know it."); bool bones = false; while (!InPit()) { if (!bones && SquadIn("pump")) bones = true; yield return null; }
            Complete("down"); foreach (var tag in new[] { "rim", "w1", "w2", "e1", "e2" }) foreach (var u in Unit.All) if (u.Tag == tag && u.Brain != null && u.Def.Move != MoveKind.Static && (u.Position - Squad.Active.Position).sqrMagnitude > 400) u.Brain.SetOrder(Order.Guard(u.Position, 8)); Checkpoint(1, "The floor of the cut");
        }
        /// <summary>First the machine, filling the screen and paying no attention; then how small we are on the rim above it.</summary>
        IEnumerator Reveal() { var cam = CameraRig.I; for (float t = 0; t < 12 && !Squad.InputEnabled; t += Time.deltaTime) { float k = Mathf.SmoothStep(0, 1, (t - 2.8f) / 3); cam.Focus = Vector2.Lerp(V(_boss.Position.x - 7, 39), V(Squad.Active != null ? Squad.Active.Position.x : 64, 19), k); cam.FocusSize = Mathf.Lerp(12.2f, 14.5f, k); yield return null; } }
        bool InPit() { foreach (var r in Squad.Rigs) { float x = (r.Position.x - Pit.x) / Floor.x, y = (r.Position.y - Pit.y) / Floor.y; if (x * x + y * y < 0.82f) return true; } return false; }

        // ---- 1: crawlers ----
        IEnumerable<Vector2> LegMarks() { if (_m.Belt != null && _m.Belt.Alive) { yield return _m.Belt.Position; yield break; } foreach (var l in _m.Legs) if (l != null && l.Alive) yield return l.Position; }
        Vector2 Hunt()
        {
            var a = Squad.Active; if (a == null) return _boss.Position; Vector2 to = a.Position + V(_m.West ? 5.2f : -5.2f, 0); Vector2 d = to - Pit; float x = d.x / 19, y = d.y / 7.5f, r = Mathf.Sqrt(x * x + y * y); return r > 1 ? Pit + d / r : to;
        }
        IEnumerator Crawlers()
        {
            _m.Working = false; _m.Gait = 1; if (_boss.Brain.Target == null) _boss.Brain.Alert(Squad.Active.Position); Goal("legs", "Break Old Marrow's four crawlers", LegMarks, 4); Chatter("ilse", "It's noticed you. I don't think it's noticed anybody in forty-one years."); if (Squad.Active != null && (Squad.Active.Position.x - _boss.Position.x) * (_m.West ? -1 : 1) < 0) _m.Turn(); _m.Chase = Hunt;
            yield return Wait(3.2f); if (!_named) { _named = true; GameEvents.RaiseBossChanged("Old Marrow", "It has never been switched off"); } yield return Wait(0.8f); Chatter("brakka", "Legs first."); float brood = 13, guard = 24; int calls = 0; while (_m.LegsLeft > 2)
            {
                brood -= Time.deltaTime; guard -= Time.deltaTime; if (brood <= 0) { brood = 21 * Balance.Pace; if (Count("brood") < 4) _m.Hatch(Balance.Level == Difficulty.Calm ? 2 : 3); if (calls++ == 0) Chatter("jory", "It's got drones in its stomach!"); }
                if (guard <= 0) { guard = 34 * Balance.Pace; if (Count("relief") < 3) Relief1(); } yield return null;
            }
            Checkpoint(2, "Two crawlers down"); PatchUp();
        }
        static int Count(string tag) { int n = 0; foreach (var u in Unit.All) if (u.Tag == tag && u.Alive) n++; return n; }
        void Relief1() { bool east = Squad.Active == null || Squad.Active.Position.x < Pit.x; Vector2 at = east ? V(101, 35) : V(20, 60), to = east ? V(80, 49) : V(50, 59); if (Waves.Seen(at, 2)) return; for (int i = 0; i < 2; i++) { var u = Enemy(i == 1 && Balance.Level != Difficulty.Calm ? "assessor" : "bailiff", World.Nav.NearestWalkable(at + V(0, i * 3), MoveKind.Tracked, 1.4f), east ? 200 : 60, "relief"); u.Brain.SetOrder(Order.AttackMove(to)); } }
        void LegGone(int left)
        {
            Progress("legs", 4 - left); if (_ending) return; if (left > 0) _m.Hatch(Balance.Level == Difficulty.Calm ? 1 : 2); if (left == 3) Chatter("brakka", "One. It walks on four. It doesn't have to."); else if (left == 1) Chatter("oda", "One left. It's pulling itself along by the wheel.");
        }

        // ---- 2: the drag ----
        Vector2[] Climb() { float x = _m.West ? 5.4f : -5.4f; return new[] { V(62, 60), V(62, 72), V(62 + x * 0.5f, 84), V(62 + x, 94), V(62 + x, 101.6f) }; }
        IEnumerator Drag()
        {
            _m.Chase = null; _m.Working = false; _m.Gait = Balance.Level == Difficulty.Calm ? 1.3f : 1.5f; Goal("legs", "Break Old Marrow's four crawlers", LegMarks, 4); Progress("legs", 4 - _m.LegsLeft); Goal("pump", "Keep it from the pump house", Slow); AudioDirector.Play("horn", _boss.Position); Fx.Shake(0.4f, _boss.Position);
            Chatter("ilse", "It's lost interest in you. It's hungry. Pilings is right at the top of that ramp."); _m.Haul = Climb(); Run(Look.Toward(V(62, 84), 0.5f, 14, 5)); yield return Wait(3.4f); if (_m.LegsLeft > 0) { _m.OpenBelt(Balance.Level == Difficulty.Calm ? 600 : 850); foreach (var l in _m.Legs) if (l != null) l.DamageTakenMultiplier = Balance.Level == Difficulty.Calm ? 0.7f : 0.5f; _m.BeltBroken += () => { foreach (var l in _m.Legs) if (l != null) l.DamageTakenMultiplier = 1; }; } Chatter("jory", "The belt's open at the back! Shoot the belt!"); float brood = 14, home = 0, warn = 0; bool crane = false, near = false;
            while (_m.LegsLeft > 0)
            {
                float dt = Time.deltaTime; if ((brood -= dt) <= 0) { brood = 20 * Balance.Pace; if (Count("brood") < 4) _m.Hatch(Balance.Level == Difficulty.Squall ? 3 : 2); } float y = _boss.Position.y; if (!crane && y > 66) { crane = true; if (World.Tagged("gantry").Count > 0) Chatter("oda", "Those cranes over the cut aren't bolted to much. I'd wait until it's underneath."); } foreach (var g in World.Tagged("gantry")) g.Beckon(Mathf.Abs(y - g.Position.y) < 5.5f);     // a crane catches the light while the machine is level with it: now
                foreach (var t in _down) if (t != null && t.Down && Vector2.Distance(Vector2.Lerp(t.Foot, t.Tip, 0.6f), _boss.Position) < 6.4f) { _m.Daze(5); t.Clear(); _down.Remove(t); Chatter("jory", "It's eating the crane."); break; }
                if (!near && y > 88) { near = true; Chatter("nan", "It's at the top of the street."); foreach (var q in new List<People.Person>(People.Here.All)) { q.Speed = Random.Range(2.8f, 3.8f); q.Delay = Random.Range(0.05f, 1.2f); People.Here.Walk(q, x => People.Here.Remove(x), V(q.At.x + (q.At.x - 57) * 0.5f, 117)); } } if ((home -= dt) <= 0) { home = 0.5f; Vector2 w = _m.Wheel; float d = Vector2.Distance(w, PumpHouse); if (d < 5.2f) { _pump.TakeDamage(new DamageInfo { Amount = Balance.Level == Difficulty.Squall ? 23 : 14, Kind = DamageKind.Script, Source = _boss, Point = PumpHouse }); Fx.Play("debris_wood", PumpHouse, 90, 1.4f, 1); Fx.Play("sparks", PumpHouse, 90, 1.4f, 1); Fx.Shake(0.3f, PumpHouse); if ((warn -= 0.5f) <= 0) { warn = 9; GameEvents.RaiseToast("It is eating the pump house", ToastKind.Bad); } } } yield return null;
            }
            while (!_pump.Alive) yield return null; Complete("pump"); Checkpoint(3, "On its belly"); PatchUp(0.5f);
        }
        IEnumerable<Vector2> Slow() { foreach (var g in World.Tagged("gantry")) if (!g.Destroyed && Mathf.Abs(_boss.Position.y - g.Position.y) < 5.5f) yield return g.Position; }
        void Drop(Prop g)
        {
            bool east = g.Position.x < 62; _down.Add(Topple.Over(g, east ? -4 : 184, 1.25f, t =>
            {
                Vector2 mid = Vector2.Lerp(t.Foot, t.Tip, 0.62f); bool hit = !_ending && _boss != null && _boss.Alive && Mathf.Abs(_boss.Position.y - t.Foot.y) < 6.4f && Mathf.Abs(_boss.Position.x - 62) < 12; foreach (var u in new List<Unit>(Unit.All)) if (u.Alive && !u.IsAir && u != _boss && u.Parent != _boss) { float k = Mathf.Clamp01(Vector2.Dot(u.Position - t.Foot, t.Tip - t.Foot) / (t.Tip - t.Foot).sqrMagnitude); if (Vector2.Distance(u.Position, Vector2.Lerp(t.Foot, t.Tip, k)) < 1.7f) u.TakeDamage(new DamageInfo { Amount = 90, Kind = DamageKind.Ram, Point = u.Position, Direction = Vector2.down }); }
                if (!hit) { Chatter("oda", "Too soon. It'll still have to chew through it."); return; } _m.Daze(9); for (int i = 0; i < 5; i++) Fx.Play("explosion_medium", mid + Random.insideUnitCircle * 4, 0, 1.1f, 1.5f); foreach (var l in _m.Legs) if (l != null && l.Alive) l.TakeDamage(new DamageInfo { Amount = l.MaxHp * 0.42f, Kind = DamageKind.Script, Point = l.Position }); Chatter("jory", "Crane! On its head! Did everyone see that?"); _down.Remove(t); t.Clear();
            }));
        }
        void PumpLost(Prop house) { if (_ending) return; house.TakeDamage(new DamageInfo { Amount = 1e7f, Kind = DamageKind.Script, Point = house.Position }); Fx.Play("explosion_boss", house.Position, 0, 0.8f, 1); Fx.Shake(1, house.Position); Lose("The pump house is gone, and Pilings with it."); }

        // ---- 3: the heart ----
        Vector2 Boom => _boss.Position + V(_m.West ? -4.6f : 4.6f, -5.2f); bool _under;
        bool Beneath() { foreach (var r in Squad.Rigs) if ((r.Position - Boom).sqrMagnitude < 3.4f * 3.4f) return _under = true; return _under; }
        IEnumerator Heart()
        {
            _m.Chase = null; _m.OpenWhen = Beneath; _pump.Invulnerable = true; foreach (var g in World.Tagged("gantry")) g.Hp = 1e6f; GameEvents.RaiseBossChanged("Old Marrow", "On its belly, still digging"); Complete("legs"); Goal("boom", "Get under the boom, into the cut", () => new[] { Boom }); yield return Wait(0.8f); Chatter("ilse", "The heart's behind a shutter. It only opens on the digging side.");
            var ring = Mark(); float brood = 9; while (!_m.CoreOpen) { if ((brood -= Time.deltaTime) <= 0) { brood = 18 * Balance.Pace; if (Count("brood") < 3) _m.Hatch(2); } ring.transform.position = Boom; yield return null; }
            Object.Destroy(ring.gameObject); Complete("boom"); Goal("heart", "Stop its heart", () => new[] { _m.Core }); Chatter("brakka", "There. Put it out."); bool fell = false; _m.Falling += () => fell = true; brood = 12;
            while (!fell && _boss != null && _boss.Alive) { if ((brood -= Time.deltaTime) <= 0) { brood = 17 * Balance.Pace; if (Count("brood") < 4) _m.Hatch(Balance.Level == Difficulty.Squall ? 3 : 2); } yield return null; }
            _ending = true; Complete("heart"); if (_lostHouses == 0 && World.Tagged("house").Count > 0) Complete("town"); yield return Fall(); yield return Wait(3.4f); HandBack();
        }
        SpriteRenderer Mark() { var r = Proc.Renderer("boom mark", World.transform, Proc.Ring(0.045f, 18, 0.6f), Proc.Unlit, Layers.Decal, 870); r.transform.localScale = new Vector3(6.4f, 6.4f, 1); r.color = new Color(1, 0.72f, 0.28f, 0.75f); return r; }
    }
}
