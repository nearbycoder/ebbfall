using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Lookups and small helpers shared by every screen. Missing art never breaks a screen.</summary>
    public static class Ui
    {
        static readonly Dictionary<string, Texture2D> Cache = new Dictionary<string, Texture2D>();
        static readonly string[] Numbers = BuildNumbers();
        static readonly string[] Distances = new string[1000];
        /// <summary>"42 m", built once per value.</summary>
        public static string Metres(int v) { v = Mathf.Clamp(v, 0, 999); return Distances[v] ??= Numbers[v] + " m"; }
        static string[] BuildNumbers() { var n = new string[1000]; for (int i = 0; i < n.Length; i++) n[i] = i.ToString(); return n; }

        /// <summary>Digits without a string allocation for the small values that are on screen all the time.</summary>
        public static string Num(int v) => v >= 0 && v < Numbers.Length ? Numbers[v] : v.ToString("#,0");
        public static string Clock(float seconds) { int s = Mathf.Max(0, Mathf.FloorToInt(seconds)); return $"{s / 60:00}:{s % 60:00}"; }

        /// <summary>Interface textures stay resident; they are small and used everywhere.</summary>
        public static Texture2D Tex(string path)
        {
            if (Cache.TryGetValue(path, out var t) && (t != null || t is null)) return t;   // a truly null entry means the art does not exist
            t = Resources.Load<Texture2D>(path); Cache[path] = t; return t;
        }
        /// <summary>Full-screen art is loaded per use so Resources.UnloadUnusedAssets can drop it again.</summary>
        public static Texture2D Story(string id) => string.IsNullOrEmpty(id) ? null : Resources.Load<Texture2D>("Art/Story/" + id);
        /// <summary>The title picture in the cut that fits the window, so very wide screens get a sharp one with nothing important cut off.</summary>
        public static Texture2D TitleArt { get { var s = UiRoot.I.Whole; var t = s.x > s.y * 2 ? Story("title_key_wide") : null; return t != null ? t : Story("title_key"); } }
        /// <summary>Where the sky ends in the title pictures, and where the sea stands against the hull in "float": 0 top of the picture, 1 foot. See SeaTide.PictureY.</summary>
        public const float TitleHorizon = 0.548f, FloatLine = 0.75f;
        /// <summary>A face, head and shoulders. The porthole it is put in frames the head.</summary>
        public static Texture2D Portrait(string id) => Resources.Load<Texture2D>("Art/Portraits/" + id);

        /// <summary>Absolute, full-bleed, click-through layer.</summary>
        public static VisualElement Layer(string cls = null) { var e = new VisualElement { pickingMode = PickingMode.Ignore }; e.AddToClassList("layer"); if (!string.IsNullOrEmpty(cls)) e.AddToClassList(cls); return e; }
        public static void IgnorePicking(VisualElement e) { e.pickingMode = PickingMode.Ignore; for (int i = 0; i < e.hierarchy.childCount; i++) IgnorePicking(e.hierarchy[i]); }
        public static void Show(VisualElement e, bool on) { var d = on ? DisplayStyle.Flex : DisplayStyle.None; if (e.style.display != d) e.style.display = d; }
        public static void Move(VisualElement e, float x, float y) => e.style.translate = new Translate(x, y);
        /// <summary>"dig_in" becomes "Dig in".</summary>
        public static string Pretty(string id) { if (string.IsNullOrEmpty(id)) return ""; id = id.Replace('_', ' '); return char.ToUpperInvariant(id[0]) + id.Substring(1); }
    }

    /// <summary>Tiny tween runner on unscaled, frame-step-safe time. Allocates only when an animation starts.</summary>
    public static class UiMotion
    {
        struct Run { public VisualElement El; public float Delay, Dur, T; public Action<float> F; public Action Done; }
        static readonly List<Run> Runs = new List<Run>();
        public static float Out(float t) { t = 1 - t; return 1 - t * t * t; }

        public static void Play(VisualElement el, float delay, float dur, Action<float> f, Action done = null) { f(0); Runs.Add(new Run { El = el, Delay = delay, Dur = Mathf.Max(0.001f, dur), F = f, Done = done }); }
        public static void Stop(VisualElement el) { for (int i = Runs.Count - 1; i >= 0; i--) if (Runs[i].El == el) Runs.RemoveAt(i); }
        /// <summary>Drop everything that is still moving, except inside one part of the tree.</summary>
        public static void Clear(VisualElement keep) { for (int i = Runs.Count - 1; i >= 0; i--) if (!keep.Contains(Runs[i].El)) Runs.RemoveAt(i); }
        public static void Tick(float dt)
        {
            for (int i = 0; i < Runs.Count; i++)
            {
                var r = Runs[i]; if (r.Delay > 0) { r.Delay -= dt; Runs[i] = r; continue; }
                r.T = Mathf.Min(1, r.T + dt / r.Dur); Runs[i] = r; r.F(r.T);
                if (r.T >= 1) { int at = IndexOf(r.F); if (at >= 0) { Runs.RemoveAt(at); if (at <= i) i--; } r.Done?.Invoke(); }
            }
        }
        static int IndexOf(Action<float> f) { for (int i = 0; i < Runs.Count; i++) if (ReferenceEquals(Runs[i].F, f)) return i; return -1; }
    }
}
