using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The sea interface: one clock, one material, one wind. Every object of the interface is a <see cref="SeaThing"/> that this class ticks while it is
    /// on screen, so a screen never has to. Start with docs/UI.md, "Kit".
    /// </summary>
    public static class Sea
    {
        /// <summary>The one material behind every painted word and object. Batching depends on nobody making a second one.</summary>
        public static Material Ink { get; private set; }
        public static float T { get; private set; }
        /// <summary>Brightness of every lamp in the interface this frame, about 1. Steady when the player asked for fewer flashes.</summary>
        public static float Lamp { get; private set; } = 1;
        /// <summary>Wind that cloth and rope feel: about 1 on a still day, 4 in a storm. Follows the mission's weather, with gusts.</summary>
        public static float Wind { get; private set; } = 2;
        /// <summary>Reduced motion ("Fewer flashes"): no flicker, no strobing, small waves.</summary>
        public static bool Calm { get; private set; }
        /// <summary>Size of idle movement: 1, or 0.35 when calm.</summary>
        public static float Motion => Calm ? 0.35f : 1;
        /// <summary>Strength of jolts when something is hit, from the camera shake setting.</summary>
        public static float Jolt { get; private set; } = 1;
        /// <summary>Interface pixels per unit, for line widths that must not vanish.</summary>
        public static float PixelsPerUnit { get; private set; } = 1;

        static readonly List<SeaThing> Live = new List<SeaThing>(); static int _sweep;
        static readonly int IdTime = Shader.PropertyToID("_SeaTime"), IdLamp = Shader.PropertyToID("_SeaLamp"), IdPanel = Shader.PropertyToID("_SeaPanel");

        public static void Init()
        {
            if (Ink != null) return; SeaArt.Load(); Ink = new Material(Shader.Find("Ebbfall/SeaInk")) { name = "SeaInk" };
            Ink.SetTexture("_Atlas", Ui.Tex("UI/Sea/atlas")); Ink.SetTexture("_Letters", Ui.Tex("UI/Sea/letters")); Ink.SetTexture("_Noise", Ui.Tex("UI/Sea/noise")); Shader.SetGlobalTexture("_SeaNoise", Ui.Tex("UI/Sea/noise")); SeaTide.Still();
        }
        internal static void Join(SeaThing t) { if (!Live.Contains(t)) Live.Add(t); }
        internal static void Leave(SeaThing t) { int i = Live.IndexOf(t); if (i < 0) return; Live.RemoveAt(i); if (i <= _sweep) _sweep--; }

        /// <summary>Called once a frame by UiRoot, before the screens tick.</summary>
        internal static void Tick(float dt, Vector2 panel, float pixelsPerUnit)
        {
            SeaPerf.Frame(Live.Count); SeaPerf.In(); var s = SaveSystem.Data.Settings; Calm = s.ReduceFlashes; Jolt = Mathf.Clamp01(s.ScreenShake); PixelsPerUnit = pixelsPerUnit; T += dt;
            Lamp = Calm ? 1 : 0.94f + 0.05f * Mathf.Sin(T * 9.1f) * Mathf.Sin(T * 5.3f) + 0.04f * Mathf.Sin(T * 2.3f);
            var w = World.I; float blow = w != null && w.Ambience != null ? w.Ambience.Wind.magnitude : 1.6f; float gust = Mathf.Sin(T * 0.7f) * 0.45f + Mathf.Sin(T * 1.9f) * 0.22f; Wind = Mathf.Lerp(Wind, (0.9f + blow * 0.62f) * (1 + gust * Motion), 1 - Mathf.Exp(-dt * 4));
            Shader.SetGlobalFloat(IdTime, T); Shader.SetGlobalFloat(IdLamp, Lamp); Shader.SetGlobalVector(IdPanel, new Vector4(panel.x, panel.y, 1 / Mathf.Max(1, panel.x), 1 / Mathf.Max(1, panel.y)));
            for (_sweep = Live.Count - 1; _sweep >= 0; _sweep--) { if (_sweep < Live.Count) Live[_sweep].Run(dt); }
            SeaPerf.Out(ref SeaPerf.Steps);
        }

        // ---- easing shared by everything that moves ----
        /// <summary>Frame-rate independent version of "lerp by k every 60th of a second", the unit the prototype was tuned in.</summary>
        public static float Ease(float from, float to, float k, float dt) => Mathf.Lerp(to, from, Mathf.Pow(1 - k, dt * 60));
        public static Vector2 Ease(Vector2 from, Vector2 to, float k, float dt) => Vector2.Lerp(to, from, Mathf.Pow(1 - k, dt * 60));
        public static float Smooth(float a, float b, float x) { x = Mathf.Clamp01((x - a) / (b - a)); return x * x * (3 - 2 * x); }
        /// <summary>Repeatable number in 0..1 for an index.</summary>
        public static float Chance(int i) { float f = Mathf.Sin(i * 12.9898f + 4.1f) * 43758.547f; return f - Mathf.Floor(f); }
    }

    /// <summary>Pendulum with weight: bells, tags, lanterns, buoys. Push it and it finds its way back.</summary>
    public struct Swing
    {
        public float Angle, Speed;
        public void Push(float f) => Speed += f;
        public void Step(float dt, float rate, float damping, float rest = 0) { for (; dt > 0; dt -= 0.0167f) { float h = Mathf.Min(dt, 0.0167f); Speed += (-(Angle - rest) * rate * rate - Speed * damping) * h; Angle += Speed * h; } }
    }

    /// <summary>The paints. Words on the world use the first five; Print is for words on paper.</summary>
    public static class SeaPaint
    {
        public static readonly Color Cream = C("#FFF4DA"), Amber = C("#FFC65C"), Coral = C("#FF8A5E"), Dim = C("#F2E6C8"), Glow = C("#B8FFE0"), Print = C("#1B140E"), Stamp = C("#8E2A1C"), Cobalt = C("#25397C");
        static Color C(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }
    }

    /// <summary>One photographed piece of the atlas.</summary>
    public sealed class SeaPiece { public string Name; public float U0, V0, U1, V1, W, H, Aspect; }

    public static class SeaArt
    {
        [Serializable] class Row { public string name; public int x, y, w, h; }
        [Serializable] class File { public int width, height; public Row[] pieces; }
        static readonly Dictionary<string, SeaPiece> Map = new Dictionary<string, SeaPiece>(); public static float Width { get; private set; } = 2048;
        static readonly SeaPiece None = new SeaPiece { Name = "missing", W = 1, H = 1, Aspect = 1 };

        internal static void Load()
        {
            var t = Resources.Load<TextAsset>("UI/Sea/atlas"); if (t == null) { Debug.LogError("UI/Sea/atlas.json is missing"); return; }
            var f = JsonUtility.FromJson<File>(t.text); Width = f.width; Map.Clear();
            foreach (var r in f.pieces) Map[r.name] = new SeaPiece { Name = r.name, U0 = r.x / (float)f.width, U1 = (r.x + r.w) / (float)f.width, V0 = 1 - r.y / (float)f.height, V1 = 1 - (r.y + r.h) / (float)f.height, W = r.w, H = r.h, Aspect = r.h / (float)r.w };
        }
        /// <summary>Look a piece up once, when the object is made. Names: see art-src/ui-sea/pack.py.</summary>
        public static SeaPiece Get(string name) { if (Map.TryGetValue(name, out var p)) return p; Debug.LogWarning("No interface piece called " + name); return None; }
        public static bool Has(string name) => Map.ContainsKey(name);
    }

    /// <summary>
    /// Base of every object. It is drawn by <see cref="Paint"/>, steps itself while it is on screen, and never takes the pointer unless told to.
    /// Override Step to move; return true when the picture changed. Paint may draw outside the element's box.
    /// </summary>
    public abstract class SeaThing : VisualElement
    {
        bool _dirty = true; readonly Action<MeshGenerationContext> _draw;
        protected SeaThing()
        {
            Sea.Init(); pickingMode = PickingMode.Ignore; _draw = Draw; generateVisualContent += _draw; style.unityMaterial = new MaterialDefinition(Sea.Ink);
            RegisterCallback<AttachToPanelEvent>(_ => { Sea.Join(this); _dirty = true; Shown(); }); RegisterCallback<DetachFromPanelEvent>(_ => Sea.Leave(this));
        }
        internal void Run(float dt) { if (resolvedStyle.display == DisplayStyle.None) return; if (Step(dt) | _dirty) { _dirty = false; MarkDirtyRepaint(); } }
        void Draw(MeshGenerationContext c) { SeaPerf.In(); var p = SeaPen.Begin(); Paint(p); p.Submit(c); SeaPerf.Out(ref SeaPerf.Paints); }
        protected abstract void Paint(SeaPen pen);
        /// <summary>Advance by dt seconds of real time. Runs also while the game is paused.</summary>
        protected virtual bool Step(float dt) => false;
        /// <summary>The element has just come on screen.</summary>
        protected virtual void Shown() { }
        /// <summary>Ask for a repaint on the next tick.</summary>
        protected void Touch() => _dirty = true;
        /// <summary>Place the element absolutely, in the interface units of its parent.</summary>
        public SeaThing At(float x, float y) { style.position = Position.Absolute; style.left = x; style.top = y; return this; }
        protected void Fix(float w, float h) { style.width = w; style.height = h; style.flexShrink = 0; }
    }

    /// <summary>What the kit costs, logged every 240 frames as a SEAPERF line when the game is started with -seaperf (or ?seaperf on the web).</summary>
    static class SeaPerf
    {
        static int _on = -1, _n; static long _t0, _b0, _bytes; internal static long Steps, Paints; internal static int Verts, Draws; static float _wall; static bool Web => Application.platform == RuntimePlatform.WebGLPlayer;
        static long Bytes() => Web ? 0 : GC.GetAllocatedBytesForCurrentThread();
        internal static void In() { if (_on != 1) return; _b0 = Bytes(); _t0 = System.Diagnostics.Stopwatch.GetTimestamp(); }
        internal static void Out(ref long sum) { if (_on != 1) return; sum += System.Diagnostics.Stopwatch.GetTimestamp() - _t0; _bytes += Bytes() - _b0; }
        internal static void Frame(int things)
        {
            if (_on < 0) _on = UiArgs.Has("seaperf") ? 1 : 0; if (_on == 0 || ++_n < 240) return; double ms = 1000.0 / System.Diagnostics.Stopwatch.Frequency / _n;
            Debug.Log($"SEAPERF things={things} step={Steps * ms:0.000}ms paint={Paints * ms:0.000}ms verts={Verts / _n} draws={Draws / (float)_n:0.0} alloc={_bytes / _n}B frame={(Time.realtimeSinceStartup - _wall) * 1000 / _n:0.00}ms"); _n = 0; Steps = Paints = _bytes = 0; Verts = Draws = 0; _wall = Time.realtimeSinceStartup;
        }
    }
}
