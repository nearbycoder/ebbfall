using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Four hamlets, four haulers, one sea. Each stage has the same spine: get there, hold still while people climb aboard, then run with the water behind you.
    /// The sea only surges once the loading is done, so the race is always one the player started.
    /// </summary>
    public partial class M09HighGround : MissionScript
    {
        /// <summary>The sea when each stage opens.</summary>
        static readonly float[] LevelAt = { -2.3f, 0.3f, 1.15f, 1.72f, 2.02f };
        static readonly string[] Names = { "Underkeel", "Thole", "Cinder Quay", "Lastlight" }; static readonly int[] Souls = { 61, 58, 64, 57 }; static readonly string[] Berth = { "underkeel", "thole", "quay", "lastlight" };
        /// <summary>What has to survive a retry: which haulers are gone, and whether the thirty are aboard.</summary>
        static bool[] _keptGone = new bool[4]; static bool _keptRoof;
        public override string Pack(int stage) { string s = ""; foreach (var g in _keptGone) s += g ? '1' : '0'; return s + (_keptRoof ? '1' : '0'); } public override void Unpack(int stage, string notes) { for (int i = 0; i < 4; i++) _keptGone[i] = notes[i] == '1'; _keptRoof = notes[4] == '1'; }

        Tide _tide; Convoy _file; readonly Convoy.Truck[] _truck = new Convoy.Truck[4]; readonly bool[] _gone = new bool[4]; readonly List<Unit> _turned = new List<Unit>(); int _saved, _watch = -1; bool _roofDone, _roofOpen; Unit _carrier; Hook _hook;
        /// <summary>The sea is a little slower on Calm and a little quicker on Squall.</summary>
        static float Slow => Balance.Level == Difficulty.Calm ? 1.35f : Balance.Level == Difficulty.Squall ? 0.88f : 1;
        /// <summary>Where the driven rig is, or last was: for a second after the last one burns there is none, and the script is still running.</summary>
        Vector2 Lead => Squad.Active != null ? _lead = Squad.Active.Position : _lead; Vector2 _lead;
        static bool Hard => Balance.Level == Difficulty.Squall; static bool Easy => Balance.Level == Difficulty.Calm;

        public override float StartHeading(int stage) => stage == 0 ? 190 : stage == 1 ? 20 : stage == 2 ? 180 : stage == 3 ? 0 : 60;
        public override IEnumerator[] Stages() => new[] { Underkeel(), Thole(), CinderQuay(), Lastlight(), Ridge() };

        public override void Prepare(int stage)
        {
            if (stage == 0) { _keptGone = new bool[4]; _keptRoof = false; } System.Array.Copy(_keptGone, _gone, 4); _roofDone = _keptRoof;
            _tide = Tide.Here.Set(LevelAt[stage]).DrownLamps(); _tide.Minding = true; _tide.MarkLine(14); _tide.CutOff += u => { if (Director.CurrentLine == null && Random.value < 0.5f) Chatter("jory", Random.value < 0.5f ? "Yours is going round by the high side. It'll find us." : "Water's between us. They're taking the long way."); };
            Float("floater", 0.28f, new Vector2(0.12f, 0.3f)); Float("drift_barge", 0.7f, new Vector2(-0.12f, 0.22f)); Float("drift_tug", 0.75f, new Vector2(0.1f, -0.12f)); Float("drift_trawler", 0.8f, new Vector2(-0.22f, 0.3f)); Float("drift_bow", 0.95f, new Vector2(-0.05f, 0.42f));
            _file = Convoy.Spawn("hauler", World.Path("up"), 0, 6); _file.EscortRange = 0; _file.StopRange = 10; _file.Speed = 0.78f; _file.Armour = Easy ? 0.45f : Hard ? 1.15f : 0.95f; _file.Lost += OnLost;
            for (int i = 0; i < 4; i++) { if (_gone[i]) continue; if (i < stage) { Truck(i, World.Point("park" + i), 60); Send(i, "park" + i); } else if (i >= stage) Truck(i, World.Zone(Berth[i]).Center + new Vector2(i == 1 ? 1.5f : 0.5f, i == 0 ? 1.6f : 1.8f), i == 0 ? 100 : 90); }
            if (stage >= 4) { foreach (var p in World.Tagged("barrier").ToArray()) p.MoveTo(p.Position + new Vector2(p.Position.x < 62 ? -3.4f : 3.4f, 0.4f)); _lifted = true; }
            var pick = new (int, Vector2, int)[] { (0, new Vector2(46, 13.5f), 25), (0, new Vector2(97, 44.6f), 30), (0, new Vector2(11.5f, 45.5f), 25), (1, new Vector2(14, 83.5f), 25), (1, new Vector2(76.5f, 95.2f), 25), (1, new Vector2(109.5f, 72), 30), (2, new Vector2(110, 115), 25), (2, new Vector2(12, 131), 30), (3, new Vector2(109, 133.5f), 25), (4, new Vector2(108, 170), 25) }; foreach (var s in pick) Lay.Salvage(s.Item1, s.Item2, s.Item3);
            if (stage < 3) StrandThirty(); Darken(stage, 3);
        }
        /// <summary>The weather closes in as the mission climbs, until the ridge is a line of lamps.</summary>
        void Darken(int stage, float seconds)
        {
            float k = new[] { 0, 0.25f, 0.5f, 0.8f, 1 }[stage]; if (k <= 0) return; var a = Def.Ambience.Clone(); a.GlobalLight = Color.Lerp(a.GlobalLight, new Color(0.66f, 0.71f, 0.82f), k); a.LightIntensity = Mathf.Lerp(a.LightIntensity, 0.82f, k); a.Rain = Mathf.Lerp(a.Rain, 0.85f, k); a.Lightning = Mathf.Lerp(a.Lightning, 0.5f, k); a.HeadlightIntensity = Mathf.Lerp(a.HeadlightIntensity, 1, k); a.Wind = Vector2.Lerp(a.Wind, new Vector2(6, -2.4f), k); World.FadeAmbience(a, seconds);
        }
        void Float(string tag, float draft, Vector2 pull) { foreach (var p in World.Tagged(tag)) _tide.Float(p, draft, pull * Random.Range(0.7f, 1.2f)); }
        void Truck(int i, Vector2 at, float heading) { var d = UnitCatalog.Get("hauler"); var u = Unit.Spawn("hauler", World.Nav.NearestWalkable(at, d.Move, d.Radius), heading, Team.Halyard, "convoy"); _truck[i] = _file.Add(u, Names[i]); u.Brain.SetOrder(new Order { Kind = OrderKind.Idle }); u.Frozen = true; Safe(u, true); }
        /// <summary>Parked or gone on ahead: nobody shoots at it.</summary>
        static void Safe(Unit u, bool on) { u.Invulnerable = on; u.Untargetable = on; }
        /// <summary>Set one hauler rolling: along a path, or to a point when there is no such path.</summary>
        void Send(int i, string way) { var t = _truck[i]; if (t == null || !t.Alive) return; t.Unit.Frozen = false; if (World.Map.Paths.TryGetValue(way, out var p)) t.Unit.Brain.SetOrder(Order.FollowPath(p)); else t.Unit.Brain.SetOrder(Order.MoveTo(World.Point(way))); }
        /// <summary>See one hauler all the way to its place on the shelf: send it on again whenever it has stopped short behind a wreck.</summary>
        IEnumerator Settle(int i) { var t = _truck[i]; while (t != null && t.Alive && !_rolling && (t.Unit.Position - P("park" + i)).sqrMagnitude > 16) { yield return Wait(3); if (t.Alive && !_rolling && t.Unit.Velocity.sqrMagnitude < 0.6f) Send(i, "park" + i); } }
        /// <summary>Nobody drowns for having been held up: a hauler can be hurt again once it is up on the shelf with the others.</summary>
        IEnumerator Bare(Convoy.Truck t) { while (t.Alive && t.Unit.Position.y < 114) yield return null; if (t.Alive) Safe(t.Unit, false); }
        bool _rolling;
        int Gone { get { int n = 0; foreach (var g in _gone) if (g) n++; return n; } }
        void OnLost(Convoy.Truck t)
        {
            for (int i = 0; i < 4; i++) if (_truck[i] == t) _gone[i] = true; if (Director.Over) return;
            if (Gone >= 2) { Lose("Two haulers gone. Too many people on foot, and the water walks faster."); return; } Chatter("oda", t.Name + "'s hauler is done. They're out, they're walking. We can't lose another.");
        }
        public override void Tick()
        {
            var o = Director.Find("hamlets"); if (o != null && o.State == ObjectiveState.Active) { float left = _watch >= 0 ? _tide.SecondsDry(World.Zone(Berth[_watch]).Center) : -1; o.SecondsLeft = left > 0 && left < 200 ? left : -1; }
            if (_roofOpen) TickRoof();
        }

        // ---- the parts every hamlet shares ----
        /// <summary>One flag for all four hamlets. Its words always say what to do right now.</summary>
        void Job(string now) => Goal("hamlets", now, HamletMarks, 4); void Goals(int done) { Job("Reach " + Names[done] + " before the water"); if (done > 0) Progress("hamlets", done); }
        IEnumerable<Vector2> HamletMarks()
        {
            if (_hook != null && !_hook.Done) yield return _hook.Position; else if (_run >= 0 && _truck[_run] != null && _truck[_run].Alive) { var t = _truck[_run]; yield return t.Unit.Brain.Order.Path != null ? Convoy.PointAt(t.Unit.Brain.Order.Path, t.Brain.Progress + 17, out _) : t.Unit.Position; } else if (_watch >= 0) yield return World.Zone(Berth[_watch]).Center;
        } int _run = -1;
        Vector2[] Doors(string tag) { var l = new List<Vector2>(); foreach (var p in World.Tagged(tag)) l.Add(p.Position + new Vector2(0, -2.1f)); return l.ToArray(); }
        /// <summary>Stand by the hauler until everyone is on it. False when the sea or the Authority got there first.</summary>
        IEnumerator Load(int i, string houses, float seconds, System.Action started)
        {
            var t = _truck[i]; if (t == null || !t.Alive) yield break; Job("Hold beside the hauler while they board"); _hook = Hook.At(t.Unit.Position + new Vector2(0, -0.6f), 4.6f, seconds); _hook.Slip = 0; _hook.OnStart = u => { People.Here.Board(() => t.Unit.Position, Doors(houses), 16, seconds); t.Unit.Untargetable = false; Run(Drain(t.Unit)); started?.Invoke(); };
            while (!_hook.Done && t.Alive) yield return null; if (!t.Alive) { if (_hook != null) Object.Destroy(_hook.gameObject); _hook = null; yield break; } _hook = null; AudioDirector.Play("horn", t.Unit.Position);
        }
        /// <summary>Follow a loaded hauler to the end of its road.</summary>
        IEnumerator Haul(int i, string way, float upTo)
        {
            _watch = -1; _run = i; Job("Escort the hauler up the " + (i == 0 ? "wadi" : "pilgrim road")); Send(i, way); var t = _truck[i]; float len = Convoy.Length(World.Path(way)) * upTo; while (t.Alive && !t.Arrived && t.Brain.Progress < len) yield return null; _run = -1; if (t.Alive) { Safe(t.Unit, true); Progress("hamlets", i + 1); }
        }
        void Save(int next, string label) { System.Array.Copy(_gone, _keptGone, 4); _keptRoof = _roofDone; Checkpoint(next, label); Darken(next, 25); }
        /// <summary>
        /// The sea can close the only road to a hamlet while its hauler waits there unhurt for somebody to stand by it. A squad left on the wrong side, with nothing that floats or
        /// flies, could then neither win nor lose. After ten seconds or so of that it is the end; with such a rig left, the words say to send that one. The clock on Underkeel means what it says in the same way.
        /// </summary>
        IEnumerator Cutoff(int i)
        {
            Vector2 to = World.Zone(Berth[i]).Center; float yard = World.Map.HeightAt(to) + MapData.WadeDepth + 0.12f; bool told = false; int shut = 0; var t = _truck[i];
            while (_watch == i && t != null && t.Alive && t.Unit.Untargetable)
            {
                bool any = false, can = false, over = _tide.Level > yard; bool[] near = over ? null : Dryshod(to); foreach (var u in Squad.Rigs) if (u.Alive && !u.Sinking) { any = true; can |= u.IsAir || u.Def.Move == MoveKind.Hover; if (near != null && near[(int)u.Position.y * World.Map.W + (int)u.Position.x]) shut = -1; }
                if (!any) shut = -1; shut++; if (shut > (over ? 0 : 3))
                {
                    if (!can) { Lose(i == 0 ? "Underkeel went under waiting. Sixty-one people, one hauler, and nobody beside it." : "The water got between the squad and " + Names[i] + ". Nobody left who can cross it."); yield break; }
                    if (!told && _hook == null) { told = true; Job("Send a rig that floats or flies"); Chatter("oda", "The road's gone. Send something that floats, or something that flies. They're on the roofs."); }
                }
                yield return Wait(3);
            }
        }
        /// <summary>
        /// Every cell somebody on tracks could still come to p from. Only cliffs and water that drowns an engine count, not scenery, and a ford up to two cells wide can be rushed:
        /// when in doubt there is a way.
        /// </summary>
        bool[] Dryshod(Vector2 p)
        {
            var m = World.Map; int w = m.W, h = m.H; var dry = new bool[w * h]; for (int i = 0; i < dry.Length; i++) dry[i] = m.DepthAt(new Vector2(i % w + 0.5f, i / w + 0.5f)) <= MapData.WadeDepth + 0.12f;
            bool Beside(int x, int y) => x > 0 && dry[y * w + x - 1] || x < w - 1 && dry[y * w + x + 1] || y > 0 && dry[y * w + x - w] || y < h - 1 && dry[y * w + x + w];
            var seen = new bool[w * h]; var q = new Queue<int>(); int c = (int)p.y * w + (int)p.x; seen[c] = true; q.Enqueue(c);
            void Step(int x, int y) { if (x < 0 || y < 0 || x >= w || y >= h) return; int n = y * w + x; if (seen[n] || !dry[n] && !Beside(x, y) || m.CellSlope(x, y) > MapData.CliffSlope * 1.1f) return; seen[n] = true; q.Enqueue(n); }
            while (q.Count > 0) { c = q.Dequeue(); int x = c % w, y = c / w; Step(x + 1, y); Step(x - 1, y); Step(x, y + 1); Step(x, y - 1); } return seen;
        }
        /// <summary>A hauler reached over deep water keeps its feet until the sea has drawn off it again.</summary>
        IEnumerator Drain(Unit u) { while (u != null && u.Alive && World.Map.DepthAt(u.Position) > MapData.WadeDepth) yield return null; if (u != null && u.Alive) u.Invulnerable = false; }
        bool Near(string zone, float r) => Squad.Active != null && (Lead - World.Zone(zone).Center).sqrMagnitude < r * r;

        // ---- 1. Underkeel, in the lee of a broken freighter ----
        IEnumerator Underkeel()
        {
            _watch = 0; Goals(0); _tide.Rise(-1.62f, 32 * Slow).Rise(-1.22f, 40 * Slow).Rise(-0.2f, 120 * Slow); Run(Cutoff(0));
            var looters = Group("shore", Order.Guard(new Vector2(74, 25), 12), new Vector2(72, 26), 3.4f, Hard ? new[] { "assessor", "assessor", "bailiff", "bailiff", "bailiff", "auditor", "notary", "notary", "notary" } : Easy ? new[] { "bailiff", "bailiff", "notary", "notary" } : new[] { "assessor", "assessor", "bailiff", "bailiff", "bailiff", "notary", "notary", "notary" });
            yield return Wait(1.2f); Chatter("ilse", "First gate has been open two hours. It's past the old harbour line."); Chatter("dispatch", "Good morning. This flood has not been scheduled. Please remain where you are.");
            yield return Until(() => Near("underkeel", 46) || Unit.CountTag("shore") == 0); Chatter("jory", "That isn't a mirage, then. On the left. That's... that's it.");
            yield return Until(() => Near("underkeel", 22)); if (!_gone[0]) Cue("oda", "Underkeel. Sixty-one people, one hauler. Stand beside it till they're on.");
            yield return Load(0, "low_house", 18, () =>
            {
                _tide.Hurry(-1.12f, 16 * Slow).Rise(-0.8f, 40 * Slow); foreach (var u in Group("basin", Order.AttackMove(P("underkeel_yard")), new Vector2(26, 52), 2.5f, Hard ? new[] { "bailiff", "bailiff", "assessor", "bailiff", "assessor", "auditor" } : Easy ? new[] { "bailiff", "bailiff", "assessor" } : new[] { "bailiff", "bailiff", "assessor", "bailiff", "assessor", "auditor" })) u.Brain.SetOrder(u.Def.Id == "assessor" ? Order.AttackMove(P("underkeel_yard")) : Order.Attack(_truck[0].Unit));
                Chatter("brakka", "Company from the wadi. They want the truck, not the people.");
            });
            if (!_gone[0])
            {
                Group("wadi", Order.Guard(new Vector2(33, 63), 9), new Vector2(33, 64), 2.4f, Easy ? new[] { "bailiff", "bailiff" } : Hard ? new[] { "collector", "assessor", "bailiff", "bailiff", "auditor" } : new[] { "collector", "assessor", "bailiff", "bailiff" });
                _tide.Hurry(Mathf.Max(_tide.Level, -1.02f), 4).Rise(-0.62f, 9 * Slow).Rise(0.22f, 42 * Slow); _tide.When(-0.35f, () => Chatter("jory", "The yard's gone. It's coming up the road behind us. Go, go.")); Chatter("oda", "Sixty-one. Up the wadi, and don't let it stop.");
                yield return Haul(0, "up", 0.53f);
            }
            Save(1, "Underkeel is out"); if (!_gone[0]) { Send(0, "park0"); Run(Settle(0)); }
            yield return Wait(0.8f); Chatter("jory", "That was a road ten minutes ago. Somebody's wheelbarrow just went past."); Chatter("oda", "Thole next. Over the dyke, while there is a dyke.");
        }

        // ---- 2. Thole, at the far end of a dyke with a lake filling on both sides ----
        IEnumerator Thole()
        {
            Goals(1); _watch = 1; Run(Cutoff(1)); _tide.Hurry(0.5f, 40 * Slow).Rise(0.78f, 60 * Slow).Rise(1.0f, 60 * Slow); _tide.When(0.95f, () => { if (_watch == 1) Chatter("ilse", "The dyke is at thirty centimetres. Don't plan on going back that way."); });
            Group("dyke", Order.Guard(new Vector2(84, 82), 11), new Vector2(82, 82), 3, Hard ? new[] { "collector", "assessor", "bailiff", "bailiff", "auditor" } : Easy ? new[] { "bailiff", "bailiff" } : new[] { "collector", "bailiff", "bailiff", "assessor", "auditor" });
            yield return Until(() => Near("thole", 15)); yield return School();
            yield return Load(1, "thole_house", 15, () =>
            {
                Run(Skiffs()); Chatter("brakka", "Skiffs on the lake. The water is a road for them.");
            });
            if (!_gone[1])
            {
                AudioDirector.Play("bell", _truck[1].Unit.Position); _tide.Hurry(1.0f, 12 * Slow).Rise(1.34f, 40 * Slow); Group("pilgrim", Order.Guard(new Vector2(94, 106), 9), new Vector2(93, 107), 2.4f, Easy ? new[] { "bailiff", "bailiff" } : Hard ? new[] { "collector", "assessor", "bailiff", "bailiff", "auditor" } : new[] { "assessor", "assessor", "bailiff", "auditor" });
                Chatter("oda", "Fifty-eight, and a bell. The pilgrim road, north. It climbs."); yield return Haul(1, "pilgrim", 0.97f);
            }
            Save(2, "Thole is out"); if (!_gone[1]) { Send(1, "park1"); Run(Settle(1)); } yield return Wait(0.6f);
        }
        /// <summary>Eleven children and a teacher on the far knoll. They ride back on whatever came for them.</summary>
        IEnumerator School()
        {
            Job("Fetch the school off the far knoll"); Chatter("oda", "Fifty-eight at Thole. Eleven are still at the school, on the far knoll. They'll want to bring the bell."); var at = P("school"); var kids = People.Here.Crowd(at + new Vector2(0, 1.2f), 1.6f, 7, 250, 0.7f); foreach (var k in kids) k.Look = 5; kids.Add(People.Here.Add(at + new Vector2(1.6f, 1.6f), 2, 250));
            Unit by = null; _hook = Hook.At(at, 4.2f, 6.5f, u => by = u); _hook.Slip = 0; while (!_hook.Done) { if (_tide.Level > World.Map.HeightAt(at) + 0.4f) { Object.Destroy(_hook.gameObject); break; } yield return null; } _hook = null; foreach (var k in kids) if (by != null) { var c = by; k.To = () => c != null ? c.Position : k.At; k.Speed = 2.2f; } else People.Here.Remove(k);
            if (by != null) { AudioDirector.Play("bell", at); Chatter("jory", "They're singing. Eleven of them, on the back of a gun platform, singing."); }
        }
        IEnumerator Skiffs()
        {
            for (int i = 0; i < (Hard ? 5 : Easy ? 2 : 4); i++) { var u = Enemy("usher", World.Nav.NearestWalkable(new Vector2(62 - i * 4, 97), MoveKind.Hover, 1.2f), 330, "skiff"); u.Brain.SetOrder(Order.AttackMove(P("thole_yard"))); yield return Wait(2.2f); }
            if (Easy) yield break; yield return Wait(3); Group("north", Order.AttackMove(P("thole_yard")), new Vector2(96, 100), 2, Hard ? new[] { "assessor", "bailiff", "bailiff", "assessor", "auditor" } : new[] { "bailiff", "bailiff", "assessor", "assessor", "auditor" });
        }

        // ---- 3. Cinder Quay, and thirty people on a roof who are not on anyone's list ----
        IEnumerator CinderQuay()
        {
            Goals(2); _watch = 2; Run(Cutoff(2)); _tide.Hurry(1.22f, 24 * Slow).Rise(1.64f, 105 * Slow).Rise(1.72f, 40); _run = -1;
            yield return Wait(1.0f); if (!_roofDone) OpenRoof(); yield return Wait(6); Chatter("oda", "Cinder Quay is waiting too. Sixty-four. I won't tell you which first.");
            Group("shelf", Order.Guard(new Vector2(50, 122), 10), new Vector2(49, 122), 3, Hard ? new[] { "collector", "assessor", "auditor", "bailiff", "bailiff" } : Easy ? new[] { "assessor", "bailiff" } : new[] { "assessor", "assessor", "auditor", "bailiff", "bailiff" });
            yield return Until(() => Near("quay", 13)); yield return Load(2, "quay_house", 20, () => Run(Commandeer()));
            if (!_gone[2]) { Chatter("oda", "Sixty-four. Send it along to the others."); _watch = -1; Progress("hamlets", 3); Safe(_truck[2].Unit, true); Send(2, "park2"); Run(Settle(2)); }
            Goal("hamlets", "Hold Cinder Quay", At("quay"), 4); float fought = Time.time + 50; yield return Until(() => Unit.CountTag("claim") <= 1 || Time.time > fought); if (_roofOpen) { Goal("hamlets", "Fetch the thirty, or drive on to Lastlight", At("lastlight"), 4); float until = Time.time + 45; yield return Until(() => !_roofOpen || Time.time > until || Lead.x > 58 && Lead.y > 112); }
            Save(3, "Cinder Quay is out");
        }
        IEnumerator Commandeer()
        {
            yield return Wait(2); Chatter("dispatch", "Vehicles in the basin now belong to the evacuation. The evacuation is ours. I'm... reading this as it's written.");
            foreach (var u in Group("claim", Order.AttackMove(P("quay_yard")), new Vector2(58, 127), 3, Hard ? new[] { "assessor", "assessor", "bailiff", "bailiff", "auditor", "collector" } : Easy ? new[] { "bailiff", "bailiff" } : new[] { "assessor", "assessor", "bailiff", "bailiff", "auditor", "collector" })) u.Brain.SetOrder(u.Def.Id == "bailiff" ? Order.Attack(_truck[2].Unit) : Order.AttackMove(P("quay_yard"))); if (Easy) yield break;
            yield return Wait(8); Group("claim", Order.AttackMove(P("quay_yard")), new Vector2(8, 118), 2, Hard ? new[] { "summons", "notary", "notary", "notary", "notary" } : new[] { "summons", "notary", "notary", "notary", "notary" });
        }

        // ---- the roof ----
        readonly List<People.Person> _thirty = new List<People.Person>(); const float RoofAwash = 1.64f;
        Prop Post => World.Tagged("post").Count > 0 ? World.Tagged("post")[0] : null;
        void StrandThirty()
        {
            if (_roofDone || Post == null) return; var at = Post.Position; for (int i = 0; i < 14; i++) { var p = People.Here.Add(at + new Vector2(-2.5f + (i % 7) * 0.82f + Random.Range(-0.3f, 0.3f), (i < 7 ? -0.95f : 0.15f) + Random.Range(-0.3f, 0.3f)), People.Crewman, 270 + Random.Range(-75, 75), i % 3 == 0); p.Height = 2.15f; _thirty.Add(p); }
        }
        void OpenRoof()
        {
            _roofOpen = true; Goal("roof", "Fetch the thirty off the Authority roof", RoofMarks, 0, true); Chatter("dispatch", "This is... I don't have a form for this. There are thirty of us on the roof.");
            Chatter("dispatch", "South of the quay. The floodlight still works. We'd be very grateful."); var h = _roofHook = Hook.At(Post.Position + new Vector2(0, -4.2f), 5, 6); h.Slip = 0.1f; h.OnDone = u => { _carrier = u; foreach (var p in _thirty) { p.Height = 0; p.At = Post.Position + new Vector2(Random.Range(-2.6f, 2.6f), -2.4f); p.To = () => u != null ? u.Position : p.At; p.Speed = 2.4f; } _thirty.Clear(); Chatter("dispatch", "My name is Perrin. I thought you should have it."); Chatter("jory", "Thirty people on one rig. Drive like it's soup."); };
        }
        Hook _roofHook;
        /// <summary>Where the thirty get down: the yard, or up the road where the haulers stand once the yard is under water.</summary>
        Vector2 Drop => World.Map.HeightAt(P("quay_yard")) > _tide.Level + 0.1f ? P("quay_yard") : P("park2");
        IEnumerable<Vector2> RoofMarks() { if (_carrier != null) yield return Drop; else if (_roofHook != null) yield return _roofHook.Position; }
        void TickRoof()
        {
            var o = Director.Find("roof"); if (o == null || o.State != ObjectiveState.Active) { _roofOpen = false; return; }
            if (_carrier != null)
            {
                o.SecondsLeft = -1; if (!_carrier.Alive) { FailGoal("roof"); _roofOpen = false; Chatter("dispatch", "We're in the water. It's all right. The quay's close. We can swim, most of us."); return; }
                if (_carrier.Position.y > 113 && World.Map.HeightAt(_carrier.Position) > 1.6f || (_carrier.Position - Drop).sqrMagnitude < 90) { Complete("roof"); _roofOpen = false; _roofDone = true; _keptRoof = true; var at = _carrier.Position; foreach (var p in People.Here.Crowd(at, 2.4f, 14, 90)) { p.Look = People.Crewman; People.Here.Walk(p, null, p.At + (P("quay_yard") + new Vector2(-4, 4) - at).normalized * 5); } Chatter("oda", "That makes thirty I hadn't counted. Give them blankets."); Chatter("brakka", "Authority blankets. They'll feel at home."); }
                return;
            }
            o.SecondsLeft = Mathf.Min(999, _tide.SecondsUntil(RoofAwash)); if (_tide.Level < RoofAwash) return; FailGoal("roof"); _roofOpen = false; if (_roofHook != null) Object.Destroy(_roofHook.gameObject); Chatter("dispatch", "It's at the gutters. There's a boat. It isn't a good boat. Good luck with your own."); foreach (var p in _thirty) People.Here.Remove(p); _thirty.Clear(); var post = Post; if (post != null) { var b = World.SpawnProp("boat_small", post.Position + new Vector2(0, -3.4f)); _tide.Float(b, 0.2f, new Vector2(0.15f, 0.5f)); }
        }

        // ---- 4. Lastlight, and the bridge whose garrison still has orders ----
        IEnumerator Lastlight()
        {
            Goals(3); _watch = 3; Run(Cutoff(3)); _tide.Hurry(1.86f, 40 * Slow).Rise(2.24f, 150 * Slow); Garrison(); yield return Wait(0.8f); Chatter("oda", "Last one. Lastlight, end of the shelf. Fifty-seven."); Chatter("brakka", "Bridge is manned. Stay off the approach till I've talked to them.");
            yield return Until(() => Near("lastlight", 20)); yield return Load(3, "last_house", 19, () => Run(LastRaid()));
            if (!_gone[3]) { Chatter("oda", "Fifty-seven. That's the last door in the basin."); Progress("hamlets", 4); _watch = -1; Safe(_truck[3].Unit, true); Send(3, "park3"); Run(Settle(3)); }
            Goal("bridge", "Open the last bridge", GateMarks); yield return Wait(1.5f); yield return Say("brakka", "This is Brakka. I stood where you're standing. Look left, all of you. That's the sea."); Run(Desertions());
            yield return Until(() => Holding() == 0); yield return Lift(); Complete("bridge"); Save(4, "The bridge is open"); Chatter("brakka", "Four of them drove for the ridge. Let them."); yield return Wait(0.5f);
        }
        bool Open => _lifted || World.Tagged("barrier").Count == 0 || World.Tagged("barrier").TrueForAll(p => p.Destroyed);
        /// <summary>Somebody in the toll booth still has the key, and walks out with it.</summary>
        IEnumerator Lift()
        {
            if (Open) yield break; bool there = false; var who = People.Here.Add(new Vector2(57.4f, 132.2f), People.Crewman, 0); People.Here.Walk(who, _ => there = true, new Vector2(59.5f, 135.5f), new Vector2(61.6f, 137.1f)); for (float t = 0; t < 9 && !there && !Open; t += Time.deltaTime) yield return null;
            foreach (var p in World.Tagged("barrier").ToArray()) if (p != null && !p.Destroyed) { AudioDirector.Play("impact_metal", p.Position); Fx.Play("dust_land", p.Position, 0, 1.2f); p.MoveTo(p.Position + new Vector2(p.Position.x < 62 ? -3.4f : 3.4f, 0.4f)); yield return Wait(0.7f); } People.Here.Walk(who, null, new Vector2(60.2f, 141), new Vector2(60.2f, 149), new Vector2(64, 152)); _lifted = true;
        } bool _lifted;
        int Holding() { int n = 0; foreach (var u in Unit.All) if (u.Tag == "gate" && u.Team == Team.Authority) n++; return n; }
        IEnumerable<Vector2> GateMarks() { bool any = false; foreach (var u in Unit.All) if (u.Tag == "gate" && u.Team == Team.Authority) { any = true; yield return u.Position; } if (!any) foreach (var p in World.Tagged("barrier")) if (!p.Destroyed) yield return p.Position + new Vector2(0, -5); }
        void Garrison()
        {
            void Put(string id, float x, float y, float r = 6) { var u = Enemy(id, World.Nav.NearestWalkable(new Vector2(x, y), UnitCatalog.Get(id).Move, UnitCatalog.Get(id).Radius), 270, "gate"); u.Brain.SetOrder(Order.Guard(u.Position, r)); }
            Put("tollgun", 56.5f, 129); Put("tollgun", 68.5f, 132.4f); Put("assessor", 60, 133); Put("assessor", 65, 132); Put("bailiff", 52, 130, 8); Put("bailiff", 72, 130, 8); Put("collector", 62, 136.2f, 4); if (!Easy) { Put("auditor", 62, 147); Put("assessor", 55.5f, 133.4f); } if (Hard) { Put("bailiff", 66, 128, 8); Put("collector", 66.5f, 136, 4); }
        }
        IEnumerator LastRaid() { yield return Wait(2.5f); Group("raid", Order.AttackMove(P("lastlight_yard")), new Vector2(110, 128), 2, Hard ? new[] { "usher", "usher", "bailiff", "assessor", "assessor" } : Easy ? new[] { "bailiff", "bailiff" } : new[] { "usher", "usher", "bailiff", "assessor" }); if (Easy) yield break; yield return Wait(5); Group("raid", Order.AttackMove(P("lastlight_yard")), new Vector2(78, 133), 3, Hard ? new[] { "collector", "bailiff", "bailiff", "assessor", "auditor" } : new[] { "notary", "notary", "bailiff", "assessor", "collector", "auditor" }); }
        /// <summary>Some of them look left, see the water, and go home. Never all: somebody always wants it in writing.</summary>
        IEnumerator Desertions()
        {
            var order = new[] { "auditor", "bailiff", "assessor", "bailiff", "tollgun" }; int go = Easy ? 5 : Hard ? 2 : 4; for (int i = 0; i < go; i++)
            {
                yield return Wait(i == 0 ? 3 : 7); Unit who = null; foreach (var u in Unit.All) if (u.Tag == "gate" && u.Team == Team.Authority && u.Def.Id == order[i] && u.Hp01 > 0.25f) who = u; if (who == null) continue; Turn(who); if (i == 0) Chatter("dispatch", "Unit nine has left its post. I've logged it as... I haven't logged it."); if (i == 2 && Director.CurrentLine == null) Chatter("jory", "They're going. Don't shoot the ones with their lights on.");
            }
        }
        /// <summary>It stops being an enemy: guns down, horn, and off up the hill once the way is open.</summary>
        void Turn(Unit u)
        {
            u.Team = Team.Neutral; u.HoldFire = true; u.Tag = "turned"; u.Untargetable = true; _turned.Add(u); AudioDirector.Play("horn", u.Position); Fx.Text("Guns down", u.Position, new Color(1, 0.93f, 0.8f)); if (u.Def.Move != MoveKind.Static) Run(Home(u)); else People.Here.Walk(People.Here.Add(u.Position + new Vector2(0, -1.4f), People.Crewman), null, new Vector2(62, 134), new Vector2(62, 150), new Vector2(66, 155));
        }
        IEnumerator Home(Unit u) { if (u.Position.y < 139) { u.Brain.SetOrder(Order.MoveTo(u.Position + new Vector2(u.Position.x < 62 ? -5 : 5, 0))); while (!Open) yield return null; } yield return Wait(1.5f); int k = _turned.IndexOf(u); if (u != null && u.Alive) u.Brain.SetOrder(Order.MoveTo(Relief.At(World.Path("ridge_road"), 0.30f + k * 0.07f) + new Vector2(0, -2.6f))); }

        // ---- 5. the ridge ----
        IEnumerator Ridge()
        {
            Progress("hamlets", 4); var fin = World.Path("home"); int n = 4 - Gone, k = 0; Goal("ridge", "Bring the haulers to the ridge", RidgeMarks, n); _tide.Hurry(2.3f, 26 * Slow).Rise(2.6f, 60 * Slow);
            _file.Speed = 0.72f; _file.Armour = Easy ? 0.45f : Hard ? 0.9f : 0.65f; _file.EscortRange = 26; _file.StopRange = 9; foreach (int i in new[] { 1, 2, 0, 3 }) { var t = _truck[i]; if (t == null || !t.Alive) continue; Run(Bare(t)); } _rolling = true; _file.Take(fin); Chatter("oda", "All of them, over the bridge, in file. Nobody overtakes.");
            Run(SecondGate()); Run(Chase()); Run(Stranded()); while (_file.Arrived < _file.Alive) { Progress("ridge", k = Mathf.Max(k, _file.Arrived)); yield return null; } Progress("ridge", n); Complete("ridge");
            foreach (var u in Unit.WithTag("chase")) u.Brain.SetOrder(Order.Retreat(new Vector2(60, 120))); _tide.MarkLine(0); yield return Count();
        }
        IEnumerator SecondGate()
        {
            yield return Wait(7); Chatter("ilse", "That noise was the second gate. Nobody opened it. It just went."); Run(LateSurge()); Fx.Shake(0.5f, CameraRig.I.Center); AudioDirector.Play("thunder", CameraRig.I.Center);
            // The Ada's bow has been following them all morning.
            foreach (var p in World.Tagged("drift_bow")) _tide.Pull(p, Vector2.zero); var hull = World.SpawnProp("wreck_freighter_stern", new Vector2(21, 141.5f), 0, "ram"); _tide.Float(hull, 0.9f, new Vector2(1.15f, 0.02f)); yield return Until(() => _file.Last == null || _file.Last.Unit.Position.y > 153 && Lead.y > 150);
            var deck = new Vector2(55, 141.5f); while (hull != null && hull.Position.x < deck.x - 2) { hull.MoveTo(hull.Position + Vector2.right * Time.deltaTime * 3.2f, false); yield return null; } if (hull != null) hull.MoveTo(hull.Position); Fx.Shake(0.9f, deck); Fx.Play("explosion_large", new Vector2(60, 143), 0, 1.4f, 0.5f); Fx.Play("splash_big", new Vector2(58, 141), 0, 2.4f); AudioDirector.Play("impact_metal", deck); AudioDirector.Play("splash_large", deck); for (int i = 0; i < 6; i++) { Fx.Play("water_burst", new Vector2(57 + i * 1.8f, 141 + i % 3), 0, 1.4f); yield return Wait(0.08f); } Chatter("jory", "There goes the bridge. There goes... was that a ship?");
        }
        /// <summary>The wave from the second gate arrives once the last hauler is off the low ground, and not a moment before.</summary>
        IEnumerator LateSurge() { yield return Until(() => _file.Last == null || _file.Last.Unit.Position.y > 139); _tide.Hurry(2.82f, 16 * Slow).Rise(3.05f, 60 * Slow); }
        /// <summary>One of the garrison got this far and threw a track in the road. Somebody has to pull him out of it.</summary>
        IEnumerator Stranded()
        {
            var at = P("stranded"); var u = Unit.Spawn("assessor", at, 20, Team.Neutral, "turned"); u.HoldFire = u.Untargetable = u.Invulnerable = u.Frozen = true; Fx.Loop("steam", at, 1.1f, 600, u.transform, 0.9f); var crew = People.Here.Add(at + new Vector2(-1.2f, -2.1f), People.Crewman, 200, true);
            yield return Until(() => _file.Lead == null || (_file.Lead.Unit.Position - at).sqrMagnitude < 150 || (Lead - at).sqrMagnitude < 120); Chatter("brakka", "Assessor, thrown a track, right in the road. He's one of the ones who left."); Chatter("oda", "Then pull him out of it. We're not stepping over people today.");
            _tow = Hook.At(at + new Vector2(0, -0.5f), 5, 6); _tow.Slip = 0; _tow.Cable(at, 0.9f); _tow.Quick = r => r.Def.Id == "lamprey" && (r.Position - at).sqrMagnitude < 300 ? 1.8f : 1; while (!_tow.Done) { _file.Halt = _file.Lead != null && (_file.Lead.Unit.Position - at).sqrMagnitude < 110; yield return null; }
            _tow = null; Fx.StopLoops(at, 1.5f); People.Here.Walk(crew, p => People.Here.Remove(p), at); u.Frozen = false; u.SpeedMultiplier = 0.7f; u.Brain.SetOrder(Order.MoveTo(at + new Vector2(6.5f, 3.5f))); AudioDirector.Play("horn", at); yield return Wait(1.6f); _file.Halt = false; Chatter("jory", "He's flashing his lamps. I think that's thank you.");
        }
        Hook _tow; IEnumerable<Vector2> RidgeMarks() { if (_tow != null && !_tow.Done) { yield return _tow.Position; yield break; } foreach (var m in _file.Markers()) yield return m; }
        IEnumerator Chase()
        {
            string[][] waves = Easy ? new[] { new[] { "usher", "notary", "notary" } } : Hard ? new[] { new[] { "usher", "usher", "usher", "notary", "notary", "notary" }, new[] { "summons", "summons", "usher", "usher", "usher" } } : new[] { new[] { "usher", "usher", "notary", "notary", "notary" }, new[] { "summons", "usher", "usher", "usher" } };
            yield return Wait(13); for (int w = 0; w < waves.Length; w++) { if (w == 0) Chatter("dispatch", "There is still a pursuit order. I can't find who to ask to cancel it."); Vector2 from = new Vector2(w == 0 ? 112 : 8, 148); foreach (var u in Group("chase", null, from, 3, waves[w])) u.Brain.SetOrder(_file.Lead != null ? Order.Attack(_file.Lead.Unit) : Order.AttackMove(new Vector2(80, 157))); yield return Wait(16); }
        }
        IEnumerator Count()
        {
            foreach (var c in new[] { new Vector3(47, 163.5f, 9), new Vector3(57, 163, 8), new Vector3(68, 162.5f, 9), new Vector3(78, 163.5f, 6), new Vector3(72, 152.8f, 7), new Vector3(52, 151.5f, 5) }) People.Here.Crowd(c, 3.2f, (int)c.z, 270); yield return Until(() => Director.CurrentLine == null); yield return Wait(1.2f); World.FadeAmbience(Clearing(), 14);
            Run(LookAt(new Vector2(60, 154.5f), 22, 17)); Chatter("dispatch", "I've cancelled it. I don't think I'm allowed to. It's done."); int total = 0; var b = new System.Text.StringBuilder(); string[] words = { "Sixty-one", "Fifty-eight", "Sixty-four", "Fifty-seven" }; for (int i = 0; i < 4; i++) if (!_gone[i]) { total += Souls[i]; b.Append(words[i]).Append(". "); } yield return Wait(1);
            yield return Say("oda", b.ToString().TrimEnd() + (_roofDone ? " And thirty." : "")); if (_roofDone) total += 30; yield return Say("oda", Gone == 0 ? $"That's {total}. Three said they'd rather stay. I have their names." : $"That's {total} on wheels. The rest are walking. I'll count them in."); yield return Wait(1.5f); yield return Say("jory", "It's so flat. I thought it would be... I don't know. Angrier."); yield return Wait(3.5f);
        }
        Ambience Clearing() { var a = World.Ambience.Clone(); a.Rain = 0.12f; a.Lightning = 0; a.Wind = new Vector2(2, -0.6f); a.GlobalLight = new Color(0.92f, 0.84f, 0.74f); a.LightIntensity = 0.98f; a.Saturation = 2; a.AmbientLoop = "amb_water"; return a; }
    }
}
