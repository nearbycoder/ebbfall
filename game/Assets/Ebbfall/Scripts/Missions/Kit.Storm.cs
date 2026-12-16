using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A salt storm that can be seen coming: a standing wall of dust along a line, and what it is like once it has gone over you.
    /// <code>
    /// var s = Storm.Here; s.Normal = new Vector2(0.8f, -0.6f);        // which way it travels
    /// s.Loom(19);                                                     // keep the wall this far from the middle of the picture: in the corner of the eye, whatever the player does
    /// s.Sweep(9); yield return new WaitUntil(() => s.Over01 >= 1);    // let it come, 9 units a second, over everything
    /// s.Sight = 10;                                                   // how far one can see inside it
    /// s.Pass(6);                                                      // it blows itself out
    /// </code>
    /// Lamps shine through it: everything hostile inside shows as a pair of cold lights, everyone on our side as warm ones.
    /// Light and dust of the battlefield itself are the mission's business (World.FadeAmbience).
    /// </summary>
    public class Storm : MonoBehaviour
    {
        static Storm _here; public static Storm Here { get { if (_here == null && World.I != null) { _here = new GameObject("Storm").AddComponent<Storm>(); _here.transform.SetParent(World.I.transform, false); _here.Build(); } return _here; } }
        static readonly int IdFront = Shader.PropertyToID("_Front"), IdEye = Shader.PropertyToID("_Eye");
        public Vector2 Normal { get => _n; set => _n = value.normalized; } Vector2 _n = new Vector2(0.78f, -0.62f).normalized;
        /// <summary>Units of clear sight round the rig being driven, once inside.</summary>
        public float Sight = 10;
        /// <summary>0..1, how solid it is.</summary>
        public float Density = 1;
        /// <summary>0: the wall has not reached the middle of the picture. 1: it has gone over.</summary>
        public float Over01 => Mathf.Clamp01(Mathf.InverseLerp(4, 26, _x - Vector2.Dot(Mid, _n)));
        float _x, _gap, _speed, _t, _sight = 10, _thick = 1, _dense = 1, _pass; int _mode; Material _mat; MeshRenderer _r; bool _set;
        static Vector2 Mid => CameraRig.I != null ? CameraRig.I.View.center : Vector2.zero;

        /// <summary>Hold the wall `gap` units from the middle of the picture. About 21 is the very corner; 12 fills a quarter.</summary>
        public void Loom(float gap, bool now = false) { _gap = gap; _mode = 1; if (now || !_set) { _x = Vector2.Dot(Mid, _n) - gap; _set = true; } }
        /// <summary>It comes over, this many units a second. Pass a huge number to start inside it.</summary>
        public void Sweep(float speed) { if (!_set) { _x = Vector2.Dot(Mid, _n) - 30; _set = true; } _mode = 2; _speed = speed; }
        /// <summary>Thin out to nothing over some seconds.</summary>
        public void Pass(float seconds) { _mode = 3; _pass = Mathf.Max(0.1f, seconds); }

        void Build()
        {
            var sh = Shader.Find("Ebbfall/Storm"); if (sh == null) return; _mat = new Material(sh); var mesh = new Mesh { name = "Screen" }; mesh.SetVertices(new List<Vector3> { new Vector3(-1, -1), new Vector3(-1, 1), new Vector3(1, 1), new Vector3(1, -1) }); mesh.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0); mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 10000);
            var go = new GameObject("wall"); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>().sharedMesh = mesh; _r = go.AddComponent<MeshRenderer>(); _r.sharedMaterial = _mat; _r.sortingLayerName = Layers.Overlay; _r.sortingOrder = -150; _r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; _r.enabled = false;
        }
        void OnDestroy() { if (_here == this) _here = null; if (_mat != null) Destroy(_mat); }

        void LateUpdate()
        {
            if (_mat == null || !_set) return; float dt = Time.deltaTime; _t += dt; float mid = Vector2.Dot(Mid, _n);
            if (_mode == 1) { float want = mid - _gap; _x = Mathf.Lerp(_x, want, 1 - Mathf.Exp(-dt * 1.1f)); } else if (_mode == 2) _x = _speed > 500 ? mid + 60 : Mathf.Min(_x + _speed * dt, mid + 60); else if (_mode == 3) { _thick = Mathf.MoveTowards(_thick, 0, dt / _pass); _x = mid + 60; }
            float half = CameraRig.I != null ? CameraRig.I.View.width * 0.5f * Mathf.Abs(_n.x) + CameraRig.I.View.height * 0.5f * Mathf.Abs(_n.y) : 25; bool on = _thick > 0.01f && _x + 13 > mid - half; if (_r.enabled != on) _r.enabled = on; Lights(on); if (!on) return;
            var me = SquadController.I != null ? SquadController.I.Active : null; Vector2 eye = me != null ? me.Position : Mid; _sight = Mathf.MoveTowards(_sight, Sight, dt * 5); _dense = Mathf.MoveTowards(_dense, Density, dt * 0.12f); _mat.SetVector(IdFront, new Vector4(_n.x, _n.y, _x, _t)); _mat.SetVector(IdEye, new Vector4(eye.x, eye.y, _sight, _thick * _dense));
        }

        // ---- lamps that carry through the dust
        readonly List<SpriteRenderer> _lamps = new List<SpriteRenderer>();
        void Lights(bool on)
        {
            int n = 0; if (on && _x - Vector2.Dot(Mid, _n) > 2)
            {
                var me = SquadController.I != null ? SquadController.I.Active : null; Vector2 eye = me != null ? me.Position : Mid; var view = CameraRig.I.View; var all = Unit.All;
                for (int i = 0; i < all.Count && n < 40; i++)
                {
                    var u = all[i]; if (u == me || u.Hidden || u.Def.Move == MoveKind.Static || !u.Alive) continue; Vector2 p = u.Position; if (p.x < view.xMin - 2 || p.x > view.xMax + 2 || p.y < view.yMin - 2 || p.y > view.yMax + 3) continue; float far = Mathf.Clamp01(((p - eye).magnitude - _sight * 0.5f) / (_sight * 0.45f)) * _thick; if (far < 0.02f) continue;
                    bool foe = u.Team == Team.Authority; Vector2 f = u.Forward, side = new Vector2(-f.y, f.x) * u.Def.Radius * 0.52f; float lift = (u.Height + 0.6f) * Proj.HeightToY, flick = 0.82f + 0.18f * Mathf.PerlinNoise(_t * 5, i * 3.7f + u.GetHashCode() % 97), size = foe ? 1.5f : 1.25f;
                    for (int k = -1; k <= 1; k += 2) { var l = Lamp(n++); l.transform.position = p + f * u.Def.Radius * 0.7f + side * k + new Vector2(0, lift); l.transform.localScale = new Vector3(size, size, 1); var c = foe ? new Color(0.62f, 0.80f, 1) : u.Brain is ConvoyBrain ? new Color(1, 0.34f, 0.16f) : new Color(1, 0.78f, 0.45f); c.a = far * flick; l.color = c;  }
                }
            }
            for (int i = n; i < _lamps.Count; i++) if (_lamps[i].enabled) _lamps[i].enabled = false;
        }
        SpriteRenderer Lamp(int i) { while (_lamps.Count <= i) _lamps.Add(Proc.Renderer("lamp", transform, Proc.Glow, Proc.Additive, Layers.Overlay, -140)); if (!_lamps[i].enabled) _lamps[i].enabled = true; return _lamps[i]; }
    }
}
