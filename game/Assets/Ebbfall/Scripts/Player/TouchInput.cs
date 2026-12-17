using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Ebbfall
{
    /// <summary>
    /// Thumbs on glass. A thumb landing on the left half is the left stick, on the right half the right stick, wherever it lands; the right one fires
    /// when pushed out past its ring. Around them sit the same buttons as on the controller. A second finger on a half that already has a thumb means
    /// "see everything". Distances are in screen pixels; <see cref="TouchControls"/> sets them to fit the screen and draws the result.
    /// </summary>
    public static class TouchInput
    {
        public sealed class Button
        {
            public readonly PlayerAction Action; public Vector2 Center; public float Radius; public bool Usable;
            /// <summary>Went down this frame.</summary>
            public bool Down { get; internal set; }
            public bool Held => Finger != 0;
            internal int Finger;
            public Button(PlayerAction a) { Action = a; }
        }
        public struct Thumb
        {
            /// <summary>Where the thumb landed (the ring follows if it wanders off) and where it is now.</summary>
            public Vector2 Origin, At; internal int Finger; public bool Active => Finger != 0;
            /// <summary>-1..1 on each axis, before any dead zone.</summary>
            public Vector2 Push => Finger == 0 ? Vector2.zero : Vector2.ClampMagnitude((At - Origin) / Mathf.Max(1, Ring), 1);
        }

        public static readonly Button Second = new Button(PlayerAction.Secondary), Ability = new Button(PlayerAction.Ability), DeckGun = new Button(PlayerAction.DeckGun), Order = new Button(PlayerAction.Order), Pause = new Button(PlayerAction.Pause);
        public static readonly Button[] Buttons = { Second, Ability, DeckGun, Order, Pause };
        /// <summary>How far a thumb travels for full push, in pixels.</summary>
        public static float Ring = 90;
        public static Thumb Drive, Aim;
        /// <summary>The right thumb is out past its ring.</summary>
        public static bool Firing { get; private set; }
        /// <summary>A second finger is down beside a thumb.</summary>
        public static bool Peek => _peek != 0;
        /// <summary>At least one finger is on the glass, or just left it.</summary>
        public static bool Any { get; private set; }
        /// <summary>True for a spot that belongs to something else, such as a crew float.</summary>
        public static Func<Vector2, bool> Taken;
        const float FireOut = 0.80f, FireIn = 0.62f;
        /// <summary>Size of the picture in pixels; not the window's when the game is drawn into a texture.</summary>
        public static Vector2 View = new Vector2(1920, 1080);
        /// <summary>What a notch or rounded corner takes from each side, in pixels: left, top, right, bottom.</summary>
        public static Vector4 Inset;
        static int _peek; static readonly int[] _seen = new int[16]; static readonly double[] _since = new double[16];

        /// <summary>Follow the fingers for one frame. While not playing they only count as "the player is using touch".</summary>
        public static void Read(bool playing)
        {
            for (int i = 0; i < Buttons.Length; i++) { Buttons[i].Down = false; if (!Buttons[i].Usable) Buttons[i].Finger = 0; }
            Any = false; var ts = Touchscreen.current; if (ts == null) { Release(); return; } if (!playing) Release();
            var all = ts.touches; int n = Mathf.Min(all.Count, _seen.Length);
            for (int i = 0; i < n; i++)
            {
                TouchControl t = all[i]; int id = t.touchId.ReadValue(); if (id == 0) continue; double since = t.startTime.ReadValue(); bool on = t.isInProgress, fresh = id != _seen[i] || since != _since[i];
                if (on || fresh) Any = true; _since[i] = since; if (!playing) { _seen[i] = id; continue; }
                // A quick tap can begin and end between two frames, so a finger is new when its number or its start is, not when its phase says so. Some browsers give
                // every single finger the same number, so the number alone is not enough.
                if (fresh) { _seen[i] = id; Lift(id); Land(id, t.startPosition.ReadValue()); } if (on) Move(id, t.position.ReadValue()); else Lift(id);
            }
            float m = Aim.Push.magnitude; Firing = Aim.Active && m > (Firing ? FireIn : FireOut);
        }

        /// <summary>Put the thumbs where a bot's hands would be, so a recorded or photographed game shows them at work.</summary>
        internal static void Pretend(Vector2 driveHome, Vector2 aimHome, Vector2 move, Vector2 aim, bool fire, bool second)
        {
            Drive = new Thumb { Finger = move.sqrMagnitude > 0.01f ? -1 : 0, Origin = driveHome, At = driveHome + Vector2.ClampMagnitude(move, 1) * Ring }; Aim = new Thumb { Finger = -2, Origin = aimHome, At = aimHome + aim.normalized * Ring * (fire ? 1 : 0.5f) }; Firing = fire; Second.Finger = second ? -3 : 0;
        }
        static void Land(int id, Vector2 at)
        {
            Button best = null; float bd = 1.3f; for (int i = 0; i < Buttons.Length; i++) { var b = Buttons[i]; if (!b.Usable || b.Held) continue; float d = Vector2.Distance(at, b.Center) / Mathf.Max(1, b.Radius); if (d < bd) { bd = d; best = b; } }
            if (best != null) { best.Finger = id; best.Down = true; return; } if (Taken != null && Taken(at)) return;
            bool left = at.x < View.x * 0.5f; if (SaveSystem.Data.Settings.SwapSticks) left = !left;
            if (left) { if (Drive.Active) _peek = id; else Drive = new Thumb { Finger = id, Origin = at, At = at }; } else if (Aim.Active) _peek = id; else Aim = new Thumb { Finger = id, Origin = at, At = at };
        }
        static void Move(int id, Vector2 at) { if (id == Drive.Finger) Follow(ref Drive, at); else if (id == Aim.Finger) Follow(ref Aim, at); }
        /// <summary>Keep the ring within reach: a thumb that slides far away drags it along, so turning back is always instant.</summary>
        static void Follow(ref Thumb t, Vector2 at) { t.At = at; Vector2 d = at - t.Origin; float far = Ring * 1.2f, m = d.magnitude; if (m > far) t.Origin += d * ((m - far) / m); }
        static void Lift(int id)
        {
            if (id == Drive.Finger) Drive.Finger = 0; if (id == Aim.Finger) Aim.Finger = 0; if (id == _peek) _peek = 0; for (int i = 0; i < Buttons.Length; i++) if (Buttons[i].Finger == id) Buttons[i].Finger = 0;
        }
        /// <summary>Let go of everything: paused, a cutscene, or the mission ended.</summary>
        public static void Release() { Drive.Finger = Aim.Finger = _peek = 0; Firing = false; for (int i = 0; i < Buttons.Length; i++) { Buttons[i].Finger = 0; Buttons[i].Down = false; } }
    }
}
