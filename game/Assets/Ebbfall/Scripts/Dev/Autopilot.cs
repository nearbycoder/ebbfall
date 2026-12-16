using System.Collections.Generic;
using System.Text;
using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>
    /// A bot that plays missions: drives to active objective markers, fights at a sensible range, uses abilities and the deck gun,
    /// swaps out of wrecks in waiting, waits inside hold zones and keeps up with convoys. Says so in the log when it is stuck.
    /// Flags: -bot passive (drive but never shoot), -profile (log script cost every 5 s), -difficulty 0|1|2, -levels 0..3 (every upgrade track of every rig).
    /// </summary>
    public class Autopilot : MonoBehaviour
    {
        static Autopilot _i; public bool God;
        public static void Enable(bool god) { if (_i == null) { _i = new GameObject("Autopilot").AddComponent<Autopilot>(); DontDestroyOnLoad(_i.gameObject); } _i.God = god; Setup(); }
        static void Setup()
        {
            var a = System.Environment.GetCommandLineArgs(); string Arg(string k) { int i = System.Array.IndexOf(a, k); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }
            if (!SaveSystem.ReadOnly) return; if (Arg("-difficulty") != null) SaveSystem.Data.Difficulty = (Difficulty)int.Parse(Arg("-difficulty"));
            if (Arg("-levels") != null) { int l = int.Parse(Arg("-levels")); foreach (var r in UnitCatalog.PlayerRigs) for (int t = 0; t < 4; t++) SaveSystem.Data.SetUpgradeLevel(r, (UpgradeTrack)t, l); }
        }

        readonly PathFollower _path = new PathFollower(); Avoidance.Stuck _stuck; Unit _last, _target; string _state = "start"; Vector2 _goal; bool _hasGoal; float _repick, _side = 1, _flip, _ability, _deck, _swap, _moved, _quiet, _orderT; Vector2 _anchor; int _kills; float _hp; int _done; bool _passive, _profile; readonly List<Vector2> _marks = new List<Vector2>(); SquadController _owner;
        double[] _sum = new double[5]; double _peak; int _frames; float _nextReport = 5; readonly Dictionary<string, float> _blocked = new Dictionary<string, float>();

        void Start() { var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-bot"); _passive = i >= 0 && i + 1 < a.Length && a[i + 1] == "passive"; _profile = System.Array.IndexOf(a, "-profile") >= 0; }
        void Update()
        {
            var s = SquadController.I; if (s == null) return; if (s.ControlOverride == null) s.ControlOverride = Drive; if (_owner != s) { _owner = s; _path.Clear(); _last = _target = null; _quiet = 0; }
            if (God) foreach (var r in s.Rigs) r.Invulnerable = true; if (_profile) Profile();
        }
        void OnEnable() { GameEvents.MissionEnded += Report; GameEvents.UnitDamaged += Count; }
        void OnDisable() { GameEvents.MissionEnded -= Report; GameEvents.UnitDamaged -= Count; }
        void OnDestroy() { if (_i == this) _i = null; }
        void Report(MissionResult r) { var b = new StringBuilder("AUTOPILOT result won="); b.Append(r.Won).Append(" t=").Append(r.Time.ToString("0.0")).Append(" kills=").Append(r.Kills).Append(" taken=").Append(_taken.ToString("0")).Append(" dealt=").Append(_dealt.ToString("0")); if (SquadController.I != null) foreach (var u in SquadController.I.Rigs) b.Append(' ').Append(u.Def.Id).Append('=').Append(u.Hp.ToString("0")).Append('/').Append(u.MaxHp.ToString("0")); Debug.Log(b.ToString()); }
        float _taken, _dealt; void Count(Unit u, DamageInfo d) { if (u.Tag == "squad") _taken += d.Amount; else if (u.Team == Team.Authority) _dealt += d.Amount; }

        UnitControl Drive(Unit u)
        {
            var c = new UnitControl(); float dt = Time.deltaTime; var s = SquadController.I; if (Game.I != null && Game.I.State != GameState.Playing || !s.InputEnabled || MissionDirector.I == null || MissionDirector.I.Over) { _state = "waiting"; _quiet = 0; return c; }
            if (_last != u) { _last = u; _path.Clear(); _stuck = default; _target = null; } Watch(u, dt); _ability -= dt; _deck -= dt; _swap -= dt; _flip -= dt; _repick -= dt; _orderT -= dt;
            if (_repick <= 0) { _repick = 0.25f; PickTarget(u); PickGoal(u); Swap(u, s); }
            Vector2 move = Vector2.zero; bool fight = _target != null && _target.Alive && !_passive;
            if (fight) move = FightMove(u, ref c); if (!fight || _hasGoal && Push(u)) { Vector2 g = GoalMove(u); if (g != Vector2.zero || !fight) move = fight ? (g * 0.75f + move * 0.45f) : g; }
            if (Battle.I != null && Battle.I.Shots.InDanger(u.Pos, u.Def.Radius, u.Team, out var away)) move = (away + move * 0.25f).normalized;
            move = Avoidance.Bend(u, move, 0.8f); c.Move = _stuck.Apply(u, move, dt); if (_stuck.Count == 4) { _path.Clear(); _side = -_side; } c.Move = Avoidance.KeepDry(u, c.Move); Abilities(u, s, ref c, fight); return c;
        }

        // ---- deciding ----
        void PickTarget(Unit u)
        {
            Unit best = null; float bs = 1e9f; var all = Unit.All; float reach = Mathf.Max(u.Def.SightRange, u.PrimaryRange) + 2; for (int i = 0; i < all.Count; i++)
            {
                var e = all[i]; if (!Unit.Hostile(u.Team, e.Team) || !e.IsTargetable || e.Hidden || e.Invulnerable) continue; float d = (e.Pos - u.Pos).magnitude; if (d > reach) continue; bool gun = !e.IsAir || u.Primary != null && u.Primary.Def.HitsAir || u.Secondary != null && u.Secondary.Def.HitsAir; if (!gun) continue;
                float s = d - e.Def.Threat * 0.5f - (1 - e.Hp01) * 4 - (e == _target ? 3 : 0); if (e.Brain != null && e.Brain.Target == u) s -= 2; bool clear = Perception.LineClear(u.Pos, e.Pos) || e.IsAir; if (!clear) s += 8; if (s < bs) { bs = s; best = e; }
            }
            _target = best;
        }
        void PickGoal(Unit u)
        {
            _hasGoal = false; float bd = 1e9f; var d = MissionDirector.I; if (d == null) return; Vector2 best = default; bool main = false;
            for (int pass = 0; pass < 2 && !_hasGoal; pass++) foreach (var o in d.Objectives)
            {
                if (o.State != ObjectiveState.Active || o.Markers == null || o.Optional != (pass == 1)) continue; _marks.Clear(); foreach (var m in o.Markers()) _marks.Add(m);
                foreach (var m in _marks) { string key = Mathf.RoundToInt(m.x / 3) + "," + Mathf.RoundToInt(m.y / 3); float q = (m - u.Pos).magnitude; if (_blocked.TryGetValue(key, out var until) && until > Time.time) q += 500; if (q < bd) { bd = q; best = m; _hasGoal = true; main = pass == 0; } }
            }
            // Nothing marked: look after the convoy, otherwise go and find the enemy.
            if (!_hasGoal) { var all = Unit.All; Unit t = null; foreach (var x in all) if (x.Brain is ConvoyBrain cb && !cb.Arrived && x.Team == u.Team) { t = x; break; } if (t != null) { best = t.Pos + t.Forward * 6; _hasGoal = true; } else if (!_passive) foreach (var x in all) if (Unit.Hostile(u.Team, x.Team) && x.IsTargetable) { float q = (x.Pos - u.Pos).magnitude; if (q < bd) { bd = q; best = x.Pos; _hasGoal = true; } } }
            if (_hasGoal && (best - _goal).sqrMagnitude > 1) { _goal = best; _state = main ? "objective" : "roam"; }
        }
        /// <summary>Keep pressing toward the marker when the thing being shot at is not near it.</summary>
        bool Push(Unit u) { if (_target == null) return true; float toGoal = (_goal - u.Pos).magnitude; if (toGoal < 5) return false; bool hard = u.Hp01 < 0.3f; return !hard && (_target.Pos - _goal).magnitude > 12 && (_target.Pos - u.Pos).magnitude > u.PrimaryRange * 0.9f; }

        Vector2 GoalMove(Unit u)
        {
            if (!_hasGoal) { _state = "no goal"; return Vector2.zero; } float d = (_goal - u.Pos).magnitude; var zone = Holding(); float arrive = zone != null ? Mathf.Max(1.5f, zone.Radius * 0.45f) : 1.6f; if (d < arrive) { _state = "at marker"; return Vector2.zero; }
            Vector2 dir = _path.Direction(u, _goal, arrive); if (!_path.Reachable && _path.HasPath && _path.Remaining(u.Pos) < 2 && d > 4) { _blocked[Mathf.RoundToInt(_goal.x / 3) + "," + Mathf.RoundToInt(_goal.y / 3)] = Time.time + 12; _state = "unreachable"; } else _state = "driving"; return dir;
        }
        MapZone Holding() { if (World.I == null) return null; foreach (var z in World.I.Map.Zones.Values) if ((z.Center - _goal).sqrMagnitude < 1) return z; return null; }

        Vector2 FightMove(Unit u, ref UnitControl c)
        {
            _state = "fighting"; Vector2 to = _target.Pos - u.Pos; float d = to.magnitude; Vector2 n = to / Mathf.Max(0.1f, d); bool clear = _target.IsAir || Perception.LineClear(u.Pos, _target.Pos); var w = u.Primary?.Def; float fly = w == null || w.Speed > 400 ? 0 : w.Projectile == ProjectileKind.Mortar ? Mathf.Clamp(d / w.Speed, 0.65f, 2.6f) : d / w.Speed;
            c.HasAim = true; c.AimPoint = _target.Pos + _target.Velocity * fly * 0.85f + Random.insideUnitCircle * 0.25f; float range = u.PrimaryRange; bool stealth = Perception.Stealth && !Perception.AlarmOn && (_target.Brain == null || !_target.Brain.Alerted);
            if (clear && !stealth) { bool air = _target.IsAir; c.Primary = w != null && d < range && (!air || w.HitsAir) && d > w.MinRange * 0.9f; var s2 = u.Secondary?.Def; if (s2 != null) { float r2 = u.EffectiveRange(u.Secondary); switch (s2.Projectile) { case ProjectileKind.Mine: c.Secondary = d < 8 && !air; break; case ProjectileKind.Smoke: c.Secondary = u.Hp01 < 0.45f && Time.time - u.LastHitAt < 1; if (c.Secondary) c.AimPoint = u.Pos + n * 5; break; case ProjectileKind.Bomb: c.Secondary = d < 2.2f && !air; break; default: c.Secondary = d < r2 * 0.95f && (!air || s2.HitsAir); break; } } }
            if (_flip <= 0) { _flip = Random.Range(2.5f, 5f); if (Random.value < 0.5f) _side = -_side; } Vector2 strafe = new Vector2(-n.y, n.x) * _side; if (!clear) { Vector2 p = _path.Direction(u, _target.Pos, 2); return p; }
            bool hurt = u.Hp01 < 0.3f; float want = u.Def.Id == "petrel" ? (u.Secondary.Cool <= 0.2f && !_target.IsAir ? 0 : 9) : u.Def.Id == "lamprey" ? range * 0.7f : range * (hurt ? 0.95f : 0.7f); if (u.DugIn) return Vector2.zero; float k = Mathf.Clamp((d - want) / 3f, -1, 1); Vector2 m = n * k;
            // Tracked rigs trade shots with the thick plate forward; light ones keep circling.
            if (u.Def.Move == MoveKind.Tracked && u.Def.Id != "lamprey") { if (Mathf.Abs(k) < 0.5f) { m = Mathf.Abs(Mathf.DeltaAngle(u.Heading, Proj.Heading(n))) > 25 ? n * 0.2f : Vector2.zero; } } else m += strafe * 0.85f; if (World.I != null && !u.IsAir && m != Vector2.zero && !World.I.Nav.IsWalkable(u.Pos + m.normalized * 2.2f, u.Def.Move, u.Def.Radius)) { _side = -_side; m = -strafe * 0.8f + n * 0.3f; } return Vector2.ClampMagnitude(m, 1);
        }

        void Abilities(Unit u, SquadController s, ref UnitControl c, bool fight)
        {
            float d = _target != null ? (_target.Pos - u.Pos).magnitude : 99; bool hit = Time.time - u.LastHitAt < 0.7f;
            if (_ability <= 0 && u.DugIn && (!fight || d > u.PrimaryRange)) { c.Ability = true; _ability = 1; } else if (_ability <= 0 && u.AbilityReadyIn <= 0 && !u.DugIn) switch (u.Def.Ability)
            {
                case "dash": c.Ability = Avoidance.DryAhead(u, c.Move, 9) && (!fight && (_goal - u.Pos).magnitude > 32 && c.Move.magnitude > 0.8f || fight && (hit && u.Hp01 < 0.6f || d < 5 && _target.Def.Radius < 1)); break;
                case "brace": c.Ability = fight && hit && d < 15; break; case "skip": c.Ability = u.MissilesInbound > 0 || fight && hit && u.Hp01 < 0.6f; break;
                case "dig_in": c.Ability = fight && d > 8 && d < u.PrimaryRange * 1.3f; break; case "weld": { float n = 0; foreach (var r in s.Rigs) if ((r.Pos - u.Pos).sqrMagnitude < 64) n += 1 - r.Hp01; c.Ability = n > 0.35f; break; }
                case "updraft": c.Ability = u.MissilesInbound > 0 || hit && u.Hp01 < 0.6f; break;
            }
            if (c.Ability) _ability = 0.8f;
            if (_deck <= 0 && s.DeckGunCharges > 0 && fight) { int n = 0; Vector2 sum = default; foreach (var e in Unit.All) if (Unit.Hostile(u.Team, e.Team) && !e.IsAir && (e.Pos - _target.Pos).sqrMagnitude < 25) { n += e.Def.Threat; sum += e.Pos; } if (n >= 9 && d > 6) { _deck = 12; s.FireDeckGun(_target.Pos + _target.Velocity * 1.2f); } }
        }
        void Swap(Unit u, SquadController s)
        {
            if (_swap > 0 || s.Rigs.Count < 2) return; bool stuck = _target != null && _target.IsAir && u.Primary != null && !u.Primary.Def.HitsAir && (u.Secondary == null || !u.Secondary.Def.HitsAir); bool marooned = _state == "unreachable"; if (u.Hp01 > 0.28f && !stuck && !marooned) return;
            Unit best = null; float bs = u.Hp01 + (stuck ? -1 : 0.2f); foreach (var r in s.Rigs) if (r != u) { float v = r.Hp01 + (marooned && (r.Def.Move == MoveKind.Hover || r.IsAir) ? 1 : 0); if (v > bs || marooned && best == null) { bs = v; best = r; } } _swap = 6; if (best != null) s.SetActive(best);
        }

        // ---- watchdog ----
        void Watch(Unit u, float dt)
        {
            var d = MissionDirector.I; int done = 0; foreach (var o in d.Objectives) done += o.State == ObjectiveState.Active ? o.Count : 1000; float hp = 0; foreach (var e in Unit.All) if (e.Team == Team.Authority) hp += e.Hp;
            if ((u.Pos - _anchor).sqrMagnitude > 16 || d.Kills != _kills || done != _done || Mathf.Abs(hp - _hp) > 5) { _anchor = u.Pos; _kills = d.Kills; _done = done; _hp = hp; _quiet = 0; } _quiet += dt; if (_quiet < 20) return; _quiet = 0;
            var b = new StringBuilder("AUTOPILOT stuck 20s: "); b.Append("state=").Append(_state).Append(" rig=").Append(u.Def.Id).Append(" pos=").Append(u.Pos.ToString("0.0")).Append(" hp=").Append(u.Hp01.ToString("0.00")).Append(" goal=").Append(_hasGoal ? _goal.ToString("0.0") : "none").Append(" reachable=").Append(_path.Reachable).Append(" target=").Append(_target != null ? _target.Def.Id + _target.Pos.ToString("0.0") : "none").Append(" stage=").Append(d.Stage).Append(" depth=").Append(World.I.Map.DepthAt(u.Pos).ToString("0.00")).Append(" objectives=");
            foreach (var o in d.Objectives) b.Append(o.Id).Append(':').Append(o.State).Append(' ').Append(o.Count).Append('/').Append(o.Target).Append(' ').Append(o.Progress01.ToString("0.00")).Append("; "); foreach (var x in Unit.All) if (x.Brain is ConvoyBrain cb) b.Append(" convoy ").Append(x.Label).Append(x.Pos.ToString("0")).Append(cb.Waiting ?? (cb.Arrived ? "arrived" : "rolling")); Debug.Log(b.ToString()); _path.Clear();
        }
        double _gcSum; long _heap; float _wall; string _peakAt;
        void Profile()
        {
            long heap = System.GC.GetTotalMemory(false); if (heap > _heap) _gcSum += heap - _heap; _heap = heap;
            _frames++; double f = 0; for (int i = 0; i < 5; i++) { _sum[i] += Battle.Cost[i]; f += Battle.Cost[i]; } if (f > _peak) { _peak = f; _peakAt = $"{Battle.Cost[0]:0.0}/{Battle.Cost[1]:0.0}/{Battle.Cost[2]:0.0}/{Battle.Cost[3]:0.0}/{Battle.Cost[4]:0.0} at {Time.timeSinceLevelLoad:0.0}s"; } _nextReport -= Time.deltaTime; if (_nextReport > 0) return; _nextReport = 5;
            Debug.Log($"PROFILE units={Unit.All.Count} shots={(Battle.I != null ? Battle.I.Shots.LiveCount : 0)} ms/frame ai={_sum[0] / _frames:0.00} move={_sum[1] / _frames:0.00} guns={_sum[2] / _frames:0.00} shots={_sum[3] / _frames:0.00} draw={_sum[4] / _frames:0.00} peak={_peak:0.00} ({_peakAt}) heap+{_gcSum / _frames / 1024:0.0} KB/frame (whole game) fps={_frames / Mathf.Max(0.01f, Time.realtimeSinceStartup - _wall):0}"); _wall = Time.realtimeSinceStartup; _gcSum = 0; System.Array.Clear(_sum, 0, 5); _frames = 0; _peak = 0;
        }
    }
}
