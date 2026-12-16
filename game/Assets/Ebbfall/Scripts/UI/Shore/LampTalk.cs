using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// A talk seen from outside the ship: everyone in it has a porthole, and whoever speaks has the lamp. Their words are painted underneath. Add it over a
    /// SeaTide, give it focus, and it runs itself; Advance and End are for the page. done is called once, when the last line has been read or skipped.
    /// </summary>
    public class LampTalk : SeaItem
    {
        sealed class Seat { public string Id; public Porthole Glass; public float X, Lamp, Seen; }
        /// <summary>Lamp light on the plates, and the dark in the glass of whoever is listening.</summary>
        sealed class Light : SeaThing
        {
            public LampTalk Of; public bool Above; public Light() { At(0, 0); } protected override bool Step(float dt) => true;
            protected override void Paint(SeaPen pen)
            {
                foreach (var s in Of._seats)
                {
                    float r = Of._r * Of.Size(s); if (Above) { pen.Alpha = s.Seen; pen.Disc(s.X, Of._y, r * 0.745f, new Color(0.02f, 0.022f, 0.02f), (1 - s.Lamp) * 0.66f); pen.Alpha = 1; }
                    else if (s.Lamp > 0.01f) pen.Pool(s.X, Of._y + r * 0.2f, r * 3.1f, r * 2.5f, new Color(1, 0.58f, 0.25f), s.Lamp * s.Seen * 0.36f * Sea.Lamp, 1, 1.5f);
                }
            }
        }
        readonly List<DialogueLine> _lines; readonly Action _done; readonly List<Seat> _seats = new List<Seat>(); readonly float _r, _y; readonly SeaWord _who, _role, _say; readonly VisualElement _words = Ui.Layer(); int _i = -1; float _wait, _in, _out = -1; Seat _now;
        public bool Over => _out >= 0;
        float Size(Seat s) => Mathf.Lerp(0.82f, 1.06f, s.Lamp);

        /// <summary>y: middle of the portholes. radius: of the one that speaks.</summary>
        public LampTalk(List<DialogueLine> lines, Vector2 page, float y, float radius, Action done) : base(null)
        {
            _lines = lines; _done = done; Act = Advance; ClickSound = null; _r = radius; _y = y; style.position = Position.Absolute; style.left = style.top = style.right = style.bottom = 0; Add(new Light { Of = this });
            foreach (var l in lines) { if (_seats.Exists(s => s.Id == l.Speaker) || _seats.Count == 4) continue; _seats.Add(new Seat { Id = l.Speaker }); } int n = _seats.Count; float gap = Mathf.Min(radius * 2.5f, page.x * 0.30f);
            for (int i = 0; i < n; i++) { var s = _seats[i]; s.X = page.x * 0.5f + (i - (n - 1) * 0.5f) * gap; s.Glass = new Porthole(radius) { Portrait = Ui.Portrait(s.Id, radius * 1.5f), Charge = -1 }; s.Glass.At(s.X - radius, y - radius); s.Glass.usageHints = UsageHints.DynamicTransform; Add(s.Glass); }
            Add(new Light { Of = this, Above = true }); Add(_words); float size = Mathf.Clamp(page.y * 0.058f, 54, 64), wide = Mathf.Min(1480, page.x - 240), x = (page.x - wide) * 0.5f; _who = new SeaWord("", size * 1.42f, SeaPaint.Amber); _role = new SeaWord("", size * 0.74f, null, SeaFace.Plain); _say = new SeaWord("", size, null, SeaFace.Plain) { Wrap = wide, Leading = 1.14f }; _who.At(x, y + radius * 1.16f); _say.At(x, y + radius * 1.16f + size * 1.75f); _words.Add(_who); _words.Add(_role); _words.Add(_say);
        }
        void Next()
        {
            if (_i + 1 >= _lines.Count) { End(); return; } _i++; var l = _lines[_i]; var c = CharacterCatalog.Get(l.Speaker); var s = _seats.Find(q => q.Id == l.Speaker) ?? _seats[0]; if (s != _now) { _now = s; _in = 0; _who.Text = c.Name; _role.Text = c.Role; _role.At(_who.style.left.value.value + _who.TextWidth + 26, _who.style.top.value.value + _who.TextHeight * 0.5f - _role.TextHeight * 0.36f); if (_i > 0) AudioDirector.PlayUi("radio_on", 0.35f); }
            _say.Type(l.Text, 42); _wait = 0; AudioDirector.Voice(l.Speaker, l.Text, Mathf.Min(l.Seconds, l.Text.Length / 42f));
        }
        /// <summary>Write the line out, or go on to the next one.</summary>
        public void Advance() { if (Over) return; if (_i >= 0 && !_say.Done) { _say.Finish(); return; } AudioDirector.PlayUi("ui_tick"); Next(); }
        /// <summary>Leave: the lamps go out and the words sink.</summary>
        public void End() { if (Over) return; _out = 0; focusable = false; pickingMode = PickingMode.Ignore; _done?.Invoke(); }
        public void Tick(float dt)
        {
            if (_i < 0 && _out < 0) { _wait += dt; if (_wait > 0.55f) Next(); } bool talks = _i >= 0 && !_say.Done && !Over; int k = 0; _in = Mathf.Min(1, _in + dt * 4.5f); _who.style.opacity = _role.style.opacity = _in; Ui.Move(_who, -30 * (1 - _in) * (1 - _in), 0);
            if (Over) { _out += dt * 2.4f; _words.style.opacity = Mathf.Clamp01(1 - _out * 1.6f); Ui.Move(_words, 0, 60 * _out * _out); if (_out >= 1.5f) { RemoveFromHierarchy(); return; } }
            foreach (var s in _seats)
            {
                s.Seen = Over ? Mathf.Clamp01(1.3f - _out) : Mathf.Min(1, s.Seen + dt * 2.2f); s.Lamp = Sea.Ease(s.Lamp, s == _now && !Over ? 1 : 0, 0.11f, dt); s.Glass.Talk = s == _now && talks ? 1 : 0; float z = Size(s), e = 1 - s.Seen; s.Glass.style.scale = new Scale(new Vector3(z, z, 1)); s.Glass.style.opacity = s.Seen; Ui.Move(s.Glass, 0, (Over ? 1 : -1) * e * e * 70); k++;
            }
            if (!Over && _i >= 0 && _say.Done) { _wait += dt; if (_wait > 2.6f + _lines[_i].Text.Length * 0.030f) Next(); }
        }
    }
}
