using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    public static partial class Fx
    {
        static partial void PlayImpl(string id, Vector2 pos, float angleDeg, float scale, float height) => FxSystem.I?.Play(id, pos, angleDeg, scale, height);
        static partial void DecalImpl(string id, Vector2 pos, float angleDeg, float scale, float life) => FxSystem.I?.Decal(id, pos, angleDeg, scale, life);
        static partial void ShakeImpl(float amount, Vector2 at) => FxSystem.I?.Shake(amount, at);
        static partial void TextImpl(string text, Vector2 pos, Color color) => FxSystem.I?.Text(text, pos, color);
        /// <summary>Keep an effect running for a while: fire_loop, steam, smoke_column, sparks. Follows `follow` if given and stops when it is destroyed.</summary>
        public static void Loop(string id, Vector2 pos, float scale, float seconds, Transform follow = null, float height = 0) => FxSystem.I?.Loop(id, pos, scale, seconds, follow, height);
        /// <summary>Stop loops started within `radius` of a point.</summary>
        public static void StopLoops(Vector2 pos, float radius) => FxSystem.I?.StopLoops(pos, radius);
        /// <summary>Brief pop of coloured light on the battlefield.</summary>
        public static void Light(Vector2 pos, Color color, float radius, float intensity, float seconds, float height = 0) => FxSystem.I?.Light(pos, height, color, radius, intensity, seconds);
    }

    /// <summary>
    /// Every transient effect in the game, simulated on the CPU in flat arrays and drawn from one atlas in two batches:
    /// things that hug the ground (under the machines) and things in the air. Ground marks live in a third, shader-aged mesh.
    /// The looks themselves are in FxSystem.Recipes.cs.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public partial class FxSystem : MonoBehaviour
    {
        struct P
        {
            public float X, Y, Z, Vx, Vy, Vz;       // ground position plus height
            public float Age, Life, S0, S1, Aspect, Rot, Spin, Drag, Grav, Wind, Stretch;
            public float Alpha, In, Out, Gain, Add, Lit, F0, F1, Slow, Hot;     // Slow > 0 lingers on the early frames, Hot is extra glow that dies quickly
            public short Region; public byte Flags; public Color32 Tint;
        }
        const byte Bounce = 1, Linear = 2;
        class Region { public int w, h, frames; public float fps, lift; public bool loop; public ushort[] Uv; }
        [Serializable] class AtlasFile { public int width, height; public RegionFile[] regions; }
        [Serializable] class RegionFile { public string id; public int x, y, w, h, cols, frames; public float fps, lift; public bool loop; }
        [StructLayout(LayoutKind.Sequential)] struct Vert { public Vector3 Pos; public Color32 Tint; public ushort U0, V0, U1, V1; public Color32 K; }
        [StructLayout(LayoutKind.Sequential)] struct Mark { public Vector3 Pos; public Color32 Tint; public Vector2 Uv, Life; }

        // ---- lifetime
        static FxSystem _i; static bool _quitting;
        public static FxSystem I { get { if (_i == null && !_quitting && Application.isPlaying) { var go = new GameObject("Fx"); DontDestroyOnLoad(go); _i = go.AddComponent<FxSystem>(); } return _i; } }
        /// <summary>Clear the stage. Called when a new battlefield is built.</summary>
        public static void Reset() { if (_i != null) _i.Clear(); }
        /// <summary>Live particles right now, for tests and tuning.</summary>
        public static int Count { get { int n = 0; if (_i != null) foreach (var c in _i._n) n += c; return n; } }

        // Draw order inside the air batch follows the pool order: smoke, then fire, then sparks.
        enum Pool { Low, Smoke, Fire, Spark }
        static readonly int[] Caps = { 800, 1200, 600, 1000 };
        readonly P[][] _p = new P[4][]; readonly int[] _n = new int[4]; P _spill;
        readonly List<Region> _regions = new List<Region>(); readonly Dictionary<string, short> _regionId = new Dictionary<string, short>();
        Vert[] _lowV, _airV; Mesh _low, _air; Material _mat, _decalMat;
        const MeshUpdateFlags Quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers | MeshUpdateFlags.DontResetBoneBounds;
        static readonly Bounds Everywhere = new Bounds(Vector3.zero, Vector3.one * 20000);

        void Awake()
        {
            Application.quitting += () => _quitting = true;
            for (int k = 0; k < 4; k++) _p[k] = new P[Caps[k]];
            LoadAtlas(); var tex = Resources.Load<Texture2D>("Art/FX/fx_atlas"); if (tex == null) { Debug.LogWarning("Art/FX/fx_atlas is missing: effects will be invisible"); tex = Texture2D.blackTexture; }
            _mat = new Material(Shader.Find("Ebbfall/FxParticle")) { mainTexture = tex }; _decalMat = new Material(Shader.Find("Ebbfall/FxDecal")) { mainTexture = tex };
            _lowV = new Vert[Caps[0] * 4]; _airV = new Vert[(Caps[1] + Caps[2] + Caps[3]) * 4];
            var layout = new[] { new VertexAttributeDescriptor(VertexAttribute.Position), new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4), new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm16, 4), new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UNorm8, 4) };
            _low = Batch("Fx low", _lowV.Length, layout, _mat, Layers.Shadow, 31000); _air = Batch("Fx air", _airV.Length, layout, _mat, Layers.Fx, 0);
            _marksV = new Mark[MarkCap * 4]; _marks = Batch("Ground marks", _marksV.Length, new[] { new VertexAttributeDescriptor(VertexAttribute.Position), new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4), new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2), new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float32, 2) }, _decalMat, Layers.Decal, 100);
            for (int i = 0; i < _lights.Length; i++)
            {
                var l = new GameObject("Pop").AddComponent<Light2D>(); l.transform.SetParent(transform, false); l.lightType = Light2D.LightType.Point; l.pointLightInnerAngle = l.pointLightOuterAngle = 360; l.pointLightInnerRadius = 0; l.falloffIntensity = 0.72f; l.shadowsEnabled = false; l.enabled = false; _lights[i].L = l;
            }
            BuildRecipes(); GameEvents.UnitDestroyed += OnUnitDestroyed; GameEvents.UnitDamaged += OnUnitDamaged;
        }
        void OnDestroy() { GameEvents.UnitDestroyed -= OnUnitDestroyed; GameEvents.UnitDamaged -= OnUnitDamaged; Font.textureRebuilt -= OnFontRebuilt; if (_i == this) _i = null; Destroy(_low); Destroy(_air); Destroy(_marks); Destroy(_mat); Destroy(_decalMat); if (_textMat != null) Destroy(_textMat); }

        Mesh Batch(string name, int verts, VertexAttributeDescriptor[] layout, Material mat, string layer, int order)
        {
            var m = new Mesh { name = name }; m.MarkDynamic(); m.SetVertexBufferParams(verts, layout); int quads = verts / 4; var idx = new ushort[quads * 6];
            for (int i = 0, v = 0; i < idx.Length; i += 6, v += 4) { idx[i] = (ushort)v; idx[i + 1] = (ushort)(v + 1); idx[i + 2] = (ushort)(v + 2); idx[i + 3] = (ushort)v; idx[i + 4] = (ushort)(v + 2); idx[i + 5] = (ushort)(v + 3); }
            m.SetIndexBufferParams(idx.Length, IndexFormat.UInt16); m.SetIndexBufferData(idx, 0, 0, idx.Length, Quiet); SetCount(m, 0); m.bounds = Everywhere;
            var go = new GameObject(name); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>().sharedMesh = m; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; r.sortingLayerName = layer; r.sortingOrder = order; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; return m;
        }
        static void SetCount(Mesh m, int quads) { m.subMeshCount = 1; m.SetSubMesh(0, new SubMeshDescriptor(0, quads * 6) { bounds = Everywhere, vertexCount = quads * 4 }, Quiet); }

        void LoadAtlas()
        {
            var json = Resources.Load<TextAsset>("Art/FX/fx_atlas"); if (json == null) { Debug.LogWarning("Art/FX/fx_atlas.json is missing"); return; }
            var f = JsonUtility.FromJson<AtlasFile>(json.text);
            foreach (var r in f.regions)
            {
                var g = new Region { w = r.w, h = r.h, frames = r.frames, fps = r.fps, lift = r.lift, loop = r.loop, Uv = new ushort[r.frames * 4] };
                for (int i = 0; i < r.frames; i++)
                {
                    float x = r.x + i % r.cols * r.w, y = r.y + i / r.cols * r.h; const float In = 0.75f; ushort U(float v, int size) => (ushort)Mathf.RoundToInt(v / size * 65535);
                    g.Uv[i * 4] = U(x + In, f.width); g.Uv[i * 4 + 1] = U(f.height - y - r.h + In, f.height); g.Uv[i * 4 + 2] = U(x + r.w - In, f.width); g.Uv[i * 4 + 3] = U(f.height - y - In, f.height);
                }
                _regionId[r.id] = (short)_regions.Count; _regions.Add(g);
            }
        }
        short Art(string id) => _regionId.TryGetValue(id, out var i) ? i : (short)0;

        void Clear() { for (int k = 0; k < 4; k++) _n[k] = 0; _loops.Clear(); Array.Clear(_marksV, 0, _marksV.Length); _markNext = 0; _markLo = 0; _markHi = MarkCap; _markCount = 0; for (int i = 0; i < _lights.Length; i++) { _lights[i].Life = 0; _lights[i].L.enabled = false; } foreach (var t in _texts) t.Hide(); _autoShake = 0; }

        // ---- emission
        /// <summary>A fresh particle with neutral settings. When a pool is full the result goes nowhere, which nobody can see in that much chaos.</summary>
        ref P Emit(Pool pool, short art, float x, float y, float z, float life, float s0, float s1)
        {
            int k = (int)pool; if (_n[k] >= Caps[k]) { Init(ref _spill, art, x, y, z, life, s0, s1); return ref _spill; }
            ref P p = ref _p[k][_n[k]++]; Init(ref p, art, x, y, z, life, s0, s1); return ref p;
        }
        void Init(ref P p, short art, float x, float y, float z, float life, float s0, float s1)
        {
            p = default; p.Region = art; p.X = x; p.Y = y; p.Z = z; p.Life = life; p.S0 = s0; p.S1 = s1; p.Aspect = 1; p.Alpha = 1; p.Out = 0.5f; p.Gain = 1; p.Lit = 1; p.Tint = White; int n = _regions.Count > 0 ? _regions[art].frames : 1; p.F1 = n - 1;
        }
        /// <summary>Is there room for decoration (dust, trails) without starving the explosions?</summary>
        bool Room(Pool pool) => _n[(int)pool] < Caps[(int)pool] * 0.72f;
        static readonly Color32 White = new Color32(255, 255, 255, 255);

        // ---- frame
        void LateUpdate()
        {
            float dt = Time.deltaTime; if (dt > 0) { TickLoops(dt); Simulate(Mathf.Min(dt, 0.05f)); TickLights(dt); TickTexts(dt); FlushShake(); }
            int low = Write(0, _lowV, 0); if (low > 0) _low.SetVertexBufferData(_lowV, 0, 0, low, 0, Quiet); SetCount(_low, low / 4);
            int air = Write(1, _airV, 0); air = Write(2, _airV, air); air = Write(3, _airV, air); if (air > 0) _air.SetVertexBufferData(_airV, 0, 0, air, 0, Quiet); SetCount(_air, air / 4);
            if (_markHi > _markLo) { _marks.SetVertexBufferData(_marksV, _markLo * 4, _markLo * 4, (_markHi - _markLo) * 4, 0, Quiet); SetCount(_marks, _markCount); _markLo = MarkCap; _markHi = 0; }
        }

        void Simulate(float dt)
        {
            var map = World.I != null ? World.I.Map : null; Vector2 wind = World.I != null ? World.I.Ambience.Wind : Vector2.zero; float blow = wind.magnitude; if (blow > 0.01f) wind *= Mathf.Max(blow, 1.3f) / blow * 0.46f;      // smoke always leans a little
            for (int k = 0; k < 4; k++)
            {
                var a = _p[k]; int n = _n[k], w = 0;
                for (int i = 0; i < n; i++)
                {
                    ref P p = ref a[i]; p.Age += dt; if (p.Age >= p.Life) continue;
                    if (p.Age > 0)
                    {
                        if (p.Drag > 0) { float d = 1 / (1 + p.Drag * dt); p.Vx *= d; p.Vy *= d; p.Vz *= d; }
                        if (p.Grav != 0) p.Vz -= p.Grav * dt;
                        p.X += (p.Vx + wind.x * p.Wind) * dt; p.Y += (p.Vy + wind.y * p.Wind) * dt; p.Z += p.Vz * dt; p.Rot += p.Spin * dt;
                        if (p.Z < 0 && p.Grav > 0)
                        {
                            p.Z = 0; if ((p.Flags & Bounce) == 0) { p.Vx = p.Vy = p.Vz = 0; p.Spin = 0; if (p.Stretch > 0) continue; }
                            else if (map != null && map.DepthAt(new Vector2(p.X, p.Y)) > 0.08f) continue;   // sinks without a trace
                            else if (p.Vz < -1.6f) { p.Vz *= -0.38f; p.Vx *= 0.62f; p.Vy *= 0.62f; p.Spin *= 0.55f; } else { p.Vx = p.Vy = p.Vz = p.Spin = 0; p.Grav = 0; }
                        }
                    }
                    if (w != i) a[w] = p; w++;
                }
                _n[k] = w;
            }
        }

        int Write(int pool, Vert[] v, int at)
        {
            var a = _p[pool]; int n = _n[pool]; if (n == 0 || _regions.Count == 0) return at; var cam = CameraRig.I; Rect view = cam != null ? cam.View : new Rect(-1e5f, -1e5f, 2e5f, 2e5f);
            // Smoke and dust thin out over the machine being driven: you must always be able to see your own rig.
            var mine = pool == (int)Pool.Smoke && SquadController.I != null ? SquadController.I.Active : null; float ex = 0, ey = 0, er = 0; if (mine != null) { var e = mine.Pos; ex = e.x; ey = e.y + mine.Height * Proj.HeightToY; er = mine.Def.Radius + 0.4f; }
            for (int i = 0; i < n; i++)
            {
                ref P p = ref a[i]; if (p.Age < 0) continue; float t = p.Age / p.Life; float e = (p.Flags & Linear) != 0 ? t : 1 - (1 - t) * (1 - t); float size = p.S0 + (p.S1 - p.S0) * e;
                float y = p.Y + p.Z * Proj.HeightToY; if (p.X + size < view.xMin || p.X - size > view.xMax || y + size < view.yMin || y - size > view.yMax) continue;
                float al = p.Alpha; if (t < p.In) al *= t / p.In; if (t > 1 - p.Out) { float q = (1 - t) / p.Out; al *= q * (2 - q); } if (er > 0) { float dx = p.X - ex, dy = y - ey, near = size * 0.42f + er, d2 = (dx * dx + dy * dy) / (near * near); if (d2 < 1) al *= 0.26f + 0.74f * d2; } if (al < 0.004f) continue;
                var g = _regions[p.Region]; float cx = p.X, cy = y - g.lift * size, hx = size * 0.5f * p.Aspect, hy = size * 0.5f * g.h / g.w, c = 1, s = 0;
                if (p.Stretch > 0) { float vx = p.Vx, vy = p.Vy + p.Vz * Proj.HeightToY, sp = Mathf.Sqrt(vx * vx + vy * vy); if (sp > 0.01f) { c = vx / sp; s = vy / sp; } hy = size * 0.5f; hx = hy + sp * p.Stretch * 0.5f; cy = y; }
                else if (p.Rot != 0) { float r = p.Rot * Mathf.Deg2Rad; c = Mathf.Cos(r); s = Mathf.Sin(r); if (g.lift != 0) { float l = g.lift * size; cx = p.X + l * s; cy = y - l * c; } }
                float f = p.F0 + (p.F1 - p.F0) * (p.Slow > 0 ? t * (1 - p.Slow * (1 - t)) : t); int fa, fb; float blend = 0;
                if (g.loop) { f = p.F0 + p.Age * g.fps; fa = (int)f; blend = f - fa; fb = (fa + 1) % g.frames; fa %= g.frames; } else { fa = (int)f; fb = fa + 1 < g.frames && p.F1 != p.F0 ? fa + 1 : fa; blend = f - fa; }
                var uv = g.Uv; int ua = fa * 4, ub = fb * 4; Color32 tint = p.Tint; tint.a = (byte)(Mathf.Clamp01(al) * 255); float gain = p.Gain; if (p.Hot > 0) { float q = 1 - t; q *= q; q *= q; gain *= 1 + p.Hot * q * q; } var k = new Color32((byte)(blend * 255), (byte)Mathf.Clamp(gain * 31.875f, 0, 255), (byte)(p.Add * 255), (byte)(p.Lit * 255));
                float ax = c * hx, ay = s * hx, bx = -s * hy, by = c * hy; ref Vert v0 = ref v[at], v1 = ref v[at + 1], v2 = ref v[at + 2], v3 = ref v[at + 3]; at += 4;
                v0.Pos.x = cx - ax - bx; v0.Pos.y = cy - ay - by; v1.Pos.x = cx - ax + bx; v1.Pos.y = cy - ay + by; v2.Pos.x = cx + ax + bx; v2.Pos.y = cy + ay + by; v3.Pos.x = cx + ax - bx; v3.Pos.y = cy + ay - by;
                v0.U0 = v1.U0 = uv[ua]; v0.V0 = v3.V0 = uv[ua + 1]; v2.U0 = v3.U0 = uv[ua + 2]; v1.V0 = v2.V0 = uv[ua + 3]; v0.U1 = v1.U1 = uv[ub]; v0.V1 = v3.V1 = uv[ub + 1]; v2.U1 = v3.U1 = uv[ub + 2]; v1.V1 = v2.V1 = uv[ub + 3];
                v0.Tint = v1.Tint = v2.Tint = v3.Tint = tint; v0.K = v1.K = v2.K = v3.K = k;
            }
            return at;
        }

        // ---- ground marks: written once, aged by the shader
        const int MarkCap = 1400; Mark[] _marksV; Mesh _marks; int _markNext, _markLo = MarkCap, _markHi, _markCount; int _autoMark = -1; float _autoMarkTime; Vector2 _autoMarkPos;
        void AddMark(short art, Vector2 pos, float angle, float length, float width, Color32 tint, float alpha, float life, float u0 = 0, float u1 = 1)
        {
            if (_regions.Count == 0 || World.I == null) return; int at = _markNext; _markNext = (_markNext + 1) % MarkCap; WriteMark(at, art, pos, angle, length, width, tint, alpha, life, u0, u1);
        }
        void WriteMark(int slot, short art, Vector2 pos, float angle, float length, float width, Color32 tint, float alpha, float life, float u0, float u1)
        {
            var uv = _regions[art].Uv; float x0 = uv[0] / 65535f, y0 = uv[1] / 65535f, x1 = uv[2] / 65535f, y1 = uv[3] / 65535f, w = x1 - x0; x1 = x0 + w * u1; x0 += w * u0; var d = Proj.Dir(angle); Vector2 a = d * length * 0.5f, b = new Vector2(-d.y, d.x) * width * 0.5f; tint.a = (byte)(Mathf.Clamp01(alpha) * 255); var lf = new Vector2(World.I.Clock, life); int i = slot * 4;
            _marksV[i] = new Mark { Pos = pos - a - b, Tint = tint, Uv = new Vector2(x0, y0), Life = lf }; _marksV[i + 1] = new Mark { Pos = pos - a + b, Tint = tint, Uv = new Vector2(x0, y1), Life = lf }; _marksV[i + 2] = new Mark { Pos = pos + a + b, Tint = tint, Uv = new Vector2(x1, y1), Life = lf }; _marksV[i + 3] = new Mark { Pos = pos + a - b, Tint = tint, Uv = new Vector2(x1, y0), Life = lf };
            _markLo = Mathf.Min(_markLo, slot); _markHi = Mathf.Max(_markHi, slot + 1); _markCount = Mathf.Max(_markCount, slot + 1);
        }

        // ---- light pops
        struct Pop { public Light2D L; public float Age, Life, Peak; } readonly Pop[] _lights = new Pop[10];
        public void Light(Vector2 pos, float height, Color color, float radius, float intensity, float seconds)
        {
            if (!InView(pos, radius)) return; if (Calm) { intensity *= 0.25f; seconds *= 1.4f; }
            intensity *= Mathf.Lerp(0.4f, 1, World.I != null && World.I.Weather != null ? World.I.Weather.Night01 : 0);   // daylight swallows most of a flash
            int best = -1; float worst = intensity * radius; int cap = Quality == 0 ? 5 : _lights.Length;
            for (int i = 0; i < cap; i++) { float v = _lights[i].Life <= 0 ? -1 : _lights[i].L.intensity * _lights[i].L.pointLightOuterRadius; if (v < worst) { worst = v; best = i; } }
            if (best < 0) return; ref Pop p = ref _lights[best]; p.Age = 0; p.Life = seconds; p.Peak = intensity; p.L.transform.position = Proj.Lift(pos, height); p.L.color = color; p.L.pointLightOuterRadius = radius; p.L.intensity = intensity; p.L.enabled = true;
        }
        void TickLights(float dt) { for (int i = 0; i < _lights.Length; i++) { ref Pop p = ref _lights[i]; if (p.Life <= 0) continue; p.Age += dt; float t = p.Age / p.Life; if (t >= 1) { p.Life = 0; p.L.enabled = false; continue; } p.L.intensity = p.Peak * (1 - t) * (1 - t); } }

        // ---- shake. Explosions shake by themselves unless the caller shakes the same spot this frame.
        float _autoShake; Vector2 _autoShakeAt;
        public void Shake(float amount, Vector2 at)
        {
            if ((at - _autoShakeAt).sqrMagnitude < 16) _autoShake = 0; var cam = CameraRig.I; if (cam == null || amount <= 0) return; float d = Vector2.Distance(at, cam.Center), k = 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(9, 30, d)); cam.AddTrauma(amount * k);
        }
        void AutoShake(float amount, Vector2 at) { if (amount > _autoShake) { _autoShake = amount; _autoShakeAt = at; } }
        void FlushShake() { if (_autoShake > 0) { float a = _autoShake; _autoShake = 0; Shake(a, _autoShakeAt); } }

        static bool Calm => SaveSystem.Data.Settings.ReduceFlashes;
        static int Quality => Fidelity.Grade;
        internal static int Grade => Fidelity.Grade;
        internal static bool OutOfSight(Vector2 p, float margin) => !InView(p, margin);
        static bool InView(Vector2 p, float margin) { var c = CameraRig.I; if (c == null) return true; var v = c.View; return p.x > v.xMin - margin && p.x < v.xMax + margin && p.y > v.yMin - margin && p.y < v.yMax + margin; }

        // ---- floating text
        class Label { public TextMesh T; public MeshRenderer R; public Vector2 P; public float Age = 9; public Color C; public void Hide() { Age = 9; if (R != null) R.enabled = false; } }
        readonly Label[] _texts = NewLabels(); int _textNext; Font _font; Material _textMat; const float TextLife = 1.05f;
        static Label[] NewLabels() { var a = new Label[20]; for (int i = 0; i < a.Length; i++) a[i] = new Label(); return a; }
        void OnFontRebuilt(Font f) { if (f == _font && _textMat != null) _textMat.mainTexture = f.material.mainTexture; }
        public void Text(string text, Vector2 pos, Color color)
        {
            if (string.IsNullOrEmpty(text)) return;
            if (_font == null) { _font = Resources.Load<Font>("UI/Fonts/BarlowCondensed-Bold"); if (_font == null) _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf"); _textMat = new Material(Shader.Find("Ebbfall/WorldText")) { mainTexture = _font.material.mainTexture }; Font.textureRebuilt += OnFontRebuilt; }
            var l = _texts[_textNext]; _textNext = (_textNext + 1) % _texts.Length;
            if (l.T == null) { var go = new GameObject("Text"); go.transform.SetParent(transform, false); l.T = go.AddComponent<TextMesh>(); l.R = go.GetComponent<MeshRenderer>(); l.T.font = _font; l.T.fontSize = 56; l.T.characterSize = 0.13f; l.T.anchor = TextAnchor.MiddleCenter; l.T.alignment = TextAlignment.Center; l.T.richText = false; l.R.sharedMaterial = _textMat; l.R.sortingLayerName = Layers.Overlay; l.R.sortingOrder = -50; }
            l.T.text = text; l.P = pos; l.Age = 0; l.C = color; l.R.enabled = true; Pose(l);
        }
        static void Pose(Label l)
        {
            float t = l.Age / TextLife, pop = t < 0.12f ? Mathf.Lerp(0.5f, 1.14f, t / 0.12f) : Mathf.Lerp(1.14f, 1, Mathf.Clamp01((t - 0.12f) / 0.1f)), up = 1 - (1 - t) * (1 - t); l.T.transform.position = new Vector3(l.P.x, l.P.y + up * 1.15f, 0); l.T.transform.localScale = Vector3.one * pop; var c = l.C; c.a *= Mathf.Clamp01((1 - t) * 3.2f); l.T.color = c;
        }
        void TickTexts(float dt) { foreach (var l in _texts) { if (l.Age >= TextLife) continue; l.Age += dt; if (l.Age >= TextLife) { l.Hide(); continue; } Pose(l); } }

        // ---- loops
        struct Emitter { public string Id; public Vector2 P; public float Z, Scale, Left, Next; public Transform Follow; public bool Follows; } readonly List<Emitter> _loops = new List<Emitter>(64);
        public void Loop(string id, Vector2 pos, float scale, float seconds, Transform follow, float height)
        {
            for (int i = 0; i < _loops.Count; i++) { var e = _loops[i]; if (e.Id != id || e.Follow != follow || (e.P - pos).sqrMagnitude > 0.16f) continue; e.Left = Mathf.Max(e.Left, seconds); e.Scale = scale; e.P = pos; _loops[i] = e; return; }
            if (_loops.Count < 64) _loops.Add(new Emitter { Id = id, P = pos, Z = height, Scale = scale, Left = seconds, Follow = follow, Follows = follow != null });
        }
        public void StopLoops(Vector2 pos, float radius) { for (int i = _loops.Count - 1; i >= 0; i--) if ((_loops[i].P - pos).sqrMagnitude <= radius * radius) _loops.RemoveAt(i); }
        void TickLoops(float dt)
        {
            for (int i = _loops.Count - 1; i >= 0; i--)
            {
                var e = _loops[i]; e.Left -= dt; if (e.Left <= 0 || e.Follows && e.Follow == null) { _loops.RemoveAt(i); continue; }
                if (e.Follows) e.P = e.Follow.position; e.Next -= dt; if (e.Next <= 0) e.Next += Mathf.Max(0.02f, Pulse(e.Id, e.P, e.Z, e.Scale * Mathf.Clamp01(0.35f + e.Left * 0.4f))); if (e.Next < 0) e.Next = 0; _loops[i] = e;
            }
        }
    }
}
