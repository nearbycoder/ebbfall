using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The rest of the crew, in glass floats roped to the porthole. The brass tally is the key that swaps to it. Swapping draws that float in and lets out one for
    /// the rig just left; a lost rig's float fills and goes down. On a touch screen each float is a button.
    /// </summary>
    public class HudFloats : SeaThing
    {
        public const int Slots = 4;
        sealed class Float { public UnitArt Rig; public float Full = 1, Shown = 1, X, Sunk, Hit, Out, Call, Glyph, Heading = 90; public bool On, Lost, Set, Gone; public Vector2 P; public SeaRope Rope; public Slosh Water; public Swing Roll, Tag; public SeaPiece Tally; public readonly SeaText Name = new SeaText(), Num = new SeaText(); public string Said; public VisualElement Pad; }
        readonly Float[] _f = new Float[Slots]; readonly SeaPiece _net = SeaArt.Get("float_net"), _glass = SeaArt.Get("glass"), _strand = SeaArt.Get("rope"); readonly SeaPen.Brush _b = new SeaPen.Brush(), _num = new SeaPen.Brush { Wear = 0.2f }; const float R = 56, Gap = 146; public const float Close = 84; float _peek; bool _tap;
        /// <summary>Where the ropes are made fast, in this element's units.</summary>
        public Vector2 Moor = new Vector2(-96, 60);
        /// <summary>Hold Tab: names, and the button that swaps to each.</summary>
        public bool Peek;
        /// <summary>Pulled together like a bunch on one hook, so the radio has room for its words.</summary>
        public bool Bunch; float _bunch;
        /// <summary>The slot the player is being told to take, or -1.</summary>
        public int Point = -1;
        public HudFloats()
        {
            Fix(Gap * 3, R * 2.6f); for (int i = 0; i < Slots; i++)
            {
                var f = _f[i] = new Float { Water = new Slosh(i * 1.9f), Tally = SeaArt.Get("tally" + (i + 1)), P = Moor }; f.Rope = new SeaRope(Moor, Moor + new Vector2(60, 0), 10, 1.06f); int slot = i; var pad = f.Pad = new VisualElement { pickingMode = PickingMode.Ignore }; pad.style.position = Position.Absolute; pad.style.width = pad.style.height = 140; pad.style.display = DisplayStyle.None; Add(pad);
                pad.RegisterCallback<PointerDownEvent>(e => { if (SquadController.I != null && SquadController.I.InputEnabled) SquadController.I.SwapTo(slot); e.StopPropagation(); });
            }
        }
        /// <summary>Floats take taps. Only on touch: a mouse click in play is a shot.</summary>
        public bool Tap { set { if (_tap == value) return; _tap = value; foreach (var f in _f) f.Pad.pickingMode = value ? PickingMode.Position : PickingMode.Ignore; } }
        public int Afloat { get { int n = 0; foreach (var f in _f) if (f.On && !f.Lost) n++; return n; } }
        public void Strike() { for (int i = 0; i < Slots; i++) { var f = _f[i]; f.On = f.Lost = f.Set = f.Gone = false; f.Out = f.Sunk = 0; f.Rig = null; f.P = Moor; f.Said = null; } Touch(); }
        /// <summary>One slot of the squad. here: the player is driving it, so it is in the porthole instead.</summary>
        public void Set(int i, UnitArt rig, float full, bool lost, bool here, float heading, string name)
        {
            var f = _f[i]; if (f.Gone || rig == null) return; if (f.Said != name) { f.Said = name; f.Name.Set(name, 40); } f.Rig = rig; f.Heading = Mathf.MoveTowardsAngle(f.Heading, heading, 400 * Time.deltaTime); bool on = !here;
            if (!f.Set) { f.Set = true; f.Shown = f.Full = full; f.On = on; f.P = Moor; } if (on != f.On) { f.On = on; if (on) { f.P = Moor + new Vector2(0, 20); f.Shown = full; f.Full = full; f.Roll.Push(3); f.Water.Kick(0.7f); } }
            if (f.Full - full > 0.004f) { f.Hit = 1; f.Water.Kick(Mathf.Clamp(f.Full - full, 0.05f, 0.3f) * 4); f.Roll.Push((Random.value - 0.5f) * 3 * Sea.Jolt); } f.Full = full; f.Lost = lost;
        }
        public void Call(int i) { if (i < 0 || i >= Slots) return; _f[i].Call = 1; _f[i].Roll.Push(1.6f); }
        protected override void Shown() { for (int i = 0; i < Slots; i++) { _f[i].Num.Set(Ui.Num(i + 1), 46); if (_f[i].Said != null) _f[i].Name.Set(_f[i].Said, 40); } }
        protected override bool Step(float dt)
        {
            bool any = false; float x = Gap * 0.5f, t = Sea.T; _peek = Mathf.MoveTowards(_peek, Peek ? 1 : 0, dt * 6); _bunch = Sea.Ease(_bunch, Bunch ? 1 : 0, 0.10f, dt); float gap = Mathf.Lerp(Gap, Close, _bunch); x = gap * 0.5f + 14 * _bunch;
            for (int i = 0; i < Slots; i++)
            {
                var f = _f[i]; if (!f.Set || f.Gone) continue; if (f.On) { f.X = x; x += gap; } f.Out = Sea.Ease(f.Out, f.On ? 1 : 0, f.On ? 0.10f : 0.16f, dt); bool show = f.Out > 0.01f; if (f.Pad.style.display != (show && f.On ? DisplayStyle.Flex : DisplayStyle.None)) f.Pad.style.display = show && f.On ? DisplayStyle.Flex : DisplayStyle.None; if (!show) continue; any = true;
                f.Shown = Sea.Ease(f.Shown, f.Full, 0.06f, dt); f.Sunk = Mathf.MoveTowards(f.Sunk, f.Lost ? 1 : 0, dt * 0.42f); if (f.Sunk >= 1) { f.Gone = true; f.Pad.style.display = DisplayStyle.None; continue; } f.Hit *= Mathf.Pow(0.93f, dt * 60); f.Call *= Mathf.Pow(0.965f, dt * 60); f.Glyph = Sea.Ease(f.Glyph, Point == i || Peek && f.On && !f.Lost ? 1 : 0, 0.14f, dt); if (Point == i && f.Call < 0.12f) { f.Call = 1; f.Roll.Push(1.2f * Sea.Motion); }
                f.Roll.Step(dt, 3.4f, 1.1f, Mathf.Sin(t * 1.5f + i * 2) * 0.08f * Sea.Motion); f.Tag.Step(dt, 6, 1.4f, -f.Roll.Angle * 0.6f + Mathf.Sin(t * 2.2f + i * 2) * 0.10f * Sea.Motion); f.Water.Step(dt); f.Water.Lean(-f.Roll.Speed * dt * 2.2f); float wasX = f.P.x;
                Vector2 to = f.On ? new Vector2(f.X, R * 1.25f + Mathf.Sin(t * 1.8f + i * 1.7f) * 6 * Sea.Motion - f.Call * 18 + f.Sunk * f.Sunk * R * 6) : Moor + new Vector2(-40, 10); f.P = Sea.Ease(f.P, to, f.On ? 0.10f : 0.16f, dt); f.Roll.Push((f.P.x - wasX) * 0.010f);
                f.Rope.Pin(0, Moor); f.Rope.Pin(f.Rope.Count - 1, f.P + new Vector2(0, -R * 0.95f)); f.Rope.Reach((f.P - Moor).magnitude * 1.05f + 14); f.Rope.Step(dt, Sea.Wind * 0.3f * Sea.Motion); if (_tap) { f.Pad.style.left = f.P.x - 70; f.Pad.style.top = f.P.y - 70; }
            }
            return any;
        }
        static readonly PlayerAction[] Keys = { PlayerAction.Slot1, PlayerAction.Slot2, PlayerAction.Slot3, PlayerAction.Slot4 };
        protected override void Paint(SeaPen pen)
        {
            for (int i = 0; i < Slots; i++) { var f = _f[i]; if (f.Set && !f.Gone && f.Out > 0.02f) { pen.Alpha = Mathf.Clamp01(f.Out * 2 - 0.2f); f.Rope.Paint(pen, _strand, 8.5f); pen.Alpha = 1; } }
            if (_tap) { var pic = ControlArt.Deed(PlayerAction.SwapNext, null); float last = -1, show = 0; foreach (var f in _f) if (f.Set && !f.Gone && f.On && !f.Lost && f.X > last) { last = f.X; show = f.Out; } if (pic != null && last > 0) { pen.Alpha = show; pen.Image(pic, last + R + 46, R * 1.25f, 54 / (pic.rect.height / pic.pixelsPerUnit)); pen.Alpha = 1; } }
            for (int i = Slots - 1; i >= 0; i--)      // the nearest to the porthole lies on top, so every tally still shows when they are bunched
            {
                var f = _f[i]; if (!f.Set || f.Gone || f.Out < 0.02f) continue; float s = Mathf.Lerp(0.45f, 1, f.Out), r = R, shake = f.Hit * Mathf.Sin(Sea.T * 60) * 3 * Sea.Jolt; pen.Alpha = Mathf.Clamp01(f.Out * 2 - 0.2f) * Mathf.Clamp01((1 - f.Sunk) * 3); pen.Around(f.P.x + shake, f.P.y, f.Roll.Angle, s); pen.Pool(8, 13, r * 1.35f, r * 1.35f, new Color(0.02f, 0.02f, 0.022f), 0.80f, 0, 0.7f); float al = pen.Alpha;
                pen.Disc(0, 0, r, new Color(0.22f, 0.40f, 0.33f)); pen.Cut(0, 0, r); pen.Pool(-r * 0.16f, -r * 0.2f, r * 1.25f, r * 1.25f, new Color(0.80f, 0.84f, 0.70f), 0.86f, 0, 0.8f); if (f.Rig != null) { pen.Expose = 0.35f; if (f.Lost) pen.Shade = -0.5f; pen.Rig(f.Rig, f.Heading, 0, 0, r * 2.02f / Mathf.Max(1, f.Rig.Hull.Cell * 0.92f)); pen.Expose = pen.Shade = 0; }
                f.Water.Paint(pen, 0, 0, r, f.Lost ? 0 : f.Shown); pen.Uncut(); pen.Rim(0, 0, r, new Color(0.02f, 0.10f, 0.08f), 0.72f, 0.5f); pen.Pic(_glass, 0, 0, r * 2); if (f.Call > 0.02f || f.Hit > 0.04f) pen.Pool(0, -r * 0.2f, r * 1.3f, r * 1.3f, f.Hit > f.Call ? new Color(1, 0.36f, 0.2f) : new Color(1, 0.75f, 0.42f), Mathf.Max(f.Call, f.Hit) * 0.55f, 1); pen.Pic(_net, 0, 0, r * 2.2f);
                pen.Around(f.P.x + shake + (Mathf.Sin(f.Roll.Angle) * -r + r * 0.78f) * s, f.P.y + r * 0.62f * s, f.Tag.Angle, s); pen.Shadow(f.Tally, 4, r * 0.28f, r * 0.94f, 0, 0.5f, 0.5f, 0.6f, 8); pen.Expose = 0.15f; pen.Pic(f.Tally, 0, r * 0.2f, r * 0.94f); pen.Expose = 0; pen.Text(f.Num, -f.Num.Width * 0.5f, r * 0.2f - f.Num.Height * 0.5f, _num); pen.Home(); pen.Alpha = al;
                if (f.Glyph > 0.01f && f.On) { var g = ControlArt.Get(Keys[i]); pen.Alpha = f.Glyph; float gy = f.P.y - r - 46; if (g != null && !PlayerInput.UsingTouch) { pen.Pool(f.P.x + 3, gy + 8, 52, 44, new Color(0.02f, 0.02f, 0.022f), 0.7f); pen.Image(g, f.P.x, gy, 60 / (g.rect.height / g.pixelsPerUnit)); } if (_peek > 0.01f) { pen.Alpha = _peek; pen.Text(f.Name, f.P.x - f.Name.Width * 0.5f, f.P.y + r + (f.Glyph > 0 ? 14 : 0), _b); } pen.Alpha = 1; }
                pen.Reset();
            }
        }
    }
}
