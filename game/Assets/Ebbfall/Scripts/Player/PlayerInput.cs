using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Ebbfall
{
    public enum InputDeviceKind { Keyboard, Gamepad, Touch }
    public enum PlayerAction { Move, Aim, Primary, Secondary, Ability, Slot1, Slot2, Slot3, Slot4, SwapPrev, SwapNext, Order, DeckGun, Pause, Peek, Confirm, Back }

    /// <summary>
    /// Reads the keyboard and mouse, the controller and the touch screen directly. <see cref="Sense"/> runs every frame, in menus too, and keeps track of
    /// which of them the player is using so prompts show the right buttons; <see cref="Poll"/> is called by SquadController while a rig is being driven.
    /// </summary>
    public static class PlayerInput
    {
        public static InputDeviceKind Device { get; private set; } = InputDeviceKind.Keyboard;
        public static bool UsingGamepad => Device == InputDeviceKind.Gamepad;
        public static bool UsingTouch => Device == InputDeviceKind.Touch;
        /// <summary>Aiming with a stick or a thumb rather than a pointer.</summary>
        public static bool UsingStick => Device != InputDeviceKind.Keyboard;
        public static event Action<InputDeviceKind> DeviceChanged;

        public static Vector2 Move { get; private set; }
        /// <summary>Right stick, after dead zone. Zero on mouse.</summary>
        public static Vector2 Stick { get; private set; }
        public static Vector2 MousePixels { get; private set; }
        public static bool Primary { get; private set; }
        public static bool Secondary { get; private set; }
        public static bool AbilityDown { get; private set; }
        public static bool OrderDown { get; private set; }
        public static bool DeckGunDown { get; private set; }
        public static bool PauseDown { get; private set; }
        /// <summary>"See everything" is being held: Tab, View, or a second finger.</summary>
        public static bool Peek { get; private set; }
        /// <summary>-1, 0 or +1 this frame.</summary>
        public static int Swap { get; private set; }
        /// <summary>0..3 when a direct slot key was pressed this frame, otherwise -1.</summary>
        public static int Slot { get; private set; } = -1;
        static Vector2 _lastMouse; static float _touched = -99; static int _sensed = -1;

        /// <summary>Start with the right pictures: a phone has no keyboard to show.</summary>
        internal static void Begin()
        {
            if (Application.isMobilePlatform) SetDevice(InputDeviceKind.Touch); string d = UiArgs.Get("device"); if (d == null) return; Forced = d == "touch" ? InputDeviceKind.Touch : d == "pad" ? InputDeviceKind.Gamepad : InputDeviceKind.Keyboard; SetDevice(Forced.Value);
        }
        /// <summary>Screenshots and tests: -device touch, pad or key shows that device's controls whatever is plugged in.</summary>
        internal static InputDeviceKind? Forced { get; private set; }

        /// <summary>Find out what the player is holding. Once per frame; a second call in the same frame does nothing.</summary>
        public static void Sense(bool playing)
        {
            if (_sensed == Time.frameCount || Forced.HasValue) return; _sensed = Time.frameCount; TouchInput.Read(playing); var kb = Keyboard.current; var ms = Mouse.current; var gp = Gamepad.current; float now = Time.unscaledTime; if (TouchInput.Any) _touched = now;
            bool pad = gp != null && (Dead(gp.leftStick.ReadValue(), 0.25f) != Vector2.zero || Dead(gp.rightStick.ReadValue(), 0.25f) != Vector2.zero || gp.rightTrigger.ReadValue() > 0.35f || gp.leftTrigger.ReadValue() > 0.35f || gp.dpad.ReadValue() != Vector2.zero
                || gp.buttonSouth.isPressed || gp.buttonEast.isPressed || gp.buttonWest.isPressed || gp.buttonNorth.isPressed || gp.leftShoulder.isPressed || gp.rightShoulder.isPressed || gp.startButton.isPressed || gp.selectButton.isPressed);
            bool desk = kb != null && kb.anyKey.wasPressedThisFrame && !Phone.BackKey(kb);
            // Browsers follow a tap with a pretend mouse click, so the mouse is not believed until a moment after the last finger has gone.
            if (ms != null) { Vector2 p = ms.position.ReadValue(); if (now - _touched > 1) desk |= ms.leftButton.wasPressedThisFrame || ms.rightButton.wasPressedThisFrame || (p - _lastMouse).sqrMagnitude > 16; _lastMouse = p; }
            var want = TouchInput.Any ? InputDeviceKind.Touch : pad ? InputDeviceKind.Gamepad : desk ? InputDeviceKind.Keyboard : Device; if (want != Device) SetDevice(want);
        }

        public static void Poll()
        {
            Sense(true); var kb = Keyboard.current; var ms = Mouse.current; var gp = Gamepad.current; bool lefty = SaveSystem.Data.Settings.SwapSticks;
            Move = Vector2.zero; Stick = Vector2.zero; Primary = Secondary = AbilityDown = OrderDown = DeckGunDown = PauseDown = Peek = false; Swap = 0; Slot = -1;
            if (kb != null)
            {
                Vector2 m = Vector2.zero;
                if (kb.wKey.isPressed || kb.upArrowKey.isPressed) m.y += 1; if (kb.sKey.isPressed || kb.downArrowKey.isPressed) m.y -= 1;
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) m.x -= 1; if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) m.x += 1;
                Move = m.sqrMagnitude > 1 ? m.normalized : m;
                AbilityDown = kb.spaceKey.wasPressedThisFrame; OrderDown = kb.fKey.wasPressedThisFrame; DeckGunDown = kb.xKey.wasPressedThisFrame; Peek = kb.tabKey.isPressed;
                PauseDown = kb.escapeKey.wasPressedThisFrame || kb.pKey.wasPressedThisFrame;
                if (kb.qKey.wasPressedThisFrame) Swap = -1; if (kb.eKey.wasPressedThisFrame) Swap = 1;
                if (Down(kb.digit1Key, kb.numpad1Key)) Slot = 0; else if (Down(kb.digit2Key, kb.numpad2Key)) Slot = 1; else if (Down(kb.digit3Key, kb.numpad3Key)) Slot = 2; else if (Down(kb.digit4Key, kb.numpad4Key)) Slot = 3;
            }
            if (ms != null && !UsingTouch) { MousePixels = ms.position.ReadValue(); Primary |= ms.leftButton.isPressed; Secondary |= ms.rightButton.isPressed; }
            if (gp != null)
            {
                Vector2 l = Dead(gp.leftStick.ReadValue(), 0.16f), r = Dead(gp.rightStick.ReadValue(), 0.22f); if (lefty) (l, r) = (r, l);
                if (l != Vector2.zero) Move = l; Stick = r; Primary |= gp.rightTrigger.ReadValue() > 0.35f; Secondary |= gp.leftTrigger.ReadValue() > 0.35f;
                AbilityDown |= gp.buttonSouth.wasPressedThisFrame; OrderDown |= gp.buttonNorth.wasPressedThisFrame; DeckGunDown |= gp.buttonWest.wasPressedThisFrame; PauseDown |= gp.startButton.wasPressedThisFrame; Peek |= gp.selectButton.isPressed;
                if (gp.leftShoulder.wasPressedThisFrame) Swap = -1; if (gp.rightShoulder.wasPressedThisFrame) Swap = 1;
                if (gp.dpad.up.wasPressedThisFrame) Slot = 0; else if (gp.dpad.right.wasPressedThisFrame) Slot = 1; else if (gp.dpad.down.wasPressedThisFrame) Slot = 2; else if (gp.dpad.left.wasPressedThisFrame) Slot = 3;
            }
            if (UsingTouch)
            {
                Vector2 l = Dead(TouchInput.Drive.Push, 0.14f), r = Dead(TouchInput.Aim.Push, 0.16f); if (l != Vector2.zero) Move = l; if (r != Vector2.zero) Stick = r;
                Primary |= TouchInput.Firing; Secondary |= TouchInput.Second.Held; AbilityDown |= TouchInput.Ability.Down; OrderDown |= TouchInput.Order.Down; DeckGunDown |= TouchInput.DeckGun.Down; PauseDown |= TouchInput.Pause.Down; Peek |= TouchInput.Peek;
            }
        }
        static bool Down(KeyControl a, KeyControl b) => a.wasPressedThisFrame || b.wasPressedThisFrame;
        static Vector2 Dead(Vector2 v, float dz) { float m = v.magnitude; return m < dz ? Vector2.zero : v / m * Mathf.Clamp01((m - dz) / (0.95f - dz)); }
        static void SetDevice(InputDeviceKind k) { Device = k; DeviceChanged?.Invoke(k); }

        /// <summary>The control's name in words, for logs, tests and screen readers. On screen always show its picture: <see cref="ControlArt"/>.</summary>
        public static string Glyph(PlayerAction a) => Glyph(a, Device);
        public static string Glyph(PlayerAction a, InputDeviceKind d)
        {
            string P(string key, string pad, string touch) => d == InputDeviceKind.Gamepad ? pad : d == InputDeviceKind.Touch ? touch : key;
            switch (a)
            {
                case PlayerAction.Move: return P("WASD", "LS", "LEFT THUMB");
                case PlayerAction.Aim: return P("MOUSE", "RS", "RIGHT THUMB");
                case PlayerAction.Primary: return P("LMB", "RT", "RIGHT THUMB");
                case PlayerAction.Secondary: return P("RMB", "LT", "LT");
                case PlayerAction.Ability: return P("SPACE", "A", "A");
                case PlayerAction.Slot1: return P("1", "D-UP", "TAP");
                case PlayerAction.Slot2: return P("2", "D-RIGHT", "TAP");
                case PlayerAction.Slot3: return P("3", "D-DOWN", "TAP");
                case PlayerAction.Slot4: return P("4", "D-LEFT", "TAP");
                case PlayerAction.SwapPrev: return P("Q", "LB", "TAP");
                case PlayerAction.SwapNext: return P("E", "RB", "TAP");
                case PlayerAction.Order: return P("F", "Y", "Y");
                case PlayerAction.DeckGun: return P("X", "X", "X");
                case PlayerAction.Peek: return P("TAB", "VIEW", "TWO FINGERS");
                case PlayerAction.Confirm: return P("ENTER", "A", "TAP");
                case PlayerAction.Back: return P("ESC", "B", "B");
                default: return P("ESC", "MENU", "MENU");
            }
        }
        /// <summary>Forget every press; used when a mission is torn down so stale presses are not replayed.</summary>
        public static void Flush() { Primary = Secondary = AbilityDown = OrderDown = DeckGunDown = PauseDown = Peek = false; Move = Stick = Vector2.zero; Swap = 0; Slot = -1; TouchInput.Release(); }
    }
}
