using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Where the battlefield is on the interface this frame, in interface units. Set once a frame by UiHud, before anything draws.</summary>
    public static class HudView
    {
        public static Camera Cam; public static Vector2 Size = new Vector2(1920, 1080); public static Vector2 Rig = new Vector2(960, 540);
        /// <summary>The driven rig's radius in units.</summary>
        public static float Girth = 60;
        public static float Scale => Cam == null ? 50 : Size.y / (Cam.orthographicSize * 2);
        public static Vector2 At(Vector2 w, float height = 0) { if (Cam == null) return Size * 0.5f; var v = Cam.WorldToViewportPoint(new Vector3(w.x, w.y + height * Proj.HeightToY, 0)); return new Vector2(v.x * Size.x, (1 - v.y) * Size.y); }

        // Who stands where this frame. Whatever floats over the battlefield (gulls, prompts, warnings) looks here for a free place instead of lying on top of something else.
        public const int Corner = 0, Flags = 1, Radio = 2, LeftThumb = 3, RightThumb = 4, Menu = 5, Boss = 6, Names = 7, Words = 8, Prompt = 9, Order = 10, Warning = 11, Bell = 12;
        public static readonly Rect[] Keep = new Rect[13];
        /// <summary>Where the first gull is, arrow and all.</summary>
        public static Rect Bird, Arrow;
        /// <param name="own">The entry that belongs to whoever is asking.</param><param name="upTo">Names and later come and go within seconds; pass Names to look only at what stays.</param>
        public static bool Clear(Rect r, int own = -1, int upTo = 13) { for (int i = 0; i < upTo; i++) if (i != own && Keep[i].width > 0 && Keep[i].Overlaps(r)) return false; return true; }
        public static bool Clear(Vector2 p, float reach, int upTo = 13) => Clear(new Rect(p.x - reach, p.y - reach, reach * 2, reach * 2), -1, upTo);
        public static bool Inside(Rect r, float edge = 16) => r.xMin >= edge && r.yMin >= edge && r.xMax <= Size.x - edge && r.yMax <= Size.y - edge;
    }

    /// <summary>
    /// Everything that gathers round the rig and belongs to the moment: smears of paint on the side that was hit, what is about to go wrong, the control to press
    /// and what it does, the deckhand who passes on a squad order, and the names of machines while everything is shown.
    /// </summary>
    public class HudNear : SeaThing
    {
        struct Hurt { public float Life, Angle, Power; }
        sealed class Sum { public readonly SeaText T = new SeaText(); public readonly SeaPen.Brush B = new SeaPen.Brush(); public float Life, Amount, Rate; public Unit Who; public Vector2 At; }
        sealed class Tag { public Unit U; public readonly SeaText T = new SeaText(); public readonly SeaPen.Brush B = new SeaPen.Brush(); public float A, Room = 1; public int Seen; public string Said; public Rect Box; }
        static readonly Color Shade = new Color(0.02f, 0.02f, 0.022f); readonly HudPiece _smear = HudArt.Get("hurt"), _cloth = HudArt.Get("semflag"); readonly HudPiece[] _men = { HudArt.Get("sem_follow"), HudArt.Get("sem_hold"), HudArt.Get("sem_free") };
        readonly Hurt[] _hurts = new Hurt[5]; readonly Sum[] _sums = new Sum[12]; readonly Tag[] _tags = new Tag[12], _signs = new Tag[8];
        readonly SeaText _hint = new SeaText(), _warnT = new SeaText(), _orderT = new SeaText(); readonly SeaPen.Brush _cream = new SeaPen.Brush(), _coral = new SeaPen.Brush { Colour = SeaPaint.Coral }, _amber = new SeaPen.Brush { Colour = SeaPaint.Amber };
        PlayerAction? _act; string _words; float _in, _wordsIn, _age, _held; int _warn; float _warnIn, _lowFor; bool _wasLow; int _order; float _orderAt = 9; float _names, _look; bool _quiet = true; Unit _me;
        public bool Away = true; /// <summary>Show the names of machines.</summary>
        public bool Peek;
        /// <summary>Nobody else is speaking, so the words of a hint may come up.</summary>
        public bool Quiet { set => _quiet = value; }
        /// <summary>The words of a fresh hint are being read.</summary>
        public bool Speaking => _wordsIn > 0.3f && _held < 1.7f; public bool Hinting => _act.HasValue;
        public HudNear() { At(0, 0); for (int i = 0; i < _sums.Length; i++) _sums[i] = new Sum(); for (int i = 0; i < _tags.Length; i++) _tags[i] = new Tag(); for (int i = 0; i < _signs.Length; i++) _signs[i] = new Tag(); _i = this; }
        public void Strike() { for (int i = 0; i < _hurts.Length; i++) _hurts[i].Life = 0; foreach (var s in _sums) { s.Life = 0; s.Who = null; } foreach (var t in _tags) { t.U = null; t.A = 0; } foreach (var t in _signs) { t.U = null; t.A = 0; } _act = null; _over = false; _warnSpot = -1; HudView.Keep[HudView.Prompt] = HudView.Keep[HudView.Order] = HudView.Keep[HudView.Warning] = default; _in = _wordsIn = 0; _warn = 0; _warnIn = 0; _orderAt = 9; _wasLow = false; _lowFor = 9; Touch(); }

        // ---- telling it things ----
        /// <param name="heading">World heading of the shooter, degrees.</param>
        public void Hit(float heading, float power)
        {
            int pick = 0; for (int i = 0; i < _hurts.Length; i++) { if (_hurts[i].Life > 0 && Mathf.Abs(Mathf.DeltaAngle(_hurts[i].Angle, heading)) < 20) { pick = i; break; } if (_hurts[i].Life < _hurts[pick].Life) pick = i; }
            ref var h = ref _hurts[pick]; h.Life = Mathf.Max(h.Life, 0.8f + 0.5f * power); h.Angle = heading; h.Power = Mathf.Max(power, h.Life > 0 ? h.Power : 0);
        }
        public void Number(Unit u, float amount, bool mine)
        {
            Sum pick = _sums[0]; foreach (var n in _sums) { if (n.Who == u && n.Life > 0.7f) { pick = n; break; } if (n.Life < pick.Life) pick = n; } bool same = pick.Who == u && pick.Life > 0.7f; pick.Amount = same ? pick.Amount + amount : amount;
            if (!same) { pick.Who = u; pick.At = u.Position + (mine ? new Vector2(u.Def.Radius + 1.4f, 0.2f) : new Vector2(Random.Range(-0.5f, 0.5f), u.Def.Radius + 0.6f)); pick.B.Colour = mine ? SeaPaint.Coral : SeaPaint.Cream; } pick.Life = 1; pick.Rate = 1.2f; pick.T.Set(Ui.Num(Mathf.Max(1, Mathf.RoundToInt(pick.Amount))), 42);
        }
        /// <summary>Short words about the battle, over the place they are about: "+12", "Plating holds".</summary>
        public void Words(string text, Vector2 at, Color c) { Sum pick = _sums[0]; foreach (var n in _sums) if (n.Life < pick.Life) pick = n; pick.Who = null; pick.At = at; c.a = 1; pick.B.Colour = c; pick.Life = 1; pick.Rate = 1 / (0.9f + text.Length * 0.035f); pick.T.Set(text, 46); }
        static HudNear _i;
        /// <summary>The name painted under a truck of the convoy. Called every frame by the convoy; false when the interface is not there to draw it.</summary>
        public static bool Sign(Unit u, string name, float a)
        {
            if (_i == null || _i.panel == null) return false; Tag free = null; foreach (var t in _i._signs) { if (t.U == u) { free = t; break; } if (t.U == null || t.Seen < Time.frameCount - 2) free ??= t; } if (free == null) return false; if (free.U != u) { free.U = u; free.Said = null; } free.Seen = Time.frameCount; free.A = a; if (a > 0.01f && free.Said != name) { free.Said = name; free.T.Set(name, 42); } return true;
        }
        public void Forget(Unit u) { foreach (var n in _sums) if (n.Who == u) n.Who = null; }
        public void Hint(PlayerAction? a, string words) { if (a.HasValue) { if (_act != a || _words != words) { _words = words; _hint.Set(words, 54); _age = _held = 0; _wordsIn = 0; } } _act = a; }
        static readonly string[] Orders = { "Follow me", "Hold here", "Free fire" };
        public void Order(SquadOrder o) { _order = (int)o; _orderT.Set(Orders[_order], 58); _orderAt = 0; }
        /// <summary>Under the machine; at the edge of the picture the name leans in as long as the machine itself is to be seen.</summary>
        static Vector2 Under(Tag g) { Vector2 p = HudView.At(g.U.Position - new Vector2(0, 1.75f)); float w = g.T.Width * 0.5f + 14, W = HudView.Size.x; if (p.x > 0 && p.x < W) p.x = Mathf.Clamp(p.x, w, W - w); return p; }
        protected override void Shown() { if (_words != null) _hint.Set(_words, 54); _warn = 0; foreach (var t in _tags) t.U = null; foreach (var t in _signs) t.Said = null; }

        static readonly string[] Warnings = { "", "Missile!", "Taking on water", "Stunned", "Hull low" };
        int Trouble(Unit u, float dt)
        {
            if (u == null) return 0; bool low = u.Hp01 < 0.34f; if (low && !_wasLow) _lowFor = 0; _wasLow = low; _lowFor += dt; return u.MissilesInbound > 0 ? 1 : u.Drown01 > 0.02f ? 2 : u.Stunned ? 3 : low && _lowFor < 2.6f ? 4 : 0;
        }
        protected override bool Step(float dt)
        {
            float game = Mathf.Min(dt, Time.deltaTime * 1.01f); var sq = SquadController.I; var me = Away || sq == null ? null : sq.Active; if (me != _me) { _me = me; _wasLow = me != null && me.Hp01 < 0.34f; _lowFor = 9; }
            for (int i = 0; i < _hurts.Length; i++) if (_hurts[i].Life > 0) _hurts[i].Life = Mathf.Max(0, _hurts[i].Life - game * 1.25f); foreach (var n in _sums) if (n.Life > 0) n.Life = Mathf.Max(0, n.Life - game * n.Rate);
            bool hint = _act.HasValue && me != null; _in = Sea.Ease(_in, hint ? 1 : 0, hint ? 0.14f : 0.2f, dt); if (hint) _age += game; bool words = hint && (_quiet || _wordsIn > 0.1f || _age > 2.2f); _wordsIn = Sea.Ease(_wordsIn, words ? 1 : 0, 0.14f, dt); if (words) _held += game;
            var bird = HudView.Bird; if (bird.width > 0) bird.yMin -= 46; for (int i = 0; i < _signs.Length; i++) { var g = _signs[i]; g.Box = default; if (g.U == null || g.A <= 0.01f || g.Seen < Time.frameCount - 2) continue; Vector2 p = Under(g); var r = new Rect(p.x - g.T.Width * 0.5f - 8, p.y, g.T.Width + 16, 40); bool free = HudView.Clear(r, -1, HudView.Prompt) && !bird.Overlaps(r); for (int j = 0; j < i && free; j++) free = !_signs[j].Box.Overlaps(r); if (free) g.Box = r; g.Room = Mathf.MoveTowards(g.Room, free ? 1 : 0, dt * 6); }      // a name never runs into the radio, the flags, the gull or another name
            int t = Trouble(me, game); if (t != 0 && t != _warn) { _warn = t; _warnT.Set(Warnings[t], 58); } _warnIn = Sea.Ease(_warnIn, t != 0 ? 1 : 0, t != 0 ? 0.25f : 0.12f, dt); _orderAt += Away ? 1 : game; Ordered(); Prompted(dt); Warned(dt);
            _names = Mathf.MoveTowards(_names, Peek && !Away ? 1 : 0, dt * 6); if (_names > 0) Names(dt, sq); return true;
        }
        /// <summary>Names for what is on the screen, chosen again four times a second.</summary>
        void Names(float dt, SquadController sq)
        {
            _look -= dt; if (_look <= 0)
            {
                _look = 0.25f; var view = CameraRig.I.View; view.xMin += 1.5f; view.xMax -= 1.5f; view.yMin += 2; view.yMax -= 3; foreach (var g in _tags) if (g.U == null || !g.U.Alive || g.U.Hidden || !view.Contains(g.U.Position)) { g.U = null; g.A = 0; }
                var all = Unit.All; for (int i = 0; i < all.Count; i++)
                {
                    var u = all[i]; if (u.Tag == "squad" || u.Hidden || u.Parent != null || !view.Contains(u.Position)) continue; Tag free = null; bool known = false; foreach (var g in _tags) { if (g.U == u) known = true; if (g.U == null) free ??= g; } if (known || free == null) continue;
                    bool near = false; foreach (var g in _tags) if (g.U != null && g.U.Def == u.Def && (g.U.Position - u.Position).sqrMagnitude < 16) near = true; if (near) continue;      // a swarm needs its name once
                    free.U = u; free.A = 0; bool ours = u.Team != Team.Authority; free.T.Set(u.Tag == "convoy" && !string.IsNullOrEmpty(u.Label) ? u.Label : u.Def.Name, 40); free.B.Colour = ours ? SeaPaint.Amber : SeaPaint.Cream;
                }
            }
            foreach (var g in _tags) if (g.U != null) g.A = Mathf.MoveTowards(g.A, 1, dt * 6);
        }

        // ---- drawing ----
        protected override void Paint(SeaPen pen)
        {
            Vector2 rig = HudView.Rig; float girth = HudView.Girth;
            for (int i = 0; i < _hurts.Length; i++)
            {
                var h = _hurts[i]; if (h.Life <= 0) continue; float a = Mathf.Clamp01(h.Life * 1.7f), hit = Mathf.Clamp01((h.Life - 0.65f) * 2.4f) * Sea.Jolt, r = Mathf.Max(170, girth + 105) - hit * 22, k = r / 440f, rad = (90 - h.Angle) * Mathf.Deg2Rad, w = 620 * k * (0.86f + 0.3f * h.Power); pen.Alpha = a;
                pen.Tint = new Color(0.02f, 0.015f, 0.012f, 0.75f); Smear(pen, rig, rad, w * 1.02f, r - 4); pen.Tint = new Color(1, 0.36f, 0.20f); pen.Expose = 0.25f + hit * 0.6f; Smear(pen, rig, rad, w, r); pen.Reset();
            }
            foreach (var n in _sums) { if (n.Life <= 0) continue; Vector2 p = HudView.At(n.At); pen.Alpha = Mathf.Clamp01(n.Life * 2.6f); pen.Text(n.T, p.x - n.T.Width * 0.5f, p.y - 46 - (1 - n.Life) * 44, n.B); } pen.Alpha = 1;
            foreach (var g in _signs) { if (g.U == null || g.A < 0.01f || g.Said == null || g.Seen < Time.frameCount - 1 || Away) continue; Vector2 p = Under(g); pen.Alpha = g.A * g.Room * (1 - _names); pen.Text(g.T, p.x - g.T.Width * 0.5f, p.y, g.B); } pen.Alpha = 1;
            if (_names > 0) foreach (var g in _tags) { if (g.U == null) continue; Vector2 p = HudView.At(g.U.Position, g.U.Height); float up = g.U.Def.Radius * HudView.Scale + 62; pen.Alpha = g.A * _names; pen.Text(g.T, p.x - g.T.Width * 0.5f, p.y - up, g.B); } pen.Alpha = 1;
            if (_warnIn > 0.01f && _warnSpot >= 0) Warn(pen); if (_orderAt < 1.9f) Man(pen, rig, girth); if (_in > 0.01f) Prompt(pen, rig);
        }
        /// <summary>The arc's own centre sits 560 of its 230 rows down, 440 from its crest.</summary>
        void Smear(SeaPen pen, Vector2 at, float rad, float w, float r) { float k = w / 620f; Vector2 up = new Vector2(Mathf.Sin(rad), -Mathf.Cos(rad)); Vector2 p = at + up * (r - 440 * k); pen.Hud(_smear, p.x, p.y, w, rad, 0.5f, 560f / 230f, 1); }
        int _warnSpot = -1; Vector2 _warnAt;
        /// <summary>A warning stands over the rig, or beside or under it when something else is already there.</summary>
        static Vector2 Beside(int spot, Vector2 rig, float girth, float w) => spot switch { 0 => new Vector2(rig.x, rig.y - Mathf.Max(150, girth + 78)), 1 => new Vector2(rig.x + Mathf.Max(120, girth + 60) + w * 0.5f, rig.y - 20), 2 => new Vector2(rig.x - Mathf.Max(120, girth + 60) - w * 0.5f, rig.y - 20), _ => new Vector2(rig.x, rig.y + Mathf.Max(210, girth + 150)) };
        static Rect Around(Vector2 p, float w, float h) => new Rect(p.x - w * 0.5f, p.y - h * 0.5f, w, h);
        void Warned(float dt)
        {
            if (_warnIn < 0.01f || _warn == 0) { _warnSpot = -1; HudView.Keep[HudView.Warning] = default; return; } var g = Dodge; float w = _warnT.Width + (g != null ? 76 : 0), h = 76; Vector2 rig = HudView.Rig; float girth = HudView.Girth; bool Fits(int i) { var r = Around(Beside(i, rig, girth, w), w, h); return HudView.Inside(r) && HudView.Clear(r, HudView.Warning); }
            int was = _warnSpot; if (was < 0 || !Fits(was)) { _warnSpot = was < 0 ? 0 : was; for (int i = 0; i < 4; i++) if (Fits(i)) { _warnSpot = i; break; } } Vector2 to = Beside(_warnSpot, rig, girth, w); _warnAt = was < 0 ? to : Sea.Ease(_warnAt, to, 0.3f, dt); HudView.Keep[HudView.Warning] = Around(to, w, h);
        }
        Sprite Dodge => _warn == 1 && _me != null && (_me.Def.Ability == "skip" || _me.Def.Ability == "updraft") && _me.AbilityReady01 >= 1 ? ControlArt.Get(PlayerAction.Ability) : null;
        void Warn(SeaPen pen)
        {
            var g = Dodge; float beat = _warn == 4 ? 1 : 1 + 0.06f * Mathf.Sin(Sea.T * 11) * Sea.Motion, gw = g != null ? 76 : 0, w = _warnT.Width + gw; pen.Alpha = _warnIn; pen.Around(_warnAt.x, _warnAt.y - 40 * (1 - _warnIn), 0, beat); pen.Text(_warnT, -w * 0.5f + gw, -_warnT.Height * 0.5f, _coral); if (g != null) pen.Image(g, -w * 0.5f + 32, 0, 64 / (g.rect.height / g.pixelsPerUnit)); pen.Home(); pen.Alpha = 1;
        }
        PlayerAction _last; bool _over; float _gw, _gk, _tall, _reach; Vector2 _off;
        /// <summary>The prompt sits under the rig, or over it when the radio or a thumb is in the way.</summary>
        void Prompted(float dt)
        {
            if (_act.HasValue) _last = _act.Value; var g = _in > 0.01f ? ControlArt.Get(_last) : null; if (g == null) { HudView.Keep[HudView.Prompt] = default; return; } bool wide = _last == PlayerAction.Move || _last == PlayerAction.Aim; _tall = wide && !PlayerInput.UsingStick ? 112 : 78; _gk = _tall / (g.rect.height / g.pixelsPerUnit); _gw = g.rect.width / g.pixelsPerUnit * _gk; _reach = Mathf.Max(92, HudView.Girth + 30) + _tall * 0.5f; float w = _gw + _hint.Width + 18; Vector2 rig = HudView.Rig;
            Rect At(float side) => Around(new Vector2(rig.x, rig.y + side * _reach), w, _tall); bool Fits(float side) { var r = At(side); return HudView.Inside(r) && HudView.Clear(r, HudView.Prompt) && !HudView.Arrow.Overlaps(r); }
            bool fresh = _in < 0.1f, down = Fits(1), up = Fits(-1); if (fresh ? !down && up : (_over ? !up && down : !down && up)) _over = fresh || !_over; else if (fresh) _over = false; var want = At(_over ? -1 : 1);
            bool aside = false; if (!(_over ? up : down)) for (int i = 2; i < 10 && !aside; i++) { var r = want; r.x += (i & 1) == 0 ? i * 30 : (1 - i) * 30; if (HudView.Inside(r) && HudView.Clear(r, HudView.Prompt) && !HudView.Arrow.Overlaps(r)) { want = r; aside = true; } }      // a job's name comes close: a step aside is enough
            if (!aside && !(_over ? up : down)) { var radio = HudView.Keep[HudView.Radio]; float foot = radio.width > 0 && want.xMax > radio.xMin ? radio.yMin - 6 : HudView.Size.y - 20; want.y = Mathf.Clamp(want.y, 60, foot - want.height); want.x = Mathf.Clamp(want.x, 20, HudView.Size.x - 20 - want.width); }      // the rig is at the edge or out of the picture for a moment: the prompt stays in it
            Vector2 to = want.center - rig; _off = fresh ? to : Sea.Ease(_off, to, 0.2f, dt); HudView.Keep[HudView.Prompt] = want;
        }
        void Prompt(SeaPen pen, Vector2 rig)
        {
            var g = ControlArt.Get(_last); if (g == null) return; float y = rig.y + _off.y + (1 - _in) * (_over ? -26 : 26), ww = (_hint.Width + 18) * Sea.Smooth(0, 1, _wordsIn), x = rig.x + _off.x - (_gw + ww) * 0.5f;
            // Two presses, then rest: enough to say "push this", not enough to nag.
            float b = Mathf.Repeat(_age, 2.4f), press = Mathf.Exp(-Mathf.Pow((b - 0.35f) * 11, 2)) + Mathf.Exp(-Mathf.Pow((b - 0.75f) * 11, 2)); pen.Alpha = _in; pen.Pool(x + _gw * 0.5f + 4, y + 10, _gw * 0.78f, _tall * 0.85f, Shade, 0.72f); pen.Around(x + _gw * 0.5f, y + press * 4, 0, (0.8f + 0.2f * _in) * (1 - 0.12f * press)); pen.Expose = press * 0.25f; pen.Image(g, 0, 0, _gk); pen.Expose = 0; pen.Home();
            if (_wordsIn > 0.02f) { pen.Alpha = _in * _wordsIn; pen.Text(_hint, x + _gw + 18, y - _hint.Height * 0.5f, _cream); } pen.Alpha = 1;
        }

        // ---- the deckhand ----
        // Stick ends on the photographs, in metres from the middle of his feet: hand then tip, for each arm.
        static readonly Vector4[] Sticks = { new Vector4(-0.188f, 0.928f, -0.291f, 1.247f), new Vector4(0.215f, 0.426f, 0.389f, 0.139f), new Vector4(-0.374f, 0.641f, -0.708f, 0.632f), new Vector4(0.374f, 0.641f, 0.708f, 0.632f), new Vector4(-0.298f, 0.860f, -0.531f, 1.101f), new Vector4(0.298f, 0.860f, 0.531f, 1.101f) };
        /// <summary>He stands on the rig; when the rig is at the head of the picture he steps down so his flags stay in it.</summary>
        static Vector2 Feet(Vector2 rig, float girth) { const float M = ManW / 1.56f; return new Vector2(rig.x, Mathf.Max(rig.y - girth * 0.55f - 8, 150 + M * 1.4f)); } const float ManW = 250;
        /// <summary>His words stand to his right, to his left or under the rig: the first of those that is free when he speaks up.</summary>
        void Ordered()
        {
            if (_orderAt > 1.8f) { HudView.Keep[HudView.Order] = default; return; } float w = _orderT.Width + 20; Vector2 f = Feet(HudView.Rig, HudView.Girth);
            if (_orderAt < 0.05f) { _wordsAt = 0; for (int i = 0; i < 3; i++) { var r = Words(i, f, w); if (HudView.Inside(r, 12) && !HudView.Bird.Overlaps(r) && HudView.Clear(r, HudView.Order)) { _wordsAt = i; break; } } }
            var at = Words(_wordsAt, f, w); HudView.Keep[HudView.Order] = Rect.MinMaxRect(Mathf.Min(at.x, f.x - ManW * 0.5f), f.y - 210, Mathf.Max(at.xMax, f.x + ManW * 0.5f), Mathf.Max(at.yMax, f.y + 20));
        }
        int _wordsAt;
        static Rect Words(int where, Vector2 feet, float w) => where switch { 0 => new Rect(feet.x + ManW * 0.5f, feet.y - 120, w, 110), 1 => new Rect(feet.x - ManW * 0.5f - w, feet.y - 120, w, 110), _ => new Rect(feet.x - w * 0.5f, HudView.Rig.y + HudView.Girth * 0.8f + 6, w, 72) };
        void Man(SeaPen pen, Vector2 rig, float girth)
        {
            float t = _orderAt, up = Sea.Smooth(0, 0.16f, t), bounce = 1 + 0.16f * Mathf.Exp(-t * 8) * Mathf.Sin(t * 26) * Sea.Motion, down = Sea.Smooth(1.55f, 1.85f, t), W = ManW * (0.55f + 0.45f * up) * (1 - 0.3f * down), a = up * (1 - down), m = W / 1.56f; Vector2 feet = Feet(rig, girth); feet.y += 40 * (1 - up) + 50 * down;
            var man = _men[_order]; pen.Alpha = a; pen.Pool(feet.x, feet.y - m * 0.55f, W * 0.62f, m * 0.9f, Shade, 0.55f); float cy = feet.y - 0.70f * m; pen.HudShadow(man, feet.x + 9, cy + 14, W, 0, 0.5f, 0.5f, 0.5f); pen.Expose = 0.30f; pen.Hud(man, feet.x, cy, W * (2 - bounce), 0, 0.5f, 0.5f, bounce * bounce);
            for (int i = 0; i < 2; i++)
            {
                var s = Sticks[_order * 2 + i]; Vector2 tip = new Vector2(feet.x + s.z * m, feet.y - s.w * m), d = new Vector2(s.x - s.z, s.w - s.y).normalized, u = new Vector2(d.y, -d.x); bool flip = u.x * Mathf.Sign(s.z) + u.y * 0.5f < 0; float wave = Mathf.Sin(Sea.T * 13 + i * 1.8f) * 0.12f * Mathf.Exp(-t * 1.2f) * Sea.Motion + Mathf.Sin(Sea.T * 4 + i) * 0.04f * Sea.Motion, rad = Mathf.Atan2(-d.x, d.y) + wave, fw = m * 0.40f * (0.92f + 0.10f * Mathf.Sin(Sea.T * 9 + i * 2) * Sea.Motion);
                pen.Hud(_cloth, tip.x, tip.y, flip ? -fw : fw, rad, 0, 0.02f);
            }
            pen.Expose = 0; var say = Words(_wordsAt, Feet(rig, girth), _orderT.Width); pen.Text(_orderT, _wordsAt == 0 ? feet.x + W * 0.50f + 12 : _wordsAt == 1 ? feet.x - W * 0.50f - 12 - _orderT.Width : say.x, (_wordsAt == 2 ? say.center.y + 14 * (1 - up) : feet.y - m * 0.46f) - _orderT.Height * 0.5f, _amber); pen.Alpha = 1;
        }
    }

    /// <summary>Salvage: nuts, gears and bolts that tumble from the rig into the porthole, which glows as each one lands.</summary>
    public class HudBits : SeaThing
    {
        struct Bit { public bool On; public float T, Wait, Time, Rot, Spin, Size; public Vector2 A, M; public int Kind; }
        readonly Bit[] _b = new Bit[14]; readonly HudPiece[] _p = { HudArt.Get("bit1"), HudArt.Get("bit2"), HudArt.Get("bit3") }; float _glow; public Vector2 To; public float Girth = 100; int _next;
        public HudBits() { At(0, 0); }
        public void Strike() { for (int i = 0; i < _b.Length; i++) _b[i].On = false; _glow = 0; Touch(); }
        public void Gain(int amount)
        {
            int n = Mathf.Clamp(Mathf.CeilToInt(amount / 9f), 1, 6); for (int i = 0; i < n; i++)
            {
                ref var b = ref _b[_next++ % _b.Length]; Vector2 side = new Vector2(Random.value - 0.5f, -0.7f - Random.value * 0.6f); b = new Bit { On = true, Wait = i * 0.055f, Time = 0.62f + Random.value * 0.2f, A = HudView.Rig + Random.insideUnitCircle * 34, Rot = Random.value * 6, Spin = (Random.value < 0.5f ? -1 : 1) * (5 + Random.value * 6), Size = 48 + Random.value * 18, Kind = Random.Range(0, 3) }; b.M = b.A + side * 320;
            }
        }
        protected override bool Step(float dt)
        {
            bool any = _glow > 0.01f; _glow *= Mathf.Pow(0.93f, dt * 60); for (int i = 0; i < _b.Length; i++) { ref var b = ref _b[i]; if (!b.On) continue; any = true; if (b.Wait > 0) { b.Wait -= dt; continue; } b.T += dt / b.Time; b.Rot += b.Spin * dt; if (b.T >= 1) { b.On = false; _glow = Mathf.Min(1, _glow + 0.55f); AudioDirector.PlayUi("ui_tick", 0.35f); } } return any;
        }
        protected override void Paint(SeaPen pen)
        {
            for (int i = 0; i < _b.Length; i++) { var b = _b[i]; if (!b.On || b.Wait > 0) continue; float k = b.T * b.T * (1.6f - 0.6f * b.T); Vector2 p = Vector2.Lerp(Vector2.Lerp(b.A, b.M, k), Vector2.Lerp(b.M, To, k), k); float s = b.Size * (1 - 0.35f * k); pen.Alpha = Mathf.Clamp01(b.T * 8) * Mathf.Clamp01((1 - b.T) * 7); pen.Pool(p.x + 6, p.y + 10, s * 0.6f, s * 0.6f, new Color(0.02f, 0.02f, 0.022f), 0.6f); pen.Expose = 0.45f; pen.Hud(_p[b.Kind], p.x, p.y, s, b.Rot); pen.Reset(); }
            if (_glow > 0.01f) pen.Pool(To.x, To.y, Girth * 1.5f, Girth * 1.5f, new Color(1, 0.74f, 0.36f), _glow * 0.7f, 1, 1.5f);
        }
    }
}
