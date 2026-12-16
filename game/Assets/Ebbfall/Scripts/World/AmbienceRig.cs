using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>Light, colour and weather for the current battlefield. Follows whatever Ambience the World hands it.</summary>
    public class AmbienceRig : MonoBehaviour
    {
        static readonly int IdWeather = Shader.PropertyToID("_EbbWeather"), IdWind = Shader.PropertyToID("_EbbWind"), IdShallow = Shader.PropertyToID("_EbbWaterShallow"), IdDeep = Shader.PropertyToID("_EbbWaterDeep"), IdFlash = Shader.PropertyToID("_Flash"), IdNight = Shader.PropertyToID("_EbbNight");
        public Ambience Current { get; private set; } = new Ambience();
        /// <summary>True when lamps should be lit: windows, buoys, searchlights.</summary>
        public bool Dark => Current.HeadlightIntensity > 0.01f || Current.LightIntensity < 0.55f;
        /// <summary>0 = broad daylight, 1 = full night. Lamps fade in with it.</summary>
        public float Night01 { get; private set; }
        Light2D _sun; Volume _volume; VolumeProfile _profile; Bloom _bloom; Vignette _vignette; ColorAdjustments _grade; FilmGrain _grain;
        Material _low, _high; float _flash, _nextBolt = 6, _thunderIn = -1; int _pulses; float _nextPulse; GullFlock _gulls;

        public static AmbienceRig Create(Transform parent, MapData map)
        {
            var go = new GameObject("Ambience"); go.transform.SetParent(parent, false); var r = go.AddComponent<AmbienceRig>();
            r._sun = new GameObject("Sun").AddComponent<Light2D>(); r._sun.transform.SetParent(go.transform, false); r._sun.lightType = Light2D.LightType.Global; r._sun.intensity = 1;
            r._volume = go.AddComponent<Volume>(); r._volume.isGlobal = true; r._volume.priority = 10; var p = r._profile = ScriptableObject.CreateInstance<VolumeProfile>(); r._volume.sharedProfile = p;
            r._bloom = p.Add<Bloom>(true); r._vignette = p.Add<Vignette>(true); r._grade = p.Add<ColorAdjustments>(true); r._grain = p.Add<FilmGrain>(true);
            r._bloom.threshold.value = 0.96f; r._bloom.scatter.value = 0.62f; r._bloom.tint.value = new Color(1, 0.90f, 0.79f); r._bloom.clamp.value = 24; r._bloom.dirtIntensity.value = 0;
            r._vignette.color.value = Palette.Deep; r._vignette.smoothness.value = 0.55f; r._vignette.rounded.value = false; r._vignette.center.value = new Vector2(0.5f, 0.5f);
            r._grain.type.value = FilmGrainLookup.Thin1; r._grain.response.value = 0.75f;
            var mesh = new Mesh { name = "Screen" }; mesh.SetVertices(new List<Vector3> { new Vector3(-1, -1), new Vector3(-1, 1), new Vector3(1, 1), new Vector3(1, -1) }); mesh.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0); mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 10000);
            r._low = r.Screen("Low weather", mesh, 0, Layers.Air, -32000); r._high = r.Screen("High weather", mesh, 1, Layers.Overlay, -100);
            r._gulls = GullFlock.Create(go.transform, map);
            SaveSystem.SettingsChanged += r.ApplyQuality; Fidelity.Changed += r.ApplyQuality; r.ApplyQuality(); return r;
        }
        Material Screen(string name, Mesh mesh, float layer, string sorting, int order)
        {
            var m = new Material(Shader.Find("Ebbfall/Weather")); m.SetFloat("_Layer", layer);
            var go = new GameObject(name); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>().sharedMesh = mesh; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.sortingLayerName = sorting; r.sortingOrder = order; r.shadowCastingMode = ShadowCastingMode.Off; return m;
        }
        void OnDestroy()
        {
            SaveSystem.SettingsChanged -= ApplyQuality; Fidelity.Changed -= ApplyQuality; Destroy(_profile); Destroy(_low); Destroy(_high);
            Shader.SetGlobalVector(IdWeather, new Vector4(0, 0, 0, 1));
        }

        public void Apply(Ambience a)
        {
            Current = a; Night01 = Mathf.Clamp01(Mathf.InverseLerp(0.85f, 0.35f, a.LightIntensity) + a.HeadlightIntensity * 0.5f); Shader.SetGlobalFloat(IdNight, Night01);
            _bloom.intensity.value = a.Bloom * 1.25f; _vignette.intensity.value = a.Vignette; _grade.colorFilter.value = a.Tint; _grade.saturation.value = a.Saturation + a.Rain * 9 + a.Fog * 5; _grade.contrast.value = a.Contrast + a.Rain * 9 + a.Fog * 4; _grade.postExposure.value = a.Rain * 0.24f;      // weather flattens and darkens a picture; give some of it back
            // Directional light means little under cloud, dust or a night sky.
            float sun = Mathf.Clamp01(1 - a.Rain * 0.75f - a.Fog * 0.45f - Mathf.Max(0, a.Dust - 0.5f) * 0.9f) * Mathf.Lerp(1, 0.35f, Night01);
            Shader.SetGlobalVector(IdWeather, new Vector4(a.Rain, a.Dust, a.Fog, sun)); Shader.SetGlobalColor(IdShallow, a.WaterShallow); Shader.SetGlobalColor(IdDeep, a.WaterDeep);
            float speed = a.Wind.magnitude; Vector2 dir = speed > 0.05f ? a.Wind / speed : new Vector2(0.96f, -0.26f); Shader.SetGlobalVector(IdWind, new Vector4(dir.x, dir.y, speed, Mathf.Clamp(a.Wind.x * 0.055f, -0.5f, 0.5f)));
        }

        void ApplyQuality()
        {
            int q = Fidelity.Grade; _bloom.active = true; _bloom.highQualityFiltering.value = Fidelity.FineBloom; _bloom.downscale.value = q >= 1 ? BloomDownscaleMode.Half : BloomDownscaleMode.Quarter; _bloom.maxIterations.value = q >= 2 ? 6 : 4;
            _grain.active = Fidelity.Grain > 0; _grain.intensity.value = 0.14f;
        }

        void Update()
        {
            float dt = Time.deltaTime; if (dt <= 0) return;
            if (Current.Lightning > 0.01f)
            {
                if ((_nextBolt -= dt) <= 0) { _nextBolt = Random.Range(3.5f, 11f) / Mathf.Lerp(0.45f, 1.5f, Current.Lightning); _pulses = Random.Range(2, 4); _nextPulse = 0; _thunderIn = Random.Range(0.5f, 2.4f); }
                if (_pulses > 0 && (_nextPulse -= dt) <= 0) { _pulses--; _nextPulse = Random.Range(0.05f, 0.14f); _flash = Mathf.Max(_flash, Random.Range(0.55f, 1f)); }
                if (_thunderIn > 0 && (_thunderIn -= dt) <= 0 && CameraRig.I != null) AudioDirector.Play("thunder", CameraRig.I.View.center, 0.9f);
            }
            _flash = Mathf.MoveTowards(_flash, 0, dt * (SaveSystem.Data.Settings.ReduceFlashes ? 0.7f : 4.5f)); float f = _flash * _flash * (SaveSystem.Data.Settings.ReduceFlashes ? 0.12f : 1f) * Mathf.Clamp01(0.4f + Current.Lightning);
            _sun.color = Color.Lerp(Current.GlobalLight, new Color(0.80f, 0.88f, 1f), f * 0.8f); _sun.intensity = Current.LightIntensity + f * 1.15f; _high.SetFloat(IdFlash, f * 0.05f);
        }
    }
}
