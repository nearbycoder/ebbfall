using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>Follows the active rig with aim look-ahead, shake and scripted pans.</summary>
    public partial class CameraRig : MonoBehaviour
    {
        public static CameraRig I { get; private set; }
        public Camera Cam { get; private set; }
        public float BaseSize = 10.5f;
        /// <summary>Scripted override: look here instead of at the active rig. Null to release.</summary>
        public Vector2? Focus; public float FocusSize = 0;
        public static CameraRig Create()
        {
            var go = new GameObject("CameraRig"); var r = go.AddComponent<CameraRig>(); I = r;
            r.Cam = go.AddComponent<Camera>(); r.Cam.orthographic = true; r.Cam.orthographicSize = r.BaseSize; r.Cam.clearFlags = CameraClearFlags.SolidColor;
            r.Cam.backgroundColor = Palette.Deep; r.Cam.nearClipPlane = -50; r.Cam.farClipPlane = 50; go.AddComponent<AudioListener>(); go.tag = "MainCamera";
            r.Cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            return r;
        }
        void OnDestroy() { if (I == this) I = null; }
        void LateUpdate()
        {
            Vector2? t = Focus ?? (SquadController.I != null && SquadController.I.Active != null ? SquadController.I.Active.Position : (Vector2?)null);
            if (t.HasValue) transform.position = Vector3.Lerp(transform.position, new Vector3(t.Value.x, t.Value.y, -10), 1 - Mathf.Exp(-6 * Time.deltaTime));
        }
        public void SnapTo(Vector2 p) => transform.position = new Vector3(p.x, p.y, -10);
        /// <summary>World-space rectangle currently visible.</summary>
        public Rect View { get { float h = Cam.orthographicSize * 2, w = h * Cam.aspect; var p = transform.position; return new Rect(p.x - w / 2, p.y - h / 2, w, h); } }
    }
}
