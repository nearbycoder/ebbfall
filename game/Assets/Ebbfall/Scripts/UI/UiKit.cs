using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Small builders and asset lookups shared by every screen. Missing art never breaks a screen.</summary>
    public static class Ui
    {
        /// <summary>Sounds borrowed from the shared bank for the interface's smaller movements.</summary>
        public const string Tick = "ui_hover", Page = "ui_open", Stamp = "reload_ready";
        static readonly Dictionary<string, Texture2D> Cache = new Dictionary<string, Texture2D>();
        static readonly string[] Numbers = BuildNumbers();
        static readonly string[] Distances = new string[1000];
        /// <summary>"42 m", built once per value.</summary>
        public static string Metres(int v) { v = Mathf.Clamp(v, 0, 999); return Distances[v] ??= Numbers[v] + " m"; }
        static string[] BuildNumbers() { var n = new string[1000]; for (int i = 0; i < n.Length; i++) n[i] = i.ToString(); return n; }

        /// <summary>Digits without a string allocation for the small values the HUD shows all the time.</summary>
        public static string Num(int v) => v >= 0 && v < Numbers.Length ? Numbers[v] : v.ToString("#,0");
        public static string Clock(float seconds) { int s = Mathf.Max(0, Mathf.FloorToInt(seconds)); return $"{s / 60:00}:{s % 60:00}"; }

        /// <summary>Interface textures stay resident; they are small and used everywhere.</summary>
        public static Texture2D Tex(string path)
        {
            if (Cache.TryGetValue(path, out var t) && (t != null || t is null)) return t;   // a truly null entry means the art does not exist
            t = Resources.Load<Texture2D>(path); Cache[path] = t; return t;
        }
        /// <summary>Full-screen art is loaded per use so Resources.UnloadUnusedAssets can drop it again.</summary>
        public static Texture2D Story(string id) => string.IsNullOrEmpty(id) ? null : Resources.Load<Texture2D>("Art/Story/" + id);
        public static Texture2D Portrait(string id) => Resources.Load<Texture2D>("Art/Portraits/" + id);

        public static VisualElement El(string cls, params VisualElement[] children) => With(new VisualElement(), cls, children);
        public static T With<T>(T e, string cls, params VisualElement[] children) where T : VisualElement
        {
            if (!string.IsNullOrEmpty(cls)) foreach (var c in cls.Split(' ')) if (c.Length > 0) e.AddToClassList(c);
            foreach (var c in children) if (c != null) e.Add(c);
            return e;
        }
        public static Label Text(string text, string cls) { var l = With(new Label(text), cls); l.pickingMode = PickingMode.Ignore; return l; }
        public static UiIcon Icon(string id, string cls = null) => With(new UiIcon(id), "icon " + cls);
        public static VisualElement Space(float w, float h = 0) { var e = new VisualElement { pickingMode = PickingMode.Ignore }; e.style.width = w; e.style.height = h; e.style.flexShrink = 0; return e; }
        public static VisualElement Grow() { var e = new VisualElement { pickingMode = PickingMode.Ignore }; e.style.flexGrow = 1; return e; }
        /// <summary>Absolute, full-bleed, click-through layer.</summary>
        public static VisualElement Layer(string cls = null) { var e = El("layer " + cls); e.pickingMode = PickingMode.Ignore; return e; }
        public static VisualElement Picture(Texture2D t, string cls) { var e = Layer(cls); if (t != null) e.style.backgroundImage = new StyleBackground(t); return e; }

        public static void IgnorePicking(VisualElement e) { e.pickingMode = PickingMode.Ignore; for (int i = 0; i < e.hierarchy.childCount; i++) IgnorePicking(e.hierarchy[i]); }
        public static void Show(VisualElement e, bool on) { var d = on ? DisplayStyle.Flex : DisplayStyle.None; if (e.style.display != d) e.style.display = d; }
        public static void Move(VisualElement e, float x, float y) => e.style.translate = new Translate(x, y);
        public static void Scale(VisualElement e, float x, float y) => e.style.scale = new Scale(new Vector3(x, y, 1));
        public static Color Alpha(Color c, float a) { c.a = a; return c; }
        public static string RigIcon(string rigId) => "rig_" + rigId;
        public static string AbilityIcon(string ability) => string.IsNullOrEmpty(ability) ? "dash" : ability;
        /// <summary>"dig_in" becomes "Dig in".</summary>
        public static string Pretty(string id) { if (string.IsNullOrEmpty(id)) return ""; id = id.Replace('_', ' '); return char.ToUpperInvariant(id[0]) + id.Substring(1); }
    }

    /// <summary>White-on-clear icon tinted by USS. Draws a small buoy mark when the art is missing.</summary>
    public class UiIcon : VisualElement
    {
        string _id; bool _missing;
        public UiIcon(string id) { pickingMode = PickingMode.Ignore; generateVisualContent += Draw; Set(id); }
        public void Set(string id)
        {
            if (_id == id) return; _id = id; var t = Ui.Tex("Art/Icons/" + id); _missing = t == null;
            style.backgroundImage = t == null ? new StyleBackground(StyleKeyword.None) : new StyleBackground(t); MarkDirtyRepaint();
        }
        void Draw(MeshGenerationContext m)
        {
            if (!_missing) return; var p = m.painter2D; var c = contentRect.center; float r = Mathf.Min(contentRect.width, contentRect.height) * 0.3f;
            var tint = resolvedStyle.unityBackgroundImageTintColor; p.strokeColor = tint == Color.white ? resolvedStyle.color : tint; p.lineWidth = r * 0.28f; p.BeginPath(); p.Arc(c, r, 0, 360); p.ClosePath(); p.Stroke();
            p.fillColor = p.strokeColor; p.BeginPath(); p.Arc(c, r * 0.3f, 0, 360); p.ClosePath(); p.Fill();
        }
    }

    /// <summary>
    /// The one button. A printed block sitting slightly off-register above its own shadow; pressing it pushes it into the paper.
    /// Works with mouse, keyboard and gamepad through UI Toolkit navigation events.
    /// </summary>
    public class UiButton : VisualElement
    {
        public readonly Label Caption; public readonly VisualElement Face; readonly Action _action; public string ClickSound = "ui_click";
        public UiButton(string text, Action action, string cls = null, string icon = null)
        {
            _action = action; focusable = true; tabIndex = 0; Ui.With(this, "btn " + cls);
            var shade = Ui.El("btn-shade"); shade.pickingMode = PickingMode.Ignore; Add(shade);
            Face = Ui.El("btn-face"); Face.pickingMode = PickingMode.Ignore; Add(Face);
            if (icon != null) Face.Add(Ui.Icon(icon, "btn-icon"));
            Caption = Ui.Text(text, "btn-text"); Face.Add(Caption);
            this.AddManipulator(new Clickable(Fire));
            RegisterCallback<NavigationSubmitEvent>(e => { Fire(); e.StopPropagation(); });
            RegisterCallback<PointerEnterEvent>(_ => { if (enabledInHierarchy) AudioDirector.PlayUi("ui_hover", 0.5f); });
            RegisterCallback<FocusEvent>(_ => { UiRoot.FocusSound(); (GetFirstAncestorOfType<ScrollView>())?.ScrollTo(this); });
        }
        void Fire() { if (!enabledInHierarchy) return; AudioDirector.PlayUi(ClickSound); _action?.Invoke(); }
    }

    /// <summary>A settings line that changes with left / right, the mouse, or a drag on the gauge.</summary>
    public class UiRow : VisualElement
    {
        public readonly Label Value; protected readonly VisualElement Area; readonly Action<int> _step;
        public UiRow(string label, Action<int> step, string cls = null)
        {
            _step = step; focusable = true; tabIndex = 0; Ui.With(this, "row " + cls);
            var flag = Ui.El("row-flag"); flag.pickingMode = PickingMode.Ignore; Add(flag);
            Add(Ui.Text(label, "row-label")); Area = Ui.El("row-area"); Add(Area); Value = Ui.Text("", "row-value");
            RegisterCallback<NavigationMoveEvent>(e =>
            {
                int d = e.direction == NavigationMoveEvent.Direction.Left ? -1 : e.direction == NavigationMoveEvent.Direction.Right ? 1 : 0;
                if (d == 0) return; Step(d); e.StopPropagation(); focusController?.IgnoreEvent(e);
            });
            RegisterCallback<FocusEvent>(_ => { UiRoot.FocusSound(); (GetFirstAncestorOfType<ScrollView>())?.ScrollTo(this); });
        }
        protected void Step(int d) { AudioDirector.PlayUi(Ui.Tick); _step?.Invoke(d); }
    }

    /// <summary>Ruler slider, printed like the staff of a tide gauge.</summary>
    public class UiSliderRow : UiRow
    {
        readonly float _min, _max, _inc; float _v; readonly Action<float> _set; readonly Func<float, string> _fmt; readonly VisualElement _gauge; bool _drag;
        public UiSliderRow(string label, float value, float min, float max, float inc, Func<float, string> fmt, Action<float> set) : base(label, null, "row-slider")
        {
            _min = min; _max = max; _inc = inc; _set = set; _fmt = fmt;
            _gauge = Ui.El("ruler"); _gauge.generateVisualContent += Draw; Area.Add(_gauge); Area.Add(Value);
            RegisterCallback<NavigationMoveEvent>(e => { if (e.direction == NavigationMoveEvent.Direction.Left) Put(_v - _inc); else if (e.direction == NavigationMoveEvent.Direction.Right) Put(_v + _inc); });
            _gauge.RegisterCallback<PointerDownEvent>(e => { _drag = true; _gauge.CapturePointer(e.pointerId); At(e.localPosition.x); });
            _gauge.RegisterCallback<PointerMoveEvent>(e => { if (_drag) At(e.localPosition.x); });
            _gauge.RegisterCallback<PointerUpEvent>(e => { _drag = false; _gauge.ReleasePointer(e.pointerId); });
            _v = value; Value.text = fmt(value);
        }
        void At(float x) => Put(Mathf.Lerp(_min, _max, Mathf.Clamp01((x - 10) / Mathf.Max(1, _gauge.contentRect.width - 20))));
        void Put(float v)
        {
            v = Mathf.Clamp(Mathf.Round(v / _inc) * _inc, _min, _max); if (Mathf.Approximately(v, _v)) return;
            _v = v; Value.text = _fmt(v); _set(v); _gauge.MarkDirtyRepaint();
        }
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; var r = _gauge.contentRect; float t = Mathf.InverseLerp(_min, _max, _v), w = r.width - 20, b = r.height - 6; const int n = 20;
            p.fillColor = Palette.Rust; p.BeginPath(); p.MoveTo(new Vector2(10, b - 8)); p.LineTo(new Vector2(10 + w * t, b - 8)); p.LineTo(new Vector2(10 + w * t, b)); p.LineTo(new Vector2(10, b)); p.ClosePath(); p.Fill();
            p.strokeColor = Palette.Ink; p.lineWidth = 2; p.BeginPath(); p.MoveTo(new Vector2(10, b)); p.LineTo(new Vector2(10 + w, b));
            for (int i = 0; i <= n; i++) { float x = 10 + w * i / n, h = i % 10 == 0 ? 22 : i % 5 == 0 ? 17 : 11; p.MoveTo(new Vector2(x, b)); p.LineTo(new Vector2(x, b - h)); }
            p.Stroke();
            float k = 10 + w * t; p.fillColor = Palette.Ink; p.BeginPath(); p.MoveTo(new Vector2(k, b - 12)); p.LineTo(new Vector2(k + 10, b - 26)); p.LineTo(new Vector2(k + 10, b - 38)); p.LineTo(new Vector2(k - 10, b - 38)); p.LineTo(new Vector2(k - 10, b - 26)); p.ClosePath(); p.Fill();
        }
    }

    /// <summary>On/off line with a two-position flag.</summary>
    public class UiToggleRow : UiRow
    {
        bool _v; readonly Action<bool> _set; readonly VisualElement _knob;
        public UiToggleRow(string label, bool value, Action<bool> set) : base(label, null, "row-toggle")
        {
            _v = value; _set = set; var track = Ui.El("toggle"); _knob = Ui.El("toggle-knob"); track.Add(_knob); Area.Add(track); Area.Add(Value);
            this.AddManipulator(new Clickable(Flip)); RegisterCallback<NavigationSubmitEvent>(e => { Flip(); e.StopPropagation(); });
            RegisterCallback<NavigationMoveEvent>(e => { if (e.direction == NavigationMoveEvent.Direction.Left && _v || e.direction == NavigationMoveEvent.Direction.Right && !_v) Put(!_v); });
            Paint();
        }
        void Flip() { AudioDirector.PlayUi(Ui.Tick); Put(!_v); }
        void Put(bool v) { _v = v; Paint(); _set(v); }
        void Paint() { EnableInClassList("on", _v); Value.text = _v ? "On" : "Off"; }
    }

    /// <summary>Pick one of a few named options.</summary>
    public class UiChoiceRow : UiRow
    {
        int _i; readonly string[] _names; readonly Action<int> _set; readonly List<VisualElement> _cells = new List<VisualElement>();
        public UiChoiceRow(string label, string[] names, int value, Action<int> set) : base(label, null, "row-choice")
        {
            _i = value; _names = names; _set = set;
            for (int k = 0; k < names.Length; k++) { int n = k; var c = Ui.El("choice", Ui.Text(names[k], "choice-text")); c.AddManipulator(new Clickable(() => { AudioDirector.PlayUi(Ui.Tick); Put(n); })); Area.Add(c); _cells.Add(c); }
            RegisterCallback<NavigationMoveEvent>(e => { if (e.direction == NavigationMoveEvent.Direction.Left) Put(_i - 1); else if (e.direction == NavigationMoveEvent.Direction.Right) Put(_i + 1); });
            Paint();
        }
        void Put(int i) { i = Mathf.Clamp(i, 0, _names.Length - 1); if (i == _i) return; _i = i; Paint(); _set(i); }
        void Paint() { for (int k = 0; k < _cells.Count; k++) _cells[k].EnableInClassList("on", k == _i); }
    }

    /// <summary>Label that types itself in. Reveals glyphs by fading vertices, so there is no string building and no re-layout per letter.</summary>
    public class UiTyped : Label
    {
        float _shown = 1e6f, _speed = 46; int _count; int _lastStep = -1;
        public bool Done => _shown >= _count + 3;
        public UiTyped(string cls) { Ui.With(this, cls); pickingMode = PickingMode.Ignore; PostProcessTextVertices = Fade; }
        public void Type(string s, float charsPerSecond = 46) { text = s; _count = s == null ? 0 : s.Length; _speed = charsPerSecond; _shown = 0; _lastStep = -1; MarkDirtyRepaint(); }
        public void Finish() { if (Done) return; _shown = _count + 4; MarkDirtyRepaint(); }
        /// <summary>Returns true on the frames where new letters appeared.</summary>
        public bool Tick(float dt)
        {
            if (Done) return false; _shown += dt * _speed; int step = (int)(_shown * 1.5f); if (step == _lastStep) return false; _lastStep = step; MarkDirtyRepaint(); return true;
        }
        void Fade(GlyphsEnumerable glyphs)
        {
            if (_shown > _count + 3) return; int i = 0;
            foreach (var g in glyphs)
            {
                float a = Mathf.Clamp01((_shown - i++) / 3f); if (a >= 1) continue; var v = g.vertices;
                for (int k = 0; k < 4; k++) { var x = v[k]; x.tint = new Color32(x.tint.r, x.tint.g, x.tint.b, (byte)(x.tint.a * a)); v[k] = x; }
            }
        }
    }

    /// <summary>Tiny tween runner on unscaled, frame-step-safe time. Allocates only when an animation starts.</summary>
    public static class UiMotion
    {
        struct Run { public VisualElement El; public float Delay, Dur, T; public Action<float> F; public Action Done; }
        static readonly List<Run> Runs = new List<Run>();
        public static float Out(float t) { t = 1 - t; return 1 - t * t * t; }
        public static float Back(float t) { const float s = 1.6f; t -= 1; return t * t * ((s + 1) * t + s) + 1; }

        public static void Play(VisualElement el, float delay, float dur, Action<float> f, Action done = null) { f(0); Runs.Add(new Run { El = el, Delay = delay, Dur = Mathf.Max(0.001f, dur), F = f, Done = done }); }
        public static void Stop(VisualElement el) { for (int i = Runs.Count - 1; i >= 0; i--) if (Runs[i].El == el) Runs.RemoveAt(i); }
        /// <summary>Drop everything that is still moving, except inside one part of the tree.</summary>
        public static void Clear(VisualElement keep) { for (int i = Runs.Count - 1; i >= 0; i--) if (!keep.Contains(Runs[i].El)) Runs.RemoveAt(i); }
        public static void Tick(float dt)
        {
            for (int i = 0; i < Runs.Count; i++)
            {
                var r = Runs[i]; if (r.Delay > 0) { r.Delay -= dt; Runs[i] = r; continue; }
                r.T = Mathf.Min(1, r.T + dt / r.Dur); Runs[i] = r; r.F(r.T);
                if (r.T >= 1) { int at = IndexOf(r.F); if (at >= 0) { Runs.RemoveAt(at); if (at <= i) i--; } r.Done?.Invoke(); }
            }
        }
        static int IndexOf(Action<float> f) { for (int i = 0; i < Runs.Count; i++) if (ReferenceEquals(Runs[i].F, f)) return i; return -1; }

        /// <summary>Arrive from an offset while fading in.</summary>
        public static void In(VisualElement el, float dx, float dy, float delay = 0, float dur = 0.42f) => Play(el, delay, dur, t => { float k = Out(t); el.style.opacity = Mathf.Clamp01(t * 1.8f); Ui.Move(el, dx * (1 - k), dy * (1 - k)); });
        public static void Fade(VisualElement el, float from, float to, float dur, float delay = 0, Action done = null) => Play(el, delay, dur, t => el.style.opacity = Mathf.Lerp(from, to, t), done);
        /// <summary>Rubber stamp: comes down hard, squashes, settles.</summary>
        public static void Thump(VisualElement el, float delay = 0, string sound = null)
        {
            bool hit = false;
            Play(el, delay, 0.34f, t => { el.style.opacity = t <= 0 ? 0 : Mathf.Clamp01(t * 4); float k = t < 0.45f ? Mathf.Lerp(2.1f, 0.94f, t / 0.45f * t / 0.45f) : Mathf.Lerp(0.94f, 1f, (t - 0.45f) / 0.55f); Ui.Scale(el, k, k); if (!hit && t >= 0.45f) { hit = true; if (sound != null) AudioDirector.PlayUi(sound); } });
        }
    }
}
