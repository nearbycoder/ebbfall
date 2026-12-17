using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>One sprite sheet of headings (or animation frames), cut into sprites whose pivot is the unit origin.</summary>
    public class UnitSheet
    {
        public Sprite[] Frames; public int Count; public float Cell;
        /// <summary>Single plain shape that is simply rotated (fallback art).</summary>
        public bool Free;
        /// <summary>Rendered for one or two headings only: buildings and the excavator. Never rotated.</summary>
        public bool Rigid => !Free && Count <= 2;
    }

    /// <summary>
    /// Everything needed to draw one kind of unit: sheets from Resources/Art/Units plus mount, muzzle and lamp positions.
    /// When the files are missing a plain shape is built instead, so gameplay never depends on art landing first.
    /// </summary>
    public class UnitArt
    {
        public string Id; public UnitSheet Hull, Turret, Shadow, Deployed, DeployedTurret, DeployedShadow, Rotor, RotorShadow, HullBroken, LegsBroken, Wheel; public Sprite Wreck;
        public Vector3 Mount; public Vector3[] Muzzles, Muzzles2, Lamps, Exhausts; public Color[] LampColors; public float RotorFps = 24; public Vector3[] RotorMounts = { Vector3.zero }; public Vector3 RotorPos => RotorMounts[0]; public bool RotorByHeading;
        /// <summary>Lamps that turn with the gun, and the extra parts of the bosses.</summary>
        public Vector3[] TurretLamps, Legs, Fires; public Vector3 WheelMount; public int WheelFrames; public float WheelFps;
        public bool IsFallback;

        static readonly Dictionary<string, UnitArt> _cache = new Dictionary<string, UnitArt>();
        const string Dir = "Art/Units/";

        public static UnitArt Get(UnitDef def)
        {
            if (_cache.TryGetValue(def.Id, out var a)) return a;
            a = def.Id == "marrow_leg" ? Blank(def) : Load(def) ?? Fallback(def); _cache[def.Id] = a; return a;
        }

        static readonly string[] Parts = { "_hull", "_shadow", "_turret", "_deployed", "_deployed_shadow", "_deployed_turret", "_rotor", "_rotor_shadow", "_wreck", "_hull_broken", "_legs_broken", "_wheel" };
        static readonly string[] Common = { "bailiff", "assessor", "notary", "collector", "auditor", "tollgun", "usher", "summons", "tanker", "hauler" };
        /// <summary>Bring the usual suspects into memory a sheet at a time so reinforcements do not cause a hitch when they arrive.</summary>
        internal static System.Collections.IEnumerator Warm()
        {
            foreach (var id in Common)
            {
                if (_cache.ContainsKey(id)) continue; var json = Resources.LoadAsync<TextAsset>(Dir + id); yield return json; if (json.asset == null) continue;
                foreach (var p in Parts) yield return Resources.LoadAsync<Texture2D>(Dir + id + p); Get(UnitCatalog.Get(id)); yield return null;
            }
        }

        static UnitArt Load(UnitDef def)
        {
            var txt = Resources.Load<TextAsset>(Dir + def.Id); var hull = Resources.Load<Texture2D>(Dir + def.Id + "_hull");
            if (txt == null || hull == null) return null;
            var j = MiniJson.Parse(txt.text) as Dictionary<string, object>; if (j == null) { Debug.LogWarning("Bad unit json: " + def.Id); return null; }
            int headings = (int)Num(j, "headings", 32), cols = (int)Num(j, "cols", 8); var a = new UnitArt { Id = def.Id };
            a.Hull = Sheet(hull, j, "hull", headings, cols, 4, 0); float cell = a.Hull.Cell, lift = Lift(j, "hull", 0);
            a.Shadow = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_shadow"), j, "shadow", headings, cols, cell, lift);
            a.Turret = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_turret"), j, "turret", headings, cols, cell, 0);
            a.Deployed = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_deployed"), j, "deployed", headings, cols, cell, lift);
            a.DeployedShadow = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_deployed_shadow"), j, "deployed", headings, cols, cell, lift);
            a.DeployedTurret = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_deployed_turret"), j, "deployed_turret", headings, cols, a.Turret != null ? a.Turret.Cell : cell, Lift(j, "turret", 0));
            var rt = Resources.Load<Texture2D>(Dir + def.Id + "_rotor");
            if (rt != null)
            {
                var r = j.TryGetValue("rotor", out var ro) ? ro as Dictionary<string, object> : null; int frames = r != null ? (int)Num(r, "frames", 0) : 0;
                a.RotorByHeading = frames <= 0; int rc = r != null ? (int)Num(r, "cols", frames > 0 ? Mathf.Min(frames, cols) : cols) : cols;
                a.Rotor = Sheet(rt, j, "rotor", frames > 0 ? frames : headings, rc, cell, 0);
                a.RotorShadow = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_rotor_shadow"), j, "rotor", frames > 0 ? frames : headings, rc, cell, 0);
                if (r != null) { a.RotorFps = Num(r, "fps", 24); a.RotorMounts = Vecs(r, "mounts") ?? new[] { Vec(r, "pos", Vec(r, "mount", Vector3.zero)) }; }
            }
            a.Mount = Vec(j, "mount", new Vector3(0, 0, 1)); a.Muzzles = Vecs(j, "muzzles") ?? new[] { new Vector3(def.Radius, 0, 0.8f) };
            a.Muzzles2 = Vecs(j, "muzzles2") ?? Vecs(j, "secondary_muzzles") ?? Vecs(j, "muzzles_secondary"); a.Lamps = Vecs(j, "lamps") ?? Vecs(j, "headlights"); a.LampColors = Colors(j, "lamps"); a.Exhausts = Vecs(j, "exhausts") ?? Vecs(j, "exhaust");
            a.TurretLamps = Vecs(j, "turretLamps"); a.Legs = Vecs(j, "legs"); if (a.Lamps == null) a.Lamps = new Vector3[0];
            if (j.TryGetValue("broken", out var bo) && bo is Dictionary<string, object> bd) a.Fires = Vecs(bd, "fires");
            a.HullBroken = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_hull_broken"), j, "hull", headings, cols, 4, 0);
            if (j.TryGetValue("legsBroken", out var lo) && lo is Dictionary<string, object> ld) a.LegsBroken = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_legs_broken"), j, "legsBroken", (int)(Num(ld, "cols", 4) * Num(ld, "rows", 2)), 4, 4, 0);
            if (j.TryGetValue("wheel", out var who) && who is Dictionary<string, object> wh) { a.WheelFrames = (int)Num(wh, "frames", 12); a.WheelFps = Num(wh, "fps", 14); var mounts = Vecs(wh, "mounts"); a.WheelMount = mounts != null ? mounts[0] : Vector3.zero; a.Wheel = Sheet(Resources.Load<Texture2D>(Dir + def.Id + "_wheel"), j, "wheel", a.WheelFrames * (int)Num(wh, "rows", 1), 12, 4, 0); }
            var w = Resources.Load<Texture2D>(Dir + def.Id + "_wreck");
            if (w != null)
            {
                float wc = cell, wl = lift; if (j.TryGetValue("wreck", out var wo) && wo is Dictionary<string, object> wd) { wc = Num(wd, "cell", cell); wl = Num(wd, "lift", lift); }
                a.Wreck = Sprite.Create(w, new Rect(0, 0, w.width, w.height), new Vector2(0.5f, 0.5f - wl / wc), w.width / wc, 0, SpriteMeshType.FullRect);
            }
            return a;
        }

        static float Lift(Dictionary<string, object> j, string key, float d) => j.TryGetValue(key, out var o) && o is Dictionary<string, object> m ? Num(m, "lift", d) : d;
        static UnitSheet Sheet(Texture2D t, Dictionary<string, object> j, string key, int count, int cols, float cell, float lift)
        {
            if (t == null) return null;
            if (j.TryGetValue(key, out var o) && o is Dictionary<string, object> m) { cell = Num(m, "cell", cell); lift = Num(m, "lift", lift); cols = (int)Num(m, "cols", cols); count = (int)Num(m, "headings", count); }
            int rows = Mathf.Max(1, Mathf.CeilToInt(count / (float)cols)); float px = t.width / (float)cols, py = t.height / (float)rows; var s = new UnitSheet { Count = count, Cell = cell, Frames = new Sprite[count] };
            for (int i = 0; i < count; i++)
            {
                int c = i % cols, r = i / cols;
                // The importer rounds odd sheet sizes to multiples of four, so the last column can overrun by a hair, and Sprite.Create refuses that.
                float x = c * px, y = Mathf.Max(0, t.height - (r + 1) * py);
                s.Frames[i] = Sprite.Create(t, new Rect(x, y, Mathf.Min(px, t.width - x), Mathf.Min(py, t.height - y)), new Vector2(0.5f, 0.5f - lift / cell), px / cell, 0, SpriteMeshType.FullRect);
            }
            return s;
        }

        // ---- json access ----
        internal static float Num(Dictionary<string, object> j, string k, float d) => j.TryGetValue(k, out var v) && v is double n ? (float)n : d;
        static Vector3 V3(object o, Vector3 d) { if (!(o is List<object> l) || l.Count < 2) return d; float F(int i) => i < l.Count && l[i] is double n ? (float)n : 0; return new Vector3(F(0), F(1), F(2)); }
        static Vector3 Vec(Dictionary<string, object> j, string k, Vector3 d) => j.TryGetValue(k, out var v) ? V3(v, d) : d;
        static object Pos(object o) => o is Dictionary<string, object> m ? (m.TryGetValue("pos", out var p) ? p : m.TryGetValue("at", out p) ? p : null) : o;
        static Vector3[] Vecs(Dictionary<string, object> j, string k)
        {
            if (!j.TryGetValue(k, out var v) || !(v is List<object> l) || l.Count == 0) return null;
            if (l[0] is double) return new[] { V3(v, Vector3.zero) };
            var r = new Vector3[l.Count]; for (int i = 0; i < r.Length; i++) r[i] = V3(Pos(l[i]), Vector3.zero); return r;
        }
        static Color[] Colors(Dictionary<string, object> j, string k)
        {
            if (!j.TryGetValue(k, out var v) || !(v is List<object> l)) return null; bool any = false; var r = new Color[l.Count];
            for (int i = 0; i < r.Length; i++) { r[i] = Color.clear; if (l[i] is Dictionary<string, object> m && m.TryGetValue("color", out var c) && c is string s && ColorUtility.TryParseHtmlString(s, out var col)) { r[i] = col; any = true; } }
            return any ? r : null;
        }

        // ---- fallback shapes ----
        static UnitArt Fallback(UnitDef d)
        {
            Debug.LogWarning("No art for unit " + d.Id + ", using a plain shape"); var a = new UnitArt { Id = d.Id, IsFallback = true }; float r = d.Radius, l = r * 1.25f, w = r * 0.85f, cell = r * 4;
            Color body = d.Team == Team.Halyard ? Palette.Rust : d.Team == Team.Authority ? Palette.Ceramic : Palette.Bone, trim = d.Team == Team.Authority ? Palette.Cobalt : Palette.Salt, dark = new Color(0.13f, 0.15f, 0.18f);
            bool tracked = d.Move == MoveKind.Tracked, round = d.Move == MoveKind.Hover || d.Move == MoveKind.Air || d.Move == MoveKind.Static; int px = Mathf.Clamp(Mathf.CeilToInt(cell * 48), 64, 512);
            a.Hull = One(Proc.Make("uf_h_" + d.Id, px, px, px / cell, (x, y) =>
            {
                x *= cell; y *= cell; float tr = tracked ? Mathf.Min(Proc.Box(x, y - w, l, r * 0.26f, 0.1f), Proc.Box(x, y + w, l, r * 0.26f, 0.1f)) : 1, b = round ? Proc.Box(x, y, l * 0.8f, w, r * 0.5f) : Proc.Box(x, y, l * 0.95f, w * 0.85f, r * 0.25f);
                Color c = Color.clear; c = Proc.Over(c, dark, tr); c = Proc.Over(c, dark, b - 0.06f); c = Proc.Over(c, body, b + 0.02f); c = Proc.Over(c, trim, Mathf.Max(b + 0.1f, Mathf.Abs(x - l * 0.45f) - r * 0.12f)); return c;
            }));
            a.Shadow = One(Proc.Make("uf_s_" + d.Id, px / 2, px / 2, px / 2f / cell, (x, y) => new Color(0, 0, 0, 0.5f * Mathf.Clamp01(0.5f - Proc.Box(x * cell - 0.2f, y * cell + 0.2f, l, w, r * 0.4f) * 5))));
            if (d.HasTurret) a.Turret = One(Proc.Make("uf_t_" + d.Id, px, px, px / cell, (x, y) =>
            {
                x *= cell; y *= cell; float br = Proc.Box(x - r * 0.95f, y, r * 0.75f, r * 0.08f, 0.02f), t = Proc.Box(x, y, r * 0.5f, r * 0.42f, r * 0.2f);
                Color c = Color.clear; c = Proc.Over(c, dark, br); c = Proc.Over(c, dark, t - 0.05f); c = Proc.Over(c, Color.Lerp(body, Color.white, 0.18f), t + 0.02f); return c;
            }));
            a.Mount = new Vector3(0, 0, 0.6f); a.Muzzles = new[] { new Vector3(r * 1.6f, 0, 0.1f) }; a.Lamps = new[] { new Vector3(l, w * 0.5f, 0.4f), new Vector3(l, -w * 0.5f, 0.4f) };
            return a;
        }
        /// <summary>Parts that are drawn by the machine they belong to.</summary>
        static UnitArt Blank(UnitDef d) { var s = One(Proc.Make("blank", 4, 4, 4, (x, y) => Color.clear)); return new UnitArt { Id = d.Id, Hull = s, Lamps = new Vector3[0], Muzzles = new[] { Vector3.zero } }; }
        static UnitSheet One(Sprite s) => new UnitSheet { Count = 1, Free = true, Frames = new[] { s }, Cell = s.bounds.size.x };
    }

    /// <summary>Small sprites drawn from distance functions at start-up: rings, tracers, markers, fallback hulls.</summary>
    public static class Proc
    {
        static readonly Dictionary<string, Sprite> _cache = new Dictionary<string, Sprite>();
        /// <summary>f receives centred coordinates in -0.5..0.5 of the texture width and returns straight-alpha colour.</summary>
        public static Sprite Make(string key, int w, int h, float ppu, System.Func<float, float, Color> f)
        {
            if (_cache.TryGetValue(key, out var s) && s != null) return s;
            var t = new Texture2D(w, h, TextureFormat.RGBA32, true) { name = key, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear }; var px = new Color[w * h];
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) px[y * w + x] = f((x + 0.5f) / w - 0.5f, ((y + 0.5f) / h - 0.5f) * h / w);
            t.SetPixels(px); t.Apply(true, true); s = Sprite.Create(t, new Rect(0, 0, w, h), new Vector2(0.5f, 0.5f), ppu, 0, SpriteMeshType.FullRect); _cache[key] = s; return s;
        }
        public static float Box(float x, float y, float hx, float hy, float r)
        {
            float dx = Mathf.Abs(x) - hx + r, dy = Mathf.Abs(y) - hy + r; return Mathf.Min(Mathf.Max(dx, dy), 0) + new Vector2(Mathf.Max(dx, 0), Mathf.Max(dy, 0)).magnitude - r;
        }
        /// <summary>Paint a colour over another where the distance is negative, with about 1.5 px of smoothing at 48 px per unit.</summary>
        public static Color Over(Color under, Color c, float dist) { float a = Mathf.Clamp01(0.5f - dist * 32) * c.a; if (a <= 0) return under; float o = a + under.a * (1 - a); var r = (c * a + under * (under.a * (1 - a))) / o; r.a = o; return r; }

        public static Sprite Glow => Make("glow", 64, 64, 64, (x, y) => { float d = Mathf.Clamp01(1 - Mathf.Sqrt(x * x + y * y) * 2); return new Color(1, 1, 1, d * d * (3 - 2 * d) * d); });
        public static Sprite Puff => Make("puff", 128, 128, 128, (x, y) =>
        {
            float d = Mathf.Sqrt(x * x + y * y) * 2, n = Mathf.PerlinNoise(x * 5 + 11, y * 5 + 5) * 0.55f + Mathf.PerlinNoise(x * 11 + 3, y * 11 + 9) * 0.3f + Mathf.PerlinNoise(x * 23 + 7, y * 23 + 2) * 0.15f;
            float a = Mathf.Clamp01(Mathf.Exp(-d * d * 2.6f) * 1.15f - 0.1f - (1 - n) * 0.5f * d); a = a * a * (3 - 2 * a); float s = Mathf.Lerp(0.74f, 1.05f, Mathf.Clamp01(0.5f + (n - 0.5f) * 0.9f + (y - x) * 0.75f)); return new Color(s, s, s * 1.01f, a);
        });
        /// <summary>Draw everything once while the mission is loading rather than on the first shot.</summary>
        public static void Prewarm()
        {
            _ = Glow; _ = Puff; _ = Marker; _ = Disc; for (int i = 1; i <= StrokeSteps; i++) Stroke(i / (float)StrokeSteps); _ = Bang; _ = Eye; Tracer(true); Tracer(false); Ring(0.05f, 24, 0.62f); Ring(0.045f, 0); Ring(0.03f, 36, 0.5f); _ = Lit; _ = Unlit; _ = Hot; _ = Additive;
            for (int i = 0; i < 2; i++) { RoundSprites.Rocket(i == 0); RoundSprites.Missile(i == 0); RoundSprites.Mine(i == 0); } _ = RoundSprites.Shell; _ = RoundSprites.Bomb;
        }
        // Paint as it looks after forty years outdoors (worn palette of the design bible).
        public static readonly Color RedLead = Palette.Hex(0x9A4A30), Enamel = Palette.Hex(0xA3A6A3), WornCobalt = Palette.Hex(0x3F5187), WornBrass = Palette.Hex(0xA07A3A), DirtyWhite = Palette.Hex(0x9C9482), WornGreen = Palette.Hex(0x3C5653);
        /// <summary>Dirt, chips and rust for small drawn things, so they sit beside the rendered machines.</summary>
        public static Color Grit(Color c, float x, float y, float amount = 1)
        {
            if (c.a <= 0) return c; float n = Mathf.PerlinNoise(x * 9 + 7.3f, y * 9 + 3.1f) * 0.6f + Mathf.PerlinNoise(x * 23 + 1.7f, y * 23 + 9.2f) * 0.4f, k = Mathf.Lerp(1, Mathf.Lerp(0.58f, 1.12f, n), amount), rust = Mathf.Clamp01((Mathf.PerlinNoise(x * 14 + 31, y * 14 + 17) - 0.6f) * 6) * 0.75f * amount;
            var r = Color.Lerp(c * k, new Color(0.27f, 0.16f, 0.1f), rust); r.a = c.a; return r;
        }
        public static Sprite Pixel => Make("pixel", 4, 4, 4, (x, y) => Color.white);
        /// <summary>Tracer: white-hot head at +X, coloured tail fading to -X. One unit long. Orange for Halyard, blue for the Authority.</summary>
        static readonly Sprite[] _tracer = new Sprite[2];
        public static Sprite Tracer(bool foe) { int i = foe ? 1 : 0; if (_tracer[i] == null) _tracer[i] = DrawTracer(foe); return _tracer[i]; }
        static Sprite DrawTracer(bool foe) => Make(foe ? "tracer_f" : "tracer_h", 128, 24, 128, (x, y) =>
        {
            float t = x + 0.5f, w = 0.088f * Mathf.Sqrt(Mathf.Clamp01(t * 1.05f)), v = Mathf.Clamp01(1 - Mathf.Abs(y) / Mathf.Max(0.004f, w)), head = Mathf.Clamp01((1 - t) * 14), core = Mathf.Clamp01(v * 2.6f - 1.15f) * Mathf.Clamp01(t * 1.7f - 0.35f);
            Color edge = foe ? new Color(0.2f, 0.36f, 1f) : new Color(1f, 0.36f, 0.06f), c = Color.Lerp(edge, foe ? new Color(0.9f, 0.95f, 1) : new Color(1, 0.96f, 0.8f), core); c.a = Mathf.Clamp01(v * 1.9f) * head * Mathf.Pow(t, 1.4f); return c;
        });
        public static Sprite Ring(float thickness, int dashes, float fill = 0.5f) => Make("ring_" + thickness + "_" + dashes + "_" + fill, 256, 256, 256, (x, y) =>
        {
            float d = Mathf.Sqrt(x * x + y * y) * 2, e = 2f / 128, a = Mathf.Clamp01((0.97f - d) / e) * Mathf.Clamp01((d - 0.97f + thickness) / e);
            if (dashes > 0) { float k = Mathf.Repeat(Mathf.Atan2(y, x) / (Mathf.PI * 2) * dashes, 1); a *= Mathf.Clamp01((fill * 0.5f - Mathf.Abs(k - 0.5f)) * 256 / dashes * 1.5f); }
            return new Color(1, 1, 1, a);
        });
        /// <summary>Ring under the rig being driven: four heavy arcs on a dark keyline so it reads on sand, salt and water alike.</summary>
        public static Sprite Marker => Make("marker", 256, 256, 256, (x, y) =>
        {
            float d = Mathf.Sqrt(x * x + y * y) * 2, k = Mathf.Abs(Mathf.Repeat(Mathf.Atan2(y, x) / (Mathf.PI * 2) * 4, 1) - 0.5f) * 2, arc = (k - 0.74f) * 0.78f, r = Mathf.Abs(d - 0.91f); float ink = Mathf.Max(r - 0.075f, arc - 0.03f), main = Mathf.Max(r - 0.044f, arc);
            Color c = Color.clear; c.a = 0; float a = Mathf.Clamp01(0.5f - ink * 64) * 0.5f, b = Mathf.Clamp01(0.5f - main * 64), glow = Mathf.Clamp01(1 - Mathf.Abs(d - 0.8f) * 6) * 0.1f; float o = Mathf.Max(b, Mathf.Max(a, glow)); float w = b / Mathf.Max(0.001f, o); return new Color(Mathf.Lerp(0.07f, 1, w), Mathf.Lerp(0.09f, 1, w), Mathf.Lerp(0.12f, 1, w), o);
        });
        public static Sprite Disc => Make("disc", 128, 128, 128, (x, y) => { float d = Mathf.Sqrt(x * x + y * y) * 2; return new Color(1, 1, 1, Mathf.Clamp01((0.98f - d) * 50) * (0.35f + 0.65f * d * d)); });
        /// <summary>
        /// Hull left, as one stroke of a paint stick over a smear of tar, 1 unit long. The stroke stops where the hull does; the bare tar and a pale tick at the
        /// far end show how long it was. The tar carries it on salt, the tick and the paint on dark water.
        /// </summary>
        public const int StrokeSteps = 24; static readonly Sprite[] _strokes = new Sprite[StrokeSteps + 1];
        public static Sprite Stroke(float full) { int n = Mathf.Clamp(Mathf.CeilToInt(full * StrokeSteps), 1, StrokeSteps); if (_strokes[n] == null) _strokes[n] = DrawStroke(n); return _strokes[n]; }
        static Sprite DrawStroke(int n) => Make("stroke_" + n, 160, 36, 160, (x, y) =>
        {
            float rag = (Mathf.PerlinNoise(x * 17 + 3, y * 30 + 7) - 0.5f) * 0.030f + (Mathf.PerlinNoise(x * 60 + 3, y * 60 + 7) - 0.5f) * 0.018f, sag = 0.012f * Mathf.Sin(x * 5 + 0.6f), v = Mathf.Abs(y - sag), len = 0.455f;
            float tar = Mathf.Max(v - Mathf.Lerp(0.082f, 0.060f, x + 0.5f), Mathf.Abs(x) - len) + rag, a = Mathf.Clamp01(0.5f - tar * 60) * 0.72f;
            float end = Mathf.Lerp(-len, len, n / (float)StrokeSteps) - 0.022f, paint = Mathf.Max(v - Mathf.Lerp(0.050f, 0.034f, x + 0.5f), Mathf.Max(-len + 0.022f - x, x - end + (y - sag) * 0.45f)) + rag * 0.8f, b = Mathf.Clamp01(0.5f - paint * 90), dry = Mathf.Lerp(1, 0.80f, Mathf.Clamp01((Mathf.PerlinNoise(x * 9 + 40, y * 70) - 0.5f) * 4));
            float tick = Mathf.Clamp01(0.5f - (Mathf.Max(Mathf.Abs(x - len + 0.012f) - 0.008f, v - 0.066f) + rag * 0.3f) * 110) * 0.75f; float w = Mathf.Max(b * dry, tick * (1 - b)), o = Mathf.Max(b, Mathf.Max(a, tick)); return new Color(Mathf.Lerp(0.05f, 1, w), Mathf.Lerp(0.06f, 1, w), Mathf.Lerp(0.07f, 1, w), o);
        });
        public static Sprite Bang => Make("bang", 48, 64, 64, (x, y) =>
        {
            float d = Mathf.Min(Box(x, y - 0.14f, 0.085f - (0.2f - y) * 0.06f, 0.3f, 0.03f), Mathf.Sqrt(x * x + (y + 0.44f) * (y + 0.44f)) - 0.095f); Color c = Over(Color.clear, Palette.Ink, d - 0.05f); return Over(c, Color.white, d);
        });
        public static Sprite Eye => Make("eye", 64, 40, 64, (x, y) =>
        {
            float k = Mathf.Sqrt(x * x + (Mathf.Abs(y) + 0.32f) * (Mathf.Abs(y) + 0.32f)) - 0.56f, p = Mathf.Sqrt(x * x + y * y) - 0.105f; Color c = Over(Color.clear, Palette.Ink, k - 0.04f); c = Over(c, Color.white, Mathf.Max(k, -(k + 0.06f))); return Over(c, Color.white, p);
        });

        static Material _lit, _unlit, _add, _hot; static Material Mat(ref Material m, string shader, float dst, float boost)
        {
            if (m != null) return m; var s = Shader.Find(shader); if (s == null) { s = Shader.Find("Universal Render Pipeline/2D/Sprite-Unlit-Default") ?? Shader.Find("Sprites/Default"); Debug.LogWarning(shader + " missing"); }
            m = new Material(s) { name = shader }; m.SetFloat("_Dst", dst); m.SetFloat("_Boost", boost); return m;
        }
        public static Material Lit => Mat(ref _lit, "Ebbfall/UnitSprite", 10, 1);
        static Material _ours, _theirs, _neutral;
        /// <summary>Lit, with a thin edge light in the team colour so dark machines stay readable on dark ground. Stronger with high-contrast markers on.</summary>
        public static Material TeamLit(Team t)
        {
            var m = t == Team.Halyard ? Mat(ref _ours, "Ebbfall/UnitSprite", 10, 1) : t == Team.Authority ? Mat(ref _theirs, "Ebbfall/UnitSprite", 10, 1) : Mat(ref _neutral, "Ebbfall/UnitSprite", 10, 1);
            var c = t == Team.Halyard ? new Color(1, 0.55f, 0.34f) : t == Team.Authority ? new Color(0.62f, 0.74f, 1) : new Color(0.95f, 0.9f, 0.8f); c.a = SaveSystem.Data.Settings.HighContrastMarkers ? 1.1f : 0.5f; m.SetColor("_RimColor", c); return m;
        }
        /// <summary>Alpha-blended, ignores scene light.</summary>
        public static Material Unlit => Mat(ref _unlit, "Ebbfall/UnitGlow", 10, 1);
        /// <summary>Alpha-blended but bright: stays readable on pale salt where additive light washes out.</summary>
        public static Material Hot => Mat(ref _hot, "Ebbfall/UnitGlow", 10, 2.4f);
        /// <summary>Additive and bright enough to bloom.</summary>
        public static Material Additive => Mat(ref _add, "Ebbfall/UnitGlow", 1, 2.2f);
        public static SpriteRenderer Renderer(string name, Transform parent, Sprite s, Material m, string layer, int order = 0)
        {
            var go = new GameObject(name); if (parent != null) go.transform.SetParent(parent, false); var r = go.AddComponent<SpriteRenderer>(); r.sprite = s; r.sharedMaterial = m; r.sortingLayerName = layer; r.sortingOrder = order; return r;
        }
    }

    /// <summary>Just enough JSON to read the sprite metadata (JsonUtility cannot read nested arrays).</summary>
    static class MiniJson
    {
        public static object Parse(string s) { int i = 0; try { return Value(s, ref i); } catch (System.Exception) { return null; } }
        static void Ws(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }
        static object Value(string s, ref int i)
        {
            Ws(s, ref i); char c = s[i];
            if (c == '{')
            {
                var d = new Dictionary<string, object>(); i++; Ws(s, ref i); if (s[i] == '}') { i++; return d; }
                while (true) { Ws(s, ref i); string k = Str(s, ref i); Ws(s, ref i); i++; d[k] = Value(s, ref i); Ws(s, ref i); if (s[i++] == '}') return d; }
            }
            if (c == '[')
            {
                var l = new List<object>(); i++; Ws(s, ref i); if (s[i] == ']') { i++; return l; }
                while (true) { l.Add(Value(s, ref i)); Ws(s, ref i); if (s[i++] == ']') return l; }
            }
            if (c == '"') return Str(s, ref i);
            if (c == 't') { i += 4; return true; }
            if (c == 'f') { i += 5; return false; }
            if (c == 'n') { i += 4; return null; }
            int b = i; while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            return double.Parse(s.Substring(b, i - b), CultureInfo.InvariantCulture);
        }
        static string Str(string s, ref int i)
        {
            var b = new System.Text.StringBuilder(); i++;
            while (s[i] != '"') { if (s[i] == '\\') { i++; char e = s[i]; if (e == 'u') { b.Append((char)int.Parse(s.Substring(i + 1, 4), NumberStyles.HexNumber)); i += 4; } else b.Append(e == 'n' ? '\n' : e == 't' ? '\t' : e); } else b.Append(s[i]); i++; }
            i++; return b.ToString();
        }
    }
}
