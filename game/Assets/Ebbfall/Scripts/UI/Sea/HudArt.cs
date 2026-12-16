using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>One picture of the in-play sheet, Resources/UI/Hud. Soft is its blurred silhouette, for shadows.</summary>
    public sealed class HudPiece { public Rect Uv; public float W, H; public HudPiece Soft; public float Aspect => H / W; }

    /// <summary>The second, small sheet: things only the battlefield interface shows. It goes through the same material as everything else, as an ordinary texture.</summary>
    public static class HudArt
    {
        [Serializable] class Row { public string name = ""; public int x, y, w, h; }
        [Serializable] class File { public int width = 1, height = 1; public Row[] pieces = new Row[0]; }
        static readonly Dictionary<string, HudPiece> Map = new Dictionary<string, HudPiece>(); static readonly HudPiece None = new HudPiece { W = 1, H = 1 };
        public static Texture2D Sheet { get; private set; }
        static void Load()
        {
            Sheet = Ui.Tex("UI/Hud/hud"); var t = Resources.Load<TextAsset>("UI/Hud/hud"); if (t == null) return; var f = JsonUtility.FromJson<File>(t.text);
            foreach (var r in f.pieces) Map[r.name] = new HudPiece { W = r.w, H = r.h, Uv = new Rect(r.x / (float)f.width, 1 - (r.y + r.h) / (float)f.height, r.w / (float)f.width, r.h / (float)f.height) }; foreach (var r in f.pieces) if (Map.TryGetValue(r.name + "_s", out var s)) Map[r.name].Soft = s;
        }
        public static HudPiece Get(string name) { if (Sheet == null) Load(); if (Map.TryGetValue(name, out var p)) return p; Debug.LogWarning("No in-play piece called " + name); return None; }

        /// <summary>Draw a piece w units wide with its pivot at x, y.</summary>
        public static void Hud(this SeaPen pen, HudPiece p, float x, float y, float w, float rad = 0, float px = 0.5f, float py = 0.5f, float tall = 1) => pen.Image(Sheet, p.Uv, x, y, w, Mathf.Abs(w) * p.Aspect * tall, rad, px, py);
        /// <summary>The shadow it throws, already soft. Same numbers as the piece itself plus where the shadow falls.</summary>
        public static void HudShadow(this SeaPen pen, HudPiece p, float x, float y, float w, float rad = 0, float px = 0.5f, float py = 0.5f, float dark = 0.6f)
        {
            var s = p.Soft; if (s == null) return; float pad = s.W - p.W * 0.5f, sw = p.W + pad * 2, sh = p.H + pad * 2, k = Mathf.Abs(w) / p.W; var t = pen.Tint; pen.Tint = new Color(0.02f, 0.02f, 0.022f, dark); pen.Image(Sheet, s.Uv, x, y, sw * k * Mathf.Sign(w), sh * k, rad, (px * p.W + pad) / sw, (py * p.H + pad) / sh); pen.Tint = t;
        }
        /// <summary>A brush stroke pointing along rad, its middle at x, y.</summary>
        public static void Dash(this SeaPen pen, int kind, float x, float y, float length, float rad, Color c, float a = 1, float fat = 1)
        {
            var p = _dash[kind & 3] ??= Get("dash" + (kind & 3)); var t = pen.Tint; pen.Tint = new Color(0.02f, 0.018f, 0.016f, 0.78f * a); pen.Hud(p, x + 1.5f, y + 2.5f, length * 1.16f, rad, 0.5f, 0.5f, fat * 1.5f); c.a = a; pen.Tint = c; pen.Hud(p, x, y, length, rad, 0.5f, 0.5f, fat); pen.Tint = t;
        }
        static readonly HudPiece[] _dash = new HudPiece[4];
        /// <summary>The hull marks that float over damaged machines are drawn by Unit.Visual from a sprite the game makes once and keeps by name. Made here first, they are strokes of the same brush as the rest instead of a smooth bar.</summary>
        public static void Strokes() => Proc.Make("bar", 160, 20, 160, (x, y) =>
        {
            float u = x + 0.5f, n = Mathf.PerlinNoise(x * 22 + 5, y * 60 + 3), ragged = 0.5f - 0.035f * Mathf.PerlinNoise(y * 130 + 7, x > 0 ? 2 : 9) - (x > 0 ? 0.02f : 0), half = 0.046f + 0.012f * (Mathf.PerlinNoise(x * 9 + 1, y > 0 ? 4 : 8) - 0.5f); float a = Mathf.Clamp01((ragged - Mathf.Abs(x)) * 90) * Mathf.Clamp01((half - Mathf.Abs(y)) * 130); return new Color(1, 1, 1, a * Mathf.Lerp(0.72f, 1, Mathf.Clamp01(n * 3 - 0.6f)));
        });
    }
}
