using UnityEngine;

namespace Ebbfall
{
    /// <summary>A small chart of the battlefield. Land is drawn once; only the water pass repeats as the level moves.</summary>
    public class MinimapView
    {
        public Texture2D Texture { get; private set; }
        readonly MapData _map; readonly int _w, _h; readonly Color32[] _land, _px; readonly float[] _height; readonly int[] _cell; bool _dirty = true; float _next; float _drawn = float.NaN;
        static readonly Color[] Tint = { new Color(0.66f, 0.58f, 0.45f), new Color(0.76f, 0.69f, 0.57f), new Color(0.61f, 0.52f, 0.40f), new Color(0.38f, 0.36f, 0.35f), new Color(0.47f, 0.43f, 0.38f), new Color(0.42f, 0.35f, 0.27f) };

        public MinimapView(MapData map)
        {
            _map = map; float k = 256f / Mathf.Max(map.W, map.H); _w = Mathf.RoundToInt(map.W * k); _h = Mathf.RoundToInt(map.H * k);
            Texture = new Texture2D(_w, _h, TextureFormat.RGBA32, false) { name = "Minimap", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            _land = new Color32[_w * _h]; _px = new Color32[_w * _h]; _height = new float[_w * _h]; _cell = new int[_w * _h];
            for (int y = 0, i = 0; y < _h; y++) for (int x = 0; x < _w; x++, i++)
            {
                var p = new Vector2((x + 0.5f) / k, (y + 0.5f) / k); float h = map.HeightAt(p); _height[i] = h; _cell[i] = Mathf.Min((int)p.y, map.H - 1) * map.W + Mathf.Min((int)p.x, map.W - 1);
                // Blend the four nearest cells, then nudge the sample a little: cell edges should not show at this size.
                var q = p + new Vector2(Mathf.PerlinNoise(p.x * 0.9f, p.y * 0.9f) - 0.5f, Mathf.PerlinNoise(p.y * 0.9f + 31, p.x * 0.9f) - 0.5f) * 1.4f - new Vector2(0.5f, 0.5f); float fx = q.x - Mathf.Floor(q.x), fy = q.y - Mathf.Floor(q.y); Vector2 q0 = new Vector2(Mathf.Floor(q.x) + 0.5f, Mathf.Floor(q.y) + 0.5f);
                var c = Color.Lerp(Color.Lerp(At(map, q0), At(map, q0 + Vector2.right), fx), Color.Lerp(At(map, q0 + Vector2.up), At(map, q0 + Vector2.one), fx), fy);
                // Hill-shade from the upper left, plus a dark line along anything too steep to drive.
                float lit = 1 + Mathf.Clamp((h - map.HeightAt(p + new Vector2(-0.9f, 0.9f))) * 0.42f, -0.4f, 0.4f);
                if (map.CellSlope(Mathf.Min((int)p.x, map.W - 1), Mathf.Min((int)p.y, map.H - 1)) > MapData.CliffSlope) lit *= 0.62f;
                lit *= 1 + Mathf.Clamp(h, -2, 5) * 0.045f; _land[i] = new Color(c.r * lit, c.g * lit, c.b * lit, 1);
            }
        }
        static Color At(MapData m, Vector2 p) => Tint[(int)m.SurfaceAt(p)];
        public void MarkWaterDirty() => _dirty = true;
        /// <summary>Solid scenery changed: redraw even if the water has not moved.</summary>
        public void MarkPropsDirty() { _dirty = true; _drawn = float.NaN; }
        public void Tick() { if (!_dirty || Time.unscaledTime < _next) return; _next = Time.unscaledTime + 0.4f; Paint(); }

        void Paint()
        {
            _dirty = false; float level = _map.WaterLevel; if (Mathf.Abs(level - _drawn) < 0.004f) return; _drawn = level;
            Color32 foam = Palette.Foam, shallow = Color.Lerp(Palette.Foam, Palette.Tide, 0.55f), deep = Color.Lerp(Palette.Tide, Palette.Deep, 0.5f);
            for (int i = 0; i < _px.Length; i++)
            {
                float d = level - _height[i]; bool solid = _map.Blocked[_cell[i]] > 0;
                if (d <= 0) { _px[i] = solid ? Color32.Lerp(_land[i], Palette.Ink, 0.38f) : _land[i]; continue; }
                _px[i] = d < 0.09f ? foam : Color32.Lerp(d <= MapData.WadeDepth ? Color32.Lerp(_land[i], shallow, 0.6f) : shallow, deep, Mathf.Clamp01((d - MapData.WadeDepth) * 0.6f));
            }
            Texture.SetPixels32(_px); Texture.Apply(false);
        }
        public void Dispose() => Object.Destroy(Texture);
    }
}
