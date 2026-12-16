using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A vehicle or emplacement. Something (player, AI brain, autopilot, mission script) writes Control each frame;
    /// the unit turns that into movement, aiming and firing. This file is the public surface other modules rely on.
    /// </summary>
    public partial class Unit : MonoBehaviour
    {
        static readonly List<Unit> _all = new List<Unit>();
        /// <summary>Every living unit.</summary>
        public static IReadOnlyList<Unit> All => _all;

        public UnitDef Def { get; private set; }
        public Team Team;
        /// <summary>Display name override and lookup key for missions, e.g. "Tanker 3".</summary>
        public string Label;
        public string Tag;                         // mission-defined group tag
        public float Hp; public float MaxHp;
        public bool Alive { get; private set; } = true;
        public Vector2 Position { get => transform.position; set => transform.position = value; }
        public float Heading;                      // degrees, 0 = east, counter-clockwise
        public float TurretHeading;
        public Vector2 Velocity;
        public UnitControl Control;
        /// <summary>True while a human is driving; the AI brain is suspended.</summary>
        public bool IsPlayerControlled;
        /// <summary>Script flags.</summary>
        public bool Invulnerable, Frozen, HoldFire, Untargetable;
        public float SpeedMultiplier = 1, DamageMultiplier = 1;
        public float AbilityReadyIn;               // seconds until the ability is ready, 0 = ready
        public float PrimaryReady01 = 1, SecondaryReady01 = 1;   // 0..1 reload progress for the HUD
        public UnitBrain Brain;
        public int[] Upgrades = new int[4];        // indexed by UpgradeTrack
        public bool IsAir => Def.Move == MoveKind.Air;
        public float Hp01 => MaxHp <= 0 ? 0 : Mathf.Clamp01(Hp / MaxHp);
        public System.Action<Unit, DamageInfo> OnDestroyed;

        public static Unit Spawn(string id, Vector2 pos, float heading, Team? team = null, string tag = null)
        {
            var def = UnitCatalog.Get(id);
            var go = new GameObject("unit_" + id); var u = go.AddComponent<Unit>();
            u.Def = def; u.Team = team ?? def.Team; u.Tag = tag; u.Label = def.Name;
            u.Position = pos; u.Heading = u.TurretHeading = heading; u.MaxHp = u.Hp = def.MaxHp;
            _all.Add(u); u.OnSpawned(); GameEvents.RaiseUnitSpawned(u);
            return u;
        }
        void OnDestroy() { _all.Remove(this); }

        public void TakeDamage(DamageInfo d)
        {
            if (!Alive || Invulnerable || d.Amount <= 0) return;
            Hp -= ModifyIncoming(d); GameEvents.RaiseUnitDamaged(this, d);
            if (Hp <= 0) Kill(d);
        }
        public void Heal(float amount) { if (Alive) Hp = Mathf.Min(MaxHp, Hp + amount); }
        public void Kill(DamageInfo d = default)
        {
            if (!Alive) return;
            Alive = false; Hp = 0; _all.Remove(this); OnDestroyed?.Invoke(this, d); GameEvents.RaiseUnitDestroyed(this, d); OnKilled(d);
        }
        /// <summary>Remove silently, no explosion, no events (script cleanup, driving off the map).</summary>
        public void Despawn() { Alive = false; _all.Remove(this); Destroy(gameObject); }

        // Implemented by the combat module in Unit.Combat.cs / Unit.Motion.cs / Unit.Visual.cs.
        partial void OnSpawned();
        partial void OnKilled(DamageInfo d);

        // ---- queries ----
        public static Unit Nearest(Vector2 p, float range, System.Predicate<Unit> filter)
        {
            Unit best = null; float bd = range * range;
            for (int i = 0; i < _all.Count; i++) { var u = _all[i]; float d = (u.Position - p).sqrMagnitude; if (d < bd && filter(u)) { bd = d; best = u; } }
            return best;
        }
        public static bool Hostile(Team a, Team b) => a != b && a != Team.Neutral && b != Team.Neutral;
        public static int CountTag(string tag) { int n = 0; foreach (var u in _all) if (u.Tag == tag) n++; return n; }
        public static List<Unit> WithTag(string tag) { var l = new List<Unit>(); foreach (var u in _all) if (u.Tag == tag) l.Add(u); return l; }
    }
}
