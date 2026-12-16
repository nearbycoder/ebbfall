using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Lines and graded roads for maps with real relief: canyons, cuttings, embankments.</summary>
    public static class Carve
    {
        /// <summary>Smooth curve through the points, one point about every `step` units.</summary>
        public static Vector2[] Curve(float step, params Vector2[] p)
        {
            var l = new List<Vector2> { p[0] }; for (int i = 0; i < p.Length - 1; i++)
            {
                Vector2 a = p[Mathf.Max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Mathf.Min(p.Length - 1, i + 2)]; int n = Mathf.Max(1, Mathf.RoundToInt((c - b).magnitude / step));
                for (int k = 1; k <= n; k++) { float t = k / (float)n, t2 = t * t, t3 = t2 * t; l.Add(0.5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3)); }
            }
            return l.ToArray();
        }
        /// <summary>The same line moved `left` units to the left of its direction.</summary>
        public static Vector2[] Shift(Vector2[] line, float left) { var r = new Vector2[line.Length]; for (int i = 0; i < r.Length; i++) { Vector2 d = (line[Mathf.Min(i + 1, r.Length - 1)] - line[Mathf.Max(0, i - 1)]).normalized; r[i] = line[i] + new Vector2(-d.y, d.x) * left; } return r; }
        public static float Length(Vector2[] l) { float s = 0; for (int i = 1; i < l.Length; i++) s += (l[i] - l[i - 1]).magnitude; return s; }
        /// <summary>The place `along` units down a line and `left` units to the left of it, with the heading there.</summary>
        public static Vector2 Spot(Vector2[] line, float along, float left, out float heading)
        {
            for (int i = 1; ; i++) { float d = (line[i] - line[i - 1]).magnitude; if (along <= d || i == line.Length - 1) { Vector2 n = (line[i] - line[i - 1]) / Mathf.Max(0.001f, d); heading = Proj.Heading(n); return line[i - 1] + n * along + new Vector2(-n.y, n.x) * left; } along -= d; }
        }
        /// <summary>
        /// A road that keeps its own grade: it is averaged out along its length, cut through high ground and banked up across gullies,
        /// with steep shoulders. Give `heights` (one per point) to choose the grade yourself.
        /// </summary>
        public static MapBuilder Grade(this MapBuilder b, Vector2[] line, float width, Surface s, float[] heights = null, float shoulder = 2, int smooth = 14)
        {
            var hs = heights; if (hs == null) { hs = new float[line.Length]; for (int i = 0; i < line.Length; i++) hs[i] = b.Map.HeightAt(line[i]); for (int pass = 0; pass < smooth; pass++) for (int i = 1; i < line.Length - 1; i++) hs[i] = Mathf.Lerp(hs[i], (hs[i - 1] + hs[i + 1]) * 0.5f, 0.6f); }
            b.EachVertex((p, h) => { float d = MapBuilder.DistanceToLine(line, p, out float t) - width * 0.5f; if (d > shoulder) return h; int i = Mathf.Min((int)t, line.Length - 2); return Mathf.Lerp(Mathf.Lerp(hs[i], hs[i + 1], t - i), h, Ease((d - 0.4f) / (shoulder - 0.4f))); });
            return b.Road(line, width, s, false);
        }
        /// <summary>One prop every `step` units beside a line, skipping places already taken.</summary>
        public static MapBuilder Beside(this MapBuilder b, string id, Vector2[] line, float step, float left, float from = 0, float to = 1e4f, string tag = null, float room = 2.5f, float rot = 0)
        {
            float len = Mathf.Min(Length(line), to); for (float d = from; d <= len; d += step) { var p = Spot(line, d, left, out float h); if (b.Map.InBounds(p, 2) && !b.Map.Props.Exists(q => (q.Pos - p).sqrMagnitude < room * room)) b.Prop(id, p.x, p.y, id.StartsWith("decal") ? h : rot + d * 37, tag); } return b;
        }
        /// <summary>Four-unit tiles in a row (walls, pipes), outer ends at x0 and x1.</summary>
        public static MapBuilder TilesH(this MapBuilder b, string id, float x0, float x1, float y, string tag = null) { int n = Mathf.Max(1, Mathf.RoundToInt((x1 - x0) / 4)); for (int i = 0; i < n; i++) b.Prop(id, x0 + 2 + i * 4, y, 0, tag, i); return b; }
        public static MapBuilder TilesV(this MapBuilder b, string id, float x, float y0, float y1, string tag = null) { int n = Mathf.Max(1, Mathf.RoundToInt((y1 - y0) / 4)); for (int i = n - 1; i >= 0; i--) b.Prop(id, x, y0 + 2 + i * 4, 0, tag, i); return b; }
        public static float Ease(float t) { t = Mathf.Clamp01(t); return t * t * (3 - 2 * t); }
        public static float Noise(float x, float y, float size, float salt) => Mathf.PerlinNoise(x / size + salt, y / size + salt * 1.7f);
    }

    /// <summary>
    /// Shuts every gap a small hull cannot fit. The path finder sends small rigs down passages one cell wide, but their hull is a
    /// little wider than that, so they push at the mouth for ever. Nothing that could be driven before is lost. Works itself out
    /// again whenever the ground changes: a prop breaks, the sea moves. Call it last in Prepare.
    /// </summary>
    public class Narrows : MonoBehaviour
    {
        readonly List<int> _shut = new List<int>(), _had = new List<int>(); bool[] _open; int _seen = -1; float _next;
        public int Count => _shut.Count;
        public static Narrows Close() { var n = new GameObject("narrows").AddComponent<Narrows>(); n.transform.SetParent(World.I.transform, false); n.Work(); return n; }
        void Update() { if (Time.time < _next) return; _next = Time.time + 0.5f; if (World.I != null && World.I.Nav.Version != _seen) Work(); }
        void Work()
        {
            var m = World.I.Map; int w = m.W, h = m.H; _open ??= new bool[w * h]; _had.Clear(); _had.AddRange(_shut); foreach (int i in _shut) if (m.Blocked[i] > 0) m.Blocked[i]--; _shut.Clear();
            for (int y = 0, i = 0; y < h; y++) for (int x = 0; x < w; x++, i++) _open[i] = m.CellPassable(x, y, MoveKind.Hover);
            for (int y = 1; y < h - 1; y++) for (int x = 1, i = y * w + 1; x < w - 1; x++, i++) if (_open[i] && !Roomy(i, w) && Ways(i, w) > 1) _shut.Add(i);
            int narrow = _shut.Count; foreach (int i in _shut) _open[i] = false;
            for (int k = 0; k < narrow * 4; k++) { int i = _shut[k / 4] + ((k & 3) == 0 ? 1 : (k & 3) == 1 ? -1 : (k & 3) == 2 ? w : -w), x = i % w, y = i / w; if (_open[i] && x > 0 && y > 0 && x < w - 1 && y < h - 1 && Ways(i, w) == 0) { _shut.Add(i); _open[i] = false; } }
            foreach (int i in _shut) if (m.Blocked[i] < 255) m.Blocked[i]++;
            bool same = _had.Count == _shut.Count; for (int k = 0; same && k < _had.Count; k++) same = _had[k] == _shut[k]; if (!same) World.I.Nav.Rebuild(); _seen = World.I.Nav.Version;
        }
        /// <summary>Part of at least one open two by two square: wide enough for the smallest hull.</summary>
        bool Roomy(int i, int w) => Square(i, w) || Square(i - 1, w) || Square(i - w, w) || Square(i - w - 1, w);
        bool Square(int i, int w) => _open[i] && _open[i + 1] && _open[i + w] && _open[i + w + 1];
        int Ways(int i, int w) => (_open[i - 1] ? 1 : 0) + (_open[i + 1] ? 1 : 0) + (_open[i - w] ? 1 : 0) + (_open[i + w] ? 1 : 0);
    }
}
