using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The Constancy's car deck. The rig hangs on chains, and from each part that can be changed a string runs to a tag. Pull a tag and it flies along its
    /// string and the part goes on, hot and sparking. The rig can be shoved about by hand.
    /// </summary>
    public class GarageScreen : UiScreen
    {
        /// <summary>The page that Back leads to.</summary>
        public static GameState ReturnTo = GameState.Campaign; static string _last = "kestrel"; static int _track;
        readonly List<string> _own = new List<string>(); int _at, _hot; GarageStage _stage; readonly GarageTag[] _tags = new GarageTag[4]; readonly StatLine[] _stats = new StatLine[4]; SeaWord _count, _name, _role, _purse, _unit, _what, _does; VisualElement _head; SeaHints _hints; float _salvage, _turn, _shake, _purseHit; int _told; VisualElement _turner; bool _touch; static bool Touch => PlayerInput.Device == InputDeviceKind.Touch;
        const float Line = 0.098f; static readonly string[] StatNames = { "Hull", "Speed", "Firepower", "Reach" };

        protected override void Build()
        {
            Vector2 size = Host.Size; float w = size.x, h = size.y, s = Mathf.Min(h / 1080, w / 1720); _own.Clear(); foreach (var id in UnitCatalog.PlayerRigs) if (Save.UnlockedRigs.Contains(id)) _own.Add(id); if (_own.Count == 0) _own.Add("kestrel"); _at = Mathf.Max(0, _own.IndexOf(_last)); _salvage = Save.Salvage; _turn = 1; _shake = _purseHit = 0; _told = -1; _hot = _track;
            Water = new SeaTide { Behind = Shore.Tex("deck"), PictureAbove = true, Waves = 6, Pace = 0.06f, Dusk = 0.40f, Zoom = 1.03f, Warm = new Color(1, 0.62f, 0.25f, 0.5f) }; Water.Jump(Again ? Line : 1.16f); Water.Level = Line; Root.Add(Water);
            _stage = new GarageStage(size, w * 0.508f, w - 466); Root.Add(_stage); _stage.Hang(_own[_at], 0);

            Root.Add(_head = Ui.Layer()); var row = new VisualElement(); row.style.position = Position.Absolute; row.style.left = 92; row.style.top = 30; row.style.flexDirection = FlexDirection.Row; row.style.alignItems = Align.Center; Root.Add(row); Turner(row, PlayerAction.SwapPrev, -1); Turner(row, PlayerAction.SwapNext, 1); _count = new SeaWord("", 44, SeaPaint.Amber); _count.style.marginLeft = 14; row.Add(_count); _turner = row; _touch = !Touch;
            _name = new SeaWord("", Mathf.Min(172, 160 * s)); _role = new SeaWord("", 46, null, SeaFace.Plain) { Wrap = w * 0.34f }; _head.Add(_name); _head.Add(_role);
            _purse = new SeaWord("", 100, SeaPaint.Amber); _unit = new SeaWord("salvage", 46); Root.Add(_purse); Root.Add(_unit); _what = new SeaWord("", 58, SeaPaint.Amber); _does = new SeaWord("", 44, null, SeaFace.Plain) { Wrap = Mathf.Min(1180, w - 860) }; Root.Add(_what); Root.Add(_does);
            for (int i = 0; i < 4; i++) { _stats[i] = new StatLine(StatNames[i], i == 1 ? "km/h" : i == 3 ? "m" : "") { }; _stats[i].style.top = h * 0.395f + i * 82 * Mathf.Max(0.9f, s); Root.Add(_stats[i]); }
            float gap = (h - 100 - 232) / 4; for (int i = 0; i < 4; i++) { float y = 236 + gap * i; var t = _tags[i] = new GarageTag(this, i, Mathf.Min(176, gap)); t.At(w - 466, y); Root.Add(t); _stage.Tie(i, y); }
            Root.Add(_hints = Hints((PlayerAction.Confirm, "Bolt it on", Choose), (PlayerAction.SwapNext, "Next rig", () => Turn(1)), (PlayerAction.Back, ReturnTo == GameState.Briefing ? "Briefing" : "Chart", () => Back()))); FirstFocus = _tags[_track]; Refresh(true);
        }
        void Turner(VisualElement row, PlayerAction key, int way) { var g = new ControlGlyph(key, 62); var b = new VisualElement(); b.style.paddingLeft = b.style.paddingRight = 12; b.style.paddingTop = b.style.paddingBottom = 12; b.Add(g); b.AddManipulator(new Clickable(() => { g.Pulse(); Turn(way); })); row.Add(b); }

        string Rig => _own[_at];
        /// <summary>Run the next rig in along the rail.</summary>
        internal void Turn(int way)
        {
            if (_own.Count < 2) return; _stage.Land(); _at = (_at + way + _own.Count) % _own.Count; _last = Rig; _turn = 0; _stage.Hang(Rig, way); AudioDirector.PlayUi("swap_rig", 0.7f); Water.Splash(12); for (int i = 0; i < 4; i++) _tags[i].Fresh(); Refresh(false);
        }
        internal void Peek(int track) { _track = _hot = track; Refresh(false); }

        void Refresh(bool now)
        {
            var u = UnitCatalog.Get(Rig); _count.Text = "Rig " + (_at + 1) + " of " + _own.Count; _name.Text = u.Name; _role.Text = BriefingScreen.Role(Rig); float y = _own.Count > 1 ? 104 : 44; _name.At(98, y); _role.At(104, y + _name.TextHeight - 12 + _name.Tail);
            var next = UpgradeCatalog.Next(Rig, (UpgradeTrack)_hot); var lv = UpgradeCatalog.SavedLevels(Rig); RigStats a = UpgradeCatalog.Stats(Rig, lv), b = a; if (next != null) { lv[_hot]++; b = UpgradeCatalog.Stats(Rig, lv); }
            _stats[0].Set(a.Hp, b.Hp, now); _stats[1].Set(a.Speed * 46.8f, b.Speed * 46.8f, now); _stats[2].Set(a.PrimaryDps, b.PrimaryDps, now); _stats[3].Set(a.Reach * 30, b.Reach * 30, now);
            for (int i = 0; i < 4; i++) { var n = UpgradeCatalog.Next(Rig, (UpgradeTrack)i); _tags[i].Say(UpgradeCatalog.TrackName((UpgradeTrack)i), n == null ? "All fitted" : Ui.Num(n.Cost) + " salvage", n == null ? SeaPaint.Print : n.Cost > Save.Salvage ? SeaPaint.Stamp : SeaPaint.Print); _stage.Levels[i] = Save.UpgradeLevel(Rig, (UpgradeTrack)i); }
            _what.Text = next != null ? next.Name : "Nothing left to fit here"; _does.Text = next != null ? next.Effect : "The " + UpgradeCatalog.TrackName((UpgradeTrack)_hot).ToLowerInvariant() + " is as good as it gets"; _does.Colour = SeaPaint.Cream; float foot = Host.Size.y * (1 - Line) - 26 - _does.TextHeight; _does.At(104, foot); _what.At(104, foot - _what.TextHeight + 6);
            _hints.Say(0, next == null ? "All fitted" : next.Cost > Save.Salvage ? "Short by " + Ui.Num(next.Cost - Save.Salvage) : "Bolt it on"); _stage.Hot = _hot; _stage.Ghost = next == null ? -1 : _hot * 3 + Save.UpgradeLevel(Rig, (UpgradeTrack)_hot);
        }

        /// <summary>Pull a tag off its string.</summary>
        internal void Pull(int track)
        {
            var t = (UpgradeTrack)track; var next = UpgradeCatalog.Next(Rig, t); if (next == null) { _tags[track].Refuse(); AudioDirector.PlayUi("ui_tick"); _stage.Shove(0.12f); return; }
            if (Save.Salvage < next.Cost) { _tags[track].Refuse(); AudioDirector.PlayUi("ui_deny"); _does.Text = "Short by " + Ui.Num(next.Cost - Save.Salvage) + " salvage. Jobs pay for it."; _does.Colour = SeaPaint.Coral; _purseHit = 1; return; }
            if (_stage.Flying) _stage.Land(); int level = Save.UpgradeLevel(Rig, t); if (!UpgradeCatalog.TryBuy(Rig, t)) return; AudioDirector.PlayUi("ui_buy"); _tags[track].Torn(); _stage.Send(track, level, () => { _shake = 1; Refresh(false); Water.Splash(10); });
        }

        public override void Tick(float dt)
        {
            if (_stage == null) return; float w = Host.Size.x; if (_touch != Touch) { _touch = Touch; foreach (var g in _turner.Children()) if (g != _count) Ui.Show(g, !_touch); Ui.Show(_turner, _own.Count > 1); _hints.Show(1, _touch && _own.Count > 1); } if (Shore.Pressed(PlayerAction.SwapPrev)) Turn(-1); if (Shore.Pressed(PlayerAction.SwapNext)) Turn(1); if (Shore.Pressed(PlayerAction.Order)) _stage.Shove(0.9f);
            if (_turn < 1) { _turn = Mathf.Min(1, _turn + dt * 4); _head.style.opacity = _turn; Ui.Move(_head, -40 * (1 - _turn) * (1 - _turn), 0); }
            if (Mathf.Abs(_salvage - Save.Salvage) > 0.5f) { int was = Mathf.RoundToInt(_salvage); _salvage = Mathf.MoveTowards(_salvage, Save.Salvage, Mathf.Max(70, Mathf.Abs(_salvage - Save.Salvage) * 5) * dt); if (was != Mathf.RoundToInt(_salvage)) AudioDirector.PlayUi("ui_count", 0.3f); } if (_told != Mathf.RoundToInt(_salvage)) _purse.Text = Ui.Num(_told = Mathf.RoundToInt(_salvage)); _purseHit = Mathf.Max(0, _purseHit - dt * 2.2f); _purse.Colour = _purseHit > 0.05f ? SeaPaint.Coral : SeaPaint.Amber; float nudge = Mathf.Sin(_purseHit * 26) * 9 * _purseHit; Shore.Right(_unit, w - 70, 72); Shore.Right(_purse, w - 70 - _unit.TextWidth - 14 + nudge, 18);
            _shake *= Mathf.Pow(0.86f, dt * 60); float j = _shake * Sea.Jolt; Ui.Move(_stage, Mathf.Sin(Sea.T * 70) * 7 * j, Mathf.Cos(Sea.T * 61) * 9 * j); Water.Drift = new Vector2(_stage.Lean * 26, 0); foreach (var s in _stats) s.Tick(dt);
        }
        protected internal override void Resized() => Rebuild();
        public override bool Back() { _stage?.Land(); var to = ReturnTo; ReturnTo = GameState.Campaign; Game.I.SetState(to == GameState.Briefing && Game.I.Mission != null ? GameState.Briefing : GameState.Campaign); return true; }
    }

    /// <summary>A track's tag at the rope on the right. The string to the part itself belongs to GarageStage.</summary>
    class GarageTag : SeaItem
    {
        readonly GarageScreen _page; readonly int _track; readonly float _tall; LuggageTag _tag; string _a = "", _b = ""; Color _ink; float _shake;
        public GarageTag(GarageScreen page, int track, float tall) : base(null) { _page = page; _track = track; _tall = tall; Act = () => _page.Pull(_track); ClickSound = null; style.position = Position.Absolute; style.width = 452; style.height = tall; style.marginTop = -tall * 0.42f; Fresh(); }
        public void At(float x, float y) { style.left = x - 20; style.top = y; }
        /// <summary>A new tag drops onto the string.</summary>
        public void Fresh() { _tag?.RemoveFromHierarchy(); Add(_tag = new LuggageTag(_a, _b, Mathf.Min(368, _tall * 2.14f), _track % 3, 44, 7) { Hot = Hot, Ink = _ink }); _tag.At(20, _tall * 0.42f); }
        public void Say(string a, string b, Color ink) { if (a == _a && b == _b && ink == _ink) return; _a = a; _b = b; _ink = ink; _tag.Set(a, b); _tag.Ink = ink; }
        public void Torn() { _tag.style.visibility = Visibility.Hidden; schedule.Execute(() => { if (panel != null) Fresh(); }).ExecuteLater(620); }
        public void Refuse() => _tag.Push(5);
        protected override void OnHot(bool on) { _tag.Hot = on; if (on) _page.Peek(_track); }
        protected override bool Steer(NavigationMoveEvent.Direction d) { if (d != NavigationMoveEvent.Direction.Left && d != NavigationMoveEvent.Direction.Right) return false; _page.Turn(d == NavigationMoveEvent.Direction.Left ? -1 : 1); return true; }
    }

    /// <summary>One number of a rig in paint, with what the chosen tag would add beside it.</summary>
    class StatLine : VisualElement
    {
        readonly SeaWord _n, _g; float _v, _to, _gain, _flash; int _shown = -1, _said;
        public StatLine(string name, string unit) { pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.left = 104; style.height = 82; style.flexDirection = FlexDirection.Row; style.alignItems = Align.Center; var k = new SeaWord(name, 44, null, SeaFace.Plain); k.style.marginRight = Mathf.Max(18, 218 - k.TextWidth); Add(k); Add(_n = new SeaWord("", 74)); if (unit != "") { var u = new SeaWord(unit, 44); u.style.marginLeft = 10; u.style.marginTop = 17; Add(u); } Add(_g = new SeaWord("", 54, SeaPaint.Amber)); _g.style.marginLeft = 18; }
        public void Set(float now, float next, bool quick) { if (!quick && now > _to + 0.4f) _flash = 1; _to = now; if (quick) _v = now; int g = Mathf.RoundToInt(next) - Mathf.RoundToInt(now); if (_said != g) { _said = g; _g.Text = g == 0 ? "" : (g > 0 ? "+" : "") + g; _gain = 0; } }
        public void Tick(float dt) { _v = Mathf.Abs(_v - _to) < 0.3f ? _to : Sea.Ease(_v, _to, 0.09f, dt); int n = Mathf.RoundToInt(_v); if (n != _shown) { _shown = n; _n.Text = Ui.Num(n); } _flash = Mathf.Max(0, _flash - dt * 0.8f); _n.Lit = _flash > 0; if (_gain < 1) { _gain = Mathf.Min(1, _gain + dt * 6); _g.style.opacity = _gain; Ui.Move(_g, -22 * (1 - _gain) * (1 - _gain), 0); } }
    }

    /// <summary>The rig on its hoist with everything that moves with it: strings to the tags, sparks, the tag in flight. Covers the page.</summary>
    class GarageStage : SeaThing
    {
        const float Pivot = -70, Arm = 700; readonly Vector2 _size; readonly float _x, _rope, _wide, _top; readonly float[] _tie = new float[4]; readonly SeaPiece _string = SeaArt.Get("rope"), _hawser = SeaArt.Get("rope"), _ring = SeaArt.Get("ring"), _tag = SeaArt.Get("tag"), _knot = SeaArt.Get("knot"); readonly Vector2[] _line = new Vector2[18], _post = new Vector2[12]; public readonly int[] Levels = new int[4]; public int Hot, Ghost = -1;
        HungRig _rig, _old; float _cart, _roll, _ang, _spin, _oldX, _oldV, _oldAng, _hot, _ghostT; readonly float[] _lit = new float[4], _pull = new float[4]; readonly SparkShower _sparks = new SparkShower(); bool _held; float _grab, _want, _again = -1; int _ghost = -1;
        float _fly = -1; int _ft, _fl; System.Action _done; Vector2 _hit;
        /// <summary>x: where the hoist hangs. rope: where the tags' rope hangs.</summary>
        public GarageStage(Vector2 size, float x, float rope)
        {
            _size = size; _x = x; _rope = rope; _wide = Mathf.Min(size.y * 1.095f, (rope - 210) * 1.02f); _top = -size.y * 0.018f; style.position = Position.Absolute; style.left = style.top = style.right = style.bottom = 0; pickingMode = PickingMode.Position;
            RegisterCallback<PointerDownEvent>(e => { if (Mathf.Abs(e.localPosition.x - _x) > _wide * 0.36f || e.localPosition.y > _size.y * 0.88f) return; _held = true; _grab = Aim(e.localPosition) - _ang; _want = _ang; this.CapturePointer(e.pointerId); AudioDirector.PlayUi("land_thud", 0.3f); e.StopPropagation(); });
            RegisterCallback<PointerMoveEvent>(e => { if (_held) _want = Mathf.Clamp(Aim(e.localPosition) - _grab, -0.5f, 0.5f); }); RegisterCallback<PointerUpEvent>(e => { if (!_held) return; _held = false; this.ReleasePointer(e.pointerId); e.StopPropagation(); }); RegisterCallback<PointerCaptureOutEvent>(_ => _held = false);
        }
        float Aim(Vector2 p) => -Mathf.Atan2(p.x - _x, p.y - Pivot);
        public float Lean => _ang; public bool Flying => _fly >= 0;
        public void Tie(int i, float y) => _tie[i] = y;
        /// <summary>Bring a rig in. way: 1 from the right, -1 from the left, 0 it is simply there.</summary>
        public void Hang(string id, int way) { if (_rig != null && way != 0) { _old = _rig; _oldX = _cart; _oldV = -way * 200; _oldAng = _ang; } _rig = new HungRig(id); if (way != 0) { _cart = way * _size.x * 0.72f; _roll = 0; _ang = way * 0.10f; _spin = 0; } for (int i = 0; i < 4; i++) _pull[i] = way == 0 ? 1 : 0; Touch(); }
        public void Shove(float f) { _spin += f * (Random.value < 0.5f ? -1 : 1) * (Sea.Calm ? 0.4f : 1); AudioDirector.PlayUi("ram", 0.35f * Mathf.Clamp01(f + 0.2f)); }
        Vector2 Place(Vector2 q) { float c = Mathf.Cos(_ang), s = Mathf.Sin(_ang); q.y += _top - Pivot; return new Vector2(_x + _cart + q.x * c - q.y * s, Pivot + q.x * s + q.y * c); }
        Vector2 Spot(int track, int level) => Place(_rig.Spot(track, level, _wide));

        /// <summary>A tag leaves its string for the part it names.</summary>
        public void Send(int track, int level, System.Action done) { _ft = track; _fl = level; _fly = 0; _done = done; }
        /// <summary>Be there now.</summary>
        public void Land()
        {
            if (_fly < 0) return; _fly = -1; _hit = Spot(_ft, _fl); _rig.Fit(_ft, _fl); Levels[_ft] = _fl + 1; _sparks.Burst(_hit, 54, 1.15f); _again = 0.24f; _spin += (_hit.x > _x ? -1 : 1) * 0.55f * Sea.Jolt; AudioDirector.PlayUi("impact_ceramic", 0.9f); AudioDirector.PlayUi("repair_1", 0.9f); var d = _done; _done = null; d?.Invoke();
        }
        protected override bool Step(float dt)
        {
            if (_rig == null) return false; var pad = Gamepad.current; if (pad != null) { float px = pad.rightStick.ReadValue().x; if (Mathf.Abs(px) > 0.25f) _spin -= px * dt * 3.4f; } float breathe = (Mathf.Sin(Sea.T * 0.55f) * 0.011f + Mathf.Sin(Sea.T * 0.93f) * 0.005f) * Sea.Motion;
            for (float l = dt; l > 0; l -= 0.0167f)
            {
                float q = Mathf.Min(l, 0.0167f), a = -_cart * 15 - _roll * 7.2f; _roll += a * q; _cart += _roll * q; if (_held) _spin += ((_want - _ang) * 260 - _spin * 22) * q; else _spin += (-(_ang - breathe) * 8.2f - _spin * 0.62f + Mathf.Clamp(a / Arm, -1.7f, 1.7f)) * q; _ang += _spin * q;
                if (_old != null) { _oldV += Mathf.Sign(_oldV) * 5200 * q; _oldX += _oldV * q; _oldAng += (-Mathf.Sign(_oldV) * -0.20f - _oldAng) * 4 * q; }
            }
            _ang = Mathf.Clamp(_ang, -0.55f, 0.55f); if (_old != null && Mathf.Abs(_oldX) > _size.x * 1.1f) _old = null; _rig.Step(dt); _sparks.Step(dt); for (int i = 0; i < 4; i++) { _lit[i] = Sea.Ease(_lit[i], i == Hot ? 1 : 0, 0.14f, dt); _pull[i] = Mathf.Abs(_cart) < 120 ? Mathf.MoveTowards(_pull[i], 1, dt * 2.6f) : _pull[i]; }
            if (_ghost != Ghost) { _ghost = Ghost; _ghostT = 0; } _ghostT = Mathf.Min(1, _ghostT + dt * 3); if (_fly >= 0) { _fly += dt / 0.40f; if (_fly >= 1) Land(); } if (_again > 0 && (_again -= dt) <= 0) { _sparks.Burst(_hit + new Vector2(8, 4), 26, 0.7f); AudioDirector.PlayUi("repair_2", 0.7f); } return true;
        }
        /// <summary>The string from the rope to a part, hanging by its own weight.</summary>
        void String(int i, Vector2 to, float grown) { Vector2 from = new Vector2(_rope, _tie[i]); float sag = 34 + (from - to).magnitude * 0.06f + _spin * 30; for (int k = 0; k < _line.Length; k++) { float t = k / (_line.Length - 1f) * grown; _line[k] = Vector2.Lerp(from, to, t) + new Vector2(0, Mathf.Sin(t * Mathf.PI) * sag); } }
        protected override void Paint(SeaPen pen)
        {
            if (_rig == null) return; float h = _size.y; pen.Pool(_x + _cart - _ang * Arm, h * 0.905f, _wide * 0.40f, h * 0.075f, Color.black, 0.62f, 0, 1);
            if (_old != null) { pen.Around(_x + _oldX, Pivot, _oldAng); Body(pen, _old, -1, 0); pen.Home(); } pen.Around(_x + _cart, Pivot, _ang); Body(pen, _rig, _fly >= 0 ? -1 : _ghost, _ghostT * (0.6f + 0.4f * Mathf.Sin(Sea.T * 4.4f))); pen.Home();
            for (int k = 0; k < _post.Length; k++) { float t = k / (_post.Length - 1f); _post[k] = new Vector2(_rope + Mathf.Sin(t * 3 + Sea.T * 0.8f) * 3 * t * Sea.Motion, Mathf.Lerp(-30, _tie[3] + 96, t)); } pen.Rope(_hawser, _post, _post.Length, 15); pen.RopeEnd(_post[_post.Length - 1], Vector2.up, 15);
            for (int i = 0; i < 4; i++)
            {
                if (_pull[i] < 0.02f) continue; int lv = Mathf.Min(2, Levels[i]); Vector2 to = Spot(i, lv); String(i, to, _pull[i]); float l = _lit[i]; pen.Shade = -0.42f * (1 - l); pen.Expose = 0.15f + l * 0.55f; pen.Heat = l * 0.10f * Sea.Lamp; pen.Rope(_string, _line, _line.Length, 4.5f + l * 2.5f); pen.Reset();
                if (_pull[i] > 0.98f) { if (l > 0.02f) pen.Pool(to.x, to.y, 110, 110, new Color(1, 0.66f, 0.30f), l * 0.55f * Sea.Lamp, 1, 2); pen.Shadow(_ring, to.x + 3, to.y + 5, 30 + l * 10, 0, 0.5f, 0.5f, 0.6f, 5); pen.Expose = 0.1f + l * 0.6f; pen.Pic(_ring, to.x, to.y, 30 + l * 10); pen.Reset(); }
                // A brass ring on the string for every step of the track, bright when it is fitted.
                for (int k = 0; k < 3; k++) { float t = (34 + k * 33) / Mathf.Max(200, (to - new Vector2(_rope, _tie[i])).magnitude); Vector2 p = Vector2.Lerp(new Vector2(_rope, _tie[i]), to, t) + new Vector2(0, Mathf.Sin(t * Mathf.PI) * 40); bool on = k < Levels[i]; pen.Shadow(_ring, p.x + 3, p.y + 5, 32, 0, 0.5f, 0.5f, 0.6f, 5); pen.Shade = on ? 0 : -0.74f; pen.Expose = on ? 0.75f : 0; pen.Heat = on ? 0.06f : 0; pen.Pic(_ring, p.x, p.y, 32); pen.Reset(); }
                pen.Pic(_knot, _rope, _tie[i], 44, Mathf.PI * 0.5f);
            }
            if (_fly >= 0) { String(_ft, Spot(_ft, _fl), 1); float e = _fly * _fly, f = (1 - 0) * e * (_line.Length - 1); int k = Mathf.Min((int)f, _line.Length - 2); Vector2 p = Vector2.Lerp(_line[k], _line[k + 1], f - k); float r = Mathf.Lerp(0.1f, -2.6f, e), wide = Mathf.Lerp(330, 150, e); pen.Shadow(_tag, p.x + 10, p.y + 16, wide, r, 0.5f, 0.5f, 0.5f, 10); pen.Pic(_tag, p.x, p.y, wide, r); }
            _sparks.Paint(pen);
        }
        void Body(SeaPen pen, HungRig rig, int ghost, float shine) { pen.Wet = true; pen.Expose = 0.10f; rig.Paint(pen, _wide, ghost, shine, _top - Pivot); pen.Reset(); }
    }
}
