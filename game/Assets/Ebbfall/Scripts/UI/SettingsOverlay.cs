using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Everything the player can tune, under the surface of whatever sea the page below has. Five short pages; their names stand above the water and the
    /// buoy marks the one that is open. Sliders are sounding lines, switches are cleats, and what a setting does can be heard or seen at once.
    /// </summary>
    public class SettingsOverlay : UiScreen
    {
        static readonly string[] Pages = { "Sound", "Picture", "Comfort", "Steering", "Controls" }; const float Line = 152; static int _page;
        sealed class Tab : SeaItem { public SeaWord Word; public Tab(Action a) : base(a) { tabIndex = -1; } }
        readonly Tab[] _tabs = new Tab[5]; VisualElement _deck, _head, _body; Buoy _buoy; SeaWord _help; float _show, _size = -1, _sizeWait, _buzz, _jolt, _in; RadioCheck _radio; SeaLantern _lamp; ButtonChart _chart;
        public SettingsOverlay() { if (int.TryParse(UiArgs.Get("setpage"), out int p)) _page = Mathf.Clamp(p, 0, 4); }

        protected override void Build()
        {
            // The browser or the window manager may have left full screen behind our back.
            if (!Application.isBatchMode && !Phone.App) Save.Settings.Fullscreen = Screen.fullScreen; float w = Host.Size.x, h = Host.Size.y; _show = Again ? 1 : ConfirmOverlay.Wait; _size = -1; Borrow(); Water.LevelY = Line; Water.Pace = 0.06f; if (!Again) Water.Splash(30);
            Root.Add(_deck = Ui.Layer()); _deck.style.opacity = Mathf.Clamp01(_show); _deck.Add(_head = new VisualElement { pickingMode = PickingMode.Ignore }); _head.style.position = Position.Absolute; _head.style.left = 60; _head.style.top = 26; _head.style.flexDirection = FlexDirection.Row; _head.style.alignItems = Align.Center;
            float word = w < 1500 ? 50 : 62, gap = 0; foreach (var n in Pages) gap += new SeaWord(n, word).TextWidth; gap = Mathf.Clamp((w - 120 - 196 - 80 - gap) / 5, 60, 116);      // the buoy sits in the gap
            _head.Add(Turner(PlayerAction.SwapPrev, -1));
            for (int i = 0; i < 5; i++) { int n = i; var t = _tabs[i] = new Tab(() => Turn(n)) { ClickSound = null }; t.style.height = 96; t.style.justifyContent = Justify.Center; t.style.paddingLeft = 16; t.style.paddingRight = gap; t.Word = new SeaWord(Pages[i], word); t.Add(t.Word); t.HotChanged += on => t.Word.Lit = on; _head.Add(t); }
            _head.Add(Turner(PlayerAction.SwapNext, 1)); _buoy = new Buoy(78); _deck.Add(_buoy);
            _deck.Add(_body = Ui.Layer()); _help = new SeaWord("", w < 1500 ? 32 : 38, null, SeaFace.Plain) { Wrap = Mathf.Max(420, w - 800) }; _help.style.position = Position.Absolute; _help.style.left = 120; _help.style.bottom = 34; _deck.Add(_help); _deck.Add(Hints((PlayerAction.Back, "Done", () => Back())));
            Turned(_page, false);
        }
        VisualElement Turner(PlayerAction key, int d) { var e = new VisualElement(); e.style.width = 84; e.style.height = 96; e.style.alignItems = Align.Center; e.style.justifyContent = Justify.Center; e.style.marginRight = 14; var g = new ControlGlyph(key, 56); e.Add(g); e.AddManipulator(new Clickable(() => { g.Pulse(); Turn(_page + d); })); void Sort() => g.style.visibility = PlayerInput.UsingTouch ? Visibility.Hidden : Visibility.Visible; e.RegisterCallback<AttachToPanelEvent>(_ => { ControlArt.Changed += Sort; Sort(); }); e.RegisterCallback<DetachFromPanelEvent>(_ => ControlArt.Changed -= Sort); return e; }
        void Turn(int i) { i = (i + 5) % 5; if (i == _page) return; Commit(); AudioDirector.PlayUi("splash_small", 0.5f); Water.Splash(26, _deck.WorldToLocal(_tabs[i].worldBound.center).x); _buoy.Knock(0.8f); Turned(i, true); Host.Focus(FirstFocus); }

        // ---- pages ----
        static string Pct(float v) => Mathf.RoundToInt(v * 100) + "%";
        static void Put(Action a) { a(); SaveSystem.NotifySettingsChanged(); }
        float _y, _step, _name, _track, _text;
        T Row<T>(T r, string help) where T : SeaItem { r.style.position = Position.Absolute; r.style.left = 116; r.style.top = _y; _y += _step; r.HotChanged += on => { if (on) _help.Text = help; }; _body.Add(r); FirstFocus ??= r; return r; }
        void Slide(string name, float v, float min, float max, float inc, Func<float, string> fmt, Action<float> set, string help) => Row(new SoundingLine(name, v, min, max, inc, fmt, set, _name, _track, _text), help);
        void Switch(string name, bool v, Action<bool> set, string help) => Row(new CleatSwitch(name, v, set, _name, _text), help);

        void Turned(int page, bool move)
        {
            _page = page; _body.Clear(); _radio = null; _lamp = null; _chart = null; FirstFocus = null; _in = move ? 0 : 1; float w = Host.Size.x, h = Host.Size.y; var s = Save.Settings; bool wide = w >= 1600; _name = wide ? 480 : 400; _track = wide ? 500 : 400; _text = wide ? 52 : 46; _step = Mathf.Clamp((h - Line - 150) / 5, 92, 128); _y = Line + 34;
            for (int i = 0; i < 5; i++) _tabs[i].Word.Colour = i == page ? SeaPaint.Amber : SeaPaint.Cream;
            float side = 116 + _name + _track + 204, room = w - side - 60;
            switch (page)
            {
                case 0:
                    Slide("Everything", s.Master, 0, 1, 0.1f, Pct, v => { Put(() => s.Master = v); AudioDirector.PlayUi("bell_2", 0.7f); }, "All the sound there is."); Slide("Music", s.Music, 0, 1, 0.1f, Pct, v => Put(() => s.Music = v), "The score.");
                    Slide("Guns and engines", s.Sfx, 0, 1, 0.1f, Pct, v => { Put(() => s.Sfx = v); AudioDirector.PlayUi("fire_cannon_light_" + UnityEngine.Random.Range(1, 4), 0.8f); }, "Machines, weapons, wind and water."); Slide("Radio voices", s.Radio, 0, 1, 0.1f, Pct, v => { Put(() => s.Radio = v); if (_radio != null) _radio.Call(); else AudioDirector.Voice("jory", "Radio check.", 0.8f); }, "How loud the crew is.");
                    Switch("Subtitles", s.Subtitles, v => { Put(() => s.Subtitles = v); _radio?.Call(); }, "Everything said on the radio, in words."); if (room > 330) { _radio = new RadioCheck(room, Mathf.Min(190, room * 0.36f, (h - Line - 350) * 0.5f)); _radio.style.left = side; _radio.style.top = Line + 60; _body.Add(_radio); } break;
                case 1:
                    Slide("Detail", s.Quality, 0, 2, 1, v => v < 0.5f ? "Low" : v < 1.5f ? "Medium" : "High", v => Put(() => s.Quality = Mathf.RoundToInt(v)), "How much is drawn. It drops by itself if the game runs slowly."); if (!Phone.App) Switch("Full screen", s.Fullscreen, v => Put(() => s.Fullscreen = v), "Fill the whole screen.");
                    Slide("Interface size", s.UiScale, 0.8f, 1.4f, 0.1f, Pct, v => { _size = v; _sizeWait = 0.45f; }, "Size of words, flags and dials. It changes when you let go."); break;
                case 2:
                    Slide("Difficulty", (int)Save.Difficulty, 0, 2, 1, v => UiData.DifficultyNames[Mathf.RoundToInt(v)], v => { Save.SetDifficulty((Difficulty)Mathf.RoundToInt(v)); SaveSystem.Save(); _help.Text = DifficultyOverlay.Note[Mathf.RoundToInt(v)]; }, DifficultyOverlay.Note[(int)Save.Difficulty]); ((SoundingLine)FirstFocus).HotChanged += on => { if (on) _help.Text = DifficultyOverlay.Note[(int)Save.Difficulty]; };
                    Switch("Fewer flashes", s.ReduceFlashes, v => Put(() => s.ReduceFlashes = v), "Steady lamps, soft lightning, small waves."); Slide("Camera shake", s.ScreenShake, 0, 1, 0.1f, Pct, v => { Put(() => s.ScreenShake = v); _jolt = 1; }, "How hard blasts rattle the picture."); Switch("Bold markers", s.HighContrastMarkers, v => Put(() => s.HighContrastMarkers = v), "A yellow ring round your rig, and stronger outlines: ours orange, theirs blue."); Switch("Damage numbers", s.DamageNumbers, v => Put(() => s.DamageNumbers = v), "Show what each hit takes off.");
                    if (room > 200) { float lw = Mathf.Min(180, room * 0.5f), lx = side + room * 0.5f; _lamp = new SeaLantern(lw) { Reach = 2.1f }; _lamp.At(lx - lw * 0.5f, Line + 190); _body.Add(new Mooring(Water, lx, Line + 196)); _body.Add(_lamp); } break;
                case 3:
                    Slide("Aim assist", s.AimAssist, 0, 1, 0.1f, Pct, v => Put(() => s.AimAssist = v), "Helps a stick or a thumb stay on a target. The mouse gets no help."); Slide("Vibration", s.Vibration, 0, 1, 0.1f, Pct, v => { Put(() => s.Vibration = v); _buzz = 0.3f; Haptics.Push(0.6f, 0.4f, 0.25f); }, "The controller's kick, or the phone's buzz.");
                    Switch("Swap sticks", s.SwapSticks, v => { Put(() => s.SwapSticks = v); ControlArt.Refresh(); }, "Left-handed: drive with the right, aim with the left."); Slide("Touch buttons", s.TouchScale, 0.75f, 1.35f, 0.1f, Pct, v => Put(() => s.TouchScale = v), "Size of the rings and buttons on a touch screen."); break;
                default: _chart = new ButtonChart(w, h, Line); _body.Add(_chart); FirstFocus = _chart.First; _help.Text = ""; break;
            }
        }
        void Commit() { if (_size < 0) return; float v = _size; _size = -1; if (Mathf.Abs(v - Save.Settings.UiScale) > 0.001f) Put(() => Save.Settings.UiScale = v); }

        public override void Tick(float dt)
        {
            if (Water == null) return; Water.Waves = Sea.Ease(Water.Waves, 6, 0.05f, dt); Water.Dim = Sea.Ease(Water.Dim, 0.42f, 0.06f, dt); Water.LevelY = Line; if (_show < 1) _show = Mathf.Min(1, _show + dt * 4); if (_in < 1) _in = Mathf.Min(1, _in + dt * 4.5f);
            var kb = Keyboard.current; var pad = Gamepad.current; int d = 0; if (kb != null) d = (kb.eKey.wasPressedThisFrame ? 1 : 0) - (kb.qKey.wasPressedThisFrame ? 1 : 0); if (pad != null) d += (pad.rightShoulder.wasPressedThisFrame ? 1 : 0) - (pad.leftShoulder.wasPressedThisFrame ? 1 : 0); if (d != 0) { Turn(_page + d); return; }
            var t = _tabs[_page]; if (t.layout.width > 1) _buoy.X = _deck.WorldToLocal(t.Word.worldBound).xMax + 48; float shake = 0; if (_jolt > 0) { _jolt = Mathf.Max(0, _jolt - dt * 1.8f); shake = _jolt * _jolt * Save.Settings.ScreenShake; }
            float seen = Mathf.Max(0, _show); _deck.style.opacity = seen; float k = UiMotion.Out(_in); _body.style.opacity = _in; Ui.Move(_body, Mathf.Sin(Sea.T * 71) * shake * 22, (1 - k) * 60 + (1 - UiMotion.Out(seen)) * 70 + Mathf.Cos(Sea.T * 63) * shake * 16); _radio?.Run(dt);
            if (_size >= 0 && !(Mouse.current != null && Mouse.current.leftButton.isPressed) && !(Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed) && (_sizeWait -= dt) <= 0) { Commit(); return; }
            // The motors stop themselves outside a mission, so the sample kick is held here.
            if (_buzz > 0) { _buzz -= dt; if (Application.platform != RuntimePlatform.WebGLPlayer && pad != null && PlayerInput.UsingGamepad) { float v = _buzz > 0 ? Save.Settings.Vibration : 0; pad.SetMotorSpeeds(0.6f * v, 0.4f * v); } }
        }
        protected override void Closed() { if (_buzz > 0 && Gamepad.current != null) Gamepad.current.SetMotorSpeeds(0, 0); _buzz = 0; }
        protected internal override void Resized() => Rebuild();
        public override bool Back() { Commit(); Host.Pop(); return true; }
        protected internal override float Drain() { if (!OwnWater) return 0; Water.Level = -0.1f; Water.Pace = 0.09f; var sea = Water; UiMotion.Play(_deck, 0, 0.2f, t => { _deck.style.opacity = 1 - t; sea.Dim = 0.42f * (1 - t); }); return 1; }
    }

    /// <summary>The crew tries the radio while you set how loud it is. They cannot leave it alone.</summary>
    class RadioCheck : VisualElement
    {
        static readonly (string who, string text)[] Lines =
        {
            ("jory", "Radio check. One, two. What comes after two?"), ("oda", "Nothing, Jory. You stop at two."), ("brakka", "Loud."), ("jory", "Is this better? Is this? I'm shouting now."), ("nan", "Whoever that is, the kettle's on and I can't hear it."), ("dispatch", "This channel is reserved. Your interest has been noted."), ("ilse", "You're peaking at about four decibels. Sorry. Habit."), ("oda", "Leave the knob alone and eat something.")
        };
        static int _next; readonly Porthole _glass; readonly SeaWord _who, _say; float _talk, _wait = 0.9f;
        public RadioCheck(float width, float radius) { pickingMode = PickingMode.Ignore; style.position = Position.Absolute; _glass = new Porthole(radius) { Charge = -1 }; _glass.At(width * 0.5f - radius, 0); Add(_glass); _who = new SeaWord("", 52, SeaPaint.Coral) { Wrap = width, Align = 0.5f }; _who.At(0, radius * 2 + 22); Add(_who); _say = new SeaWord("", 40, null, SeaFace.Plain) { Wrap = width, Align = 0.5f }; _say.At(0, radius * 2 + 82); Add(_say); }
        /// <summary>Someone answers, a moment after the knob has come to rest.</summary>
        public void Call() => _wait = 0.35f;
        public void Run(float dt)
        {
            if (_wait > 0 && (_wait -= dt) <= 0) { var l = Lines[_next]; _next = (_next + 1) % Lines.Length; var c = CharacterCatalog.Get(l.who); _glass.Portrait = Ui.Portrait(l.who); _glass.Hit(0.2f); _who.Text = c.Name; _talk = Mathf.Max(1.2f, l.text.Length / 24f); if (SaveSystem.Data.Settings.Subtitles) _say.Type(l.text, 34); else _say.Text = ""; AudioDirector.Voice(l.who, l.text, _talk); }
            _talk -= dt; _glass.Talk = _talk > 0 ? 1 : 0;
        }
    }

    /// <summary>A cork on the surface with a line down to whatever hangs under it.</summary>
    class Mooring : SeaThing
    {
        readonly SeaTide _sea; readonly SeaRope _r; readonly SeaPiece _strand = SeaArt.Get("rope"), _cork = SeaArt.Get("cork"); readonly float _x, _to;
        public Mooring(SeaTide sea, float x, float to) { _sea = sea; _x = x; _to = to; At(0, 0); _r = new SeaRope(new Vector2(x, sea.LevelY), new Vector2(x, to), 8, 1.02f); }
        protected override bool Step(float dt) { float y = _sea.LineAt(_x); _r.Pin(0, new Vector2(_x, y)); _r.Reach(Mathf.Max(20, _to - y) * 1.02f); _r.Step(dt, Sea.Wind * 0.1f * Sea.Motion, 0.5f); return true; }
        protected override void Paint(SeaPen pen) { _r.Paint(pen, _strand, 9); float y = _sea.LineAt(_x); pen.Pic(_cork, _x, y - 2, 58, _sea.SlopeAt(_x)); }
    }

    /// <summary>What every button does: the controller itself with a line from each control to its name, the keys and the mouse, or the thumbs.</summary>
    class ButtonChart : VisualElement
    {
        static readonly (PlayerAction key, string what)[] Left = { (PlayerAction.Secondary, "Second weapon"), (PlayerAction.SwapPrev, "Previous rig"), (PlayerAction.Move, "Drive"), (PlayerAction.Slot1, "Pick a rig") }, Right = { (PlayerAction.Primary, "Main gun"), (PlayerAction.SwapNext, "Next rig"), (PlayerAction.Order, "Squad order"), (PlayerAction.DeckGun, "Deck gun"), (PlayerAction.Ability, "Rig's special"), (PlayerAction.Aim, "Aim") };
        static readonly string[] Names = { "Controller", "Keyboard and mouse", "Touch" };
        sealed class Choice : SeaItem { public SeaWord Word; public Choice(Action a) : base(a) { } }
        readonly Choice[] _c = new Choice[3]; readonly VisualElement _page = new VisualElement(); readonly float _w, _h, _top; int _at = -1; public SeaItem First { get; }
        public ButtonChart(float w, float h, float line)
        {
            pickingMode = PickingMode.Ignore; _page.pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.left = style.top = 0; _w = w; _h = h; _top = line + 34; float x = 116; for (int i = 0; i < 3; i++) { int n = i; var c = _c[i] = new Choice(() => Show(n)); c.Word = new SeaWord(Names[i], 48); c.Add(c.Word); c.style.position = Position.Absolute; c.style.left = x; c.style.top = h - 106; c.style.height = 88; c.style.justifyContent = Justify.Center; c.style.paddingRight = 40; x += c.Word.TextWidth + 80; c.HotChanged += on => { c.Word.Lit = on; if (on) Show(n); }; Add(c); }
            Add(_page); var d = PlayerInput.Device; int at = d == InputDeviceKind.Gamepad ? 0 : d == InputDeviceKind.Touch ? 2 : 1; First = _c[at]; Show(at);
        }
        void Show(int i) { if (_at == i) return; _at = i; for (int k = 0; k < 3; k++) _c[k].Word.Colour = k == i ? SeaPaint.Amber : SeaPaint.Cream; _page.Clear(); if (i == 0) Pad(); else List(i == 1 ? InputDeviceKind.Keyboard : InputDeviceKind.Touch); UiMotion.Play(_page, 0, 0.3f, t => { _page.style.opacity = t; Ui.Move(_page, 0, 30 * (1 - UiMotion.Out(t))); }); }

        void Pad()
        {
            var art = ControlArt.Pad; if (art == null) return; var spots = ControlArt.PadSpots; float size = _w < 1500 ? 42 : 50, room = _h - _top - 130, tall = Mathf.Min(room - 74, (_w - 900) / 1600 * 1176), wide = tall * 1600 / 1176, x = (_w - wide) * 0.5f, y = _top + 74; var pic = new VisualElement { pickingMode = PickingMode.Ignore }; pic.style.position = Position.Absolute; pic.style.left = x; pic.style.top = y; pic.style.width = wide; pic.style.height = tall; pic.style.backgroundImage = new StyleBackground(art); _page.Add(pic);
            var lines = new Leads(); _page.Add(lines); Vector2 At(PlayerAction a) { var s = spots[a]; return new Vector2(x + s.x * wide, y + s.y * tall); } float Rim(PlayerAction a) => wide * (a == PlayerAction.Order || a == PlayerAction.DeckGun || a == PlayerAction.Ability ? 0.036f : a == PlayerAction.Peek || a == PlayerAction.Pause ? 0.022f : 0);
            void Side((PlayerAction key, string what)[] set, bool left) { float step = Mathf.Min(tall / set.Length * 0.98f, 96), from = y + (tall * 0.92f - step * set.Length) * 0.5f; for (int i = 0; i < set.Length; i++) { var n = new SeaWord(set[i].what, size); float ly = from + step * (i + 0.5f), lx = left ? x - 46 : x + wide + 46; n.At(left ? lx - n.TextWidth - 16 : lx + 16, ly - n.TextHeight * 0.5f); _page.Add(n); lines.Run(At(set[i].key), new Vector2(lx, ly), left ? -1 : 1, Rim(set[i].key)); } }
            Side(Left, true); Side(Right, false); void Above(PlayerAction a, string what, bool left) { var n = new SeaWord(what, size); float half = n.TextWidth * 0.5f + 24, cx = x + wide * 0.5f + (left ? -Mathf.Max(half, wide * 0.18f) : Mathf.Max(half, wide * 0.12f)); n.At(cx - n.TextWidth * 0.5f, y - 78); _page.Add(n); lines.Run(At(a), new Vector2(cx, y - 78 + n.TextHeight), 0, Rim(a)); } Above(PlayerAction.Peek, "See everything", true); Above(PlayerAction.Pause, "Pause", false);
        }
        /// <summary>Painted leads: a dark edge, a bright core and a spot on the button itself.</summary>
        sealed class Leads : SeaThing
        {
            readonly List<(Vector2 a, Vector2 b, float side)> _l = new List<(Vector2, Vector2, float)>(); public Leads() => At(0, 0); /// <summary>rim: stop that far from the middle of the button, so that its letter can be read.</summary>
            public void Run(Vector2 spot, Vector2 word, float side, float rim) { var knee = side == 0 ? word : new Vector2(word.x - side * 34, word.y); _l.Add((spot + (knee - spot).normalized * rim, word, side)); }
            static void Bar(SeaPen pen, Vector2 a, Vector2 b, float w, Color c, float o) { var d = b - a; pen.Stroke(a.x, a.y, d.magnitude, w, c, o, Mathf.Atan2(d.y, d.x)); }
            protected override void Paint(SeaPen pen)
            {
                for (int pass = 0; pass < 2; pass++) foreach (var (a, b, side) in _l) { var c = pass == 0 ? new Color(0.03f, 0.03f, 0.03f) : SeaPaint.Amber; float w = pass == 0 ? 9 : 4, o = pass == 0 ? 0.75f : 1; Vector2 knee = side == 0 ? new Vector2(b.x, b.y) : new Vector2(b.x - side * 34, b.y); Bar(pen, a, knee, w, c, o); if (side != 0) Bar(pen, knee, b, w, c, o); pen.Disc(a.x, a.y, pass == 0 ? 11 : 7.5f, c, o); if (side != 0) pen.Disc(knee.x, knee.y, w * 0.5f, c, o); }
            }
        }

        void List(InputDeviceKind d)
        {
            bool touch = d == InputDeviceKind.Touch; var all = new List<(PlayerAction[] keys, string what)>
            {
                (new[] { PlayerAction.Move }, touch ? "Drive: left thumb" : "Drive"), (new[] { PlayerAction.Aim }, touch ? "Aim: right thumb" : "Aim"), (new[] { PlayerAction.Primary }, touch ? "Main gun: push past the ring" : "Main gun"), (new[] { PlayerAction.Secondary }, "Second weapon"), (new[] { PlayerAction.Ability }, "Rig's special"), (new[] { PlayerAction.DeckGun }, "Deck gun"), (new[] { PlayerAction.Order }, "Squad order"),
                touch ? (new[] { PlayerAction.Slot1 }, "Change rig: tap its float") : (new[] { PlayerAction.SwapPrev, PlayerAction.SwapNext }, "Change rig"), (new[] { PlayerAction.Peek }, touch ? "See everything: two fingers" : "Hold to see everything"), (new[] { PlayerAction.Pause }, "Pause")
            };
            if (!touch) all.Insert(8, (new[] { PlayerAction.Slot1, PlayerAction.Slot2, PlayerAction.Slot3, PlayerAction.Slot4 }, "Pick a rig")); int rows = (all.Count + 1) / 2; float step = Mathf.Min(116, (_h - _top - 130) / rows), glyph = Mathf.Min(76, step - 12), col = touch ? Mathf.Min(860, (_w - 160) * 0.5f) : glyph * 2.4f + Mathf.Min(480, _w * 0.26f);
            for (int i = 0; i < all.Count; i++) { bool right = i >= rows; float x = 116 + (right ? col : 0), y = _top + 4 + i % rows * step, keys = glyph * (touch ? 1.3f : right ? 4.4f : 2.4f); var g = new VisualElement { pickingMode = PickingMode.Ignore }; g.style.position = Position.Absolute; g.style.left = x; g.style.top = y; g.style.width = keys; g.style.flexDirection = FlexDirection.Row; if (!touch) g.style.justifyContent = Justify.FlexEnd; foreach (var k in all[i].keys) g.Add(new ControlGlyph(k, glyph, d)); _page.Add(g); var n = new SeaWord(all[i].what, _w < 1500 ? 42 : 50); n.At(x + keys + 24, y + glyph * 0.5f - n.TextHeight * 0.5f); _page.Add(n); }
        }
    }
}
