using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>The Authority does not feed tape. Its words come out of a machine on white stock, a jerk at a time, letters already typed.</summary>
    public class HudSlip : SeaThing
    {
        readonly HudPiece _p = HudArt.Get("slip"); readonly SeaText _t = new SeaText(), _n = new SeaText(), _no = new SeaText(); readonly SeaPen.Brush _ink = new SeaPen.Brush { Print = true, Stain = 0, Wear = 0.35f, Colour = new Color(0.085f, 0.135f, 0.42f) }, _head = new SeaPen.Brush { Print = true, Stain = 0, Wear = 0.45f, Colour = new Color(0.085f, 0.135f, 0.42f) }, _who = new SeaPen.Brush { Colour = SeaPaint.Cream }; float _w = 1080, _out, _step, _h = 170, _wait, _jerk, _t0, _hold; bool _on, _numbered; int _form = 7114; float _tail, _dry;
        public float Tuck, NameAt = 34; public bool Open => _on; public bool Done => _out >= 1 && _t0 > _hold; public float Top => 230 - _h;
        public HudSlip(float width) { Width(width); }
        public void Width(float w) { if (_w == w) return; _w = w; Fix(w, 240); if (_on) Lay(_n.Text, _t.Text); }
        public void Say(string who, string text, float seconds) { _on = true; _dry = 1; _out = 0; _step = 0; _wait = 0.05f; _t0 = 0; _hold = seconds * 0.55f; _form += 1 + text.Length % 7; Lay(who, text); }
        void Lay(string who, string text)
        {
            float s = 44, room = _w - 150 - Tuck; _t.Set(text, s, SeaFace.Form, room, 0, 1.1f); while (_t.Height > 150 && s > 28) { s -= 2; _t.Set(text, s, SeaFace.Form, room, 0, 1.1f); }
            _n.Set(who, 56); _no.Set("Form " + _form, 24, SeaFace.Form); _h = Mathf.Max(132, _t.Height + 72); _tail = 0; float low = -1; for (int i = 0; i < _t.Count; i++) { if (_t.Glyphs[i].W <= 0) continue; if (_t.Y[i] > low + 4) { low = _t.Y[i]; _tail = 0; } _tail = Mathf.Max(_tail, _t.X[i] + s * 0.7f); } _numbered = _w - Tuck - _no.Width - 26 > 74 + _tail + 24;
        }
        public void Resume() { _out = _step = 1; _t0 = _hold; }
        public void Roll() => _on = false;
        protected override bool Step(float dt)
        {
            if (!_on) { if (_out <= 0) return false; _dry = Mathf.MoveTowards(_dry, 0, dt * 9); if (_dry <= 0) _out = Mathf.MoveTowards(_out, 0, dt * 3.2f); return true; }
            _t0 += dt; _jerk *= Mathf.Pow(0.80f, dt * 60); _wait -= dt; if (_step < 1 && _wait <= 0) { _step = Mathf.Min(1, _step + 0.115f); _wait = 0.055f; _jerk = 1; AudioDirector.PlayUi("ui_hover", 0.35f); } _out = Mathf.MoveTowards(_out, _step, dt * 4.5f); return true;
        }
        protected override void Paint(SeaPen pen)
        {
            if (_out < 0.01f) return; float w = _w * _out, x0 = _w - w, y0 = 230 - _h, dy = _jerk * 2.5f * Sea.Jolt; pen.HudShadow(_p, _w + 8, y0 + _h * 0.5f + 15 + dy, w, 0, 1, 0.5f, 0.5f * _out);
            // The strip is pushed out from under the porthole, so it is drawn in three parts: torn head, middle, and what is still inside the machine.
            var uv = _p.Uv; float head = 120, hu = 0.10f; Part(pen, uv, 0, hu, x0, y0 + dy, Mathf.Min(head, w)); if (w > head) Part(pen, uv, hu, hu + (1 - hu) * Mathf.Clamp01((w - head) / (_w - head)), x0 + head, y0 + dy, w - head);
            pen.Alpha = _dry; pen.Ripple(0, 0, 0, _w, 0, 0, _w - Tuck * 0.5f); pen.Text(_t, x0 + 74, y0 + (_h - _t.Height) * 0.5f + 4 + dy, _ink); pen.Ripple(); if (_out > 0.6f && _numbered) pen.Text(_no, _w - Tuck - _no.Width - 26, y0 + _h - 62 + dy, _head); pen.Alpha = Mathf.Clamp01(_out * 2 - 0.6f) * _dry; pen.Text(_n, NameAt, y0 - 74, _who); pen.Alpha = 1;
        }
        void Part(SeaPen pen, Rect uv, float a, float b, float x, float y, float w) => pen.Image(HudArt.Sheet, new Rect(uv.x + uv.width * a, uv.y, uv.width * (b - a), uv.height), x, y, w, _h, 0, 0, 0);
    }

    /// <summary>A voice on the radio: the face behind its lamplit porthole and the words beside it, on tape for our people and on a printed form for theirs.</summary>
    public class HudRadio : VisualElement
    {
        readonly Porthole _pane = new Porthole(172) { Charge = -1 }; SignalTape _tape; readonly HudSlip _slip = new HudSlip(1000); readonly SeaWord _name = new SeaWord("", 52, SeaPaint.Coral); float _in, _w = -1, _quiet; bool _on, _form, _words = true; Vector2 _size;
        public bool On => _on; /// <summary>Out of sight for a moment, while the chart is up. The voice goes on.</summary>
        public bool Duck; /// <summary>Somebody else has the word: go down at once instead of waiting for the next line.</summary>
        public bool Yield; /// <summary>0 below the edge, 1 up. Others make room by it.</summary>
        public float Up => _in;
        public HudRadio() { pickingMode = PickingMode.Ignore; style.position = Position.Absolute; _pane.At(0, 0); Add(_slip); Add(_pane); Add(_name); _name.style.position = Position.Absolute; Ui.Show(this, false); }
        /// <summary>Where the pane and its words stand when they are up, name included. Longer lines stand taller.</summary>
        public Rect Area { get { float up = _form ? _slipY + _slip.Top - 82 : _tapeY + _tape.Top - 80; return new Rect(_left - 12, _topY + Mathf.Min(up, _stack ? PaneAt : 0), _wide + 34, _size.y); } } float _left, _topY, _wide, _tapeY, _slipY; bool _stack;
        /// <summary>The narrow way: the face stands over the near end of its own paper, which then has the whole width for words.</summary>
        float PaneAt => (_form ? _slipY + _slip.Top : _tapeY + _tape.Top) + 34 - Pane * _pk; float _pk = 1;
        const float Pane = 344; float _asked;
        /// <summary>How long the paper would be between these two lines.</summary>
        public static float Paper(float left, float right, float pane) => Mathf.Min(1060, right - left - (Pane - 84) * pane);
        /// <param name="left">Free from here</param><param name="right">to here.</param><param name="pane">Size of the porthole, 1 on a full-sized screen.</param><param name="type">Size of the words.</param>
        public void Layout(Vector2 size, float left, float right, float pane, float type)
        {
            if (_tape != null && size == _size && pane == _asked && _in > 0) { _later = (left, right, pane, type); return; } _later = null; _asked = pane; _size = size; float w = Paper(left, right, pane); _stack = w < 700; if (_stack) { pane *= 0.82f; w = Mathf.Min(1060, right - left); } _pk = pane; bool talking = _on; _slip.Tuck = _stack ? 0 : 12 + 84 * pane; if (_tape == null || Mathf.Abs(w - _w) > 1 || type != _type) { _type = type; _tape?.RemoveFromHierarchy(); _tape = new SignalTape(w, type); Insert(0, _tape); _slip.Width(w); _w = w; } _tape.Tuck = _slip.Tuck;
            // The foot of the paper stays inside the glass's own height, so nothing of it hangs over the edge of the screen.
            float tall = _stack ? 236 + Pane * pane : Pane * pane, y = _stack ? tall - 246 : tall * 0.855f - 224; _tapeY = y; _slipY = y - 6; _wide = _stack ? w : w + (Pane - 84) * pane; _tape.At(0, y); _slip.At(0, _slipY); _nameY = y + 150; _pane.style.transformOrigin = new TransformOrigin(0, 0); _pane.style.scale = new Scale(new Vector3(pane, pane, 1)); _pane.style.left = _stack ? 0 : w - 84 * pane; _pane.style.top = _stack ? PaneAt : 0; _tape.NameAt = _stack ? Pane * pane + 14 : 30; _slip.NameAt = _tape.NameAt + 4;
            style.width = _wide; style.height = tall; _left = right - _wide; _topY = size.y - tall - (pane < 1 ? 14 : 26); style.left = _left; style.top = _topY; if (talking && _last != null) { Say(_last, _words); if (_words && _in > 0.5f) { if (_form) _slip.Resume(); else _tape.Resume(); } }
        }
        /// <summary>The crew changed while somebody was speaking: the paper gets its new length when the pane is down again.</summary>
        (float, float, float, float)? _later; DialogueLine _last;
        float _type, _nameY;
        static bool Official(string id) => id == "stroud" || id == "lyle" || id == "dispatch";
        public void Say(DialogueLine l, bool words)
        {
            _last = l; var c = CharacterCatalog.Get(l.Speaker); _on = true; _words = words; _form = Official(l.Speaker); _quiet = 0; _pane.Portrait = Ui.Portrait(l.Speaker); Ui.Show(_name, !words); float cps = Mathf.Max(40, l.Text.Length / Mathf.Max(0.8f, l.Seconds * 0.6f));
            if (!words) { _tape.Roll(); _slip.Roll(); _name.Text = c.Name; _name.Colour = _form ? SeaPaint.Cream : SeaPaint.Coral; _name.style.left = _stack ? _tape.NameAt : _w - 100 - _name.TextWidth; _name.style.top = _stack ? PaneAt + Pane * _pk * 0.5f - _name.TextHeight * 0.5f : _nameY; } else if (_form) { _tape.Roll(); _slip.Say(c.Name, l.Text, l.Seconds); } else { _slip.Roll(); _tape.Say(c.Name, l.Text, cps); } _paneWant = _stack ? PaneAt : 0;
        }
        float _paneWant, _paneY;
        public void Hush() { _on = false; }
        public void Strike() { _on = false; _in = 0; _tape?.Roll(); _slip.Roll(); Ui.Show(this, false); }
        public void Tick(float dt)
        {
            if (_on) _quiet = 0; else _quiet += dt; bool up = !Duck && (_on || _quiet < 0.45f && _in > 0.01f && !Yield); if (!_on && _quiet > 0.3f) { if (_tape.Open) _tape.Roll(); if (_slip.Open) _slip.Roll(); }      // the pane stays for a breath, so two lines in a row do not pump it up and down
            _pane.Talk = _on && (!_words || (_form ? !_slip.Done : !_tape.Done)) ? 1 : 0; float was = _in; _in = Sea.Ease(_in, up ? 1 : 0, up ? 0.13f : 0.11f, dt); if (_in < 0.004f && !up) { _in = 0; if (_later.HasValue) { var n = _later.Value; Layout(_size, n.Item1, n.Item2, n.Item3, n.Item4); } } if (_in != was) { Ui.Show(this, _in > 0); Ui.Move(this, 0, (1 - _in) * 500); } if (_stack && Mathf.Abs(_paneY - _paneWant) > 0.3f) { _paneY = was <= 0.02f ? _paneWant : Sea.Ease(_paneY, _paneWant, 0.2f, dt); _pane.style.top = _paneY; }
        }
    }

    /// <summary>Words painted across the head of the screen, letter by letter like a stencil brush going over them: notices, bells, the name of something big.</summary>
    public class HudSpeech : SeaThing
    {
        readonly SeaText _a = new SeaText(), _b = new SeaText(); readonly SeaPen.Brush _ba = new SeaPen.Brush(), _bb = new SeaPen.Brush { Wear = 0.3f }; float _alpha, _y, _t; bool _on; string _s1 = "", _s2 = ""; float _size = 66, _room = 1200, _from, _to = 1920; public float Lit;
        public HudSpeech() { At(0, 0); }
        /// <summary>Where the words are while they are being read.</summary>
        public Rect Area => _on || _alpha > 0.05f ? new Rect(_mid - Wide * 0.5f, _y, Wide, _a.Height + (_b.Count > 0 ? _b.Height : 0)) : default; float Wide => Mathf.Max(_a.Width, _b.Width);
        /// <param name="from">The words stay right of this line</param><param name="to">and left of this one, as near the middle of the screen as that allows.</param>
        public void Say(string main, string sub, Color colour, float y, float size, float from, float to) { _from = from; _to = to; _s1 = main ?? ""; _s2 = sub ?? ""; _size = size; _ba.Colour = colour; _bb.Colour = SeaPaint.Cream; _y = y; _on = true; _alpha = 1; _t = 0; Lay(); Touch(); }
        public void Hush() => _on = false;
        /// <summary>The place is needed: the same words go on somewhere else.</summary>
        public void Shift(float y, float from, float to) { if (!_on) return; _y = y; _from = from; _to = to; _t = 0; Lay(); Touch(); }
        public bool On => _on;
        public void Strike() { _on = false; _alpha = 0; Touch(); }
        void Lay()
        {
            float s = _size; _room = _to - _from; for (; ; s -= 4) { _a.Set(_s1, s, SeaFace.Stencil, _room, 0.5f); if (_a.Lines < 2 || s <= _size * 0.72f) break; } _b.Set(_s2, Mathf.Max(38, s * 0.56f), SeaFace.Plain, _room, 0.5f); _mid = Mathf.Clamp(HudView.Size.x * 0.5f, _from + Wide * 0.5f, Mathf.Max(_from + Wide * 0.5f, _to - Wide * 0.5f));
        }
        protected override void Shown() => Lay();
        protected override bool Step(float dt) { if (!_on && _alpha <= 0) return false; _t += dt; _alpha = Mathf.MoveTowards(_alpha, _on ? 1 : 0, dt * 3.5f); _ba.Lit = Sea.Ease(_ba.Lit, Lit, 0.12f, dt); return true; }
        protected override void Paint(SeaPen pen)
        {
            if (_alpha <= 0) return; float x = _mid - _room * 0.5f; pen.Alpha = Sea.Smooth(0, 1, _alpha) * Mathf.Clamp01(_t * 8); float pop = 1 + 0.10f * Mathf.Exp(-_t * 9) * Sea.Motion; pen.Around(_mid, _y + _a.Height * 0.5f, 0, pop); pen.Text(_a, x - _mid, -_a.Height * 0.5f, _ba); pen.Home(); if (_b.Count > 0) { pen.Alpha *= Mathf.Clamp01(_t * 4 - 0.9f); pen.Text(_b, x, _y + _a.Height - 4, _bb); } pen.Alpha = 1;
        }
        float _mid = 960;
    }

    /// <summary>The ship's bell that marks a checkpoint: swings down into view, rings once, and sends a ring of foam out across the screen.</summary>
    public class HudBell : SeaThing
    {
        readonly SeaPiece _p = SeaArt.Get("bell"), _ring = SeaArt.Get("ring"); readonly HudPiece _foam = HudArt.Get("foam"); Swing _s; float _in, _glow, _wave = 9; bool _on; Vector2 _size; const float W = 148;
        public HudBell() { At(0, 0); }
        public Vector2 Size { set => _size = value; } /// <summary>Where it hangs, from the left.</summary>
        public float X = 960; public float Up => _in;
        public void Ring() { _on = true; _wave = -0.22f; _struck = false; }
        bool _struck;
        public void Leave() => _on = false;
        public void Strike() { _on = false; _in = 0; _wave = 9; Touch(); }
        protected override bool Step(float dt)
        {
            float was = _in; _in = Sea.Ease(_in, _on ? 1 : 0, _on ? 0.16f : 0.09f, dt); if (_in < 0.004f && !_on) _in = 0; if (_wave < 1.3f) { _wave += dt; if (!_struck && _wave >= 0) { _struck = true; _glow = 1; _s.Push(6.5f * (Sea.Calm ? 0.5f : 1)); } } _s.Step(dt, 5.4f, 0.7f, Mathf.Sin(Sea.T * 0.9f) * 0.015f); _glow *= Mathf.Pow(0.972f, dt * 60); return _in > 0 || was > 0 || _wave < 1.3f;
        }
        protected override void Paint(SeaPen pen)
        {
            Vector2 at = new Vector2(X, 12 - 250 * (1 - _in)); if (_wave > 0 && _wave < 1.3f)
            {
                float k = _wave / 1.3f, r = Mathf.Lerp(40, _size.magnitude * 0.82f, 1 - (1 - k) * (1 - k)), a = (1 - k) * (Sea.Calm ? 0.35f : 0.75f); pen.Alpha = a; Vector2 c = new Vector2(at.x, 110); for (int i = 0; i < 4; i++) { pen.Around(c.x, c.y, i * Mathf.PI * 0.5f); pen.Hud(_foam, 0, 0, r, 0, 1, 1); } pen.Home(); pen.Alpha = 1;
            }
            if (_in < 0.01f) return; float h = W * _p.Aspect; pen.Shadow(_ring, at.x + 6, at.y + 10, 46, 0, 0.5f, 0.5f, 0.6f, 8); pen.Pic(_ring, at.x, at.y, 46); pen.Around(at.x, at.y + 8, _s.Angle); pen.Shadow(_p, W * 0.06f, W * 0.09f, W, 0, 0.5f, 0.10f, 0.6f, 14); pen.Expose = 0.12f + _glow * 0.6f; pen.Heat = _glow * 0.10f; pen.Pic(_p, 0, 0, W, 0, 0.5f, 0.10f); pen.Reset(); if (_glow > 0.02f) pen.Pool(0, h * 0.45f, W * 1.5f, W * 1.4f, new Color(1, 0.76f, 0.38f), _glow * 0.5f, 1, 1.4f); pen.Home();
        }
    }

    /// <summary>Old Marrow's health: the lip of its bucket, teeth and all. Every blow loosens them and they drop out one at a time.</summary>
    public class HudJaw : SeaThing
    {
        struct Tooth { public Vector2 P, V; public float Rot, Spin, Shake, Since; public bool Off; }
        readonly Tooth[] _t; readonly HudPiece _lip = HudArt.Get("jaw"), _tooth = HudArt.Get("tooth"); readonly float _pitch; float _full = 1, _hit, _jolt; public readonly float W;
        public HudJaw(int teeth, float pitch = 92) { _t = new Tooth[teeth]; _pitch = pitch; W = teeth * pitch; Fix(W, 200); for (int i = 0; i < teeth; i++) _t[i].P = Seat(i); }
        Vector2 Seat(int i) { float u = (i + 0.5f) / _t.Length * 2 - 1; return new Vector2((i + 0.5f) * _pitch, 62 + (1 - u * u) * 18); }
        public float Full { get => _full; set { value = Mathf.Clamp01(value); if (value < _full) { _hit = Mathf.Min(1, _hit + (_full - value) * 14); } else if (value > _full + 0.3f) for (int i = 0; i < _t.Length; i++) _t[i] = new Tooth { P = Seat(i) }; _full = value; } }
        protected override bool Step(float dt)
        {
            float left = _full * _t.Length, h = dt * 60; _hit *= Mathf.Pow(0.94f, h); _jolt *= Mathf.Pow(0.9f, h);
            for (int i = 0; i < _t.Length; i++)
            {
                ref var t = ref _t[i]; if (!t.Off) { t.Shake = Sea.Ease(t.Shake, Mathf.Max(Mathf.Clamp01(i + 1 - left) * (_full < 1 ? 1 : 0), i + 1 > left - 1 ? _hit : _hit * 0.25f), 0.2f, dt); t.P = Seat(i) + new Vector2(0, t.Shake * 6); if (i >= left && i > 0 || _full <= 0) { t.Off = true; t.V = new Vector2(-2 + Random.value * 4, -3 - Random.value * 3); t.Spin = 0.12f - Random.value * 0.24f; t.Since = 0; _jolt = 1; AudioDirector.PlayUi("ui_stamp", 0.8f); } }
                else if (t.Since < 4) { t.Since += dt; t.V.y += 0.80f * h; t.P += t.V * h; t.Rot += t.Spin * h; }
            }
            return true;
        }
        protected override void Paint(SeaPen pen)
        {
            float j = _jolt * Sea.Jolt, time = Sea.T; for (int pass = 0; pass < 3; pass++) for (int i = 0; i < _t.Length; i++)
            {
                ref var t = ref _t[i]; Vector2 s = Seat(i) + new Vector2(0, Mathf.Sin(time * 50 + i) * 5 * j); float slope = (Seat(Mathf.Min(_t.Length - 1, i + 1)).y - Seat(Mathf.Max(0, i - 1)).y) / (_pitch * 2), w = _pitch * 0.46f, rot = t.Off ? t.Rot : slope + Mathf.Sin(time * 70 + i * 2) * 0.05f * t.Shake * Sea.Jolt;
                if (pass == 0) { pen.HudShadow(_lip, s.x + 8, s.y - 20 + 14, _pitch * 1.01f, slope); if (!t.Off || t.Since < 4) pen.HudShadow(_tooth, t.P.x + 7, t.P.y + 14, w, rot, 0.5f, 0.12f, 0.55f); continue; }
                if (pass == 1) { if (t.Off && t.Since >= 4) continue; pen.Expose = 0.16f + t.Shake * 0.5f; pen.Heat = t.Shake * 0.12f * Sea.Lamp; pen.Hud(_tooth, t.P.x, t.P.y, w, rot, 0.5f, 0.12f); pen.Reset(); continue; }
                pen.Expose = 0.16f; pen.Hud(_lip, s.x, s.y - 20, _pitch * 1.01f, slope); pen.Reset(); if (t.Off && t.Since < 0.8f) pen.Pool(s.x, s.y + 4, 60, 46, new Color(1, 0.55f, 0.2f), (0.8f - t.Since) * 0.8f, 1, 1.5f);
            }
        }
    }

    /// <summary>The last ten seconds of a clock, one huge number at a time.</summary>
    public class HudCount : SeaThing
    {
        readonly SeaText _t = new SeaText(); readonly SeaPen.Brush _b = new SeaPen.Brush { Colour = SeaPaint.Coral, Wear = 0.5f }; int _n = -1; float _age, _a; public Vector2 Spot; public HudCount() { At(0, 0); }
        public bool On => _n >= 0;
        /// <summary>Whole seconds left, or -1 for no clock.</summary>
        public void Set(int n) { if (n > 10) n = -1; if (n == _n) return; _n = n; if (n < 0) return; _t.Set(Ui.Num(n), 150); _age = 0; AudioDirector.PlayUi("ui_tick", n <= 3 ? 0.9f : 0.55f); }
        protected override void Shown() { if (_n >= 0) _t.Set(Ui.Num(_n), 150); }
        protected override bool Step(float dt) { float was = _a; _age += dt; _a = Mathf.MoveTowards(_a, _n >= 0 ? 1 : 0, dt * 5); return _a > 0 || was > 0; }
        protected override void Paint(SeaPen pen) { if (_a <= 0) return; pen.Alpha = _a; pen.Around(Spot.x, Spot.y, 0, 1 + 0.28f * Mathf.Exp(-_age * 9) * Sea.Motion); pen.Text(_t, -_t.Width * 0.5f, -_t.Height * 0.5f, _b); pen.Home(); pen.Alpha = 1; }
    }
}
