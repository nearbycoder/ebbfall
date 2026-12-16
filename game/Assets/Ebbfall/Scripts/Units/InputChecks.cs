using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.LowLevel;

namespace Ebbfall.Dev
{
    /// <summary>Plays the real input path with made-up devices: keyboard and mouse, then a gamepad. Part of sandbox -stage 10.</summary>
    class InputChecks
    {
        readonly CombatChecks _c; Keyboard _kb; Mouse _ms; Gamepad _gp; bool _ownKb, _ownMs, _ownGp; Vector2 _mouse;
        public InputChecks(CombatChecks c) { _c = c; }

        void Keys(params Key[] k) => InputSystem.QueueStateEvent(_kb, new KeyboardState(k));
        void Click(bool left, bool right = false) { var s = new MouseState { position = _mouse }; if (left) s = s.WithButton(MouseButton.Left); if (right) s = s.WithButton(MouseButton.Right); InputSystem.QueueStateEvent(_ms, s); }
        IEnumerator Tap(Key k) { Keys(k); yield return null; yield return null; Keys(); yield return null; yield return null; }
        IEnumerator Tap(GamepadButton b) { InputSystem.QueueStateEvent(_gp, new GamepadState().WithButton(b)); yield return null; yield return null; InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return null; yield return null; }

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
            rig.Position = at; rig.Velocity = Vector2.zero; yield return null; hp = foe.Hp; Vector2 sloppy = Proj.Dir(Proj.Heading(foe.Position - rig.Position) + 11); onTarget = false; for (float t = 0; t < 2; t += Time.deltaTime) { InputSystem.QueueStateEvent(_gp, new GamepadState { rightStick = sloppy, rightTrigger = 1 }); yield return null; onTarget |= sq.AimTarget == foe; } InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return null;
            _c.Check("aim assist", onTarget && foe.Hp < hp, $"stick held 11 degrees wide, locked {onTarget}, {hp - foe.Hp:0} damage in 2 s"); for (float t = 0; t < 15 && rig.AbilityReadyIn > 0; t += Time.deltaTime) yield return null; yield return Tap(GamepadButton.South); _c.Check("pad ability", rig.AbilityReadyIn > 0, $"cooldown {rig.AbilityReadyIn:0.0} s");
            if (sq.Rigs.Count > 1) { yield return Tap(GamepadButton.RightShoulder); bool a = sq.Active == sq.InSlot(1); yield return Tap(GamepadButton.DpadUp); _c.Check("pad swap", a && sq.Active == sq.InSlot(0), "RB, then d-pad up"); } o = sq.Order; yield return Tap(GamepadButton.North); _c.Check("pad order", sq.Order != o, o + " to " + sq.Order);

            if (_ownGp) InputSystem.RemoveDevice(_gp); if (_ownMs) InputSystem.RemoveDevice(_ms); if (_ownKb) InputSystem.RemoveDevice(_kb); InputSystem.settings.backgroundBehavior = bg; sq.InputEnabled = false; sq.ControlOverride = old; if (bot != null) bot.enabled = botOn; yield return _c.Clean();
        }
    }
}
