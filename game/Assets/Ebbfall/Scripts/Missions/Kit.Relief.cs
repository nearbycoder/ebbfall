using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// More ways to draw a battlefield, on top of MapBuilder:
    /// <code>
    /// var road = Relief.Line(V(10, 8), V(30, 20), V(28, 44));              // a smooth line through the points
    /// b.Grade(road, new[] { -1.2f, 0.4f, 2f }, 5, Surface.Road);          // a road with its own heights (spread evenly along it), cut through whatever is there
    /// b.Scarp(line, 7, 2.2f, 1.4f);                                       // a rock ridge with cliffs on both sides
    /// b.Posts(road, "lamp_post", 9, 3.4f);                                // props beside a line, left and right in turn
    /// </code>
    /// </summary>
    public static class Relief
    {
        /// <summary>Catmull-Rom curve through the points, a step about every 2.5 units.</summary>
        public static Vector2[] Line(params Vector2[] p) => Lay.Curve(2.5f, p);
        /// <summary>The point a fraction of the way along a line.</summary>
        public static Vector2 At(Vector2[] line, float t01) { float len = Length(line) * Mathf.Clamp01(t01); for (int i = 1; i < line.Length; i++) { float d = (line[i] - line[i - 1]).magnitude; if (len <= d) return Vector2.Lerp(line[i - 1], line[i], len / Mathf.Max(1e-4f, d)); len -= d; } return line[line.Length - 1]; }
        public static float Length(Vector2[] line) { float s = 0; for (int i = 1; i < line.Length; i++) s += (line[i] - line[i - 1]).magnitude; return s; }
        /// <summary>One line after another, without the doubled point where they meet.</summary>
        public static Vector2[] Join(params Vector2[][] lines) { var l = new List<Vector2>(); foreach (var a in lines) foreach (var p in a) if (l.Count == 0 || (l[l.Count - 1] - p).sqrMagnitude > 0.5f) l.Add(p); return l.ToArray(); }
        public static Vector2[] Reverse(Vector2[] line) { var r = (Vector2[])line.Clone(); System.Array.Reverse(r); return r; }

        static float Smooth(float t) { t = Mathf.Clamp01(t); return t * t * (3 - 2 * t); }
        /// <summary>Distance to a line and how far along it (0..1) the nearest point is.</summary>
        static float Near(Vector2[] line, float[] at, Vector2 p, out float t01)
        {
            float best = 1e18f; t01 = 0; for (int i = 0; i < line.Length - 1; i++) { Vector2 a = line[i], ab = line[i + 1] - a; float q = Mathf.Max(1e-5f, ab.sqrMagnitude), u = Mathf.Clamp01(Vector2.Dot(p - a, ab) / q), dx = a.x + ab.x * u - p.x, dy = a.y + ab.y * u - p.y, d = dx * dx + dy * dy; if (d < best) { best = d; t01 = Mathf.Lerp(at[i], at[i + 1], u); } } return Mathf.Sqrt(best);
        }
        static float[] Stations(Vector2[] line) { var s = new float[line.Length]; float len = Mathf.Max(0.01f, Length(line)), at = 0; for (int i = 1; i < s.Length; i++) { at += (line[i] - line[i - 1]).magnitude; s[i] = at / len; } return s; }
        static Rect Box(Vector2[] line, float pad) { Vector2 a = line[0], b = line[0]; foreach (var p in line) { a = Vector2.Min(a, p); b = Vector2.Max(b, p); } return Rect.MinMaxRect(a.x - pad, a.y - pad, b.x + pad, b.y + pad); }

        /// <summary>
        /// Cut or bank a way along a line at given heights, spread evenly along it, blending into the land over `shoulder` units.
        /// Keep the climb under about 0.3 per unit and nothing can make it undrivable, whatever it crosses.
        /// </summary>
        public static MapBuilder Grade(this MapBuilder b, Vector2[] line, float[] heights, float width, Surface? s = null, float shoulder = 2.5f)
        {
            var at = Stations(line); var box = Box(line, width * 0.5f + shoulder + 1); float seed = b.Map.Seed % 97;
            b.EachVertex((p, h) =>
            {
                if (!box.Contains(p)) return h; float d = Near(line, at, p, out float t) - width * 0.5f; if (d >= shoulder) return h; float f = t * (heights.Length - 1); int i = Mathf.Min((int)f, heights.Length - 2); float y = heights.Length == 1 ? heights[0] : Mathf.Lerp(heights[i], heights[i + 1], Smooth(f - i) * 0.5f + (f - i) * 0.5f); return Mathf.Lerp(y, h, Smooth(d / shoulder));
            });
            if (s.HasValue) b.EachCell((p, cur) => box.Contains(p) && Near(line, at, p, out _) + (Mathf.PerlinNoise(p.x * 0.31f + seed, p.y * 0.31f) - 0.5f) * 1.1f <= width * 0.5f ? s.Value : cur); return b;
        }
        /// <summary>Rocky ridge: cliffs on both sides when the edge is narrower than about the height.</summary>
        public static MapBuilder Scarp(this MapBuilder b, Vector2[] line, float width, float height, float edge = 1.4f, Surface s = Surface.Rock)
        {
            var at = Stations(line); var box = Box(line, width * 0.5f + edge + 4); float seed = b.Map.Seed * 0.37f % 50;
            float W(Vector2 p) => (Mathf.PerlinNoise(p.x * 0.17f + seed, p.y * 0.17f + 9) - 0.5f) * 4.2f + (Mathf.PerlinNoise(p.x * 0.45f + 3, p.y * 0.45f + seed) - 0.5f) * 1.3f;
            b.EachVertex((p, h) => { if (!box.Contains(p)) return h; float d = Near(line, at, p, out _) - width * 0.5f + W(p); if (d >= edge) return h; float top = height + (Mathf.PerlinNoise(p.x * 0.11f + 7, p.y * 0.11f + seed) - 0.5f) * 0.7f; return Mathf.Max(h, Mathf.Lerp(top, h, Smooth(d / edge))); });
            return b.EachCell((p, cur) => box.Contains(p) && Near(line, at, p, out _) - width * 0.5f + W(p) <= edge + 0.4f ? s : cur);
        }
        /// <summary>Props beside a line every `gap` units, `off` units out, changing sides. Skips spots already taken.</summary>
        public static MapBuilder Posts(this MapBuilder b, Vector2[] line, string id, float gap, float off, string tag = null, bool bothSides = false, float start01 = 0.04f, float end01 = 0.97f)
        {
            float len = Length(line); int n = Mathf.Max(1, (int)(len * (end01 - start01) / gap)); for (int i = 0; i <= n; i++)
            {
                float t = Mathf.Lerp(start01, end01, i / (float)n); Vector2 p = At(line, t), q = At(line, Mathf.Min(1, t + 0.01f)), r = At(line, Mathf.Max(0, t - 0.01f)), d = (q - r).normalized, side = new Vector2(-d.y, d.x);
                for (int k = 0; k < (bothSides ? 2 : 1); k++) { Vector2 at = p + side * (off * ((i + k) % 2 == 0 ? 1 : -1)); if (Taken(b, at, 1.6f) || !b.Map.InBounds(at, 2)) continue; b.Prop(id, at.x, at.y, Proj.Heading(d), tag); }
            }
            return b;
        }
        public static bool Taken(MapBuilder b, Vector2 p, float room) => b.Map.Props.Exists(q => (q.Pos - p).sqrMagnitude < room * room);
    }
}
