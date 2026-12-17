using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Follows NavGrid paths toward a goal that may move, with a shared per-frame budget for new searches. Looks again when the hull has been
    /// pushed off the line or is getting no nearer to the next corner; each fruitless try waits longer, so a jam stays cheap.
    /// </summary>
    public class PathFollower
    {
        readonly List<Vector2> _pts = new List<Vector2>(); int _i, _version = -1; Vector2 _goal; float _next; bool _have; Vector2 _from; float _best, _gain, _asked, _wait; int _bestI; static int _budget; const int PathsPerFrame = 3;
        internal static void ResetBudget() => _budget = PathsPerFrame;
        /// <summary>False when the last search could not reach the goal and returned a best effort.</summary>
        public bool Reachable { get; private set; } = true;
        public bool HasPath => _have;
        public IReadOnlyList<Vector2> Points => _pts; public int Index => _i;
        public void Clear() { _have = false; _pts.Clear(); _i = 0; }

        /// <summary>Direction to drive right now. Zero when there.</summary>
        public Vector2 Direction(Unit u, Vector2 goal, float arrive = 0.6f)
        {
            Vector2 p = u.Pos; if ((goal - p).sqrMagnitude < arrive * arrive) return Vector2.zero; var w = World.I; if (w == null || u.IsAir) return (goal - p).normalized;
            float moved = (goal - _goal).sqrMagnitude, far = (goal - p).magnitude; bool stale = !_have || w.Nav.Version != _version || moved > Mathf.Max(1.2f, far * far * 0.02f);
            if (!stale && Time.time >= _next && Lost(p)) { stale = true; _wait = Mathf.Min(_wait + 0.7f, 5); }
            if (stale && Time.time >= _next && _budget > 0) { _budget--; _next = Time.time + Random.Range(0.35f, 0.55f); _goal = goal; _version = w.Nav.Version; Reachable = w.Nav.FindPath(p, goal, u.Def.Move, u.Def.Radius, _pts); _i = 0; _from = p; _have = _pts.Count > 0; _bestI = -1; _gain = Time.time; }
            if (!_have) return (goal - p).normalized;
            // Cut to the next leg once it is close enough; fast hulls look further ahead so they do not overshoot corners.
            while (_i < _pts.Count - 1) { float r = 0.7f + u.Velocity.magnitude * 0.11f; if ((_pts[_i] - p).sqrMagnitude < r * r || _i + 1 < _pts.Count && Vector2.Dot(_pts[_i + 1] - _pts[_i], p - _pts[_i]) > 0 && (_pts[_i] - p).sqrMagnitude < 4) _i++; else break; }
            Vector2 to = _pts[_i] - p; if (_i == _pts.Count - 1 && to.sqrMagnitude < arrive * arrive) return Vector2.zero; return to.sqrMagnitude < 1e-4f ? Vector2.zero : to.normalized;
        }
        /// <summary>Well off the leg it should be on, or no nearer the next corner for a while.</summary>
        bool Lost(Vector2 p)
        {
            float now = Time.time; if (now - _asked > 0.5f) _gain = now; _asked = now; if (_i >= _pts.Count) return false;
            float d = (_pts[_i] - p).magnitude; if (_i != _bestI) { _bestI = _i; _best = d; _gain = now; } else if (d < _best - 0.4f) { _best = d; _gain = now; _wait = 0; }
            if (now - _gain > 1.6f + _wait) return true; Vector2 a = _i > 0 ? _pts[_i - 1] : _from, ab = _pts[_i] - a; float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(0.01f, ab.sqrMagnitude)); return now - _gain > 0.3f + _wait && (a + ab * t - p).sqrMagnitude > 3.2f * 3.2f;
        }
        /// <summary>Remaining distance along the path.</summary>
        public float Remaining(Vector2 p) { if (!_have) return 0; float d = (_pts[_i] - p).magnitude; for (int k = _i; k < _pts.Count - 1; k++) d += (_pts[k + 1] - _pts[k]).magnitude; return d; }
    }

    /// <summary>Local avoidance shared by the AI and the autopilot.</summary>
    public static class Avoidance
    {
        /// <summary>Bend a desired direction away from neighbours, mines and anything about to explode.</summary>
        public static Vector2 Bend(Unit u, Vector2 want, float spread = 1.2f)
        {
            Vector2 push = Vector2.zero; var all = Unit.All; float speed = want.magnitude;
            for (int i = 0; i < all.Count; i++)
            {
                var o = all[i]; if (o == u || o.IsAir != u.IsAir || o.Hidden) continue; Vector2 d = u.Pos - o.Pos; float room = o.Def.IsBoss && Unit.Hostile(u.Team, o.Team) ? spread + 4 : spread, r = u.Def.Radius + o.BodyRadius + room, q = d.sqrMagnitude; if (q > r * r) continue; float m = Mathf.Sqrt(Mathf.Max(0.01f, q)), k = 1 - (m - u.Def.Radius - o.BodyRadius) / room; Vector2 n = d / m;
                // Slide round whatever is dead ahead instead of stopping against it.
                if (speed > 0.1f && Vector2.Dot(-n, want) > 0.5f * speed) { Vector2 side = new Vector2(-n.y, n.x); if (Vector2.Dot(side, want) < 0) side = -side; n = (n * 0.5f + side * 0.9f); } push += n * Mathf.Clamp(k, 0, 1.6f) * (o.Def.Move == MoveKind.Static ? 1.3f : 0.8f);
            }
            if (Battle.I != null && !u.IsAir && u.Team != Team.Authority) { Vector2 m = Battle.I.Shots.MinePush(u, want); if (m != Vector2.zero) { Vector2 r = want * 0.55f + push * 0.4f + m; return Vector2.ClampMagnitude(r, Mathf.Max(speed, 0.5f) * 0.8f); } }
            Vector2 r2 = want + push * (speed > 0.1f ? 0.75f : 0.45f); if (speed <= 0.1f && r2.magnitude < 0.28f) return Vector2.zero; return Vector2.ClampMagnitude(r2, Mathf.Max(speed, 0.6f));
        }
        /// <summary>Turn a steering wish away from water deep enough to drown in, and head for the shallows when already in it.</summary>
        public static Vector2 KeepDry(Unit u, Vector2 m)
        {
            if (World.I == null || u.IsAir || u.Def.Move == MoveKind.Hover || u.Def.Move == MoveKind.Static || u.Def.IsBoss) return m; var map = World.I.Map; const float Limit = MapData.WadeDepth * 0.9f;
            if (u.WaterDepth > Limit) { Vector2 best = m; float bd = 99; for (int i = 0; i < 12; i++) { Vector2 d = Proj.Dir(i * 30); float q = Mathf.Min(map.DepthAt(u.Pos + d * 2), map.DepthAt(u.Pos + d * 4) + 0.2f); if (q < bd) { bd = q; best = d; } } return best; }
            float mag = m.magnitude; if (mag < 0.05f) return m; Vector2 n = m / mag; float look = 1.3f + u.Velocity.magnitude * 0.32f; if (Dry(map, u.Pos, n, look, Limit)) return m;
            for (int i = 1; i <= 4; i++) for (int s = -1; s <= 1; s += 2) { Vector2 r = Unit.Rot(n, s * i * 38); if (Dry(map, u.Pos, r, look, Limit)) return r * mag; } return -m;
        }
        static bool Dry(MapData map, Vector2 p, Vector2 n, float look, float limit) => map.DepthAt(p + n * look) < limit && map.DepthAt(p + n * look * 0.5f) < limit;
        /// <summary>True when a burst of speed this way will not end in deep water.</summary>
        public static bool DryAhead(Unit u, Vector2 dir, float reach)
        {
            if (World.I == null || dir == Vector2.zero || u.Def.Move == MoveKind.Hover || u.IsAir) return true; var n = dir.normalized; for (float q = 1; q <= reach; q++) if (World.I.Map.DepthAt(u.Pos + n * q) > MapData.WadeDepth) return false; return true;
        }
        /// <summary>Notice when a hull is pushing but not moving, and wriggle free.</summary>
        public struct Stuck
        {
            Vector2 _at; float _t, _free; Vector2 _dir; public int Count;
            public Vector2 Apply(Unit u, Vector2 want, float dt)
            {
                if (_free > 0) { _free -= dt; return _dir; } if (want.sqrMagnitude < 0.09f || u.Stunned || u.Frozen || u.DugIn) { _t = 0; _at = u.Pos; return want; }
                _t += dt; if (_t < 1.1f) return want; float moved = (u.Pos - _at).magnitude; _at = u.Pos; _t = 0; if (moved > 0.35f) { Count = 0; return want; }
                Count++; _free = Random.Range(0.5f, 0.9f) + Count * 0.15f; Vector2 side = new Vector2(-want.y, want.x) * (Random.value < 0.5f ? 1 : -1); _dir = (side - want * (Count % 2 == 0 ? 0.9f : 0.3f)).normalized; return _dir;
            }
        }
    }
}
