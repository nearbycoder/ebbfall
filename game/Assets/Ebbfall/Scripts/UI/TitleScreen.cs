using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Title page. The sea is the interface: the waterline is the cursor, a bell buoy lights the chosen word and the rest glow under water. Pages opened
    /// on it (settings, sea state) use the same sea. Leave it alone for a while and the tide goes out; knock the buoy and it rings.
    /// </summary>
    public class TitleScreen : UiScreen
    {
        SeaMenu _menu; SeaWord _mark; VisualElement _deck, _knock, _foot; Gull _gull; float _t, _idle, _show, _lift; bool _sunk, _out; int _last;
        protected override void Build()
        {
            if (!Again) { _t = 0; _last = 0; _sunk = false; } _idle = 0; _out = false; _show = 1; int done = 0; foreach (var m in UiData.Campaign) if (Save.Record(m.Id) != null) done++; var half = Game.Waiting; bool started = done > 0 || half != null; var next = UiData.NextMission(); float h = Host.Size.y;
            Water = new SeaTide { Behind = Ui.TitleArt, PictureAbove = true, Dusk = 0.86f, Waves = 8, Pace = Again ? 0.06f : 0.028f, Zoom = 1.05f }; Water.Jump(Again ? 0.5f : 1.2f); Root.Add(Water); Root.Add(_deck = Ui.Layer());
            _mark = new SeaWord("EBBFALL", 306) { Wet = true, Wear = 1 }; _mark.At(108, h * 0.225f - _mark.TextHeight * 0.5f); _deck.Add(_mark);

            // A browser tab and an iPhone app are closed from outside; Apple wants no Quit in an app.
            bool quit = !(Application.platform is RuntimePlatform.WebGLPlayer or RuntimePlatform.IPhonePlayer); int rows = quit ? 6 : 5; if (!started) rows--; if (half != null) rows++; float top = h * (rows > 6 ? 0.41f : 0.445f), row = Mathf.Min(106, (h - top - 26) / rows); _menu = new SeaMenu(Water, Mathf.Min(84, row * 0.80f), row); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = top; _deck.Add(_menu); _deck.Add(_menu.Buoy);
            // With the first choice lit the water stands right on the horizon of the picture.
            float line = top + row * 0.5f + Mathf.Min(84, row * 0.80f) * 0.63f, slack = Water.Slack - 8; _lift = Mathf.Clamp(line - Water.PictureY(Ui.TitleHorizon), -slack, slack);
            // A job that is half done comes first; the chart is then the line below it.
            if (half != null) _menu.Add("Carry on", () => Go(Game.I.CarryOn), MissionCatalog.Get(half.Mission).Title + ": " + half.Label);
            if (started) _menu.Add(half != null ? "The chart" : "Continue", () => Go(() => Game.I.SetState(GameState.Campaign)), half != null ? "Every job so far, and the garage" : next != null ? "Next job: " + next.Title : "The sea is home");
            _menu.Add("New campaign", () => { if (started) Host.Push(new ConfirmOverlay("Start again?", "Your saved game goes to the bottom: every job, bell and upgrade, and all salvage. Settings stay.", "Start again", () => Host.Push(new DifficultyOverlay()), "Keep my game")); else Host.Push(new DifficultyOverlay()); }, started ? "Ten jobs, from the first morning" : "Ten jobs, one sea");
            _menu.Add("Tidewatch", () => Go(() => Game.I.OpenBriefing(MissionCatalog.Skirmish)), Save.SkirmishBest > 0 ? "Best wave " + Save.SkirmishBest : "Hold out against the tide");
            _menu.Add("Settings", () => Host.Push(new SettingsOverlay()), "Sound, picture, comfort, controls"); _menu.Add("Credits", () => Go(() => Game.I.SetState(GameState.Credits)), "Who made it, and what with");
            if (quit) _menu.Add("Quit", () => Go(Application.Quit), "The tide can wait"); _menu.Changed += i => _last = i; FirstFocus = _menu.Item(Mathf.Min(_last, _menu.Count - 1));
            _knock = new VisualElement(); _knock.style.position = Position.Absolute; _knock.style.width = 130; _knock.style.height = 190; _knock.RegisterCallback<PointerDownEvent>(e => { Ring(); e.StopPropagation(); }); _deck.Add(_knock);
            _gull = new Gull { Away = true, Scale = 0.9f, Sky = true }; _deck.Add(_gull); _deck.Add(_foot = Hints((PlayerAction.Confirm, "Select", Choose)));
        }
        static void Go(System.Action then) => Host.Wash(then);
        void Ring() { float x = _menu.Buoy.Where; _menu.Buoy.Knock(2.6f); Water.Splash(34, x); AudioDirector.PlayUi("bell_" + Random.Range(1, 4), 0.8f); }
        protected internal override void Covered(bool on) { _sunk = on; if (on) _menu.Release(); else if (!_out) { _menu.Hold(); Host.Focus(_menu.Item(_last)); } }
        protected internal override void Resized() => Rebuild();
        static bool Touched()
        {
            var kb = UnityEngine.InputSystem.Keyboard.current; var ms = UnityEngine.InputSystem.Mouse.current; var pad = UnityEngine.InputSystem.Gamepad.current; var ts = UnityEngine.InputSystem.Touchscreen.current;
            return kb != null && kb.anyKey.isPressed || ms != null && (ms.delta.ReadValue().sqrMagnitude > 1 || ms.leftButton.isPressed) || TouchInput.Any || ts != null && ts.primaryTouch.press.isPressed || pad != null && (pad.leftStick.ReadValue().sqrMagnitude > 0.1f || pad.buttonSouth.isPressed || pad.buttonEast.isPressed || pad.dpad.ReadValue() != Vector2.zero);
        }
        public override void Tick(float dt)
        {
            if (Water == null) return; _t += dt; float m = Sea.Motion; if (_t > 1.6f && !_out) Water.Pace = Sea.Ease(Water.Pace, 0.06f, 0.05f, dt); Water.Drift = new Vector2(Mathf.Sin(_t * 0.10f) * 16, Mathf.Cos(_t * 0.083f) * 7) * m + new Vector2(0, _lift); Water.Dusk = Sea.Ease(Water.Dusk, _out ? 0.35f : 0.86f, 0.02f, dt); Water.Warm.a = _menu.Buoy.Lamp * 0.5f * _show;
            if (!_sunk) { Water.Waves = Sea.Ease(Water.Waves, 8, 0.05f, dt); Water.Dim = Sea.Ease(Water.Dim, 0, 0.08f, dt); Water.Murk = Sea.Ease(Water.Murk, 1, 0.08f, dt); }
            // Nobody at the wheel: the tide goes out and shows the picture. The first touch only brings the sea back.
            _idle = _sunk || Touched() ? 0 : _idle + dt; bool away = _idle > 28; if (away != _out) { _out = away; _menu.SetEnabled(!away); if (away) { _menu.Release(); Water.Level = 0.02f; Water.Pace = 0.012f; } else { _menu.Hold(); Water.Pace = 0.05f; Water.Splash(40); Host.Focus(_menu.Item(_last)); } }
            if (_out) { _gull.Away = false; float a = _idle * 0.23f; _gull.Target = new Vector2(Host.Size.x * (0.78f + 0.13f * Mathf.Sin(a)), Host.Size.y * (0.22f + 0.08f * Mathf.Sin(a * 1.7f))); _gull.Circle = 90; } else _gull.Away = true;
            float want = _sunk || _out ? 0 : 1; if (_show != want) { _show = Mathf.MoveTowards(_show, want, dt * (_out ? 0.8f : 4)); _menu.style.opacity = _menu.Buoy.style.opacity = _foot.style.opacity = _show; _mark.style.opacity = _sunk || !_out ? _show : 1; Ui.Show(_deck, _show > 0 || _out); Ui.Move(_menu, 0, (1 - _show) * 46); }
            _knock.style.left = _menu.Buoy.Where - 65; _knock.style.top = _menu.Buoy.Y - 150;
        }
        public override void Advance() { if (!_out) Choose(); }
        /// <summary>There is nothing behind this page but the phone.</summary>
        public override bool Back() { if (Phone.BackKey(UnityEngine.InputSystem.Keyboard.current)) Phone.Leave(); return true; }
    }

    /// <summary>What the menus treat as the campaign. A seam so the demo harness can substitute its own list.</summary>
    public static class UiData
    {
        public static System.Collections.Generic.IReadOnlyList<MissionDef> Campaign => MissionCatalog.Campaign;
        /// <summary>First mission that is open but not finished, or null when all are done.</summary>
        public static MissionDef NextMission() { foreach (var m in Campaign) if (!SaveSystem.Data.IsComplete(m.Id) && IsOpen(m)) return m; return null; }
        public static bool IsOpen(MissionDef m) => MissionCatalog.IsUnlocked(m);
        public static MissionDef After(MissionDef m) { foreach (var p in Campaign) if (p.Number == m.Number + 1) return p; return null; }
        public static bool IsLast(MissionDef m) => !m.IsSkirmish && Campaign.Count > 0 && Campaign[Campaign.Count - 1].Id == m.Id;
        public static readonly string[] DifficultyNames = { "Calm", "Choppy", "Squall" };
    }
}
