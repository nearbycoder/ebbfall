using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    [Flags] public enum SheetEdge { None = 0, Top = 1, Right = 2, Bottom = 4, Left = 8 }

    /// <summary>A piece of printed paper: hard shadow to the south-east, optional perforated edges, punched holes, paper tooth.</summary>
    public class UiSheet : VisualElement
    {
        public Color Fill, Line = Palette.Ink; public float LineWidth = 0, Shadow = 10, ShadowAlpha = 0.34f; public SheetEdge Perforated, Torn; public bool Holes, CropMarks;
        const float Bite = 5f, Pitch = 19f;
        public UiSheet(Color fill, string cls = null, SheetEdge perforated = SheetEdge.None, bool grain = true)
        {
            Fill = fill; Perforated = perforated; Ui.With(this, "sheet " + cls); generateVisualContent += Draw;
            if (grain) { var g = Ui.Layer("grain"); Add(g); }
        }
        public static UiSheet Paper(string cls = null, SheetEdge p = SheetEdge.None) => new UiSheet(Palette.Salt, "on-paper " + cls, p);
        public static UiSheet Bone(string cls = null, SheetEdge p = SheetEdge.None) => new UiSheet(Palette.Bone, "on-paper " + cls, p);
        public static UiSheet Form(string cls = null, SheetEdge p = SheetEdge.None) => new UiSheet(Palette.Ceramic, "on-paper on-form " + cls, p);
        public static UiSheet Ink(string cls = null, float alpha = 0.9f) => new UiSheet(Ui.Alpha(Palette.Ink, alpha), "on-ink " + cls, SheetEdge.None, false) { Shadow = 0 };

        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; float w = layout.width, h = layout.height; if (w < 4 || h < 4 || float.IsNaN(w)) return;
            if (Shadow > 0) { p.fillColor = new Color(0.02f, 0.04f, 0.06f, ShadowAlpha); Outline(p, w, h, Shadow, Shadow); p.Fill(); }
            p.fillColor = Fill; Outline(p, w, h, 0, 0); if (Holes) { Hole(p, 26, h * 0.5f - 130); Hole(p, 26, h * 0.5f + 130); p.Fill(FillRule.OddEven); } else p.Fill();
            if (LineWidth > 0) { p.strokeColor = Line; p.lineWidth = LineWidth; Outline(p, w, h, 0, 0); p.Stroke(); }
            if (CropMarks) Crop(p, w, h);
        }
        static void Hole(Painter2D p, float x, float y) { p.MoveTo(new Vector2(x + 11, y)); p.Arc(new Vector2(x, y), 11, 0, 360); p.ClosePath(); }
        void Crop(Painter2D p, float w, float h)
        {
            p.strokeColor = Ui.Alpha(Line, 0.45f); p.lineWidth = 1.5f; p.BeginPath(); const float i = 12, l = 16;
            for (int k = 0; k < 4; k++) { float x = k % 2 == 0 ? i : w - i, y = k < 2 ? i : h - i, sx = k % 2 == 0 ? 1 : -1, sy = k < 2 ? 1 : -1; p.MoveTo(new Vector2(x, y + sy * l)); p.LineTo(new Vector2(x, y)); p.LineTo(new Vector2(x + sx * l, y)); }
            p.Stroke();
        }
        void Outline(Painter2D p, float w, float h, float ox, float oy)
        {
            p.BeginPath(); p.MoveTo(new Vector2(ox, oy));
            Edge(p, new Vector2(ox, oy), new Vector2(ox + w, oy), SheetEdge.Top, 180); Edge(p, new Vector2(ox + w, oy), new Vector2(ox + w, oy + h), SheetEdge.Right, 270);
            Edge(p, new Vector2(ox + w, oy + h), new Vector2(ox, oy + h), SheetEdge.Bottom, 0); Edge(p, new Vector2(ox, oy + h), new Vector2(ox, oy), SheetEdge.Left, 90); p.ClosePath();
        }
        void Edge(Painter2D p, Vector2 a, Vector2 b, SheetEdge e, float start)
        {
            float len = (b - a).magnitude; Vector2 d = (b - a) / len, inward = new Vector2(-d.y, d.x);
            if ((Perforated & e) != 0)
            {
                int n = Mathf.Max(1, Mathf.FloorToInt((len - Pitch) / Pitch)); float first = (len - (n - 1) * Pitch) * 0.5f;
                for (int i = 0; i < n; i++) { var c = a + d * (first + i * Pitch); p.LineTo(c - d * Bite); p.Arc(c, Bite, start, start - 180, ArcDirection.CounterClockwise); }
            }
            else if ((Torn & e) != 0)
            {
                int n = Mathf.Max(2, Mathf.FloorToInt(len / 11)); uint s = 7919;
                for (int i = 1; i < n; i++) { s = s * 1664525u + 1013904223u; float r = (s >> 16 & 255) / 255f, q = (s >> 8 & 255) / 255f; p.LineTo(a + d * ((i + (q - 0.5f) * 0.6f) * len / n) + inward * (r * r * 9f)); }
            }
            p.LineTo(b);
        }
    }

    /// <summary>Rubber-stamped word with worn ink. The wear texture is printed in the colour of the paper underneath.</summary>
    public class UiStamp : VisualElement
    {
        readonly Label _a, _b;
        public UiStamp(string text, string small, Color ink, Color paper, float angle = -7, string cls = null)
        {
            Ui.With(this, "stamp " + cls); pickingMode = PickingMode.Ignore; style.rotate = new Rotate(angle); var box = Ui.El("stamp-box"); Add(box); box.pickingMode = PickingMode.Ignore;
            _a = Ui.Text(text, "stamp-text"); _b = Ui.Text(small, "stamp-small"); box.Add(_a); box.Add(_b); Tint(box, ink); Tint(this, ink); _a.style.color = ink; _b.style.color = ink; Ui.Show(_b, !string.IsNullOrEmpty(small));
            var wear = Ui.Layer("stamp-wear"); wear.style.unityBackgroundImageTintColor = paper; Add(wear);
        }
        static void Tint(VisualElement e, Color c) { e.style.borderTopColor = e.style.borderRightColor = e.style.borderBottomColor = e.style.borderLeftColor = c; }
        public void Set(string text, string small) { _a.text = text; _b.text = small; Ui.Show(_b, !string.IsNullOrEmpty(small)); }
    }

    /// <summary>Round brass-rimmed dial that fills clockwise. Repaints only when the needle visibly moves.</summary>
    public class UiDial : VisualElement
    {
        float _v = -1; int _step = -1; bool _lit; public Color Fill = Palette.Brass; public readonly UiIcon Icon; float _flash;
        public UiDial(string icon, string cls = null) { pickingMode = PickingMode.Ignore; Ui.With(this, "dial " + cls); Icon = Ui.Icon(icon, "dial-icon"); Add(Icon); generateVisualContent += Draw; }
        /// <summary>0 empty, 1 ready.</summary>
        public void Set(float v, float dt)
        {
            int s = v >= 1 ? 64 : Mathf.FloorToInt(Mathf.Clamp01(v) * 63); if (_flash > 0) { _flash = Mathf.Max(0, _flash - dt * 3); MarkDirtyRepaint(); }
            if (s == _step) return; if (s == 64 && _step >= 0 && _step < 60) _flash = 1; _step = s; _v = s / 64f; MarkDirtyRepaint();
            if (_lit != (s == 64)) { _lit = s == 64; EnableInClassList("ready", _lit); }
        }
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; var c = contentRect.center; float r = Mathf.Min(contentRect.width, contentRect.height) * 0.5f;
            p.fillColor = new Color(0.02f, 0.045f, 0.07f, 0.95f); p.BeginPath(); p.Arc(c, r, 0, 360); p.ClosePath(); p.Fill();
            if (_v > 0.001f) { p.fillColor = _v >= 1 ? Color.Lerp(Ui.Alpha(Fill, 0.30f), Palette.Salt, _flash * 0.8f) : Ui.Alpha(Fill, 0.42f); p.BeginPath(); if (_v >= 1) p.Arc(c, r - 5, 0, 360); else { p.MoveTo(c); p.Arc(c, r - 5, -90, -90 + 360 * _v); } p.ClosePath(); p.Fill(); }
            p.lineWidth = 3; p.strokeColor = _v >= 1 ? Fill : Ui.Alpha(Palette.Bone, 0.45f); p.BeginPath(); p.Arc(c, r - 1.5f, 0, 360); p.ClosePath(); p.Stroke();
            p.lineWidth = 2; p.strokeColor = Ui.Alpha(Palette.Bone, 0.5f); p.BeginPath();
            for (int i = 0; i < 12; i++) { float a = i * Mathf.PI / 6; var d = new Vector2(Mathf.Cos(a), Mathf.Sin(a)); p.MoveTo(c + d * (r - 4)); p.LineTo(c + d * (r - (i % 3 == 0 ? 10 : 7))); }
            p.Stroke();
            if (_v > 0.001f && _v < 1) { float a = (-90 + 360 * _v) * Mathf.Deg2Rad; p.strokeColor = Palette.Salt; p.lineWidth = 2.5f; p.BeginPath(); p.MoveTo(c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (r * 0.45f)); p.LineTo(c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (r - 4)); p.Stroke(); }
        }
    }

    /// <summary>Hull bar drawn as the staff of a tide gauge. Moves by scaling children, so it never triggers layout or repaint.</summary>
    public class UiGauge : VisualElement
    {
        readonly VisualElement _fill, _ghost; float _v = -1, _g = 1, _hold; int _band = -1; readonly int _ticks;
        public UiGauge(string cls = null, int ticks = 10)
        {
            _ticks = ticks; pickingMode = PickingMode.Ignore; Ui.With(this, "gauge " + cls); _ghost = Ui.El("gauge-ghost"); _fill = Ui.El("gauge-fill"); _ghost.usageHints = _fill.usageHints = UsageHints.DynamicTransform; Add(_ghost); Add(_fill);
            var t = Ui.Layer(); t.generateVisualContent += Ticks; Add(t); Ui.IgnorePicking(this);
        }
        public void Set(float v, float dt, bool instant = false)
        {
            v = Mathf.Clamp01(v);
            if (instant || _v < 0) { _g = v; Ui.Scale(_ghost, v, 1); }
            if (!Mathf.Approximately(v, _v))
            {
                if (v < _v) _hold = 0.35f; _v = v; Ui.Scale(_fill, v, 1); int b = v > 0.5f ? 0 : v > 0.25f ? 1 : 2;
                if (b != _band) { _band = b; EnableInClassList("half", b == 1); EnableInClassList("low", b == 2); }
            }
            if (_g < _v) { _g = _v; Ui.Scale(_ghost, _g, 1); }
            else if (_g > _v) { if (_hold > 0) _hold -= dt; else { _g = Mathf.Max(_v, _g - dt * 0.9f); Ui.Scale(_ghost, _g, 1); } }
        }
        void Ticks(MeshGenerationContext m)
        {
            if (_ticks <= 1) return; var p = m.painter2D; var r = m.visualElement.contentRect; p.strokeColor = new Color(0.03f, 0.06f, 0.09f, 0.75f); p.lineWidth = 2; p.BeginPath();
            for (int i = 1; i < _ticks; i++) { float x = r.width * i / _ticks; p.MoveTo(new Vector2(x, r.height)); p.LineTo(new Vector2(x, i * 2 == _ticks ? 0 : r.height * 0.45f)); }
            p.Stroke();
        }
    }

    /// <summary>The sea, as seen by every menu: a printed band of water along the bottom edge that breathes and rises with Level.</summary>
    public class UiTide : VisualElement
    {
        /// <summary>Water height as a fraction of this element.</summary>
        public float Level = 0.4f; float _t, _shown = -1; public float Choppy = 1; public Color Back = Palette.Tide, Front = Palette.Hex(0x15666B), Foam = Palette.Foam;
        public UiTide(string cls = null) { pickingMode = PickingMode.Ignore; Ui.With(this, "layer " + cls); generateVisualContent += Draw; }
        public void Tick(float dt) { _t += dt; _shown = _shown < 0 ? Level : Mathf.Lerp(_shown, Level, 1 - Mathf.Exp(-1.6f * dt)); MarkDirtyRepaint(); }
        float Wave(float x, float y0, int l) => y0 + (Mathf.Sin(x * 0.0062f + _t * 0.5f + l * 2.1f) * 9 + Mathf.Sin(x * 0.0137f - _t * 0.74f + l) * 5 + Mathf.Sin(x * 0.031f + _t * 1.2f + l * 4) * 2) * Choppy;
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; float w = contentRect.width, h = contentRect.height; if (w < 8 || float.IsNaN(w) || _shown < 0) return; float y = h * (1 - _shown) + Mathf.Sin(_t * 0.22f) * 8;
            Band(p, w, h, y - 20, 2, Ui.Alpha(Back, 0.35f)); Band(p, w, h, y, 0, Back); Crest(p, w, y, 0, Foam, 3.5f); Band(p, w, h, y + 34, 1, Front); Crest(p, w, y + 34, 1, Ui.Alpha(Foam, 0.5f), 2);
        }
        void Band(Painter2D p, float w, float h, float y, int l, Color c)
        {
            p.fillColor = c; p.BeginPath(); p.MoveTo(new Vector2(0, h)); int n = Mathf.Max(8, (int)(w / 34)); for (int i = 0; i <= n; i++) p.LineTo(new Vector2(w * i / n, Mathf.Min(h, Wave(w * i / n, y, l)))); p.LineTo(new Vector2(w, h)); p.ClosePath(); p.Fill();
        }
        void Crest(Painter2D p, float w, float y, int l, Color c, float lw)
        {
            p.strokeColor = c; p.lineWidth = lw; p.BeginPath(); int n = Mathf.Max(8, (int)(w / 34)); for (int i = 0; i <= n; i++) { var v = new Vector2(w * i / n, Wave(w * i / n, y, l)); if (i == 0) p.MoveTo(v); else p.LineTo(v); }
            p.Stroke();
        }
    }

    /// <summary>Simple geometric hoist flags. Every mission and speaker gets one, purely as decoration.</summary>
    public class UiFlag : VisualElement
    {
        readonly int _kind; readonly Color _a, _b;
        static readonly Color[] As = { Palette.Rust, Palette.Salt, Palette.Tide, Palette.Brass, Palette.Salt, Palette.Ink, Palette.Rust, Palette.Foam, Palette.Brass, Palette.Salt };
        static readonly Color[] Bs = { Palette.Salt, Palette.Tide, Palette.Salt, Palette.Ink, Palette.Rust, Palette.Brass, Palette.Brass, Palette.Ink, Palette.Rust, Palette.Cobalt };
        public UiFlag(int kind, string cls = null) { _kind = Mathf.Abs(kind); _a = As[_kind % As.Length]; _b = Bs[_kind % Bs.Length]; pickingMode = PickingMode.Ignore; Ui.With(this, "flag " + cls); generateVisualContent += Draw; }
        public static UiFlag ForAuthority(string cls = null) => new UiFlag(9, cls);
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; float w = contentRect.width, h = contentRect.height; Poly(p, _a, 0, 0, w, 0, w, h, 0, h);
            switch (_kind % 8)
            {
                case 0: Poly(p, _b, w * 0.5f, 0, w, 0, w, h, w * 0.5f, h); break;
                case 1: Poly(p, _b, 0, h * 0.36f, w, h * 0.36f, w, h * 0.64f, 0, h * 0.64f); Poly(p, _b, w * 0.36f, 0, w * 0.64f, 0, w * 0.64f, h, w * 0.36f, h); break;
                case 2: Poly(p, _b, w * 0.5f, h * 0.12f, w * 0.88f, h * 0.5f, w * 0.5f, h * 0.88f, w * 0.12f, h * 0.5f); break;
                case 3: Poly(p, _b, 0, 0, w, h, 0, h); break;
                case 4: Poly(p, _b, w * 0.24f, h * 0.24f, w * 0.76f, h * 0.24f, w * 0.76f, h * 0.76f, w * 0.24f, h * 0.76f); break;
                case 5: for (int i = 0; i < 3; i++) Poly(p, _b, w * (i * 2 + 1) / 6f, 0, w * (i * 2 + 2) / 6f, 0, w * (i * 2 + 2) / 6f, h, w * (i * 2 + 1) / 6f, h); break;
                case 6: Poly(p, _b, 0, 0, w, h * 0.5f, 0, h); break;
                default: Poly(p, _b, 0, 0, w * 0.5f, 0, w * 0.5f, h * 0.5f, 0, h * 0.5f); Poly(p, _b, w * 0.5f, h * 0.5f, w, h * 0.5f, w, h, w * 0.5f, h); break;
            }
        }
        static void Poly(Painter2D p, Color c, params float[] xy) { p.fillColor = c; p.BeginPath(); for (int i = 0; i < xy.Length; i += 2) { var v = new Vector2(xy[i], xy[i + 1]); if (i == 0) p.MoveTo(v); else p.LineTo(v); } p.ClosePath(); p.Fill(); }
    }

    /// <summary>Key cap or pad button for a prompt. Swaps when the player picks up a different device.</summary>
    public class UiKey : VisualElement
    {
        readonly string _kb, _pad; readonly Label _t; bool? _shownPad;
        public UiKey(string keyboard, string pad, string cls = null) { _kb = keyboard; _pad = pad; pickingMode = PickingMode.Ignore; Ui.With(this, "key " + cls); _t = Ui.Text(keyboard, "key-text"); Add(_t); Refresh(); }
        public void Refresh()
        {
            if (_shownPad == UiRoot.UsingPad) return; _shownPad = UiRoot.UsingPad; _t.text = UiRoot.UsingPad ? _pad : _kb; EnableInClassList("pad", UiRoot.UsingPad); EnableInClassList("round", UiRoot.UsingPad && _pad.Length == 1);
        }
    }
}
