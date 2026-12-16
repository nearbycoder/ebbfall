using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A heavy plate made of ordinary props that shrugs off bullets and gives way to shells, rockets and bombs. Small rounds ring off it, which tells the player why.
    /// <code>var d = ShellDoor.Make(World.Tagged("seal"), 2); d.Opened += () => ...; Goal("open", "Break the seal", d.Markers);</code>
    /// </summary>
    public class ShellDoor : MonoBehaviour
    {
        static readonly List<ShellDoor> _all = new List<ShellDoor>();
        /// <summary>Is this prop part of a standing door? The autopilot brings a cannon.</summary>
        public static bool Covers(Prop p) { foreach (var d in _all) if (d._props.Contains(p)) return true; return false; }
        readonly List<Prop> _props = new List<Prop>(); float[] _hp; int _left; float _ring; public bool Open { get; private set; } public event Action Opened;
        /// <summary>Damage in a single frame below this is turned away.</summary>
        public float Threshold = 18; const float Solid = 5000;
        public Vector2 Center { get; private set; }

        public static ShellDoor Make(IEnumerable<Prop> props, int shells)
        {
            var d = new GameObject("ShellDoor").AddComponent<ShellDoor>(); d.transform.SetParent(World.I.transform, false); d._props.AddRange(props); d._hp = new float[d._props.Count]; Vector2 c = Vector2.zero; for (int i = 0; i < d._hp.Length; i++) { d._props[i].Hp = d._hp[i] = Solid; c += d._props[i].Position; }
            d.Center = d._props.Count > 0 ? c / d._props.Count : c; d._left = shells; _all.Add(d); if (d._props.Count == 0) d.Open = true; return d;
        }
        public IEnumerable<Vector2> Markers() { if (!Open) yield return _props[0].Position; }
        void OnDestroy() => _all.Remove(this);
        void Update()
        {
            if (Open) return; _ring -= Time.deltaTime; bool struck = false; Vector2 at = Center;
            for (int i = 0; i < _hp.Length; i++) { var p = _props[i]; float lost = _hp[i] - p.Hp; if (lost <= 0) continue; p.Hp = _hp[i]; if (lost >= Threshold) { struck = true; at = p.Position; } else if (_ring <= 0) { _ring = 0.22f; Fx.Play("sparks", p.Position, 0, 0.5f, 0.5f); AudioDirector.Play("ricochet", p.Position, 0.7f); } }
            if (!struck) return; _left--; AudioDirector.Play("impact_ceramic", at); Fx.Play("impact_large", at, 90, 1.2f, 0.5f); Fx.Play("debris_ceramic", at, 0, 0.6f, 0.5f); Fx.Shake(0.12f, at); if (_left <= 0) Break();
        }
        /// <summary>Bring it down now.</summary>
        public void Break()
        {
            if (Open) return; Open = true; _all.Remove(this); foreach (var p in _props) { Fx.Play("explosion_medium", p.Position, 0, 0.9f, 0.3f); p.Hp = 1; p.TakeDamage(new DamageInfo { Amount = 99, Kind = DamageKind.Shell, Point = p.Position, Direction = Vector2.up }); } Fx.Shake(0.3f, Center); AudioDirector.Play("explosion_medium", Center); Opened?.Invoke();
        }
    }
}
