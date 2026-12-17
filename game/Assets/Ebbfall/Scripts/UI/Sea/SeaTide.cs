using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The sea over a whole screen. Set Level (0 at the foot of the screen, 1 at the top) or LevelY and it rises or falls there with weight, bending and
    /// tinting whatever is in Behind. Add it before the words and objects that stand in it: SeaWords with Wet on turn green where they are under.
    /// The newest tide on screen is the one that words and Floating things follow.
    /// </summary>
    public class SeaTide : VisualElement
    {
        public const int Nodes = 33;
        static readonly int IdLine = Shader.PropertyToID("_Line"), IdView = Shader.PropertyToID("_View"), IdSurge = Shader.PropertyToID("_Surge"), IdSize = Shader.PropertyToID("_Size"), IdLook = Shader.PropertyToID("_Look"), IdWet = Shader.PropertyToID("_Wet"), IdWarm = Shader.PropertyToID("_Warm"), IdClock = Shader.PropertyToID("_Clock"), IdBehind = Shader.PropertyToID("_Behind"), GLine = Shader.PropertyToID("_SeaLine"), GSurge = Shader.PropertyToID("_SeaSurge");
        static SeaTide _top; static readonly Vector4[] Flat = new Vector4[9];
        /// <summary>The tide that words obey, or null.</summary>
        public static SeaTide Top => _top;

        Material _m; readonly float[] _y = new float[Nodes], _v = new float[Nodes]; readonly Vector4[] _packed = new Vector4[9]; float _line = float.NaN, _want = 1, _speed, _high, _wet, _clock, _left, _size = 1080; bool _set; Texture _behind; RenderTexture _snap; readonly Clock _tick;
        /// <summary>A tide needs no frame call: this child ticks it.</summary>
        sealed class Clock : SeaThing { public SeaTide Of; protected override bool Step(float dt) { Of.Run(dt); return false; } protected override void Paint(SeaPen pen) { } }

        /// <summary>Where the sea wants to stand: 0 foot of the screen, 1 top. Over 1 covers everything.</summary>
        public float Level { get => 1 - _want; set => _want = 1 - value; }
        /// <summary>The same in units from the top of the screen.</summary>
        public float LevelY { get => _want * _size; set => _want = value / _size; }
        /// <summary>Wave height in units.</summary>
        public float Waves = 8;
        /// <summary>How fast it follows: 0.06 is the menu cursor, 0.02 a slow flood.</summary>
        public float Pace = 0.06f;
        /// <summary>How thick the water is, 1 normal. Lower shows more of what is under it.</summary>
        public float Murk = 1;
        /// <summary>Draw Behind above the water as well (title art). Off over the running game.</summary>
        public bool PictureAbove;
        /// <summary>Darkness from the left edge, so words there read on any picture, 0..1.</summary>
        public float Dusk;
        /// <summary>Darkness over everything above the water, 0..1.</summary>
        public float Dim;
        /// <summary>Slow drift of the picture, in units.</summary>
        public Vector2 Drift; public float Zoom = 1.04f;
        /// <summary>Lamp light at the waterline; w is its strength.</summary>
        public Color Warm = new Color(1, 0.62f, 0.25f, 0);
        /// <summary>True once the water has stopped rising or falling.</summary>
        public bool Settled => _set && Mathf.Abs(_want - _line) * _size < 4;

        public SeaTide()
        {
            Sea.Init(); pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.top = style.bottom = 0; Reach(); Fresh();
            generateVisualContent += Draw; _tick = new Clock { Of = this }; Add(_tick); RegisterCallback<AttachToPanelEvent>(_ => { if (_m == null) Fresh(); _behindTide = _top; _top = this; _set = false; }); RegisterCallback<DetachFromPanelEvent>(_ => Gone());
        }
        SeaTide _behindTide; Vector2 _edge;
        /// <summary>Pages stop short of a phone's notch, the sea does not. Everybody outside counts x from the left of the page.</summary>
        void Reach() { _edge = UiRoot.I.Edge; style.left = -_edge.x; style.right = -_edge.y; }
        void Fresh() { _m = new Material(Shader.Find("Ebbfall/SeaTide")) { name = "SeaTide" }; _m.SetTexture("_Noise", Ui.Tex("UI/Sea/noise")); _m.SetTexture(IdBehind, _behind == null ? Texture2D.blackTexture : _behind); style.unityMaterial = new MaterialDefinition(_m); }
        void Gone() { if (_top == this) { _top = _behindTide != null && _behindTide.panel != null ? _behindTide : null; if (_top == null) Still(); } if (_snap != null) { _snap.Release(); UnityEngine.Object.Destroy(_snap); _snap = null; } if (_m != null) { UnityEngine.Object.Destroy(_m); _m = null; } }
        internal static void Still() { Shader.SetGlobalVector(GLine, new Vector4(99999, 0, 0, 1)); Shader.SetGlobalVectorArray(GSurge, Flat); }

        /// <summary>What lies under the water: a picture, or the frozen game from Snapshot. Null for plain murk.</summary>
        public Texture Behind { get => _behind; set { _behind = value; _m.SetTexture(IdBehind, value == null ? Texture2D.blackTexture : value); } }
        /// <summary>Photograph the running mission once and use it as what is under the water. Call it when the screen opens.</summary>
        public void Snapshot()
        {
            var rig = CameraRig.I; if (rig == null || rig.Cam == null) return; var cam = rig.Cam; int w = cam.pixelWidth, h = cam.pixelHeight; if (w < 8 || h < 8) return; if (_snap == null) _snap = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32) { name = "SeaSnapshot" };
            var req = new UniversalRenderPipeline.SingleCameraRequest { destination = _snap }; if (RenderPipeline.SupportsRenderRequest(cam, req)) RenderPipeline.SubmitRenderRequest(cam, req); else { var t = cam.targetTexture; cam.targetTexture = _snap; cam.Render(); cam.targetTexture = t; } Behind = _snap; Zoom = 1; Drift = Vector2.zero;
        }
        Action _then; float _until;
        /// <summary>Rise over the whole screen, then do something: the way to leave a page.</summary>
        public void Drown(Action then, float seconds = 0.62f) { _then = then; _until = seconds; Level = 1.12f; Pace = 0.075f; Splash(26); AudioDirector.PlayUi("splash_large", 0.5f); }
        /// <summary>Put the water somewhere at once, without travelling.</summary>
        public void Jump(float level) { Level = level; _line = _want; _speed = 0; _set = true; _high = _line; _wet = 0; }
        /// <summary>Throw the surface about. x in units from the left, or leave it out for the whole width.</summary>
        public void Splash(float force, float x = -1)
        {
            if (!float.IsFinite(x)) x = -1; /* asked for before the first layout */ if (x >= 0) x += _edge.x; force *= Sea.Motion; float w = Mathf.Max(1, layout.width); for (int i = 0; i < Nodes; i++) { float u = i / (Nodes - 1f), near = x < 0 ? (u - 0.5f) * force + (UnityEngine.Random.value - 0.5f) * force * 0.3f : force * Mathf.Exp(-Mathf.Pow((u - x / w) * 9, 2)); _v[i] += near; }
        }
        /// <summary>Height of the surface at x, in units from the top: the same sum the shaders draw.</summary>
        public float LineAt(float x) { x += _edge.x; float a = Waves * Sea.Motion, t = _clock; return (float.IsNaN(_line) ? _want : _line) * _size + (Mathf.Sin(x * 0.0051f + t * 1.1f) + 0.5f * Mathf.Sin(x * 0.0119f - t * 0.9f) + 0.16f * Mathf.Sin(x * 0.034f + t * 2.2f)) * a + SurgeAt(x); }
        /// <summary>Where a height in the picture, 0 top to 1 foot, is on the screen, in units from the top: to lay the water against a horizon.</summary>
        public float PictureY(float v) { float w = layout.width, h = layout.height; if (!(w > 8)) { w = UiRoot.I.Whole.x; h = UiRoot.I.Whole.y; } return h * ((v - 0.5f) / Tall(w / h) + 0.5f) + Drift.y; }
        /// <summary>The same across: 0 the left edge of the picture, 1 the right.</summary>
        public float PictureX(float u) { float w = UiRoot.I.Whole.x, pa = w / UiRoot.I.Whole.y, ta = _behind != null ? _behind.width / (float)_behind.height : pa; return w * ((u - 0.5f) * Zoom * (ta > pa ? ta / pa : 1) + 0.5f) + Drift.x - _edge.x; }
        /// <summary>How far the picture can be moved up or down before its edge shows.</summary>
        public float Slack { get { float w = UiRoot.I.Whole.x, h = UiRoot.I.Whole.y; return h * (1 / Tall(w / h) - 1) * 0.5f; } }
        float Tall(float pa) { float ta = _behind != null ? _behind.width / (float)_behind.height : pa; return (ta > pa ? 1 : ta / pa) / Zoom; }
        /// <summary>Slope of the surface at x, for things that ride it.</summary>
        public float SlopeAt(float x) => (LineAt(x + 14) - LineAt(x - 14)) / 28;
        float SurgeAt(float x) { float f = Mathf.Clamp01(x / Mathf.Max(1, layout.width)) * (Nodes - 1.001f); int i = (int)f; return Mathf.Lerp(_y[i], _y[i + 1], f - i); }

        void Run(float dt)
        {
            if (_edge != UiRoot.I.Edge) Reach();
            float w = layout.width, h = layout.height; if (!(w > 8)) return; _size = h; _clock = Sea.T; if (!_set) { _set = true; if (float.IsNaN(_line)) _line = _want; _high = _line; }
            // Heavy water: it gathers speed and overshoots a hair instead of sliding like a menu. The spring settles in about the time the old easing did.
            float k = Pace * 60 * 0.9f, acc = (_want - _line) * k * k - _speed * 1.75f * k; float was = _line; for (float s = dt; s > 0; s -= 0.0167f) { float q = Mathf.Min(s, 0.0167f); acc = (_want - _line) * k * k - _speed * 1.75f * k; _speed += acc * q; _line += _speed * q; }
            if (_line < was) _high = Mathf.Min(_high, _line); /* only water on its way down wets the glass, or it would never dry */ if (_speed > 0.02f && _line > _high + 0.01f) _wet = Mathf.Max(_wet, Mathf.Clamp01((_line - _high) * 5)); _wet = Mathf.MoveTowards(_wet, 0, dt * 0.22f); if (_wet <= 0) _high = _line; if (Sea.Calm) _wet = 0;
            _left = Mathf.Min(_left + dt, 0.05f); while (_left >= 1 / 60f) { _left -= 1 / 60f; for (int i = 0; i < Nodes; i++) { float l = _y[Mathf.Max(0, i - 1)], r = _y[Mathf.Min(Nodes - 1, i + 1)]; _v[i] += (l + r - 2 * _y[i]) * 0.16f - _y[i] * 0.018f; _v[i] *= 0.975f; } for (int i = 0; i < Nodes; i++) _y[i] += _v[i]; }
            for (int i = 0; i < Nodes; i++) { var p = _packed[i >> 2]; p[i & 3] = _y[i]; _packed[i >> 2] = p; } for (int i = Nodes; i < 36; i++) { var p = _packed[i >> 2]; p[i & 3] = _y[Nodes - 1]; _packed[i >> 2] = p; }
            Vector4 view = new Vector4(1 / w, -1 / h, 0, 1); if (_behind != null) { float ta = _behind.width / (float)_behind.height, pa = w / h, sx = 1, sy = 1; if (ta > pa) sx = pa / ta; else sy = ta / pa; sx /= Zoom; sy /= Zoom; view = new Vector4(sx / w, -sy / h, (1 - sx) * 0.5f + Drift.x / w * sx, 1 - (1 - sy) * 0.5f + Drift.y / h * sy); }
            if (_then != null && (_until -= dt) <= 0) { var go = _then; _then = null; schedule.Execute(go); }
            float waves = Waves * Sea.Motion; _m.SetVector(IdView, view); _m.SetVector(IdLine, new Vector4(_line * h, waves, 1, Murk)); _m.SetVectorArray(IdSurge, _packed); _m.SetVector(IdSize, new Vector4(w, h, 1 / w, 1 / h)); _m.SetVector(IdLook, new Vector4(PictureAbove && _behind != null ? 1 : 0, Dusk, Dim, _behind != null ? 1 : 0)); _m.SetVector(IdWet, new Vector4(_high * h, _wet, 0, 0)); _m.SetVector(IdWarm, Warm); _m.SetFloat(IdClock, _clock);
            if (_top == this) { Shader.SetGlobalVector(GLine, new Vector4(_line * h, waves, 1, 1)); Shader.SetGlobalVectorArray(GSurge, _packed); }
        }
        void Draw(MeshGenerationContext c)
        {
            var r = contentRect; if (!(r.width > 1)) return; c.AllocateTempMesh(ExtraVertexChannels.TexCoord1 | ExtraVertexChannels.TexCoord2, 4, 6, out UIMesh m); var v = m.vertices; var i = m.indices; var a = m.uv1; var b = m.uv2;
            for (int k = 0; k < 4; k++) { float x = k == 1 || k == 2 ? r.width : 0, y = k > 1 ? r.height : 0; v[k] = new Vertex { position = new Vector3(x, y, Vertex.nearZ), tint = new Color32(255, 255, 255, 255) }; a[k] = new Vector4(0, 0, x, y); b[k] = Vector4.zero; }
            i[0] = 0; i[1] = 1; i[2] = 2; i[3] = 0; i[4] = 2; i[5] = 3; c.DrawMesh(ref m, null, TextureOptions.SkipDynamicAtlas);
        }
    }
}
