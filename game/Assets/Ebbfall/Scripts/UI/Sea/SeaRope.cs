using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Simulated rope (Verlet points at a fixed 60 steps a second). Plain object: step it from your SeaThing and draw it with Paint.
    /// Pin or free any point; give points extra weight to make the rope sag under a load.
    /// </summary>
    public sealed class SeaRope
    {
        public readonly Vector2[] P; public readonly float[] Load; readonly Vector2[] _was, _pin; readonly bool[] _pinned; readonly Vector2[] _fine; float _left; readonly float _link0; float _link;
        public int Count => P.Length;
        /// <summary>slack 1 is taut, 1.06 hangs a little.</summary>
        public SeaRope(Vector2 a, Vector2 b, int points, float slack = 1.04f)
        {
            P = new Vector2[points]; _was = new Vector2[points]; _pin = new Vector2[points]; _pinned = new bool[points]; Load = new float[points]; _fine = new Vector2[(points - 1) * 3 + 1]; _link0 = _link = (b - a).magnitude * slack / (points - 1);
            for (int i = 0; i < points; i++) { float t = i / (points - 1f); P[i] = _was[i] = Vector2.Lerp(a, b, t) + new Vector2(0, Mathf.Sin(t * Mathf.PI) * 30); } Pin(0, a); Pin(points - 1, b);
        }
        public void Pin(int i, Vector2 at) { _pin[i] = at; _pinned[i] = true; }
        public void Free(int i) => _pinned[i] = false;
        /// <summary>Pay out (over 1) or haul in (under 1).</summary>
        public void Length(float times) => _link = _link0 * times;
        /// <summary>Set the total length in units, for ropes whose ends move apart.</summary>
        public void Reach(float units) => _link = units / (P.Length - 1);
        public void Pluck(int i, Vector2 push) => _was[i] -= push;

        public void Step(float dt, float wind, float gravity = 1)
        {
            _left = Mathf.Min(_left + dt, 0.05f); int n = P.Length;
            while (_left >= 1 / 60f)
            {
                _left -= 1 / 60f; for (int i = 0; i < n; i++) { Vector2 v = (P[i] - _was[i]) * 0.985f; _was[i] = P[i]; P[i].x += v.x + wind * 0.042f; P[i].y += v.y + (0.336f + Load[i]) * gravity; }
                for (int k = 0; k < 14; k++)
                {
                    for (int i = 0; i < n - 1; i++) { Vector2 d = P[i + 1] - P[i]; float l = d.magnitude; if (l < 1e-3f) continue; float m = (l - _link) / l * 0.5f; P[i] += d * m; P[i + 1] -= d * m; }
                    for (int i = 0; i < n; i++) if (_pinned[i]) P[i] = _pin[i];
                }
            }
        }
        /// <summary>A place along the rope, 0..1, and the direction it runs there.</summary>
        public Vector2 At(float t, out Vector2 along) { float f = Mathf.Clamp01(t) * (P.Length - 1); int i = Mathf.Min((int)f, P.Length - 2); along = (P[i + 1] - P[i]).normalized; return Vector2.Lerp(P[i], P[i + 1], f - i); }
        /// <summary>Points smoothed for drawing; returns how many.</summary>
        public int Smooth(out Vector2[] pts)
        {
            int n = P.Length, o = 0; for (int i = 0; i < n - 1; i++) { Vector2 a = P[Mathf.Max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Mathf.Min(n - 1, i + 2)]; for (int j = 0; j < 3; j++) { float t = j / 3f; _fine[o++] = 0.5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t); } } _fine[o++] = P[n - 1]; pts = _fine; return o;
        }
        public void Paint(SeaPen pen, SeaPiece strand, float width, float slide = 0) { int n = Smooth(out var pts); pen.Rope(strand, pts, n, width, slide); }
    }

    /// <summary>Water standing in a glass: level, tilt and bow, each a heavy spring. Kick it when the glass is hit.</summary>
    public struct Slosh
    {
        public float Tilt, Bow, Lift; float _vt, _vb, _vl, _phase; public float Phase => _phase;
        public Slosh(float phase) { this = default; _phase = phase; }
        public void Kick(float f) { f *= Mathf.Lerp(0.4f, 1, Sea.Jolt); _vt += f * (Random.value < 0.5f ? -1 : 1) * (1.6f + Random.value * 0.9f); _vb += f * (Random.value - 0.4f) * 2.4f; _vl -= f * 0.5f; }
        /// <summary>Glass tipped or dragged sideways: the water lags behind.</summary>
        public void Lean(float f) => _vt += f;
        public void Step(float dt)
        {
            for (; dt > 0; dt -= 0.0167f) { float h = Mathf.Min(dt, 0.0167f); _vt += (-Tilt * 34 - _vt * 1.15f) * h; Tilt += _vt * h; _vb += (-Bow * 92 - _vb * 1.9f) * h; Bow += _vb * h; _vl += (-Lift * 60 - _vl * 2.6f) * h; Lift += _vl * h; } Tilt = Mathf.Clamp(Tilt, -0.7f, 0.7f); Bow = Mathf.Clamp(Bow, -0.22f, 0.22f);
        }
        /// <summary>full: 1 no water, 0 drowned.</summary>
        public void Paint(SeaPen pen, float x, float y, float r, float full) { if (full > 0.985f) return; pen.Water(x, y, r, Mathf.Lerp(-0.86f, 1.02f, full) + Lift * 0.6f + Mathf.Sin(Sea.T * 1.3f + _phase) * 0.012f * Sea.Motion, Tilt + Mathf.Sin(Sea.T * 0.9f + _phase) * 0.02f * Sea.Motion, Bow, _phase); }
    }

    /// <summary>A rope strung between two points of a screen. Place it at 0,0 and give the ends in the parent's units.</summary>
    public class RopeLine : SeaThing
    {
        public readonly SeaRope Rope; readonly SeaPiece _strand; public float Width; public float WindShare = 1; /// <summary>Show a bound, frayed end at the start or the finish, when nothing covers it.</summary>
        public bool StartEnd, FinishEnd;
        public RopeLine(Vector2 a, Vector2 b, float width = 12, float slack = 1.05f, bool hawser = false, int points = 14) { Rope = new SeaRope(a, b, points, slack); _strand = SeaArt.Get(hawser ? "hawser" : "rope"); Width = width; At(0, 0); }
        protected override bool Step(float dt) { Rope.Step(dt, Sea.Wind * WindShare); return true; }
        protected override void Paint(SeaPen pen) { Rope.Paint(pen, _strand, Width); int n = Rope.Count - 1; if (StartEnd) pen.RopeEnd(Rope.P[0], Rope.P[0] - Rope.P[1], Width); if (FinishEnd) pen.RopeEnd(Rope.P[n], Rope.P[n] - Rope.P[n - 1], Width); }
    }

    /// <summary>
    /// Jobs as signal flags on a rope. Hoist runs a flag out along the halyard, its name is painted beneath for a moment, Lower hauls it back in.
    /// Only one name shows at a time; the rest wait their turn. Put it at the top left of the screen.
    /// </summary>
    public class Halyard : SeaThing
    {
        public sealed class Flag
        {
            public string Key, Name, Tally; internal SeaPiece Cloth; internal float W, H, At, Slot, Fly, Show, Hold, Delay, Phase, Al, Row; internal bool Down, Optional, Failed; internal readonly SeaText T1 = new SeaText(), T2 = new SeaText(); internal readonly SeaPen.Brush B1 = new SeaPen.Brush(), B2 = new SeaPen.Brush { Colour = SeaPaint.Amber };
        }
        readonly System.Collections.Generic.List<Flag> _flags = new System.Collections.Generic.List<Flag>(); readonly SeaRope _rope; readonly SeaPiece _strand = SeaArt.Get("rope"); readonly float _span; float _haul, _slide, _all; const float NameSize = 50, TallySize = 40;
        /// <summary>Show every name at once, for as long as the player holds the button.</summary>
        public bool ShowNames;
        /// <summary>Seconds a name stays after its flag has arrived.</summary>
        public float NameTime = 2.8f;
        public int Count => _flags.Count;

        public Halyard(float span = 880) { _span = span; _rope = new SeaRope(new Vector2(-24, 26), new Vector2(span, -24), 22, 1.05f); Fix(span, 260); At(0, 0); }

        /// <summary>Run a flag up. flag: one of SeaFlags, text: at most about 28 letters.</summary>
        public Flag Hoist(string key, string flag, string text, string tally = null, bool optional = false, float delay = 0)
        {
            var f = Find(key); if (f == null) { f = new Flag { Key = key, At = -150, Phase = _flags.Count * 1.7f, Optional = optional, Delay = delay }; _flags.Add(f); } f.Cloth = SeaArt.Get(flag); f.H = optional ? 66 : 92; f.W = f.H / f.Cloth.Aspect; f.Down = f.Failed = false; Name(f, text, tally); f.Hold = NameTime; Place(); return f;
        }
        /// <summary>Change the words or the count of a job. The name comes back for a moment.</summary>
        public void Say(string key, string text, string tally = null) { var f = Find(key); if (f == null || f.Name == text && f.Tally == tally) return; Name(f, text, tally); f.Hold = Mathf.Max(f.Hold, NameTime * 0.8f); }
        /// <summary>Haul a flag down: the job is done, or lost.</summary>
        public void Lower(string key, bool failed = false) { var f = Find(key); if (f == null || f.Down) return; f.Down = true; f.Failed = failed; f.Hold = 0; _haul = 1; Place(); }
        public void Strike() { _flags.Clear(); Touch(); }
        public Flag Find(string key) { for (int i = 0; i < _flags.Count; i++) if (_flags[i].Key == key) return _flags[i]; return null; }

        void Name(Flag f, string text, string tally) { f.Name = text; f.Tally = tally; f.T1.Set(text, NameSize); f.T2.Set(tally, TallySize); }
        void Place() { float x = 96; for (int i = 0; i < _flags.Count; i++) { var f = _flags[i]; if (f.Down) continue; f.Slot = x; x += f.W + 84; } }
        protected override void Shown() { for (int i = 0; i < _flags.Count; i++) { var f = _flags[i]; f.T1.Set(f.Name, NameSize); f.T2.Set(f.Tally, TallySize); } }

        protected override bool Step(float dt)
        {
            for (int i = 0; i < _rope.Count; i++) _rope.Load[i] = 0; bool busy = false; _all = Mathf.MoveTowards(_all, ShowNames ? 1 : 0, dt * 5); int row = 0;
            for (int i = _flags.Count - 1; i >= 0; i--)
            {
                var f = _flags[i]; if (f.Delay > 0) { f.Delay -= dt; continue; } float want = f.Down ? -190 : f.Slot, was = f.At; f.At = Sea.Ease(f.At, want, f.Down ? 0.085f : 0.055f, dt); _slide += (f.At - was) * 0.5f; f.Fly = Sea.Ease(f.Fly, f.Down ? 0.15f : 1, f.Down ? 0.12f : 0.06f, dt); f.Phase += dt * (3.2f + Sea.Wind * 1.5f) * (Sea.Calm ? 0.5f : 1);
                if (f.Down && f.At < -170) { _flags.RemoveAt(i); continue; } int node = Mathf.Clamp(Mathf.RoundToInt((f.At + 24) / (_span + 24) * (_rope.Count - 1)), 1, _rope.Count - 2); _rope.Load[node] += 0.30f * f.Fly * (f.Optional ? 0.6f : 1);
            }
            for (int i = 0; i < _flags.Count; i++) { var f = _flags[i]; bool ready = f.Delay <= 0 && !f.Down && f.Fly > 0.6f, mine = ready && f.Hold > 0 && !busy; if (mine) { busy = true; f.Hold -= dt; } f.Show = Sea.Ease(f.Show, mine || ShowNames && ready ? 1 : 0, 0.13f, dt); f.Row = Sea.Ease(f.Row, ShowNames ? row : 0, 0.2f, dt); if (ready) row++; }
            _haul *= Mathf.Pow(0.93f, dt * 60); _rope.Step(dt, Sea.Wind * 0.55f * Sea.Motion + Mathf.Sin(Sea.T * 22) * _haul * 4); return true;
        }
        protected override void Paint(SeaPen pen)
        {
            _rope.Paint(pen, _strand, 13, _slide);
            for (int i = 0; i < _flags.Count; i++) { var f = _flags[i]; if (f.Delay > 0 || f.Fly < 0.02f) continue; Vector2 p = _rope.At((f.At + 24) / (_span + 24), out var along); if (f.Failed) { pen.Tint = new Color(0.45f, 0.42f, 0.42f); } pen.Cloth(f.Cloth, p.x, p.y + 4, f.W, f.H, f.Phase, f.Fly, Sea.Wind * Sea.Motion, along.y / Mathf.Max(0.2f, along.x) * 0.5f); pen.Reset(); }
            for (int i = 0; i < _flags.Count; i++)
            {
                var f = _flags[i]; if (f.Show < 0.01f) continue; Vector2 p = _rope.At((f.At + 24) / (_span + 24), out _); float x = Mathf.Max(40, p.x), y = p.y + (f.Optional ? 92 : f.H) + 34 + f.Row * 66 + (1 - f.Show) * 10; if (_all > 0.01f) x = Mathf.Lerp(x, 60 + 0 * i, _all); pen.Alpha = f.Show; pen.Text(f.T1, x, y, f.B1);
                if (!string.IsNullOrEmpty(f.Tally)) { if (_all > 0.5f) pen.Text(f.T2, x + f.T1.Width + 26, y + 6, f.B2); else pen.Text(f.T2, x, y + NameSize * 1.02f, f.B2); } pen.Alpha = 1;
            }
        }
    }

    /// <summary>Which flag means what. Names of the pieces in the atlas.</summary>
    public static class SeaFlags
    {
        public const string Break = "flag_toll", Escort = "flag_tank", GoHome = "flag_home", Hold = "flag_hold", Find = "flag_find", Fight = "flag_kill", Reach = "flag_move", Optional = "flag_light", Spare = "flag_spare", Dare = "flag_dare";
        static readonly (string flag, string[] words)[] Guess =
        {
            (GoHome, new[] { "home", "leave", "get out", "withdraw", "back to", "evacuat", "ashore" }), (Hold, new[] { "hold", "defend", "survive", "keep the", "protect", "guard" }), (Escort, new[] { "tanker", "hauler", "escort", "convoy", "bring", "tow", "follow" }),
            (Find, new[] { "find", "search", "collect", "recover", "salvage", "pick up", "strip", "cut" }), (Break, new[] { "break", "destroy", "sink", "gate", "mast", "station", "put out", "toll" }), (Fight, new[] { "stop", "defeat", "kill", "beat", "marrow", "stroud", "landship" })
        };
        /// <summary>A fitting flag for a job, read from its words. Set your own when you know better.</summary>
        public static string For(Objective o)
        {
            string t = (o.Text ?? "").ToLowerInvariant(); if (o.Optional) return t.Contains("spare") || t.Contains("leave") || t.Contains("no ") ? Spare : (o.Id ?? t).Length % 2 == 0 ? Optional : Dare; foreach (var g in Guess) foreach (var w in g.words) if (t.Contains(w)) return g.flag; return Reach;
        }
    }
}
