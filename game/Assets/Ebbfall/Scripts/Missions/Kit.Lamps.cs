using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Hundreds of small lamps for the price of two draw calls: bulbs, strings of them on a sagging wire, and their shimmer in the water.
    /// They give no light to the ground; put a few prop lamps among them for that.
    /// <code>
    /// var l = Lamps.Here;
    /// l.Bulb(at, 1.6f, "quay");                                   // one, 1.6 above the ground, in a group
    /// l.String(a, b, 3, 3, "quay");                              // a wire with bulbs every 1.3 units, on two poles when poles is true
    /// l.Light("quay", from, 14);                                 // come on one after another, spreading from a point at 14 units a second
    /// l.Douse(null, from, 30);                                   // null: every group
    /// </code>
    /// Props that have lamps of their own (houses, posts) can join in: `l.Adopt(prop, "quay")`.
    /// </summary>
    public class Lamps : MonoBehaviour
    {
        static Lamps _here;
        public static Lamps Here { get { if (_here == null && World.I != null) _here = World.I.gameObject.AddComponent<Lamps>(); return _here; } }
        void OnDestroy() { if (_here == this) _here = null; Destroy(_glow); Destroy(_wires); Destroy(_glowMat); Destroy(_wireMat); foreach (var p in _props) if (p.Mat != null) Destroy(p.Mat); }

        public static readonly Color Oil = new Color(1, 0.39f, 0.09f), Paraffin = new Color(1, 0.52f, 0.2f), Tide = new Color(0.42f, 1, 0.82f), Red = new Color(1, 0.22f, 0.12f), Cold = new Color(0.7f, 0.85f, 1);
        struct B { public Vector2 At; public float H, Size, On, Goal, Wait, Phase; public Color C, Core; public int Group; public bool Wet, Blink; }
        class Owned { public Prop P; public float Wait; public bool Goal, On; public int Group; public Material Mat; }
        B[] _b = new B[256]; int _n; readonly List<string> _groups = new List<string>(); readonly List<Owned> _props = new List<Owned>();
        Mesh _glow, _wires; Material _glowMat, _wireMat; bool _dirty; float _tick; Color[] _col = Array.Empty<Color>(); readonly List<Vector3> _wv = new List<Vector3>(); readonly List<Color> _wc = new List<Color>(); readonly List<int> _wi = new List<int>(); bool _wireDirty;
        public int Count => _n;
        class Pool { public Light2D L; public float K, On, Wait, Phase; public bool Goal; public int Group; } readonly List<Pool> _pools = new List<Pool>();
        int Group(string g) { int i = _groups.IndexOf(g); if (i < 0) { i = _groups.Count; _groups.Add(g); } return i; }

        /// <summary>One bulb, dark until Light is called. Over water it gets a reflection; at height 0 it is a reflection.</summary>
        public Lamps Bulb(Vector2 at, float height, string group, Color? color = null, float size = 1, bool blink = false)
        {
            // Mesh colours go to the shader as they are, so they have to be linear already.
            var col = (color ?? (Random.value < 0.7f ? Oil : Paraffin)); if (_n == _b.Length) Array.Resize(ref _b, _n * 2); _b[_n++] = new B { At = at, H = height, Size = size * Random.Range(0.85f, 1.15f), C = col.linear, Core = Color.Lerp(col, Color.white, 0.3f).linear, Group = Group(group), Phase = Random.value * 50, Wet = height > 0.05f && World.I.Map.DepthAt(at) > 0.04f, Blink = blink }; _dirty = true; return this;
        }
        /// <summary>A soft pool of lamplight on the ground that follows the group. These are real lights: a dozen on a map, not a hundred.</summary>
        public Lamps Glow(Vector2 at, float radius, float intensity, string group, Color? color = null)
        {
            var l = new GameObject("pool").AddComponent<Light2D>(); l.transform.SetParent(transform, false); l.transform.position = at; l.lightType = Light2D.LightType.Point; l.pointLightInnerRadius = radius * 0.1f; l.pointLightOuterRadius = radius; l.falloffIntensity = 0.6f; l.color = color ?? new Color(1, 0.66f, 0.34f); l.shadowsEnabled = false; l.enabled = false; _pools.Add(new Pool { L = l, K = intensity, Group = Group(group), Phase = Random.value * 40 }); return this;
        }
        /// <summary>Bulbs along a sagging wire between two heights.</summary>
        public Lamps String(Vector2 a, Vector2 b, float ha, float hb, string group, float sag = 0.9f, float gap = 1.3f, bool poles = false, Color? color = null)
        {
            int n = Mathf.Max(2, Mathf.RoundToInt((b - a).magnitude / gap)); Vector3 last = default; for (int i = 0; i <= n; i++) { float t = i / (float)n, h = Mathf.Lerp(ha, hb, t) - 4 * sag * t * (1 - t); Vector2 p = Vector2.Lerp(a, b, t); Vector3 v = Proj.Lift(p, h); if (i > 0) Wire(last, v); last = v; if (i > 0 && i < n) Bulb(p, h - 0.12f, group, color, 0.8f); }
            if (poles) { Pole(a, ha); Pole(b, hb); } return this;
        }
        void Wire(Vector3 a, Vector3 b) { Vector3 d = (b - a).normalized, s = new Vector3(-d.y, d.x) * 0.028f; int i = _wv.Count; _wv.Add(a - s); _wv.Add(a + s); _wv.Add(b + s); _wv.Add(b - s); for (int k = 0; k < 4; k++) _wc.Add(new Color(0.07f, 0.06f, 0.06f, 0.85f)); _wi.Add(i); _wi.Add(i + 1); _wi.Add(i + 2); _wi.Add(i); _wi.Add(i + 2); _wi.Add(i + 3); _wireDirty = true; }
        /// <summary>A crooked timber pole to hang wires from.</summary>
        public void Pole(Vector2 at, float height)
        {
            var t = Proc.Renderer("pole", transform, PoleSprite, Proc.Lit, Layers.World, Layers.SortY(at.y)).transform; float h = height * Proj.HeightToY; t.position = new Vector3(at.x, at.y + h * 0.5f, 0); t.localScale = new Vector3(1, h / 3, 1); t.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(at.x * 7 + at.y) * 2.2f);
            var s = Proc.Renderer("shade", transform, PoleSprite, Proc.Unlit, Layers.Shadow, 10); s.color = new Color(0, 0, 0, 0.28f); s.transform.localScale = new Vector3(0.8f, height * 0.26f, 1); s.transform.position = new Vector3(at.x + height * 0.28f, at.y - height * 0.26f, 0); s.transform.localRotation = Quaternion.Euler(0, 0, -133);
        }
        static Sprite PoleSprite => Proc.Make("lamp_pole", 16, 192, 64, (x, y) => { float d = Mathf.Abs(x + Mathf.Sin(y * 0.8f) * 0.04f) - 0.2f - (6 - y) * 0.012f; var c = new Color(0.33f, 0.26f, 0.2f) * (0.65f + 0.6f * Mathf.PerlinNoise(x * 9 + 2, y * 1.7f)) * (x < 0.02f ? 1.2f : 0.7f); c.a = Mathf.Clamp01(0.5f - d * 14); return c; });

        /// <summary>Let a prop's own lamp follow a group: a house, a lamp post.</summary>
        public void Adopt(Prop p, string group) { if (p != null && p.HasLamp) _props.Add(new Owned { P = p, Group = Group(group), On = true, Goal = true }); }

        /// <summary>Come on, nearest to `from` first. A null group means all of them; zero speed means at once.</summary>
        public void Light(string group, Vector2 from, float speed) => Switch(group, from, speed, true);
        public void Douse(string group, Vector2 from, float speed) => Switch(group, from, speed, false);
        void Switch(string group, Vector2 from, float speed, bool on)
        {
            int g = group == null ? -1 : Group(group); float W(Vector2 p) => speed <= 0 ? 0 : Vector2.Distance(p, from) / speed + Random.Range(0, 0.55f);
            for (int i = 0; i < _n; i++) if (g < 0 || _b[i].Group == g) { ref var b = ref _b[i]; b.Goal = on ? 1 : 0; b.Wait = W(b.At); if (speed <= 0) b.On = b.Goal; }
            foreach (var p in _props) if (g < 0 || p.Group == g) { p.Goal = on; p.Wait = W(p.P != null ? p.P.Position : default); } foreach (var p in _pools) if (g < 0 || p.Group == g) { p.Goal = on; p.Wait = W(p.L.transform.position); if (speed <= 0) p.On = on ? 1 : 0; } _tick = 0;
        }
        /// <summary>Part of a group that is lit, 0..1.</summary>
        public float Lit(string group) { int g = Group(group), n = 0; float s = 0; for (int i = 0; i < _n; i++) if (_b[i].Group == g) { n++; s += _b[i].On; } return n > 0 ? s / n : 0; }

        void Update()
        {
            if (_dirty) Build(); if (_wireDirty) BuildWires(); if ((_tick -= Time.deltaTime) > 0) return; const float Step = 0.07f; _tick = Step; float now = Time.time; float night = World.I.Weather != null ? Mathf.Clamp01(0.55f + World.I.Weather.Night01) : 1; int c = 0;
            for (int i = 0; i < _n; i++)
            {
                ref var b = ref _b[i]; if (b.On != b.Goal) { if (b.Wait > 0) b.Wait -= Step; else b.On = Mathf.MoveTowards(b.On, b.Goal, Step * (b.Goal > 0 ? 2.2f : 5)); }
                float f = b.On <= 0 ? 0 : b.On * night * (b.Blink ? (Mathf.Repeat(now * 0.7f + b.Phase, 1) < 0.24f ? 1 : 0.06f) : 0.8f + 0.2f * Mathf.Sin(now * 5.1f + b.Phase) * Mathf.Sin(now * 1.9f + b.Phase * 3)); if (b.On > 0 && b.On < 1) f *= Random.value < 0.6f ? 1.3f : 0.3f;
                var core = b.Core; core.a = f; var halo = b.C; halo.a = f * 0.42f; for (int k = 0; k < 4; k++) { _col[c] = core; _col[c + 4] = halo; c++; } c += 4; if (!b.Wet) continue;
                halo.a = f * 0.5f * (0.75f + 0.25f * Mathf.Sin(now * 3.3f + b.Phase * 5)); for (int k = 0; k < 4; k++) _col[c++] = halo;
            }
            if (_n > 0) _glow.SetColors(_col, 0, c);
            foreach (var p in _pools) { if (p.Wait > 0) p.Wait -= Step; else p.On = Mathf.MoveTowards(p.On, p.Goal ? 1 : 0, Step * (p.Goal ? 1.1f : 4)); bool on = p.On > 0.01f; if (p.L.enabled != on) p.L.enabled = on; if (on) p.L.intensity = p.K * p.On * night * (0.94f + 0.06f * Mathf.Sin(now * 2.3f + p.Phase)); }
            for (int i = _props.Count - 1; i >= 0; i--) { var p = _props[i]; if (p.P == null || p.P.Destroyed) { _props.RemoveAt(i); continue; } if (p.On == p.Goal) { if (!p.On) Bulbs(p.P, false); continue; } if ((p.Wait -= Step) > 0) continue; p.On = p.Goal; Window(p); Bulbs(p.P, p.On); }
        }
        static void Bulbs(Prop p, bool on) { foreach (Transform c in p.transform) if (c.name == "lamp" && c.gameObject.activeSelf != on) c.gameObject.SetActive(on); }
        static readonly int IdLamp = Shader.PropertyToID("_Lamp"), IdHead = Shader.PropertyToID("_LampAt"); static MaterialPropertyBlock _mpb;
        static void Window(Owned o) { var body = o.P.transform.Find("body"); if (body == null) return; var r = body.GetComponent<MeshRenderer>(); if (o.On) { r.SetPropertyBlock(null); return; } if (_mpb == null) _mpb = new MaterialPropertyBlock(); _mpb.SetFloat(IdLamp, 0); _mpb.SetVector(IdHead, Vector4.zero); r.SetPropertyBlock(_mpb); }

        MeshRenderer Part(string name, Material m, Mesh mesh, string layer, int order) { var go = new GameObject(name); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>().sharedMesh = mesh; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.sortingLayerName = layer; r.sortingOrder = order; return r; }
        void Build()
        {
            _dirty = false; if (_glow == null) { _glow = new Mesh { name = "Lamps" }; _glow.MarkDynamic(); _glowMat = new Material(Proc.Additive) { mainTexture = Proc.Glow.texture, name = "Lamps" }; Part("Lamps", _glowMat, _glow, Layers.Air, -31000); }
            int quads = 0; for (int i = 0; i < _n; i++) quads += _b[i].Wet ? 3 : 2; var v = new Vector3[quads * 4]; var uv = new Vector2[quads * 4]; var t = new int[quads * 6]; _col = new Color[quads * 4]; int q = 0;
            void Quad(Vector2 c, float w, float h) { int k = q * 4, j = q * 6; v[k] = new Vector3(c.x - w, c.y - h); v[k + 1] = new Vector3(c.x - w, c.y + h); v[k + 2] = new Vector3(c.x + w, c.y + h); v[k + 3] = new Vector3(c.x + w, c.y - h); uv[k] = new Vector2(0, 0); uv[k + 1] = new Vector2(0, 1); uv[k + 2] = new Vector2(1, 1); uv[k + 3] = new Vector2(1, 0); t[j] = k; t[j + 1] = k + 1; t[j + 2] = k + 2; t[j + 3] = k; t[j + 4] = k + 2; t[j + 5] = k + 3; q++; }
            for (int i = 0; i < _n; i++) { var b = _b[i]; Vector2 p = Proj.Lift(b.At, b.H); Quad(p, 0.22f * b.Size, 0.22f * b.Size); Quad(p, 1.15f * b.Size, 1.15f * b.Size); if (b.Wet) Quad(b.At - new Vector2(0, b.H * 0.55f + 0.3f), 0.24f * b.Size, 0.95f * b.Size); }
            _glow.Clear(); _glow.SetVertices(v); _glow.SetUVs(0, uv); _glow.SetColors(_col); _glow.SetTriangles(t, 0); _glow.bounds = new Bounds(new Vector3(World.I.Map.W, World.I.Map.H) * 0.5f, new Vector3(400, 400, 10)); _tick = 0;
        }
        void BuildWires()
        {
            _wireDirty = false; if (_wires == null) { _wires = new Mesh { name = "Lamp wires" }; _wireMat = new Material(Proc.Unlit) { mainTexture = Proc.Pixel.texture, name = "Lamp wires" }; Part("Lamp wires", _wireMat, _wires, Layers.Air, -31010); } var uv = new Vector2[_wv.Count]; for (int i = 0; i < uv.Length; i++) uv[i] = new Vector2(0.5f, 0.5f);
            _wires.Clear(); _wires.SetVertices(_wv); _wires.SetUVs(0, uv); _wires.SetColors(_wc); _wires.SetTriangles(_wi, 0); _wires.RecalculateBounds();
        }
    }
}
