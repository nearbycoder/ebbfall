using System.Collections.Generic;
using UnityEngine;
using static Ebbfall.Lay;

namespace Ebbfall
{
    /// <summary>
    /// Sixty kilometres of old seabed. The haul road comes in from the south-west past a drowned barge, runs the whole length of a leviathan's ribs and stops at
    /// her skull, where it has always forked: west through the gorge, or east across the open salt. Both come back together below Pilings, on a causeway
    /// between two tide ponds.
    /// </summary>
    public partial class M03TheLongHaul
    {
        static readonly Vector2[] Trail = Curve(2.5f, V(-6, 15), V(10, 15), V(30, 18), V(50, 25), V(67, 30), V(81, 34), V(90, 41), V(92, 51), V(92, 66), V(92, 86));
        static readonly Vector2[] Gorge = Curve(2.5f, V(92, 86), V(86.5f, 92), V(80, 98), V(75, 106), V(73, 117), V(76, 127), V(83, 134), V(89, 141), V(92, 150));
        static readonly Vector2[] Salt = Curve(2.5f, V(92, 86), V(98, 91.5f), V(107, 95), V(122, 96), V(138, 96), V(150, 102), V(155, 114), V(150, 127), V(138, 135), V(123, 138), V(108, 140), V(97, 144), V(92, 150));
        static readonly Vector2[] Last = Curve(2.5f, V(92, 150), V(90.5f, 157), V(93, 165), V(99, 171), V(103, 177), V(104, 186));
        /// <summary>A crack in the west wall of the gorge that comes out behind the gun.</summary>
        static readonly Vector2[] Crack = Curve(2.5f, V(76, 103), V(68, 106), V(61, 112), V(59, 121), V(62, 130), V(70, 134), V(80, 132.5f));
        /// <summary>Where a truck ends up that has lost the one in front.</summary>
        // The strip between the tug and the rock, which is how they come at the file from the sea side.
        static readonly Vector2[] Beach = { V(60, 156.5f), V(77, 154.5f), V(92, 152) };
        static readonly Vector2[] Astray = Curve(2.5f, V(96, 146.5f), V(104, 148), V(111, 153), V(116, 159.5f));
        static readonly Vector2[][] Mines = { new[] { V(76.6f, 101.2f), V(74.6f, 102.4f), V(77.8f, 103.4f), V(75.6f, 104.6f) }, new[] { V(71.2f, 116), V(73.4f, 117), V(75.4f, 116.2f), V(72.2f, 118.4f), V(74.6f, 119) }, new[] { V(81.4f, 133.8f), V(83.4f, 132.6f), V(83.6f, 135.2f), V(85.6f, 134.6f), V(85.4f, 137) } };
        static readonly Vector2[] Wells = { V(126.5f, 108.5f), V(137.5f, 118.5f), V(117.5f, 124.5f) };

        public override void BuildMap(MapBuilder b)
        {
            b.Size(172, 192, 63).Base(Surface.Silt).Dunes(0.5f, 19).Patches(Surface.Cracked, 14, 0.4f, 2).Patches(Surface.Salt, 17, 0.3f, 7);
            // ---- rock: the gorge country in the west, the shelves that hem the trail in, the mesa inside the long road
            b.Poly(new[] { V(0, 92), V(24, 88), V(42, 92), V(56, 90), V(70, 88), V(80, 85), V(84, 88), V(87, 98), V(87, 110), V(96, 112), V(102, 120), V(101, 132), V(96, 138), V(88, 152), V(76, 150), V(60, 154), V(40, 152), V(0, 158) }, 3.6f, 1.8f, Surface.Rock);
            b.Poly(new[] { V(0, 150), V(58, 150), V(62, 158), V(58, 168), V(62, 180), V(72, 186), V(74, 192), V(0, 192) }, 3.4f, 1.8f, Surface.Rock);
            b.Poly(new[] { V(104, 0), V(102, 16), V(106, 28), V(103, 42), V(106, 56), V(104, 70), V(110, 80), V(124, 84), V(142, 82), V(158, 88), V(172, 92), V(172, 0) }, 3.2f, 1.8f, Surface.Rock);
            b.Poly(new[] { V(0, 34), V(14, 32), V(24, 38), V(28, 50), V(22, 62), V(26, 76), V(14, 84), V(0, 84) }, 3, 1.7f, Surface.Rock);
            b.Poly(new[] { V(60, 0), V(64, 10), V(76, 14), V(90, 12), V(104, 18), V(104, 0) }, 2.6f, 1.6f, Surface.Rock);
            b.Poly(new[] { V(172, 136), V(160, 140), V(152, 150), V(138, 152), V(124, 156), V(120, 164), V(128, 172), V(130, 192), V(172, 192) }, 3.2f, 1.8f, Surface.Rock);
            foreach (var r in new[] { (V(60, 58), 7f, 4.5f, 2.6f), (V(44, 76), 8, 4, 2.4f), (V(74, 70), 4.5f, 6, 2.5f), (V(137, 107.5f), 4.6f, 3.2f, 2.3f), (V(112, 112), 5, 6, 2.7f) }) b.Ellipse(r.Item1, r.Item2, r.Item3, r.Item4, 1.4f).Paint(r.Item1, Mathf.Min(r.Item2, r.Item3), Surface.Rock);
            // ---- hollows: the open salt, the wells, the tide ponds under Pilings
            b.Ellipse(V(132, 118), 26, 16, -0.35f, 8).EachCell((p, c) => c != Surface.Rock && ((p - V(132, 116)) / V(31, 24)).sqrMagnitude < 1 ? Surface.Salt : c); foreach (var w in Wells) b.Ellipse(w, 3.6f, 3, -1.15f, 2.6f).Paint(w, 4.6f, Surface.Cracked);
            b.Ellipse(V(50, 44), 10, 7, -0.5f, 5).Paint(V(50, 44), 10, Surface.Cracked).Ellipse(V(76, 172), 15, 12, -2.1f, 4).Ellipse(V(119, 180), 9, 11, -2.0f, 3).Ellipse(V(84, 187), 11, 5, -1.9f, 3).Water(-1.15f);
            b.Highlands(5, 3.8f, 8);
            // ---- the roads, cut through everything
            b.Ellipse(V(55, 121), 5, 4, 0.2f, 1.6f).Paint(V(55, 121), 5, Surface.Cracked).Band(Crack, 4.6f, 0.2f, 1.6f).Band(Gorge, 8.4f, 0, 1.6f).Band(Trail, 7, 0.1f, 3.5f).Band(Last, 6.5f, 0.25f, 3.2f).Band(Salt, 8, 0, 4);
            foreach (var l in new[] { Crack, Gorge }) b.EachCell((p, c) => MapBuilder.DistanceToLine(l, p, out _) < (l == Crack ? 3 : 4.8f) ? Surface.Cracked : c);
            b.EachCell((p, c) => MapBuilder.DistanceToLine(Trail, p, out _) < 4.4f || MapBuilder.DistanceToLine(Last, p, out _) < 3.6f ? Surface.Silt : c).Road(Trail, 3.4f, Surface.Road).Road(Last, 3.2f, Surface.Road);
            b.Poly(new[] { V(96, 175), V(112, 175), V(113, 192), V(95, 192) }, 0.3f, 2.2f, Surface.Silt);

            // ---- her
            for (int i = 0; i < Arches.Length; i++) b.Prop("bones_rib", 92 + (i % 2 == 0 ? 0.25f : -0.2f), Arches[i], 0, "rib", i % 3);
            b.Prop("bones_fallen", 92, 62, 0, "fallen").Prop("bones_skull", 92, 99.5f, 0).Prop("driftwood", 85, 56, 30).Prop("shell_giant", 84.2f, 63, 0).Prop("shell_giant", 101.4f, 74, 0, null, 1).Prop("coral_b", 101.4f, 55.4f, 4).Prop("kelp_dry", 98.6f, 69.6f, 9).Prop("coral_a", 84.6f, 76, 7).Prop("boat_small", 99.2f, 80.4f, 60);
            // ---- the trail, screen by screen
            b.Ruts(Trail, 4, miss: 0.1f).Ruts(Last, 2, miss: 0.2f).Ruts(Gorge, 4, miss: 0.35f).Ruts(Salt, 4, miss: 0.3f);
            b.Prop("wreck_trawler", 22, 27.5f, 0).Prop("net_rack", 31.5f, 25.5f, 0).Prop("pier_piling", 36, 10.5f, 0).Prop("pier_piling", 40, 11.7f, 40).Prop("pier_piling", 44, 13, 90).Prop("pier_piling", 48, 14.6f, 130).Prop("wreck_rowboat", 14, 8.6f, 12).Prop("rock_a", 5.5f, 23, 0);
            b.Prop("wreck_barge", 66, 38.6f, 0, "barge").Prop("crates", 54.8f, 35.6f, 8).Prop("tyre_stack", 75.2f, 41, 4).Prop("decal_oil", 64, 33.6f, 40).Prop("wreck_rowboat", 60.4f, 20.6f, 33).Prop("coral_c", 76, 25, 2).Prop("rock_b", 86, 27.4f, 4).Prop("wreck_crane", 43.5f, 36.8f, 0);
            b.Prop("wreck_submersible", 50, 44.5f, 0).Prop("shell_giant", 41.5f, 47.5f, 0).Prop("wreck_tug", 36.5f, 60, 0).Prop("windmill", 66.5f, 50, 0).Prop("shack_c", 72.5f, 53.5f, 0).Prop("rock_arch", 48, 61, 0).Prop("wreck_freighter_bow", 58, 78, 0);
            // ---- the gorge
            b.Prop("rock_spire", 69, 99.5f, 0).Prop("rock_c", 80.6f, 106, 0).Prop("rock_a", 77.5f, 111.4f, 30).Prop("crates", 69.9f, 111.6f, 5).Prop("wreck_rowboat", 79.2f, 122.6f, 20).Prop("sandbags", 73, 126.6f, 3).Prop("auth_crate", 81, 128.6f, 4).Prop("auth_floodlight", 71.2f, 130.6f, 0).Prop("wreck_submersible", 53.6f, 121.4f, 0).Prop("driftwood", 52.6f, 118.4f, 6);
            foreach (var p in new[] { (64f, 98f), (84, 116), (92, 124), (68, 142), (49, 110), (51, 134), (80, 145), (95, 132) }) b.Prop("rock_spire", p.Item1, p.Item2, p.Item1 * 9); foreach (var p in new[] { (70f, 94f), (86, 106), (82, 120), (66, 120), (68, 126), (91, 130), (76, 140), (47.5f, 126), (56, 104) }) b.Prop("rock_b", p.Item1, p.Item2, p.Item2 * 7);
            // ---- the open salt
            foreach (var w in Wells) b.Prop("decal_salt_ring", w.x, w.y, w.x * 9).Prop("decal_crater", w.x, w.y, w.y * 5); b.Prop("windmill", 130.5f, 111.5f, 0).Prop("water_tower", 141.8f, 121.8f, 0).Prop("windmill", 113.4f, 127.6f, 0).Prop("shack_a", 121.6f, 130.2f, 0).Prop("wreck_trawler", 126, 88.6f, 0).Prop("wreck_tug", 146.6f, 112, 0).Prop("boat_small", 122.4f, 115, 70).Prop("wreck_rowboat", 143.5f, 103.6f, 10).Prop("wreck_crane", 135, 143, 0).Prop("shell_giant", 160.6f, 119.5f, 0);
            // ---- where the weather catches them, and the way in
            b.Prop("wreck_tug", 83, 157.6f, 0).Prop("auth_pylon", 97.5f, 156.5f, 0).Prop("auth_pylon", 107.5f, 163, 0).Prop("rock_b", 100.5f, 163.5f, 5).Prop("boat_small", 86.4f, 168.4f, 30).Prop("boat_small", 110.6f, 169.5f, 80);
            foreach (var p in new[] { (94f, 178.6f, "stilt_house_a"), (93, 186, "stilt_house_c"), (114.6f, 178.4f, "stilt_house_b"), (115.4f, 186.4f, "stilt_house_a"), (85, 181.4f, "stilt_house_b"), (123.6f, 182.6f, "stilt_house_c"), (77, 186.6f, "stilt_house_a"), (104, 190.6f, "stilt_house_b") }) b.Prop(p.Item3, p.Item1, p.Item2, 0, "pilings");
            foreach (var p in Posts) b.Prop("lamp_post", p.x, p.y, 0, "lamp", p.x < 104 ? 0 : 0); foreach (var p in new[] { (73f, 178f), (69, 170), (78, 166.6f), (122, 173), (126, 178), (119, 190), (71, 183) }) b.Prop("pier_piling", p.Item1, p.Item2, p.Item2 * 11); b.RowH("walkway_h", 78, 90, 177.4f).RowV("walkway_v", 120, 172, 180).Prop("net_rack", 99.4f, 184.2f, 0).Prop("crates", 109.6f, 183.2f, 0).Prop("market_awning", 109.5f, 188, 0);

            b.RowH("fence_rope", 98, 110, 176.2f, "boom"); var keep = new[] { Trail, Gorge, Crack, Salt, Last, Astray, Beach, new[] { V(84, 88), V(101, 88) }, new[] { V(94, 62), V(104, 62) } };
            b.Strew(new[] { "salt_pillar" }, V(132, 116), 34, 26, 5.5f, keep, 6).Strew(new[] { "coral_a", "coral_b", "coral_c", "kelp_dry", "kelp_dry", "rock_a", "driftwood" }, V(56, 48), 52, 70, 4.2f, keep, 6).Strew(new[] { "kelp_dry", "driftwood", "coral_c", "rock_a" }, V(100, 156), 34, 34, 4.5f, keep, 5.5f).Strew(new[] { "coral_c", "driftwood", "rock_a", "kelp_dry" }, V(126, 108), 46, 30, 6, keep, 6);
            b.Marks("decal_salt_ring", V(132, 118), 28, 16).Marks("decal_salt_ring", V(56, 50), 36, 10).Ruts(Curve(2, V(119, 101), V(129, 96.5f), V(140, 101), V(146, 112), V(140, 124), V(127, 127), V(117.5f, 119)), miss: 0.3f).Marks("decal_scorch", V(74, 116), 5, 4).Marks("decal_scorch", V(84, 135), 4, 3).Prop("decal_oil", 88.6f, 160.4f, 20);

            b.Point("start", 5, 18).Point("start1", 78, 31).Point("start2", 92, 79).Point("start3", 92, 147).Point("start4", 91.5f, 159).Point("start5", 92.5f, 163.5f).Point("pull", 100.4f, 66).Point("short", 84.6f, 90.4f).Point("long", 99.8f, 90.4f).Point("gun", 73.8f, 129.2f).Zone("gate", 104, 181, 5);
        }
        static readonly float[] Arches = { 50.5f, 55.1f, 59.7f, 64.3f, 68.9f, 73.5f, 78.1f };
        static readonly Vector2[] Posts = { V(87.4f, 160), V(96.6f, 162.4f), V(90.6f, 169.4f), V(100.6f, 167), V(98, 175.4f), V(108.2f, 173.4f), V(99.2f, 180.4f), V(108.8f, 180.4f) };
        public override float StartHeading(int stage) => stage == 0 ? 0 : stage == 1 ? 20 : 90;
    }
}
