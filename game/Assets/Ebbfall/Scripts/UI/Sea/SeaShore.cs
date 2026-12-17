using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    public enum SeaSheetKind { Paper, Form, Scrap }

    /// <summary>
    /// A sheet of real paper to put words on: briefings, the Authority's forms, notes. Add children to Page. Open rolls it out from the top, 0..1.
    /// Words on it: new SeaWord(...).Printed().
    /// </summary>
    public class SeaSheet : SeaThing
    {
        readonly SeaPiece _p; public readonly VisualElement Page = new VisualElement(); readonly VisualElement _clip = new VisualElement(); float _open = 1, _shown = 1; readonly float _w, _h; readonly float _tilt;
        public override VisualElement contentContainer => Page;
        /// <summary>tilt in degrees. pad: margin of the page inside the sheet.</summary>
        public SeaSheet(SeaSheetKind kind, float width, float height, float tilt = 0, float pad = 56)
        {
            _p = SeaArt.Get(kind == SeaSheetKind.Paper ? "paper" : kind == SeaSheetKind.Form ? "form" : "scrap"); _w = width; _h = height; _tilt = tilt; Fix(width, height); style.rotate = new Rotate(tilt); pickingMode = PickingMode.Position; _clip.style.position = Position.Absolute; _clip.style.left = 0; _clip.style.top = 0; _clip.style.width = width; _clip.style.height = height; _clip.style.overflow = Overflow.Hidden; _clip.pickingMode = PickingMode.Ignore;
            Page.pickingMode = PickingMode.Ignore; Page.style.position = Position.Absolute; Page.style.left = pad; Page.style.top = pad * 0.8f; Page.style.width = width - pad * 2; Page.style.height = height - pad * 1.6f; _clip.Add(Page); hierarchy.Add(_clip);
        }
        /// <summary>0 rolled up, 1 flat.</summary>
        public float Open { get => _open; set => _open = Mathf.Clamp01(value); }
        /// <summary>Start rolled up and open by itself.</summary>
        public SeaSheet Unroll() { _shown = 0; _open = 1; Clip(); return this; }
        public bool Flat => _shown > 0.995f;
        void Clip() => _clip.style.height = Mathf.Max(1, _h * _shown - (Flat ? 0 : 14));
        protected override bool Step(float dt) { if (_shown == _open) return false; _shown = Mathf.Abs(_shown - _open) < 0.003f ? _open : Sea.Ease(_shown, _open, 0.075f, dt); Clip(); return true; }
        protected override void Paint(SeaPen pen)
        {
            float h = _h * _shown; if (h < 4) return; pen.Around(10, 18); pen.Nine(_p, new Rect(0, 0, _w, h), 60, true, 0.55f, 30); pen.Home(); if (Flat) { pen.Nine(_p, new Rect(0, 0, _w, _h), 60); return; }
            pen.Slice(_p, 0, 0, 1, _shown, new Rect(0, 0, _w, h)); float r = 16 + 34 * (1 - _shown); for (int i = 0; i < 6; i++) { float a = i / 6f, b = (i + 1) / 6f, y0 = h - Mathf.Cos(a * Mathf.PI) * r, y1 = h - Mathf.Cos(b * Mathf.PI) * r; pen.Shade = Mathf.Lerp(0.14f, -0.62f, Mathf.Abs(a - 0.25f) * 1.3f); pen.Slice(_p, 0, Mathf.Clamp01(_shown - a * 0.05f), 1, Mathf.Clamp01(_shown - b * 0.05f), new Rect(-3, y0, _w + 6, y1 - y0 + 0.5f)); } pen.Reset();
        }
    }

    /// <summary>
    /// Luggage tag on a string. It hangs from the top left eyelet, swings when pushed, and turns toward you when Hot. Name in stencil, Note below.
    /// Place it so that (0,0) is the point it is tied to.
    /// </summary>
    public class LuggageTag : SeaThing
    {
        readonly SeaPiece _p, _rope = SeaArt.Get("rope"); readonly SeaText _a = new SeaText(), _b = new SeaText(); readonly SeaPen.Brush _ink = new SeaPen.Brush { Print = true, Stain = 0, Wear = 0.7f, Colour = SeaPaint.Print }, _small = new SeaPen.Brush { Print = true, Stain = 0, Wear = 0.35f, Colour = SeaPaint.Print }; Swing _s; float _hot, _gone, _drop; string _name, _note; readonly float _w; readonly Vector2[] _line = new Vector2[8]; readonly float _string, _hang; bool _pulled;
        /// <summary>Lifted toward the player: brighter, bigger, steadier.</summary>
        public bool Hot; public Color Ink { set { _ink.Colour = value; Touch(); } }
        /// <summary>hang: resting angle in degrees, 90 is straight down, 0 to the right.</summary>
        public LuggageTag(string name, string note = "", float width = 300, int look = 0, float cord = 40, float hang = 12) { _p = SeaArt.Get(look == 0 ? "tag" : look == 1 ? "tag2" : "tag3"); _w = width; _string = cord; _hang = hang * Mathf.Deg2Rad; _s.Angle = _hang - 0.5f; _drop = 0; Set(name, note); style.width = width + cord; style.height = width * _p.Aspect; pickingMode = PickingMode.Ignore; }
        public void Set(string name, string note) { _name = name; _note = note; float room = _w * 0.72f, s = _w * 0.19f; _a.Set(name, s); if (_a.Width > room) _a.Set(name, s * room / _a.Width); _b.Set(note, _w * 0.098f, SeaFace.Plain, room, 0, 1.08f); Touch(); }
        public void Push(float f) => _s.Push(f);
        /// <summary>Torn off and bolted on: it flies from its string.</summary>
        public void Pull() { _pulled = true; AudioDirector.PlayUi("ui_buy"); }
        public bool Gone => _gone >= 1;
        protected override void Shown() => Set(_name, _note);
        protected override bool Step(float dt) { _hot = Sea.Ease(_hot, Hot ? 1 : 0, 0.16f, dt); _drop = Sea.Ease(_drop, 1, 0.08f, dt); _s.Push(Sea.Wind * 0.06f * Sea.Motion * Mathf.Sin(Sea.T * 2.1f + _w + _hang * 9) * dt * 6); _s.Step(dt, 6.5f, Hot ? 4 : 1.1f, Mathf.Lerp(_hang, Mathf.Min(_hang, 0.05f), _hot)); if (_pulled) _gone = Mathf.Min(1, _gone + dt * 2.2f); return true; }
        protected override void Paint(SeaPen pen)
        {
            if (_gone >= 1) return; float a = _s.Angle, k = 1 + _hot * 0.07f, c = Mathf.Cos(a), s = Mathf.Sin(a), L = _string * _drop; Vector2 eye = new Vector2(c, s) * L + new Vector2(0, -_gone * _gone * 320); if (!_pulled || _gone < 0.1f) { for (int i = 0; i < 8; i++) { float t = i / 7f; _line[i] = Vector2.Lerp(Vector2.zero, eye, t) + new Vector2(0, Mathf.Sin(t * Mathf.PI) * 5); } pen.Rope(_rope, _line, 8, 4.5f); }
            float w = _w * k, h = w * _p.Aspect; pen.Alpha = 1 - _gone; pen.Around(eye.x, eye.y, a + _gone * 2.4f); pen.Shadow(_p, 8 + _hot * 8, 12 + _hot * 12, w, 0, 0.10f, 0.5f, 0.55f, 10 + _hot * 8); pen.Expose = 0.04f + _hot * 0.22f; pen.Heat = _hot * 0.05f * Sea.Lamp; pen.Pic(_p, 0, 0, w, 0, 0.10f, 0.5f); pen.Reset(); pen.Alpha = 1 - _gone;
            float tall = _a.Height * 0.86f + _b.Height, y = -tall * 0.5f; pen.Text(_a, w * 0.09f, y - _a.Height * 0.07f, _ink); pen.Text(_b, w * 0.095f, y + _a.Height * 0.86f, _small); pen.Alpha = 1; pen.Home();
        }
    }

    /// <summary>A message in a bottle, floating. Open pops the cork and slides the note out; Seal puts it back. Done bottles are empty.</summary>
    public class BottleNote : SeaThing
    {
        public enum State { Sealed, Open, Empty }
        readonly SeaPiece _full = SeaArt.Get("bottle"), _openP = SeaArt.Get("bottle_open"), _empty = SeaArt.Get("bottle_empty"), _cork = SeaArt.Get("cork"); Swing _s; readonly float _w, _seed; float _hot, _pop, _age; State _state; public bool Hot;
        /// <summary>Where it lies, in degrees; the neck points right.</summary>
        public float Lie;
        public BottleNote(float width = 240, State state = State.Sealed, float seed = 0, float lie = -8) { _w = width; _seed = seed; _state = state; Lie = lie; Fix(width, width * _full.Aspect); }
        public State Look => _state;
        public void Open() { if (_state != State.Sealed) return; _state = State.Open; _pop = 1; _s.Push(-3); AudioDirector.PlayUi("ui_open"); }
        public void Set(State s) { _state = s; Touch(); }
        public void Nudge(float f) => _s.Push(f);
        protected override bool Step(float dt) { _age += dt; _hot = Sea.Ease(_hot, Hot ? 1 : 0, 0.14f, dt); _pop = Mathf.Max(0, _pop - dt * 1.1f); _s.Step(dt, 2.2f, 0.9f, Mathf.Sin(Sea.T * 0.9f + _seed * 2.1f) * 0.07f * Sea.Motion); return true; }
        protected override void Paint(SeaPen pen)
        {
            float bob = Mathf.Sin(Sea.T * 1.35f + _seed * 1.7f) * 4 * Sea.Motion, h = _w * _full.Aspect, k = 1 + _hot * 0.06f; var p = _state == State.Sealed ? _full : _state == State.Open ? _openP : _empty; pen.Around(_w * 0.5f, h * 0.5f + bob, Lie * Mathf.Deg2Rad + _s.Angle, k); pen.Shadow(p, 8, 14 + _hot * 6, _w, 0, 0.5f, 0.5f, 0.5f, 12);
            if (_hot > 0.01f) pen.Pool(0, 0, _w * 0.95f, h * 1.7f, new Color(1, 0.70f, 0.34f), _hot * 0.55f * Sea.Lamp, 1, 2.4f); pen.Expose = _hot * 0.35f; pen.Heat = _hot * 0.04f; pen.Pic(p, 0, 0, _w); pen.Reset(); if (_pop > 0) { float t = 1 - _pop; pen.Alpha = Mathf.Clamp01(_pop * 3); pen.Pic(_cork, _w * (0.47f + t * 0.9f), -t * 260 + t * t * 420, _w * 0.085f, t * 9); pen.Alpha = 1; } pen.Home();
        }
    }

    /// <summary>Storm lantern that swings from its bail. On is eased, with light that falls on what is around it.</summary>
    public class SeaLantern : SeaThing
    {
        readonly SeaPiece _lit = SeaArt.Get("lantern"), _out = SeaArt.Get("lantern_off"); Swing _s; readonly float _w; float _on; public bool On; public float Reach = 3.2f;
        public SeaLantern(float width = 110, bool on = true) { _w = width; On = on; _on = on ? 1 : 0; Fix(width, width * _lit.Aspect); }
        public void Push(float f) => _s.Push(f);
        protected override bool Step(float dt) { _on = Sea.Ease(_on, On ? 1 : 0, 0.12f, dt); _s.Step(dt, 3.6f, 0.7f, Mathf.Sin(Sea.T * 0.8f + _w) * 0.03f * Sea.Motion); return true; }
        protected override void Paint(SeaPen pen)
        {
            float h = _w * _lit.Aspect, l = _on * Sea.Lamp; pen.Around(_w * 0.5f, h * 0.02f, _s.Angle); pen.Shadow(_out, _w * 0.08f, _w * 0.1f, _w, 0, 0.5f, 0.02f, 0.5f, 12); if (l > 0.01f) pen.Pool(0, h * 0.60f, _w * Reach, _w * Reach, new Color(1, 0.56f, 0.22f), l * 0.30f, 1, 1.6f); pen.Pic(_out, 0, 0, _w, 0, 0.5f, 0.02f); pen.Alpha = _on; pen.Expose = 0.1f * l; pen.Pic(_lit, 0, 0, _w, 0, 0.5f, 0.02f); pen.Reset(); if (l > 0.01f) pen.Pool(0, h * 0.60f, _w * 0.72f, _w * 0.80f, new Color(1, 0.72f, 0.36f), l * 0.55f, 1, 1.8f); pen.Home();
        }
    }

    /// <summary>
    /// A setting you can focus: name on the left, an object on the right. Left and right change it, so does the mouse. Base of SoundingLine and Cleat.
    /// </summary>
    public abstract class SeaRow : SeaItem
    {
        public readonly SeaWord Name; protected readonly VisualElement Gear = new VisualElement();
        protected SeaRow(string name, float nameWidth, float gearWidth, float size) : base(null)
        {
            style.flexDirection = FlexDirection.Row; style.alignItems = Align.Center; style.height = Mathf.Max(92, size * 1.5f); Name = new SeaWord(name, size); Name.style.marginRight = Mathf.Max(0, nameWidth - Name.TextWidth); Add(Name); Gear.style.width = gearWidth; Gear.style.height = 72; Add(Gear);
        }
        protected override bool Steer(NavigationMoveEvent.Direction d) { if (d != NavigationMoveEvent.Direction.Left && d != NavigationMoveEvent.Direction.Right) return false; Nudge(d == NavigationMoveEvent.Direction.Left ? -1 : 1); return true; }
        protected abstract void Nudge(int d);
        protected override void OnHot(bool on) => Name.Lit = on;
    }

    /// <summary>Slider: a sounding line with a knot at every tenth and a lead that slides along it.</summary>
    public class SoundingLine : SeaRow
    {
        float _v; readonly float _min, _max, _inc; readonly Action<float> _set; readonly Func<float, string> _fmt; readonly SeaWord _value; readonly Line _line; bool _drag;
        sealed class Line : SeaThing
        {
            readonly SeaPiece _rope = SeaArt.Get("rope"), _knot = SeaArt.Get("knot"), _lead = SeaArt.Get("lead"), _ring = SeaArt.Get("ring"); readonly SeaRope _r; public readonly float W; public float T01; public bool Hot; float _t = -1, _hot; Swing _s; readonly int _knots;
            public Line(float w, int knots) { W = w; _knots = knots; _r = new SeaRope(new Vector2(0, 30), new Vector2(w, 30), 16, 1.004f); Fix(w, 72); }
            public void Pluck(float f) { _s.Push(f); _r.Pluck(Mathf.Clamp((int)(T01 * 15), 1, 14), new Vector2(0, 5)); }
            protected override bool Step(float dt) { float was = _t; _t = _t < 0 ? T01 : Sea.Ease(_t, T01, 0.22f, dt); if (was >= 0) _s.Push((was - _t) * 34); _hot = Sea.Ease(_hot, Hot ? 1 : 0, 0.15f, dt); for (int i = 0; i < 16; i++) _r.Load[i] = Mathf.Max(0, 0.5f - Mathf.Abs(i / 15f - _t) * 6); _s.Step(dt, 7, 1.6f); _r.Step(dt, 0.2f * Sea.Motion, 0.5f); return true; }
            protected override void Paint(SeaPen pen)
            {
                _r.Paint(pen, _rope, 11); for (int i = 1; i < _knots; i++) { float u = i / (float)_knots; bool past = u <= _t + 0.001f; Vector2 q = _r.At(u, out var along); pen.Expose = past ? 0.55f + _hot * 0.3f : 0; pen.Shade = past ? 0 : -0.45f; pen.Heat = past ? 0.10f + _hot * 0.10f : 0; float size = i * 2 == _knots ? 60 : 44; pen.Cut(q.x, q.y, size * 0.265f); pen.Pic(_knot, q.x, q.y, size, Mathf.Atan2(along.y, along.x)); pen.Uncut(); pen.Reset(); }
                for (int i = 0; i < 2; i++) { var q = _r.P[i * 15]; q.x += i * 26 - 13; pen.Shadow(_ring, q.x + 3, q.y + 5, 34, 0, 0.5f, 0.5f, 0.5f, 5); pen.Pic(_ring, q.x, q.y, 34); }
                Vector2 p = _r.At(_t, out _); pen.Around(p.x, p.y, _s.Angle); if (_hot > 0.01f) pen.Pool(0, 22, 60, 60, new Color(1, 0.62f, 0.28f), _hot * 0.7f * Sea.Lamp, 1, 2.2f); pen.Shadow(_lead, 6, 8, 26, 0, 0.5f, 0.18f, 0.6f, 7); pen.Expose = 0.35f + _hot * 0.5f; pen.Heat = _hot * 0.06f; pen.Pic(_lead, 0, 0, 26, 0, 0.5f, 0.18f); pen.Pic(_ring, 0, 0, 26); pen.Reset(); pen.Home();
            }
        }
        public SoundingLine(string name, float value, float min, float max, float inc, Func<float, string> fmt, Action<float> set, float nameWidth = 420, float width = 420, float size = 44) : base(name, nameWidth, width + 190, size)
        {
            _min = min; _max = max; _inc = inc; _set = set; _fmt = fmt; _v = value; Gear.style.flexDirection = FlexDirection.Row; Gear.style.alignItems = Align.Center; _line = new Line(width, Mathf.Clamp(Mathf.RoundToInt((max - min) / inc), 2, 10)) { T01 = Mathf.InverseLerp(min, max, value) }; Gear.Add(_line); _value = new SeaWord(fmt(value), size * 0.92f, SeaPaint.Amber); _value.style.marginLeft = 48; Gear.Add(_value); _line.pickingMode = PickingMode.Position; var reach = new VisualElement { pickingMode = PickingMode.Position }; reach.style.position = Position.Absolute; reach.style.left = reach.style.right = -34; reach.style.top = -4; reach.style.bottom = -32; _line.Add(reach);      // lower than the rope: a thumb goes for the weight that hangs from it
            _line.RegisterCallback<PointerDownEvent>(e => { _drag = true; _line.CapturePointer(e.pointerId); Focus(); Put(Mathf.Lerp(_min, _max, e.localPosition.x / width)); e.StopPropagation(); }); _line.RegisterCallback<PointerMoveEvent>(e => { if (_drag) Put(Mathf.Lerp(_min, _max, e.localPosition.x / width)); }); _line.RegisterCallback<PointerUpEvent>(e => { _drag = false; _line.ReleasePointer(e.pointerId); e.StopPropagation(); }); _line.RegisterCallback<PointerCaptureOutEvent>(_ => _drag = false);
        }
        public float Value => _v;
        /// <summary>The rope itself, as wide as the range.</summary>
        public VisualElement Track => _line;
        protected override void OnHot(bool on) { base.OnHot(on); _line.Hot = on; }
        protected override void Nudge(int d) => Put(_v + d * _inc);
        void Put(float v) { v = Mathf.Clamp(Mathf.Round((v - _min) / _inc) * _inc + _min, _min, _max); if (Mathf.Abs(v - _v) < 1e-5f) { if (!_drag) _line.Pluck(0.4f); return; } _v = v; _line.T01 = Mathf.InverseLerp(_min, _max, v); _value.Text = _fmt(v); AudioDirector.PlayUi("ui_tick"); _set(v); }
    }

    /// <summary>Toggle: a rope made fast to a brass cleat, or let go.</summary>
    public class CleatSwitch : SeaRow
    {
        bool _v; readonly Action<bool> _set; readonly SeaWord _word; readonly Gearing _g;
        sealed class Gearing : SeaThing
        {
            readonly SeaPiece _bare = SeaArt.Get("cleat"), _tied = SeaArt.Get("cleat_rope"); public bool On, Hot; float _on = -1, _hot; Swing _s;
            public Gearing() => Fix(280, 80); public void Push() => _s.Push(2.5f);
            protected override bool Step(float dt) { if (_on < 0) _on = On ? 1 : 0; _on = Sea.Ease(_on, On ? 1 : 0, 0.2f, dt); _hot = Sea.Ease(_hot, Hot ? 1 : 0, 0.15f, dt); _s.Step(dt, 14, 5); return true; }
            protected override void Paint(SeaPen pen)
            {
                pen.Around(140, 40, _s.Angle * 0.3f); if (_hot > 0.01f) pen.Pool(0, 0, 190, 96, new Color(1, 0.62f, 0.28f), _hot * 0.6f * Sea.Lamp, 1, 2.2f); pen.Shadow(_bare, 6, 9, 270, 0, 0.5f, 0.5f, 0.6f, 8); pen.Expose = 0.1f + 0.35f * _hot + 0.2f * _on; pen.Heat = _hot * 0.05f; pen.Pic(_bare, 0, 0, 270); if (_on > 0.01f) { pen.Alpha = _on; pen.Pic(_tied, (1 - _on) * 26, (1 - _on) * -10, 270 * (1 + (1 - _on) * 0.12f)); } pen.Reset(); pen.Home();
            }
        }
        public CleatSwitch(string name, bool value, Action<bool> set, float nameWidth = 420, float size = 44) : base(name, nameWidth, 420, size)
        {
            _v = value; _set = set; Gear.style.flexDirection = FlexDirection.Row; Gear.style.alignItems = Align.Center; _g = new Gearing { On = value }; Gear.Add(_g); _word = new SeaWord(value ? "On" : "Off", size * 0.92f, value ? SeaPaint.Amber : SeaPaint.Dim); _word.style.marginLeft = 34; Gear.Add(_word); Act = () => Put(!_v); ClickSound = null;
        }
        public bool Value => _v;
        protected override void OnHot(bool on) { base.OnHot(on); _g.Hot = on; }
        protected override void Nudge(int d) { if (d < 0 == _v) Put(!_v); }
        void Put(bool v) { _v = v; _g.On = v; _g.Push(); _word.Text = v ? "On" : "Off"; _word.Colour = v ? SeaPaint.Amber : SeaPaint.Dim; AudioDirector.PlayUi(v ? "ui_click" : "ui_back"); _set(v); }
    }
}
