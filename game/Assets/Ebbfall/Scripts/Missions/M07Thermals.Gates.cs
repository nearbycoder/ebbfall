using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// The view at the end of the canyon. The wall is stacked up out of the ordinary wall pictures at one and a half times their size until it is
    /// four times as tall as anything else in the game, and kept behind evening haze until the camera draws back: a row of sluice gates lost in the
    /// spray, the cracked face above them weeping at every joint, the crest with the last sun on it, and then, where there should be sky, the sea.
    /// </summary>
    public class GatesView : MonoBehaviour
    {
        const float Foot = M07Thermals.WallY - 3, K = 1.5f, Tile = 16 * K, Tier = 240 / 64f * K, Top = 683 / 64f * K; const int Tiers = 3; internal const float Crest = Foot + Tiers * Tier + Top;
        static readonly Color Haze = new Color(0.86f, 0.75f, 0.60f), Sun = new Color(1, 0.78f, 0.50f), Shade = new Color(0.42f, 0.55f, 0.80f);
        struct Cloud { public SpriteRenderer S; public float Speed, A; } class Fall { public SpriteRenderer[] Drops; public SpriteRenderer Sheet, Spray; public Vector2 Top; public float H, Phase, W; } struct Glint { public SpriteRenderer S; public float P, W, X, Y, A; }
        readonly List<Cloud> _bank = new List<Cloud>(), _mist = new List<Cloud>(); readonly List<Fall> _falls = new List<Fall>(); readonly List<SpriteRenderer> _birds = new List<SpriteRenderer>(); readonly List<Glint> _glints = new List<Glint>(); readonly List<Sprite> _cuts = new List<Sprite>(); SpriteRenderer _glow, _curtain, _low; float _open, _t; bool _live;

        public static GatesView Create() { var g = new GameObject("Gates").AddComponent<GatesView>(); g.transform.SetParent(World.I.transform, false); g.Build(); return g; }
        void OnDestroy() { foreach (var s in _cuts) Destroy(s); }
        /// <summary>A strip of a prop picture, rows counted from the top of the file.</summary>
        Sprite Cut(string id, int x, int top, int w, int bottom) { var t = Resources.Load<Texture2D>("Art/Props/" + id); if (t == null) return Proc.Glow; var s = Sprite.Create(t, new Rect(x, t.height - bottom, w, bottom - top), new Vector2(0.5f, 0), 64, 0, SpriteMeshType.FullRect); _cuts.Add(s); return s; }
        /// <summary>The wall pictures are painted for dusk, so the light that still reaches the top is laid over them a second time.</summary>
        SpriteRenderer Stone(Sprite s, float x, float y, bool flip, int order, float lit)
        {
            var r = Proc.Renderer("stone", transform, s, Proc.Unlit, Layers.World, Layers.SortY(Foot, order)); r.transform.position = new Vector3(x, y, 0); r.transform.localScale = new Vector3(K, K, 1); r.flipX = flip; r.color = Color.Lerp(new Color(0.66f, 0.76f, 0.92f), Color.white, lit);
            var g = Proc.Renderer("light", r.transform, s, Proc.Additive, Layers.World, Layers.SortY(Foot, order + 1)); g.flipX = flip; var c = Color.Lerp(Shade * 0.75f, Sun * 1.15f, lit); c.a = Mathf.Lerp(0.55f, 1, lit); g.color = c; return r;
        }
        void Build()
        {
            var crest = Cut("dam_wall", 0, 7, 1024, 690); var tier = Cut("dam_wall", 0, 415, 1024, 655); var foot = Cut("dam_wall", 0, 415, 1024, 753);
            for (int i = 0; i < 7; i++)
            {
                float x = 70 + (i - 3) * Tile; for (int k = 0; k < Tiers; k++) Stone(k == 0 ? foot : tier, x, Foot + k * Tier - (k == 0 ? 98 / 64f * K : 0), (i + k) % 2 == 0, 10 + k * 2, 0.10f + 0.20f * k);
                bool flip = i % 2 == 1; Stone(crest, x, Foot + Tiers * Tier, flip, 20, 0.9f);
                // Every bay has its own number; the picture only has one.
                Number(transform, new Vector2(x + (flip ? -1 : 1) * 303.5f / 64 * K, Foot + Tiers * Tier + (690 - 329) / 64f * K), 11 + i, K, Layers.SortY(Foot, 24), Proc.Unlit);
            }
            var gate = Cut("sluice_gate", 250, 10, 574, 526); for (int i = 0; i < 8; i++) Stone(gate, 70 + (i - 3.5f) * Tile * 0.75f, Foot - 1.2f, i % 2 == 0, 30, 0.12f);
            Wash("shadow", new Color(0.05f, 0.09f, 0.19f, 0.66f), Foot - 4.5f, 36, 40, false); Wash("last sun", new Color(1, 0.52f, 0.24f, 0.20f), Crest - 15.2f, 14.6f, 41, true);
            for (int i = 0; i < 4; i++) { var c = Proc.Renderer("crack", transform, Crack(i % 2), Proc.Unlit, Layers.World, Layers.SortY(Foot, 28)); c.transform.position = new Vector3(new[] { 31f, 58, 84, 112 }[i], Crest - 5.2f - 13.7f, 0); c.transform.localScale = new Vector3(i < 2 ? 1 : -1.1f, i % 2 == 0 ? 1 : 0.86f, 1); }
            float[] fx = { 4, 13, 22, 30.4f, 37, 45, 52, 59.5f, 66, 72, 79, 84.6f, 93, 99, 106, 112.5f, 121, 129, 136 }; for (int i = 0; i < fx.Length; i++) { bool big = i == 3 || i == 7 || i == 11 || i == 15, over = i % 5 == 1; float top = over ? Crest - 5.6f : big ? Foot + Random.Range(15f, 22f) : Foot + Random.Range(6f, 25f); AddFall(new Vector2(fx[i], top), top - Foot + 1, big ? Random.Range(1.5f, 2.1f) : over ? 0.8f : Random.Range(0.28f, 0.7f)); }
            BuildSea(); BuildHaze();
            for (int i = 0; i < 16; i++) { var r = Proc.Renderer("far gull", transform, CanyonSky.GullSprite, Proc.Unlit, Layers.Air, 400 + i); r.enabled = false; _birds.Add(r); }
        }
        /// <summary>A soft wash of colour up (or down) the whole width of the wall.</summary>
        void Wash(string name, Color c, float y, float h, int order, bool add)
        {
            var s = Proc.Make("gate_wash", 4, 64, 4, (x, v) => { float t = v / 16 + 0.5f; return new Color(1, 1, 1, Mathf.SmoothStep(1, 0, t) * Mathf.SmoothStep(0, 1, Mathf.Clamp01(t * 7))); }); if (add) s = Proc.Make("gate_wash_up", 4, 64, 4, (x, v) => new Color(1, 1, 1, Mathf.SmoothStep(0, 1, v / 16 + 0.5f))); var r = Proc.Renderer(name, transform, s, add ? Proc.Additive : Proc.Unlit, Layers.World, Layers.SortY(Foot, order)); r.transform.position = new Vector3(70, y + h * 0.5f, 0); r.transform.localScale = new Vector3(180, h / 16, 1); r.color = c;
        }
        /// <summary>A painted number board to hang over the one in the picture, so that no two bays of the wall are Gate 14.</summary>
        public static TextMesh Number(Transform parent, Vector2 at, int number, float scale, int order, Material plate)
        {
            var p = Proc.Renderer("plate", parent, Plate, plate, Layers.World, order); p.transform.position = at; p.transform.localScale = new Vector3(scale, scale, 1); var font = Resources.Load<Font>("UI/Fonts/BigShouldersDisplay-Bold"); if (font == null) return null;
            var t = new GameObject("number").AddComponent<TextMesh>(); t.transform.SetParent(p.transform, false); t.font = font; t.fontSize = 96; t.characterSize = 0.062f; t.anchor = TextAnchor.MiddleCenter; t.text = "GATE  " + number; t.color = new Color(0.72f, 0.62f, 0.46f, 0.9f); var m = t.GetComponent<MeshRenderer>(); m.sharedMaterial = font.material; m.sortingLayerName = Layers.World; m.sortingOrder = order + 1; return t;
        }
        static Sprite Plate => Proc.Make("gate_plate", 152, 26, 32, (x, y) => { float px = (x + 0.5f) * 152, py = (y / (26f / 152) + 0.5f) * 26, n = Mathf.PerlinNoise(px * 0.06f, py * 0.17f) * 0.6f + Mathf.PerlinNoise(px * 0.31f, py * 0.4f) * 0.4f, edge = Mathf.Min(Mathf.Min(px, 152 - px), Mathf.Min(py, 26 - py)); var c = Color.Lerp(new Color(0.11f, 0.14f, 0.33f), new Color(0.07f, 0.08f, 0.17f), n); if (n > 0.6f || edge < 1.6f && n > 0.42f) c = Color.Lerp(c, new Color(0.30f, 0.17f, 0.11f), 0.8f); c.a = 1; return c; });

        // ---- the sea: the ordinary water lies behind the crest; distance, light and glitter go on top
        void BuildSea()
        {
            float h = M07Thermals.H - Crest + 1; var s = Proc.Make("gate_sea", 4, 64, 4, (x, v) => { float t = Mathf.Clamp01((v / 16 + 0.5f) * 1.75f); return Color.Lerp(new Color(0.07f, 0.17f, 0.24f, 0.42f), new Color(0.96f, 0.70f, 0.46f, 0.94f), Mathf.Pow(t, 1.5f)); });
            var r = Proc.Renderer("distance", transform, s, Proc.Unlit, Layers.World, Layers.SortY(Foot, 2)); r.transform.position = new Vector3(70, Crest - 1 + h * 0.5f, 0); r.transform.localScale = new Vector3(180, h / 16, 1);
            _glow = Proc.Renderer("last light", transform, Proc.Glow, Proc.Additive, Layers.Overlay, -230); _glow.transform.position = new Vector3(30, Crest + 14, 0); _glow.transform.localScale = new Vector3(130, 46, 1); _glow.color = Color.clear;
            for (int i = 0; i < 110; i++) { float far = Mathf.Pow(Random.value, 0.8f), y = Crest + 0.6f + far * (h - 2), x = Random.Range(0f, 140f); var g = Proc.Renderer("glint", transform, Proc.Glow, Proc.Additive, Layers.World, Layers.SortY(Foot, 3)); float w = Random.Range(0.8f, 2.6f) * Mathf.Lerp(1.2f, 0.7f, far); g.transform.position = new Vector3(x, y, 0); g.transform.localScale = new Vector3(w, 0.13f + 0.08f * (1 - far), 1); g.color = Color.clear; _glints.Add(new Glint { S = g, P = Random.value * 9, W = Random.Range(0.7f, 1.9f), X = x, Y = y, A = Mathf.Lerp(0.95f, 0.35f, Mathf.Clamp01(Mathf.Abs(x - 34) / 80)) }); }
        }

        // ---- haze: one solid bank, and torn cloud in front of it that is the last thing to go
        static Sprite Torn => Proc.Make("torn_cloud", 256, 96, 16, (x, y) =>
        {
            float u = x + 0.5f, v = y / (96f / 256) + 0.5f, a = u * Mathf.PI * 2, cx = Mathf.Cos(a) * 1.3f + 7, cy = Mathf.Sin(a) * 1.3f + 7, n = 0, amp = 0.5f, f = 1; for (int o = 0; o < 5; o++) { n += amp * Mathf.PerlinNoise(cx * f + v * 2.6f * f + o * 17, cy * f - v * 1.9f * f + o * 31); amp *= 0.52f; f *= 2.05f; }
            float edge = Mathf.SmoothStep(0, 1, Mathf.Clamp01(Mathf.Min(v, 1 - v) * 3.2f)); return new Color(1, 1, 1, Mathf.SmoothStep(0, 1, Mathf.Clamp01((n - 0.30f) * 3.2f)) * edge);
        });
        Cloud Layer(string name, int order, string layer, float y, float h, float speed, float a, bool flip) { var r = Proc.Renderer(name, transform, Torn, Proc.Unlit, layer, order); r.transform.position = new Vector3(70, y, 0); r.transform.localScale = new Vector3(13, h / 6, 1); r.flipX = flip; return new Cloud { S = r, Speed = speed, A = a }; }
        void BuildHaze()
        {
            var s = Proc.Make("haze_bank", 4, 128, 8, (x, y) => { float t = y / 32f + 0.5f; return new Color(1, 1, 1, Mathf.SmoothStep(0, 1, Mathf.Clamp01(t * 13))); }); _curtain = Proc.Renderer("haze", transform, s, Proc.Unlit, Layers.Overlay, -225); _curtain.transform.position = new Vector3(70, Foot - 6 + 32, 0); _curtain.transform.localScale = new Vector3(400, 2, 1); _curtain.color = Haze;
            _bank.Add(Layer("torn", -224, Layers.Overlay, Foot + 2, 18, 2.6f, 1, false)); _bank.Add(Layer("torn", -223, Layers.Overlay, Foot + 13, 24, -1.9f, 0.95f, true)); _bank.Add(Layer("torn", -222, Layers.Overlay, Foot + 28, 30, 1.5f, 0.9f, false));
            _mist.Add(Layer("mist", 100, Layers.Air, Foot - 0.5f, 12, 0.9f, 0.62f, true)); _mist.Add(Layer("mist", 101, Layers.Air, Foot + 2.5f, 17, -0.6f, 0.36f, false)); _low = Proc.Renderer("spray", transform, Proc.Puff, Proc.Unlit, Layers.Air, 99); _low.transform.position = new Vector3(70, Foot - 1, 0); _low.transform.localScale = new Vector3(220, 13, 1); _low.color = Color.clear; foreach (var m in _mist) m.S.color = Color.clear; foreach (var b in _bank) b.S.color = Haze;
        }

        void AddFall(Vector2 top, float h, float w)
        {
            var f = new Fall { Top = top, H = h, W = w, Phase = Random.value * 9, Drops = new SpriteRenderer[w > 1.2f ? 10 : 5] }; f.Sheet = Proc.Renderer("weep", transform, Streak, Proc.Unlit, Layers.World, Layers.SortY(Foot, 60)); f.Sheet.transform.position = new Vector3(top.x, top.y - h * 0.5f, 0); f.Sheet.transform.localScale = new Vector3(w, h / 8, 1);
            for (int i = 0; i < f.Drops.Length; i++) { f.Drops[i] = Proc.Renderer("drop", transform, Proc.Glow, Proc.Unlit, Layers.World, Layers.SortY(Foot, 61)); f.Drops[i].transform.localScale = new Vector3(w * Random.Range(0.25f, 0.5f), Random.Range(1.4f, 3.2f), 1); }
            f.Spray = Proc.Renderer("spray", transform, Proc.Puff, Proc.Unlit, Layers.Air, 110); f.Spray.transform.position = new Vector3(top.x, top.y - h + 0.6f, 0); f.Spray.transform.localScale = new Vector3(2.5f + w * 3.4f, 1.6f + w * 1.7f, 1); f.Spray.color = Color.clear; _falls.Add(f);
        }
        /// <summary>A thread of falling water: bright strands that fray toward the foot.</summary>
        internal static Sprite Streak => Proc.Make("weep", 32, 256, 32, (x, y) => { float t = 0.5f - y / 8; float spread = Mathf.Lerp(0.16f, 0.48f, t), n = Mathf.PerlinNoise(x * 11 + 3, y * 1.1f) * 0.65f + Mathf.PerlinNoise(x * 27, y * 2.6f + 8) * 0.35f, edge = Mathf.Clamp01((spread - Mathf.Abs(x)) * 9), a = edge * Mathf.Clamp01(n * 1.9f - 0.35f) * Mathf.Lerp(0.95f, 0.5f, t) * Mathf.Clamp01((1 - t) * 8) * Mathf.Clamp01(t * 30); return new Color(0.80f, 0.88f, 0.92f, a); });
        /// <summary>A crack running down from the parapet, wet along its edges.</summary>
        static Sprite Crack(int seed)
        {
            const int W = 224, H = 448; var d = new float[W * H]; var rng = new System.Random(93 + seed * 4); float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            void Walk(float x, float y, float dir, float width, int steps, int depth)
            {
                for (int i = 0; i < steps && width > 0.35f; i++)
                {
                    dir = Mathf.Lerp(dir + R(-0.22f, 0.22f), -Mathf.PI / 2, 0.06f); float turn = dir + R(-0.85f, 0.85f), len = R(3, 12), nx = x + Mathf.Cos(turn) * len, ny = y + Mathf.Sin(turn) * len;
                    int n = Mathf.CeilToInt(len); for (int k = 0; k <= n; k++) { float px = Mathf.Lerp(x, nx, k / (float)n), py = Mathf.Lerp(y, ny, k / (float)n); int r = Mathf.CeilToInt(width) + 1; for (int j = -r; j <= r; j++) for (int q = -r; q <= r; q++) { int ix = (int)px + q, iy = (int)py + j; if (ix < 0 || iy < 0 || ix >= W || iy >= H) continue; float a = Mathf.Clamp01(width * R(0.8f, 1.1f) - Mathf.Sqrt(q * q + j * j) + 0.5f); int at = iy * W + ix; if (a > d[at]) d[at] = a; } }
                    x = nx; y = ny; width *= R(0.97f, 0.998f); if (depth < 3 && R(0, 1) < 0.2f) Walk(x, y, dir + R(0.5f, 1.1f) * (R(0, 1) < 0.5f ? -1 : 1), width * R(0.35f, 0.65f), steps / 2, depth + 1);
                }
            }
            Walk(W * 0.5f, H - 4, -Mathf.PI / 2, 2.3f, 90, 0);
            return Proc.Make("gate_crack" + seed, W, H, 16.4f, (x, y) =>
            {
                int ix = Mathf.Clamp((int)((x + 0.5f) * W), 0, W - 1), iy = Mathf.Clamp((int)((y / (H / (float)W) + 0.5f) * H), 0, H - 1); float a = d[iy * W + ix], wet = 0; for (int k = 3; k < 48; k += 6) { int q = iy + k; if (q < H) wet = Mathf.Max(wet, d[q * W + ix] * (1 - k / 50f)); }
                float lit = ix > 1 && iy < H - 2 ? d[(iy + 2) * W + ix - 2] : 0; Color c = new Color(0.02f, 0.025f, 0.035f, Mathf.Max(a * 0.97f, wet * 0.46f)); return lit > 0.3f && a < 0.2f ? Color.Lerp(c, new Color(0.72f, 0.64f, 0.52f, 0.4f), 0.6f) : c;
            });
        }

        void Update()
        {
            float dt = Time.deltaTime; _t += dt; foreach (var c in _bank) Drift(c, dt); if (!_live) { var v = CameraRig.I != null ? CameraRig.I.View.yMax : 0; if (_curtain.enabled != v > Foot - 8) { bool on = v > Foot - 8; _curtain.enabled = on; foreach (var c in _bank) c.S.enabled = on; } return; }
            foreach (var f in _falls) { f.Sheet.color = new Color(0.92f, 0.96f, 1, 0.74f + 0.22f * Mathf.PerlinNoise(_t * 3, f.Phase)); float n = f.Drops.Length; for (int i = 0; i < f.Drops.Length; i++) { float k = Mathf.Repeat(_t * (0.30f + 5 / (f.H + 18)) + f.Phase + i / n, 1); f.Drops[i].transform.position = new Vector3(f.Top.x + Mathf.Sin(f.Phase * 3 + i * 2.4f) * f.W * 0.24f, f.Top.y - k * k * f.H, 0); f.Drops[i].color = new Color(0.92f, 0.97f, 1, 0.6f * (1 - k * 0.5f)); } f.Spray.color = new Color(0.82f, 0.87f, 0.92f, (0.28f + 0.08f * Mathf.Sin(_t * 2 + f.Phase)) * _open); }
            foreach (var c in _mist) { Drift(c, dt); c.S.color = new Color(0.70f, 0.76f, 0.85f, _open * c.A); } _low.color = new Color(0.62f, 0.69f, 0.80f, 0.42f * _open); _glow.color = new Color(1, 0.50f, 0.22f, 0.34f * _open);
            for (int i = 0; i < _glints.Count; i++) { var g = _glints[i]; float a = Mathf.Max(0, Mathf.Sin(_t * g.W + g.P)); a *= a * a; g.S.color = new Color(1, 0.86f, 0.60f, a * g.A * _open); g.S.transform.position = new Vector3(g.X + Mathf.Sin(_t * 0.3f + g.P) * 0.8f, g.Y - Mathf.Repeat(_t * 0.12f + g.P, 1) * 0.5f, 0); }
            for (int i = 0; i < _birds.Count; i++) { var b = _birds[i]; float a = _t * (8 + i % 4 * 2.5f) + i * 47, r = 4 + i % 5 * 1.6f; Vector2 c = new Vector2(38 + i % 3 * 26, Foot + 12 + i % 4 * 5); b.enabled = true; b.transform.SetPositionAndRotation(c + new Vector2(Mathf.Cos(a * Mathf.Deg2Rad) * r, Mathf.Sin(a * Mathf.Deg2Rad) * r * 0.45f), Quaternion.Euler(0, 0, a + 90)); b.transform.localScale = new Vector3(0.7f, 0.7f * (0.75f + 0.25f * Mathf.Sin(_t * 12 + i)), 1); b.color = new Color(1, 0.95f, 0.86f, _open); }
        }
        void Drift(Cloud c, float dt) { var p = c.S.transform.position; p.x = 70 + Mathf.Sin(_t * 0.022f * c.Speed + c.A * 9) * 30; c.S.transform.position = p; }

        /// <summary>Draw back slowly, let the haze go, and leave the picture alone.</summary>
        public IEnumerator Reveal(MissionScript m)
        {
            var squad = SquadController.I; squad.InputEnabled = false; _live = true; _curtain.enabled = true; foreach (var c in _bank) c.S.enabled = true; AudioDirector.Music(null, 2); AudioDirector.Ambient("amb_water"); Vector2 from = CameraRig.I.Center; float size = CameraRig.I.View.height * 0.5f; var rig = CameraRig.I;
            int n = 0; foreach (var r in squad.Rigs) if (r.Brain != null && r != squad.Active) { float x = Mathf.Clamp((squad.Active != null ? squad.Active.Position.x : 63) + (n++ % 2 == 0 ? 5 : -5), 8, 132); r.Brain.SetOrder(Order.MoveTo(World.I.Nav.NearestWalkable(new Vector2(x, 190.5f), r.Def.Move, r.Def.Radius))); }
            var up = new Vector2(70, Foot + 16); rig.Focus = from; rig.FocusSize = size; yield return new WaitForSeconds(0.9f);
            const float Length = 11.5f; for (float t = 0; t < Length; t += Time.deltaTime)
            {
                float k = t / Length, e = k * k * k * (k * (6 * k - 15) + 10); rig.Focus = Vector2.Lerp(from, up, e); rig.FocusSize = Mathf.Lerp(size, 33, e); _open = Carve.Ease((k - 0.22f) / 0.6f); var c = Haze; c.a = 1 - Carve.Ease((k - 0.16f) / 0.42f); _curtain.color = c;
                for (int i = 0; i < _bank.Count; i++) { c = Color.Lerp(Haze, new Color(0.80f, 0.78f, 0.76f), _open); c.a = _bank[i].A * (1 - Carve.Ease((k - 0.30f - i * 0.10f) / 0.42f)); _bank[i].S.color = c; } yield return null;
            }
            _curtain.enabled = false; foreach (var c in _bank) c.S.enabled = false; _open = 1; StartCoroutine(Breathe(rig, up)); AudioDirector.Play("thunder", up, 0.35f); yield return new WaitForSeconds(2.6f);
        }
        /// <summary>The camera never quite stops.</summary>
        IEnumerator Breathe(CameraRig rig, Vector2 up) { for (float t = 0; t < 14 && rig != null && rig.Focus.HasValue; t += Time.deltaTime) { rig.Focus = up + new Vector2(0, t * 0.14f); yield return null; } }
    }
}
