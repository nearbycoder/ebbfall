using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>What the pages between missions share: their pictures, the extra keys they listen to, and chalk.</summary>
    public static class Shore
    {
        /// <summary>A picture from Resources/UI/Shore. Made by art-src/ui-shore.</summary>
        public static Texture2D Tex(string name) => Ui.Tex("UI/Shore/" + name);
        public static readonly Color Chalk = new Color(0.97f, 0.96f, 0.91f);

        /// <summary>Was this control pressed this frame? For the keys of a page that are not Enter, Escape or the arrows.</summary>
        public static bool Pressed(PlayerAction a)
        {
            var k = Keyboard.current; var p = Gamepad.current;
            switch (a)
            {
                case PlayerAction.DeckGun: return k != null && k.xKey.wasPressedThisFrame || p != null && p.buttonWest.wasPressedThisFrame;
                case PlayerAction.Order: return k != null && k.fKey.wasPressedThisFrame || p != null && p.buttonNorth.wasPressedThisFrame;
                case PlayerAction.SwapPrev: return k != null && k.qKey.wasPressedThisFrame || p != null && p.leftShoulder.wasPressedThisFrame;
                case PlayerAction.SwapNext: return k != null && k.eKey.wasPressedThisFrame || p != null && p.rightShoulder.wasPressedThisFrame;
                default: return false;
            }
        }
        /// <summary>A line in chalk: thin, dusty and very light, for writing on the ship's side.</summary>
        public static SeaWord Chalked(string text, float size, float wrap = 0) => new SeaWord(text, size, Chalk, SeaFace.Plain) { Wrap = wrap, Wear = 0.95f, Stain = 0.45f };
        /// <summary>Put a word where its right edge is at x.</summary>
        public static void Right(SeaWord w, float x, float y) => w.At(x - w.TextWidth, y);

        [Serializable] public class Part { public string key; public float x, y, w, h, u, v, uw, vh, ax, ay; }
        [Serializable] class RigRow { public string id; public Part[] parts; }
        [Serializable] class File { public RigRow[] rigs; }
        static Dictionary<string, Part[]> _parts; static readonly Part[] None = new Part[12];
        static readonly string[] Keys = { "a1", "a2", "a3", "e1", "e2", "e3", "p1", "p2", "p3", "s1", "s2", "s3" };
        /// <summary>The twelve upgrades of a rig as pictures, by track * 3 + level - 1. Places are pixels of its 1440 x 1240 picture.</summary>
        public static Part[] Parts(string rig)
        {
            if (_parts == null)
            {
                _parts = new Dictionary<string, Part[]>(); var t = Resources.Load<TextAsset>("UI/Shore/rigs"); var f = t != null ? JsonUtility.FromJson<File>(t.text) : null;
                if (f != null && f.rigs != null) foreach (var r in f.rigs) { var a = new Part[12]; foreach (var p in r.parts) { int i = Array.IndexOf(Keys, p.key); if (i >= 0) a[i] = p; } _parts[r.id] = a; }
            }
            return _parts.TryGetValue(rig, out var q) ? q : None;
        }
        /// <summary>Order of the rigs on the crew sheet.</summary>
        static readonly string[] Crew = { "kestrel", "bulwark", "sandpiper", "anvil", "lamprey", "petrel" };
        /// <summary>A rig on its chains, small, for rows of them: the top of its picture at x, y, wide units across.</summary>
        public static void Hung(SeaPen pen, string rig, float x, float y, float wide)
        {
            int i = Mathf.Max(0, Array.IndexOf(Crew, rig)); pen.Image(Tex("crew"), new Rect((i % 3 * 682 + 44) / 2048f, i < 3 ? 0.5f : 0, 594 / 2048f, 0.5f), x, y, wide, wide * 512 / 594, 0, 0.5f, 0);
        }
        public const float HungTall = 512f / 594;
    }

    /// <summary>One rig as the garage shows it: the big photograph on chains and every upgrade bolted on as a picture of its own.</summary>
    public sealed class HungRig
    {
        public const float W = 1440, H = 1240; public readonly string Id; readonly Texture2D _pic, _sheet; readonly Shore.Part[] _p; readonly float[] _on = new float[12], _hot = new float[12];
        public HungRig(string id) { Id = id; _pic = Shore.Tex("rig_" + id); _sheet = Shore.Tex("parts_" + id); _p = Shore.Parts(id); for (int t = 0; t < 4; t++) for (int l = 0; l < SaveSystem.Data.UpgradeLevel(id, (UpgradeTrack)t) && l < 3; l++) _on[t * 3 + l] = 1; }
        /// <summary>Where a step of a track sits, in units from the top middle of the picture when that is wide units across.</summary>
        public Vector2 Spot(int track, int level, float wide) { var p = _p[track * 3 + Mathf.Clamp(level, 0, 2)]; return p == null ? new Vector2(0, wide * 0.6f) : new Vector2(p.ax - W * 0.5f, p.ay) * (wide / W); }
        /// <summary>Bolt it on: it drops into place red hot and cools.</summary>
        public void Fit(int track, int level) { int i = track * 3 + level; _on[i] = Mathf.Max(_on[i], 0.001f); _hot[i] = 1; }
        public bool Step(float dt) { bool go = false; for (int i = 0; i < 12; i++) { if (_on[i] > 0 && _on[i] < 1) { _on[i] = Mathf.Min(1, _on[i] + dt / 0.14f); go = true; } if (_hot[i] > 0) { _hot[i] = Mathf.Max(0, _hot[i] - dt / 2.4f); go = true; } } return go; }
        /// <summary>Draw it with the top middle of the picture at the pen's origin, or down units below it. ghost: a step shown as it would look, 0..11, or -1.</summary>
        public void Paint(SeaPen pen, float wide, int ghost = -1, float shine = 0, float down = 0)
        {
            float k = wide / W, a = pen.Alpha; if (_pic != null) pen.Image(_pic, new Rect(0, 0, 1, 1), 0, down, wide, H * k, 0, 0.5f, 0);
            for (int i = 0; i < 12; i++)
            {
                var p = _p[i]; if (p == null) continue; bool seen = _on[i] > 0; if (!seen && i != ghost) continue; float q = seen ? _on[i] : 1, big = 1 + (1 - q) * (1 - q) * 0.5f, w = p.w * k, h = p.h * k, e = pen.Expose, ht = pen.Heat; pen.Alpha = a * (seen ? Mathf.Clamp01(q * 3) : 0.30f + 0.30f * shine); if (seen) { pen.Expose = e + _hot[i] * _hot[i] * 1.1f; pen.Heat = ht + _hot[i] * 0.5f; } else pen.Expose = e + 0.5f;
                pen.Image(_sheet, new Rect(p.u, p.v, p.uw, p.vh), (p.x - W * 0.5f) * k + w * 0.5f, down + p.y * k + h * 0.5f - (1 - q) * 46, w * big, h * big); pen.Expose = e; pen.Heat = ht; pen.Alpha = a;
            }
        }
    }

    /// <summary>Sparks off a grinder or a hammer blow: hot streaks that fall and die. Plain object, stepped and drawn by its owner.</summary>
    public sealed class SparkShower
    {
        struct Spark { public Vector2 P, V; public float T, Life; } readonly Spark[] _s = new Spark[72]; int _n; public bool Alive;
        public void Burst(Vector2 at, int count, float force = 1)
        {
            if (Sea.Calm) count /= 4; for (int i = 0; i < count; i++) { float a = UnityEngine.Random.Range(-2.9f, -0.2f), v = UnityEngine.Random.Range(180, 820) * force; _s[_n] = new Spark { P = at, V = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * v, Life = UnityEngine.Random.Range(0.25f, 0.95f) }; _n = (_n + 1) % _s.Length; } Alive = true;
        }
        public void Step(float dt) { if (!Alive) return; Alive = false; for (int i = 0; i < _s.Length; i++) { if (_s[i].T >= _s[i].Life) continue; var s = _s[i]; s.T += dt; s.V.y += 1500 * dt; s.V *= Mathf.Pow(0.985f, dt * 60); s.P += s.V * dt; _s[i] = s; Alive = true; } }
        public void Paint(SeaPen pen)
        {
            if (!Alive) return; for (int i = 0; i < _s.Length; i++)
            {
                var s = _s[i]; if (s.T >= s.Life) continue; float k = 1 - s.T / s.Life, len = Mathf.Min(46, s.V.magnitude * 0.034f) + 3, r = Mathf.Atan2(s.V.y, s.V.x); pen.Stroke(s.P.x - Mathf.Cos(r) * len, s.P.y - Mathf.Sin(r) * len, len, 2.2f + k * 1.6f, Color.Lerp(new Color(1, 0.36f, 0.08f), new Color(1, 0.95f, 0.72f), k), Mathf.Clamp01(k * 2.2f), r); pen.Pool(s.P.x, s.P.y, 13, 13, new Color(1, 0.62f, 0.22f), k * 0.9f, 1, 2);
            }
        }
    }
}
