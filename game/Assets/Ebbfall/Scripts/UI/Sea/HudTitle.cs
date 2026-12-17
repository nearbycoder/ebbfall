using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// The name of the job, painted huge on the ground at the start, with the place and the hour under it. Then the sea that used to be here comes back for a moment:
    /// one long wave runs up over the letters, takes the paint with it and leaves wet sand. It is part of the battlefield, so machines drive over it.
    /// </summary>
    public class HudTitle : MonoBehaviour
    {
        const float Wait = 0.9f, Paint = 0.6f, Read = 1.9f, Rise = 1.2f, Rest = 0.12f, Fall = 2.1f, Dry = 5; static HudTitle _i; static readonly int IdWave = Shader.PropertyToID("_Wave"), IdIn = Shader.PropertyToID("_In");
        Mesh _mesh; Material _mat; float _t, _foot, _head, _left, _right; bool _heard;
        /// <summary>Still to be read: nothing else may speak.</summary>
        public static bool Speaking => _i != null && _i._t < Wait + Paint + Read + Rise * 0.5f;
        /// <summary>Seconds from the first stroke until the wave has taken the words.</summary>
        public const float Lasts = Wait + Paint + Read + Rise * 0.5f;
        public static void Strike() { if (_i != null) { var g = _i.gameObject; _i = null; Destroy(g); } }

        public static void Show(string title, string place)
        {
            Strike(); var w = World.I; var cam = CameraRig.I; if (w == null || cam == null || string.IsNullOrEmpty(title)) return; var sh = Shader.Find("Ebbfall/GroundTitle"); if (sh == null) { Debug.LogError("GroundTitle shader is missing"); return; }
            var go = new GameObject("MissionTitle"); go.transform.SetParent(w.transform, false); var t = _i = go.AddComponent<HudTitle>(); t.Lay(w, cam.View, title, place, sh);
        }
        void Lay(World w, Rect v, string title, string place, Shader sh)
        {
            // Laid out large so the letters come from the finest drawing, then scaled down to the ground.
            const float Big = 400; float wide = Mathf.Min(v.width * 0.60f, 24); var a = new SeaText().Set(title, Big); float ka = Mathf.Min(wide / a.Width, v.height * 0.30f / Big), size = ka * Big; var b = new SeaText().Set(place ?? "", Big, SeaFace.Stencil, 0, 0, 0, 0.04f); float kb = Mathf.Min(Mathf.Clamp(size * 0.30f, 0.95f, 1.5f) / Big, a.Width * ka / Mathf.Max(1, b.Width));
            Vector2 box = new Vector2(a.Width * ka, a.Height * ka + b.Height * kb + 0.1f), at = Clear(w, v, box, out float bad); if (bad > 14) { ka *= 0.74f; kb *= 0.86f; kb = Mathf.Min(kb, a.Width * ka / Mathf.Max(1, b.Width)); var less = new Vector2(a.Width * ka, a.Height * ka + b.Height * kb + 0.1f); var there = Clear(w, v, less, out _); box = less; at = there; } _left = at.x - box.x * 0.5f; _right = at.x + box.x * 0.5f; _head = at.y + box.y * 0.5f; _foot = at.y - box.y * 0.5f;
            int n = (a.Count + b.Count) * 2 + 1; var p = new Vector3[n * 4]; var uv = new Vector2[n * 4]; var k = new Vector4[n * 4]; var col = new Color32[n * 4]; var tri = new int[n * 6]; int q = 0;
            void Quad(float l, float t, float r, float d, float u0, float v0, float u1, float v1, Vector4 kind, Color32 c)
            {
                int i = q * 4, j = q * 6; p[i] = new Vector3(l, t); p[i + 1] = new Vector3(r, t); p[i + 2] = new Vector3(r, d); p[i + 3] = new Vector3(l, d); uv[i] = new Vector2(u0, v0); uv[i + 1] = new Vector2(u1, v0); uv[i + 2] = new Vector2(u1, v1); uv[i + 3] = new Vector2(u0, v1); for (int x = 0; x < 4; x++) { k[i + x] = kind; col[i + x] = c; } tri[j] = i; tri[j + 1] = i + 1; tri[j + 2] = i + 2; tri[j + 3] = i; tri[j + 4] = i + 2; tri[j + 5] = i + 3; q++;
            }
            void Words(SeaText s, float z, float x, float y, bool stain, Color32 c)
            {
                for (int i = 0; i < s.Count; i++) { var g = stain ? s.Halo[i] : s.Glyphs[i]; if (g.W <= 0) { Quad(0, 0, 0, 0, 0, 0, 0, 0, Vector4.zero, c); continue; } float px = stain ? s.Font.Soft.Px : s.Font.Px, em = s.Size * z, l = x + s.X[i] * z + g.Ox * em, t = y - s.Y[i] * z - g.Oy * em; Quad(l, t, l + g.W / px * em, t - g.H / px * em, g.U0, g.V0, g.U1, g.V1, new Vector4(stain ? 1 : 0, s.Font.Huge ? 8 : 6, 0, 0), c); }
            }
            Color32 cream = SeaPaint.Cream, amber = SeaPaint.Amber; float ya = _head, yb = _head - a.Height * ka - 0.02f, xb = _left + (box.x - b.Width * kb) * 0.5f; Words(a, ka, _left, ya, true, cream); Words(b, kb, xb, yb, true, amber); Words(a, ka, _left, ya, false, cream); Words(b, kb, xb, yb, false, amber);
            Quad(at.x - 64, _head + 4.5f, at.x + 64, _foot - 26, 0, 1, 1, 0, new Vector4(2, 0, 0, 0), new Color32(255, 255, 255, 255));
            _mesh = new Mesh { name = "Title" }; _mesh.vertices = p; _mesh.uv = uv; _mesh.SetUVs(1, k); _mesh.colors32 = col; _mesh.triangles = tri; _mesh.RecalculateBounds(); gameObject.AddComponent<MeshFilter>().sharedMesh = _mesh; _mat = new Material(sh); _mat.SetTexture("_Letters", Ui.Tex("UI/Sea/letters")); var r = gameObject.AddComponent<MeshRenderer>(); r.sharedMaterial = _mat; r.sortingLayerName = Layers.Decal; r.sortingOrder = World.OverWater;      // not under the sea in jobs that start on the beach
            _mat.SetVector("_Box", new Vector4(_left, _right, _foot, _head)); Push();
        }
        /// <summary>
        /// Of a few places on the screen, the one with the least standing on it and without the rig in the middle, and rather ahead of the rig than behind it, where the
        /// camera is about to go.
        /// </summary>
        static readonly float[] Rows = { 0.17f, 0.21f, 0.13f, 0.25f, 0.08f, -0.14f, -0.19f, 0.03f, 0.29f, 0.33f };
        static Vector2 Clear(World w, Rect v, Vector2 box, out float best)
        {
            var map = w.Map; var me = SquadController.I != null ? SquadController.I.Active : null; Vector2 ahead = me != null ? me.Forward : Vector2.zero;
            best = 1e9f; Vector2 at = v.center; for (int j = 0; j < Rows.Length; j++) for (int i = -3; i <= 3; i++)
            {
                Vector2 c = v.center + new Vector2(i * Mathf.Max(0, v.width - box.x - 2) * 0.15f, Rows[j] * v.height); if (c.y + box.y * 0.5f > v.yMax - v.height * 0.03f || c.y - box.y * 0.5f < v.yMin + v.height * 0.12f) continue; float l = c.x - box.x * 0.5f, r = c.x + box.x * 0.5f, d = c.y - box.y * 0.5f, t = c.y + box.y * 0.5f, bad = j * 1.2f + Mathf.Abs(i) * 1.4f - Vector2.Dot(new Vector2((c.x - v.center.x) / v.width, (c.y - v.center.y) / v.height), ahead) * 30;
                for (float y = -0.5f; y <= 0.5f; y += 0.1f) for (float x = -0.5f; x <= 0.5f; x += 0.05f) { int cx = Mathf.FloorToInt(c.x + x * box.x), cy = Mathf.FloorToInt(c.y + y * box.y); if (cx < 0 || cy < 0 || cx >= map.W || cy >= map.H) { bad += 3; continue; } if (map.HeightAt(new Vector2(cx, cy)) < map.WaterLevel - 0.1f) bad += 0.5f; }
                foreach (var o in w.AllProps) { if (o == null || o.Height < 0.4f) continue; float wide = Mathf.Max(0.6f, o.Reach), x = Mathf.Min(r, o.Position.x + wide) - Mathf.Max(l, o.Position.x - wide), y = Mathf.Min(t, o.Position.y + o.Height * Proj.HeightToY) - Mathf.Max(d, o.Position.y - wide); if (x > 0 && y > 0) bad += 1 + Mathf.Min(26, x * y * 1.4f); }      // what stands taller than the paint hides it
                foreach (var u in Unit.All) { float q = Mathf.Max(u.Def.Radius, UnitArt.Get(u.Def).Hull.Cell * 0.38f) + (u == me ? 1 : 0.3f), x = Mathf.Min(r, u.Position.x + q) - Mathf.Max(l, u.Position.x - q), y = Mathf.Min(t, u.Position.y + q) - Mathf.Max(d, u.Position.y - q); if (x > 0 && y > 0) bad += (u == me ? 12 : 5) + Mathf.Min(40, x * y * 0.6f); }
                if (bad < best) { best = bad; at = c; }
            }
            return at;
        }

        Vector2? _held; bool _let;
        /// <summary>
        /// While the words are read the camera leans towards them instead of running off with the rig, which always stays well inside the picture. Any shot the mission
        /// itself wants goes first.
        /// </summary>
        void Lean()
        {
            var cam = CameraRig.I; if (cam == null) return; bool mine = _held.HasValue && cam.Focus == _held; if (_held.HasValue && !mine) { _held = null; _let = cam.Focus.HasValue; } var me = SquadController.I != null ? SquadController.I.Active : null;
            if (_let || me == null || _t > Lasts) { if (mine) Let(); return; } if (!mine && cam.Focus.HasValue) return;
            float h = cam.BaseSize, w = h * cam.Cam.aspect; Vector2 d = new Vector2((_left + _right) * 0.5f, (_head + _foot) * 0.5f) - me.Position; d.x = Mathf.Clamp(d.x, -w * 0.5f, w * 0.5f); d.y = Mathf.Clamp(d.y, -h * 0.42f, h * 0.42f); _held = me.Position + d; cam.Focus = _held; cam.FocusSize = 0;
        }
        void Let() { var cam = CameraRig.I; if (cam != null && _held.HasValue && cam.Focus == _held) { cam.Focus = null; cam.FocusSize = 0; } _held = null; }

        void Update() { _t += Time.deltaTime; Push(); Lean(); if (_t > Lasts + Rise + Rest + Fall + Dry) { if (_i == this) _i = null; Destroy(gameObject); } }
        void Push()
        {
            float t = _t - Wait, write = Mathf.Clamp01(t / Paint), low = _foot - 15, top = _head + 1.6f, w = t - Paint - Read, front, reach, wet; if (w <= 0) { front = reach = low; wet = 0; }
            else if (w < Rise) { float k = 1 - w / Rise; front = reach = Mathf.Lerp(top, low, k * k); wet = 1; if (!_heard) { _heard = true; AudioDirector.PlayUi("splash_large", 0.45f); } } else { float k = Mathf.Clamp01((w - Rise - Rest) / Fall); front = Mathf.Lerp(top, low, k * k * (1.6f - 0.6f * k)); reach = top; wet = 1 - Mathf.Clamp01((w - Rise - Rest - Fall * 0.6f) / Dry); }
            _mat.SetVector(IdWave, new Vector4(front, reach, wet, _t)); _mat.SetFloat(IdIn, Mathf.Lerp(_left - 2, _right + 3, write));
        }
        void OnDestroy() { Let(); if (_i == this) _i = null; if (_mesh != null) Destroy(_mesh); if (_mat != null) Destroy(_mat); }
    }
}
