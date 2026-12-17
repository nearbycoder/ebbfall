using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// The battlefield as a sea chart that has been carried about: tea-stained paper, sepia contours, hatched cliffs, inked scenery and a wash of sea with
    /// echo lines along the coast. Land is drawn once; only the water pass repeats as the level moves. Marks on top of it belong to the interface.
    /// </summary>
    public class MinimapView
    {
        public Texture2D Texture { get; private set; }
        readonly MapData _map; readonly int _w, _h; readonly Color32[] _land, _px; readonly float[] _height; readonly int[] _cell; readonly byte[] _paper, _fx, _fy; bool _dirty = true; float _next; float _drawn = float.NaN;
        static readonly Color Paper = new Color(0.86f, 0.76f, 0.58f), Ink = new Color(0.20f, 0.13f, 0.09f), Sepia = new Color(0.46f, 0.30f, 0.17f);
        // Washes over the paper, one per surface: rgb to multiply by, strength in alpha.
        static readonly Color[] Wash = { new Color(1, 1, 1, 0), new Color(1.10f, 1.12f, 1.18f, 0.9f), new Color(0.93f, 0.80f, 0.62f, 0.75f), new Color(0.50f, 0.40f, 0.33f, 0.80f), new Color(0.66f, 0.60f, 0.56f, 0.85f), new Color(0.72f, 0.50f, 0.34f, 0.85f) };

        public MinimapView(MapData map)
        {
            _map = map; float k = Mathf.Clamp(2.9f, 320f / Mathf.Max(map.W, map.H), 512f / Mathf.Max(map.W, map.H)); _w = Mathf.RoundToInt(map.W * k); _h = Mathf.RoundToInt(map.H * k);
            Texture = new Texture2D(_w, _h, TextureFormat.RGBA32, false) { name = "Minimap", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            _land = new Color32[_w * _h]; _px = new Color32[_w * _h]; _height = new float[_w * _h]; _cell = new int[_w * _h]; _fx = new byte[_w * _h]; _fy = new byte[_w * _h]; _paper = new byte[_w * _h]; float e = 1.6f / k;
            for (int y = 0, i = 0; y < _h; y++) for (int x = 0; x < _w; x++, i++)
            {
                var p = new Vector2((x + 0.5f) / k, (y + 0.5f) / k); float h = map.HeightAt(p); _height[i] = h; float grain = Stain(x, y); _paper[i] = (byte)(Mathf.Clamp01(grain * 0.5f) * 255);
                // Scenery is known cell by cell; keep where this point lies between four of them, a little out of true, so it can be drawn with a round nib.
                var n = p + new Vector2(Mathf.PerlinNoise(p.x * 1.7f + 5, p.y * 1.7f) - 0.5f, Mathf.PerlinNoise(p.y * 1.7f + 17, p.x * 1.7f) - 0.5f) * 0.7f - new Vector2(0.5f, 0.5f); int nx = Mathf.Clamp(Mathf.FloorToInt(n.x), 0, map.W - 2), ny = Mathf.Clamp(Mathf.FloorToInt(n.y), 0, map.H - 2);
                _cell[i] = ny * map.W + nx; _fx[i] = (byte)(Mathf.Clamp01(n.x - nx) * 255); _fy[i] = (byte)(Mathf.Clamp01(n.y - ny) * 255);
                // Blend the four nearest cells, then nudge the sample a little: cell edges should not show at this size.
                var q = p + new Vector2(Mathf.PerlinNoise(p.x * 0.9f, p.y * 0.9f) - 0.5f, Mathf.PerlinNoise(p.y * 0.9f + 31, p.x * 0.9f) - 0.5f) * 1.4f - new Vector2(0.5f, 0.5f); float fx = q.x - Mathf.Floor(q.x), fy = q.y - Mathf.Floor(q.y); Vector2 q0 = new Vector2(Mathf.Floor(q.x) + 0.5f, Mathf.Floor(q.y) + 0.5f);
                var w = Color.Lerp(Color.Lerp(At(map, q0), At(map, q0 + Vector2.right), fx), Color.Lerp(At(map, q0 + Vector2.up), At(map, q0 + Vector2.one), fx), fy);
                var c = new Color(Paper.r * Mathf.Lerp(1, w.r, w.a), Paper.g * Mathf.Lerp(1, w.g, w.a), Paper.b * Mathf.Lerp(1, w.b, w.a)) * grain;
                // Contours at every half unit, heavier at whole ones, and strokes down anything too steep to drive.
                float gx = map.HeightAt(p + new Vector2(e, 0)) - map.HeightAt(p - new Vector2(e, 0)), gy = map.HeightAt(p + new Vector2(0, e)) - map.HeightAt(p - new Vector2(0, e)), slope = Mathf.Sqrt(gx * gx + gy * gy) / (2 * e), thick = Mathf.Max(0.012f, slope / k * 0.62f);
                float half = Mathf.Abs(Mathf.Repeat(h * 2 + 0.5f, 1) - 0.5f) * 0.5f, whole = Mathf.Abs(Mathf.Repeat(h + 0.5f, 1) - 0.5f); if (slope > 0.03f) { c = Color.Lerp(c, Sepia, Mathf.Clamp01(1.5f - half / thick) * 0.26f); c = Color.Lerp(c, Sepia, Mathf.Clamp01(1.5f - whole / thick) * 0.42f); }
                float lit = Mathf.Clamp((gx * -0.7f + gy * 0.7f) * -0.35f, -0.12f, 0.10f); c *= 1 + lit;
                float steep = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(MapData.CliffSlope * 0.72f, MapData.CliffSlope * 1.08f, slope)); if (steep > 0) { float along = (-gy * x + gx * y) / (slope * 2 * e), stroke = Mathf.Clamp01(1.4f - Mathf.Abs(Mathf.Repeat(along, 3.4f) - 1.7f)); c = Color.Lerp(c, Ink, steep * Mathf.Lerp(0.30f, 0.72f, stroke)); }
                c.a = 1; _land[i] = c;
            }
        }
        /// <summary>Old paper: cloudy, freckled, darker towards the edges, with the ring of somebody's mug.</summary>
        float Stain(int x, int y)
        {
            float cloud = Mathf.PerlinNoise(x * 0.018f + 3, y * 0.018f) * 0.6f + Mathf.PerlinNoise(x * 0.06f, y * 0.06f + 9) * 0.4f, speck = Mathf.PerlinNoise(x * 0.43f + 50, y * 0.43f), v = 0.90f + cloud * 0.24f - Mathf.Max(0, speck - 0.80f) * 0.9f + (Mathf.PerlinNoise(x * 0.9f, y * 0.9f) - 0.5f) * 0.05f;
            float edge = Mathf.Min(Mathf.Min(x, _w - 1 - x), Mathf.Min(y, _h - 1 - y)) / 28f; v *= Mathf.Lerp(0.80f, 1, Mathf.SmoothStep(0, 1, edge));
            float dx = x - _w * 0.73f, dy = y - _h * 0.21f, mug = Mathf.Abs(Mathf.Sqrt(dx * dx + dy * dy) - 33 - Mathf.PerlinNoise(x * 0.05f, y * 0.05f) * 2); return v - Mathf.Clamp01(1 - mug / 2.1f) * 0.11f * Mathf.PerlinNoise(x * 0.04f + 7, y * 0.04f) * 1.6f;
        }
        static Color At(MapData m, Vector2 p) => Wash[(int)m.SurfaceAt(p)];
        public void MarkWaterDirty() => _dirty = true;
        /// <summary>Solid scenery changed: redraw even if the water has not moved.</summary>
        public void MarkPropsDirty() { _dirty = true; _drawn = float.NaN; }
        public void Tick() { if (!_dirty || Time.unscaledTime < _next) return; _next = Time.unscaledTime + 0.4f; Paint(); }

        static readonly Color32 Shallow = new Color32(126, 182, 172, 255), Mid = new Color32(58, 136, 142, 255), Deep = new Color32(24, 82, 102, 255), Coast = new Color32(18, 44, 56, 255), InkDot = new Color32(52, 34, 24, 255);
        /// <summary>How much solid scenery there is round this point: 0 none, 1 right in it. Corners come out round.</summary>
        float Solid(byte[] blocked, int i)
        {
            int c = _cell[i], w = _map.W; bool a = blocked[c] > 0, b = blocked[c + 1] > 0, d = blocked[c + w] > 0, e = blocked[c + w + 1] > 0; if (!a && !b && !d && !e) return 0; if (a && b && d && e) return 1;
            float x = _fx[i] / 255f, y = _fy[i] / 255f; return (a ? (1 - x) * (1 - y) : 0) + (b ? x * (1 - y) : 0) + (d ? (1 - x) * y : 0) + (e ? x * y : 0);
        }
        /// <summary>A drawn shape: pale inside, with an ink line where it ends.</summary>
        static Color32 Inked(Color32 c, float solid, float strength)
        {
            float inside = Mathf.Clamp01((solid - 0.30f) * 6), line = Mathf.Clamp01(1 - Mathf.Abs(solid - 0.42f) * 5.5f); return Color32.Lerp(c, InkDot, Mathf.Max(inside * 0.46f, line * 0.86f) * strength);
        }
        void Paint()
        {
            _dirty = false; float level = _map.WaterLevel; if (Mathf.Abs(level - _drawn) < 0.004f) return; _drawn = level; var blocked = _map.Blocked; const float wade = MapData.WadeDepth;
            for (int i = 0; i < _px.Length; i++)
            {
                float d = level - _height[i]; float solid = Solid(blocked, i); if (d <= -0.05f) { _px[i] = solid > 0.2f ? Inked(_land[i], solid, 1) : _land[i]; continue; }
                if (d < 0.07f) { _px[i] = Coast; continue; }
                var c = d < wade ? Color32.Lerp(Shallow, Mid, d / wade * 0.8f) : Color32.Lerp(Mid, Deep, Mathf.Clamp01(0.25f + (d - wade) * 0.4f));
                // Echo lines: the coast repeated out to sea, closer together where the bottom drops.
                if (d < 2.2f) { float f = d * 3.1f; f -= (int)f; if (f < 0.2f) c = Color32.Lerp(c, Coast, 0.34f - d * 0.12f); } if (solid > 0.2f) c = Inked(c, solid, 0.8f);
                int g = _paper[i]; c.r = (byte)Mathf.Min(255, c.r * g >> 7); c.g = (byte)Mathf.Min(255, c.g * g >> 7); c.b = (byte)Mathf.Min(255, c.b * g >> 7); _px[i] = c;
            }
            Texture.SetPixels32(_px); Texture.Apply(false);
        }
        public void Dispose() => Object.Destroy(Texture);
    }
}
