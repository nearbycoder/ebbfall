using System;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// The sea on a timetable. Water is one level for the whole map, so the shape of the land decides what drowns: on a slope the
    /// shoreline travels at (rise per second) / (slope), so a 0.03 slope and a 0.12 rise send the edge up it at 4 units a second.
    /// <code>
    /// var tide = Tide.Here;                                  // one per battlefield, made on first use
    /// tide.Set(-0.6f);                                       // Prepare(): already there, nothing moves
    /// tide.Rise(0.4f, 60).Hold(10).Rise(1.2f, 20);           // booked one after another; a later Set or Hurry rewrites the book
    /// yield return Until(() => tide.Level > 0.3f);
    /// tide.When(0.2f, () => Chatter("ilse", "The low road is gone."));       // once, as the water passes that height
    /// if (tide.SecondsDry(p) &lt; 20) ...                       // how long ground rigs can still stand at p
    /// if (tide.SafeGround(rig, 30, out var p)) rig.Brain.SetOrder(Order.MoveTo(p));
    /// tide.Float(World.SpawnProp("wreck_tug", pos), 0.7f, new Vector2(0.1f, 0.5f));      // lifts off when 0.7 deep, then drifts
    /// tide.Minding = true;                                   // squadmates leave ground that is about to go under
    /// tide.MarkLine(20);                                     // pale line on the ground where the sea will stand in 20 s
    /// tide.DrownLamps();                                     // street lamps go out one by one as it closes over them
    /// </code>
    /// </summary>
    public class Tide : MonoBehaviour
    {
        static Tide _here;
        public static Tide Here { get { if (_here != null) return _here; var w = World.I; if (w == null) return null; _here = w.gameObject.AddComponent<Tide>(); _here._map = w.Map; _here._from = w.Map.WaterLevel; return _here; } }
        void OnDestroy() { if (_here == this) _here = null; foreach (var d in _drift) { Destroy(d.Body); Destroy(d.Shadow); } if (_line != null) { Destroy(_line); Destroy(_lineMat); } }

        // ---- the timetable ----
        struct Leg { public float To, Seconds; } readonly List<Leg> _book = new List<Leg>(); MapData _map; float _from, _t; bool _running; Coroutine _move;
        public float Level => _map.WaterLevel;
        /// <summary>Nothing booked and nothing moving.</summary>
        public bool Slack => _book.Count == 0;
        /// <summary>Where the water stands when everything booked has run.</summary>
        public float Final => _book.Count > 0 ? _book[_book.Count - 1].To : Level;
        /// <summary>Units per second right now, negative when falling.</summary>
        public float Rate => _book.Count > 0 && _book[0].Seconds > 0 ? (_book[0].To - _from) / _book[0].Seconds : 0;

        /// <summary>Forget the timetable and stand at this level now.</summary>
        public Tide Set(float level) { Stop(); World.I.SetWater(level); World.I.Nav.Rebuild(); _from = level; _whenAt = level; return this; }
        /// <summary>Forget the rest of the timetable; the sea stays where it is.</summary>
        public Tide Stop() { _book.Clear(); if (_running) { World.I.StopCoroutine(_move); World.I.RaiseWater(Level, 0); _running = false; } _from = Level; _t = 0; return this; }
        /// <summary>Book a move to `level` over `seconds`, after everything already booked.</summary>
        public Tide Rise(float level, float seconds) { _book.Add(new Leg { To = level, Seconds = Mathf.Max(0.01f, seconds) }); return this; }
        /// <summary>Book a pause at whatever level comes before it.</summary>
        public Tide Hold(float seconds) => Rise(Final, seconds);
        /// <summary>Drop the timetable and go straight to `level` in `seconds` from here.</summary>
        public Tide Hurry(float level, float seconds) { Stop(); return Rise(level, seconds); }

        /// <summary>The level this many seconds from now.</summary>
        public float LevelIn(float seconds)
        {
            float a = _from, t = seconds + _t; foreach (var l in _book) { if (t < l.Seconds) return Mathf.Lerp(a, l.To, t / l.Seconds); t -= l.Seconds; a = l.To; } return Final;
        }
        /// <summary>Highest level within the next `seconds`.</summary>
        public float PeakIn(float seconds) { float a = _from, t = seconds + _t, best = Level; foreach (var l in _book) { if (t < l.Seconds) return Mathf.Max(best, Mathf.Lerp(a, l.To, t / l.Seconds)); t -= l.Seconds; a = l.To; best = Mathf.Max(best, a); } return best; }
        /// <summary>Seconds until the sea first reaches `level`; infinity when nothing booked takes it there.</summary>
        public float SecondsUntil(float level)
        {
            if (Level >= level) return 0; float a = _from, at = -_t; foreach (var l in _book) { if (l.To >= level && l.To > a) return Mathf.Max(0, at + l.Seconds * (level - a) / (l.To - a)); at += l.Seconds; a = l.To; } return float.PositiveInfinity;
        }
        /// <summary>Seconds a ground rig can still stand at p before it is over its depth. Zero when it already is.</summary>
        public float SecondsDry(Vector2 p) => SecondsUntil(_map.HeightAt(p) + MapData.WadeDepth);
        /// <summary>True when p will still be out of the water after everything booked.</summary>
        public bool StaysDry(Vector2 p) => _map.HeightAt(p) > Mathf.Max(Level, Final);
        /// <summary>Run something once when the rising sea passes a level. Levels already under water are ignored.</summary>
        public Tide When(float level, Action act) { if (level > Level) { _when.Add((level, act)); _when.Sort((a, b) => a.Item1.CompareTo(b.Item1)); } return this; }
        readonly List<(float, Action)> _when = new List<(float, Action)>(); float _whenAt;

        void Update()
        {
            float dt = Time.deltaTime; if (dt <= 0 || World.I == null) return;
            if (_book.Count > 0)
            {
                if (!_running) { _running = true; _t = 0; _from = Level; _move = World.I.RaiseWater(_book[0].To, _book[0].Seconds); }
                _t += dt; if (_t >= _book[0].Seconds) { World.I.StopCoroutine(_move); World.I.SetWater(_book[0].To); _from = _book[0].To; _book.RemoveAt(0); _running = false; _t = 0; if (_book.Count == 0) World.I.RaiseWater(Level, 0); }
            }
            while (_when.Count > 0 && _when[0].Item1 <= Level) { var a = _when[0].Item2; _when.RemoveAt(0); a(); }
            TickDrift(dt); if (Minding) Mind(dt); TickLine(dt); TickFront(dt);
            while (_lampAt < _lamps.Count && _lamps[_lampAt].Item1 < Level) { var p = _lamps[_lampAt++].Item2; if (p != null && !p.Destroyed) Sites.Here.Douse(p, Random.Range(0, 1.2f)); }
        }
        readonly List<(float, Prop)> _lamps = new List<(float, Prop)>(); int _lampAt;
        /// <summary>From now on lamps spark and go out as the sea closes over their feet (`deep` units of water). Those already under are dark.</summary>
        public Tide DrownLamps(float deep = 0.75f)
        {
            _lamps.Clear(); _lampAt = 0; foreach (var p in World.I.AllProps) if (p.HasLamp) { float h = _map.HeightAt(p.Position) + deep; if (h < Level) Sites.Here.Douse(p, -1); else _lamps.Add((h, p)); } _lamps.Sort((a, b) => a.Item1.CompareTo(b.Item1)); return this;
        }

        // ---- safe ground ----
        /// <summary>
        /// Nearest place this unit can drive to that will still be dry in `seconds`. False when there is none within `reach`:
        /// then p is simply the highest spot around.
        /// </summary>
        public bool SafeGround(Unit u, float seconds, out Vector2 p, float reach = 34)
        {
            Vector2 at = u.Position; p = at; if (u.IsAir) return true; var nav = World.I.Nav; float sea = PeakIn(seconds) + (u.Def.Move == MoveKind.Hover ? -MapData.WadeDepth * 4 : 0.12f); if (_map.HeightAt(at) > sea && nav.IsWalkable(at, u.Def.Move, u.Def.Radius)) return true;
            // Rings outward; the few best by distance are then checked for a real way there.
            float high = -99; Span<Vector2> pick = stackalloc Vector2[6]; Span<float> cost = stackalloc float[6]; int n = 0;
            for (float r = 2; r <= reach && n < 6; r += 2) { int k = Mathf.Max(8, (int)(r * 2.2f)); for (int i = 0; i < k && n < 6; i++) { Vector2 q = at + Proj.Dir(i * 360f / k + r * 17) * r; if (!_map.InBounds(q, 2)) continue; float h = _map.HeightAt(q); if (h > high && nav.IsWalkable(q, u.Def.Move, u.Def.Radius)) { high = h; p = q; } if (h <= sea + 0.1f || !nav.IsWalkable(q, u.Def.Move, u.Def.Radius)) continue; bool close = false; for (int j = 0; j < n; j++) if ((pick[j] - q).sqrMagnitude < 36) close = true; if (close) continue; pick[n] = q; cost[n++] = r; } }
            for (int i = 0; i < n; i++) if (nav.FindPath(at, pick[i], u.Def.Move, u.Def.Radius, _path)) { p = pick[i]; return true; }
            return false;
        }
        static readonly List<Vector2> _path = new List<Vector2>(128);

        /// <summary>While true, rigs nobody is driving get themselves out of the water's way and come back when the squad leader can be reached again.</summary>
        public bool Minding; readonly List<Unit> _minded = new List<Unit>(); float _mind;
        /// <summary>Raised when a squadmate is cut off and heads for high ground by itself.</summary>
        public event Action<Unit> CutOff;
        void Mind(float dt)
        {
            if ((_mind -= dt) > 0 || SquadController.I == null) return; _mind = 0.6f; var lead = SquadController.I.Active;
            foreach (var r in SquadController.I.Rigs)
            {
                if (r == lead || r.IsAir || r.Def.Move == MoveKind.Hover || r.Brain == null || r.Sinking) { _minded.Remove(r); continue; }
                bool was = _minded.Contains(r); float dry = SecondsDry(r.Position);
                if (was) { bool way = lead != null && !lead.IsAir && lead.Def.Move != MoveKind.Hover ? World.I.Nav.FindPath(r.Position, lead.Position, r.Def.Move, r.Def.Radius, _path) : lead != null && SecondsDry(lead.Position) > 14 && _map.DepthAt(lead.Position) < 0.2f && World.I.Nav.FindPath(r.Position, lead.Position, r.Def.Move, r.Def.Radius, _path); if (way && (dry > 9 || r.Brain.Arrived)) { _minded.Remove(r); r.Brain.SetOrder(new Order { Kind = OrderKind.Idle }); } else if (r.Brain.Arrived && dry < 16 && SafeGround(r, 45, out var on)) r.Brain.SetOrder(Order.MoveTo(on)); continue; }
                if (dry > 11) continue; bool found = SafeGround(r, 45, out var p); if ((p - r.Position).sqrMagnitude < 4) continue; r.Brain.SetOrder(Order.MoveTo(p)); _minded.Add(r); if (found) CutOff?.Invoke(r);
            }
        }

        // ---- things that float ----
        class Drifter { public Prop P; public float Draft, Phase, Turn, Creak; public Vector2 Pull, V; public Material Body, Shadow; public Transform Hull; public bool Up; public Action OnLift; }
        readonly List<Drifter> _drift = new List<Drifter>(); float _settle, _probe; static readonly int FloatId = Shader.PropertyToID("_Float");
        /// <summary>
        /// Let a prop lift off the bottom once the water round it is `draft` deep, then drift at up to `pull` units a second.
        /// It grounds again in the shallows, goes round other scenery, and its footprint follows it, so it can close a road. Returns the prop.
        /// </summary>
        public Prop Float(Prop p, float draft, Vector2 pull, Action lifted = null)
        {
            if (p == null) return null; var r = p.GetComponentsInChildren<MeshRenderer>(); if (r.Length == 0) return p; var d = new Drifter { P = p, Draft = Mathf.Max(0.1f, draft), Pull = pull, Phase = Random.value * 9, Hull = r[0].transform, OnLift = lifted };
            // A private copy of the picture's material: how deep it sits is per hull, everything else stays shared.
            d.Body = new Material(r[0].sharedMaterial); r[0].sharedMaterial = d.Body; if (r.Length > 1 && r[1].sharedMaterial != null) { d.Shadow = new Material(r[1].sharedMaterial); r[1].sharedMaterial = d.Shadow; } _drift.Add(d); return p;
        }
        /// <summary>Change where a floating prop is pulled, e.g. at the turn of the tide.</summary>
        public void Pull(Prop p, Vector2 pull) { foreach (var d in _drift) if (d.P == p) d.Pull = pull; }
        public bool IsAfloat(Prop p) { foreach (var d in _drift) if (d.P == p) return d.Up; return false; }

        void TickDrift(float dt)
        {
            bool settle = (_settle -= dt) <= 0, probe = (_probe -= dt) <= 0; if (settle) _settle = 1.1f; if (probe) _probe = 0.22f; float now = Time.time;
            for (int i = _drift.Count - 1; i >= 0; i--)
            {
                var d = _drift[i]; if (d.P == null || d.P.Destroyed) { Destroy(d.Body); Destroy(d.Shadow); _drift.RemoveAt(i); continue; } Vector2 at = d.P.Position; float depth = _map.DepthAt(at); bool up = depth > d.Draft;
                if (up && !d.Up) { Fx.Play("bubbles", at, 0, 1.4f); Fx.Play("splash_big", at, 0, Mathf.Clamp(d.P.Reach * 0.4f, 0.8f, 2.4f)); AudioDirector.Play("impact_metal", at); AudioDirector.Play("bump", at); d.OnLift?.Invoke(); d.OnLift = null; } d.Up = up;
                float sit = depth <= 0.01f ? 0 : 1 - Mathf.Min(depth, d.Draft) / depth; d.Body.SetFloat(FloatId, sit); if (d.Shadow != null) d.Shadow.SetFloat(FloatId, sit);
                if (probe) { Vector2 want = up ? d.Pull + World.I.Ambience.Wind * 0.02f + Proj.Dir(now * 11 + d.Phase * 40) * 0.07f : Vector2.zero; if (up && !Clear(d, at, want)) { Vector2 side = new Vector2(-want.y, want.x); want = Clear(d, at, side) ? side * 0.7f : Clear(d, at, -side) ? -side * 0.7f : Vector2.zero; } d.Turn = want.x; d.V = Vector2.Lerp(d.V, want, 0.16f); if (!up) d.V *= 0.6f; }
                if (d.V.sqrMagnitude > 1e-4f) { d.P.MoveTo(at + d.V * dt, settle); if (up && (d.Creak -= dt) <= 0) { d.Creak = Random.Range(5f, 12f); Fx.Decal("wake", at - d.V.normalized * d.P.Reach * 0.7f, Proj.Heading(d.V), d.P.Reach * 0.3f, 2); if (Random.value < 0.4f) AudioDirector.Play("impact_metal", at, 0.35f, 0.3f); } }
                if (up) { float s = now * 0.8f + d.Phase; d.Hull.localPosition = new Vector3(Mathf.Sin(s * 0.61f) * 0.05f, Mathf.Sin(s) * 0.09f, 0); d.Hull.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(s * 0.83f) * 1.3f); }
            }
        }
        bool Clear(Drifter d, Vector2 at, Vector2 v)
        {
            if (v.sqrMagnitude < 1e-4f) return true; Vector2 n = v.normalized, side = new Vector2(-n.y, n.x); float r = d.P.Reach * 0.85f; for (int k = -1; k <= 1; k++) { Vector2 p = at + n * (r + 1.2f) + side * (k * r * 0.45f); if (!_map.InBounds(p, 4) || _map.DepthAt(p) < d.Draft * 0.55f) return false; var o = World.I.PropAt(p); if (o != null && o != d.P) return false; } return true;
        }

        // ---- the line the sea will reach ----
        Mesh _line; Material _lineMat; MeshRenderer _lineR; float _ahead, _drawn = float.NaN, _lineWait, _lineA; readonly List<Vector3> _lv = new List<Vector3>(); readonly List<Vector2> _lu = new List<Vector2>(); readonly List<Color> _lc = new List<Color>(); readonly List<int> _li = new List<int>();
        /// <summary>Show on the ground where the sea will stand in `seconds`. Zero rubs the line out. It moves as the timetable does.</summary>
        public void MarkLine(float seconds) { _ahead = seconds; _lineWait = 0; _markAt = float.NaN; }
        /// <summary>Show the line at a level of your choosing, booked or not, for as long as the sea is below it.</summary>
        public void MarkAt(float level) { _markAt = level; _lineWait = 0; } float _markAt = float.NaN;
        void TickLine(float dt)
        {
            bool fix = !float.IsNaN(_markAt); float to = fix ? _markAt : _ahead > 0 ? PeakIn(_ahead) : Level; bool on = (fix || _ahead > 0) && to > Level + 0.03f; if (_lineR == null && !on) return; _lineA = Mathf.MoveTowards(_lineA, on ? 1 : 0, dt * 0.8f);
            if (on && (_lineWait -= dt) <= 0 && !(Mathf.Abs(to - _drawn) < 0.04f)) { _lineWait = 1.5f; _drawn = to; DrawLine(to); }
            if (_lineR != null) { _lineR.enabled = _lineA > 0.01f; _lineMat.SetColor("_Color", new Color(1, 1, 1, _lineA * (0.75f + 0.25f * Mathf.Sin(Time.time * 2.4f)))); }
        }
        void DrawLine(float level)
        {
            if (_line == null)
            {
                _line = new Mesh { name = "High-water line", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 }; var go = new GameObject("High-water line"); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>().sharedMesh = _line; _lineR = go.AddComponent<MeshRenderer>(); _lineMat = new Material(Proc.Unlit) { name = "High-water line", mainTexture = Proc.Make("tideline", 64, 16, 64, (x, y) => new Color(1, 1, 1, Mathf.Clamp01(1.15f - Mathf.Abs(y) * 9) * Mathf.Clamp01((0.5f - Mathf.Abs(x)) * 9) * (0.55f + 0.45f * Mathf.PerlinNoise(x * 13 + 5, y * 40 + 3)))).texture }; _lineR.sharedMaterial = _lineMat; _lineR.sortingLayerName = Layers.Decal; _lineR.sortingOrder = 860;
            }
            _lv.Clear(); _lu.Clear(); _lc.Clear(); _li.Clear(); int w = _map.W, h = _map.H;
            for (int y = 2; y < h - 2; y++) for (int x = 2; x < w - 2; x++)
            {
                float a = _map.VertexHeight(x, y) - level, b = _map.VertexHeight(x + 1, y) - level, c = _map.VertexHeight(x + 1, y + 1) - level, d = _map.VertexHeight(x, y + 1) - level; int key = (a > 0 ? 1 : 0) | (b > 0 ? 2 : 0) | (c > 0 ? 4 : 0) | (d > 0 ? 8 : 0); if (key == 0 || key == 15 || ((x + y) & 1) == 0 || _map.Blocked[y * w + x] > 0) continue;
                // One dash per cell: between the two sides of the square the level crosses.
                Vector2 p0 = default, p1 = default; int n = 0; if (a > 0 != b > 0) { p0 = new Vector2(x + a / (a - b), y); n++; } if (b > 0 != c > 0) { var q = new Vector2(x + 1, y + b / (b - c)); if (n++ == 0) p0 = q; else p1 = q; } if (d > 0 != c > 0) { var q = new Vector2(x + d / (d - c), y + 1); if (n++ == 0) p0 = q; else p1 = q; } if (a > 0 != d > 0) { var q = new Vector2(x, y + a / (a - d)); if (n++ == 0) p0 = q; else p1 = q; } if (n != 2) continue;
                Vector2 m = (p0 + p1) * 0.5f, dir = p1 - p0; if (dir.sqrMagnitude < 0.04f) continue; dir = dir.normalized * 0.42f; Vector2 s = new Vector2(-dir.y, dir.x).normalized * 0.13f; int i = _lv.Count; _lv.Add(m - dir - s); _lv.Add(m - dir + s); _lv.Add(m + dir + s); _lv.Add(m + dir - s); _lu.Add(new Vector2(0, 0)); _lu.Add(new Vector2(0, 1)); _lu.Add(new Vector2(1, 1)); _lu.Add(new Vector2(1, 0)); var col = new Color(1, 0.86f, 0.55f, 0.85f); for (int k = 0; k < 4; k++) _lc.Add(col); _li.Add(i); _li.Add(i + 1); _li.Add(i + 2); _li.Add(i); _li.Add(i + 2); _li.Add(i + 3);
            }
            _line.Clear(); _line.SetVertices(_lv); _line.SetUVs(0, _lu); _line.SetColors(_lc); _line.SetTriangles(_li, 0); _line.RecalculateBounds();
        }

        // ---- the edge of a fast rise ----
        float _front;
        /// <summary>A quick rise throws spray along its edge, and rumbles when it runs close to the camera.</summary>
        void TickFront(float dt)
        {
            float rate = Rate; if (rate < 0.035f || (_front -= dt) > 0 || CameraRig.I == null) return; _front = Mathf.Lerp(0.22f, 0.05f, Mathf.InverseLerp(0.035f, 0.15f, rate)); var v = CameraRig.I.View; float level = Level;
            for (int tries = 0; tries < 10; tries++)
            {
                Vector2 p = new Vector2(Random.Range(v.xMin, v.xMax), Random.Range(v.yMin, v.yMax)); if (!_map.InBounds(p, 2)) continue; float h = _map.HeightAt(p); if (h > level + 0.02f || h < level - 0.14f || _map.CellSlope((int)p.x, (int)p.y) > 0.5f) continue;
                Vector2 up = new Vector2(_map.HeightAt(p + Vector2.right) - _map.HeightAt(p - Vector2.right), _map.HeightAt(p + Vector2.up) - _map.HeightAt(p - Vector2.up)); float k = Mathf.InverseLerp(0.03f, 0.14f, rate); Fx.Play("spray", p, Proj.Heading(up), 0.8f + k); if (Random.value < 0.4f) Fx.Play("splash_small", p, 0, 0.9f + k * 0.8f); if (Random.value < 0.14f) AudioDirector.Play("splash_large", p, 0.35f + 0.4f * k); if (rate > 0.08f) Fx.Shake(0.015f + 0.03f * k, v.center); break;
            }
        }
    }
}
