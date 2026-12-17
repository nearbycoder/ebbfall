using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// The aiming mark, four dabs of a brush. It shows both reloads: the gun's as strokes lighting on its left, the second weapon's in amber on its right. Coral while
    /// something hostile is under it, pushed apart when the target is out of reach, with a cross of strokes for a hit and a bigger one for a kill.
    /// </summary>
    public class HudAim : SeaThing
    {
        const int Left = 7, Right = 5; float _show, _wide, _hot, _kick, _done1, _done2, _a1 = 1, _a2 = 1, _hit, _far; bool _kill; int _range; Vector2 _p; readonly SeaText _t = new SeaText(); readonly SeaPen.Brush _b = new SeaPen.Brush { Colour = SeaPaint.Amber }; bool _slow1, _has2; int _said;
        public HudAim() { At(0, 0); }
        public bool On;
        public void Strike() { _show = _hit = _done1 = _done2 = 0; On = false; Touch(); }
        /// <param name="range">0 in reach, 1 too far, 2 too close.</param>
        public void Set(Vector2 at, Unit me, bool foe, int range, bool trying, float dt)
        {
            _p = at; float a = me.PrimaryReady01, b = me.SecondaryReady01; _slow1 = me.Primary != null && me.Primary.Def.Cooldown > 0.6f; _has2 = me.Secondary != null; if (a < _a1 - 0.2f) _kick = 1; if (a >= 1 && _a1 < 1 && _slow1) _done1 = 1; if (b >= 1 && _a2 < 1) _done2 = 1; _a1 = a; _a2 = b; _range = range;
            _hot = Sea.Ease(_hot, foe ? 1 : 0, 0.3f, dt); _wide = Sea.Ease(_wide, range != 0 ? 1 : 0, 0.2f, dt); _far = Sea.Ease(_far, range != 0 && (trying || foe && range == 1 && (!PlayerInput.UsingTouch || TouchInput.Aim.Active)) && Stand() ? 1 : 0, 0.16f, dt); if (range != 0 && range != _said) { _said = range; _t.Set(range == 1 ? "Too far" : "Too close", 46); }
        }
        /// <summary>The words go under the mark, or over or beside it when a face, a name or a control is already there; with no room at all they stay away.</summary>
        bool Stand() { if (_t.Count == 0) return true; if (_far > 0.05f && Free(_spot)) return true; for (int i = 0; i < 4; i++) if (Free(i)) { _spot = i; return true; } return false; }
        bool Free(int i) { var r = new Rect(Beside(i), new Vector2(_t.Width, _t.Height)); return HudView.Inside(r) && HudView.Clear(r); }
        Vector2 Beside(int i) { float w = _t.Width, h = _t.Height; return i switch { 0 => new Vector2(_p.x - w * 0.5f, _p.y + 52), 1 => new Vector2(_p.x - w * 0.5f, _p.y - 58 - h), 2 => new Vector2(_p.x + 84, _p.y - h * 0.5f), _ => new Vector2(_p.x - 84 - w, _p.y - h * 0.5f) }; } int _spot;
        public void Hit(bool kill) { if (_hit > 0.4f && _kill && !kill) return; _hit = 1; _kill = kill; }
        protected override void Shown() => _said = 0;
        protected override bool Step(float dt) { float was = _show; _show = Sea.Ease(_show, On ? 1 : 0, 0.25f, dt); if (_show < 0.004f && !On) { _show = 0; return was > 0; } float h = dt * 60; _kick *= Mathf.Pow(0.82f, h); _done1 *= Mathf.Pow(0.92f, h); _done2 *= Mathf.Pow(0.94f, h); _hit = Mathf.Max(0, _hit - dt * (_kill ? 2.6f : 5)); return true; }
        protected override void Paint(SeaPen pen)
        {
            if (_show < 0.01f) return; float x = _p.x, y = _p.y, gap = 25 + _kick * 9 + _wide * 10, len = 27 - _wide * 5; Color c = Color.Lerp(SeaPaint.Cream, SeaPaint.Coral, _hot); pen.Alpha = _show; pen.Expose = 0.15f;
            for (int i = 0; i < 4; i++) { float r = i * Mathf.PI * 0.5f; pen.Dash(i, x + Mathf.Cos(r) * gap, y + Mathf.Sin(r) * gap, len, r, c, 1, 0.95f); } if (_wide < 0.5f) pen.Dash(1, x, y, 8, 0, c, 1, 2.6f);
            // Reloads: strokes on an arc, so "how long until I can fire" is read without looking away.
            if (_slow1 && (_a1 < 1 || _done1 > 0.03f)) for (int i = 0; i < Left; i++) { float k = (i + 0.5f) / Left, r = Mathf.PI * (1.30f - 0.60f * (1 - k)); bool lit = _a1 * Left >= i + 0.98f || _a1 >= 1; Tick(pen, i, x, y, 54 + _done1 * 8, r, lit ? SeaPaint.Cream : c, lit ? (_a1 >= 1 ? Mathf.Clamp01(_done1 * 2) : 1) : 0.42f, lit ? 1 : 0.6f); }
            if (_has2) for (int i = 0; i < Right; i++) { float k = (i + 0.5f) / Right, r = Mathf.PI * (0.22f - 0.44f * k); bool ready = _a2 >= 1, lit = ready || _a2 * Right >= i + 0.98f; float a = ready ? (i == Right / 2 ? 1 : Mathf.Clamp01(_done2 * 2)) : lit ? 1 : 0.42f; Tick(pen, i, x, y, 54 + _done2 * 10, r, SeaPaint.Amber, a, lit ? 1.1f : 0.6f); }
            if (_hit > 0) { float k = 1 - _hit, r0 = _kill ? 34 + k * 26 : 30 + k * 10, l = _kill ? 34 : 22; for (int i = 0; i < 4; i++) { float r = Mathf.PI * (0.25f + 0.5f * i); pen.Dash(i + 1, x + Mathf.Cos(r) * r0, y + Mathf.Sin(r) * r0, l, r, _kill ? SeaPaint.Coral : SeaPaint.Cream, Mathf.Clamp01(_hit * 2.5f), _kill ? 1.5f : 1); } }
            pen.Expose = 0; if (_far > 0.02f && _t.Count > 0) { pen.Alpha = _far * _show; var at = Beside(_spot); pen.Text(_t, at.x, at.y, _b); } pen.Alpha = 1;
        }
        static void Tick(SeaPen pen, int i, float x, float y, float r, float rad, Color c, float a, float fat) { if (a > 0.02f) pen.Dash(i, x + Mathf.Cos(rad) * r, y + Mathf.Sin(rad) * r, 17, rad, c, a, fat); }
    }

    /// <summary>The edge of the picture: dark water creeping in and cracks in the corners when the hull is nearly gone. It beats, or just stays when flashes are off.</summary>
    public class HudEdge : SeaThing
    {
        readonly SeaPiece _crack = SeaArt.Get("crack2"); float _a, _hit; /// <summary>0 sound hull, 1 about to go.</summary>
        public float Low; public bool Drown; public HudEdge() { At(0, 0); }
        public void Jar(float f) => _hit = Mathf.Min(1, _hit + f);
        protected override bool Step(float dt) { float was = _a + _hit; _a = Sea.Ease(_a, Low, 0.06f, dt); _hit *= Mathf.Pow(0.90f, dt * 60); if (_a < 0.004f && Low <= 0) _a = 0; if (_hit < 0.01f) _hit = 0; return was > 0; }
        protected override void Paint(SeaPen pen)
        {
            if (_a <= 0 && _hit <= 0) return; Vector2 s = HudView.Size; float t = Sea.T, beat = Sea.Calm ? 0.8f : 0.74f + 0.26f * Mathf.Pow(0.5f + 0.5f * Mathf.Sin(t * (3 + 3 * _a)), 2), a = Mathf.Clamp01(_a * beat + _hit * 0.5f * Sea.Jolt); Color c = Drown ? new Color(0.02f, 0.16f, 0.15f) : new Color(0.42f, 0.05f, 0.02f); float rx = s.x * 0.36f, ry = s.y * 0.60f;
            for (int i = 0; i < 4; i++) { float x = (i & 1) == 0 ? -20 : s.x + 20, y = i < 2 ? -20 : s.y + 20; pen.Pool(x, y, rx, ry, c, 0.88f * a, 0, 1.0f); } if (_a <= 0.25f || Drown) return; pen.Alpha = Mathf.Clamp01((_a - 0.25f) * 1.6f) * 0.85f; pen.Pic(_crack, s.x - 70, 60, 620, 0.6f); pen.Pic(_crack, 60, s.y * 0.60f, 460, 2.4f); pen.Alpha = 1;
        }
    }
}
