using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// A big machine's health as the chain it hangs from, across the top of the screen. As Full drops, links strain and glow, shear, and fall away.
    /// Title and Sub are painted beneath for a few seconds after Announce.
    /// </summary>
    public class ChainBar : SeaThing
    {
        struct Link { public Vector2 P, V; public float Rot, Spin, Strain, Since; public bool Off; }
        readonly Link[] _l; readonly SeaPiece _face = SeaArt.Get("link"), _edge = SeaArt.Get("link_edge"), _cut = SeaArt.Get("link_cut"); readonly float _pitch, _w; float _full = 1, _jolt, _say, _hit; readonly SeaText _t = new SeaText(), _s = new SeaText(); readonly SeaPen.Brush _b = new SeaPen.Brush(), _b2 = new SeaPen.Brush { Colour = SeaPaint.Dim, Wear = 0.3f }; string _title, _sub;
        public bool Sounds = true;
        public ChainBar(int links = 15, float pitch = 62) { _l = new Link[links]; _pitch = pitch; _w = pitch * 1.62f; for (int i = 0; i < links; i++) _l[i].P = Home(i); Fix(links * pitch + _w, 330); }
        Vector2 Home(int i) { float u = i / (_l.Length - 1f) * 2 - 1; return new Vector2(_w * 0.5f + (i + 0.5f) * _pitch, 54 + (1 - u * u) * 16); }
        /// <summary>Health, 1 whole .. 0 broken.</summary>
        public float Full { get => _full; set { value = Mathf.Clamp01(value); if (value < _full) _hit = Mathf.Min(1, _hit + (_full - value) * 12); else if (value > _full + 0.3f) for (int i = 0; i < _l.Length; i++) _l[i] = new Link { P = Home(i) }; _full = value; } }
        public void Announce(string title, string sub, float seconds = 5) { _title = title; _sub = sub; _t.Set(title, 92, SeaFace.Stencil, 0, 0.5f); _s.Set(sub, 44, SeaFace.Plain, 0, 0.5f); _say = seconds; }
        protected override bool Step(float dt)
        {
            int n = _l.Length; float left = _full * n; _jolt *= Mathf.Pow(0.90f, dt * 60); _hit *= Mathf.Pow(0.94f, dt * 60); _say -= dt; float h = dt * 60;
            for (int i = 0; i < n; i++)
            {
                ref var l = ref _l[i]; if (!l.Off) { float strain = Mathf.Clamp01(i + 1 - left) * (_full < 1 ? 1 : 0); l.Strain = Sea.Ease(l.Strain, Mathf.Max(strain, i + 1 > left - 1 ? _hit * 0.8f : _hit * 0.2f), 0.2f, dt); l.P = Home(i); if (i >= left && i > 0 || _full <= 0) { l.Off = true; l.V = new Vector2(2.4f + Random.value * 4.6f, -7 - Random.value * 5); l.Spin = 0.16f - Random.value * 0.32f; l.Since = 0; _jolt = 1; if (Sounds) AudioDirector.PlayUi("ui_stamp", 0.7f); } }
                else if (l.Since < 4) { l.Since += dt; l.V.y += 0.72f * h; l.P += l.V * h; l.Rot += l.Spin * h; l.Strain *= Mathf.Pow(0.96f, h); }
            } return true;
        }
        protected override void Paint(SeaPen pen)
        {
            float t = Sea.T, jolt = _jolt * Sea.Jolt;
            for (int pass = 0; pass < 2; pass++) for (int i = 0; i < _l.Length; i++)
            {
                ref var l = ref _l[i]; if (l.Off && l.Since >= 4) continue; bool e = i % 2 == 1; var p = e ? _edge : l.Off ? _cut : _face; float shake = l.Off ? 0 : l.Strain * Sea.Jolt, x = l.P.x + Mathf.Sin(t * 80 + i) * 2.6f * shake, y = l.P.y + (l.Off ? 0 : Mathf.Sin(t * 1.7f + i * 0.5f) * 3.4f * Sea.Motion + jolt * Mathf.Sin(t * 50 + i) * 6), slope = l.Off ? l.Rot : (Home(Mathf.Min(_l.Length - 1, i + 1)).y - Home(Mathf.Max(0, i - 1)).y) / (_pitch * 2);
                if (pass == 0) { pen.Shadow(p, x + 7, y + 13, _w, slope, 0.5f, 0.5f, 0.62f, 11); continue; } pen.Expose = 0.12f + l.Strain * 0.5f; pen.Heat = l.Strain * 0.28f * Sea.Lamp; pen.Pic(p, x, y, _w, slope); pen.Reset(); if (l.Strain > 0.05f) pen.Pool(x, y, _w * 0.62f, _w * 0.55f, new Color(1, 0.45f, 0.16f), l.Strain * 0.55f * Sea.Lamp, 1, 1.5f);
            }
            float a = Mathf.Clamp01(_say * 1.4f); if (_title == null || a < 0.01f) return; float mid = (_l.Length * _pitch + _w) * 0.5f; pen.Alpha = a; pen.Text(_t, mid - _t.Width * 0.5f, 112, _b); pen.Text(_s, mid - _s.Width * 0.5f, 206, _b2); pen.Alpha = 1;
        }
        protected override void Shown() { if (_title != null) { float s = _say; Announce(_title, _sub); _say = s; } }
    }

    /// <summary>A bell buoy that lights what it floats beside. Give X a target and it drifts there; it rides the tide on top of the stack, or sits at Y.</summary>
    public class Buoy : SeaThing
    {
        readonly SeaPiece _p = SeaArt.Get("buoy"); Swing _roll; float _x = float.NaN, _lamp; public readonly float W; public float X = float.NaN, Y = 300;
        /// <summary>Follow the waterline.</summary>
        public bool Afloat = true;
        public float Lamp => _lamp;
        public Buoy(float width = 118) { W = width; At(0, 0); }
        public void Knock(float f) => _roll.Push(f);
        /// <summary>Where it is now.</summary>
        public float Where => _x;
        protected override bool Step(float dt)
        {
            if (float.IsNaN(X)) return false; if (float.IsNaN(_x)) _x = X; float was = _x; _x = Sea.Ease(_x, X, 0.07f, dt); var tide = Afloat ? SeaTide.Top : null; _roll.Push(Mathf.Clamp((_x - was) * -0.016f, -0.12f, 0.12f) * Sea.Motion); _roll.Step(dt, 2.6f, 1.2f, (tide != null ? tide.SlopeAt(_x) * 0.9f : 0) + Mathf.Sin(Sea.T * 1.9f) * 0.10f * Sea.Motion); if (tide != null) Y = tide.LineAt(_x);
            float beat = Sea.Calm ? 0.8f : 0.5f + 0.5f * Mathf.Sin(Sea.T * 2.6f); _lamp = 0.35f + beat * 0.65f; return true;
        }
        protected override void Paint(SeaPen pen)
        {
            if (float.IsNaN(_x)) return; float h = W * _p.Aspect; pen.Around(_x, Y + h * 0.075f, Mathf.Clamp(_roll.Angle, -0.42f, 0.42f)); if (!Afloat) pen.Shadow(_p, W * 0.07f, W * 0.10f, W, 0, 0.5f, 0.86f, 0.6f, 12); pen.Expose = 0.10f + 0.10f * _lamp; pen.Wet = Afloat; pen.Pic(_p, 0, 0, W, 0, 0.5f, 0.86f); pen.Reset(); float ly = -h * 0.80f;
            pen.Pool(0, ly, W * 0.62f, W * 0.62f, new Color(1, 0.80f, 0.50f), _lamp * 0.95f, 1, 2.2f); pen.Pool(0, ly, W * 2.6f, W * 2.1f, new Color(1, 0.58f, 0.25f), _lamp * 0.20f, 1, 1.7f); pen.Home();
            if (Afloat && SeaTide.Top != null) pen.Pool(_x, Y + 6, W * 1.5f, W * 0.16f, new Color(1, 0.78f, 0.45f), _lamp * 0.30f, 1, 1.4f);
        }
    }

    /// <summary>A ship's bell on a bracket. Ring swings it and lights it; a bell not earned yet is dull (Won = false).</summary>
    public class SeaBell : SeaThing
    {
        readonly SeaPiece _p = SeaArt.Get("bell"); Swing _s; float _glow, _won; bool _wonWant; public readonly float W;
        public SeaBell(float width = 170, bool won = true) { W = width; _wonWant = won; _won = won ? 1 : 0; Fix(width, width * _p.Aspect); }
        public bool Won { get => _wonWant; set => _wonWant = value; }
        /// <summary>note 1..3 picks the pitch, 0 rings silently.</summary>
        public void Ring(float force = 1, int note = 1) { _wonWant = true; _s.Push(6.5f * force * (Sea.Calm ? 0.5f : 1)); _glow = 1; if (note > 0) AudioDirector.PlayUi("bell_" + Mathf.Clamp(note, 1, 3)); }
        public void Nudge(float f) => _s.Push(f);
        protected override bool Step(float dt) { _won = Sea.Ease(_won, _wonWant ? 1 : 0, 0.12f, dt); _s.Step(dt, 5.6f, 0.75f, Mathf.Sin(Sea.T * 0.9f + W) * 0.015f * Sea.Motion); _glow *= Mathf.Pow(0.972f, dt * 60); return true; }
        protected override void Paint(SeaPen pen)
        {
            const float py = 0.10f; float h = W * _p.Aspect; pen.Around(W * 0.5f, h * py, _s.Angle); pen.Shadow(_p, W * 0.06f, W * 0.09f, W, 0, 0.5f, py, 0.6f, 14); pen.Shade = -(1 - _won) * 0.80f; pen.Expose = 0.10f + _glow * 0.6f; pen.Heat = _glow * 0.10f; pen.Pic(_p, 0, 0, W, 0, 0.5f, py); pen.Reset(); if (_glow > 0.02f) pen.Pool(0, h * 0.45f, W * 1.2f, W * 1.1f, new Color(1, 0.76f, 0.38f), _glow * 0.45f, 1, 1.4f); pen.Home();
        }
    }

    /// <summary>
    /// A gull that knows the way. Set Target and it flies there, banking and flapping, then holds or circles; Label is painted under it.
    /// Coordinates are the parent's units, so place the element at 0,0.
    /// </summary>
    public class Gull : SeaThing
    {
        readonly SeaPiece[] _f = new SeaPiece[8]; readonly SeaText _t = new SeaText(); public readonly SeaPen.Brush Brush = new SeaPen.Brush(); Vector2 _p, _v; float _a, _beat, _show, _effort; bool _placed; string _label = ""; float _size;
        public Vector2 Target; /// <summary>Radius to wheel around the target, 0 to hover over it.</summary>
        public float Circle;
        /// <summary>Which way to point while hovering, degrees clockwise from east. Null looks where it flies.</summary>
        public float? Face; public float Scale = 1; public bool Away; public Vector2 Where => _p; /// <summary>In front of a picture of the sky, where a shadow has nothing to fall on.</summary>
        public bool Sky;
        public Gull(float labelSize = 46) { _size = labelSize; for (int i = 0; i < 8; i++) _f[i] = SeaArt.Get("gull" + i); At(0, 0); }
        public string Label { get => _label; set { value ??= ""; if (_label == value) return; _label = value; _t.Set(value, _size, SeaFace.Stencil); } }
        public void Place(Vector2 p) { _p = p; _placed = true; _v = Vector2.zero; }
        protected override bool Step(float dt)
        {
            if (!_placed) Place(Target + new Vector2(-260, -320)); float t = Sea.T; Vector2 want = Target; if (Circle > 0) { float a = t * 1.15f; want += new Vector2(Mathf.Cos(a), Mathf.Sin(a) * 0.72f) * Circle; } else want += new Vector2(Mathf.Sin(t * 1.3f) * 15, Mathf.Cos(t) * 12) * Sea.Motion;
            Vector2 to = want - _p; float far = to.magnitude; _v = Vector2.Lerp(_v, to * Mathf.Lerp(2.2f, 3.4f, Mathf.Clamp01(far / 400)), 1 - Mathf.Exp(-dt * 5)); _p += _v * dt; float speed = _v.magnitude; float look = Face.HasValue && far < 140 ? Face.Value * Mathf.Deg2Rad : speed > 12 ? Mathf.Atan2(_v.y, _v.x) : _a; _a += Mathf.DeltaAngle(_a * Mathf.Rad2Deg, look * Mathf.Rad2Deg) * Mathf.Deg2Rad * (1 - Mathf.Exp(-dt * 5)); _a += Mathf.Sin(t * 0.8f) * 0.0012f;
            _effort = Mathf.Lerp(_effort, speed > 120 || Mathf.Sin(t * 0.9f + 2) < 0.15f ? 1 : 0, 1 - Mathf.Exp(-dt * 3)); _beat += dt * (_effort > 0.4f ? (Sea.Calm ? 6 : 11) : 0); _show = Sea.Ease(_show, Away ? 0 : 1, 0.09f, dt); return _show > 0.005f || !Away;
        }
        protected override void Paint(SeaPen pen)
        {
            if (_show < 0.01f) return; float w = 93 * Scale; int f = _effort > 0.4f ? (int)Mathf.Repeat(_beat, 8) : Mathf.RoundToInt(1 + Mathf.Sin(Sea.T * 1.4f)) & 7; pen.Alpha = _show; if (!Sky) pen.Shadow(_f[f], _p.x + 40 * Scale, _p.y + 74 * Scale, w * 0.94f, _a, 0.5f, 0.5f, 0.42f, 7); pen.Expose = 0.15f; pen.Pic(_f[f], _p.x, _p.y, w, _a); pen.Reset(); pen.Alpha = _show; if (_t.Count > 0) pen.Text(_t, _p.x - _t.Width * 0.5f, _p.y + 84 * Scale, Brush); pen.Alpha = 1;
        }
        protected override void Shown() => _t.Set(_label, _size);
    }

    /// <summary>
    /// Radio words hammered onto punched signal tape that feeds out to the left from the element's right edge. Call Say for every line; it types
    /// itself and the tape chatters while it does. Roll takes the tape back in. Longer lines make the strip taller upwards: its foot stays put.
    /// </summary>
    public class SignalTape : SeaThing
    {
        readonly SeaPiece _p = SeaArt.Get("tape"); readonly SeaText _t = new SeaText(), _n = new SeaText(); readonly SeaPen.Brush _ink = new SeaPen.Brush { Print = true, Stain = 0, Wear = 0.5f, Colour = SeaPaint.Print }, _name = new SeaPen.Brush { Colour = SeaPaint.Coral }; readonly float _w; float _out, _shown, _cps, _h = 150, _hWant = 150, _feed, _size, _dry; bool _on; int _clack;
        public SignalTape(float width = 1080, float size = 46) { _w = width; _size = size; Fix(width, 230); }
        /// <summary>How much of the right end something else covers, usually the radio porthole: words keep clear of it.</summary>
        public float Tuck; /// <summary>Where the speaker's name begins.</summary>
        public float NameAt = 30; /// <summary>Head of the paper once it has its full height, in this element's units.</summary>
        public float Top => 224 - _hWant;
        public bool Done => _shown >= _t.Count; public bool Open => _on; public float Out => _out;
        public int Written => Mathf.Min(_t.Count, (int)_shown);
        /// <summary>official: the Authority's cold form strip instead of the crew's tape.</summary>
        public void Say(string who, string text, float perSecond = 40, bool official = false)
        {
            _on = true; _dry = 1; _cps = perSecond; _shown = -_cps * Mathf.Max(0.06f, 0.45f - _out * 0.45f); _n.Set(who, 56); _name.Colour = official ? SeaPaint.Cream : SeaPaint.Coral; _ink.Colour = official ? SeaPaint.Cobalt : SeaPaint.Print; _cold = official; float s = _size; _t.Set(text, s, official ? SeaFace.Form : SeaFace.Plain, _w - 110 - Tuck, 0, 1.06f); while (_t.Height > 170 && s > 30) { s -= 3; _t.Set(text, s, official ? SeaFace.Form : SeaFace.Plain, _w - 110 - Tuck, 0, 1.06f); } _hWant = Mathf.Max(104, _t.Height + 62);
        }
        bool _cold;
        public void Finish() => _shown = 1e5f; /// <summary>The same line on paper of a new length: it lies there as it did, instead of being sent again.</summary>
        public void Resume() { _out = 1; _h = _hWant; Finish(); }
        public void Roll() { _on = false; }
        protected override bool Step(float dt)
        {
            // The words go first, all at once; then the blank paper rolls in.
            if (!_on) _dry = Mathf.MoveTowards(_dry, 0, dt * 9); _out = Sea.Ease(_out, _on || _dry > 0 ? 1 : 0, _on ? 0.085f : 0.12f, dt); _h = Sea.Ease(_h, _hWant, 0.2f, dt); if (_out < 0.004f && !_on) return false; bool was = Done; if (!was) { _shown += dt * _cps; _feed += dt * 46; int k = (int)(_shown / 3); if (k != _clack && _shown > 0) { _clack = k; _kick = 1; } } _kick *= Mathf.Pow(0.75f, dt * 60); return true;
        }
        float _kick;
        /// <summary>Words are stamped whole: half a word on the paper reads as a fault.</summary>
        static int Whole(SeaText t, float shown) { int n = Mathf.Min(t.Count, Mathf.CeilToInt(shown)); if (n <= 0) return 0; while (n < t.Count && n < t.Text.Length && t.Text[n] != ' ' && t.Text[n] != '\n') n++; return n; }
        protected override void Paint(SeaPen pen)
        {
            if (_out < 0.01f) return; const int N = 24; float w = _w * Mathf.Clamp01(_out * 1.04f), top = 224 - _h, t = Sea.T, wave = 5 * Sea.Motion; float Y(float u) => Mathf.Sin(u * 5 - t * 1.9f) * wave + (1 - u) * (1 - u) * (1 - u) * 30; float unit = _h / _p.H;
            for (int pass = 0; pass < 2; pass++) for (int i = 0; i < N; i++)
            {
                float a = i / (float)N, b = (i + 1f) / N, x0 = _w - w * (1 - a), x1 = _w - w * (1 - b), ua = (a * w + _feed) / unit / _p.W, ub = (b * w + _feed) / unit / _p.W; if (_cold) { pen.Tint = new Color(0.74f, 0.84f, 1); pen.Expose = 0.45f; } pen.Band(_p, x0, top + Y(a), x1, top + Y(b), _h, ua, ub, pass == 0 ? 0.55f : 0, Mathf.Cos(a * 5 - t * 1.9f) * -0.10f - (a < 0.06f ? 0.35f * (1 - a / 0.06f) : 0)); pen.Reset();
            }
            pen.Ripple(wave, 5, t * 1.9f, w, 30, _w - w, _w - Tuck * 0.5f); pen.Alpha = _dry; pen.Text(_t, _w - w + 46, top + (_h - _t.Height) * 0.5f + _kick * 1.5f, _ink, Whole(_t, _shown)); pen.Ripple(); pen.Alpha = Mathf.Clamp01(_out * 2 - 1) * _dry; pen.Text(_n, NameAt, top - 72 + Y(0.06f) * 0.6f, _name); pen.Alpha = 1;
        }
    }
}
