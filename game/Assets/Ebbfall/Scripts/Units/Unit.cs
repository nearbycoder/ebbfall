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

        // ---- extended state, read by the HUD, missions and AI ----
        /// <summary>Upgrade multipliers and perks in effect on this unit.</summary>
        public UnitMods Mods = new UnitMods();
        public bool Has(Perk p) => (Mods.Perks & p) != 0;
        public WeaponSlot Primary, Secondary;      // null when the unit has no such weapon
        /// <summary>Height above the ground in units: rotorcraft altitude, hops and falls.</summary>
        public float Height;
        public Vector2 Forward => Proj.Dir(Heading);
        /// <summary>Where the guns point: the turret, or the hull when there is none.</summary>
        public float GunHeading => Def.HasTurret ? TurretHeading : Heading;
        public bool Braced => _braceLeft > 0;
        public bool DugIn { get; private set; }
        public bool Dashing => _dashLeft > 0;
        public bool Hopping => _hopLeft > 0;
        public bool Climbing => _updraftLeft > 0;
        public bool Stunned => _stunLeft > 0;
        public bool Sinking { get; private set; }
        /// <summary>0..1 while the hull floods in deep water; the rig goes down at 1.</summary>
        public float Drown01 => Mathf.Clamp01(_flood / FloodTime);
        /// <summary>0..1 remaining time of a timed ability (Brace, Dash, Updraft); 1 while dug in.</summary>
        public float AbilityActive01 { get; private set; }
        /// <summary>Full recharge time of the ability after upgrades.</summary>
        public float AbilityCooldownTime => Def.AbilityCooldown * Mods.AbilityCooldown;
        public float AbilityReady01 => AbilityCooldownTime <= 0 ? 1 : 1 - Mathf.Clamp01(AbilityReadyIn / AbilityCooldownTime);
        /// <summary>Homing missiles currently locked on to this unit.</summary>
        public int MissilesInbound { get; internal set; }
        public Unit LastAttacker { get; private set; }
        public float LastHitAt { get; private set; } = -99;
        public float LastFiredAt { get; internal set; } = -99;
        /// <summary>Time until which a searchlight or its own muzzle flash makes this unit easy to see at night.</summary>
        public float LitUntil = -99;
        /// <summary>Marked by spotter's smoke: takes 35% more damage until this time.</summary>
        public float MarkedUntil = -99;
        /// <summary>Extra multiplier on damage taken, on top of armour.</summary>
        public float DamageTakenMultiplier = 1;
        /// <summary>Size used for hits and collisions. Normally Def.Radius; a boss can be smaller than its picture.</summary>
        public float BodyRadius;
        /// <summary>Stops shots with a clank and takes no damage from them: a boss that has to be opened up first.</summary>
        public bool Shielded;
        /// <summary>The machine this one is a part of. It rides along at ParentOffset (parent space) and leaves no wreck.</summary>
        public Unit Parent; public Vector2 ParentOffset;
        /// <summary>Hold this heading whatever the direction of travel (crab-walking machines).</summary>
        public float? HeadingLock;
        /// <summary>When standing still, tracked units pivot their front plate to this heading.</summary>
        public float? FaceHeading;
        /// <summary>Fired whenever any unit shoots.</summary>
        public static event System.Action<Unit, WeaponDef> WeaponFired;

        public static Unit Spawn(string id, Vector2 pos, float heading, Team? team = null, string tag = null) => SpawnWithUpgrades(id, pos, heading, team, tag, null);
        /// <summary>Spawn with garage levels (indexed by UpgradeTrack) already fitted.</summary>
        public static Unit SpawnWithUpgrades(string id, Vector2 pos, float heading, Team? team, string tag, int[] upgrades)
        {
            var def = UnitCatalog.Get(id);
            var go = new GameObject("unit_" + id); var u = go.AddComponent<Unit>();
            u.Def = def; u.BodyRadius = def.Radius; u.Team = team ?? def.Team; u.Tag = tag; u.Label = def.Name;
            u.Position = pos; u.Heading = u.TurretHeading = heading; u.MaxHp = u.Hp = def.MaxHp; if (upgrades != null) System.Array.Copy(upgrades, u.Upgrades, Mathf.Min(4, upgrades.Length));
            _all.Add(u); u.OnSpawned(); GameEvents.RaiseUnitSpawned(u);
            return u;
        }
        void OnDestroy() { _all.Remove(this); }

        public void TakeDamage(DamageInfo d)
        {
            if (!Alive || Invulnerable || d.Amount <= 0) return;
            d.Amount = ModifyIncoming(d); if (d.Amount <= 0) return;
            Hp -= d.Amount; OnHurt(d); GameEvents.RaiseUnitDamaged(this, d);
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
        partial void OnHurt(DamageInfo d);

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
