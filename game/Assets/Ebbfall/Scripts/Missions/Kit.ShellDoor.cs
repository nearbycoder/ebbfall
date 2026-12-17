using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A heavy plate made of ordinary props. Shells crack it at once; everything smaller rings off it but wears it down all the same, so that no rig is ever stuck in front of one.
    /// <code>var d = ShellDoor.Make(World.Tagged("seal"), 2); d.Opened += () => ...; Goal("open", "Break the seal", d.Markers);</code>
    /// </summary>
    public class ShellDoor : MonoBehaviour
    {
        static readonly List<ShellDoor> _all = new List<ShellDoor>();
        /// <summary>Is this prop part of a standing door? The autopilot brings a cannon.</summary>
        public static bool Covers(Prop p) { foreach (var d in _all) if (d._props.Contains(p)) return true; return false; }
        readonly List<Prop> _props = new List<Prop>(); float[] _hp; float _left = 1, _each = 0.5f; int _cracks; float _ring; public bool Open { get; private set; } public event Action Opened;
        /// <summary>Damage in a single frame that counts as a whole shell. Less than this chips at it: see Grit.</summary>
        public float Threshold = 18;
        /// <summary>How much small fire the whole door swallows. About ten seconds from the Kestrel's guns and rockets together.</summary>
        public float Grit = 400; const float Solid = 5000;
        /// <summary>How much of it is still standing, 1 to 0.</summary>
        public float Left01 => Open ? 0 : _left;
        public Vector2 Center { get; private set; }

        public static ShellDoor Make(IEnumerable<Prop> props, int shells)
        {
            var d = new GameObject("ShellDoor").AddComponent<ShellDoor>(); d.transform.SetParent(World.I.transform, false); d._props.AddRange(props); d._hp = new float[d._props.Count]; Vector2 c = Vector2.zero; for (int i = 0; i < d._hp.Length; i++) { d._props[i].Hp = d._hp[i] = Solid; d._props[i].Beckon(); d._props[i].Owed = true; c += d._props[i].Position; }
            d.Center = d._props.Count > 0 ? c / d._props.Count : c; d._each = 1f / Mathf.Max(1, shells); _all.Add(d); if (d._props.Count == 0) d.Open = true; return d;
        }
        public IEnumerable<Vector2> Markers() { if (!Open) yield return Center; }
        void OnDestroy() => _all.Remove(this);
        void Update()
        {
            if (Open) return; _ring -= Time.deltaTime; float worst = 0, small = 0; Vector2 at = Center;
            for (int i = 0; i < _hp.Length; i++) { var p = _props[i]; float lost = _hp[i] - p.Hp; if (lost <= 0) continue; p.Hp = _hp[i]; if (lost > worst) { worst = lost; at = p.Position; } small = Mathf.Max(small, lost); }
            if (worst <= 0) return; bool shell = worst >= Threshold; _left -= shell ? _each : small / Grit; if (_left <= 0.001f) { Break(); return; }
            if (shell) { AudioDirector.Play("impact_ceramic", at); Fx.Play("impact_large", at, 90, 1.2f, 0.5f); Fx.Play("debris_ceramic", at, 0, 0.6f, 0.5f); Fx.Shake(0.12f, at); }
            else if (_ring <= 0) { _ring = 0.22f; Fx.Play("sparks", at, 0, 0.5f, 0.5f); AudioDirector.Play("ricochet", at, 0.7f); }
            // Something to see for it: bits come off, then smoke, long before it falls.
            int cracks = Mathf.Min(3, Mathf.FloorToInt((1 - _left) * 4)); if (cracks <= _cracks) return; _cracks = cracks; foreach (var p in _props) { Fx.Play("debris_ceramic", p.Position, 0, 0.4f + cracks * 0.15f, 0.5f); if (cracks >= 2) Fx.Loop("smolder", p.Position + new Vector2(0, 0.2f), 0.5f + cracks * 0.2f, 20, null, 0.4f); }
            Fx.Shake(0.06f * cracks, at); AudioDirector.Play("impact_ceramic", at, 0.8f); Fx.Text(cracks == 1 ? "It's cracking" : cracks == 2 ? "Keep at it" : "Nearly through", at + new Vector2(0, 1.2f), Palette.Bone);
        }
        /// <summary>Bring it down now.</summary>
        public void Break()
        {
            if (Open) return; Open = true; _all.Remove(this); foreach (var p in _props) { Fx.Play("explosion_medium", p.Position, 0, 0.9f, 0.3f); p.Hp = 1; p.TakeDamage(new DamageInfo { Amount = 99, Kind = DamageKind.Shell, Point = p.Position, Direction = Vector2.up }); } Fx.Shake(0.3f, Center); AudioDirector.Play("explosion_medium", Center); Opened?.Invoke();
        }
    }
}
