using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Every job is a signal flag on a rope across the top left: run up when it comes, snapped down when it is done. Its name is painted beneath for a moment
    /// when the floor is free, and the name of the main job then stays there, smaller. The rest is wordless: brush ticks for "two of three" or for progress, and a painted clock when time is short.
    /// The deck gun's shells hang on the same rope, and a red lantern while an alarm is up.
    /// </summary>
    public class HudHalyard : SeaThing
    {
        sealed class Flag
        {
            public Objective O; public string Said, Piece; public SeaPiece Cloth; public float W, H, At = -170, Slot, Fly, Show, Phase, Row, Delay, Flare, Gone, Drop, Clock, Rest, Y = -1; public bool Down, Lost, Speaks, Optional; public int Secs = -1, Lit, Count = -1; public readonly SeaText Name = new SeaText(), Time = new SeaText(), Tally = new SeaText(), End = new SeaText();
            public readonly SeaPen.Brush B = new SeaPen.Brush(), BTime = new SeaPen.Brush { Colour = SeaPaint.Amber }, BEnd = new SeaPen.Brush { Colour = SeaPaint.Amber }; public Swing Sway;
        }
        sealed class Shell { public float X, Y, Fall, Spin, Rot; public bool Fired, In; public Swing Sway; }
        const float NameSize = 50, Hold = 2.7f; float Small => _full - _inset < 700 ? 0.88f : 0.78f; readonly HudFloor _floor; readonly List<Flag> _flags = new List<Flag>(); readonly Shell[] _shells = new Shell[6]; int _shellCount; SeaRope _rope; readonly SeaPiece _strand = SeaArt.Get("rope"), _shell = SeaArt.Get("shell"), _lantern = SeaArt.Get("lantern"), _ring = SeaArt.Get("ring"); float _span, _full, _haul, _slide, _in, _peek, _lampIn, _short; Swing _lamp; bool _alarm; float _shellGlow;
        /// <summary>Hold Tab: every name at once.</summary>
        public bool Peek;
        /// <summary>Out of the way while the opening shot runs or the mission is over.</summary>
        public bool Away = true;
        /// <summary>Haul the rope in so the middle of the screen is free for a chain.</summary>
        public bool Short { get => _tight; set { if (_tight == value) return; _tight = value; Place(); } } bool _tight;
        /// <summary>The player is being told about the deck gun: the shells glow.</summary>
        public bool Point;
        public bool ShowShells = true; public bool Alarm { get => _alarm; set { if (_alarm == value) return; _alarm = value; if (value) _lamp.Push(3); Place(); } }
        /// <summary>Lowest point used by flags, ticks and clocks, so other things keep clear.</summary>
        public float Foot { get; private set; } = 200; public float Right => Mathf.Lerp(_full, Mathf.Min(_full, Mathf.Max(400, _need)), _short); float _need = 400;
        /// <summary>How far along the rope anything hangs.</summary>
        public float Used => _end + (ShowShells && _shellCount > 0 ? _shellCount * Pitch + 10 : 0) + (_alarm ? Tight ? 120 : 140 : 0);
        bool Tight => _full < 700 || Short; float Pitch => Tight ? 28 : 36;
        /// <summary>Where names are being read right now, or nothing.</summary>
        public Rect Reads { get; private set; } /// <summary>And where the main job's name stays between times.</summary>
        public Rect Rests { get; private set; } /// <summary>Taken from the left by a notch.</summary>
        public float Inset { get => _inset; set { if (_inset == value) return; _inset = value; Place(); } } float _inset;
        /// <summary>The job whose name stays: the one with a clock running, else the first that is not a favour. Of several with nothing to count, the one whose gauge is showing.</summary>
        Flag Main() { Flag first = null; foreach (var f in _flags) { if (f.Down || f.Optional || f.O == null) continue; if (f.Secs >= 0) return f; if (first == null || first.O.Target == 0 && first.O.Progress01 < 0 && f.O.Progress01 >= 0) first = f; } return first; }
        public int Count { get { int n = 0; foreach (var f in _flags) if (!f.Down) n++; return n; } }

        public HudHalyard(HudFloor floor) { _floor = floor; At(0, 0); for (int i = 0; i < _shells.Length; i++) _shells[i] = new Shell(); Span(880); }
        public void Span(float units) { if (Mathf.Abs(units - _full) < 1) return; _full = _span = units; _rope = new SeaRope(new Vector2(-24, 26), new Vector2(units, -30), 22, 1.05f); Fix(units, 260); foreach (var f in _flags) { Cut(f); Letter(f); } Place(); }
        /// <summary>Smaller cloth on the short rope of a touch screen.</summary>
        void Cut(Flag f) { f.H = (f.Optional ? 64 : 90) * (_full < 700 ? 0.82f : 1); f.W = f.H / f.Cloth.Aspect; }
        public void Strike() { foreach (var f in _flags) _floor.Drop(f); _flags.Clear(); _shellCount = 0; _alarm = false; _lampIn = 0; Touch(); }

        // ---- jobs ----
        Flag Find(Objective o) { for (int i = 0; i < _flags.Count; i++) if (_flags[i].O == o && !_flags[i].Down) return _flags[i]; return null; }
        /// <summary>A job is new, has changed, or is over.</summary>
        public void Raise(Objective o)
        {
            _still = 0; _told = 0; var f = Find(o); if (o.State != ObjectiveState.Active) { if (f != null) Lower(f, o.State == ObjectiveState.Failed); return; }
            string piece = HudJobs.Flag(o); if (f != null && f.Piece != piece) { f.Down = true; f.O = null; f.Gone = 0; _floor.Drop(f); f = null; }
            bool fresh = f == null; if (fresh) { int up = Count; f = new Flag { O = o, Piece = piece, Cloth = SeaArt.Get(piece), Phase = _flags.Count * 1.7f, Optional = o.Optional, Delay = up == 0 ? 0 : 0.25f * up }; Cut(f); int at = _flags.Count; if (!f.Optional) for (at = 0; at < _flags.Count && !_flags[at].Optional; ) at++; _flags.Insert(at, f); Place(); }
            bool words = f.Said != o.Text; if (words) { f.Said = o.Text; Letter(f); } if (fresh || words) _floor.Ask(f.Optional ? HudVoice.Extra : HudVoice.Job, f, Hold + o.Text.Length * 0.012f, () => f.Speaks = true, () => f.Speaks = false, 30);
            if (!fresh && o.Count > f.Count && f.Count >= 0) { f.Flare = 1; f.Sway.Push(2); } f.Count = o.Count;
        }
        void Lower(Flag f, bool lost) { _floor.Drop(f); f.Down = true; f.Lost = lost; f.Speaks = false; f.Flare = lost ? 0 : 1; f.End.Set(lost ? "Lost" : "Done", 46); f.BEnd.Colour = lost ? SeaPaint.Coral : SeaPaint.Amber; _haul = 1; Place(); }
        void Letter(Flag f) { f.Name.Set(f.Said, NameSize, SeaFace.Stencil, Mathf.Max(420, _full < 800 ? _full - 120 : 780)); f.Secs = -1; f.Lit = -1; }
        void Place() { bool tight = Tight; float x = _inset + (_full - _inset < 700 ? 48 : tight ? 64 : 92); for (int i = 0; i < _flags.Count; i++) { var f = _flags[i]; if (f.Down) continue; f.Slot = x; x += f.W + (_full < 700 ? 22 : tight ? 30 : 62); } if (_full < 700 && _alarm && x > _full - 110) { float first = 48 + _inset, k = (_full - 110 - first) / (x - first); foreach (var f in _flags) f.Slot = first + (f.Slot - first) * k; x = _full - 110; } _end = x; _need = x + (ShowShells ? _shellCount * Pitch : 0) + (_alarm ? 140 : 0) + 70; }
        float _end;
        protected override void Shown() { foreach (var f in _flags) Letter(f); }

        /// <summary>How many rounds the deck gun has left.</summary>
        public void Shells(int n)
        {
            n = Mathf.Min(n, _shells.Length); for (int i = 0; i < n; i++) if (!_shells[i].In || _shells[i].Fired) _shells[i] = new Shell { In = true, Y = -120, Sway = new Swing { Angle = 0.3f } };
            for (int i = n; i < _shellCount; i++) if (_shells[i].In && !_shells[i].Fired) { var s = _shells[i]; s.Fired = true; s.Fall = -5; s.Spin = 3 + Random.value * 3; _haul = 0.7f; } _shellCount = n; Place();
        }

        /// <summary>The red lantern hangs past the last flag and the shells.</summary>
        float LampAt => Mathf.Min(_span - 70, _end + (ShowShells ? _shellCount * Pitch : 0) + (Tight ? 56 : 70));
        float T(float at) => (at + 24) / (_span + 24);
        protected override bool Step(float dt)
        {
            float was = _in; _in = Sea.Ease(_in, Away ? 0 : 1, Away ? 0.10f : 0.055f, dt); if (_in < 0.002f && Away) { _in = 0; return was > 0; } _peek = Mathf.MoveTowards(_peek, Peek ? 1 : 0, dt * 6); _short = Sea.Ease(_short, Short ? 1 : 0, 0.07f, dt); _haul *= Mathf.Pow(0.92f, dt * 60); _shellGlow = Sea.Ease(_shellGlow, Point ? 1 : 0, 0.1f, dt);
            _span = Right; _rope.Pin(0, new Vector2(-24, 26 - 230 * (1 - _in))); _rope.Pin(_rope.Count - 1, new Vector2(_span, Mathf.Lerp(-30, -6, _short) - 190 * (1 - _in))); _rope.Reach(Mathf.Sqrt((_span + 24) * (_span + 24) + 56 * 56) * 1.05f); for (int i = 0; i < _rope.Count; i++) _rope.Load[i] = 0; float calm = Sea.Calm ? 0.5f : 1, foot = 150; int row = 0; Flag read = null; if (!Peek && _peek <= 0) foreach (var f in _flags) if (!f.Down && Mathf.Max(f.Show, f.Rest) > 0.03f && (read == null || f.Show > read.Show)) read = f;
            for (int i = _flags.Count - 1; i >= 0; i--)
            {
                var f = _flags[i]; if (f.Delay > 0) { f.Delay -= dt; continue; } f.Phase += dt * (3.2f + Sea.Wind * 1.5f) * calm; f.Flare *= Mathf.Pow(0.955f, dt * 60); f.Sway.Step(dt, 7, 2); float old = f.At;
                if (f.Down) { f.Gone += dt; f.Drop = Sea.Smooth(0, 0.34f, f.Gone); f.Fly = Sea.Ease(f.Fly, f.Gone > 0.5f ? 0.1f : 0.75f, 0.14f, dt); if (f.Gone > 0.62f) f.At = Sea.Ease(f.At, -230, 0.10f, dt); if (f.Gone > 1.9f) { _flags.RemoveAt(i); continue; } }
                else { f.At = Sea.Ease(f.At, f.Slot, 0.06f, dt); f.Fly = Sea.Ease(f.Fly, 1, 0.06f, dt); }
                _slide += (f.At - old) * 0.5f; int node = Mathf.Clamp(Mathf.RoundToInt(T(f.At) * (_rope.Count - 1)), 1, _rope.Count - 2); _rope.Load[node] += 0.28f * f.Fly * (f.Optional ? 0.6f : 1);
            }
            for (int i = 0; i < _flags.Count; i++)
            {
                var f = _flags[i]; bool ready = f.Delay <= 0 && !f.Down && f.Fly > 0.5f; f.Show = Sea.Ease(f.Show, ready && (f.Speaks && (read == null || read == f) || Peek) ? 1 : 0, f.Speaks || Peek ? 0.14f : 0.22f, dt); f.Row = Sea.Ease(f.Row, row, 0.25f, dt); if (!f.Down) row++; if (f.Down || f.O == null) continue; var o = f.O;
                int secs = o.SecondsLeft >= 0 ? Mathf.CeilToInt(o.SecondsLeft) : -1; if (secs != f.Secs) { f.Secs = secs; if (secs >= 0) { bool hurry = secs <= 10; f.Time.Set(Clock(secs), hurry ? 74 : 60); f.BTime.Colour = hurry ? SeaPaint.Coral : SeaPaint.Amber; if (hurry) f.Clock = 1; } } f.Clock *= Mathf.Pow(0.93f, dt * 60);
                int n = Ticks(o), lit = o.Target > 0 ? Mathf.Min(o.Count, o.Target) : Mathf.FloorToInt(Mathf.Clamp01(o.Progress01) * n + 0.001f); if (lit != f.Lit || _peek > 0 && f.Tally.Count == 0) { f.Lit = lit; f.Tally.Set(o.Target > 0 ? Ui.Num(Mathf.Min(o.Count, o.Target)) + " of " + Ui.Num(o.Target) : "", 44); } if (secs >= 0) foot = Mathf.Max(foot, 250); else if (n > 0) foot = Mathf.Max(foot, 190);
            }
            var main = Peek || Short ? null : Main(); if (main != null) foreach (var f in _flags) if (f != main && (f.Speaks || f.Show > 0.03f)) { main = null; break; }
            Rests = default; foreach (var f in _flags)
            {
                bool rest = f == main && f.Fly > 0.5f && f.Delay <= 0; f.Rest = Sea.Ease(f.Rest, rest ? 1 : 0, rest ? 0.07f : 0.25f, dt); Vector2 p = _rope.At(T(f.At), out _); float y = Under(f, p); f.Y = f.Y < 0 || Mathf.Max(f.Show, f.Rest) < (y > f.Y ? 0.6f : 0.04f) ? y : Sea.Ease(f.Y, y, 0.18f, dt); if (f.Rest > 0.05f && !f.Down) Rests = new Rect(0, 0, From(f, p) + f.Name.Width * Small + 16, y + f.Name.Height * Small + 10);
            }
            float wide = 0, deep = 0; for (int i = 0; i < _flags.Count; i++) { var f = _flags[i]; if (f.Show < 0.05f) continue; Vector2 p = _rope.At(T(f.At), out _); wide = Mathf.Max(wide, From(f, p) + f.Name.Width); deep = Mathf.Max(deep, Under(f, p) + f.Name.Height); } Reads = deep > 0 ? new Rect(0, 0, wide + 50, deep + 70) : default;
            Foot = foot + 40; for (int i = 0; i < _shells.Length; i++) { var s = _shells[i]; if (!s.In) continue; s.Sway.Step(dt, 5.5f, 1.2f, Mathf.Sin(Sea.T * 1.7f + i) * 0.05f * Sea.Wind * Sea.Motion); if (s.Fired) { s.Fall += dt * 60 * 0.75f; s.Y += s.Fall * dt * 60; s.Rot += s.Spin * dt; if (s.Y > 1500) s.In = false; } else s.Y = Sea.Ease(s.Y, 0, 0.09f, dt); }
            _lampIn = Sea.Ease(_lampIn, _alarm ? 1 : 0, 0.08f, dt); _lamp.Step(dt, 4, 0.9f, Mathf.Sin(Sea.T * 1.3f) * 0.08f * Sea.Motion); if (_lampIn > 0.02f) _rope.Load[Mathf.Clamp(Mathf.RoundToInt(T(LampAt) * (_rope.Count - 1)), 1, _rope.Count - 2)] += 0.35f * _lampIn;
            _rope.Step(dt, Sea.Wind * 0.55f * Sea.Motion + Mathf.Sin(Sea.T * 22) * _haul * 4 * Mathf.Max(0.3f, Sea.Motion)); return true;
        }
        static readonly string[] _clock = new string[1200]; static string Clock(int s) { s = Mathf.Min(s, 1199); return _clock[s] ??= $"{s / 60}:{s % 60:00}"; }
        static int Ticks(Objective o) => o.Target > 1 ? Mathf.Min(o.Target, 12) : o.Progress01 >= 0 ? 8 : 0;

        protected override void Paint(SeaPen pen)
        {
            if (_in < 0.003f) return; Hanging(pen); _rope.Paint(pen, _strand, 13, _slide);
            for (int i = 0; i < _flags.Count; i++)
            {
                var f = _flags[i]; if (f.Delay > 0 || f.Fly < 0.02f) continue; Vector2 p = _rope.At(T(f.At), out var along); float lean = along.y / Mathf.Max(0.2f, along.x) * 0.5f, drop = f.Drop * 44; if (f.Lost) pen.Tint = new Color(0.45f, 0.42f, 0.42f); pen.Expose = 0.06f + f.Flare * 0.7f; pen.Around(p.x, p.y + 4 + drop, f.Sway.Angle * 0.2f); pen.Cloth(f.Cloth, 0, 0, f.W, f.H, f.Phase, f.Fly, Sea.Wind * Sea.Motion, lean); pen.Home(); pen.Reset(); if (f.Flare > 0.03f) pen.Pool(p.x + f.W * 0.5f, p.y + f.H * 0.5f + drop, f.W, f.W * 0.8f, new Color(1, 0.74f, 0.36f), f.Flare * 0.55f, 1, 1.4f);
                if (f.Down) { float a = Mathf.Clamp01(f.Gone * 8) * Mathf.Clamp01((1.5f - f.Gone) * 3); if (a > 0 && f.O != null) { pen.Alpha = a; pen.Text(f.End, Mathf.Max(14, p.x + 6), p.y + f.H + drop + 8, f.BEnd); pen.Alpha = 1; } continue; } Under(pen, f, p);
            }
            for (int i = 0; i < _flags.Count; i++)
            {
                var f = _flags[i]; float seen = Mathf.Max(f.Show, f.Down ? 0 : f.Rest); if (seen < 0.01f) continue; Vector2 p = _rope.At(T(f.At), out _); float k = Sea.Smooth(0, 1, _peek), x0 = From(f, p), y0 = f.Y + (1 - seen) * 10, y1 = 262 + f.Row * 78, x = Mathf.Lerp(x0, 128, k), y = Mathf.Lerp(y0, y1, k);
                // All names at once: each line starts with its own flag, so nobody has to match them up.
                if (k > 0.01f) { pen.Alpha = f.Show * k; float h = f.Optional ? 44 : 52, w = h / f.Cloth.Aspect * 0.86f; pen.Shadow(f.Cloth, 40 + 5, y + 32 + 8, w, 0, 0, 0.5f, 0.5f, 6); pen.Expose = 0.1f; pen.Pic(f.Cloth, 40, y + 32, w, 0, 0, 0.5f); pen.Expose = 0; }
                pen.Alpha = seen; pen.Around(x, y, 0, Mathf.Lerp(Small, 1, Mathf.Max(k, Sea.Smooth(0, 1, f.Show)))); pen.Text(f.Name, 0, 0, f.B); pen.Home(); if (k > 0.5f && f.Tally.Count > 0) pen.Text(f.Tally, x + f.Name.Width + 24, y + 5, f.BTime); pen.Alpha = 1;
            }
        }
        /// <summary>Left edge of the name: under its flag, unless it would run behind what stands to the right of a short rope.</summary>
        float From(Flag f, Vector2 p) => Mathf.Max(40 + _inset, _full < 700 ? Mathf.Min(p.x, _full - 16 - f.Name.Width) : p.x);
        /// <summary>Where the name goes: clear of its own ticks and clock and of any neighbour's it would run across.</summary>
        float Under(Flag f, Vector2 p) { float y = Below(f, p), from = From(f, p), end = from + f.Name.Width + 10; if (_lampIn > 0.2f && LampAt - 52 < end && LampAt + 52 > from) y = Mathf.Max(y, _rope.At(T(LampAt), out _).y + 158); for (int i = 0; i < _flags.Count; i++) { var o = _flags[i]; if (o == f || o.Delay > 0 || o.Down && (o.O == null || o.Gone > 1.45f)) continue; if (o.Down) { if (o.Slot - 10 < end && o.Slot + 110 > from) y = Mathf.Max(y, Mathf.Max(p.y, _rope.At(T(Mathf.Max(0, o.At)), out _).y) + o.H + 108); continue; } if (o.At + o.W < from || o.At > end) continue; y = Mathf.Max(y, Below(o, _rope.At(T(o.At), out _))); } return y; }
        bool Clocked(Flag f) => f.Secs >= 0 && !(Counting && f.Secs <= 10);
        /// <summary>The last seconds are being counted in the middle of the screen, so the clock under the flag steps back.</summary>
        public bool Counting;
        float _still; int _told;
        /// <summary>Nothing has moved on for a while: say the job again, for anyone who looked away.</summary>
        public void Remind(float dt, bool quiet)
        {
            _still += quiet ? dt : 0; if (_still < (_told == 0 ? 22 : 40)) return; _still = 0; _told++; for (int i = _flags.Count - 1; i >= 0; i--) { var f = _flags[i]; if (f.Down || f.Optional || f.O == null) continue; _floor.Ask(HudVoice.Name, f, Hold, () => f.Speaks = true, () => f.Speaks = false, 2); return; }
        }
        float Below(Flag f, Vector2 p) { float y = p.y + f.H + 30; if (Clocked(f)) y += 66; if (f.O != null && Ticks(f.O) > 0) y += 34; return y; }
        /// <summary>What a job shows without words: one brush stroke for each thing to do, lit when it is done, and the clock.</summary>
        void Under(SeaPen pen, Flag f, Vector2 p)
        {
            var o = f.O; if (o == null) return; float y = p.y + f.H + 34, a = Mathf.Clamp01(f.Fly * 3 - 1.6f); int n = Ticks(o); pen.Alpha = a;
            if (n > 0) { float step = Mathf.Min(26, (f.W + 34) / n); for (int i = 0; i < n; i++) { bool lit = o.Target > 12 ? i < Mathf.RoundToInt(12f * f.Lit / o.Target) : i < f.Lit; pen.Dash(i, p.x + 10 + i * step, y, 34, -1.32f, lit ? SeaPaint.Amber : SeaPaint.Cream, (lit ? 1 : 0.62f) * a, lit ? 1.15f : 0.62f); } y += 26; }
            if (Clocked(f)) { pen.Around(p.x + f.Time.Width * 0.5f, y + 30, 0, 1 + f.Clock * 0.22f * Sea.Motion); pen.Text(f.Time, -f.Time.Width * 0.5f, -f.Time.Height * 0.5f, f.BTime); pen.Home(); } pen.Alpha = 1;
        }
        void Hanging(SeaPen pen)
        {
            if (ShowShells) for (int i = 0; i < _shells.Length; i++)
            {
                var s = _shells[i]; if (!s.In) continue; float at = Mathf.Min(_span - 40, _end + 22 + i * Pitch); Vector2 p = _rope.At(T(at), out _); p.y += 6 + s.Y; pen.Around(p.x, p.y, s.Fired ? s.Rot : s.Sway.Angle); if (!s.Fired) pen.Stroke(-1.5f, 9, 3, 22, new Color(0.30f, 0.23f, 0.15f)); pen.Shadow(_shell, 8, 24, 25, 0, 0.5f, 0, 0.6f, 6); pen.Expose = 0.25f + _shellGlow * (0.4f + 0.2f * Mathf.Sin(Sea.T * 5)) * Sea.Lamp; pen.Pic(_shell, 0, 18, 25, 0, 0.5f, 0); pen.Reset(); if (_shellGlow > 0.02f) pen.Pool(0, 56, 62, 78, new Color(1, 0.72f, 0.34f), _shellGlow * 0.6f, 1, 1.5f); pen.Home();
            }
            if (_lampIn > 0.01f) { Vector2 p = _rope.At(T(LampAt), out _); pen.Around(p.x, p.y - 150 * (1 - _lampIn), _lamp.Angle); pen.Shadow(_lantern, 12, 20, 84, 0, 0.5f, 0.02f, 0.6f, 10); pen.Tint = new Color(1, 0.52f, 0.42f); pen.Expose = 0.35f * Sea.Lamp; pen.Pic(_lantern, 0, 0, 84, 0, 0.5f, 0.02f); pen.Reset(); float beat = Sea.Calm ? 0.8f : 0.65f + 0.35f * Mathf.Sin(Sea.T * 5); pen.Pool(0, 98, 165, 160, new Color(1, 0.20f, 0.10f), 0.55f * beat * _lampIn, 1, 1.5f); pen.Home(); }
        }
    }

    /// <summary>Which flag flies for which kind of job, read from the order's own words.</summary>
    public static class HudJobs
    {
        static readonly (string flag, string[] words)[] Kinds =
        {
            (SeaFlags.GoHome, new[] { "hauler home", "get dr", "land below", "leave " }),
            (SeaFlags.Escort, new[] { "escort", "tanker", "convoy", "haulers" }),
            (SeaFlags.Fight, new[] { "old marrow", "foreclosure", "column", "machine", "clear ", "beat ", "win the", "stop ", "fight", "wave" }),
            (SeaFlags.Find, new[] { "winch", "recover", "fetch", "find ", "condenser", "charts" }),
            (SeaFlags.Hold, new[] { "hold", "keep", "cover", "raise ", "build ", "defend" }),
            (SeaFlags.Break, new[] { "break", "cut the", "open ", "bring down", "shoot", "free ", "let the", "take the", "put out" })
        };
        public static string Flag(Objective o)
        {
            string t = (o.Text ?? "").ToLowerInvariant(); if (o.Optional) return t.StartsWith("lose") || t.StartsWith("raise no") || t.StartsWith("finish") || t.StartsWith("keep") || t.StartsWith("leave") ? SeaFlags.Spare : t.StartsWith("bring down") || t.StartsWith("beat") || t.StartsWith("break") ? SeaFlags.Dare : SeaFlags.Optional;
            foreach (var k in Kinds) foreach (var w in k.words) if (t.Contains(w)) return k.flag; return SeaFlags.Reach;
        }
    }
}
