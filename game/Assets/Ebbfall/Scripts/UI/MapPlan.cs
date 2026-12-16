using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The briefing's plan of the ground: the mission's own map, redrawn as a hand-coloured survey sheet with contour lines,
    /// cliff shading and depth-tinted water. Built straight from MapData, so it is always true to the mission.
    /// </summary>
    public class MapPlan
    {
        public readonly Texture2D Texture; public readonly MapData Map;
        static readonly Color[] Land = { Palette.Hex(0xE6D8BC), Palette.Hex(0xF4EEE1), Palette.Hex(0xD8C5A2), Palette.Hex(0xFBF6EA), Palette.Hex(0xBBA88A), Palette.Hex(0xD6A98A) };

        /// <summary>Runs the mission's map recipe without creating a world. Returns null if the recipe needs a live mission.</summary>
        public static MapPlan For(MissionDef def, int size = 640)
        {
            if (def?.Create == null) return null;
            try { var b = new MapBuilder(); def.Create().BuildMap(b); return new MapPlan(b.Map, size); }
            catch (Exception e) { Debug.LogWarning("No plan for " + def.Id + ": " + e.Message); return null; }
        }

        public MapPlan(MapData map, int size)
        {
            Map = map; float k = (float)size / Mathf.Max(map.W, map.H); int w = Mathf.RoundToInt(map.W * k), h = Mathf.RoundToInt(map.H * k); var hs = new float[(w + 1) * (h + 1)]; var px = new Color32[w * h];
            for (int y = 0, i = 0; y <= h; y++) for (int x = 0; x <= w; x++, i++) hs[i] = Smooth(map, x / k, y / k);
            float lvl = map.WaterLevel; Color ink = Palette.Ink; var share = new float[8];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++)
            {
                int i = y * (w + 1) + x; float a = hs[i], gx = (hs[i + 1] - a) * k, gy = (hs[i + w + 1] - a) * k, g = Mathf.Sqrt(gx * gx + gy * gy) + 1e-5f, pix = g / k, mx = (x + 0.5f) / k, my = (y + 0.5f) / k; int s = Ground(map, mx, my, share, out float lead); Color c = Land[s];
                if ((s == (int)Surface.Road || s == (int)Surface.Deck || share[(int)Surface.Road] > 0.2f) && lead < 0.16f) c = Color.Lerp(c, ink, 0.5f * (1 - lead / 0.16f));
                float lit = Mathf.Clamp((gx - gy) * 0.2f, -0.26f, 0.14f); c = new Color(c.r * (1 + lit), c.g * (1 + lit), c.b * (1 + lit));
                // Cliffs are hatched, denser where they are steeper.
                float steep = Mathf.Clamp01((g - MapData.CliffSlope * 0.7f) / (MapData.CliffSlope * 0.5f)); if (steep > 0) c = Color.Lerp(c, ink, steep * (((x + y) % 6) < 3 ? 0.62f : 0.3f));
                float d = lvl - a;
                if (d > 0) { Color sea = d < 0.45f ? Palette.Hex(0xA9D9CF) : d < 1.1f ? Palette.Hex(0x6FBDB4) : d < 2f ? Palette.Hex(0x3B9D99) : Palette.Hex(0x1E7F80); c = Color.Lerp(c, sea, 0.92f); }
                float major = Line(a, 2f, pix), minor = Line(a, 0.5f, pix); c = Color.Lerp(c, d > 0 ? Palette.Tide : Palette.Hex(0x6B4A34), Mathf.Max(minor * 0.3f, major * 0.62f));
                float shore = Mathf.Clamp01(1.6f - Mathf.Abs(d) / pix); if (lvl > -5) c = Color.Lerp(c, ink, shore * 0.85f);
                int cell = Mathf.Min((int)my, map.H - 1) * map.W + Mathf.Min((int)mx, map.W - 1); if (map.Blocked[cell] > 0) { float ox = mx - (int)mx - 0.5f, oy = my - (int)my - 0.5f; if (ox * ox + oy * oy < 0.2f) c = Color.Lerp(c, ink, 0.6f); }
                c.a = 1; px[y * w + x] = c;
            }
            Texture = new Texture2D(w, h, TextureFormat.RGBA32, false) { name = "MapPlan", wrapMode = TextureWrapMode.Clamp }; Texture.SetPixels32(px); Texture.Apply(false, true);
        }
        static float Bell(float t) { t = Mathf.Abs(t); return t < 0.5f ? 0.75f - t * t : t < 1.5f ? 0.5f * (1.5f - t) * (1.5f - t) : 0; }
        /// <summary>Height through a rounded 3x3 filter, so contours come out as curves and not as map cells.</summary>
        static float Smooth(MapData m, float x, float y)
        {
            int cx = Mathf.RoundToInt(x), cy = Mathf.RoundToInt(y); float v = 0; for (int j = -1; j <= 1; j++) { float wy = Bell(y - cy - j); for (int i = -1; i <= 1; i++) v += m.VertexHeight(cx + i, cy + j) * wy * Bell(x - cx - i); } return v;
        }
        /// <summary>The surface that covers most of the paper around a point, and how clearly it wins.</summary>
        static int Ground(MapData m, float x, float y, float[] share, out float lead)
        {
            for (int i = 0; i < share.Length; i++) share[i] = 0; int cx = (int)x, cy = (int)y; float fx = x - cx - 0.5f, fy = y - cy - 0.5f;
            for (int j = -1; j <= 1; j++) { float wy = Bell(fy - j); int yy = Mathf.Clamp(cy + j, 0, m.H - 1); for (int i = -1; i <= 1; i++) share[m.Surface[yy * m.W + Mathf.Clamp(cx + i, 0, m.W - 1)]] += wy * Bell(fx - i); }
            int best = 0; float second = 0; for (int i = 1; i < Land.Length; i++) if (share[i] > share[best]) best = i; for (int i = 0; i < Land.Length; i++) if (i != best && share[i] > second) second = share[i]; lead = share[best] - second; return best;
        }
        static float Line(float h, float step, float perPixel) { float q = h / step; return Mathf.Clamp01(1.1f - Mathf.Abs(q - Mathf.Round(q)) * step / perPixel); }
        public void Dispose() => UnityEngine.Object.Destroy(Texture);
    }

    /// <summary>Shows a plan inside a chart frame with ladder borders, grid letters and a start flag.</summary>
    public class UiPlan : VisualElement
    {
        readonly VisualElement _img, _over; MapPlan _plan; Vector2? _start;
        public UiPlan() { Ui.With(this, "plan"); _img = Ui.El("plan-img"); Add(_img); _over = Ui.Layer(); _over.generateVisualContent += Draw; _img.Add(_over); RegisterCallback<GeometryChangedEvent>(_ => Fit()); }
        public void Set(MapPlan p, Vector2? start) { _plan = p; _start = start; if (p != null) _img.style.backgroundImage = new StyleBackground(p.Texture); Fit(); _over.Clear(); Grid(); }
        void Fit()
        {
            float w = contentRect.width, h = contentRect.height; if (_plan == null || !(w > 10) || !(h > 10)) return; float a = (float)_plan.Map.W / _plan.Map.H, iw = Mathf.Min(w, h * a), ih = iw / a;
            if (Mathf.Abs(_img.resolvedStyle.width - iw) < 0.5f && Mathf.Abs(_img.resolvedStyle.height - ih) < 0.5f) return; _img.style.width = iw; _img.style.height = ih; _over.MarkDirtyRepaint();
        }
        void Grid()
        {
            if (_plan == null) return; const int n = 4;
            for (int i = 0; i < n; i++) { var a = Ui.Text(((char)('A' + i)).ToString(), "grid-mark"); a.style.left = Length.Percent((i + 0.5f) * 100f / n); a.style.top = -26; _over.Add(a); var b = Ui.Text((i + 1).ToString(), "grid-mark"); b.style.top = Length.Percent((i + 0.5f) * 100f / n); b.style.left = -22; _over.Add(b); }
            if (_start.HasValue) { var f = Ui.El("plan-start", Ui.El("plan-pole"), Ui.El("plan-pennant", Ui.Text("Start", "plan-start-text"))); f.style.left = Length.Percent(_start.Value.x / _plan.Map.W * 100); f.style.bottom = Length.Percent(_start.Value.y / _plan.Map.H * 100); _over.Add(f); }
        }
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; float w = _over.contentRect.width, h = _over.contentRect.height; if (!(w > 10)) return; const int n = 4; p.strokeColor = Ui.Alpha(Palette.Ink, 0.22f); p.lineWidth = 1.5f; p.BeginPath();
            for (int i = 1; i < n; i++) { p.MoveTo(new Vector2(w * i / n, 0)); p.LineTo(new Vector2(w * i / n, h)); p.MoveTo(new Vector2(0, h * i / n)); p.LineTo(new Vector2(w, h * i / n)); } p.Stroke();
            UiChartFrame.Ladder(p, new Rect(0, 0, w, h), 16, 7);
            if (_start.HasValue) { var c = new Vector2(_start.Value.x / _plan.Map.W * w, h - _start.Value.y / _plan.Map.H * h); p.fillColor = Palette.Rust; p.BeginPath(); p.Arc(c, 7, 0, 360); p.ClosePath(); p.Fill(); p.strokeColor = Palette.Salt; p.lineWidth = 2.5f; p.Stroke(); }
        }
    }

    /// <summary>Alternating black and white border of a nautical chart.</summary>
    public static class UiChartFrame
    {
        public static void Ladder(Painter2D p, Rect r, int cells, float t)
        {
            Box(p, new Rect(r.x - t, r.y - t, r.width + 2 * t, r.height + 2 * t), Palette.Salt, true); int cy = Mathf.Max(4, Mathf.RoundToInt(cells * r.height / r.width));
            for (int i = 0; i < cells; i += 2) { Box(p, new Rect(r.x + r.width * i / cells, r.y - t, r.width / cells, t), Palette.Ink, true); Box(p, new Rect(r.x + r.width * i / cells, r.yMax, r.width / cells, t), Palette.Ink, true); }
            for (int i = 0; i < cy; i += 2) { Box(p, new Rect(r.x - t, r.y + r.height * i / cy, t, r.height / cy), Palette.Ink, true); Box(p, new Rect(r.xMax, r.y + r.height * i / cy, t, r.height / cy), Palette.Ink, true); }
            p.strokeColor = Palette.Ink; p.lineWidth = 2; Box(p, r, Palette.Ink, false); Box(p, new Rect(r.x - t, r.y - t, r.width + 2 * t, r.height + 2 * t), Palette.Ink, false);
        }
        /// <summary>Frame pieces must not cover the picture, so the filled backing is drawn as four strips.</summary>
        static void Box(Painter2D p, Rect r, Color c, bool fill)
        {
            if (fill && r.width > 40 && r.height > 40) { const float t = 7; Box(p, new Rect(r.x, r.y, r.width, t), c, true); Box(p, new Rect(r.x, r.yMax - t, r.width, t), c, true); Box(p, new Rect(r.x, r.y, t, r.height), c, true); Box(p, new Rect(r.xMax - t, r.y, t, r.height), c, true); return; }
            p.fillColor = c; p.BeginPath(); p.MoveTo(r.min); p.LineTo(new Vector2(r.xMax, r.yMin)); p.LineTo(r.max); p.LineTo(new Vector2(r.xMin, r.yMax)); p.ClosePath(); if (fill) p.Fill(); else p.Stroke();
        }
    }
}
