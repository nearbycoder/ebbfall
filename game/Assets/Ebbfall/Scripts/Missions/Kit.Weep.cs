using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Water finding its way out of a wall: a thread that runs down the concrete, or the rush under an open gate.
    /// <code>
    /// Weep.At(new Vector2(40, 146), 5, 0.5f);              // from `top`, five units down the picture, half a unit wide
    /// Weep.At(gate, 2.2f, 4.4f).Race(9);                   // and foam that runs nine units on from the foot
    /// </code>
    /// The colour is what the water looks like where it stands, because it does not take light: darker at night.
    /// </summary>
    public class Weep : MonoBehaviour
    {
        struct Bit { public SpriteRenderer S; public float T, Speed, X, Size; }
        SpriteRenderer _sheet, _foot; Bit[] _drops, _foam = System.Array.Empty<Bit>(); Vector2 _top; float _h, _w, _age, _race; public Color Tint = new Color(0.62f, 0.72f, 0.78f, 0.85f);

        public static Weep At(Vector2 top, float height, float width, Color? tint = null, float delay = 0)
        {
            var w = new GameObject("weep").AddComponent<Weep>(); w.transform.SetParent(World.I.transform, false); w._top = top; w._h = height; w._w = width; w._age = -delay; if (tint.HasValue) w.Tint = tint.Value; w.Build(); return w;
        }
        /// <summary>Already running when the mission starts.</summary>
        public Weep Long() { _age = 60; return this; }
        /// <summary>Foam carried away from the foot, down the picture, on top of the water.</summary>
        public Weep Race(float length, int patches = 9)
        {
            _race = length; _foam = new Bit[patches]; for (int i = 0; i < patches; i++) { var s = Proc.Renderer("foam", transform, Foam(i % 3), Proc.Unlit, Layers.Shadow, -900 + i); s.flipX = Random.value < 0.5f; s.color = Color.clear; _foam[i] = new Bit { S = s, T = i / (float)patches, Speed = Random.Range(0.8f, 1.2f), X = Random.Range(-0.4f, 0.4f), Size = Random.Range(0.8f, 1.25f) }; } return this;
        }
        void Build()
        {
            float foot = _top.y - _h; _sheet = Proc.Renderer("sheet", transform, GatesView.Streak, Proc.Unlit, Layers.World, Layers.SortY(foot, 3)); _sheet.color = Color.clear;
            _foot = Proc.Renderer("foot", transform, Proc.Puff, Proc.Unlit, Layers.World, Layers.SortY(foot, 5)); _foot.transform.position = new Vector3(_top.x, foot, 0); _foot.color = Color.clear;
            _drops = new Bit[_w > 1.2f ? 8 : 4]; for (int i = 0; i < _drops.Length; i++) { var s = Proc.Renderer("drop", transform, Proc.Glow, Proc.Unlit, Layers.World, Layers.SortY(foot, 4)); s.color = Color.clear; _drops[i] = new Bit { S = s, T = Random.value, Speed = Random.Range(1.1f, 1.8f), X = Random.Range(-0.32f, 0.32f), Size = Random.Range(0.6f, 1) }; }
        }
        void Update()
        {
            _age += Time.deltaTime; if (_age <= 0) return; float dt = Time.deltaTime, grown = Mathf.Clamp01(_age / 1.3f), h = _h * grown, full = Mathf.Clamp01(_age / 4), w = _w * Mathf.Lerp(0.35f, 1, full), foot = _top.y - _h;
            var c = Tint; c.a *= 0.85f + 0.15f * Mathf.Sin(_age * 9); _sheet.color = c; var t = _sheet.transform; t.position = new Vector3(_top.x, _top.y - h * 0.5f, 0); t.localScale = new Vector3(w, h / 8, 1);
            for (int i = 0; i < _drops.Length; i++) { ref var d = ref _drops[i]; d.T += dt * d.Speed * 4.4f / Mathf.Max(2, _h); if (d.T > 1) d.T -= 1; float y = d.T * d.T * h; c = Tint; c.a *= 0.55f * Mathf.Clamp01(d.T * 6) * Mathf.Clamp01((1 - d.T) * 5); d.S.color = c; d.S.transform.position = new Vector3(_top.x + d.X * w * (0.4f + 0.6f * d.T), _top.y - y, 0); d.S.transform.localScale = new Vector3(w * 0.3f * d.Size, 0.5f + d.T * 0.9f, 1); }
            float splash = Mathf.Clamp01(_age - 1); c = Tint; c.a *= splash * (0.30f + 0.08f * Mathf.Sin(_age * 6.3f)); _foot.color = c; _foot.transform.localScale = new Vector3(0.7f + w * 1.5f + 0.1f * Mathf.Sin(_age * 4.1f), 0.5f + w * 0.28f, 1);
            for (int i = 0; i < _foam.Length; i++) { ref var f = ref _foam[i]; f.T += dt * f.Speed * 2.6f / _race * (1.25f - 0.6f * f.T); if (f.T > 1) { f.T = 0; f.X = Random.Range(-0.4f, 0.4f); } c = Tint; c.a *= splash * 0.8f * Mathf.Clamp01(f.T * 14) * Mathf.Pow(1 - f.T, 1.4f); f.S.color = c; f.S.transform.position = new Vector3(_top.x + f.X * _w * (0.5f + 0.7f * f.T), foot - f.T * _race, 0); float k = _w * 0.27f * f.Size * (0.8f + f.T * 0.8f); f.S.transform.localScale = new Vector3(k, k * (1 + (1 - f.T) * 0.5f), 1); }
        }
        /// <summary>Lace: thin closed lines of foam with holes, not a cloud.</summary>
        static Sprite Foam(int seed) => Proc.Make("weep_foam" + seed, 128, 96, 24, (x, y) =>
        {
            // Drawn out along the current, torn into patches, gone well before the edge of the picture.
            float o = seed * 17, u = x * 13, v = y * 8, bend = Mathf.PerlinNoise(u * 0.5f + o, v * 0.5f) * 1.6f, n = Mathf.Abs(Mathf.PerlinNoise(u + bend + o, v + 4) - 0.5f) * 2, m = Mathf.Abs(Mathf.PerlinNoise(u * 2.3f + 9, v * 2.1f + bend + o) - 0.5f) * 2, r = new Vector2(x / 0.5f, y / 0.375f).magnitude + (Mathf.PerlinNoise(u * 0.6f + 30, v * 0.6f + o) - 0.5f) * 0.7f;
            float torn = Mathf.Clamp01(Mathf.PerlinNoise(u * 0.7f + 5, v * 0.55f + o + 40) * 3 - 0.9f), lace = Mathf.Max(Mathf.Clamp01(1.1f - n * 4.5f), Mathf.Clamp01(1 - m * 4) * 0.6f); return new Color(1, 1, 1, Mathf.Clamp01(lace) * torn * Mathf.SmoothStep(1, 0, Mathf.Clamp01((r - 0.25f) / 0.6f)));
        });
    }
}
