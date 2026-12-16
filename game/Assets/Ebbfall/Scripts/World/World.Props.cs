using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public partial class World
    {
        readonly Dictionary<string, List<Prop>> _tagged = new Dictionary<string, List<Prop>>();

        public Prop SpawnProp(string id, Vector2 pos, float rot = 0, string tag = null, int variant = -1)
        {
            var go = new GameObject("prop_" + id); go.transform.SetParent(PropRoot, false);
            var p = go.AddComponent<Prop>(); p.Init(id, pos, rot, variant); p.Tag = tag;
            if (!string.IsNullOrEmpty(tag)) { if (!_tagged.TryGetValue(tag, out var l)) _tagged[tag] = l = new List<Prop>(); l.Add(p); }
            return p;
        }
        static readonly List<Prop> None = new List<Prop>();
        public List<Prop> Tagged(string tag) => _tagged.TryGetValue(tag, out var l) ? l : None;
    }

    /// <summary>Scenery: wrecks, buildings, rocks. May be solid, may be destructible, may change art state.</summary>
    public class Prop : MonoBehaviour
    {
        public string Id, Tag; public Vector2 Position; public float Rotation;
        public float Hp = 0; public bool Destroyed;
        public System.Action<Prop> OnDestroyed;
        public void Init(string id, Vector2 pos, float rot, int variant)
        {
            Id = id; Position = pos; Rotation = rot; transform.position = pos;
        }
        /// <summary>Damage from projectiles and splash. Indestructible props ignore it.</summary>
        public void TakeDamage(DamageInfo d) { }
        /// <summary>Swap to an alternative art state if the prop has one ("off", "open", "ruin", "float").</summary>
        public void SetState(string state) { }
    }
}
