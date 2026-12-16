using UnityEngine;
using static Ebbfall.Relief;
using static Ebbfall.Lay;

namespace Ebbfall
{
    /// <summary>
    /// Sexton Ridge, 120 x 178, climbing from south to north. Low basin (y 0-52, about -1.2), the Comb (cliffs, cut by the wadi and the Stair),
    /// the middle (58-104, about 0.4), the Shelf (110-136, about 1.9), the Throat (a gorge at 143 with one bridge) and the ridge (150+, up to 5).
    /// The sea starts at -2.3 and ends at 3.1.
    /// </summary>
    public partial class M09HighGround
    {
        static readonly Vector2[] ShoreRoad = Line(V(112, 30), V(96, 25), V(78, 21), V(60, 23), V(46, 29), V(36, 33));
        static readonly Vector2[] Wadi = Line(V(34, 35), V(27, 43), V(25, 53), V(31, 62), V(41, 68), V(50, 74), V(57, 83));
        static readonly Vector2[] Stair = Line(V(96, 25), V(102, 36), V(98, 47), V(90, 57), V(86, 68), V(88, 78));
        static readonly Vector2[] Dyke = Line(V(57, 83), V(66, 86), V(76, 84), V(86, 81));                       // Wadi head to Thole, across the dry lake
        static readonly Vector2[] Pilgrim = Line(V(88, 84), V(95, 92), V(96, 102), V(90, 111), V(80, 117), V(70, 119));   // Thole up to the Shelf
        static readonly Vector2[] QuayWay = Line(V(57, 83), V(48, 92), V(36, 97), V(29, 106), V(30, 115), V(34, 121));    // the old way up, west
        static readonly Vector2[] ShelfRoad = Line(V(34, 121), V(46, 124), V(58, 121), V(70, 119), V(82, 122), V(90, 126));
        static readonly Vector2[] BridgeRoad = { V(62, 121), V(62, 129), V(62, 136), V(62, 143), V(62, 150) };
        static readonly Vector2[] RidgeRoad = Line(V(62, 150), V(66, 154), V(78, 156), V(92, 157), V(100, 161), V(96, 167), V(84, 168), V(70, 167), V(58, 168));
        static readonly Vector2[] Comb = { V(-4, 55), V(14, 51), V(32, 55), V(50, 57), V(70, 51), V(88, 54), V(104, 52), V(124, 56) };
        static readonly Vector2[] Brow = { V(-4, 106), V(18, 104), V(40, 109), V(60, 106), V(78, 104), V(98, 108), V(124, 104) };
        static readonly Vector2[] Throat = { V(-4, 141), V(24, 146), V(44, 142), V(62, 143), V(84, 145), V(104, 141), V(124, 144) };
        static readonly Vector2[] Crest = { V(-4, 161), V(20, 163), V(44, 162), V(64, 161), V(86, 162.5f), V(108, 165), V(124, 162) };

        static float Lerps(float x, params float[] k) { for (int i = 2; i < k.Length; i += 2) if (x <= k[i]) return Mathf.Lerp(k[i - 1], k[i + 1], Mathf.InverseLerp(k[i - 2], k[i], x)); return k[k.Length - 1]; }

        public override void BuildMap(MapBuilder b)
        {
            b.Size(120, 184, 49).Base(Surface.Silt);
            b.EachVertex((p, h) => Lerps(p.y + Mathf.Sin(p.x * 0.07f) * 2, 0, -3.1f, 10, -2.2f, 18, -1.55f, 28, -1.25f, 50, -1.1f, 60, 0.25f, 100, 0.55f, 112, 1.75f, 136, 2.0f, 150, 2.9f, 162, 4.6f, 184, 5.2f)).Dunes(0.34f, 12);
            // The seabed of the low basin and the middle: salt pans, cracked mud, old channels.
            b.Patches(Surface.Salt, 13, 0.36f).Patches(Surface.Cracked, 9, 0.32f, 3).EachCell((p, s) => p.y > 150 ? Surface.Rock : p.y > 108 && s == Surface.Salt ? Surface.Silt : s);
            b.Ellipse(V(70, 93), 15, 8, -0.75f, 6).Ellipse(V(47, 78), 7, 4.5f, -0.35f, 5).Ellipse(V(104, 70), 11, 8, -0.4f, 7).Ellipse(V(14, 84), 10, 8, -0.55f, 7).Ellipse(V(72, 36), 14, 6, -1.75f, 7).Ellipse(V(16, 20), 11, 7, -1.95f, 6);
            b.Ellipse(V(34, 30), 12, 9, -1.15f, 5).Ellipse(V(91, 80), 11, 8, 0.82f, 4).Ellipse(V(42, 99), 6, 4.6f, 0.98f, 3).Ellipse(V(32, 124), 12, 8, 1.95f, 5).Ellipse(V(93, 126), 11, 8, 2.2f, 5);
            b.Paint(V(34, 30), 10, Surface.Cracked).Paint(V(91, 80), 9, Surface.Cracked).Paint(V(70, 93), 11, Surface.Salt).Paint(V(93, 126), 8, Surface.Cracked).Paint(V(32, 124), 8, Surface.Cracked);

            b.Scarp(Comb, 7, 2.3f).Scarp(Brow, 7, 3.5f).Scarp(new[] { V(6, 18), V(9, 36), V(5, 52) }, 7, 2.0f).Scarp(new[] { V(116, 8), V(113, 18) }, 8, 1.6f).Scarp(new[] { V(116, 40), V(114, 52) }, 8, 2.6f)
             .Scarp(new[] { V(2, 60), V(5, 78), V(1, 100) }, 6, 3).Scarp(new[] { V(119, 58), V(115, 78), V(118, 100) }, 6, 3).Scarp(new[] { V(2, 108), V(5, 126), V(0, 140) }, 7, 4.2f).Scarp(new[] { V(118, 108), V(114, 128), V(119, 140) }, 7, 4.2f)
             .Scarp(new[] { V(52, 40), V(60, 43) }, 4, 1.1f).Scarp(new[] { V(70, 68), V(77, 71) }, 4, 2.1f).Scarp(new[] { V(20, 92), V(23, 84) }, 3.5f, 2.2f);
            b.Scarp(Crest, 9, 5.6f, 1.2f);
            b.Band(Throat, 8, -1.6f, 2.0f).EachCell((p, s) => MapBuilder.DistanceToLine(Throat, p, out _) < 7 ? Surface.Rock : s);

            b.Ellipse(V(107, 86), 6, 5, 0.95f, 3).Paint(V(107, 86), 5, Surface.Cracked).Grade(new[] { V(92, 82), V(99, 82), V(106, 85) }, new[] { 0.82f, 0.62f, 0.9f }, 5, null, 3).Ellipse(V(63, 118.5f), 15, 4, 2.28f, 3);
            b.Grade(ShoreRoad, new[] { -0.7f, -0.95f, -1.15f, -1.2f, -1.15f }, 5, Surface.Road);
            b.Grade(Wadi, new[] { -1.15f, -0.95f, -0.62f, -0.25f, 0.15f, 0.62f }, 11.5f, null, 1.5f).Grade(Wadi, new[] { -1.2f, -1.0f, -0.66f, -0.28f, 0.12f, 0.62f }, 4.2f, Surface.Road, 2);
            b.Grade(Stair, new[] { -0.95f, -0.8f, 0.7f, 1.2f, 0.6f, 0.75f }, 5, Surface.Rock);
            b.Grade(Dyke, new[] { 0.62f, 0.66f, 0.66f, 0.8f }, 5, Surface.Road, 3);
            b.Grade(Pilgrim, new[] { 0.8f, 0.9f, 1.5f, 2.1f, 2.05f }, 5.2f, Surface.Road).Grade(QuayWay, new[] { 0.62f, 0.55f, 0.7f, 1.35f, 1.9f, 1.95f }, 5.2f, Surface.Road);
            b.Grade(ShelfRoad, new[] { 1.95f, 2.1f, 2.2f, 2.15f, 2.2f }, 5, Surface.Road);
            b.Grade(BridgeRoad, new[] { 2.1f, 2.6f, 2.95f, 2.95f, 3.05f }, 7.5f, Surface.Deck, 1.1f).Grade(BridgeRoad[..3], new[] { 2.1f, 2.6f, 2.95f }, 6, Surface.Road, 3);
            b.Grade(RidgeRoad, new[] { 3.05f, 3.2f, 3.6f, 4.2f, 4.8f, 5.2f, 5.3f }, 6, Surface.Road, 2).Ellipse(V(52, 169), 11, 5.5f, 5.35f, 3).Paint(V(52, 169), 9, Surface.Cracked);
            b.EachVertex((p, h) => { float d = Mathf.Min(p.x, 120 - p.x) + (Mathf.PerlinNoise(p.y * 0.13f, 3.3f) - 0.5f) * 5; return p.y > 22 && d < 4.5f ? Mathf.Max(h, Mathf.Lerp(h + 2.6f, h, Mathf.Clamp01((d - 2.6f) / 1.6f))) : h; });
            b.Water(LevelAt[0]);

            Points(b); Dress(b);
        }

        void Points(MapBuilder b)
        {
            b.Point("start0", 106, 27.5f).Point("start1", 55, 80).Point("start2", 71, 117.5f).Point("start3", 43, 122.5f).Point("start4", 60, 127).Point("start", 106, 27.5f);
            b.Point("park0", 57.5f, 117.5f).Point("park1", 70.5f, 117).Point("park2", 53.5f, 119).Point("park3", 74.5f, 118.5f).Point("school", 107, 84.5f).Point("stranded", 99.5f, 159.5f).Point("underkeel_yard", 35, 31).Point("thole_yard", 88, 80.5f).Point("quay_yard", 33, 121.5f).Point("lastlight_yard", 90, 125);
            b.Zone("underkeel", 35, 31, 5).Zone("wadi_top", 57, 83, 5).Zone("thole", 88, 80.5f, 5).Zone("quay", 33, 121.5f, 5).Zone("lastlight", 90, 125, 5).Zone("bridge", 62, 143, 4).Zone("ridge", 54, 168, 7).Zone("roof", 42, 99, 6).Zone("shelf", 70, 119, 5);
            b.Path("up", Join(Wadi, QuayWay)).Path("pilgrim", Pilgrim).Path("home", Join(new[] { V(66, 119.5f) }, BridgeRoad, RidgeRoad, new[] { V(53, 168.5f) })).Path("ridge_road", RidgeRoad);
        }

        void Dress(MapBuilder b)
        {
            // ---- the shore the squad arrives on
            b.Ruts(ShoreRoad).Posts(ShoreRoad, "fence_rope", 7.5f, 4.2f, null, false, 0.1f, 0.85f);
            b.Prop("wreck_trawler", 84, 12.5f).Prop("wreck_rowboat", 96, 17).Prop("net_rack", 91, 29.5f).Prop("driftwood", 72, 15).Prop("driftwood", 101, 20, 40).Prop("shell_giant", 63, 14).Prop("boat_small", 55, 18.5f, 0, "floater").Prop("radio_mast", 79, 27);
            b.Prop("wreck_barge", 66, 37, 0, "drift_barge").Prop("pier_piling", 56, 35).Prop("pier_piling", 59, 34.2f).Prop("pier_piling", 75.5f, 41).Prop("wreck_rowboat", 78, 36.5f, 0, "floater").Prop("bones_leviathan", 96, 41);
            // ---- Underkeel: built in the lee of a broken freighter
            b.Prop("wreck_freighter_mid", 27.5f, 21.5f, 0, "freighter").Prop("wreck_freighter_bow", 47.5f, 18.5f, 0, "drift_bow");
            b.Prop("shack_a", 24, 31, 0, "low_house", 0).Prop("shack_c", 28.5f, 38.3f, 0, "low_house", 1).Prop("shack_b", 43.5f, 35.5f, 0, "low_house", 2).Prop("shack_a", 19.5f, 37, 0, "low_house", 1).Prop("shack_c", 45, 27, 0, "low_house", 0).Prop("shack_b", 16, 28, 0, "low_house", 0);
            b.Prop("water_tower", 40, 39.8f).Prop("windmill", 14, 42).Prop("lamp_post", 30.5f, 34.2f, 0, "low_lamp").Prop("lamp_post", 39, 32.6f, 0, "low_lamp").Prop("lamp_post", 33.2f, 25.6f, 0, "low_lamp").Prop("lamp_post", 48.5f, 31.4f, 0, "low_lamp").Prop("net_rack", 37.5f, 26).Prop("crates", 29.5f, 27.6f).Prop("barrel", 22.5f, 34).Prop("barrel", 23.4f, 34.6f).Prop("flag_halyard", 35.5f, 36.9f).Prop("tyre_stack", 41.2f, 29.6f);
            // ---- the wadi
            b.Ruts(Wadi).Prop("rock_a", 20.8f, 44.5f).Prop("rock_a", 33.6f, 46).Prop("coral_b", 22, 59).Prop("wreck_rowboat", 36.8f, 57.4f).Prop("kelp_dry", 22.4f, 50).Prop("lamp_post", 30.3f, 65.6f, 0, "wadi_lamp").Prop("lamp_post", 45.2f, 66.4f, 0, "wadi_lamp").Prop("lamp_post", 21.2f, 54, 0, "wadi_lamp");
            // ---- the Stair, the way over the cliffs
            b.Prop("rock_spire", 108, 45).Prop("rock_b", 80.5f, 62).Prop("auth_crate", 95.5f, 61).Prop("sandbags", 91.5f, 64.2f).Prop("decal_paint_arrow", 101.6f, 34, 100).Prop("salt_pillar", 82, 47).Prop("salt_pillar", 86, 44.5f);
            // ---- the middle: dry lake, dyke, Thole
            b.Ruts(Dyke).Posts(Dyke, "pier_piling", 5.2f, 4.4f, null, true, 0.1f, 0.9f).Prop("wreck_tug", 69, 96, 0, "drift_tug").Prop("wreck_submersible", 78, 92.5f, 0, "floater").Prop("decal_salt_ring", 64, 94).Prop("decal_salt_ring", 73, 89.6f, 70).Prop("boat_small", 61, 91, 0, "floater").Prop("boat_small", 83, 90, 0, "floater");
            b.Prop("stilt_house_a", 97.5f, 87.5f, 0, "thole_house").Prop("stilt_house_c", 107, 89.5f, 0, "school").Prop("lamp_post", 103.4f, 87.6f, 0, "thole_lamp").Prop("flag_halyard", 110.8f, 87).Prop("stilt_house_c", 98, 75, 0, "thole_house").Prop("stilt_house_b", 86.5f, 89.4f, 0, "thole_house").Prop("shack_b", 84, 74.6f, 0, "thole_house", 1).Prop("lamp_post", 84.5f, 78, 0, "thole_lamp").Prop("lamp_post", 92.4f, 77.4f, 0, "thole_lamp").Prop("lamp_post", 83.2f, 84.4f, 0, "thole_lamp").Prop("crates", 91, 73.5f).Prop("net_rack", 94.5f, 70.6f).Prop("wreck_trawler", 106, 68, 0, "drift_trawler");
            b.Prop("windmill", 60.5f, 74).Prop("rock_c", 47, 84.5f).Prop("rock_arch", 18.5f, 76).Prop("salt_pillar", 12, 80).Prop("salt_pillar", 15, 87).Prop("wreck_crane", 70, 76.5f).Prop("bones_leviathan", 20, 66.5f);
            // ---- the Authority post in the middle of what is about to be a lake
            b.Prop("auth_office", 42, 101.5f, 0, "post").Prop("auth_floodlight", 47.2f, 98, 0, "post_lamp").Prop("auth_barrier", 37, 96.6f).Prop("auth_crate", 46.8f, 102.6f).Prop("auth_dish", 36, 103.4f).Prop("decal_cordon_mark", 41.5f, 96);
            // ---- up to the Shelf
            b.Ruts(Pilgrim).Ruts(QuayWay).Posts(Pilgrim, "lamp_post", 9, 4, "pilgrim_lamp").Posts(QuayWay, "lamp_post", 11, 4, "quay_lamp").Prop("rock_spire", 101, 97).Prop("rock_a", 88.5f, 97).Prop("rock_b", 24, 99.5f);
            // ---- Cinder Quay and Lastlight
            b.Prop("shack_c", 25, 127.5f, 0, "quay_house", 1).Prop("shack_a", 33.5f, 129.5f, 0, "quay_house", 2).Prop("shack_b", 42, 129, 0, "quay_house", 0).Prop("shack_a", 23.5f, 119, 0, "quay_house", 0).Prop("condenser", 38.5f, 126.4f).Prop("lamp_post", 29.5f, 124.6f, 0, "quay_house_lamp").Prop("lamp_post", 38, 118.4f, 0, "quay_house_lamp").Prop("market_awning", 41, 117.3f).Prop("barrel", 28, 130).Prop("flag_halyard", 36, 124.7f);
            b.Ruts(ShelfRoad).Posts(ShelfRoad, "lamp_post", 10, 3.7f, "shelf_lamp", false, 0.2f, 0.85f);
            b.Prop("shack_b", 99, 130.5f, 0, "last_house", 2).Prop("shack_c", 101, 122, 0, "last_house", 0).Prop("shack_a", 91, 133, 0, "last_house", 1).Prop("shack_c", 84, 130.5f, 0, "last_house", 2).Prop("water_tower", 104.5f, 128).Prop("lamp_post", 94, 129, 0, "last_lamp").Prop("lamp_post", 86.4f, 124.6f, 0, "last_lamp").Prop("crates", 96.5f, 126.6f).Prop("tyre_stack", 87, 128.8f).Prop("flag_halyard", 92.4f, 121);
            // ---- the bridge and its garrison
            b.Prop("auth_toll_booth", 57, 134.4f, 0, "gatehouse").Prop("auth_wall_post", 56.4f, 138, 0, "gate_post").Prop("auth_wall_post", 67.6f, 138, 0, "gate_post").Prop("auth_barrier", 60.4f, 138.2f, 0, "barrier").Prop("auth_barrier", 63.6f, 138.2f, 0, "barrier").Prop("sandbags", 55, 130).Prop("sandbags", 69.5f, 130.2f).Prop("auth_bunker", 74, 134, 0, "bunker").Prop("auth_floodlight", 54, 136.4f, 0, "gate_lamp").Prop("auth_floodlight", 70, 137.6f, 0, "gate_lamp").Prop("auth_crate", 49, 134.5f).Prop("auth_crate", 51.5f, 132.4f).Prop("auth_pylon", 47, 137.5f).Prop("auth_pylon", 80, 137).Prop("decal_cordon_mark", 62, 133).Prop("barrel", 71, 127.8f).Prop("barrel", 71.9f, 128.4f).Prop("barrel", 53, 127.6f);
            for (int i = 0; i < 3; i++) { b.Prop("pier_piling", 57.4f, 141 + i * 2.4f).Prop("pier_piling", 66.6f, 141 + i * 2.4f); }
            // ---- the ridge and its lanterns
            b.Ruts(RidgeRoad).Posts(RidgeRoad, "lamp_post", 6.5f, 3.9f, "ridge_lamp", false, 0.06f, 0.98f).Prop("stilt_house_c", 45, 173, 0).Prop("shack_a", 39.5f, 168.5f).Prop("shack_b", 61, 173.5f).Prop("market_awning", 53, 173.6f).Prop("flag_halyard", 51.5f, 165.8f).Prop("windmill", 34, 172.5f).Prop("water_tower", 69.5f, 173.5f).Prop("crates", 48.2f, 166).Prop("crates", 57, 172.6f);
            for (int i = 0; i < 9; i++) { float x = 12 + i * 12.4f; if (x > 44 && x < 62) continue; b.Prop("lamp_post", x, 163.8f + Mathf.Sin(i * 2.3f) * 1.2f, 0, "ridge_lamp"); }

            // ---- loose cover, thickest where the sea used to be
            string[] low = { "coral_a", "coral_b", "coral_c", "kelp_dry", "kelp_dry", "kelp_dry", "rock_a", "driftwood" }, mid = { "kelp_dry", "kelp_dry", "rock_a", "coral_a", "driftwood", "kelp_dry" }, high = { "rock_a", "rock_c", "kelp_dry", "driftwood" };
            b.Scatter(low, V(60, 26), 60, 70, 3.2f).Scatter(mid, V(60, 80), 56, 60, 3.4f).Scatter(high, V(60, 124), 54, 34, 3.8f).Scatter(new[] { "rock_a", "rock_b" }, V(60, 168), 56, 12, 6);
        }
    }
}
