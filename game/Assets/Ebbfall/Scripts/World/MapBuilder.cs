using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Deterministic drawing API used by missions to author battlefields in code. Everything is in world units,
    /// origin bottom-left. Later calls draw over earlier ones. Heights: 0 is the flats, negative is a basin
    /// (floods first when water rises), 2+ with a narrow edge becomes an impassable cliff.
    /// </summary>
    public class MapBuilder
    {
        public MapData Map { get; private set; }
        System.Random _rng;

        public MapBuilder Size(int w, int h, int seed) { Map = new MapData(w, h, seed); _rng = new System.Random(seed); return this; }
        public float Rand(float a, float b) => a + (float)_rng.NextDouble() * (b - a);

        public MapBuilder Base(Surface s, float height = 0)
        {
            for (int i = 0; i < Map.Surface.Length; i++) Map.Surface[i] = (byte)s;
            for (int i = 0; i < Map.Height.Length; i++) Map.Height[i] = height;
            return this;
        }

        /// <summary>Gentle rolling relief. Keep amplitude under ~0.5 so it never becomes a cliff.</summary>
        public MapBuilder Dunes(float amplitude, float scale)
        {
            float ox = Map.Seed * 13.37f % 1000, oy = Map.Seed * 7.77f % 1000;
            return EachVertex((p, h) => h + (Mathf.PerlinNoise(ox + p.x / scale, oy + p.y / scale) + 0.5f * Mathf.PerlinNoise(oy + p.x * 2.1f / scale, ox + p.y * 2.1f / scale) - 0.75f) * amplitude);
        }

        /// <summary>Ellipse of terrain moved toward `height`. `edge` is the width of the slope in units.</summary>
        public MapBuilder Ellipse(Vector2 c, float rx, float ry, float height, float edge)
            => EachVertex((p, h) =>
            {
                float dx = (p.x - c.x) / rx, dy = (p.y - c.y) / ry; float d = Mathf.Sqrt(dx * dx + dy * dy);
                float dist = (d - 1) * Mathf.Min(rx, ry) + Wobble(p) * Mathf.Min(edge, 3f) * 0.6f;
                return Mathf.Lerp(height, h, Smooth(dist / Mathf.Max(0.01f, edge)));
            });

        /// <summary>Polygon of terrain moved toward `height`.</summary>
        public MapBuilder Poly(Vector2[] poly, float height, float edge, Surface? surface = null)
        {
            EachVertex((p, h) => Mathf.Lerp(height, h, Smooth((SignedDistance(poly, p) + Wobble(p) * Mathf.Min(edge, 3f) * 0.6f) / Mathf.Max(0.01f, edge))));
            if (surface.HasValue) PaintPoly(poly, surface.Value);
            return this;
        }

        /// <summary>Raised or sunken band along a polyline: ridges (height &gt; 0) and channels (height &lt; 0).</summary>
        public MapBuilder Band(Vector2[] line, float width, float height, float edge)
            => EachVertex((p, h) =>
            {
                float dist = DistanceToLine(line, p, out _) - width * 0.5f + Wobble(p) * Mathf.Min(edge, 3f) * 0.6f;
                return Mathf.Lerp(height, h, Smooth(dist / Mathf.Max(0.01f, edge)));
            });

        /// <summary>Road or causeway: paints the surface and eases height along the line so vehicles can always drive it.</summary>
        public MapBuilder Road(Vector2[] line, float width, Surface s = Surface.Road, bool smooth = true, float? height = null)
        {
            if (smooth || height.HasValue)
            {
                var hs = new float[line.Length];
                for (int i = 0; i < line.Length; i++) hs[i] = height ?? Map.HeightAt(line[i]);
                EachVertex((p, h) =>
                {
                    float dist = DistanceToLine(line, p, out float t) - width * 0.5f;
                    int seg = Mathf.Clamp((int)t, 0, line.Length - 2);
                    float target = Mathf.Lerp(hs[seg], hs[seg + 1], t - seg);
                    return Mathf.Lerp(target, h, Smooth(dist / 2.5f));
                });
            }
            return EachCell((p, cur) => DistanceToLine(line, p, out _) <= width * 0.5f + Wobble(p) * 0.35f ? s : cur);
        }

        public MapBuilder Paint(Vector2 c, float radius, Surface s) => EachCell((p, cur) => (p - c).magnitude + Wobble(p) * 1.5f <= radius ? s : cur);
        public MapBuilder PaintPoly(Vector2[] poly, Surface s) => EachCell((p, cur) => SignedDistance(poly, p) + Wobble(p) <= 0 ? s : cur);
        /// <summary>Patches of a surface driven by noise. coverage 0..1.</summary>
        public MapBuilder Patches(Surface s, float scale, float coverage, int salt = 0)
        {
            float ox = (Map.Seed + salt * 91) * 3.17f % 1000, oy = (Map.Seed + salt * 17) * 5.91f % 1000;
            return EachCell((p, cur) => cur != Surface.Road && cur != Surface.Deck && Mathf.PerlinNoise(ox + p.x / scale, oy + p.y / scale) < coverage ? s : cur);
        }

        public MapBuilder Water(float level) { Map.WaterLevel = level; return this; }

        /// <summary>Cliff rim around the whole map so the play area has a natural edge.</summary>
        public MapBuilder Rim(float width = 5, float height = 4)
            => EachVertex((p, h) =>
            {
                float d = Mathf.Min(Mathf.Min(p.x, p.y), Mathf.Min(Map.W - p.x, Map.H - p.y)) + Wobble(p) * 2f;
                return Mathf.Lerp(height, h, Smooth((d - width) / 2.5f));
            });

        public MapBuilder Prop(string id, float x, float y, float rot = 0, string tag = null, int variant = -1)
        {
            Map.Props.Add(new PropPlacement { Id = id, Pos = new Vector2(x, y), Rot = rot, Tag = tag, Variant = variant });
            return this;
        }

        /// <summary>Random props in a circle, skipping roads, decks, cliffs, deep water, named points/zones' centres and other props.</summary>
        public MapBuilder Scatter(string[] ids, Vector2 c, float radius, int count, float spacing = 2f)
        {
            for (int n = 0, tries = 0; n < count && tries < count * 12; tries++)
            {
                float a = Rand(0, Mathf.PI * 2), r = Mathf.Sqrt(Rand(0, 1)) * radius;
                var p = c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
                if (!Map.InBounds(p, 2)) continue;
                var s = Map.SurfaceAt(p); if (s == Surface.Road || s == Surface.Deck) continue;
                if (Map.CellSlope((int)p.x, (int)p.y) > 0.6f || Map.DepthAt(p) > 0.3f) continue;
                if (Map.Props.Exists(q => (q.Pos - p).sqrMagnitude < spacing * spacing)) continue;
                bool near = false; foreach (var v in Map.Points.Values) if ((v - p).sqrMagnitude < 9) { near = true; break; }
                if (near) continue;
                Prop(ids[_rng.Next(ids.Length)], p.x, p.y, Rand(0, 360)); n++;
            }
            return this;
        }
        public MapBuilder ScatterAll(string[] ids, int count, float spacing = 2f) => Scatter(ids, new Vector2(Map.W, Map.H) * 0.5f, Mathf.Max(Map.W, Map.H) * 0.7f, count, spacing);

        public MapBuilder Zone(string name, float x, float y, float radius) { Map.Zones[name] = new MapZone { Name = name, Center = new Vector2(x, y), Radius = radius }; return this; }
        public MapBuilder Point(string name, float x, float y) { Map.Points[name] = new Vector2(x, y); return this; }
        public MapBuilder Path(string name, params Vector2[] pts) { Map.Paths[name] = pts; return this; }

        // ---- helpers ----
        public MapBuilder EachVertex(Func<Vector2, float, float> f)
        {
            for (int y = 0; y <= Map.H; y++) for (int x = 0; x <= Map.W; x++) { int i = y * (Map.W + 1) + x; Map.Height[i] = f(new Vector2(x, y), Map.Height[i]); }
            return this;
        }
        public MapBuilder EachCell(Func<Vector2, Surface, Surface> f)
        {
            for (int y = 0; y < Map.H; y++) for (int x = 0; x < Map.W; x++) { int i = y * Map.W + x; Map.Surface[i] = (byte)f(new Vector2(x + 0.5f, y + 0.5f), (Surface)Map.Surface[i]); }
            return this;
        }
        float Wobble(Vector2 p) => (Mathf.PerlinNoise(p.x * 0.23f + Map.Seed % 97, p.y * 0.23f + 31.7f) - 0.5f) * 2f;
        static float Smooth(float t) { t = Mathf.Clamp01(t); return t * t * (3 - 2 * t); }

        public static float DistanceToLine(Vector2[] line, Vector2 p, out float t)
        {
            float best = float.MaxValue; t = 0;
            for (int i = 0; i < line.Length - 1; i++)
            {
                Vector2 a = line[i], ab = line[i + 1] - a; float u = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(1e-5f, ab.sqrMagnitude));
                float d = (a + ab * u - p).magnitude; if (d < best) { best = d; t = i + u; }
            }
            return best;
        }
        /// <summary>Negative inside the polygon.</summary>
        public static float SignedDistance(Vector2[] poly, Vector2 p)
        {
            bool inside = false; float best = float.MaxValue;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
            {
                Vector2 a = poly[i], b = poly[j];
                if ((a.y > p.y) != (b.y > p.y) && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) inside = !inside;
                Vector2 ab = b - a; float u = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(1e-5f, ab.sqrMagnitude));
                best = Mathf.Min(best, (a + ab * u - p).magnitude);
            }
            return inside ? -best : best;
        }
    }
}
