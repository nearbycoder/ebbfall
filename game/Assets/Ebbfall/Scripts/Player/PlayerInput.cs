using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Ebbfall
{
    public enum InputDeviceKind { Keyboard, Gamepad }
    public enum PlayerAction { Move, Aim, Primary, Secondary, Ability, Slot1, Slot2, Slot3, Slot4, SwapPrev, SwapNext, Order, DeckGun, Pause }

    /// <summary>
    /// Reads the keyboard, mouse and gamepad directly. Keeps track of which one the player is using so the HUD can
    /// show the right glyphs. Polled once per frame by SquadController.
    /// </summary>
    public static class PlayerInput
    {
        public static InputDeviceKind Device { get; private set; } = InputDeviceKind.Keyboard;
        public static bool UsingGamepad => Device == InputDeviceKind.Gamepad;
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
        /// <summary>-1, 0 or +1 this frame.</summary>
        public static int Swap { get; private set; }
        /// <summary>0..3 when a direct slot key was pressed this frame, otherwise -1.</summary>
        public static int Slot { get; private set; } = -1;
        static Vector2 _lastMouse;

        public static void Poll()
        {
            var kb = Keyboard.current; var ms = Mouse.current; var gp = Gamepad.current;
            Move = Vector2.zero; Stick = Vector2.zero; Primary = Secondary = AbilityDown = OrderDown = DeckGunDown = PauseDown = false; Swap = 0; Slot = -1;
            bool desk = false;
            if (kb != null)
            {
                Vector2 m = Vector2.zero;
                if (kb.wKey.isPressed || kb.upArrowKey.isPressed) m.y += 1; if (kb.sKey.isPressed || kb.downArrowKey.isPressed) m.y -= 1;
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed) m.x -= 1; if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) m.x += 1;
                Move = m.sqrMagnitude > 1 ? m.normalized : m;
                AbilityDown = kb.spaceKey.wasPressedThisFrame; OrderDown = kb.fKey.wasPressedThisFrame; DeckGunDown = kb.xKey.wasPressedThisFrame;
                PauseDown = kb.escapeKey.wasPressedThisFrame || kb.pKey.wasPressedThisFrame;
                if (kb.qKey.wasPressedThisFrame) Swap = -1; if (kb.eKey.wasPressedThisFrame || kb.tabKey.wasPressedThisFrame) Swap = 1;
                if (Down(kb.digit1Key, kb.numpad1Key)) Slot = 0; else if (Down(kb.digit2Key, kb.numpad2Key)) Slot = 1; else if (Down(kb.digit3Key, kb.numpad3Key)) Slot = 2; else if (Down(kb.digit4Key, kb.numpad4Key)) Slot = 3;
                desk |= kb.anyKey.wasPressedThisFrame;
            }
            if (ms != null)
            {
                MousePixels = ms.position.ReadValue(); Primary |= ms.leftButton.isPressed; Secondary |= ms.rightButton.isPressed;
                desk |= ms.leftButton.wasPressedThisFrame || ms.rightButton.wasPressedThisFrame || (MousePixels - _lastMouse).sqrMagnitude > 16; _lastMouse = MousePixels;
            }
            bool pad = false;
            if (gp != null)
            {
                Vector2 l = Dead(gp.leftStick.ReadValue(), 0.16f), r = Dead(gp.rightStick.ReadValue(), 0.22f);
                bool rt = gp.rightTrigger.ReadValue() > 0.35f, lt = gp.leftTrigger.ReadValue() > 0.35f;
                pad = l != Vector2.zero || r != Vector2.zero || rt || lt || gp.buttonSouth.wasPressedThisFrame || gp.buttonNorth.wasPressedThisFrame || gp.buttonWest.wasPressedThisFrame || gp.buttonEast.wasPressedThisFrame
                    || gp.leftShoulder.wasPressedThisFrame || gp.rightShoulder.wasPressedThisFrame || gp.startButton.wasPressedThisFrame || gp.dpad.ReadValue() != Vector2.zero;
                if (l != Vector2.zero) Move = l; Stick = r; Primary |= rt; Secondary |= lt;
                AbilityDown |= gp.buttonSouth.wasPressedThisFrame; OrderDown |= gp.buttonNorth.wasPressedThisFrame; DeckGunDown |= gp.buttonWest.wasPressedThisFrame; PauseDown |= gp.startButton.wasPressedThisFrame;
                if (gp.leftShoulder.wasPressedThisFrame) Swap = -1; if (gp.rightShoulder.wasPressedThisFrame) Swap = 1;
                if (gp.dpad.up.wasPressedThisFrame) Slot = 0; else if (gp.dpad.right.wasPressedThisFrame) Slot = 1; else if (gp.dpad.down.wasPressedThisFrame) Slot = 2; else if (gp.dpad.left.wasPressedThisFrame) Slot = 3;
            }
            if (pad && Device != InputDeviceKind.Gamepad) SetDevice(InputDeviceKind.Gamepad);
            else if (!pad && desk && Device != InputDeviceKind.Keyboard) SetDevice(InputDeviceKind.Keyboard);
        }
        static bool Down(KeyControl a, KeyControl b) => a.wasPressedThisFrame || b.wasPressedThisFrame;
        static Vector2 Dead(Vector2 v, float dz) { float m = v.magnitude; return m < dz ? Vector2.zero : v / m * Mathf.Clamp01((m - dz) / (0.95f - dz)); }
        static void SetDevice(InputDeviceKind k) { Device = k; DeviceChanged?.Invoke(k); }

        /// <summary>Short label for the control bound to an action on the device in use, e.g. "SPACE" or "A".</summary>
        public static string Glyph(PlayerAction a) => Glyph(a, Device);
        public static string Glyph(PlayerAction a, InputDeviceKind d)
        {
            bool g = d == InputDeviceKind.Gamepad;
            switch (a)
            {
                case PlayerAction.Move: return g ? "LS" : "WASD";
                case PlayerAction.Aim: return g ? "RS" : "MOUSE";
                case PlayerAction.Primary: return g ? "RT" : "LMB";
                case PlayerAction.Secondary: return g ? "LT" : "RMB";
                case PlayerAction.Ability: return g ? "A" : "SPACE";
                case PlayerAction.Slot1: return g ? "D-UP" : "1";
                case PlayerAction.Slot2: return g ? "D-RIGHT" : "2";
                case PlayerAction.Slot3: return g ? "D-DOWN" : "3";
                case PlayerAction.Slot4: return g ? "D-LEFT" : "4";
                case PlayerAction.SwapPrev: return g ? "LB" : "Q";
                case PlayerAction.SwapNext: return g ? "RB" : "E";
                case PlayerAction.Order: return g ? "Y" : "F";
                case PlayerAction.DeckGun: return g ? "X" : "X";
                default: return g ? "START" : "ESC";
            }
        }
        /// <summary>Reset to keyboard; used when a mission is torn down so stale presses are not replayed.</summary>
        public static void Flush() { Primary = Secondary = AbilityDown = OrderDown = DeckGunDown = PauseDown = false; Move = Stick = Vector2.zero; Swap = 0; Slot = -1; }
    }
}
