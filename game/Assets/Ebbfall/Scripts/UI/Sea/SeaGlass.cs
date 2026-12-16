using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Brass porthole. Silty water climbs inside as Full drops, the pane cracks under about half, a hawser winds round the rim as Charge fills.
    /// Show a machine (Rig), a face (Portrait with Talk) or your own drawing (Inside) behind the glass. The element's box is the outer rim.
    /// </summary>
    public class Porthole : SeaThing
    {
        readonly SeaPiece _frame = SeaArt.Get("porthole"), _glass = SeaArt.Get("glass"), _crack = SeaArt.Get("crack"), _crack2 = SeaArt.Get("crack2"), _hawser = SeaArt.Get("hawser"), _sand = SeaArt.Get("paper"), _knot = SeaArt.Get("knot");
        readonly Vector2[] _arc = new Vector2[49]; Slosh _water = new Slosh(0.7f); float _full = 1, _shown = 1, _charge = 1, _wound = 1, _ready, _hit, _flash, _talk, _lamp, _swap = 1; UnitArt _rig, _next; Texture _face; Swing _sway;
        /// <summary>Radius of the brass ring in units.</summary>
        public readonly float R; public float Glass => R * 0.735f;
        public Porthole(float radius = 134) { R = radius; Fix(radius * 2, radius * 2); _sway = default; }

        /// <summary>Hull, 1 whole .. 0 lost. A drop makes the water slosh by itself.</summary>
        public float Full { get => _full; set { value = Mathf.Clamp01(value); float d = _full - value; _full = value; if (d > 0.004f) Hit(Mathf.Clamp(d * 7, 0.25f, 1.2f)); } }
        /// <summary>Ability, 0 used .. 1 ready. At 1 the lamp comes up in the glass. Negative hides the rope.</summary>
        public float Charge { get => _charge; set { if (value >= 1 && _charge < 1) _flash = 1; _charge = value; } }
        /// <summary>The machine seen through the glass, from above. Changing it swings the new one in.</summary>
        public UnitArt Rig { get => _next ?? _rig; set { if (value == _rig || value == _next) return; if (_rig == null) _rig = value; else { _next = value; _swap = 0; } Touch(); } }
        /// <summary>Degrees, 90 is up.</summary>
        public float Heading = 90;
        /// <summary>A face behind the glass instead of a machine: a lamplit radio call.</summary>
        public Texture Portrait { get => _face; set { if (_face == value) return; _face = value; Touch(); } }
        /// <summary>The face is speaking: the lamp flickers with the voice. 0..1.</summary>
        public float Talk;
        public bool Ready => _charge >= 1;
        /// <summary>Extra cracks and slosh, 0..1.</summary>
        public void Hit(float force) { _hit = Mathf.Max(_hit, force); _water.Kick(force); _sway.Push(force * 0.8f * Sea.Jolt * (Random.value < 0.5f ? -1 : 1)); }

        protected override bool Step(float dt)
        {
            _shown = Sea.Ease(_shown, _full, 0.06f, dt); _wound = Mathf.MoveTowards(_wound, Mathf.Max(0, _charge), dt * (_charge > _wound ? 0.9f : 3.5f)); _water.Step(dt); _sway.Step(dt, 11, 5); _hit *= Mathf.Pow(0.93f, dt * 60); _flash *= Mathf.Pow(0.95f, dt * 60); _ready = Sea.Ease(_ready, _charge >= 1 ? 1 : 0, 0.10f, dt); _talk = Sea.Ease(_talk, Talk, 0.25f, dt);
            if (_next != null) { _swap += dt * 3.4f; if (_swap >= 0.5f && _next != _rig) { _rig = _next; _water.Kick(0.35f); } if (_swap >= 1) { _swap = 1; _next = null; } }
            float t = Sea.T; _lamp = Sea.Calm ? 0.78f : Mathf.Lerp(0.66f + 0.05f * Mathf.Sin(t * 5), 0.84f + 0.20f * Mathf.Sin(t * 31) * Mathf.Sin(t * 17 + 1), _talk); return true;
        }
        protected override void Paint(SeaPen pen)
        {
            float r = Glass, w = R * 2.29f, t = Sea.T, shake = _hit * Sea.Jolt; pen.Around(R + Mathf.Sin(t * 61) * shake * 4, R + Mathf.Cos(t * 53) * shake * 3, _sway.Angle * 0.12f);
            pen.Shadow(_frame, R * 0.09f, R * 0.14f, w, 0, 0.5f, 0.5f, 0.72f, R * 0.22f); pen.Disc(0, 0, R * 0.9f, new Color(0.05f, 0.045f, 0.04f));
            if (_charge >= 0 && _wound > 0.01f)
            {
                int n = Mathf.Max(2, Mathf.RoundToInt(Mathf.Min(1, _wound) * 48) + 1); for (int i = 0; i < n; i++) { float a = 2.25f + i / 48f * Mathf.PI * 2.03f; _arc[i] = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (R * 1.085f); } pen.Heat = _ready * 0.16f * Sea.Lamp + _flash * 0.5f; pen.Expose = _ready * 0.35f + _flash * 0.6f; pen.Shade = -(1 - _ready) * 0.30f; pen.Rope(_hawser, _arc, n, R * 0.115f); if (_wound < 0.985f) pen.RopeEnd(_arc[n - 1], _arc[n - 1] - _arc[n - 2], R * 0.115f); pen.Pic(_knot, _arc[0].x, _arc[0].y, R * 0.50f, 2.25f + Mathf.PI * 0.5f); pen.Reset();
            }
            pen.Cut(0, 0, r);
            if (_face != null) { pen.Face(_face, 0, 0, r, (Sea.Calm ? 0 : Mathf.Sin(t * 12) * 0.004f * _talk), _lamp, 0.28f + 0.10f * Mathf.Sin(t * 0.8f)); }
            else
            {
                pen.Tint = new Color(0.80f, 0.74f, 0.62f); pen.Pic(_sand, r * 0.1f, -r * 0.3f, r * 4.4f); pen.Tint = Color.white; pen.Pool(-r * 0.2f, -r * 0.3f, r * 1.5f, r * 1.5f, new Color(1, 0.93f, 0.77f), 0.10f, 1, 1);
                if (_rig != null) { float k = _swap < 0.5f ? _swap * 2 : 2 - _swap * 2, limp = _shown < 0.42f ? Mathf.Sin(t * 9) * 0.02f * Sea.Motion : 0, fit = r * 2.05f / Mathf.Max(1, _rig.Hull.Cell * 0.92f); pen.Expose = 0.48f; if (_next != null || _swap < 1) pen.Alpha = 1 - k * 0.5f; pen.Rig(_rig, Heading + limp * 57, k * r * 2.1f * (_next != null && _next != _rig ? 1 : -1), Mathf.Sin(t * 2) * 1.6f * Sea.Motion, fit); pen.Reset(); }
                if (_ready > 0.01f) pen.Pool(0, -r * 0.5f, r * 1.5f, r * 1.4f, new Color(1, 0.70f, 0.34f), (0.13f + _flash * 0.5f) * _ready * Sea.Lamp, 1, 1.6f);
                _water.Paint(pen, 0, 0, r, _shown);
            }
            pen.Uncut(); pen.Pic(_glass, 0, 0, r * 2); float crack = Mathf.Clamp01((0.50f - _shown) * 7); if (_face == null && crack > 0.01f) { pen.Alpha = crack; pen.Pic(_crack, 0, 0, r * 2); pen.Alpha = Mathf.Clamp01((0.26f - _shown) * 9); if (pen.Alpha > 0.01f) pen.Pic(_crack2, 0, 0, r * 2); pen.Alpha = 1; }
            pen.Rim(0, 0, r, new Color(0.01f, 0.01f, 0.012f), 0.80f, 0.60f); if (_hit > 0.05f) pen.Pool(0, 0, r, r, new Color(1, 0.35f, 0.2f), _hit * 0.22f, 1, 0.8f); pen.Pic(_frame, 0, 0, w); pen.Home();
        }
    }

    /// <summary>
    /// The crew as glass fishing floats on ropes: a machine in each, its own water level, a brass tally with its number. Sinks when lost.
    /// Ropes run from Moor (usually the porthole's rim), in this element's units.
    /// </summary>
    public class CrewFloats : SeaThing
    {
        sealed class Float { public UnitArt Rig; public float Full = 1, Shown = 1, X, Sunk, Hit; public bool Lost, On; public Vector2 P; public SeaRope Rope; public Slosh Water; public Swing Roll, Tag; public SeaPiece Tally; public float Call; }
        readonly Float[] _f; readonly SeaPiece _net = SeaArt.Get("float_net"), _glass = SeaArt.Get("glass"), _strand = SeaArt.Get("rope"); public readonly float R; readonly float _gap; public Vector2 Moor;
        /// <summary>first: number on the first tally, 2 when the porthole is number 1.</summary>
        public CrewFloats(int count = 3, float radius = 56, int first = 2, float gap = 148)
        {
            R = radius; _gap = gap; _f = new Float[count]; Fix(gap * count, radius * 2.6f); Moor = new Vector2(-110, radius * 0.7f);
            for (int i = 0; i < count; i++) { var f = _f[i] = new Float { X = gap * (i + 0.5f), Water = new Slosh(i * 1.9f), Tally = SeaArt.Get("tally" + Mathf.Clamp(first + i, 1, 4)) }; f.P = new Vector2(f.X, radius * 1.2f); f.Rope = new SeaRope(Moor, f.P, 10, 1.06f); f.Roll.Angle = 0.2f; }
        }
        /// <summary>Put a machine in float i. null takes the float off the line.</summary>
        public void Set(int i, UnitArt rig, float full, bool lost = false)
        {
            var f = _f[i]; bool on = rig != null; if (on != f.On) { f.On = on; f.Sunk = on ? 1 : 0; f.Shown = full; f.Full = full; } if (rig != f.Rig) { f.Rig = rig; f.Roll.Push(2.2f); f.Water.Kick(0.6f); }
            if (f.Full - full > 0.004f) { f.Hit = 1; f.Water.Kick(Mathf.Clamp(f.Full - full, 0.05f, 0.3f) * 4); f.Roll.Push((Random.value - 0.5f) * 3 * Sea.Jolt); } f.Full = full; f.Lost = lost;
        }
        /// <summary>The player gave this one an order or looked at it: it bobs up and lights for a moment.</summary>
        public void Call(int i) { _f[i].Call = 1; _f[i].Roll.Push(1.6f); }
        protected override bool Step(float dt)
        {
            bool any = false; for (int i = 0; i < _f.Length; i++)
            {
                var f = _f[i]; if (!f.On) continue; any = true; float t = Sea.T; f.Shown = Sea.Ease(f.Shown, f.Full, 0.06f, dt); f.Sunk = Mathf.MoveTowards(f.Sunk, f.Lost ? 1 : 0, dt * (f.Lost ? 0.45f : 1.6f)); f.Hit *= Mathf.Pow(0.93f, dt * 60); f.Call *= Mathf.Pow(0.965f, dt * 60); f.Roll.Step(dt, 3.4f, 1.1f, Mathf.Sin(t * 1.5f + f.X) * 0.08f * Sea.Motion); f.Tag.Step(dt, 6, 1.4f, -f.Roll.Angle * 0.6f + Mathf.Sin(t * 2.2f + f.X) * 0.10f * Sea.Motion); f.Water.Step(dt); f.Water.Lean(-f.Roll.Speed * dt * 2.2f);
                f.P.x = Sea.Ease(f.P.x, f.X, 0.03f, dt); f.P.y = Sea.Ease(f.P.y, R * 1.25f + Mathf.Sin(t * 1.8f + f.X) * 6 * Sea.Motion - f.Call * 16 + f.Sunk * f.Sunk * R * 5.5f, 0.16f, dt); f.Rope.Pin(0, Moor); f.Rope.Pin(f.Rope.Count - 1, f.P + new Vector2(0, -R * 0.95f)); f.Rope.Reach((f.P - Moor).magnitude * 1.05f + 14); f.Rope.Step(dt, Sea.Wind * 0.3f * Sea.Motion);
            } return any;
        }
        protected override void Paint(SeaPen pen)
        {
            for (int i = 0; i < _f.Length; i++) if (_f[i].On) _f[i].Rope.Paint(pen, _strand, 8.5f);
            for (int i = 0; i < _f.Length; i++)
            {
                var f = _f[i]; if (!f.On) continue; float r = R, shake = f.Hit * Mathf.Sin(Sea.T * 60) * 3 * Sea.Jolt; pen.Around(f.P.x + shake, f.P.y, f.Roll.Angle); pen.Pool(8, 13, r * 1.35f, r * 1.35f, new Color(0.02f, 0.02f, 0.022f), 0.80f, 0, 0.7f);
                pen.Disc(0, 0, r, new Color(0.22f, 0.40f, 0.33f)); pen.Cut(0, 0, r); pen.Pool(-r * 0.16f, -r * 0.2f, r * 1.25f, r * 1.25f, new Color(0.80f, 0.84f, 0.70f), 0.86f, 0, 0.8f); if (f.Rig != null) { pen.Expose = 0.35f; if (f.Lost) pen.Shade = -0.5f; pen.Rig(f.Rig, 90, 0, 0, r * 2.02f / Mathf.Max(1, f.Rig.Hull.Cell * 0.92f)); pen.Reset(); }
                f.Water.Paint(pen, 0, 0, r, f.Lost ? 0 : f.Shown); pen.Uncut(); pen.Rim(0, 0, r, new Color(0.02f, 0.10f, 0.08f), 0.72f, 0.5f); pen.Pic(_glass, 0, 0, r * 2); if (f.Call > 0.02f) pen.Pool(0, -r * 0.2f, r * 1.2f, r * 1.2f, new Color(1, 0.75f, 0.42f), f.Call * 0.5f, 1); pen.Pic(_net, 0, 0, r * 2.2f);
                pen.Around(f.P.x + shake + Mathf.Sin(f.Roll.Angle) * -r + r * 0.78f, f.P.y + r * 0.62f, f.Tag.Angle); pen.Shadow(f.Tally, 4, r * 0.28f, r * 0.94f, 0, 0.5f, 0.5f, 0.6f, 8); pen.Pic(f.Tally, 0, r * 0.2f, r * 0.94f); pen.Home();
            }
        }
    }
}
