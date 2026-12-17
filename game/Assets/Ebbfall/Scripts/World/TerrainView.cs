using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Ebbfall
{
    /// <summary>
    /// Draws the seabed and the sea. The gameplay grid is baked once on the GPU into smooth height, shade and surface
    /// textures; two full-map quads then read those, so moving the water costs nothing but a uniform.
    /// </summary>
    public class TerrainView
    {
        public static readonly int IdField = Shader.PropertyToID("_EbbField"), IdShade = Shader.PropertyToID("_EbbShade"), IdNoise = Shader.PropertyToID("_EbbNoise"), IdMap = Shader.PropertyToID("_EbbMap");
        readonly MapData _map; readonly Transform _root;
        RenderTexture _field, _shade, _splat; Texture2D _grid, _surface; Material _bake, _terrain, _water; Mesh _quad;
        static Texture2D _noise;

        public TerrainView(MapData map, Transform root)
        {
            _map = map; _root = root; _quad = Quad(map.W, map.H);
            _bake = new Material(Shader.Find("Hidden/Ebbfall/TerrainBake"));
            Bake();
            _terrain = new Material(Shader.Find("Ebbfall/Terrain")); _water = new Material(Shader.Find("Ebbfall/Water"));
            GroundArt.Apply(_terrain, _water, _bake); _terrain.SetTexture("_Splat", _splat);
            Layer("Terrain", _terrain, Layers.Ground, 0);
            // Above ground marks, below every shadow: scorches and tracks go under the sea with the land they are on.
            Layer("Water", _water, Layers.Decal, World.OverWater - 1);
        }

        void Layer(string name, Material m, string layer, int order)
        {
            var go = new GameObject(name); go.transform.SetParent(_root, false); go.AddComponent<MeshFilter>().sharedMesh = _quad;
            var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.sortingLayerName = layer; r.sortingOrder = order; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }
        static Mesh Quad(float w, float h)
        {
            var m = new Mesh { name = "MapQuad" }; m.SetVertices(new List<Vector3> { new Vector3(0, 0), new Vector3(0, h), new Vector3(w, h), new Vector3(w, 0) }); m.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0); m.RecalculateBounds(); return m;
        }

        /// <summary>Small tileable data texture shared by every battlefield shader.</summary>
        public static Texture2D Noise
        {
            get
            {
                if (_noise != null) return _noise;
                _noise = new Texture2D(2, 2, TextureFormat.RGBA32, true, true) { name = "EbbNoise" };
                var data = Resources.Load<TextAsset>("Art/FX/noise");
                if (data != null) _noise.LoadImage(data.bytes, true); else Debug.LogWarning("Missing Art/FX/noise");
                _noise.wrapMode = TextureWrapMode.Repeat; _noise.filterMode = FilterMode.Bilinear; return _noise;
            }
        }

        // ------------------------------------------------------------------ baking
        void Bake()
        {
            int vw = _map.W + 1, vh = _map.H + 1; var half = new ushort[vw * vh * 4];
            for (int y = 0, i = 0; y < vh; y++) for (int x = 0; x < vw; x++, i += 4)
            {
                float s = Mathf.Max(Mathf.Max(Slope(x - 1, y - 1), Slope(x, y - 1)), Mathf.Max(Slope(x - 1, y), Slope(x, y)));
                half[i] = Mathf.FloatToHalf(_map.Height[y * vw + x]); half[i + 1] = Mathf.FloatToHalf(Mathf.InverseLerp(MapData.CliffSlope * 0.72f, MapData.CliffSlope, s)); half[i + 3] = Mathf.FloatToHalf(1);
            }
            _grid = new Texture2D(vw, vh, TextureFormat.RGBAHalf, false, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear }; _grid.SetPixelData(half, 0); _grid.Apply(false, true);
            _surface = new Texture2D(_map.W, _map.H, TextureFormat.R8, false, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Point }; _surface.SetPixelData(_map.Surface, 0); _surface.Apply(false, true);

            // About 8 texels per unit on ordinary maps, never past 1536 a side.
            float perUnit = Mathf.Min(8f, 1536f / Mathf.Max(_map.W, _map.H)); int w = Mathf.RoundToInt(_map.W * perUnit), h = Mathf.RoundToInt(_map.H * perUnit);
            var raw = Target(w, h, RenderTextureFormat.ARGBHalf); _field = Target(w, h, RenderTextureFormat.ARGBHalf); _shade = Target(w, h, RenderTextureFormat.ARGB32); _splat = Target(w, h, RenderTextureFormat.ARGB32);
            _bake.SetTexture("_Surface", _surface); _bake.SetTexture("_EbbNoiseTex", Noise); _bake.SetVector("_Map", new Vector4(_map.W, _map.H)); _bake.SetVector("_Grid", new Vector4(1f / vw, 1f / vh)); _bake.SetVector("_Step", new Vector4(1f / perUnit, 1f / perUnit));
            var prev = RenderTexture.active;
            Graphics.Blit(_grid, raw, _bake, 0); Graphics.Blit(raw, _field, _bake, 1); Graphics.Blit(raw, _shade, _bake, 2); Graphics.Blit(null, _splat, _bake, 3);
            RenderTexture.active = prev; raw.Release(); Object.Destroy(raw); Object.Destroy(_grid);
            Publish();
        }
        float Slope(int x, int y) => _map.InBounds(x, y) ? _map.CellSlope(x, y) : 0;
        static RenderTexture Target(int w, int h, RenderTextureFormat f)
        {
            var rt = new RenderTexture(w, h, 0, f, RenderTextureReadWrite.Linear) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, useMipMap = false }; rt.Create(); return rt;
        }
        void Publish()
        {
            Shader.SetGlobalTexture(IdNoise, Noise); Shader.SetGlobalTexture(IdField, _field); Shader.SetGlobalTexture(IdShade, _shade);
            Shader.SetGlobalVector(IdMap, new Vector4(1f / _map.W, 1f / _map.H, _map.W, _map.H));
        }
        /// <summary>Some drivers drop render textures when a window is resized or a laptop sleeps; rebuild if that happened.</summary>
        public void Validate() { if (_field.IsCreated() && _shade.IsCreated() && _splat.IsCreated()) return; _field.Release(); _shade.Release(); _splat.Release(); Object.Destroy(_surface); Bake(); _terrain.SetTexture("_Splat", _splat); }

        public void Dispose()
        {
            Shader.SetGlobalVector(IdMap, Vector4.zero);
            foreach (var rt in new[] { _field, _shade, _splat }) if (rt != null) { rt.Release(); Object.Destroy(rt); }
            Object.Destroy(_surface); Object.Destroy(_bake); Object.Destroy(_terrain); Object.Destroy(_water); Object.Destroy(_quad);
        }
    }

    /// <summary>Ground textures, loaded once and kept. Anything the artists have not delivered gets a generated stand-in.</summary>
    static class GroundArt
    {
        static readonly string[] Names = { "silt", "salt", "cracked", "road", "rock", "deck" };
        static readonly Color[] Tints = { new Color(0.72f, 0.62f, 0.47f), new Color(0.90f, 0.86f, 0.77f), new Color(0.66f, 0.54f, 0.40f), new Color(0.52f, 0.48f, 0.43f), new Color(0.36f, 0.34f, 0.32f), new Color(0.50f, 0.42f, 0.33f) };
        static readonly Dictionary<string, Texture> Cache = new Dictionary<string, Texture>();

        public static void Apply(Material terrain, Material water, Material bake)
        {
            for (int i = 0; i < Names.Length; i++) terrain.SetTexture("_" + char.ToUpper(Names[i][0]) + Names[i].Substring(1), Get(Names[i], i));
            for (int i = 0; i < 3; i++) terrain.SetTexture("_Norm" + (char)('A' + i), Packed(Names[i * 2], Names[i * 2 + 1], bake));
            water.SetTexture("_WaterN", Get("water_n", -1)); water.SetTexture("_Foam", Get("foam", -2));
        }

        static Texture Get(string name, int kind)
        {
            if (Cache.TryGetValue(name, out var t) && t != null) return t;
            t = Resources.Load<Texture2D>("Art/Ground/" + name);
            if (t == null) { Debug.LogWarning("Missing ground art: " + name); t = kind >= 0 ? Colour(Tints[kind], kind * 31) : kind == -1 ? Normals(5) : FoamAlpha(); }
            t.wrapMode = TextureWrapMode.Repeat; Cache[name] = t; return t;
        }

        /// <summary>Six normal maps would blow WebGL's 16 sampler limit, so they travel in pairs.</summary>
        static Texture Packed(string a, string b, Material bake)
        {
            string key = a + "+" + b; if (Cache.TryGetValue(key, out var t) && t != null && ((RenderTexture)t).IsCreated()) return t;
            Texture na = Resources.Load<Texture2D>("Art/Ground/" + a + "_n"), nb = Resources.Load<Texture2D>("Art/Ground/" + b + "_n");
            var rt = new RenderTexture(1024, 1024, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear) { useMipMap = true, autoGenerateMips = false, wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, name = key };
            rt.Create(); bake.SetTexture("_AltA", na != null ? na : Texture2D.normalTexture); bake.SetTexture("_AltB", nb != null ? nb : Texture2D.normalTexture);
            var prev = RenderTexture.active; Graphics.Blit(null, rt, bake, 4); RenderTexture.active = prev; rt.GenerateMips();
            if (na != null) Resources.UnloadAsset(na); if (nb != null) Resources.UnloadAsset(nb);
            Cache[key] = rt; return rt;
        }

        static float Tile(float x, float y, int period, int seed)
        {
            int xi = Mathf.FloorToInt(x), yi = Mathf.FloorToInt(y); float fx = x - xi, fy = y - yi; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
            float R(int a, int b) { a = ((a % period) + period) % period; b = ((b % period) + period) % period; uint h = (uint)(a * 374761393 + b * 668265263 + seed * 69069); h = (h ^ (h >> 13)) * 1274126177; return ((h ^ (h >> 16)) & 0xffff) / 65535f; }
            return Mathf.Lerp(Mathf.Lerp(R(xi, yi), R(xi + 1, yi), fx), Mathf.Lerp(R(xi, yi + 1), R(xi + 1, yi + 1), fx), fy);
        }
        static float Fractal(int x, int y, int n, int seed) { float v = 0, a = 0.5f; for (int p = 8; p <= 128; p *= 2) { v += a * Tile(x * p / (float)n, y * p / (float)n, p, seed + p); a *= 0.62f; } return v / 1.2f; }
        static Texture2D Make(int n, bool linear, System.Func<int, int, Color> f) { var t = new Texture2D(n, n, TextureFormat.RGBA32, true, linear); var px = new Color[n * n]; for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) px[y * n + x] = f(x, y); t.SetPixels(px); t.Apply(true, true); return t; }
        static Texture2D Colour(Color tint, int seed) => Make(256, false, (x, y) => { float v = Fractal(x, y, 256, seed), w = Fractal(x + 2, y - 2, 256, seed); var c = tint * (0.78f + v * 0.36f + (v - w) * 2.2f); c.a = 1; return c; });
        static Texture2D Normals(int seed) => Make(256, true, (x, y) => { float v = Fractal(x, y, 256, seed); return new Color(0.5f + (v - Fractal(x + 1, y, 256, seed)) * 3, 0.5f + (v - Fractal(x, y + 1, 256, seed)) * 3, 1, 1); });
        static Texture2D FoamAlpha() => Make(256, false, (x, y) => new Color(1, 1, 1, Mathf.Clamp01(Fractal(x, y, 256, 9) * 3 - 1.2f)));
    }
}
