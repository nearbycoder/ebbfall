using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Stencil: the crew's painted words. Plain: longer lines and notes. Form: the Authority's typewriter and small figures.</summary>
    public enum SeaFace { Stencil, Plain, Form }

    public sealed class SeaGlyph { public float Adv, Ox, Oy, W, H, U0, V0, U1, V1; }

    /// <summary>One face of the lettering sheet.</summary>
    public sealed class SeaFont
    {
        public string Name; public float Px, PadEm, Cap, XHeight; public bool Huge; readonly SeaGlyph[] _g = new SeaGlyph[0x2100]; readonly System.Collections.Generic.Dictionary<int, float> _kern = new System.Collections.Generic.Dictionary<int, float>(); SeaGlyph _none;
        public SeaGlyph Get(char c) => (c < _g.Length ? _g[c] : null) ?? _none; public bool Has(char c) => c < _g.Length && _g[c] != null;
        /// <summary>The face whose wide halo is used for the stain: the fine drawing for huge words has none of its own.</summary>
        public SeaFont Soft { get; private set; }
        public float Kern(char a, char b) => _kern.TryGetValue(a << 16 | b, out var k) ? k : 0;

        [Serializable] class G { public int c; public float adv, x, y, w, h, ox, oy; }
        [Serializable] class F { public string name; public float px, pad, tight, ascent, descent, cap, x; public G[] glyphs; public int[] kerns; }
        [Serializable] class File { public int width, height; public F[] faces; }
        static SeaFont[] _all; public static float Width { get; private set; } = 2048;
        static SeaFont Named(string n) { if (_all == null) Load(); foreach (var f in _all) if (f.Name == n) return f; return _all[0]; }
        /// <summary>Very large words come from a finer drawing of the stencil, so they stay sharp at 4K.</summary>
        public static SeaFont For(SeaFace face, float size, string text)
        {
            if (face != SeaFace.Stencil) return Named(face == SeaFace.Plain ? "plain" : "form"); if (size * Sea.PixelsPerUnit < 150) return Named("stencil"); var h = Named("huge"); foreach (char c in text) if (!h.Has(c)) return Named("stencil"); return h;
        }
        static void Load()
        {
            var t = Resources.Load<TextAsset>("UI/Sea/letters"); var file = JsonUtility.FromJson<File>(t.text); Width = file.width; _all = new SeaFont[file.faces.Length];
            for (int i = 0; i < _all.Length; i++)
            {
                var s = file.faces[i]; var f = new SeaFont { Name = s.name, Px = s.px, PadEm = s.pad / s.px, Cap = s.cap, XHeight = s.x, Huge = s.name == "huge" }; foreach (var g in s.glyphs) f._g[g.c] = new SeaGlyph { Adv = g.adv, Ox = g.ox, Oy = g.oy, W = g.w, H = g.h, U0 = g.x / file.width, U1 = (g.x + g.w) / file.width, V0 = 1 - g.y / file.height, V1 = 1 - (g.y + g.h) / file.height };
                for (int k = 0; k + 2 < s.kerns.Length; k += 3) f._kern[s.kerns[k] << 16 | s.kerns[k + 1]] = s.kerns[k + 2] / 10000f; f._none = f.Get('?') ?? new SeaGlyph(); f.Soft = f; _all[i] = f;
            }
            Named("huge").Soft = Named("stencil");
        }
    }

    /// <summary>A laid-out piece of text: where every letter goes. Laying out again reuses the arrays. Line breaks with '\n' and by width.</summary>
    public sealed class SeaText
    {
        public SeaGlyph[] Glyphs = new SeaGlyph[24], Halo = new SeaGlyph[24]; public float[] X = new float[24], Y = new float[24]; public int Count { get; private set; } public int Lines { get; private set; }
        public SeaFont Font { get; private set; } public float Size { get; private set; } public float Width { get; private set; } public float Height { get; private set; } public float LineHeight { get; private set; } public string Text { get; private set; } = "";
        internal static float SheetWidth => SeaFont.Width; int[] _ends = new int[8]; float[] _wide = new float[8];

        /// <summary>align 0 left, 0.5 centre, 1 right. wrap 0 means one line. leading is a multiple of the size. track adds space between letters, in em.</summary>
        public SeaText Set(string text, float size, SeaFace face = SeaFace.Stencil, float wrap = 0, float align = 0, float leading = 0, float track = 0)
        {
            text ??= ""; Text = text; Size = size; var f = Font = SeaFont.For(face, size, text); if (leading <= 0) leading = face == SeaFace.Stencil ? 1.08f : 1.22f; LineHeight = leading * size; int n = text.Length; if (n > X.Length) { int m = Mathf.NextPowerOfTwo(n); Glyphs = new SeaGlyph[m]; Halo = new SeaGlyph[m]; X = new float[m]; Y = new float[m]; }
            if (face == SeaFace.Plain && track == 0) track = 0.012f; float x = 0, best = 0, atSpace = 0; int c = 0, line = 0, start = 0, space = -1; float baseline = (leading + f.Cap) * 0.5f * size; Lines = 1;
            for (int i = 0; i < n; i++)
            {
                char ch = text[i]; if (ch == '\r') continue; if (ch == '\n') { End(line++, c, x); start = c; space = -1; x = 0; continue; }
                var g = f.Get(ch); if (c > start) x += f.Kern(text[i - 1], ch) * size; if (ch == ' ') { space = c; atSpace = x; }
                Glyphs[c] = g; Halo[c] = f.Soft == f ? g : f.Soft.Get(ch); X[c] = x; Y[c] = line * LineHeight + baseline; c++; float adv = (g.Adv + track) * size;
                if (wrap > 0 && x + adv > wrap && space > start && ch != ' ') { End(line++, space + 1, atSpace); float shift = X[space + 1 < c ? space + 1 : c - 1]; for (int k = space + 1; k < c; k++) { X[k] -= shift; Y[k] = line * LineHeight + baseline; } x -= shift; start = space + 1; space = -1; }
                x += adv;
            }
            End(line++, c, x); Lines = line; Count = c; for (int k = 0; k < line; k++) best = Mathf.Max(best, _wide[k]); Width = best; Height = line * LineHeight; float room = wrap > 0 ? wrap : best;
            if (align > 0) for (int k = 0, i = 0; k < line; k++) { float dx = (room - _wide[k]) * align; for (; i < _ends[k]; i++) X[i] += dx; } if (align > 0) Width = room; return this;
        }
        void End(int line, int count, float width) { if (line >= _ends.Length) { Array.Resize(ref _ends, line * 2); Array.Resize(ref _wide, line * 2); } _ends[line] = count; _wide[line] = width; }
    }

    /// <summary>
    /// A painted word or paragraph: bright flaked stencil letters over a soft dark stain. Use it like a Label. It sizes itself; give it Wrap for a paragraph.
    /// Letters are drawn from distance fields, so any size is sharp at any resolution.
    /// </summary>
    public class SeaWord : SeaThing
    {
        readonly SeaText _t = new SeaText(); public readonly SeaPen.Brush Brush = new SeaPen.Brush(); string _text; float _size, _wrap, _align, _leading, _lit, _shown = 1e6f, _cps, _ppu, _track; SeaFace _face; bool _litWant;
        public SeaWord(string text = "", float size = 44, Color? colour = null, SeaFace face = SeaFace.Stencil) { _text = text ?? ""; _size = size; _face = face; Brush.Colour = colour ?? SeaPaint.Cream; if (face != SeaFace.Stencil) Brush.Wear = 0.35f; Layout(); }

        public string Text { get => _text; set { value ??= ""; if (_text == value) return; _text = value; Layout(); } }
        public float Size { get => _size; set { if (_size == value) return; _size = value; Layout(); } }
        /// <summary>Break lines at this width. 0 keeps one line.</summary>
        public float Wrap { get => _wrap; set { if (_wrap == value) return; _wrap = value; Layout(); } }
        /// <summary>0 left, 0.5 centre, 1 right.</summary>
        public float Align { get => _align; set { if (_align == value) return; _align = value; Layout(); } }
        public float Leading { get => _leading; set { if (_leading == value) return; _leading = value; Layout(); } }
        /// <summary>Extra space between letters, in em.</summary>
        public float Track { get => _track; set { if (_track == value) return; _track = value; Layout(); } }
        public Color Colour { get => Brush.Colour; set { if (Brush.Colour == value) return; Brush.Colour = value; Touch(); } }
        /// <summary>Glow like lamp light. Eases in and out. This is how the chosen thing looks.</summary>
        public bool Lit { get => _litWant; set { if (_litWant == value) return; _litWant = value; Touch(); } }
        /// <summary>Wetted by the screen's waterline: green and glowing below it. Off by default.</summary>
        public bool Wet { get => Brush.Tide > 0.5f; set { Brush.Tide = value ? 1 : 0; Touch(); } }
        public float Stain { get => Brush.Stain; set { Brush.Stain = value; Touch(); } }
        public float Wear { get => Brush.Wear; set { Brush.Wear = value; Touch(); } }
        /// <summary>For ink on paper: no stain, light wear, dark colour.</summary>
        public SeaWord Printed(Color? colour = null) { Brush.Stain = 0; Brush.Wear = 0.55f; Brush.Print = true; Brush.Colour = colour ?? SeaPaint.Print; Touch(); return this; }
        public float TextWidth => _t.Width; public float TextHeight => _t.Height; public int Lines => _t.Lines; public int Length => _t.Count;

        /// <summary>Room to leave under a big word before the next line, so that the tail of a g or a y does not run into it.</summary>
        public float Tail => _text.IndexOfAny(Tails) >= 0 ? _size * 0.13f : 0; static readonly char[] Tails = { 'g', 'j', 'p', 'q', 'y', 'Q' };

        /// <summary>Bring the lines of a wrapped text to about the same length, without adding one, so no word is left alone on the last.</summary>
        public SeaWord Even() { int n = Lines; if (_wrap <= 0 || n < 2) return this; float good = _wrap, least = _wrap * 0.5f; for (float r = _wrap - 14; r > least; r -= 14) { Wrap = r; if (Lines > n) break; good = r; } Wrap = good; return this; }
        /// <summary>Write the text letter by letter.</summary>
        public void Type(string text, float perSecond = 46) { _text = text ?? ""; Layout(); _shown = 0; _cps = perSecond; Touch(); }
        public void Finish() { if (Done) return; _shown = 1e6f; Touch(); }
        public bool Done => _shown >= _t.Count + 1;
        /// <summary>Letters that have appeared so far, for typing sounds and talking faces.</summary>
        public int Written => Mathf.Min(_t.Count, (int)_shown);

        void Layout() { _ppu = Sea.PixelsPerUnit; _t.Set(_text, _size, _face, _wrap, _align, _leading, _track); Fix(Mathf.Ceil(_t.Width), _t.Height); Touch(); }
        protected override void Shown() => Layout();
        protected override bool Step(float dt)
        {
            bool go = false; if (_ppu != Sea.PixelsPerUnit) Layout(); float want = _litWant ? 1 : 0; if (_lit != want) { _lit = Mathf.Abs(_lit - want) < 0.01f ? want : Sea.Ease(_lit, want, 0.16f, dt); Brush.Lit = _lit; go = true; }
            if (!Done) { _shown += dt * _cps; if (_shown >= _t.Count + 1) _shown = 1e6f; go = true; } return go;
        }
        protected override void Paint(SeaPen pen) => pen.Text(_t, 0, 0, Brush, _shown);
    }
}
