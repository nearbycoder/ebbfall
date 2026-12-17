using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Full-screen story: a still with a slow camera, and a caption whose words surface out of the water one after another. The sea closes over a picture to
    /// change it. It brings its own water, which is also what the next page rises out of, so a page only has to add it, tick it and pass on Advance and End.
    /// </summary>
    public class UiStoryPlayer : VisualElement
    {
        sealed class Bit { public SeaWord Word; public float X, Y, Wait, P, V, Show; public bool Wet; }
        /// <summary>The player on screen, so that the wave between pages can use its water.</summary>
        internal static UiStoryPlayer Live { get; private set; }
        readonly List<StoryPanel> _panels; readonly Action _done, _skip; readonly VisualElement _words; readonly List<Bit> _bits = new List<Bit>(); int _i = -1; float _t, _hold, _w, _turn; bool _over, _rising;
        public SeaTide Water { get; } public float ExtraHold; /// <summary>How much higher the sea stands with every picture, 0..1 of the screen.</summary>
        public float Flood;
        /// <summary>A picture with somebody standing where the words would go. The words take the free space from left to right, and the sea stands at foot. All in parts of the picture.</summary>
        static readonly Dictionary<string, (float left, float right, float foot)> Places = new Dictionary<string, (float, float, float)> { ["shore"] = (0.408f, 0.655f, 0.80f), ["lyle_office"] = (0, 0.47f, 0.92f), ["ebb_a"] = (0, 0.545f, 0.92f) };
        (float left, float right, float foot) _place; bool _placed;
        // Where the camera starts and ends, in units, and how close it is.
        static readonly (Vector2 from, Vector2 to, float near, float far)[] Moves = { (new Vector2(-46, 10), new Vector2(40, -12), 1.09f, 1.16f), (new Vector2(40, -14), new Vector2(-40, 12), 1.16f, 1.09f), (new Vector2(0, 26), new Vector2(0, -24), 1.08f, 1.18f), (new Vector2(-36, -16), new Vector2(38, 16), 1.18f, 1.10f) };

        /// <summary>done runs under cover of the wave, after the last picture; skipped runs instead when the player leaves early.</summary>
        public UiStoryPlayer(List<StoryPanel> panels, Action done, string skip = "Skip", Action skipped = null)
        {
            _panels = panels; _done = done; _skip = skipped ?? done; focusable = true; style.position = Position.Absolute; style.left = style.top = style.right = style.bottom = 0; Water = new SeaTide { PictureAbove = true, Dusk = 0.62f, Waves = 9, Murk = 2.2f }; Water.Jump(1.16f); Add(Water); Add(_words = Ui.Layer());
            Add(UiScreen.Hints((PlayerAction.Confirm, "Next", Advance), (PlayerAction.Back, skip, End))); RegisterCallback<ClickEvent>(_ => Advance()); RegisterCallback<NavigationSubmitEvent>(e => { Advance(); e.StopPropagation(); }); RegisterCallback<AttachToPanelEvent>(_ => Live = this); RegisterCallback<DetachFromPanelEvent>(_ => { if (Live == this) Live = null; });
            RegisterCallback<GeometryChangedEvent>(e => { if (_i >= 0 && Mathf.Abs(e.newRect.width - _w) > 2) Lay(true); }); Show(0);
        }
        float Rest => UiRoot.I.Size.y * (1 - (_placed ? 0 : Flood * _i)) - 148;
        void Show(int i)
        {
            _i = i; _t = _hold = 0; _rising = false; _turn = 0.12f; var art = Ui.Story(_panels[i].Image); if (art == null) art = Ui.TitleArt; Water.Behind = art; _placed = Places.TryGetValue(_panels[i].Image, out _place); Frame(0); Lay(false);
        }
        void Frame(float k) { var m = Moves[(_i + _panels[0].Image.Length) % Moves.Length]; k = k * k * (3 - 2 * k); Water.Zoom = Mathf.Lerp(m.near, m.far, k); Water.Drift = Vector2.Lerp(m.from, m.to, k); if (_placed) { Water.Drift = Vector2.zero; float slack = Water.Slack * 0.95f; Water.Drift = new Vector2(0, Mathf.Clamp(Rest - Water.PictureY(_place.foot), -slack, slack)); } }

        /// <summary>Break the caption into lines of about the same length and give every word its place.</summary>
        void Lay(bool there)
        {
            _words.Clear(); _bits.Clear(); var size = UiRoot.I.Size; _w = size.x; float px = _w < 1500 ? 60 : 72, from = 116, room = Mathf.Min(1660, _w - 232); if (_placed) { from = Mathf.Max(from, Water.PictureX(_place.left)); room = Water.PictureX(_place.right) - from; px = Mathf.Clamp(room * 0.098f, 48, 72); } var words = Split(_panels[_i].Caption); var made = new SeaWord[words.Length]; for (int i = 0; i < words.Length; i++) made[i] = new SeaWord(words[i], px) { Wet = true };
            float gap = new SeaWord("n n", px).TextWidth - new SeaWord("nn", px).TextWidth, leading = px * 1.13f; int lines = Count(made, gap, room); for (float r = room; r > 300; r -= 24) { if (Count(made, gap, r) > lines) break; room = r; }
            float x = 0, wait = 0.55f; int row = 0; float top = -24 - lines * leading;
            for (int i = 0; i < made.Length; i++)
            {
                float wide = made[i].TextWidth; if (x > 0 && x + wide > room) { x = 0; row++; } var b = new Bit { Word = made[i], X = from + x, Y = top + row * leading, Wait = there ? 0 : wait, P = there ? 0 : 1, Show = there ? 1 : 0, Wet = there }; _bits.Add(b); _words.Add(b.Word); b.Word.usageHints = UsageHints.DynamicTransform; b.Word.At(b.X, 0); b.Word.style.opacity = b.Show;
                x += wide + gap; char end = words[i][words[i].Length - 1]; wait += end == '.' ? 0.42f : end == ',' ? 0.24f : 0.075f;
            }
        }
        /// <summary>Single words, but a name of two words stays in one piece, so it never breaks over two lines.</summary>
        static string[] Split(string caption) { var w = new List<string>(); foreach (var s in caption.Split(' ')) { int n = w.Count - 1; if (n >= 0 && s.Length > 0 && char.IsUpper(s[0]) && char.IsUpper(w[n][0]) && char.IsLetter(w[n][w[n].Length - 1])) w[n] += " " + s; else if (s.Length > 0) w.Add(s); } return w.ToArray(); }
        static int Count(SeaWord[] w, float gap, float room) { int n = 1; float x = 0; foreach (var s in w) { if (x > 0 && x + s.TextWidth > room) { n++; x = 0; } x += s.TextWidth + gap; } return n; }

        bool Said { get { foreach (var b in _bits) if (b.Wait > 0) return false; return true; } }
        /// <summary>Bring up the rest of the caption, or go on to the next picture.</summary>
        public void Advance()
        {
            if (_over || _rising) return; if (!Said) { foreach (var b in _bits) b.Wait = Mathf.Min(b.Wait, 0.01f); return; } if (_i + 1 >= _panels.Count) { Leave(_done); return; }
            _rising = true; Water.Level = 1.16f; Water.Pace = 0.085f; Water.Splash(38); AudioDirector.PlayUi("splash_large", 0.45f);
        }
        public void End() => Leave(_skip);
        void Leave(Action then) { if (_over) return; _over = true; UiRoot.I.Wash(then); }

        bool Under() { float w = UiRoot.I.Size.x; for (int i = 0; i <= 8; i++) if (Water.LineAt(w * i / 8) > -4) return false; return true; }
        public void Tick(float dt)
        {
            if (panel == null) return; _t += dt; Frame(Mathf.Clamp01(_t / 16)); bool leaving = _over || _rising;
            if (leaving) { Water.Murk = Mathf.MoveTowards(Water.Murk, 2.2f, dt * 2.6f); if (_rising && Under()) { Water.Murk = 2.2f; Show(_i + 1); return; } }
            else { if (_turn > 0 && (_turn -= dt) <= 0) { Water.Pace = 0.052f; Water.Splash(24); } if (_turn <= 0) { Water.LevelY = Rest; Water.Murk = Mathf.MoveTowards(Water.Murk, 1, dt * 1.5f); } }
            float line = Rest;
            foreach (var b in _bits)
            {
                if (b.Wait > 0) { if (_turn > 0) continue; b.Wait -= dt; if (b.Wait > 0) continue; b.V = 0; b.P = 1; }
                // Each word comes up like something let go at the bottom: fast, a little too far, and then it floats.
                for (float s = dt; s > 0; s -= 0.0167f) { float q = Mathf.Min(s, 0.0167f); b.V += (-b.P * 92 - b.V * 10.5f) * q; b.P += b.V * q; } if (b.Show < 1) { b.Show = Mathf.Min(1, b.Show + dt * 5); b.Word.style.opacity = b.Show; }
                if (!b.Wet && b.P < 0.35f) { b.Wet = true; Water.Splash(5, b.X + b.Word.TextWidth * 0.5f); } float swell = leaving ? 0 : (Water.LineAt(b.X + b.Word.TextWidth * 0.5f) - Water.LevelY) * 0.45f; b.Word.style.translate = new Translate(0, line + b.Y + b.P * (-b.Y + 30) + Mathf.Clamp(swell, -16, 16));
            }
            // Long enough to read it and then look at the picture.
            if (!leaving && Said) { _hold += dt; if (_hold > 2.8f + ExtraHold + _panels[_i].Caption.Length * 0.036f) Advance(); }
        }
    }
}
