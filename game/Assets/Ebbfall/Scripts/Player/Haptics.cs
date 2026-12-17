using UnityEngine;
using UnityEngine.InputSystem;
#if UNITY_WEBGL && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

namespace Ebbfall
{
    /// <summary>
    /// What the machine does to your hands: the gun's kick, hits on the hull, the ground jumping. Goes to the controller's motors, or to a phone's buzzer.
    /// Pushes do not add up; the strongest one wins and fades out.
    /// </summary>
    public static class Haptics
    {
        static float _low, _high, _left, _span; static bool _running; static int _shots; static Unit _rig; static float _quiet;
        static float Strength => Mathf.Clamp01(SaveSystem.Data.Settings.Vibration);

        /// <param name="low">Heavy motor, 0..1: engine, blasts.</param>
        /// <param name="high">Light motor, 0..1: guns, clicks.</param>
        public static void Push(float low, float high, float seconds)
        {
            float k = Strength; if (k <= 0 || PlayerInput.Device == InputDeviceKind.Keyboard) return; low *= k; high *= k; float now = _left > 0 && _span > 0 ? _left / _span : 0;
            if (low + high < (_low + _high) * now) return; _low = low; _high = high; _left = _span = Mathf.Max(0.03f, seconds); Send(low, high, seconds);
        }
        /// <summary>Call once per frame with real time.</summary>
        public static void Tick(float dt, bool playing)
        {
            if (!playing) { Stop(); _rig = null; return; } _quiet -= dt; Feel();
            if (_left <= 0) return; _left -= dt; if (_left <= 0) Stop(); else if (Gamepad.current != null && PlayerInput.UsingGamepad) { float f = _left / _span; Gamepad.current.SetMotorSpeeds(_low * f, _high * f); }
        }
        /// <summary>The main gun's recoil, felt through the counter that goes up with every shell.</summary>
        static void Feel()
        {
            var u = SquadController.I != null ? SquadController.I.Active : null; var p = u != null ? u.Primary : null; int shots = p != null ? p.Shots + (u.Secondary != null ? u.Secondary.Shots : 0) : 0; if (u != _rig || p == null) { _rig = u; _shots = shots; return; } if (shots == _shots) return; _shots = shots;
            // A cannon thumps; a machine gun only ticks, and not on every round.
            float hit = Mathf.Clamp01(p.Def.DamageAmount / 60f); if (hit < 0.25f && _quiet > 0) return; _quiet = 0.09f; Push(hit * 0.55f, 0.16f + hit * 0.5f, 0.07f + hit * 0.13f);
        }
        static void OnHit(Unit u, DamageInfo d) { if (SquadController.I == null || u != SquadController.I.Active) return; float k = Mathf.Clamp01(d.Amount / Mathf.Max(1, u.MaxHp) * 6); if (k > 0.05f) Push(0.25f + k * 0.65f, 0.12f + k * 0.3f, 0.10f + k * 0.25f); }
        static void OnGone(Unit u, DamageInfo d)
        {
            var me = SquadController.I != null ? SquadController.I.Active : null; if (u == me) { Push(1, 0.7f, 0.7f); return; } if (me == null) return; float far = Vector2.Distance(me.Position, u.Position); if (far < 14) Push(0.5f * (1 - far / 14), 0.1f, 0.25f);
        }
        public static void Hook() { GameEvents.UnitDamaged -= OnHit; GameEvents.UnitDamaged += OnHit; GameEvents.UnitDestroyed -= OnGone; GameEvents.UnitDestroyed += OnGone; }

        public static void Stop() { _left = 0; if (!_running) return; _running = false; if (Gamepad.current != null) Gamepad.current.SetMotorSpeeds(0, 0); }
        static void Send(float low, float high, float seconds)
        {
            // On a phone the single rounds of a machine gun would only blur into a hum. Measured against the player's setting: turned down means softer, not fewer.
            if (PlayerInput.UsingTouch && low + high < 0.3f * Mathf.Max(0.05f, Strength)) return; _running = true;
#if UNITY_WEBGL && !UNITY_EDITOR
            EbbRumble(low, high, Mathf.RoundToInt(seconds * 1000), PlayerInput.UsingTouch ? 1 : 0);
#elif UNITY_IOS && !UNITY_EDITOR
            if (PlayerInput.UsingTouch) EbbTap(low, high); else if (Gamepad.current != null) Gamepad.current.SetMotorSpeeds(low, high);
#elif UNITY_ANDROID && !UNITY_EDITOR
            if (PlayerInput.UsingTouch) Phone.Buzz(low, high, seconds); else if (Gamepad.current != null) Gamepad.current.SetMotorSpeeds(low, high);
#else
            if (PlayerInput.UsingGamepad && Gamepad.current != null) Gamepad.current.SetMotorSpeeds(low, high);
#endif
        }
#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] static extern void EbbRumble(float low, float high, int ms, int phone);
#endif
#if UNITY_IOS && !UNITY_EDITOR
        [System.Runtime.InteropServices.DllImport("__Internal")] static extern void EbbTap(float low, float high);      // Plugins/iOS/EbbHaptics.mm
#endif
    }
}
