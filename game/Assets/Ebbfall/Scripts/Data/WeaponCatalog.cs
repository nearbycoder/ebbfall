using System.Collections.Generic;

namespace Ebbfall
{
    public static class WeaponCatalog
    {
        public static readonly Dictionary<string, WeaponDef> All = new Dictionary<string, WeaponDef>();
        static WeaponCatalog()
        {
            Add(new WeaponDef { Id = "twin_autocannon", Name = "Twin autocannon", Projectile = ProjectileKind.Bullet, DamageAmount = 5.6f, Range = 14, Speed = 42, Cooldown = 0.115f, SpreadDeg = 2.2f, FireSfx = "fire_autocannon", FlashFx = "flash_small", ImpactFx = "impact_small" });
            Add(new WeaponDef { Id = "rocket_pair", Name = "Rocket pair", Projectile = ProjectileKind.Rocket, Damage = DamageKind.Explosive, DamageAmount = 34, Range = 18, Speed = 24, Cooldown = 3.2f, Burst = 2, BurstInterval = 0.14f, SplashRadius = 1.8f, HitsAir = false, FireSfx = "fire_rocket", FlashFx = "flash_rocket", ImpactFx = "explosion_small", TrailFx = "trail_rocket", Shake = 0.12f });
            Add(new WeaponDef { Id = "cannon_90", Name = "90 mm cannon", Projectile = ProjectileKind.Shell, Damage = DamageKind.Shell, DamageAmount = 78, Range = 17, Speed = 38, Cooldown = 1.35f, SpreadDeg = 0.6f, SplashRadius = 1.3f, HitsAir = false, FireSfx = "fire_cannon", FlashFx = "flash_large", ImpactFx = "explosion_small", TrailFx = "trail_shell", Recoil = 0.35f, Shake = 0.25f });
            Add(new WeaponDef { Id = "coax_mg", Name = "Coaxial gun", Projectile = ProjectileKind.Bullet, DamageAmount = 3.2f, Range = 13, Speed = 40, Cooldown = 0.1f, SpreadDeg = 3f, FireSfx = "fire_mg", FlashFx = "flash_small", ImpactFx = "impact_small" });
            Add(new WeaponDef { Id = "rocket_pods", Name = "Rocket pods", Projectile = ProjectileKind.Rocket, Damage = DamageKind.Explosive, DamageAmount = 22, Range = 17, Speed = 26, Cooldown = 1.5f, Burst = 4, BurstInterval = 0.09f, SpreadDeg = 3.5f, SplashRadius = 1.5f, FireSfx = "fire_rocket", FlashFx = "flash_rocket", ImpactFx = "explosion_small", TrailFx = "trail_rocket", Shake = 0.1f });
            Add(new WeaponDef { Id = "flak_burst", Name = "Flak burst", Projectile = ProjectileKind.Flak, Damage = DamageKind.Explosive, DamageAmount = 20, Range = 14, Speed = 34, Cooldown = 0.7f, SpreadDeg = 5, SplashRadius = 2.4f, FireSfx = "fire_flak", FlashFx = "flash_small", ImpactFx = "flak_puff" });
            Add(new WeaponDef { Id = "siege_mortar", Name = "Siege mortar", Projectile = ProjectileKind.Mortar, Damage = DamageKind.Explosive, DamageAmount = 120, Range = 26, MinRange = 6, Speed = 15, Cooldown = 2.6f, SpreadDeg = 1, SplashRadius = 3.2f, HitsAir = false, FireSfx = "fire_mortar", FlashFx = "flash_large", ImpactFx = "explosion_large", TrailFx = "trail_shell", Recoil = 0.5f, Shake = 0.3f });
            Add(new WeaponDef { Id = "smoke_shell", Name = "Smoke shell", Projectile = ProjectileKind.Smoke, DamageAmount = 0, Range = 24, MinRange = 3, Speed = 16, Cooldown = 9f, SplashRadius = 4.5f, HitsAir = false, FireSfx = "fire_mortar", FlashFx = "flash_large", ImpactFx = "smoke_screen" });
            Add(new WeaponDef { Id = "arc_welder", Name = "Arc welder", Projectile = ProjectileKind.Arc, Damage = DamageKind.Arc, DamageAmount = 11, Range = 7.5f, Speed = 999, Cooldown = 0.18f, ChainTargets = 2, FireSfx = "fire_arc", FlashFx = "flash_arc", ImpactFx = "impact_arc" });
            Add(new WeaponDef { Id = "mine_layer", Name = "Mine", Projectile = ProjectileKind.Mine, Damage = DamageKind.Explosive, DamageAmount = 140, Range = 2, Speed = 0, Cooldown = 3f, SplashRadius = 2.8f, HitsAir = false, MaxAlive = 6, FireSfx = "mine_drop", ImpactFx = "explosion_medium" });
            Add(new WeaponDef { Id = "nose_gun", Name = "Nose gun", Projectile = ProjectileKind.Bullet, DamageAmount = 6.4f, Range = 15, Speed = 44, Cooldown = 0.12f, SpreadDeg = 1.8f, FireSfx = "fire_autocannon", FlashFx = "flash_small", ImpactFx = "impact_small" });
            Add(new WeaponDef { Id = "bomb_stick", Name = "Bomb stick", Projectile = ProjectileKind.Bomb, Damage = DamageKind.Explosive, DamageAmount = 70, Range = 3, Speed = 8, Cooldown = 4.5f, Burst = 3, BurstInterval = 0.16f, SplashRadius = 2.6f, HitsAir = false, FireSfx = "bomb_drop", ImpactFx = "explosion_medium", Shake = 0.1f });
            Add(new WeaponDef { Id = "deck_gun", Name = "Constancy's deck gun", Projectile = ProjectileKind.Mortar, Damage = DamageKind.Explosive, DamageAmount = 170, Range = 999, Speed = 40, Cooldown = 1, Burst = 6, BurstInterval = 0.35f, SpreadDeg = 0, SplashRadius = 3.6f, HitsAir = false, FireSfx = "deck_gun_far", ImpactFx = "explosion_large", Shake = 0.4f });
            // Authority
            Add(new WeaponDef { Id = "drone_gun", Name = "Drone gun", Projectile = ProjectileKind.Bullet, DamageAmount = 3, Range = 9, Speed = 30, Cooldown = 0.5f, Burst = 3, BurstInterval = 0.07f, SpreadDeg = 4, FireSfx = "fire_mg", FlashFx = "flash_small", ImpactFx = "impact_small" });
            Add(new WeaponDef { Id = "light_mg", Name = "Light machine gun", Projectile = ProjectileKind.Bullet, DamageAmount = 4, Range = 12, Speed = 34, Cooldown = 1.1f, Burst = 6, BurstInterval = 0.08f, SpreadDeg = 4, FireSfx = "fire_mg", FlashFx = "flash_small", ImpactFx = "impact_small" });
            Add(new WeaponDef { Id = "cannon_60", Name = "60 mm cannon", Projectile = ProjectileKind.Shell, Damage = DamageKind.Shell, DamageAmount = 28, Range = 15, Speed = 26, Cooldown = 2.4f, SpreadDeg = 2, SplashRadius = 1.1f, HitsAir = false, FireSfx = "fire_cannon_light", FlashFx = "flash_medium", ImpactFx = "explosion_small", TrailFx = "trail_shell", Recoil = 0.25f });
            Add(new WeaponDef { Id = "twin_cannon", Name = "Twin cannon", Projectile = ProjectileKind.Shell, Damage = DamageKind.Shell, DamageAmount = 34, Range = 16, Speed = 26, Cooldown = 3f, Burst = 2, BurstInterval = 0.25f, SpreadDeg = 2, SplashRadius = 1.4f, HitsAir = false, FireSfx = "fire_cannon", FlashFx = "flash_large", ImpactFx = "explosion_small", TrailFx = "trail_shell", Recoil = 0.35f });
            Add(new WeaponDef { Id = "homing_missile", Name = "Homing missile", Projectile = ProjectileKind.Missile, Damage = DamageKind.Explosive, DamageAmount = 38, Range = 24, MinRange = 4, Speed = 13, Cooldown = 5f, TurnRate = 95, SplashRadius = 1.6f, FireSfx = "fire_missile", FlashFx = "flash_rocket", ImpactFx = "explosion_small", TrailFx = "trail_missile" });
            Add(new WeaponDef { Id = "skiff_flak", Name = "Skiff flak", Projectile = ProjectileKind.Flak, Damage = DamageKind.Explosive, DamageAmount = 11, Range = 13, Speed = 28, Cooldown = 1.2f, Burst = 2, BurstInterval = 0.15f, SpreadDeg = 5, SplashRadius = 1.6f, FireSfx = "fire_flak", FlashFx = "flash_small", ImpactFx = "flak_puff" });
            Add(new WeaponDef { Id = "strafe_rockets", Name = "Strafing rockets", Projectile = ProjectileKind.Rocket, Damage = DamageKind.Explosive, DamageAmount = 18, Range = 16, Speed = 20, Cooldown = 4.5f, Burst = 6, BurstInterval = 0.12f, SpreadDeg = 6, SplashRadius = 1.6f, FireSfx = "fire_rocket", FlashFx = "flash_rocket", ImpactFx = "explosion_small", TrailFx = "trail_rocket" });
            Add(new WeaponDef { Id = "landship_cannon", Name = "Landship battery", Projectile = ProjectileKind.Shell, Damage = DamageKind.Shell, DamageAmount = 55, Range = 24, Speed = 24, Cooldown = 3.6f, Burst = 3, BurstInterval = 0.3f, SpreadDeg = 3, SplashRadius = 2.2f, HitsAir = true, FireSfx = "fire_cannon", FlashFx = "flash_large", ImpactFx = "explosion_medium", TrailFx = "trail_shell", Recoil = 0.2f, Shake = 0.2f });
        }
        static void Add(WeaponDef d) => All[d.Id] = d;
        /// <summary>Private copy for one unit, so upgrades and scripts can edit stats without touching the catalog.</summary>
        public static WeaponDef Copy(string id)
        {
            var d = All[id];
            return new WeaponDef
            {
                Id = d.Id, Name = d.Name, Projectile = d.Projectile, Damage = d.Damage, DamageAmount = d.DamageAmount, Range = d.Range, MinRange = d.MinRange, Speed = d.Speed, Cooldown = d.Cooldown,
                Burst = d.Burst, BurstInterval = d.BurstInterval, SpreadDeg = d.SpreadDeg, SplashRadius = d.SplashRadius, SplashFalloff = d.SplashFalloff, TurnRate = d.TurnRate, HitsAir = d.HitsAir, HitsGround = d.HitsGround,
                Recoil = d.Recoil, Shake = d.Shake, FireSfx = d.FireSfx, FlashFx = d.FlashFx, ImpactFx = d.ImpactFx, TrailFx = d.TrailFx, ChainTargets = d.ChainTargets, MaxAlive = d.MaxAlive
            };
        }
        public static WeaponDef Get(string id) => string.IsNullOrEmpty(id) ? null : All[id];
    }
}
