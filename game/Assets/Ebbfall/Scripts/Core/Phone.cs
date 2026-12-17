using System;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Ebbfall
{
    /// <summary>
    /// What only an app on a phone or tablet has to think about: the screen going dark, being put in a pocket in the middle of a job, the back key,
    /// the edges that belong to the system, the buzzer. Does nothing anywhere else, so callers need not ask.
    /// </summary>
    public static class Phone
    {
        /// <summary>An installed app on a phone or tablet. A browser on a phone is not one: it looks after itself.</summary>
        public static readonly bool App = Application.isMobilePlatform && Application.platform != RuntimePlatform.WebGLPlayer;

        internal static void Begin()
        {
            if (!App) return; InputSystem.onDeviceChange -= OnDevice; InputSystem.onDeviceChange += OnDevice; foreach (var d in InputSystem.devices) OnDevice(d, InputDeviceChange.Added); Application.focusChanged -= OnFocus; Application.focusChanged += OnFocus; Game.I.StartCoroutine(Watch()); Settle(GameState.Boot, false);
        }
        static void OnFocus(bool here) { if (here) EitherWay(); }
        static System.Collections.IEnumerator Watch() { var second = new WaitForSecondsRealtime(1); while (true) { EitherWay(); yield return second; } }
        /// <summary>Android's back key arrives as Escape on one of the many keyboards a phone claims to have, down and up within one frame. The input system sees such a short press only on keys somebody has asked about before, so each is asked about once; otherwise the first Back does nothing.</summary>
        static void OnDevice(InputDevice d, InputDeviceChange c) { if (c == InputDeviceChange.Added && d is Keyboard k) _ = k.anyKey.wasPressedThisFrame | k.escapeKey.wasPressedThisFrame; }
        /// <summary>The back key or the back gesture, which must not be taken for somebody sitting down at a keyboard.</summary>
        public static bool BackKey(Keyboard k) => App && k != null && k.escapeKey.wasPressedThisFrame;

        /// <summary>Call when the page changes. Menus may go dark like any other app; a job, a story or the credits may not.</summary>
        internal static void Settle(GameState s, bool paused)
        {
            if (!App) return; Screen.sleepTimeout = paused || s is GameState.Title or GameState.Campaign or GameState.Garage ? SleepTimeout.SystemSetting : SleepTimeout.NeverSleep; Edges(s == GameState.Playing && !paused);
        }

#if UNITY_ANDROID && !UNITY_EDITOR
        static AndroidJavaObject _motor, _kind; static bool _looked, _graded, _unused; static int _edges = -1;

        /// <summary>Back on the first page: out of the way, as Android does with its own apps. The game is still there when the player returns.</summary>
        public static void Leave() { try { UnityEngine.Android.AndroidApplication.currentActivity.Call<bool>("moveTaskToBack", true); } catch (Exception e) { Debug.LogWarning("Leave: " + e.Message); } }

        /// <summary>Landscape whichever way round the phone is held. The project settings say so too, but Unity 7.0.0b1 asks Android for one fixed side soon after the start and each time the app comes back to the front, so the wish is repeated every second.</summary>
        static void EitherWay()
        {
            const int sensorLandscape = 6; UnityEngine.Android.AndroidApplication.InvokeOnUIThread(() =>
            {
                try { var a = UnityEngine.Android.AndroidApplication.currentActivity; if (a.Call<int>("getRequestedOrientation") != sensorLandscape) a.Call("setRequestedOrientation", sensorLandscape); } catch (Exception e) { Debug.LogWarning("EitherWay: " + e.Message); }
            });
        }

        /// <summary>A thumb that lands at the very edge is driving, not asking for the system's bars. Android grants this for the lower part of each side, where the thumbs are.</summary>
        static void Edges(bool ours)
        {
            int want = ours ? Screen.width * 10000 + Screen.height : 0; if (want == _edges) return; _edges = want; using (var v = new AndroidJavaClass("android.os.Build$VERSION")) if (v.GetStatic<int>("SDK_INT") < 29) return;
            UnityEngine.Android.AndroidApplication.InvokeOnUIThread(() =>
            {
                try
                {
                    using var window = UnityEngine.Android.AndroidApplication.currentActivity.Call<AndroidJavaObject>("getWindow"); using var view = window.Call<AndroidJavaObject>("getDecorView"); using var all = new AndroidJavaObject("java.util.ArrayList");
                    if (ours) { using var r = new AndroidJavaObject("android.graphics.Rect", 0, 0, view.Call<int>("getWidth"), view.Call<int>("getHeight")); all.Call<bool>("add", r); } view.Call("setSystemGestureExclusionRects", all);
                }
                catch (Exception e) { Debug.LogWarning("Edges: " + e.Message); }
            });
        }

        /// <summary>One short push of the buzzer. low is the weight of it, high the click, both 0..1 with the player's setting already in them.</summary>
        internal static void Buzz(float low, float high, float seconds)
        {
            if (!_looked) Find(); if (_motor == null) return; if (_unused) Handheld.Vibrate();      // never runs: Unity asks for the permission to vibrate because it finds this call
            try
            {
                float k = Mathf.Clamp01(Mathf.Max(low, high * 0.7f)); long ms = (long)Mathf.Clamp(seconds * 350 * (_graded ? 1 : 0.6f), 10, 60); int weight = _graded ? Mathf.RoundToInt(Mathf.Lerp(50, 210, k)) : -1;      // -1: the motor of a cheap phone knows only on and off, so it gets less time instead
                using var c = new AndroidJavaClass("android.os.VibrationEffect"); using var push = c.CallStatic<AndroidJavaObject>("createOneShot", ms, weight); _motor.Call("vibrate", push, _kind);
            }
            catch (Exception e) { Debug.LogWarning("Buzz: " + e.Message); _motor = null; }
        }
        static void Find()
        {
            _looked = true;
            try
            {
                var m = UnityEngine.Android.AndroidApplication.currentActivity.Call<AndroidJavaObject>("getSystemService", "vibrator"); if (m == null || !m.Call<bool>("hasVibrator")) return; _graded = m.Call<bool>("hasAmplitudeControl");
                using var b = new AndroidJavaObject("android.media.AudioAttributes$Builder"); b.Call<AndroidJavaObject>("setUsage", 14)?.Dispose(); _kind = b.Call<AndroidJavaObject>("build"); _motor = m;      // 14: a game, so the phone's own vibration settings apply
            }
            catch (Exception e) { Debug.LogWarning("Buzz: " + e.Message); }
        }
#else
        public static void Leave() { }
        static void EitherWay() { }
        static void Edges(bool ours) { }
#endif
    }
}
