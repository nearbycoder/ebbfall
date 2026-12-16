using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Upgrades that change how a rig behaves rather than how big its numbers are.</summary>
    [Flags]
    public enum Perk
    {
        None = 0,
        PiercingRounds = 1 << 0,     // Kestrel primary 3: rounds carry on through the first target
        SkidSmoke = 1 << 1,          // Kestrel special 3: Dash lays smoke and reloads the rocket rack
        BellRinger = 1 << 2,         // Bulwark primary 3: every third shell is a double charge that stuns
        ReturnToSender = 1 << 3,     // Bulwark special 3: Brace gives back what it soaked up
        GullSeekers = 1 << 4,        // Sandpiper primary 3: rockets steer
        SkippingStone = 1 << 5,      // Sandpiper special 3: two Skips before the recharge
        ClusterShell = 1 << 6,       // Anvil primary 3: bomblets
        SpotterSmoke = 1 << 7,       // Anvil special 3: smoke marks whoever is standing in it
        OpenCircuit = 1 << 8,        // Lamprey primary 3: longer chain that slows machinery
        RepairBuoy = 1 << 9,         // Lamprey special 3: Weld leaves a buoy that keeps repairing
        BurstRounds = 1 << 10,       // Petrel primary 3: explosive rounds
        BurningOil = 1 << 11,        // Petrel special 3: bombs leave a fire
        SoftSandTyres = 1 << 12,     // soft ground and shallows no longer slow the rig
        ReinforcedRear = 1 << 13,    // no bonus damage from behind
        RamPlough = 1 << 14,         // rams hit twice as hard and cost the rig nothing
    }

    /// <summary>One purchasable step on a track.</summary>
    public class UpgradeDef
    {
        public string Name, Effect; public int Cost; public Perk Perk;
        /// <summary>True when this step changes behaviour; the garage can highlight it.</summary>
        public bool ChangesBehaviour => Perk != Perk.None;
        internal Action<UnitMods> Apply;
    }

    /// <summary>Multipliers collected from upgrades and folded into a rig when it spawns.</summary>
    public class UnitMods
    {
        public float Hp = 1, Front = 1, Speed = 1, Accel = 1, Turn = 1;
        public float PrimaryDamage = 1, PrimaryCooldown = 1, PrimaryRange = 1, PrimarySplash = 1; public int PrimaryBurst = 0;
        public float SecondaryDamage = 1, SecondaryCooldown = 1, SecondarySplash = 1, SecondaryLife = 1; public int SecondaryBurst = 0, SecondaryMaxAlive = 0;
        public float AbilityCooldown = 1, AbilityDuration = 1, DugInRange = 1, DugInDamageTaken = 1;
        public Perk Perks;
    }

    /// <summary>0..1 bars for the garage screen.</summary>
    public struct RigStats { public float Armour, Speed, Firepower, Reach; public int Hp; public float PrimaryDps; }

    /// <summary>Garage upgrades: four tracks of three levels for every player rig, bought with salvage.</summary>
    public static class UpgradeCatalog
    {
        public const int MaxLevel = 3;
        static readonly Dictionary<string, UpgradeDef[,]> _all = new Dictionary<string, UpgradeDef[,]>();

        static UpgradeCatalog()
        {
            Rig("kestrel",
                A(60, "Tin over ribs", "+15% hull", m => m.Hp *= 1.15f),
                A(140, "Boiler-plate doors", "+20% hull", m => m.Hp *= 1.2f),
                A(260, "Plough bumper", "+15% hull. Rams hit twice as hard and cost you nothing", m => m.Hp *= 1.15f, Perk.RamPlough),
                E(60, "Rebored cylinders", "+8% top speed", m => m.Speed *= 1.08f),
                E(150, "Balloon tyres", "+20% acceleration. Soft ground and shallows no longer slow you", m => m.Accel *= 1.2f, Perk.SoftSandTyres),
                E(240, "Long-legged gearing", "+12% top speed, +15% acceleration", m => { m.Speed *= 1.12f; m.Accel *= 1.15f; }),
                P(80, "Cold-drawn barrels", "+18% autocannon damage", m => m.PrimaryDamage *= 1.18f),
                P(180, "Linked feed", "+20% rate of fire", m => m.PrimaryCooldown /= 1.2f),
                P(340, "Keel-nail rounds", "Rounds punch through the first machine and into the one behind", null, Perk.PiercingRounds),
                S(80, "Third tube", "One more rocket per salvo", m => m.SecondaryBurst += 1),
                S(170, "Quick clutch", "Dash recharges 30% sooner", m => m.AbilityCooldown *= 0.7f),
                S(320, "Skid smoke", "Dash lays a smoke screen behind you and reloads the rocket rack", null, Perk.SkidSmoke));
            Rig("bulwark",
                A(80, "Hull patches", "+12% hull", m => m.Hp *= 1.12f),
                A(180, "Harbour plate", "Front plate stops another 15%", m => m.Front *= 0.85f),
                A(340, "Welded stern", "+18% hull. Hits from behind no longer do extra damage", m => m.Hp *= 1.18f, Perk.ReinforcedRear),
                E(70, "Clean injectors", "+10% top speed", m => m.Speed *= 1.1f),
                E(160, "Split steering", "+30% turning and acceleration", m => { m.Turn *= 1.3f; m.Accel *= 1.3f; }),
                E(280, "Tug engine", "+12% top speed. Rams hit twice as hard and cost you nothing", m => m.Speed *= 1.12f, Perk.RamPlough),
                P(100, "Long charge", "+15% cannon damage", m => m.PrimaryDamage *= 1.15f),
                P(210, "Loader's bench", "Reloads 18% faster", m => m.PrimaryCooldown *= 0.82f),
                P(400, "Bell-ringers", "Every third shell is a double charge that stuns what it hits", null, Perk.BellRinger),
                S(80, "Second belt", "+35% coaxial gun damage", m => m.SecondaryDamage *= 1.35f),
                S(190, "Hydraulic plate", "Brace lasts 2 seconds longer", m => m.AbilityDuration *= 1.5f),
                S(360, "Return to sender", "Brace stores what it stops and lets it out as a shockwave", null, Perk.ReturnToSender));
            Rig("sandpiper",
                A(70, "Double skirt", "+15% hull", m => m.Hp *= 1.15f),
                A(150, "Cork bulkheads", "+18% hull", m => m.Hp *= 1.18f),
                A(280, "Bow fender", "+12% hull and a front plate that stops 25%", m => { m.Hp *= 1.12f; m.Front *= 0.75f; }),
                E(60, "Balanced fan", "+10% top speed", m => m.Speed *= 1.1f),
                E(140, "Bow thrusters", "+30% turning and acceleration", m => { m.Turn *= 1.3f; m.Accel *= 1.3f; }),
                E(260, "Second fan", "+14% top speed, +20% acceleration", m => { m.Speed *= 1.14f; m.Accel *= 1.2f; }),
                P(90, "Fuller heads", "+18% rocket damage", m => m.PrimaryDamage *= 1.18f),
                P(200, "Six-rail pods", "Two more rockets per ripple", m => m.PrimaryBurst += 2),
                P(380, "Gull-seekers", "Rockets steer toward the nearest target in front of them", null, Perk.GullSeekers),
                S(80, "Wide fuses", "+30% flak burst radius", m => m.SecondarySplash *= 1.3f),
                S(170, "Lift reserve", "Skip recharges 25% sooner", m => m.AbilityCooldown *= 0.75f),
                S(320, "Skipping stone", "Skip twice before it needs to recharge", null, Perk.SkippingStone));
            Rig("anvil",
                A(70, "Cab plates", "+15% hull", m => m.Hp *= 1.15f),
                A(160, "Sandbag rails", "Takes 25% less damage while dug in", m => m.DugInDamageTaken *= 0.75f),
                A(300, "Crane-grade frame", "+25% hull. Hits from behind no longer do extra damage", m => m.Hp *= 1.25f, Perk.ReinforcedRear),
                E(60, "Second gearbox", "+12% top speed", m => m.Speed *= 1.12f),
                E(140, "Balloon tyres", "+20% acceleration. Soft ground and shallows no longer slow you", m => m.Accel *= 1.2f, Perk.SoftSandTyres),
                E(230, "Power steering", "+35% turning, +10% top speed", m => { m.Turn *= 1.35f; m.Speed *= 1.1f; }),
                P(110, "Dense filling", "+15% mortar damage", m => m.PrimaryDamage *= 1.15f),
                P(220, "Air-burst fuse", "+20% blast radius", m => m.PrimarySplash *= 1.2f),
                P(400, "Cluster shell", "Each shell scatters five bomblets where it lands", null, Perk.ClusterShell),
                S(80, "Slow-burn smoke", "Smoke lasts 50% longer", m => m.SecondaryLife *= 1.5f),
                S(190, "Surveyed pits", "Dig in adds another 15% range", m => m.DugInRange *= 1.15f),
                S(340, "Spotter's smoke", "Smoke marks everything inside it: marked machines take 35% more damage", null, Perk.SpotterSmoke));
            Rig("lamprey",
                A(70, "Spare panels", "+15% hull", m => m.Hp *= 1.15f),
                A(160, "Insulated hull", "+20% hull", m => m.Hp *= 1.2f),
                A(290, "Dozer lip", "+12% hull and a front plate that stops 25%", m => { m.Hp *= 1.12f; m.Front *= 0.75f; }),
                E(60, "Tuned governor", "+10% top speed", m => m.Speed *= 1.1f),
                E(140, "Wide tracks", "+20% acceleration. Soft ground and shallows no longer slow you", m => m.Accel *= 1.2f, Perk.SoftSandTyres),
                E(230, "Overdrive", "+14% top speed, +20% turning", m => { m.Speed *= 1.14f; m.Turn *= 1.2f; }),
                P(90, "Fat capacitors", "+20% welder damage", m => m.PrimaryDamage *= 1.2f),
                P(190, "Long electrodes", "+22% welder reach", m => m.PrimaryRange *= 1.22f),
                P(360, "Open circuit", "The arc jumps to three more machines and slows all of them", null, Perk.OpenCircuit),
                S(90, "Deep mines", "+30% mine damage, two more mines at once", m => { m.SecondaryDamage *= 1.3f; m.SecondaryMaxAlive += 2; }),
                S(180, "Twin generators", "Weld recharges 25% sooner", m => m.AbilityCooldown *= 0.75f),
                S(350, "Repair buoy", "Weld leaves a buoy behind that keeps repairing for 10 seconds", null, Perk.RepairBuoy));
            Rig("petrel",
                A(70, "Wicker and tin", "+15% hull", m => m.Hp *= 1.15f),
                A(150, "Seat plate", "+18% hull", m => m.Hp *= 1.18f),
                A(280, "Braced mast", "+25% hull", m => m.Hp *= 1.25f),
                E(60, "Trimmed blades", "+10% top speed", m => m.Speed *= 1.1f),
                E(150, "Bigger rudder", "+30% turning and acceleration", m => { m.Turn *= 1.3f; m.Accel *= 1.3f; }),
                E(260, "Supercharger", "+15% top speed", m => m.Speed *= 1.15f),
                P(90, "Cold-drawn barrel", "+18% nose gun damage", m => m.PrimaryDamage *= 1.18f),
                P(190, "Electric feed", "+20% rate of fire", m => m.PrimaryCooldown /= 1.2f),
                P(370, "Crackle rounds", "Nose gun rounds burst on impact and catch whatever is nearby", null, Perk.BurstRounds),
                S(90, "Fourth rack", "One more bomb per stick", m => m.SecondaryBurst += 1),
                S(180, "Warm-air sense", "Updraft recharges 30% sooner", m => m.AbilityCooldown *= 0.7f),
                S(340, "Lamp-oil bombs", "Bombs leave burning oil where they land", null, Perk.BurningOil));
        }

        static UpgradeDef A(int cost, string n, string e, Action<UnitMods> f, Perk p = Perk.None) => new UpgradeDef { Cost = cost, Name = n, Effect = e, Apply = f, Perk = p };
        static UpgradeDef E(int cost, string n, string e, Action<UnitMods> f, Perk p = Perk.None) => A(cost, n, e, f, p);
        static UpgradeDef P(int cost, string n, string e, Action<UnitMods> f, Perk p = Perk.None) => A(cost, n, e, f, p);
        static UpgradeDef S(int cost, string n, string e, Action<UnitMods> f, Perk p = Perk.None) => A(cost, n, e, f, p);
        static void Rig(string id, params UpgradeDef[] d)
        {
            var t = new UpgradeDef[4, MaxLevel];
            for (int i = 0; i < 4; i++) for (int l = 0; l < MaxLevel; l++) t[i, l] = d[i * MaxLevel + l];
            _all[id] = t;
        }

        /// <summary>Level is 1..3. Null when the rig has no such upgrade.</summary>
        public static UpgradeDef Get(string rig, UpgradeTrack track, int level) => level >= 1 && level <= MaxLevel && _all.TryGetValue(rig, out var t) ? t[(int)track, level - 1] : null;
        /// <summary>The next step the player can buy on a track, or null when it is finished.</summary>
        public static UpgradeDef Next(string rig, UpgradeTrack track) => Get(rig, track, SaveSystem.Data.UpgradeLevel(rig, track) + 1);
        public static string TrackName(UpgradeTrack t) => t == UpgradeTrack.Armour ? "Armour" : t == UpgradeTrack.Engine ? "Engine" : t == UpgradeTrack.Primary ? "Main gun" : "Special";

        /// <summary>Spend salvage on the next level of a track. Returns false when finished or too expensive.</summary>
        public static bool TryBuy(string rig, UpgradeTrack track)
        {
            var d = Next(rig, track); if (d == null || SaveSystem.Data.Salvage < d.Cost) return false;
            SaveSystem.Data.Salvage -= d.Cost; SaveSystem.Data.SetUpgradeLevel(rig, track, SaveSystem.Data.UpgradeLevel(rig, track) + 1); SaveSystem.Save(); return true;
        }

        /// <summary>Everything a set of levels adds up to. Never null.</summary>
        public static UnitMods Mods(string rig, int[] levels)
        {
            var m = new UnitMods(); if (levels == null || !_all.TryGetValue(rig, out var t)) return m;
            for (int i = 0; i < 4 && i < levels.Length; i++)
                for (int l = 0; l < levels[i] && l < MaxLevel; l++) { var d = t[i, l]; d.Apply?.Invoke(m); m.Perks |= d.Perk; }
            return m;
        }
        public static int[] SavedLevels(string rig)
        {
            var l = new int[4]; for (int i = 0; i < 4; i++) l[i] = SaveSystem.Data.UpgradeLevel(rig, (UpgradeTrack)i); return l;
        }

        /// <summary>Garage bars for a rig at the given levels (null = what the player owns).</summary>
        public static RigStats Stats(string rig, int[] levels = null)
        {
            var u = UnitCatalog.Get(rig); var m = Mods(rig, levels ?? SavedLevels(rig)); var w = WeaponCatalog.Get(u.Primary); var s = new RigStats();
            float hp = u.MaxHp * m.Hp, front = u.FrontArmour * m.Front; s.Hp = Mathf.RoundToInt(hp);
            if (w != null) s.PrimaryDps = w.DamageAmount * m.PrimaryDamage * (w.Burst + m.PrimaryBurst) / (w.Cooldown * m.PrimaryCooldown + (w.Burst + m.PrimaryBurst - 1) * w.BurstInterval);
            s.Armour = Mathf.Clamp01(hp / Mathf.Lerp(1, front, 0.6f) / 1100f); s.Speed = Mathf.Clamp01(u.Speed * m.Speed / 13f);
            s.Firepower = Mathf.Clamp01(s.PrimaryDps * (w != null && w.SplashRadius > 2 ? 1.6f : 1) / 125f); s.Reach = w == null ? 0 : Mathf.Clamp01(w.Range * m.PrimaryRange / 30f);
            return s;
        }
    }
}
