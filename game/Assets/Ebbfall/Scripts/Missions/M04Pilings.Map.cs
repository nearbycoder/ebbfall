using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Pilings. A market square between the north road and a tidal pond; a quay and three piers of houses run out over the water.
    /// Pump houses: the gate (north), the pond (end of the middle pier), the pans (south-west).
    /// </summary>
    public partial class M04Pilings
    {
        static Vector2 V(float x, float y) => new Vector2(x, y);
        // The north road comes through the ridge to the square, the west road crosses the pans, the south causeway is ours.
        static readonly Vector2[] NorthRoad = Relief.Line(V(50, 103), V(49, 94), V(53, 84), V(55, 74), V(54, 64), V(52.5f, 54)), WestRoad = Relief.Line(V(-2, 47), V(8, 46), V(20, 48), V(32, 47), V(42, 49), V(51, 50)), SouthRoad = Relief.Line(V(60, -3), V(59, 8), V(55, 18), V(54, 28), V(52.5f, 38), V(52, 50));
        static readonly Vector2[] Quay = Relief.Line(V(60, 63), V(63.5f, 57), V(64.5f, 49), V(63.5f, 40), V(60, 32)), NorthPier = Relief.Line(V(62, 59), V(72, 60.5f), V(86, 62)), MidPier = { V(64, 48.5f), V(76, 48) }, SouthPier = Relief.Line(V(62, 36), V(72, 34), V(82, 33));
        static readonly Vector2 GatePump = V(47, 69), PondPump = V(80.5f, 50.5f), PansPump = V(35, 35.5f), Square = V(53, 49.5f), Mast = V(15.5f, 70);

        public override void BuildMap(MapBuilder b)
        {
            b.Size(116, 102, 44).Base(Surface.Silt, 0.02f).Dunes(0.4f, 15).Patches(Surface.Cracked, 13, 0.46f).Patches(Surface.Salt, 11, 0.3f, 2);
            // Salt pans to the south-west: shallow squares with walls of silt between them.
            for (int i = 0; i < 4; i++) for (int j = 0; j < 3; j++) { float x = 12 + i * 8.6f, y = 10 + j * 8.2f; b.Poly(new[] { V(x, y), V(x + 7, y), V(x + 7, y + 6.4f), V(x, y + 6.4f) }, i * 7 % 3 == j % 3 ? -0.5f : -0.22f, 1.4f, Surface.Salt); }
            // The pond, its outfall to the east, and a creek that once joined the two sides of the town.
            b.Ellipse(V(82, 46), 18, 21, -0.74f, 6).Ellipse(V(97, 45), 7, 14, -1.45f, 6);
            b.Highlands(6, 3.8f, 9).Scarp(Relief.Line(V(0, 96), V(18, 93), V(32, 94), V(42, 96)), 19, 3.6f).Scarp(Relief.Line(V(66, 95), V(78, 90), V(94, 89), V(116, 85)), 21, 3.6f).Scarp(Relief.Line(V(8, 62), V(20, 59), V(30, 61)), 4, 2.4f).Scarp(Relief.Line(V(80, 2), V(94, 8), V(112, 12)), 15, 3.4f);
            b.Band(new[] { V(97, 48), V(108, 49), V(118, 50) }, 8, -1.25f, 3.5f).Water(-0.35f);
            b.Grade(NorthRoad, new[] { 0.6f, 0.5f, 0.2f, 0.1f, 0.1f }, 5.2f, Surface.Road).Grade(WestRoad, new[] { 0.6f, 0.3f, 0.1f, 0.1f, 0.1f }, 4.8f, Surface.Road).Grade(SouthRoad, new[] { 0.5f, 0.2f, 0.1f, 0.1f, 0.1f }, 5, Surface.Road);
            b.Ellipse(Square, 9.5f, 7, 0.1f, 4).EachCell((p, s) => { float dx = (p.x - Square.x) / 10.5f, dy = (p.y - Square.y) / 7.6f; return dx * dx + dy * dy + (Mathf.PerlinNoise(p.x * 0.4f, p.y * 0.4f) - 0.5f) * 0.3f < 1 ? Surface.Road : s; });
            // Boards. The water round the piers is shallow enough to wade; the deep part lies beyond them.
            b.Grade(Quay, new[] { 0.06f }, 5, Surface.Deck, 2.4f).Grade(NorthPier, new[] { 0.06f }, 4.2f, Surface.Deck, 2.4f).Grade(SouthPier, new[] { 0.06f }, 4.2f, Surface.Deck, 2.4f).Grade(MidPier, new[] { 0.06f }, 4.6f, Surface.Deck, 2.4f);
            Boards(b, 73, 43, 88.5f, 54.5f); Boards(b, 84, 58, 91, 65); Boards(b, 80, 29.5f, 87, 36); Boards(b, 41, 64.5f, 52, 73); Boards(b, 29.5f, 31, 41, 40);
            b.Grade(new[] { V(50, 66), V(55, 66) }, new[] { 0.06f }, 3.6f, Surface.Deck, 2).Grade(new[] { V(36, 38), V(38, 48) }, new[] { 0.06f, 0.1f }, 3.4f, Surface.Deck, 2).Grade(new[] { V(40, 34), V(54, 33) }, new[] { 0.06f, 0.1f }, 3.2f, Surface.Deck, 2).Grade(new[] { V(53, 50), V(64, 49) }, new[] { 0.1f, 0.06f }, 5, Surface.Deck, 2);

            // ---- the three pump houses ----
            b.Prop("pump_house", GatePump.x, GatePump.y, 0, "pump_gate").Prop("pump_house", PondPump.x, PondPump.y, 0, "pump_pond").Prop("pump_house", PansPump.x, PansPump.y, 0, "pump_pans");

            // ---- houses: doors to the boards, backs to the weather ----
            (string, float, float)[] houses =
            {
                ("stilt_house_a", 69.5f, 64.5f), ("stilt_house_c", 76.5f, 66), ("stilt_house_b", 70, 53), ("stilt_house_b", 69, 38.5f), ("stilt_house_a", 76, 38), ("stilt_house_c", 70.5f, 28.8f),
                ("stilt_house_c", 57.5f, 59.5f), ("stilt_house_a", 57, 41), ("stilt_house_b", 46.5f, 57.5f), ("stilt_house_a", 39.5f, 55), ("stilt_house_c", 44.2f, 39.6f), ("stilt_house_b", 60.5f, 69.5f), ("stilt_house_a", 47, 29.5f), ("stilt_house_c", 59.5f, 26.5f), ("stilt_house_b", 29, 53.5f),
            };
            foreach (var (id, x, y) in houses) b.Prop(id, x, y, 0, "house");
            b.Prop("shack_a", 62, 76).Prop("shack_c", 41.5f, 78, 0).Prop("shack_b", 19.5f, 53.4f).Prop("shack_a", 48, 21).Prop("shack_b", 65, 20).Prop("shack_c", 36.5f, 64.5f);
            b.Prop("water_tower", 44, 49.2f, 0, "tower").Prop("windmill", 26.5f, 28).Prop("windmill", 63, 14);
            // ---- the square ----
            b.Prop("market_awning", 48.2f, 54.2f).Prop("market_awning", 57.2f, 53.8f).Prop("market_awning", 49.4f, 46.4f).Prop("market_awning", 57.8f, 45.6f).Prop("flag_halyard", 60, 52.8f).Prop("crates", 46.6f, 52.2f).Prop("crates", 59.4f, 47).Prop("net_rack", 61.2f, 45.2f).Prop("net_rack", 66.8f, 45.2f);
            // ---- working shore ----
            foreach (var (x, y, r) in new[] { (72f, 57.4f, 8f), (79f, 57.2f, -6f), (93.5f, 60.5f, 24f), (91.5f, 47.5f, 80f), (91.5f, 41f, 64f), (88, 33.5f, 12), (74, 30.3f, -8), (95, 38.5f, 30), (98.5f, 55, -20), (67.5f, 50.8f, 0), (83f, 57f, 5f) }) b.Prop("boat_small", x, y, r, "boat");
            b.Prop("wreck_tug", 98, 30.5f).Prop("wreck_rowboat", 66.5f, 24.5f, 20).Prop("wreck_rowboat", 104, 58, 60).Prop("net_rack", 64, 66).Prop("net_rack", 82.5f, 36.4f).Prop("net_rack", 79, 64.6f).Prop("crates", 89.6f, 63.8f).Prop("crates", 86, 30.6f).Prop("crates", 74.2f, 52.8f).Prop("barrel", 61.8f, 34.4f).Prop("barrel", 62.8f, 34.9f);
            foreach (var p in new[] { V(73, 43), V(78, 42.6f), V(88.6f, 43), V(88.8f, 54.6f), V(84, 58), V(91.2f, 65), V(91.2f, 58), V(87.2f, 29.4f), V(80, 29.3f), V(87.2f, 36) }) b.Prop("pier_piling", p.x, p.y);
            // ---- the north gate: a barricade of everything nobody needed ----
            b.Prop("tyre_stack", 49.2f, 79.5f).Prop("tyre_stack", 48.4f, 80.8f).Prop("wreck_rowboat", 46.2f, 80.2f, 10).Prop("crates", 59.6f, 79).Prop("net_rack", 40.5f, 70.5f).Prop("crates", 42.4f, 65.6f).Prop("barrel", 52.8f, 72.4f);
            // ---- the west ridge: Stroud's spotter ----
            b.Prop("radio_mast", Mast.x, Mast.y, 0, "spotter").Prop("auth_crate", 18.2f, 71).Prop("auth_crate", 13.2f, 68.4f).Prop("auth_barrier", 19, 67.4f).Prop("decal_helipad", 21.5f, 72.5f);
            // ---- pans and fields ----
            b.Prop("fence_rope", 24, 30).Prop("fence_rope", 28, 30).Prop("fence_rope", 24, 22).Prop("salt_pillar", 11, 27).Prop("salt_pillar", 13.5f, 33).Prop("wreck_barge", 18.5f, 37.5f).Prop("shell_giant", 41, 14);
            b.Posts(NorthRoad, "lamp_post", 10, 3.6f, "lamp", false, 0.2f).Posts(WestRoad, "lamp_post", 11, 3.4f, "lamp", false, 0.3f, 0.9f).Posts(SouthRoad, "lamp_post", 10, 3.6f, "lamp", false, 0.14f, 0.9f).Posts(Quay, "lamp_post", 9, 2.9f, "lamp").Posts(NorthPier, "lamp_post", 9, 2.3f, "lamp", false, 0.3f, 0.8f).Posts(SouthPier, "lamp_post", 9, 2.3f, "lamp", false, 0.3f, 0.8f);
            b.Ruts(NorthRoad, 4).Ruts(WestRoad, 4).Ruts(SouthRoad, 4).Marks("decal_tracks", Square, 8, 5);
            var roads = new[] { NorthRoad, WestRoad, SouthRoad, Quay, NorthPier, SouthPier, MidPier };
            b.Strew(new[] { "kelp_dry", "kelp_dry", "rock_a", "driftwood" }, V(58, 50), 62, 120, 3.2f, roads, 4.2f).Strew(new[] { "coral_a", "coral_b", "coral_c", "kelp_dry" }, V(24, 72), 20, 26, 2.6f, roads, 4).Strew(new[] { "rock_a", "rock_b", "coral_a" }, V(96, 86), 22, 16, 4, roads, 4).Strew(new[] { "kelp_dry" }, V(96, 46), 24, 40, 2, roads, 3.4f).Strew(new[] { "driftwood", "tyre_stack", "kelp_dry" }, V(86, 18), 18, 14, 3, roads, 4);

            b.Point("start", 58.6f, 13).Point("start1", 53, 46).Point("start2", 55, 47).Point("start3", 53, 48).Point("start4", 53, 48).Zone("square", Square.x, Square.y, 6).Zone("gate", 51.5f, 65.5f, 5).Zone("pond", 76, 46, 5).Zone("pans", 38, 38, 5);
        }
        /// <summary>A timber platform.</summary>
        static void Boards(MapBuilder b, float x0, float y0, float x1, float y1)
        {
            b.EachVertex((p, h) => { float d = Mathf.Max(Mathf.Max(x0 - p.x, p.x - x1), Mathf.Max(y0 - p.y, p.y - y1)); float t = Mathf.Clamp01(d / 2.4f); return Mathf.Lerp(0.06f, h, t * t * (3 - 2 * t)); });
            b.EachCell((p, s) => p.x > x0 && p.x < x1 && p.y > y0 && p.y < y1 ? Surface.Deck : s);
        }
    }
}
