using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>
    /// Follows the active rig with aim look-ahead, shake and scripted pans. The camera is always "rig position plus a
    /// smoothed offset": the rig itself is never low-pass filtered, so it cannot jitter against the picture.
    /// </summary>
    [DefaultExecutionOrder(500)]
    public partial class CameraRig : MonoBehaviour
    {
        public static CameraRig I { get; private set; }
        public Camera Cam { get; private set; }
        public float BaseSize = 10.5f;
        /// <summary>Scripted override: look here instead of at the active rig. Null to release.</summary>
        public Vector2? Focus; public float FocusSize = 0;
        /// <summary>Extra look-ahead in world units, for a mission with something huge to keep in the picture. The rig stays in control. Zero to release.</summary>
        public Vector2 Lean;
        /// <summary>Where the camera is looking, without shake.</summary>
        public Vector2 Center { get; private set; }
        Vector2 _offset, _offsetVel, _anchor, _velocity; bool _hasAnchor; object _anchorKey; float _size, _sizeVel, _trauma, _shakeClock;

        public static CameraRig Create()
        {
            var go = new GameObject("CameraRig"); var r = go.AddComponent<CameraRig>(); I = r; r._size = r.BaseSize;
            r.Cam = go.AddComponent<Camera>(); r.Cam.orthographic = true; r.Cam.orthographicSize = r.BaseSize; r.Cam.clearFlags = CameraClearFlags.SolidColor;
            r.Cam.backgroundColor = Palette.Deep; r.Cam.nearClipPlane = -50; r.Cam.farClipPlane = 50; go.AddComponent<AudioListener>(); go.tag = "MainCamera";
            r.Cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            if (Application.isBatchMode) go.AddComponent<BatchModeRenderer>();
            return r;
        }
        void OnDestroy() { if (I == this) I = null; }

        void LateUpdate()
        {
            float dt = Time.deltaTime; if (dt <= 0) return;
            var squad = SquadController.I; var rig = squad != null ? squad.Active : null;
            Vector2 anchor; Vector2 lead = Vector2.zero; float size = BaseSize; float ease;
            if (Focus.HasValue) { anchor = Focus.Value; if (FocusSize > 0) size = FocusSize; SetAnchor(this, anchor); _velocity = Vector2.zero; ease = 0.55f; }
            else if (rig != null)
            {
                anchor = rig.Position; bool same = ReferenceEquals(_anchorKey, rig);
                if (same) _velocity = Vector2.Lerp(_velocity, Vector2.ClampMagnitude((anchor - _anchor) / dt, 18), 1 - Mathf.Exp(-5 * dt)); else _velocity = Vector2.zero;
                SetAnchor(rig, anchor); float speed = _velocity.magnitude;
                lead = _velocity * 0.34f;
                // Aim is read in screen terms, so looking ahead cannot feed back into the aim point itself.
                var aim = squad.AimPoint - Center; float reach = _size * 0.9f; if (squad.InputEnabled && aim.sqrMagnitude > 0.01f && squad.AimPoint.sqrMagnitude > 0.01f) lead += Vector2.ClampMagnitude(aim, reach) * 0.24f;
                lead = Vector2.ClampMagnitude(lead, _size * 0.46f) + Lean; size = BaseSize + Mathf.SmoothStep(0, 1, Mathf.InverseLerp(4, 12, speed)) * 1.7f + (rig.IsAir ? 1.2f : 0); ease = 0.34f;
            }
            else { anchor = _hasAnchor ? _anchor : Center; ease = 0.5f; }

            _offset = Vector2.SmoothDamp(_offset, lead, ref _offsetVel, ease, 200, dt);
            _size = Mathf.SmoothDamp(_size, size, ref _sizeVel, Focus.HasValue ? 0.55f : 0.8f, 60, dt);
            Place(anchor + _offset, dt);
        }

        /// <summary>Changing what we follow keeps the picture still: the jump goes into the offset and eases out from there.</summary>
        void SetAnchor(object key, Vector2 p)
        {
            if (_hasAnchor && !ReferenceEquals(key, _anchorKey)) { _offset = Center - p; _offsetVel = Vector2.zero; }
            else if (_hasAnchor && Focus.HasValue && (p - _anchor).sqrMagnitude > 0.25f) _offset += _anchor - p;
            _anchor = p; _anchorKey = key; _hasAnchor = true;
        }

        void Place(Vector2 c, float dt)
        {
            var world = World.I; float halfH = _size, halfW = _size * Cam.aspect;
            if (world != null)
            {
                float w = world.Map.W, h = world.Map.H; const float Inset = 0.6f; float fit = Mathf.Min((w * 0.5f - Inset) / Cam.aspect, h * 0.5f - Inset); if (halfH > fit) { halfH = fit; halfW = fit * Cam.aspect; }
                c.x = Mathf.Clamp(c.x, halfW + Inset, w - halfW - Inset); c.y = Mathf.Clamp(c.y, halfH + Inset, h - halfH - Inset);
            }
            Center = c; Cam.orthographicSize = halfH;
            _trauma = Mathf.Max(0, _trauma - dt * 1.25f); float s = _trauma * _trauma * SaveSystem.Data.Settings.ScreenShake; Vector3 pos = new Vector3(c.x, c.y, -10); float roll = 0;
            if (s > 0.0005f)
            {
                _shakeClock += dt * 23; float N(float seed) => Mathf.PerlinNoise(seed, _shakeClock) * 2 - 1;
                pos.x += N(3.1f) * s * 0.85f; pos.y += N(47.7f) * s * 0.85f; roll = N(91.3f) * s * 1.1f;
                if (world != null) { pos.x = Mathf.Clamp(pos.x, halfW, world.Map.W - halfW); pos.y = Mathf.Clamp(pos.y, halfH, world.Map.H - halfH); }
            }
            transform.SetPositionAndRotation(pos, Quaternion.Euler(0, 0, roll));
        }

        /// <summary>Add shake energy, 0..1. Energy is squared, so small hits stay subtle and big ones stack.</summary>
        public void AddTrauma(float amount) => _trauma = Mathf.Min(1, _trauma + Mathf.Max(0, amount));
        public void SnapTo(Vector2 p)
        {
            _offset = _offsetVel = _velocity = Vector2.zero; _size = Focus.HasValue && FocusSize > 0 ? FocusSize : BaseSize; _sizeVel = 0; _anchor = p; _hasAnchor = true; _anchorKey = Focus.HasValue ? this : (object)(SquadController.I != null ? SquadController.I.Active : null); Place(p, 0);
        }
        /// <summary>World-space rectangle currently visible.</summary>
        public Rect View { get { float h = Cam.orthographicSize * 2, w = h * Cam.aspect; var p = transform.position; return new Rect(p.x - w / 2, p.y - h / 2, w, h); } }
    }

    /// <summary>Players started with -batchmode never draw cameras by themselves. The headless harness gives the camera a target texture; render it by hand.</summary>
    [DefaultExecutionOrder(32000)]
    class BatchModeRenderer : MonoBehaviour
    {
        Camera _cam; void Awake() => _cam = GetComponent<Camera>();
        void LateUpdate() { if (_cam.targetTexture != null) _cam.Render(); }
    }
}
