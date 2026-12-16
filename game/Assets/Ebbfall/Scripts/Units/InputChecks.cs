using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.LowLevel;

namespace Ebbfall.Dev
{
    /// <summary>Plays the real input path with made-up devices: keyboard and mouse, a controller, then thumbs on a touch screen. Part of sandbox -stage 10.</summary>
    class InputChecks
    {
        readonly CombatChecks _c; Keyboard _kb; Mouse _ms; Gamepad _gp; Touchscreen _ts; int _finger; bool _ownKb, _ownMs, _ownGp, _ownTs; Vector2 _mouse;
        public InputChecks(CombatChecks c) { _c = c; }

        void Keys(params Key[] k) => InputSystem.QueueStateEvent(_kb, new KeyboardState(k));
        void Click(bool left, bool right = false) { var s = new MouseState { position = _mouse }; if (left) s = s.WithButton(MouseButton.Left); if (right) s = s.WithButton(MouseButton.Right); InputSystem.QueueStateEvent(_ms, s); }
        IEnumerator Tap(Key k) { Keys(k); yield return null; yield return null; Keys(); yield return null; yield return null; }
        IEnumerator Tap(GamepadButton b) { InputSystem.QueueStateEvent(_gp, new GamepadState().WithButton(b)); yield return null; yield return null; InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return null; yield return null; }

        void Touch(int id, UnityEngine.InputSystem.TouchPhase phase, Vector2 at, Vector2 from) => InputSystem.QueueStateEvent(_ts, new TouchState { touchId = id, phase = phase, position = at, startPosition = from });
        IEnumerator Press(TouchInput.Button b) { int id = ++_finger; Touch(id, UnityEngine.InputSystem.TouchPhase.Began, b.Center, b.Center); yield return null; yield return null; Touch(id, UnityEngine.InputSystem.TouchPhase.Ended, b.Center, b.Center); yield return null; yield return null; }

        /// <summary>Dashes and deck guns shove the target about, sometimes out of reach, so it goes back before each aiming check.</summary>
        static void Home(Unit foe, Vector2 at, Vector2 dir) { foe.Position = at + dir * 7; foe.Velocity = Vector2.zero; }
        static string State(SquadController sq, Unit rig, Unit foe) => $"target {Vector2.Distance(rig.Position, foe.Position):0.0} away, in sight {Perception.LineClear(rig.Pos, foe.Pos)}, hidden {foe.Hidden}, targetable {foe.IsTargetable}, driving {sq.Active?.Def.Id}, smoke {World.I.Nav.IsInSmoke(foe.Pos) || World.I.Nav.IsInSmoke(rig.Pos)}, aiming at {sq.AimTarget?.Def.Id ?? "nothing"}, controller {PlayerInput.UsingGamepad}, stick {PlayerInput.Stick}";
        public IEnumerator Run(Vector2 at, Vector2 dir)
        {
            var sq = SquadController.I; var bot = Object.FindAnyObjectByType<Autopilot>(); bool botOn = bot != null && bot.enabled; if (bot != null) bot.enabled = false; var old = sq.ControlOverride; sq.ControlOverride = null; sq.InputEnabled = true; var bg = InputSystem.settings.backgroundBehavior; InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            _ownKb = Keyboard.current == null; _kb = Keyboard.current ?? InputSystem.AddDevice<Keyboard>(); _ownMs = Mouse.current == null; _ms = Mouse.current ?? InputSystem.AddDevice<Mouse>();
            var rig = sq.InSlot(0); sq.SetActive(rig); foreach (var r in sq.Rigs) { r.HoldFire = r.Frozen = false; r.Position = at - dir * (4 * sq.Rigs.IndexOf(r)); r.Velocity = Vector2.zero; } yield return null;

            // ---- keyboard and mouse
            Vector2 from = rig.Position; bool horizontal = Mathf.Abs(dir.x) > Mathf.Abs(dir.y); Key drive = horizontal ? (dir.x > 0 ? Key.D : Key.A) : dir.y > 0 ? Key.W : Key.S; Vector2 want = horizontal ? new Vector2(Mathf.Sign(dir.x), 0) : new Vector2(0, Mathf.Sign(dir.y));
            Keys(drive); yield return new WaitForSeconds(0.9f); float went = Vector2.Dot(rig.Position - from, want); _c.Check("keyboard drive", went > 2, $"{drive} for 0.9 s moved the {rig.Def.Name} {went:0.0} units"); Keys(); yield return null;
            rig.Position = at; rig.Velocity = Vector2.zero; var foe = _c.Dummy(at + dir * 7, 0); yield return new WaitForSeconds(0.6f); float hp = foe.Hp; bool onTarget = false;
            for (float t = 0; t < 1.6f; t += Time.deltaTime) { Vector3 s = CameraRig.I.Cam.WorldToScreenPoint(Proj.Lift(foe.Position, 0.45f)); _mouse = new Vector2(s.x, s.y); Click(true); yield return null; onTarget |= sq.AimTarget == foe; }
            Click(false); yield return null; _c.Check("mouse aim and fire", onTarget && foe.Hp < hp, $"crosshair on target {onTarget}, {hp - foe.Hp:0} damage in 1.6 s"); _c.Check("keyboard glyphs", !PlayerInput.UsingGamepad && PlayerInput.Glyph(PlayerAction.Ability) == "SPACE", PlayerInput.Device + " " + PlayerInput.Glyph(PlayerAction.Ability));
            hp = foe.Hp; yield return new WaitForSeconds(1.2f); hp = foe.Hp; Click(false, true); yield return new WaitForSeconds(1.8f); Click(false); yield return null; _c.Check("right click", foe.Hp < hp || rig.SecondaryReady01 < 1, $"secondary dealt {hp - foe.Hp:0}");
            for (float t = 0; t < 15 && rig.AbilityReadyIn > 0; t += Time.deltaTime) yield return null; yield return Tap(Key.Space); _c.Check("space", rig.AbilityReadyIn > 0, $"{rig.Def.Ability} on cooldown {rig.AbilityReadyIn:0.0} s");
            if (sq.Rigs.Count > 1)
            {
                yield return Tap(Key.E); var second = sq.Active; yield return Tap(Key.Q); var back = sq.Active; yield return Tap(Key.Digit2); var direct = sq.Active; yield return Tap(Key.Digit1);
                _c.Check("swap keys", second == sq.InSlot(1) && back == sq.InSlot(0) && direct == sq.InSlot(1) && sq.Active == sq.InSlot(0), "E, Q, 2, 1");
            }
            var o = sq.Order; yield return Tap(Key.F); _c.Check("order key", sq.Order != o, o + " to " + sq.Order); sq.SetOrder(SquadOrder.Hold); int had = sq.DeckGunCharges; if (had < 1) sq.SetDeckGunCharges(had = 1); yield return Tap(Key.X); _c.Check("deck gun key", sq.DeckGunCharges == had - 1, $"{had} to {sq.DeckGunCharges} charges");
            yield return Tap(Key.Escape); bool paused = Game.I.Paused; float guard = Time.realtimeSinceStartup + 0.6f; while (Time.realtimeSinceStartup < guard) yield return null; yield return Tap(Key.Escape); guard = Time.realtimeSinceStartup + 0.4f; while (Time.realtimeSinceStartup < guard) yield return null; _c.Check("pause key", paused && !Game.I.Paused, $"paused {paused}, resumed {!Game.I.Paused}"); if (Game.I.Paused) Game.I.SetPaused(false);

            // ---- gamepad
            _ownGp = Gamepad.current == null; _gp = Gamepad.current ?? InputSystem.AddDevice<Gamepad>(); yield return null; rig = sq.Active; foreach (var r in sq.Rigs) if (r != rig) r.Position = at - dir * (4 * sq.Rigs.IndexOf(r) + 4); rig.Position = at; rig.Velocity = Vector2.zero; yield return null; from = rig.Position;
            InputSystem.QueueStateEvent(_gp, new GamepadState { leftStick = dir }); yield return new WaitForSeconds(0.6f); went = Vector2.Dot(rig.Position - from, dir); InputSystem.QueueStateEvent(_gp, new GamepadState()); _c.Check("stick drive", went > 1 && PlayerInput.UsingGamepad, $"left stick for 0.6 s moved it {went:0.0} units, device {PlayerInput.Device}"); _c.Check("pad glyphs", PlayerInput.Glyph(PlayerAction.Ability) == "A" && PlayerInput.Glyph(PlayerAction.Primary) == "RT", PlayerInput.Glyph(PlayerAction.Ability) + " " + PlayerInput.Glyph(PlayerAction.Primary));
            rig.Position = at; rig.Velocity = Vector2.zero; Home(foe, at, dir); yield return null; hp = foe.Hp; Vector2 sloppy = Proj.Dir(Proj.Heading(foe.Position - rig.Position) + 11); onTarget = false; for (float t = 0; t < 2; t += Time.deltaTime) { InputSystem.QueueStateEvent(_gp, new GamepadState { rightStick = sloppy, rightTrigger = 1 }); yield return null; onTarget |= sq.AimTarget == foe; } InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return null;
            _c.Check("aim assist", onTarget && foe.Hp < hp, $"stick held 11 degrees wide, locked {onTarget}, {hp - foe.Hp:0} damage in 2 s; {State(sq, rig, foe)}"); for (float t = 0; t < 15 && rig.AbilityReadyIn > 0; t += Time.deltaTime) yield return null; yield return Tap(GamepadButton.South); _c.Check("pad ability", rig.AbilityReadyIn > 0, $"cooldown {rig.AbilityReadyIn:0.0} s");
            if (sq.Rigs.Count > 1) { yield return Tap(GamepadButton.RightShoulder); bool a = sq.Active == sq.InSlot(1); yield return Tap(GamepadButton.DpadUp); _c.Check("pad swap", a && sq.Active == sq.InSlot(0), "RB, then d-pad up"); } o = sq.Order; yield return Tap(GamepadButton.North); _c.Check("pad order", sq.Order != o, o + " to " + sq.Order);

            // ---- thumbs
            _ownTs = Touchscreen.current == null; _ts = Touchscreen.current ?? InputSystem.AddDevice<Touchscreen>(); rig = sq.Active; foreach (var r in sq.Rigs) if (r != rig) r.Position = at - dir * (4 * sq.Rigs.IndexOf(r) + 4); rig.Position = at; rig.Velocity = Vector2.zero; yield return null; from = rig.Position;
            const UnityEngine.InputSystem.TouchPhase Began = UnityEngine.InputSystem.TouchPhase.Began, Moved = UnityEngine.InputSystem.TouchPhase.Moved, Ended = UnityEngine.InputSystem.TouchPhase.Ended; Vector2 left = new Vector2(TouchInput.View.x * 0.22f, TouchInput.View.y * 0.30f), right = new Vector2(TouchInput.View.x * 0.60f, TouchInput.View.y * 0.80f);
            int one = ++_finger; Touch(one, Began, left, left); yield return null; yield return null; _c.Check("touch is noticed", PlayerInput.UsingTouch, "device " + PlayerInput.Device); Touch(one, Moved, left + dir * TouchInput.Ring, left); yield return new WaitForSeconds(0.6f); went = Vector2.Dot(rig.Position - from, dir); _c.Check("thumb drive", went > 1, $"left thumb for 0.6 s moved it {went:0.0} units");
            int two = ++_finger; Touch(two, Began, left * 0.6f, left * 0.6f); yield return null; yield return null; bool peek = PlayerInput.Peek; Touch(two, Ended, left * 0.6f, left * 0.6f); yield return null; yield return null; _c.Check("second finger", peek && !PlayerInput.Peek, $"see everything {peek}, then {PlayerInput.Peek}"); Touch(one, Ended, left, left); yield return null; yield return null; _c.Check("thumb lifts", PlayerInput.Move == Vector2.zero, "move " + PlayerInput.Move);
            rig.Position = at; rig.Velocity = Vector2.zero; Home(foe, at, dir); yield return null; hp = foe.Hp; sloppy = Proj.Dir(Proj.Heading(foe.Position - rig.Position) + 14); int three = ++_finger; Touch(three, Began, right, right); yield return null; Touch(three, Moved, right + sloppy * TouchInput.Ring * 0.5f, right); yield return new WaitForSeconds(0.4f); bool held = PlayerInput.Primary; float before = foe.Hp; onTarget = false;
            Touch(three, Moved, right + sloppy * TouchInput.Ring, right); for (float t = 0; t < 2; t += Time.deltaTime) { yield return null; onTarget |= sq.AimTarget == foe; } bool fired = PlayerInput.Primary; Touch(three, Ended, right, right); yield return null; yield return null; _c.Check("thumb aim and fire", !held && fired && onTarget && foe.Hp < before, $"half out holds fire {!held}, past the ring fires {fired}, locked {onTarget}, {before - foe.Hp:0} damage in 2 s");
            for (float t = 0; t < 15 && rig.AbilityReadyIn > 0; t += Time.deltaTime) yield return null; yield return Press(TouchInput.Ability); _c.Check("touch A", rig.AbilityReadyIn > 0, $"cooldown {rig.AbilityReadyIn:0.0} s"); if (sq.Rigs.Count > 1) { o = sq.Order; yield return Press(TouchInput.Order); _c.Check("touch Y", sq.Order != o, o + " to " + sq.Order); }
            sq.SetDeckGunCharges(1); yield return null; yield return null; yield return Press(TouchInput.DeckGun); yield return null; _c.Check("touch X", sq.DeckGunCharges == 0 && !TouchInput.DeckGun.Usable, $"{sq.DeckGunCharges} shells left, button there {TouchInput.DeckGun.Usable}"); yield return new WaitForSeconds(6);   // let the shell land before the gun tests that follow
            yield return Press(TouchInput.Pause); paused = Game.I.Paused; _c.Check("touch menu", paused, "paused " + paused); if (Game.I.Paused) Game.I.SetPaused(false); yield return null; InputSystem.QueueStateEvent(_gp, new GamepadState().WithButton(GamepadButton.LeftShoulder)); yield return null; yield return null; InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return null; _c.Check("changes over", PlayerInput.UsingGamepad && ControlArt.Get(PlayerAction.Ability) == ControlArt.Get("pad_a"), "device " + PlayerInput.Device); Keys(Key.LeftShift); yield return null; yield return null; Keys(); yield return null; _c.Check("and back", PlayerInput.Device == InputDeviceKind.Keyboard && ControlArt.Get(PlayerAction.Ability) == ControlArt.Get("key_space"), "device " + PlayerInput.Device);

            if (_ownTs) InputSystem.RemoveDevice(_ts); if (_ownGp) InputSystem.RemoveDevice(_gp); if (_ownMs) InputSystem.RemoveDevice(_ms); if (_ownKb) InputSystem.RemoveDevice(_kb); InputSystem.settings.backgroundBehavior = bg; sq.InputEnabled = false; sq.ControlOverride = old; if (bot != null) bot.enabled = botOn; yield return _c.Clean();
        }
    }
}
