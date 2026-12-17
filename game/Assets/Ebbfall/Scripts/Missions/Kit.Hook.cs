using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Stop beside a thing for a few seconds to winch, load or repair it. Draws a ring of brass ticks on the ground that light one by one
    /// with a ratchet click, and a cable from the rig to the thing.
    /// <code>
    /// var h = Hook.At(P("hold1"), 4, 5);                        // ring of radius 4, five seconds
    /// h.Cable(prop.Position, 0.8f);                             // optional: where the cable is made fast, and how high
    /// h.Tow(prop, () => hauler.Position);                       // optional: the cable drags the prop there as the ticks light, then it is gone
    /// h.Who = u => u.Def.Id == "lamprey"; h.Quick = u => u.Def.Id == "lamprey" ? 2 : 1;     // optional: who may do it, and who is faster
    /// h.Follow = tanker.transform;                              // optional: the ring rides along
    /// Goal("cond", "Winch the condenser", h.Markers); yield return h.Wait();
    /// </code>
    /// Any squad rig counts, driven or parked there on Hold. Leaving lets the ratchet slip back slowly (Slip = 0 keeps it). Open = false hides it.
    /// </summary>
    public class Hook : MonoBehaviour
    {
        static readonly List<Hook> _all = new List<Hook>();
        /// <summary>Every unfinished hook, for the HUD and the autopilot.</summary>
        public static IReadOnlyList<Hook> All => _all;
        public float Radius = 4, Seconds = 4, Slip = 0.3f, Progress01;
        /// <summary>Top speed that still counts as stopped.</summary>
        public float StillSpeed = 1.6f;
        public Func<Unit, bool> Who; public Func<Unit, float> Quick; public Transform Follow;
        /// <summary>Called once when the last tick lights, with the rig that did the work.</summary>
        public Action<Unit> OnDone; public Action<Unit> OnStart;
        /// <summary>Leave what was towed lying where it ends up, instead of taking it off the battlefield.</summary>
        public bool Keep;
        public bool Done { get; private set; }
        /// <summary>Rig working it right now, or null.</summary>
        public Unit By { get; private set; }
        public bool Open { get => _open; set { if (_open == value) return; _open = value; gameObject.SetActive(value); } } bool _open = true;
        public Vector2 Position { get => transform.position; set => transform.position = value; }
        public IEnumerable<Vector2> Markers() { if (this != null && !Done && _open) yield return Position; }
        public IEnumerator Wait() { while (!Done) yield return null; }

        const int Ticks = 36; SpriteRenderer[] _ticks; SpriteRenderer _ring, _pulse; LineRenderer _rope, _ropeShade; int _lit = -1; float _age, _pop, _taut, _dragged; bool _started;
        Vector2 _cable; float _cableHigh = 0.6f; bool _hasCable; Prop _tow; Vector2 _towFrom, _towLast; Func<Vector2> _towTo; readonly Vector3[] _pts = new Vector3[14];
        static readonly Color Cold = new Color(1, 0.94f, 0.80f, 0.55f), Hot = new Color(1, 0.72f, 0.28f, 1);

        public static Hook At(Vector2 at, float radius, float seconds, Action<Unit> done = null)
        {
            var go = new GameObject("Hook"); if (World.I != null) go.transform.SetParent(World.I.transform, false); go.transform.position = at; var h = go.AddComponent<Hook>(); h.Radius = radius; h.Seconds = seconds; h.OnDone = done; h.Build(); return h;
        }
        public Hook Cable(Vector2 to, float height = 0.6f) { _cable = to; _cableHigh = height; _hasCable = true; return this; }
        /// <summary>Drag a prop along the ground to `to` while the ticks light. It leaves the battlefield when it gets there.</summary>
        public Hook Tow(Prop p, Func<Vector2> to) { _tow = p; _towTo = to; _towFrom = _towLast = p.Position; return Cable(p.Position, 0.9f); }

        void OnEnable() { if (!Done && !_all.Contains(this)) _all.Add(this); }
        void OnDisable() { _all.Remove(this); }

        void Build()
        {
            if (!_all.Contains(this)) _all.Add(this);
            _ring = Proc.Renderer("ring", transform, ChalkRing, Proc.Unlit, Layers.Decal, World.OverWater + 880); _ring.transform.localScale = Vector3.one * Radius * 2; _ring.color = new Color(1, 0.93f, 0.78f, 0.34f);
            _pulse = Proc.Renderer("pulse", transform, Proc.Ring(0.03f, 0), Proc.Unlit, Layers.Decal, World.OverWater + 881); _ticks = new SpriteRenderer[Ticks];
            for (int i = 0; i < Ticks; i++) { float a = 90 - i * 360f / Ticks; var t = Proc.Renderer("tick", transform, TickMark, Proc.Unlit, Layers.Decal, World.OverWater + 882); t.transform.localPosition = Proj.Dir(a) * Radius * 0.93f; t.transform.localRotation = Quaternion.Euler(0, 0, a); t.color = Cold; _ticks[i] = t; }
            _ropeShade = Line("rope shade", new Color(0.05f, 0.04f, 0.03f, 0.35f), 0.10f, Layers.Shadow, 30000); _rope = Line("rope", new Color(0.16f, 0.13f, 0.10f, 1), 0.075f, Layers.Air, -100);
        }
        LineRenderer Line(string name, Color c, float w, string layer, int order)
        {
            var l = new GameObject(name).AddComponent<LineRenderer>(); l.transform.SetParent(transform, false); l.sharedMaterial = Proc.Unlit; l.startColor = l.endColor = c; l.startWidth = l.endWidth = w; l.positionCount = _pts.Length; l.useWorldSpace = true; l.sortingLayerName = layer; l.sortingOrder = order; l.numCapVertices = 2; l.enabled = false; return l;
        }
        /// <summary>Chalk on sand: a broken, uneven line.</summary>
        static Sprite ChalkRing => Proc.Make("hook_chalk", 512, 512, 512, (x, y) =>
        {
            float d = Mathf.Sqrt(x * x + y * y) * 2, a = Mathf.Atan2(y, x), n = Mathf.PerlinNoise(x * 60 + 40, y * 60 + 40), wob = (Mathf.PerlinNoise(a * 3 + 9, 4) - 0.5f) * 0.012f, line = Mathf.Clamp01(1 - Mathf.Abs(d - 0.985f - wob) / 0.013f); float fill = Mathf.Clamp01((0.985f - d) * 40) * Mathf.Clamp01((d - 0.7f) / 0.3f) * 0.16f; return new Color(1, 1, 1, Mathf.Max(line * Mathf.Clamp01(n * 2.6f - 0.5f), fill));
        });
        static Sprite TickMark => Proc.Make("hook_tick", 64, 24, 64, (x, y) => { float d = Proc.Box(x, y, 0.42f, 0.11f, 0.05f), n = Mathf.PerlinNoise(x * 14 + 3, y * 14 + 8); return new Color(1, 1, 1, Mathf.Clamp01(0.5f - d * 34) * Mathf.Clamp01(n * 2.2f + 0.1f)); });

        void Update()
        {
            float dt = Time.deltaTime; if (dt <= 0) return; _age += dt; if (Done) { Leave(dt); return; } if (Follow != null) transform.position = (Vector2)Follow.position;
            var was = By; By = Find(); Vector2 me = Position; if (By != null && !_started) { _started = true; OnStart?.Invoke(By); } if (By != null && was == null) AudioDirector.Play("reload_ready", me, 0.6f);
            Progress01 = By != null ? Mathf.Min(1, Progress01 + dt / Mathf.Max(0.1f, Seconds) * (Quick?.Invoke(By) ?? 1)) : Mathf.Max(0, Progress01 - Slip * dt / Mathf.Max(0.1f, Seconds));
            int lit = Mathf.FloorToInt(Progress01 * Ticks + 0.001f); if (lit != _lit) { for (int i = 0; i < Ticks; i++) _ticks[i].color = i < lit ? Hot : Cold; if (lit > _lit && lit > 0) { _pop = 1; AudioDirector.Play("ui_tick", me, 0.35f + 0.4f * Progress01); } _lit = lit; }
            if (_pop > 0) { _pop = Mathf.Max(0, _pop - dt * 7); if (_lit > 0 && _lit <= Ticks) _ticks[_lit - 1].transform.localScale = Vector3.one * (1 + 0.7f * _pop); }
            float beat = Mathf.Repeat(_age, 2.2f) / 2.2f; _pulse.transform.localScale = Vector3.one * Radius * 2 * Mathf.Lerp(0.35f, 1, 1 - (1 - beat) * (1 - beat)); _pulse.color = new Color(1, 0.8f, 0.45f, By != null ? 0 : 0.5f * (1 - beat) * Mathf.Clamp01(beat * 6)); _ring.color = new Color(1, 0.93f, 0.78f, By != null ? 0.62f : 0.34f);
            Pull(dt); if (Progress01 >= 1) Finish();
        }
        Unit Find()
        {
            var s = SquadController.I; if (s == null) return null; Unit best = null; float bd = Radius * Radius; for (int i = 0; i < s.Rigs.Count; i++) { var u = s.Rigs[i]; if (!u.Alive || u.Sinking || u.Velocity.sqrMagnitude > StillSpeed * StillSpeed || Who != null && !Who(u)) continue; float d = (u.Position - Position).sqrMagnitude * (u == By ? 0.6f : 1); if (d < bd) { bd = d; best = u; } } return best;
        }
        void Pull(float dt)
        {
            bool on = By != null && _hasCable; _rope.enabled = _ropeShade.enabled = on; _taut = Mathf.MoveTowards(_taut, on ? 1 : 0, dt * 1.6f);
            if (_tow != null && _towTo != null)
            {
                // Slow to break free of the silt, then it comes with a rush.
                float k = Progress01 * Progress01 * (3 - 2 * Progress01); Vector2 to = _towTo(), p = Vector2.Lerp(_towFrom, to, Keep ? k : k * 0.92f); if ((p - _tow.Position).sqrMagnitude > 1e-5f) { float step = (p - _tow.Position).magnitude; _tow.MoveTo(p, false); _cable = p; _dragged += step; if (_dragged > 0.55f) { _dragged = 0; Fx.Decal("oil", p, Random.value * 360, 0.5f, 60); Fx.Play("track_dust", p, Proj.Heading(_towLast - p), 0.9f); _towLast = p; } }
            }
            if (!on) return; Vector3 a = Proj.Lift(_cable, _cableHigh), b = Proj.Lift(By.Position - By.Forward * By.Def.Radius * 0.6f, 0.6f); float sag = Mathf.Lerp(0.9f, 0.12f, _taut) + (_pop > 0 ? 0.05f * _pop : 0), l = (b - a).magnitude;
            for (int i = 0; i < _pts.Length; i++) { float t = i / (_pts.Length - 1f), h = 4 * t * (1 - t); Vector3 p = Vector3.Lerp(a, b, t); p.y -= h * sag * Mathf.Min(1, l * 0.2f); _pts[i] = p; } _rope.SetPositions(_pts); for (int i = 0; i < _pts.Length; i++) _pts[i] += new Vector3(0.28f, -0.5f, 0); _ropeShade.SetPositions(_pts);
        }
        void Finish()
        {
            Done = true; _age = 0; _all.Remove(this); _rope.enabled = _ropeShade.enabled = false; _pulse.enabled = false; Vector2 at = Position; AudioDirector.Play("ram", at, 0.5f); AudioDirector.Play("repair", at, 0.9f);
            if (_tow != null) { Vector2 p = _tow.Position; Fx.Play("dust_land", p, 0, 1.3f); Fx.Play("sparks", p, 0, 0.8f, 0.6f); Fx.Shake(0.15f, p); AudioDirector.Play("land_thud", p); if (Keep) _tow.MoveTo(_towTo()); else { World.I.Forget(_tow); Destroy(_tow.gameObject); } World.I.PropsChanged(); _tow = null; }
            OnDone?.Invoke(By); By = null;
        }
        void Leave(float dt)
        {
            float a = 1 - _age / 0.7f; if (a <= 0) { Destroy(gameObject); return; } var c = Hot; c.a = a; for (int i = 0; i < Ticks; i++) { _ticks[i].color = c; _ticks[i].transform.localScale = Vector3.one * (1 + _age); } _ring.color = new Color(1, 0.93f, 0.78f, 0.6f * a);
        }
    }
}
