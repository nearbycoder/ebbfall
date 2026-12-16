using System.Collections.Generic;

namespace Ebbfall
{
    /// <summary>All unit stats. Balance lives here.</summary>
    public static class UnitCatalog
    {
        public static readonly Dictionary<string, UnitDef> All = new Dictionary<string, UnitDef>();
        static UnitCatalog()
        {
            // --- Halyard Company ---
            Add(new UnitDef { Id = "kestrel", Name = "Kestrel", Blurb = "Scout buggy. Fast, light, first in.", Team = Team.Halyard, Move = MoveKind.Wheeled, MaxHp = 220, Speed = 9.5f, Accel = 18, TurnRate = 260, TurretTurnRate = 360, Radius = 0.9f, SightRange = 22, Primary = "twin_autocannon", Secondary = "rocket_pair", Ability = "dash", AbilityCooldown = 6, Threat = 2, EngineSfx = "engine_light" });
            Add(new UnitDef { Id = "bulwark", Name = "Bulwark", Blurb = "Heavy crawler. Slow, stubborn, hard to move.", Team = Team.Halyard, Move = MoveKind.Tracked, MaxHp = 520, FrontArmour = 0.7f, Speed = 5.2f, Accel = 9, TurnRate = 130, TurretTurnRate = 170, Radius = 1.35f, Primary = "cannon_90", Secondary = "coax_mg", Ability = "brace", AbilityCooldown = 12, Threat = 4, EngineSfx = "engine_heavy" });
            Add(new UnitDef { Id = "sandpiper", Name = "Sandpiper", Blurb = "Hovercraft. Goes where the roads don't.", Team = Team.Halyard, Move = MoveKind.Hover, MaxHp = 280, Speed = 8f, Accel = 9, TurnRate = 200, TurretTurnRate = 260, Radius = 1.2f, Primary = "rocket_pods", Secondary = "flak_burst", Ability = "skip", AbilityCooldown = 7, Threat = 3, EngineSfx = "engine_hover" });
            Add(new UnitDef { Id = "anvil", Name = "Anvil", Blurb = "Siege truck. Argues from a distance.", Team = Team.Halyard, Move = MoveKind.Wheeled, MaxHp = 300, Speed = 5f, Accel = 8, TurnRate = 120, TurretTurnRate = 110, Radius = 1.35f, Primary = "siege_mortar", Secondary = "smoke_shell", Ability = "dig_in", AbilityCooldown = 2, Threat = 4, EngineSfx = "engine_heavy" });
            Add(new UnitDef { Id = "lamprey", Name = "Lamprey", Blurb = "Engineer rig. Welds friends, wires enemies.", Team = Team.Halyard, Move = MoveKind.Tracked, MaxHp = 360, Speed = 6f, Accel = 10, TurnRate = 170, TurretTurnRate = 260, Radius = 1.15f, Primary = "arc_welder", Secondary = "mine_layer", Ability = "weld", AbilityCooldown = 14, Threat = 3, EngineSfx = "engine_medium" });
            Add(new UnitDef { Id = "petrel", Name = "Petrel", Blurb = "Gyrocopter. One pilot, no argument.", Team = Team.Halyard, Move = MoveKind.Air, AirHeight = 3.2f, HasTurret = false, MaxHp = 240, Speed = 10f, Accel = 12, TurnRate = 220, Radius = 1.1f, SightRange = 24, Primary = "nose_gun", Secondary = "bomb_stick", Ability = "updraft", AbilityCooldown = 9, Threat = 3, EngineSfx = "engine_rotor" });
            // --- Cordon Authority ---
            Add(new UnitDef { Id = "notary", Name = "Notary drone", Team = Team.Authority, Move = MoveKind.Air, AirHeight = 2.2f, HasTurret = false, MaxHp = 28, Speed = 8, Accel = 14, TurnRate = 300, Radius = 0.5f, SightRange = 16, Primary = "drone_gun", SalvageDrop = 4, Threat = 1, Brain = "swarm", EngineSfx = "engine_drone" });
            Add(new UnitDef { Id = "bailiff", Name = "Bailiff armoured car", Team = Team.Authority, Move = MoveKind.Wheeled, MaxHp = 105, Speed = 7.5f, Accel = 13, TurnRate = 220, Radius = 0.95f, Primary = "light_mg", SalvageDrop = 12, Threat = 2, Brain = "flanker", EngineSfx = "engine_light" });
            Add(new UnitDef { Id = "assessor", Name = "Assessor tank", Team = Team.Authority, Move = MoveKind.Tracked, MaxHp = 260, FrontArmour = 0.8f, Speed = 4.5f, Accel = 8, TurnRate = 120, TurretTurnRate = 130, Radius = 1.25f, Primary = "cannon_60", SalvageDrop = 25, Threat = 4, Brain = "line", EngineSfx = "engine_medium" });
            Add(new UnitDef { Id = "collector", Name = "Collector heavy tank", Team = Team.Authority, Move = MoveKind.Tracked, MaxHp = 620, FrontArmour = 0.5f, Speed = 3f, Accel = 5, TurnRate = 80, TurretTurnRate = 85, Radius = 1.7f, Primary = "twin_cannon", Secondary = "light_mg", SalvageDrop = 60, Threat = 8, Brain = "line", EngineSfx = "engine_heavy" });
            Add(new UnitDef { Id = "auditor", Name = "Auditor missile truck", Team = Team.Authority, Move = MoveKind.Wheeled, MaxHp = 120, Speed = 5, Accel = 9, TurnRate = 140, Radius = 1.2f, SightRange = 26, Primary = "homing_missile", SalvageDrop = 30, Threat = 5, Brain = "artillery", EngineSfx = "engine_medium" });
            Add(new UnitDef { Id = "usher", Name = "Usher hover skiff", Team = Team.Authority, Move = MoveKind.Hover, MaxHp = 160, Speed = 7.5f, Accel = 8, TurnRate = 180, Radius = 1.15f, Primary = "skiff_flak", SalvageDrop = 20, Threat = 4, Brain = "flanker", EngineSfx = "engine_hover" });
            Add(new UnitDef { Id = "summons", Name = "Summons gunship", Team = Team.Authority, Move = MoveKind.Air, AirHeight = 4f, HasTurret = false, MaxHp = 300, Speed = 8, Accel = 8, TurnRate = 130, Radius = 1.6f, SightRange = 24, Primary = "strafe_rockets", Secondary = "light_mg", SalvageDrop = 45, Threat = 7, Brain = "gunship", EngineSfx = "engine_rotor" });
            Add(new UnitDef { Id = "tollgun", Name = "Toll gun", Team = Team.Authority, Move = MoveKind.Static, MaxHp = 260, TurretTurnRate = 120, Radius = 1.2f, SightRange = 18, Primary = "cannon_60", SalvageDrop = 20, Threat = 4, Brain = "turret" });
            Add(new UnitDef { Id = "tariff", Name = "Tariff battery", Team = Team.Authority, Move = MoveKind.Static, MaxHp = 300, TurretTurnRate = 100, Radius = 1.4f, SightRange = 26, Primary = "homing_missile", SalvageDrop = 30, Threat = 5, Brain = "turret" });
            Add(new UnitDef { Id = "ledger", Name = "Ledger searchlight", Team = Team.Authority, Move = MoveKind.Static, MaxHp = 120, TurretTurnRate = 40, Radius = 1.0f, SightRange = 16, SalvageDrop = 10, Threat = 1, Brain = "searchlight" });
            Add(new UnitDef { Id = "old_marrow", Name = "Old Marrow", Team = Team.Authority, Move = MoveKind.Tracked, MaxHp = 6000, Speed = 1.2f, Accel = 1, TurnRate = 10, Radius = 5f, SightRange = 40, HasTurret = false, SalvageDrop = 400, Threat = 40, Brain = "boss_marrow", IsBoss = true, EngineSfx = "engine_boss" });
            Add(new UnitDef { Id = "marrow_leg", Name = "Crawler", Team = Team.Authority, Move = MoveKind.Static, HasTurret = false, MaxHp = 960, Radius = 1.6f, SightRange = 1, SalvageDrop = 40, Threat = 9, Brain = "none" });
            Add(new UnitDef { Id = "foreclosure", Name = "Foreclosure", Team = Team.Authority, Move = MoveKind.Tracked, MaxHp = 5200, FrontArmour = 0.6f, Speed = 2.6f, Accel = 3, TurnRate = 40, TurretTurnRate = 60, Radius = 3.2f, SightRange = 36, Primary = "landship_cannon", Secondary = "homing_missile", SalvageDrop = 500, Threat = 40, Brain = "boss_foreclosure", IsBoss = true, EngineSfx = "engine_boss" });
            // --- Neutral / allied ---
            Add(new UnitDef { Id = "tanker", Name = "Water tanker", Team = Team.Halyard, Move = MoveKind.Wheeled, MaxHp = 420, Speed = 4.6f, Accel = 5, TurnRate = 90, Radius = 1.4f, HasTurret = false, Threat = 5, Brain = "convoy", EngineSfx = "engine_heavy" });
            Add(new UnitDef { Id = "hauler", Name = "Evacuation hauler", Team = Team.Halyard, Move = MoveKind.Wheeled, MaxHp = 340, Speed = 5.4f, Accel = 6, TurnRate = 100, Radius = 1.35f, HasTurret = false, Threat = 5, Brain = "convoy", EngineSfx = "engine_heavy" });
        }
        static void Add(UnitDef d) => All[d.Id] = d;
        public static UnitDef Get(string id) => All[id];
        public static readonly string[] PlayerRigs = { "kestrel", "bulwark", "sandpiper", "anvil", "lamprey", "petrel" };
    }
}
