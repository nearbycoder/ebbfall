using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The chart of the Meridin Basin over a whole page: a photographed sheet with real water on it. Everything is placed in chart units, 1920 by 1080 from
    /// the top left of what a 16:9 screen shows; the sheet itself is 2580 wide, so wide screens see more, and narrow ones see the table it lies on. ToPage turns chart units into page units.
    /// </summary>
    public class SeaChart : VisualElement
    {
        static readonly int IdPlace = Shader.PropertyToID("_Place"), IdTide = Shader.PropertyToID("_Tide"), IdLamp = Shader.PropertyToID("_Lamp"), IdBeam = Shader.PropertyToID("_Beam"), IdSweep = Shader.PropertyToID("_Sweep"), IdClock = Shader.PropertyToID("_Clock");
        sealed class Clock : SeaThing { public SeaChart Of; protected override bool Step(float dt) { Of.Run(dt); return false; } protected override void Paint(SeaPen pen) { } }
        Material _m; float _level = -1, _swell = 0.3f, _chop = 0.3f, _bore = 9999, _lamp, _low; Vector2 _at; bool _placed;
        /// <summary>How high the sea stands: 0.17 only the old trenches, 0.6 the whole basin.</summary>
        public float Level = 0.17f;
        /// <summary>How rough it is, 0 calm, 1 squall.</summary>
        public float Rough = 0.35f;
        /// <summary>Where the lantern is held, chart units, and how far it reaches.</summary>
        public Vector2 Lantern; public float Reach = 430, Light = 1;
        /// <summary>The lighthouse: direction in radians, strength.</summary>
        public Vector2 House; public float Beam, BeamAngle;
        /// <summary>A second, steady lamp.</summary>
        public Vector3 Steady; public float SteadyLight;
        /// <summary>Darkness of the room, 0..1.</summary>
        public float Dark = 0.35f;
        public Vector2 LanternAt => _at; public float BoreAt => _bore; public bool BoreRunning => _bore > -900 && _bore < 9000;
        public float Scale { get; private set; } = 1; public Vector2 Corner { get; private set; }

        public SeaChart()
        {
            Sea.Init(); pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.top = style.bottom = 0; var e = UiRoot.I.Edge; style.left = -e.x; style.right = -e.y; /* the table goes on beside a phone's notch */ Fresh(); generateVisualContent += Draw; Add(new Clock { Of = this });
            RegisterCallback<AttachToPanelEvent>(_ => { if (_m == null) Fresh(); }); RegisterCallback<DetachFromPanelEvent>(_ => { if (_m != null) { Object.Destroy(_m); _m = null; } });
        }
        void Fresh() { _m = new Material(Shader.Find("Ebbfall/SeaChart")) { name = "SeaChart" }; _m.SetTexture("_Sheet", Shore.Tex("chart")); _m.SetTexture("_Ground", Shore.Tex("ground")); _m.SetTexture("_Noise", Ui.Tex("UI/Sea/noise")); style.unityMaterial = new MaterialDefinition(_m); }
        /// <summary>Fit the chart to a page of this size.</summary>
        public void Fit(Vector2 page) { Scale = Mathf.Max(Mathf.Min(page.y / 1080, page.x / 1830), UiRoot.I.Whole.x / 2580); Corner = new Vector2((page.x - 1920 * Scale) * 0.5f, (page.y - 1080 * Scale) * 0.5f); }
        public Vector2 ToPage(Vector2 c) => Corner + c * Scale;
        /// <summary>Be there at once, without the water rising.</summary>
        public void Settle() { _level = Level; _swell = _chop = Rough; _at = Lantern; _placed = true; }
        /// <summary>A wave that crosses the whole sheet from the open sea.</summary>
        public void Bore() => _bore = 2320;

        void Run(float dt)
        {
            if (_m == null) return; if (_level < 0) _level = Level; if (!_placed) { _placed = true; _at = Lantern; } _level = Sea.Ease(_level, Level, 0.012f, dt); _swell = Sea.Ease(_swell, Rough, 0.03f, dt); _chop = Sea.Ease(_chop, Rough, 0.03f, dt); _at = Sea.Ease(_at, Lantern, 0.085f, dt); _lamp = Sea.Ease(_lamp, Light, 0.06f, dt); _low = Sea.Ease(_low, SteadyLight, 0.08f, dt); if (BoreRunning) _bore -= dt * 1050;
            float m = Sea.Motion, breathe = Mathf.Sin(Sea.T * 0.42f) * 0.012f * m; _m.SetVector(IdPlace, new Vector4(Corner.x, Corner.y, 1 / Scale, Dark)); _m.SetVector(IdTide, new Vector4(_level + breathe, (0.35f + _swell) * m, 0.25f + _chop, BoreRunning ? _bore : -9000)); Vector2 sway = new Vector2(Mathf.Sin(Sea.T * 0.9f), Mathf.Cos(Sea.T * 0.7f)) * 5 * m;
            _m.SetVector(IdLamp, new Vector4(_at.x + sway.x, _at.y + sway.y, Reach, _lamp * Sea.Lamp)); _m.SetVector(IdBeam, new Vector4(House.x, House.y, Mathf.Repeat(BeamAngle + Mathf.PI, Mathf.PI * 2) - Mathf.PI, Beam)); _m.SetVector(IdSweep, new Vector4(Steady.x, Steady.y, Steady.z, _low * Sea.Lamp)); _m.SetFloat(IdClock, Sea.T);
        }
        void Draw(MeshGenerationContext c)
        {
            var r = contentRect; if (!(r.width > 1)) return; c.AllocateTempMesh(ExtraVertexChannels.TexCoord1 | ExtraVertexChannels.TexCoord2, 4, 6, out UIMesh m); var v = m.vertices; var i = m.indices; var a = m.uv1; var b = m.uv2;
            for (int k = 0; k < 4; k++) { float x = k == 1 || k == 2 ? r.width : 0, y = k > 1 ? r.height : 0; v[k] = new Vertex { position = new Vector3(x, y, Vertex.nearZ), tint = new Color32(255, 255, 255, 255) }; a[k] = new Vector4(0, 0, x - UiRoot.I.Edge.x, y); b[k] = Vector4.zero; }
            i[0] = 0; i[1] = 1; i[2] = 2; i[3] = 0; i[4] = 2; i[5] = 3; c.DrawMesh(ref m, null, TextureOptions.SkipDynamicAtlas);
        }
    }
}
