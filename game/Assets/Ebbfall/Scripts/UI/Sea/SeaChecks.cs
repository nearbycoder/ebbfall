using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.UIElements;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Plays a menu and settings rows with made-up keyboard, mouse and gamepad, through the real input path. Run with -screen Title -ui check.
    /// Logs one SEACHECK line per test; a failed one is an error, so the harness counts it.
    /// </summary>
    class SeaChecks : UiScreen
    {
        SeaTide _tide; SeaMenu _menu; SoundingLine _a, _b; CleatSwitch _c, _d; int _acted = -1, _changed; Keyboard _kb; Mouse _ms; Gamepad _gp; int _failed;
        protected override void Build()
        {
            _tide = new SeaTide { Dusk = 0.6f }; _tide.Jump(0.2f); Root.Add(_tide); _menu = new SeaMenu(_tide); _menu.style.position = Position.Absolute; _menu.style.left = 100; _menu.style.top = 60; Root.Add(_menu); Root.Add(_menu.Buoy);
            for (int i = 0; i < 4; i++) { int n = i; _menu.Add("Word " + i, () => _acted = n); } var col = new VisualElement(); col.style.position = Position.Absolute; col.style.left = 100; col.style.top = 540; Root.Add(col);
            col.Add(_a = new SoundingLine("First", 0.5f, 0, 1, 0.1f, v => v.ToString("0.0"), v => _changed++)); col.Add(_b = new SoundingLine("Second", 0.5f, 0, 1, 0.1f, v => v.ToString("0.0"), v => _changed++)); col.Add(_c = new CleatSwitch("Third", true, v => _changed++)); col.Add(_d = new CleatSwitch("Fourth", false, v => _changed++)); FirstFocus = _menu.First; Host.StartCoroutine(Run());
        }
        public override bool Back() => true;
        void Check(string name, bool ok, string detail) { if (ok) Debug.Log("SEACHECK ok    " + name + ": " + detail); else { _failed++; Debug.LogError("SEACHECK FAIL  " + name + ": " + detail); } }
        string Focused() { var f = Root.focusController?.focusedElement; return f == _a ? "First" : f == _b ? "Second" : f == _c ? "Third" : f == _d ? "Fourth" : f == null ? "nothing" : _menu.Contains((VisualElement)f) ? "word " + _menu.Selected : f.GetType().Name; }
        static IEnumerator Frames(int n) { while (n-- > 0) yield return null; }
        IEnumerator Tap(Key k) { InputSystem.QueueStateEvent(_kb, new KeyboardState(k)); yield return Frames(3); InputSystem.QueueStateEvent(_kb, new KeyboardState()); yield return Frames(3); }
        IEnumerator Tap(GamepadButton b) { InputSystem.QueueStateEvent(_gp, new GamepadState().WithButton(b)); yield return Frames(3); InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return Frames(3); }
        Vector2 Screenwards(VisualElement e, float u = 0.5f, float v = 0.5f) { var r = e.worldBound; var pic = UiRoot.I.Panel.targetTexture; float w = pic != null ? pic.width : Screen.width, h = pic != null ? pic.height : Screen.height; return new Vector2((r.x + r.width * u) / Host.Size.x * w, Screen.height - (r.y + r.height * v) / Host.Size.y * h); }      // in the harness the interface is drawn into a picture of its own size
        IEnumerator Point(Vector2 at, bool down = false) { var s = new MouseState { position = at }; if (down) s = s.WithButton(UnityEngine.InputSystem.LowLevel.MouseButton.Left); InputSystem.QueueStateEvent(_ms, s); yield return Frames(3); }
        IEnumerator Run()
        {
            yield return new WaitForSeconds(1.2f); var bg = InputSystem.settings.backgroundBehavior; InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus; _kb = Keyboard.current ?? InputSystem.AddDevice<Keyboard>(); _ms = Mouse.current ?? InputSystem.AddDevice<Mouse>(); _gp = Gamepad.current ?? InputSystem.AddDevice<Gamepad>(); yield return Frames(4);
            // Keyboard
            _menu.First.Focus(); yield return Frames(2); yield return Tap(Key.DownArrow); yield return Tap(Key.DownArrow); Check("down, down", _menu.Selected == 2, "on " + Focused()); yield return Tap(Key.UpArrow); Check("up", _menu.Selected == 1, "on " + Focused()); yield return Tap(Key.Enter); Check("enter", _acted == 1, "acted " + _acted);
            yield return new WaitForSeconds(1.2f); float want = _menu.Item(1).worldBound.yMax, line = _tide.LineAt(300); Check("water follows", line > _menu.Item(1).worldBound.y && line < want + 30, $"water at {line:0}, word ends at {want:0}");
            _a.Focus(); yield return Frames(2); yield return Tap(Key.LeftArrow); Check("slider left", Mathf.Abs(_a.Value - 0.4f) < 0.01f && Focused() == "First", _a.Value + " on " + Focused()); yield return Tap(Key.DownArrow); yield return Tap(Key.RightArrow); Check("next slider, right", Mathf.Abs(_b.Value - 0.6f) < 0.01f, _b.Value + " on " + Focused());
            yield return Tap(Key.DownArrow); yield return Tap(Key.Enter); Check("enter flips a switch once", !_c.Value && Focused() == "Third", _c.Value + " on " + Focused()); yield return Tap(Key.DownArrow); Check("down after enter", Focused() == "Fourth", "on " + Focused()); yield return Tap(Key.RightArrow); Check("switch, right", _d.Value && Focused() == "Fourth", _d.Value + " on " + Focused());
            _changed = 0; yield return Tap(Key.Space); Check("space flips it back", !_d.Value && _changed == 1, _d.Value + ", " + _changed + " changes, on " + Focused());
            _a.Focus(); yield return Frames(2); yield return Tap(Key.UpArrow); Check("up into the menu", Focused() == "word 3", "on " + Focused()); _menu.First.Focus(); yield return Frames(2); yield return Tap(Key.UpArrow); Check("up from the top goes round", Focused() == "Fourth", "on " + Focused()); _menu.Item(1).Focus(); yield return Frames(2); yield return Tap(Key.RightArrow); Check("right has nowhere to go", Focused() == "word 1", "on " + Focused());
            // Mouse
            yield return Point(Screenwards(_menu.Item(3), 0.28f)); yield return Point(Screenwards(_menu.Item(3), 0.3f)); Check("pointing lights a word", _menu.Selected == 3 && Focused() == "word 3", "on " + Focused()); yield return Point(Screenwards(_menu.Item(0), 0.3f)); Check("pointing at another", _menu.Selected == 0, "on " + Focused());
            yield return Point(Screenwards(_menu.Item(2), 0.3f)); yield return Point(Screenwards(_menu.Item(2), 0.3f), true); yield return Point(Screenwards(_menu.Item(2), 0.3f)); Check("click acts", _acted == 2, "acted " + _acted);
            yield return Point(Screenwards(_c, 0.8f)); Check("pointing at a row", Focused() == "Third", "on " + Focused()); bool was = _c.Value; yield return Point(Screenwards(_c, 0.8f), true); yield return Point(Screenwards(_c, 0.8f)); Check("click flips a switch", _c.Value != was, _c.Value + "");
            yield return Point(Screenwards(_a.Track, _a.Value)); yield return Point(Screenwards(_a.Track, _a.Value), true); yield return Point(Screenwards(_a.Track, 0.6f), true); yield return Point(Screenwards(_a.Track, 0.8f), true); float drag = _a.Value; yield return Point(Screenwards(_a.Track, 0.8f)); Check("drag the lead", Mathf.Abs(drag - 0.8f) < 0.01f && Focused() == "First", drag + " on " + Focused());
            yield return Point(Screenwards(_a.Track, 0.2f)); Check("let go of it", Mathf.Abs(_a.Value - 0.8f) < 0.01f, _a.Value + ""); yield return Point(Screenwards(_a.Track, 0.3f), true); yield return Point(Screenwards(_a.Track, 0.3f)); Check("click on the line", Mathf.Abs(_a.Value - 0.3f) < 0.01f, _a.Value + "");
            // A page sliding under a resting mouse must not take the highlight.
            _menu.First.Focus(); yield return Frames(2); yield return Point(Screenwards(_a.Track, 0.3f)); Check("a resting mouse stays quiet", Focused() == "word 0", "on " + Focused());
            // Gamepad
            yield return Tap(GamepadButton.DpadDown); Check("pad down", _menu.Selected == 1 && UiRoot.UsingPad, "on " + Focused() + ", pad " + UiRoot.UsingPad); _acted = -1; yield return Tap(GamepadButton.South); Check("pad A", _acted == 1, "acted " + _acted);
            InputSystem.QueueStateEvent(_gp, new GamepadState { leftStick = new Vector2(0, -1) }); yield return Frames(3); InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return Frames(3); Check("pad stick", _menu.Selected == 2, "on " + Focused());
            InputSystem.settings.backgroundBehavior = bg; Debug.Log(_failed == 0 ? "SEACHECK all passed" : "SEACHECK " + _failed + " failed");
        }
    }
}
