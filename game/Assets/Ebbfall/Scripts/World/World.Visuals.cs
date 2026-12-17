using UnityEngine;

namespace Ebbfall
{
    public partial class World
    {
        static readonly int IdWater = Shader.PropertyToID("_EbbWater"), IdClock = Shader.PropertyToID("_EbbClock");
        TerrainView _terrain; AmbienceRig _ambience; MinimapView _minimap; float _rate, _surge, _lastLevel, _clock; Vector2 _scroll;
        /// <summary>Signed speed of the sea surface in units per second, smoothed. Zero when the water is still.</summary>
        public float WaterRate => _rate;
        public AmbienceRig Weather => _ambience;
        /// <summary>Seconds this battlefield has been alive, the time base of every world shader.</summary>
        public float Clock => _clock;

        partial void BuildVisuals()
        {
            FxSystem.Reset();
            _terrain = new TerrainView(Map, transform); _lastLevel = Map.WaterLevel;
            _ambience = AmbienceRig.Create(transform, Map); _minimap = new MinimapView(Map); DebrisField.Create(transform); PushGlobals();
        }
        partial void OnWaterChanged() { _minimap?.MarkWaterDirty(); }
        partial void ApplyAmbience(Ambience a) { if (_ambience != null) _ambience.Apply(a); }

        /// <summary>Top-down picture of the map (about 256 px): relief, surface and water. Refreshes itself while the sea moves.</summary>
        /// <summary>First sorting order on the Decal layer that is drawn over the sea. Marks the player has to see belong here; tracks and scorches stay under it.</summary>
        public const int OverWater = 30001;
        public Texture2D GetMinimap() => _minimap.Texture;

        void Update()
        {
            Fidelity.Tick(Time.unscaledDeltaTime); float dt = Time.deltaTime; if (dt > 0)
            {
                float v = (Map.WaterLevel - _lastLevel) / dt; _lastLevel = Map.WaterLevel; _rate = Mathf.Lerp(_rate, v, 1 - Mathf.Exp(-3 * dt));
                _surge = Mathf.MoveTowards(_surge, Mathf.Clamp01(Mathf.Abs(_rate) * 9f), dt * 0.7f); _clock += dt; _scroll += Ambience.Wind * dt;
            }
            _minimap.Tick(); _terrain.Validate(); PushGlobals(); TickProps();
        }
        void PushGlobals()
        {
            float wind = Mathf.Clamp01((Ambience.Wind.magnitude - 1.5f) / 7f);
            Shader.SetGlobalVector(IdWater, new Vector4(Map.WaterLevel, _rate, _surge, Mathf.Clamp01(wind + Ambience.Rain * 0.35f)));
            Shader.SetGlobalVector(IdClock, new Vector4(_clock, _scroll.x, _scroll.y, Fidelity.Grade));
        }
        void DisposeVisuals() { _terrain?.Dispose(); _minimap?.Dispose(); PropArt.Clear(); Shader.SetGlobalVector(IdFocus, Vector4.zero); }
    }
}
