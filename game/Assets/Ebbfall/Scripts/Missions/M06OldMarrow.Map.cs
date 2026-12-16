using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// The Bedrock Cut. A pit in three steps with a haul road down the west side and a shorter, harder ramp down the east; Pilings stands on the north lip,
    /// and the machine has already dug a way up to it. Old Marrow works the floor.
    /// </summary>
    public partial class M06OldMarrow
    {
        static Vector2 V(float x, float y) => new Vector2(x, y);
        static readonly Vector2 Pit = V(62, 50), PumpHouse = V(62, 104.5f), GantryWest = V(51, 80.5f), GantryEast = V(73.4f, 86.5f);
        /// <summary>The floor: half sizes of the ellipse a machine this big can walk in.</summary>
        static readonly Vector2 Floor = V(31, 17);
        static readonly Vector2[] Rim = Relief.Line(V(124, 18), V(112, 14), V(96, 12.5f), V(76, 12), V(58, 12), V(42, 14)), WestRoad = Relief.Line(V(42, 14), V(30, 19), V(20.5f, 29), V(16.8f, 40), V(17, 52), V(22, 64.5f), V(31, 70), V(40, 68), V(47, 63.5f), V(53, 57));
        static readonly Vector2[] EastRoad = Relief.Line(V(80, 12), V(90, 17), V(99, 27), V(101, 37), V(95, 44), V(85, 49), V(77, 50)), North = Relief.Line(V(62, 60), V(62, 70), V(62, 80), V(62, 90), V(62, 97)), Village = Relief.Line(V(20, 100), V(36, 98.5f), V(50, 96.5f), V(62, 97), V(76, 97), V(90, 99), V(106, 98));

        public override void BuildMap(MapBuilder b)
        {
            b.Size(124, 120, 46).Base(Surface.Silt, 3.7f).Dunes(0.34f, 16).Patches(Surface.Cracked, 12, 0.5f).Patches(Surface.Rock, 9, 0.28f, 3);
            // Three steps down.
            b.Ellipse(Pit, 51, 34, 2.4f, 1.5f).Ellipse(Pit, 41, 25.5f, 0.9f, 1.4f).Ellipse(Pit, Floor.x, Floor.y, -0.6f, 1.5f).EachCell((p, s) => { float a = (p.x - Pit.x) / Floor.x, c = (p.y - Pit.y) / Floor.y, r = Mathf.Sqrt(a * a + c * c); return r < 0.97f ? (Mathf.PerlinNoise(p.x * 0.13f, p.y * 0.2f) < 0.62f ? Surface.Rock : Surface.Cracked) : r < 1.36f && Mathf.PerlinNoise(p.x * 0.2f + 7, p.y * 0.2f) < 0.45f ? Surface.Rock : s; });
            b.Highlands(6, 3.6f, 10).Ellipse(V(0, 121), 17, 22, 7.2f, 2).Ellipse(V(124, 121), 15, 20, 7.2f, 2).Ellipse(V(0, 0), 27, 19, 7.2f, 2).Ellipse(V(1, 34), 8, 15, 7.2f, 2).Ellipse(V(124, 76), 10, 15, 7.2f, 2).Ellipse(V(2, 78), 9, 10, 7.2f, 2).Ellipse(V(35.4f, 43), 3.6f, 2.4f, -2.9f, 2.4f).Ellipse(V(90.4f, 55.6f), 2.6f, 2, -2.8f, 2.2f).Water(-2.3f);
            b.Grade(Rim, new[] { 3.7f }, 6, Surface.Road).Grade(WestRoad, new[] { 3.7f, 3.3f, 2.5f, 2.4f, 2.3f, 1.7f, 0.9f, 0.1f, -0.6f }, 5.4f, Surface.Road, 2).Grade(EastRoad, new[] { 3.7f, 3.1f, 2.4f, 1.7f, 0.9f, -0.2f, -0.6f }, 5.2f, Surface.Road, 2);
            // The way it has dug toward the town, wide enough to walk in.
            b.Grade(North, new[] { -0.6f, 0.5f, 1.5f, 2.6f, 3.5f }, 15, Surface.Rock, 3).Grade(Village, new[] { 3.7f }, 7, Surface.Silt, 4).Grade(new[] { V(62, 102), V(62, 107) }, new[] { 3.7f }, 15, Surface.Cracked, 3);

            // ---- Pilings, its south edge ----
            b.Prop("pump_house", PumpHouse.x, PumpHouse.y, 0, "pump"); foreach (var (id, x, y) in new[] { ("stilt_house_a", 52.4f, 94), ("stilt_house_b", 72.6f, 95.2f), ("stilt_house_c", 44, 103.4f), ("stilt_house_b", 79.5f, 104), ("stilt_house_a", 35.5f, 104.6f), ("stilt_house_c", 90, 105) }) b.Prop(id, x, y, 0, "house");
            b.Prop("shack_a", 27, 104.4f).Prop("shack_c", 99, 104.6f).Prop("water_tower", 70.6f, 106, 0).Prop("windmill", 52.8f, 106.8f).Prop("windmill", 108, 103).Prop("market_awning", 42, 95.2f).Prop("net_rack", 36, 94.6f).Prop("net_rack", 85.4f, 101.4f).Prop("boat_small", 84.6f, 95.4f, 12).Prop("boat_small", 30.6f, 96.4f, -16).Prop("crates", 47.6f, 99.8f).Prop("crates", 77, 100.6f).Prop("barrel", 66.2f, 101.4f).Prop("flag_halyard", 57, 101.4f).Prop("tyre_stack", 67.6f, 93).Prop("crates", 57.6f, 93.2f).Prop("tyre_stack", 60, 92.6f).Prop("wreck_rowboat", 64, 92.8f, 4);
            // ---- the gantries over the cut ----
            b.Prop("auth_pump_mast", GantryWest.x, GantryWest.y, 0, "gantry").Prop("auth_pump_mast", GantryEast.x, GantryEast.y, 0, "gantry");

            // ---- rim: where we arrive ----
            b.Prop("auth_barrier", 49.6f, 16.8f).Prop("auth_toll_booth", 45, 18.2f, 0, "gate").Prop("sandbags", 37, 12.2f).Prop("sandbags", 40.4f, 19.6f).Prop("auth_crate", 35, 23).Prop("bones_leviathan", 86, 8.6f).Prop("wreck_barge", 103, 8.4f).Prop("auth_pylon", 68.5f, 8.4f, 0, "pylon").Prop("auth_pylon", 104, 20, 0, "pylon").Prop("auth_pylon", 114, 40, 0, "pylon").Prop("auth_pylon", 33, 9.4f, 0, "pylon");
            // ---- upper step ----
            b.Prop("auth_office", 10.4f, 57, 0).Prop("auth_crate", 22.4f, 44).Prop("auth_crate", 23.4f, 45.4f).Prop("sandbags", 20, 59.4f).Prop("auth_tank", 12.6f, 46).Prop("wreck_crane", 26.5f, 39.4f).Prop("auth_floodlight", 22.4f, 35.6f, 0, "flood").Prop("auth_floodlight", 60, 19.6f, 0, "flood").Prop("auth_bunker", 108.6f, 50).Prop("auth_tank", 110.8f, 44).Prop("sandbags", 103, 33.6f).Prop("auth_crate", 107, 56.6f).Prop("auth_floodlight", 103.6f, 59, 0, "flood").Prop("sandbags", 94.6f, 22.4f).Prop("barrel", 97.6f, 33.4f).Prop("barrel", 98.4f, 33).Prop("barrel", 24.8f, 61.6f);
            // ---- lower step ----
            b.Prop("bones_leviathan", 30.2f, 34.8f).Prop("shell_giant", 47, 27.6f).Prop("auth_crate", 36, 64.6f).Prop("auth_crate", 37.6f, 64.4f).Prop("sandbags", 44.4f, 69.8f).Prop("condenser", 88, 66.4f).Prop("auth_floodlight", 82, 69.6f, 0, "flood").Prop("auth_floodlight", 41.6f, 73, 0, "flood").Prop("auth_crate", 94, 60).Prop("auth_tank", 98.6f, 52).Prop("wreck_tug", 76, 28).Prop("rock_c", 88, 32.6f).Prop("rock_b", 26.6f, 52).Prop("barrel", 91, 47.4f).Prop("barrel", 48.4f, 66.8f);
            // ---- the floor: spoil, bones, what is left of earlier shifts ----
            b.Prop("rock_c", 36, 54).Prop("rock_b", 47, 59.6f).Prop("rock_c", 85.6f, 41.4f).Prop("rock_b", 79, 62).Prop("bones_leviathan", 84.2f, 57.6f).Prop("rock_spire", 34, 50.4f).Prop("auth_tank", 72.4f, 64).Prop("rock_a", 50, 36.6f).Prop("rock_a", 74, 54);
            b.Posts(Rim, "lamp_post", 13, 4, "lamp", false, 0.1f, 0.95f).Posts(Village, "lamp_post", 11, 4.2f, "lamp", false, 0.06f, 0.94f);
            b.Ruts(Rim, 3).Ruts(WestRoad, 4).Ruts(EastRoad, 4).Marks("decal_tracks", Pit, 20, 14);
            var keep = new[] { Rim, WestRoad, EastRoad, North, Village }; b.Strew(new[] { "rock_a", "rock_a", "rock_b", "coral_c", "kelp_dry", "driftwood" }, V(62, 56), 72, 80, 4.6f, keep, 4.6f).Strew(new[] { "kelp_dry", "driftwood", "coral_a", "coral_b" }, V(62, 106), 58, 40, 3.4f, keep, 4.4f).Strew(new[] { "kelp_dry", "coral_a", "driftwood", "rock_a" }, V(80, 8), 46, 26, 3.6f, keep, 4);
            // The middle of the floor is its ground, and nothing lies in the mouth of the cut.
            for (int i = b.Map.Props.Count - 1; i >= 0; i--) { var p = b.Map.Props[i]; if (p.Id != "rock_a" && p.Id != "rock_b" && p.Id != "coral_c" && p.Id != "driftwood" && p.Id != "kelp_dry" && !p.Id.StartsWith("coral") || p.Tag != null) continue; float a = (p.Pos.x - Pit.x) / 26, c = (p.Pos.y - Pit.y) / 11; if (a * a + c * c < 1 && p.Pos != V(50, 36.6f) || Mathf.Abs(p.Pos.x - 62) < 10.5f && p.Pos.y > 58 && p.Pos.y < 110) b.Map.Props.RemoveAt(i); }

            b.Point("start", 77, 12.4f).Point("start1", 52, 57).Point("start2", 70, 56).Point("start3", 72, 66); b.Zone("west", 51.5f, 58.5f, 5).Zone("east", 80, 49.6f, 5).Zone("pump", PumpHouse.x, PumpHouse.y, 5);
        }
    }
}
