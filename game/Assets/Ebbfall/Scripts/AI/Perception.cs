using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// What each side knows. Brains look for themselves; sightings, gunfire and alarms travel to nearby machines of the same side.
    /// Also hands out attack tokens, which keep a crowd from firing all at once.
    /// </summary>
    public static class Perception
    {
        /// <summary>Stealth rules: guards have a field of view and take time to be sure. On by default while a searchlight is standing; missions may force it.</summary>
        public static bool Stealth => ForceStealth ?? _auto;
        public static bool? ForceStealth;
        /// <summary>An alarm is sounding: every Authority machine knows roughly where to look.</summary>
        public static bool AlarmOn { get; private set; }
        public static Vector2 AlarmPoint { get; private set; }
        /// <summary>Seconds without a sighting before the alarm stands down.</summary>
        public static float AlarmCalmTime = 14;
        static bool _auto; static float _nextScan, _alarmSeen;

        class Sighting { public Vector2 Pos; public float At = -99; public Unit By; }
        static readonly Dictionary<Unit, Sighting> _seen = new Dictionary<Unit, Sighting>(); static readonly List<Unit> _drop = new List<Unit>();
        struct Token { public Unit Target; public UnitBrain By; public float Cost, Until; }
        static readonly List<Token> _tokens = new List<Token>();

        public static void Reset() { _seen.Clear(); _tokens.Clear(); AlarmOn = false; _auto = false; _nextScan = 0; ForceStealth = null; AlarmCalmTime = 14; PathFollower.ResetBudget(); }

        internal static void Tick(float dt)
        {
            PathFollower.ResetBudget(); float now = Time.time; for (int i = _tokens.Count - 1; i >= 0; i--) if (_tokens[i].Until < now || _tokens[i].By == null || _tokens[i].Target == null || !_tokens[i].Target.Alive) _tokens.RemoveAt(i);
            if (AlarmOn && now - _alarmSeen > AlarmCalmTime) { AlarmOn = false; GameEvents.RaiseAlarmChanged(false); }
            if (now < _nextScan) return; _nextScan = now + 0.5f; _auto = false; var all = Unit.All; for (int i = 0; i < all.Count; i++) if (all[i].Def.Brain == "searchlight" && all[i].Team == Team.Authority) _auto = true;
            _drop.Clear(); foreach (var k in _seen) if (k.Key == null || !k.Key.Alive) _drop.Add(k.Key); foreach (var u in _drop) _seen.Remove(u);
        }

        // ---- sight ----
        static float Night { get { if (World.I == null) return 1; var a = World.I.Ambience; float l = a.LightIntensity * Mathf.Max(a.GlobalLight.r, Mathf.Max(a.GlobalLight.g, a.GlobalLight.b)); return Mathf.Lerp(0.5f, 1, Mathf.Clamp01((l - 0.15f) / 0.5f)); } }
        /// <summary>How far `a` can make out `b` right now: darkness, muzzle flashes, lamps and where it is looking all count.</summary>
        public static float SightRange(Unit a, Unit b)
        {
            float r = a.Def.SightRange; if (a.Team != Team.Authority) return r; if (b.LitUntil < Time.time) r *= Night; if (World.I != null && World.I.Ambience.Fog > 0.3f) r *= 0.85f;
            if (Stealth && a.Brain != null && !a.Brain.Alerted) { float off = Mathf.Abs(Mathf.DeltaAngle(a.GunHeading, Proj.Heading(b.Pos - a.Pos))); r *= off < 55 ? 0.8f : off < 95 ? 0.5f : 0.28f; if (b.Velocity.sqrMagnitude < 2.2f) r *= 0.8f; }
            return r;
        }
        public static bool LineClear(Vector2 a, Vector2 b) => World.I == null || World.I.Nav.LineOfSight(a, b);
        /// <summary>
        /// Can see it, cannot hit it: a flat shot drops from the muzzle to the hull it is aimed at, so a pipeline or a low rock stops
        /// rounds that a sight line passes over. Things that a few hits will clear away do not count, nor what the blast reaches round.
        /// </summary>
        public static bool Short(Unit a, Unit b)
        {
            var g = Battle.I != null ? Battle.I.Ground : null; if (g == null || World.I == null || a.IsAir || b.IsAir || b.Parent != null || b.Def.IsBoss || a.Primary == null || !Flat(a.Primary.Def)) return false;
            Vector3 m = a.Muzzle(false, 0); Vector2 from = m, d = b.Pos - from; float len = d.magnitude, end = len - b.BodyRadius * 0.86f - a.Primary.Def.SplashRadius * 0.7f, za = World.I.Map.HeightAt(from) + m.z, zb = World.I.Map.HeightAt(b.Pos) + 0.65f;
            for (float t = 1.5f; t < end; t += 0.45f) { Vector2 p = from + d * (t / len); if (!g.Stops(p, Mathf.Lerp(za, zb, t / len))) continue; var q = World.I.PropAt(p, 0.5f); if (q != null) return (q.Hp <= 0 || q.Hp > 250) && q != World.I.PropAt(b.Pos, 0.5f); } return false;
        }
        /// <summary>The same for scenery the player points at: false when a hull, a cliff or a heavy machine takes the round first. Only a red crosshair that keeps its word is any use.</summary>
        public static bool Reaches(Unit a, Prop p) => Reaches(a, p, a.Control.HasAim ? a.Control.AimPoint : p.Nearest(a.Pos));
        public static bool Reaches(Unit a, Prop p, Vector2 to)
        {
            var g = Battle.I != null ? Battle.I.Ground : null; if (g == null || World.I == null || a.IsAir || a.Primary == null || !Flat(a.Primary.Def)) return true;
            Vector3 m = a.Muzzle(false, 0); Vector2 from = m, d = to - from; float len = d.magnitude, za = World.I.Map.HeightAt(from) + m.z, zb = World.I.Map.HeightAt(to) + p.Height * 0.5f;
            for (float t = 1.5f; t < len; t += 0.45f) { Vector2 q = from + d * (t / len); if (p.DistanceTo(q) < 0.1f) break; if (!g.Stops(q, Mathf.Lerp(za, zb, t / len)) || p.Owed && World.I.Map.HeightAt(q) <= Mathf.Lerp(za, zb, t / len) + 0.12f) continue; if (p.DistanceTo(q) < (p.Beckoning ? Shots.Beside : 0.6f)) break; var o = World.I.PropAt(q, 0.5f); if (o != p && (o == null || o.Hp <= 0 || o.Hp > 250)) return false; } return true;
        }
        /// <summary>Fired along the ground rather than over it.</summary>
        public static bool Flat(WeaponDef w) => w.Projectile == ProjectileKind.Bullet || w.Projectile == ProjectileKind.Shell || w.Projectile == ProjectileKind.Rocket || w.Projectile == ProjectileKind.Flak;
        public static bool CanSee(Unit a, Unit b)
        {
            if (!b.IsTargetable) return false; float r = SightRange(a, b); if ((a.Pos - b.Pos).sqrMagnitude > r * r) return false; if (a.IsAir || b.IsAir) return World.I == null || !SmokeBetween(a.Pos, b.Pos); return LineClear(a.Pos, b.Pos);
        }
        /// <summary>Aircraft look over terrain but not through smoke.</summary>
        static bool SmokeBetween(Vector2 a, Vector2 b)
        {
            if (Battle.I == null) return false; var l = Battle.I.Fields.Smokes; Vector2 ab = b - a; float q = Mathf.Max(0.01f, ab.sqrMagnitude); for (int i = 0; i < l.Count; i++) { var s = l[i]; if (s.Age > s.Life - 1.6f) continue; float t = Mathf.Clamp01(Vector2.Dot(s.P - a, ab) / q); if ((a + ab * t - s.P).sqrMagnitude < s.R * s.R * 0.75f) return true; } return false;
        }

        // ---- sharing ----
        public static void Report(Unit target, Unit by) { if (!_seen.TryGetValue(target, out var s)) _seen[target] = s = new Sighting(); s.Pos = target.Pos; s.At = Time.time; s.By = by; if (AlarmOn && target.Team == Team.Halyard) { _alarmSeen = Time.time; AlarmPoint = target.Pos; } }
        /// <summary>Last place anyone hostile to `target` saw it, if that was less than maxAge seconds ago.</summary>
        public static bool LastSeen(Unit target, float maxAge, out Vector2 pos, out Unit by) { if (_seen.TryGetValue(target, out var s) && Time.time - s.At <= maxAge) { pos = s.Pos; by = s.By; return true; } pos = default; by = null; return false; }
        /// <summary>Something loud happened. Hostile machines in earshot turn to look.</summary>
        public static void Noise(Vector2 at, float radius, Unit by) { if (by == null) return; var all = Unit.All; for (int i = 0; i < all.Count; i++) { var u = all[i]; if (u.Brain == null || !Unit.Hostile(u.Team, by.Team)) continue; float d = (u.Pos - at).sqrMagnitude; if (d < radius * radius) u.Brain.OnNoise(at, Mathf.Sqrt(d) / radius, by); } }
        /// <summary>Sound the alarm at a point: GameEvents.AlarmChanged fires and the Authority converges.</summary>
        public static void RaiseAlarm(Vector2 at, float radius = 45)
        {
            AlarmPoint = at; _alarmSeen = Time.time; var all = Unit.All; for (int i = 0; i < all.Count; i++) { var u = all[i]; if (u.Team == Team.Authority && u.Brain != null && (u.Pos - at).sqrMagnitude < radius * radius) u.Brain.Alert(at); }
            if (AlarmOn) return; AlarmOn = true; GameEvents.RaiseAlarmChanged(true); AudioDirector.Play("alarm", at);
        }
        public static void StandDown() { if (AlarmOn) { AlarmOn = false; GameEvents.RaiseAlarmChanged(false); } }

        // ---- attack tokens ----
        static float Capacity(Unit t) => t.IsPlayerControlled ? Balance.Tokens : t.Tag == "squad" ? Balance.Tokens * 0.7f : Balance.Tokens * 0.9f;
        /// <summary>Ask to open fire on a target. Refused while enough others already are.</summary>
        public static bool TakeToken(UnitBrain by, Unit target, float cost, float seconds)
        {
            if (by.Unit.Team != Team.Authority) return true; float used = 0; int mine = -1; for (int i = 0; i < _tokens.Count; i++) { if (_tokens[i].By == by) { mine = i; continue; } if (_tokens[i].Target == target) used += _tokens[i].Cost; }
            if (used > 0 && used + cost > Capacity(target)) return false; var t = new Token { Target = target, By = by, Cost = cost, Until = Time.time + seconds }; if (mine >= 0) _tokens[mine] = t; else _tokens.Add(t); return true;
        }
        /// <summary>How many brains are already fighting this unit.</summary>
        public static int Attackers(Unit target, UnitBrain except) { int n = 0; var all = Unit.All; for (int i = 0; i < all.Count; i++) { var b = all[i].Brain; if (b != null && b != except && b.Target == target && all[i].Team != target.Team) n++; } return n; }
    }
}
