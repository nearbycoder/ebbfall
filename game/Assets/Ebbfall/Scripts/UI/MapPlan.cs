using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The plan of the ground for a briefing, chalked on the ship's side: contour lines, hatched cliffs, roads in yellow chalk and water in blue. Drawn
    /// straight from MapData, so it is always true to the mission. The picture is chalk on nothing, without a border, and thins out at its edges.
    /// </summary>
    public class MapPlan
    {
        public readonly Texture2D Texture; public readonly MapData Map;
        static readonly Color White = new Color(0.97f, 0.96f, 0.90f), Road = new Color(1, 0.83f, 0.46f), Sea = new Color(0.62f, 0.90f, 0.88f);

        /// <summary>Runs the mission's map recipe without creating a world. Returns null if the recipe needs a live mission.</summary>
        public static MapPlan For(MissionDef def, int size = 480)
        {
            if (def?.Create == null) return null;
            try { var b = new MapBuilder(); def.Create().BuildMap(b); return new MapPlan(b.Map, size); }
            catch (Exception e) { Debug.LogWarning("No plan for " + def.Id + ": " + e.Message); return null; }
        }

        public MapPlan(MapData map, int size)
        {
            Map = map; float k = (float)size / Mathf.Max(map.W, map.H), lvl = map.WaterLevel; int w = Mathf.RoundToInt(map.W * k), h = Mathf.RoundToInt(map.H * k); var hs = new float[(w + 1) * (h + 1)]; var px = new Color32[w * h];
            for (int y = 0, i = 0; y <= h; y++) for (int x = 0; x <= w; x++, i++) hs[i] = Smooth(map, x / k, y / k);
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++)
            {
                int i = y * (w + 1) + x; float a = hs[i], gx = (hs[i + 1] - a) * k, gy = (hs[i + w + 1] - a) * k, g = Mathf.Sqrt(gx * gx + gy * gy) + 1e-5f, pix = g / k, mx = (x + 0.5f) / k, my = (y + 0.5f) / k, d = lvl - a, ink = 0; Color c = White; bool wet = lvl > -5 && d > 0;
                float steep = Mathf.Clamp01((g - MapData.CliffSlope * 0.7f) / (MapData.CliffSlope * 0.5f)); ink = Mathf.Max(Line(a, 2f, pix) * 0.80f, Line(a, 1f, pix) * 0.30f) * (wet ? 0.35f : 1);
                // Cliffs are hatched.
                if (steep > 0) { ink = Mathf.Max(ink * (1 - steep * 0.6f), steep * (Mathf.Repeat(x * 0.8f + y * 0.6f, 8) < 2.2f ? 0.85f : 0.10f)); }
                float road = RoadAt(map, mx, my); if (road > 0.06f) { float edge = Mathf.Clamp01(1 - Mathf.Abs(road - 0.5f) * 5.2f); float r = Mathf.Max(edge * 0.95f, road > 0.5f ? 0.20f : 0); if (r > ink) { ink = r; c = Road; } }
                if (wet) { float row = Mathf.Repeat(y + Mathf.Sin(x * 0.11f + y * 0.05f) * 2.4f, 9), dash = Mathf.Sin(x * 0.09f + Mathf.Floor(y / 9f) * 2.1f); float s = row < 1.9f && dash > -0.25f ? 0.62f : 0.07f; if (s > ink) { ink = s; c = Sea; } } if (lvl > -5) { float shore = Mathf.Clamp01(1.9f - Mathf.Abs(d) / pix); if (shore * 0.95f > ink) { ink = shore * 0.95f; c = Sea; } }
                int cell = Mathf.Min((int)my, map.H - 1) * map.W + Mathf.Min((int)mx, map.W - 1); if (map.Blocked[cell] > 0) { float ox = mx - (int)mx - 0.5f, oy = my - (int)my - 0.5f; if (ox * ox + oy * oy < 0.08f) ink = Mathf.Max(ink, 0.55f); }
                // Chalk skips on rough plate, and the hand lifts towards the edge of the plan.
                float tooth = Mathf.PerlinNoise(x * 0.83f, y * 0.83f) * 0.6f + Mathf.PerlinNoise(x * 0.21f + 40, y * 0.21f) * 0.6f, u = Mathf.Min(x, w - 1 - x) / (w * 0.10f), v = Mathf.Min(y, h - 1 - y) / (h * 0.10f), rim = Mathf.Clamp01(Mathf.Min(u, v) * 1.25f - 0.22f + (tooth - 0.5f) * 0.7f); c.a = Mathf.Clamp01(ink * Mathf.Clamp01(tooth * 1.5f + 0.12f)) * rim; px[y * w + x] = c;
            }
            Texture = new Texture2D(w, h, TextureFormat.RGBA32, false) { name = "MapPlan", wrapMode = TextureWrapMode.Clamp }; Texture.SetPixels32(px); Texture.Apply(false, true);
        }
        static float Bell(float t) { t = Mathf.Abs(t); return t < 0.5f ? 0.75f - t * t : t < 1.5f ? 0.5f * (1.5f - t) * (1.5f - t) : 0; }
        /// <summary>Height through a rounded 3x3 filter, so contours come out as curves and not as map cells.</summary>
        static float Smooth(MapData m, float x, float y)
        {
            int cx = Mathf.RoundToInt(x), cy = Mathf.RoundToInt(y); float v = 0; for (int j = -1; j <= 1; j++) { float wy = Bell(y - cy - j); for (int i = -1; i <= 1; i++) v += m.VertexHeight(cx + i, cy + j) * wy * Bell(x - cx - i); } return v;
        }
        /// <summary>How much of the ground around a point is road or deck, 0..1.</summary>
        static float RoadAt(MapData m, float x, float y)
        {
            int cx = (int)x, cy = (int)y; float fx = x - cx - 0.5f, fy = y - cy - 0.5f, v = 0; for (int j = -1; j <= 1; j++) { float wy = Bell(fy - j); int yy = Mathf.Clamp(cy + j, 0, m.H - 1); for (int i = -1; i <= 1; i++) { int s = m.Surface[yy * m.W + Mathf.Clamp(cx + i, 0, m.W - 1)]; if (s == (int)Surface.Road || s == (int)Surface.Deck) v += wy * Bell(fx - i); } } return v;
        }
        static float Line(float h, float step, float pix) { float f = Mathf.Abs(Mathf.Repeat(h + step * 0.5f, step) - step * 0.5f); return Mathf.Clamp01(1.35f - f / pix); }
        public void Dispose() { if (Texture != null) UnityEngine.Object.Destroy(Texture); }
    }

    /// <summary>The chalked plan on a page, drawn from the left like a hand would, with a cross where the crew starts.</summary>
    public class ChalkPlan : SeaThing
    {
        readonly MapPlan _p; readonly float _s; readonly Vector2? _start; readonly SeaText _t = new SeaText(); readonly SeaPen.Brush _b = new SeaPen.Brush { Colour = SeaPaint.Amber }; float _on, _wait;
        public ChalkPlan(MapPlan plan, float size, float wait) { _p = plan; _s = size; _wait = wait; _start = plan.Map.Points.TryGetValue("start", out var s) ? s : (Vector2?)null; Fix(size, size); style.rotate = new Rotate(-1.2f); _t.Set("Start", 40, SeaFace.Stencil); }
        protected override void Shown() => _t.Set("Start", 40, SeaFace.Stencil);
        protected override bool Step(float dt) { if (_on >= 1) return false; if ((_wait -= dt) > 0) return false; _on = Mathf.Min(1, _on + dt / 0.9f); return true; }
        protected override void Paint(SeaPen pen)
        {
            if (_on <= 0) return; float max = Mathf.Max(_p.Map.W, _p.Map.H), w = _s * _p.Map.W / max, h = _s * _p.Map.H / max, x = (_s - w) * 0.5f, y = (_s - h) * 0.5f; pen.Expose = 0.25f; pen.Image(_p.Texture, new Rect(0, 0, _on, 1), x, y, w * _on, h, 0, 0, 0); pen.Reset();
            if (!_start.HasValue || _on < 1) return; float sx = x + _start.Value.x / _p.Map.W * w, sy = y + h - _start.Value.y / _p.Map.H * h; pen.Pool(sx, sy, 60, 60, new Color(0.02f, 0.02f, 0.02f), 0.55f); pen.Stroke(sx - 17, sy - 17, 48, 8, SeaPaint.Amber, 1, Mathf.PI * 0.25f); pen.Stroke(sx - 17, sy + 17, 48, 8, SeaPaint.Amber, 1, -Mathf.PI * 0.25f); pen.Text(_t, Mathf.Clamp(sx - _t.Width * 0.5f, 0, _s - _t.Width), sy > _s * 0.78f ? sy - 66 : sy + 22, _b);
        }
    }
}
