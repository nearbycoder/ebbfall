using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Small drawing helpers on top of MapBuilder for dressing a battlefield by hand.</summary>
    public static class Lay
    {
        public static Vector2 V(float x, float y) => new Vector2(x, y);
        /// <summary>A smooth curve through the given points, one point every `step` units. Use the result for Road, Band, Path and Ruts.</summary>
        public static Vector2[] Curve(float step, params Vector2[] p)
        {
            var l = new List<Vector2> { p[0] }; for (int i = 0; i < p.Length - 1; i++)
            {
                Vector2 a = p[Mathf.Max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Mathf.Min(p.Length - 1, i + 2)]; int n = Mathf.Max(1, Mathf.RoundToInt((c - b).magnitude / step));
                for (int k = 1; k <= n; k++) { float t = k / (float)n, t2 = t * t, t3 = t2 * t; l.Add(0.5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3)); }
            }
            return l.ToArray();
        }
        /// <summary>Tyre marks laid end to end along a line. `miss` is the share left out, so it looks driven rather than printed.</summary>
        public static MapBuilder Ruts(this MapBuilder b, Vector2[] line, float from = 0, float to = 1e4f, float miss = 0.12f, float wander = 0.35f)
        {
            float len = Convoy.Length(line); for (float d = Mathf.Max(2.5f, from); d < Mathf.Min(len - 2, to); d += 5.1f) { if (b.Rand(0, 1) < miss) continue; var p = Convoy.PointAt(line, d, out float h); p += Proj.Dir(h + 90) * b.Rand(-wander, wander); b.Prop("decal_tracks", p.x, p.y, h + b.Rand(-4, 4)); } return b;
        }
        /// <summary>Tiled pieces (walls, pipes, fences, walkways) from x to x2 at a fixed y, four units each. x and x2 are the outer ends.</summary>
        public static MapBuilder RowH(this MapBuilder b, string id, float x, float x2, float y, string tag = null) { int n = Mathf.Max(1, Mathf.RoundToInt((x2 - x) / 4)); for (int i = 0; i < n; i++) b.Prop(id, x + 2 + i * 4, y, 0, tag); return b; }
        public static MapBuilder RowV(this MapBuilder b, string id, float x, float y, float y2, string tag = null) { int n = Mathf.Max(1, Mathf.RoundToInt((y2 - y) / 4)); for (int i = n - 1; i >= 0; i--) b.Prop(id, x, y + 2 + i * 4, 0, tag); return b; }
        /// <summary>A slope from a to b, `width` wide: height h0 at a, h1 at b, with shoulders that fall away over `edge` units. Keep it under 0.5 a unit and anything can drive it.</summary>
        public static MapBuilder Ramp(this MapBuilder b, Vector2 a, Vector2 z, float width, float h0, float h1, float edge = 1.4f, Surface? s = null)
        {
            Vector2 d = z - a; float len = d.magnitude; d /= len; var n = new Vector2(-d.y, d.x); b.EachVertex((p, h) => { float t = Vector2.Dot(p - a, d), o = Mathf.Abs(Vector2.Dot(p - a, n)) - width * 0.5f, end = Mathf.Max(-t, t - len); float k = Mathf.Clamp01(1 - Mathf.Max(o, end * 2) / edge); return Mathf.Lerp(h, Mathf.Lerp(h0, h1, t / len), k * k * (3 - 2 * k)); });
            return s.HasValue ? b.EachCell((p, c) => { float t = Vector2.Dot(p - a, d); return t > -0.5f && t < len + 0.5f && Mathf.Abs(Vector2.Dot(p - a, n)) < width * 0.5f ? s.Value : c; }) : b;
        }
        /// <summary>A flat rectangle at one height with a crisp edge: platforms, yards, evaporation pans.</summary>
        public static MapBuilder Slab(this MapBuilder b, float x0, float y0, float x1, float y1, float height, float edge, Surface? s = null)
        {
            b.EachVertex((p, h) => { float o = Mathf.Max(Mathf.Max(x0 - p.x, p.x - x1), Mathf.Max(y0 - p.y, p.y - y1)), k = Mathf.Clamp01(1 - o / edge); return Mathf.Lerp(h, height, k * k * (3 - 2 * k)); });
            return s.HasValue ? b.EachCell((p, c) => p.x > x0 && p.x < x1 && p.y > y0 && p.y < y1 ? s.Value : c) : b;
        }
        /// <summary>One prop every `step` units along a line, each nudged a little, pushed `side` units to the left of the direction of travel.</summary>
        public static MapBuilder Along(this MapBuilder b, string id, Vector2[] line, float step, float side = 0, float jitter = 0, float from = 0, float to = 1e4f, string tag = null)
        {
            float len = Convoy.Length(line); for (float d = from; d <= Mathf.Min(len, to); d += step) { var p = Convoy.PointAt(line, d, out float h) + Proj.Dir(h + 90) * side; p += new Vector2(b.Rand(-jitter, jitter), b.Rand(-jitter, jitter)); if (b.Map.InBounds(p, 1.5f)) b.Prop(id, p.x, p.y, d * 37, tag); } return b;
        }
        /// <summary>Flat marks (decals) strewn in a circle, each at its own angle. They do not block and may overlap.</summary>
        public static MapBuilder Marks(this MapBuilder b, string id, Vector2 c, float radius, int count) { for (int i = 0; i < count; i++) { float a = b.Rand(0, 6.283f), r = Mathf.Sqrt(b.Rand(0, 1)) * radius; b.Prop(id, c.x + Mathf.Cos(a) * r, c.y + Mathf.Sin(a) * r, b.Rand(0, 360)); } return b; }
        /// <summary>Scatter that also keeps clear of a line (a road or a river bed) by `clear` units.</summary>
        public static MapBuilder Strew(this MapBuilder b, string[] ids, Vector2 c, float radius, int count, float spacing, Vector2[][] keepOff, float clear)
        {
            int before = b.Map.Props.Count; b.Scatter(ids, c, radius, count, spacing); for (int i = b.Map.Props.Count - 1; i >= before; i--) foreach (var l in keepOff) if (MapBuilder.DistanceToLine(l, b.Map.Props[i].Pos, out _) < clear) { b.Map.Props.RemoveAt(i); break; } return b;
        }
        /// <summary>Bury the rim of the map under uneven high ground: like Rim, but the edge wanders in and out by `wander` units so no straight border shows.</summary>
        public static MapBuilder Highlands(this MapBuilder b, float width = 7, float height = 3.6f, float wander = 9, Surface s = Surface.Rock)
        {
            var m = b.Map; float o = m.Seed * 3.1f % 100; float Edge(Vector2 p) { float n = Mathf.PerlinNoise(p.x / 17f + o, p.y / 17f + o) * 0.7f + Mathf.PerlinNoise(p.x / 6.5f + o, p.y / 6.5f) * 0.3f; return Mathf.Min(Mathf.Min(p.x, p.y), Mathf.Min(m.W - p.x, m.H - p.y)) - width - (n - 0.35f) * wander; }
            b.EachVertex((p, h) => { float t = Mathf.Clamp01(Edge(p) / 1.5f); return Mathf.Lerp(height + (Mathf.PerlinNoise(p.x / 5f, p.y / 5f) - 0.5f) * 0.5f, h, t * t * (3 - 2 * t)); }); return b.EachCell((p, cur) => Edge(p) < 0.6f ? s : cur);
        }
        /// <summary>Let everything with this tag catch the light until it is gone: see Prop.Beckon.</summary>
        public static void Beckon(string tag, bool on = true) { foreach (var p in World.I.Tagged(tag)) p.Beckon(on); }
        /// <summary>Quietly remove every prop with this tag, for Prepare: a retry finds the gate already open.</summary>
        public static void Gone(params string[] tags) { foreach (var tag in tags) foreach (var p in World.I.Tagged(tag).ToArray()) { World.I.Forget(p); Object.Destroy(p.gameObject); } World.I.PropsChanged(); }
        /// <summary>Break every prop with this tag, thrown outward from a point.</summary>
        public static void Blast(string tag, Vector2 from) { foreach (var p in World.I.Tagged(tag).ToArray()) p.TakeDamage(new DamageInfo { Amount = 9999, Kind = DamageKind.Explosive, Point = from, Direction = (p.Position - from).normalized }); }
        /// <summary>Words stencilled on the ground in worn road paint.</summary>
        public static void Stencil(string text, Vector2 at, float height, float turn = 0, float alpha = 0.5f) { var t = Painted.Text(World.I.transform, text, height, new Color(0.95f, 0.95f, 0.92f, alpha), "BigShouldersDisplay-Black", TextAnchor.MiddleCenter, Layers.Decal, 290); t.transform.position = at; t.transform.rotation = Quaternion.Euler(0, 0, turn); }
        /// <summary>Scrap lying about for the curious, worth `amount`. Skipped when the mission starts later than `stage`, so a retry does not pay twice.</summary>
        public static void Salvage(int stage, Vector2 at, int amount) { if (MissionDirector.I != null && MissionDirector.I.Stage <= stage) Battle.Ensure().Pickups.Drop(at, amount); }
    }
}
