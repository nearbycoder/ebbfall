using System.Collections.Generic;
using UnityEngine;
using static Ebbfall.Lay;

namespace Ebbfall
{
    /// <summary>
    /// The Scour Flats. A track from the south-west corner winds up through kelp and coral, under a rock arch and over a rise; beyond it the Ada Merrow
    /// lies across the whole horizon in three pieces. Behind her is a sheltered yard, east of her a salt pan, and from her bow an old channel runs down to home.
    /// </summary>
    public partial class M01SaltAndRust
    {
        static readonly Vector2[] Track = Curve(3, V(-4, 7.2f), V(4, 10), V(16, 16), V(30, 18), V(42, 27), V(42, 40), V(30, 49), V(29, 60), V(42, 66), V(58, 65), V(74, 68), V(87, 76));
        static readonly Vector2[] Front = Curve(3, V(87, 76), V(98, 77), V(112, 76), V(126, 76), V(138, 80), V(147, 85));
        static readonly Vector2[] Channel = Curve(3, V(126, 76), V(131, 66), V(127, 55), V(131, 44), V(142, 37), V(147, 27), V(152, 22));
        static readonly Vector2[] Back = Curve(3, V(87, 84), V(87, 100), V(98, 108), V(114, 108), V(130, 106), V(142, 98), V(147, 90));

        public override void BuildMap(MapBuilder b)
        {
            b.Size(192, 140, 41).Base(Surface.Silt).Dunes(0.5f, 17).Patches(Surface.Cracked, 13, 0.36f, 2).Patches(Surface.Salt, 15, 0.27f, 5);
            // High ground: the shoulder the track climbs round, the cliffs behind the wreck, the mesa in the middle of the map.
            b.Poly(new[] { V(49, 30), V(58, 20), V(62, 0), V(112, 0), V(110, 14), V(120, 26), V(115, 34), V(117, 50), V(109, 62), V(90, 60), V(74, 55), V(60, 55), V(51, 45) }, 2.9f, 1.7f, Surface.Rock);
            b.Poly(new[] { V(0, 66), V(16, 64), V(24, 72), V(40, 78), V(58, 80), V(66, 88), V(67, 100), V(74, 108), V(76, 122), V(88, 130), V(88, 140), V(0, 140) }, 3.2f, 1.7f, Surface.Rock);
            b.Poly(new[] { V(112, 140), V(116, 124), V(128, 119), V(150, 118), V(164, 110), V(170, 96), V(178, 88), V(192, 84), V(192, 140) }, 3.4f, 1.8f, Surface.Rock);
            b.Poly(new[] { V(148, 66), V(160, 60), V(176, 62), V(192, 56), V(192, 72), V(172, 74), V(158, 73) }, 2.4f, 1.6f, Surface.Rock);
            b.Ellipse(V(20, 36), 7.5f, 5.5f, 2.2f, 1.5f).Paint(V(20, 36), 7, Surface.Rock);
            // Hollows: the pan, a hidden pond on the mesa, the bed the freighter scraped for herself.
            b.Ellipse(V(150, 90), 15, 10, -0.75f, 7).Paint(V(150, 90), 14, Surface.Salt);
            b.Ellipse(V(86, 42), 11, 7.5f, 0.2f, 2.2f).Ellipse(V(87, 42), 6, 3.6f, -1.15f, 3.5f).Band(new[] { V(86, 42), V(101, 46), V(113, 45), V(126, 48) }, 4.5f, 0.15f, 2.2f).Paint(V(86, 42), 9, Surface.Cracked);
            b.Band(new[] { V(62, 84), V(88, 86), V(124, 85) }, 9, -0.55f, 5);
            // The old channel: a dry river bed with banks, home at the end of it.
            b.Band(Channel, 8.5f, -1.2f, 1.5f).Band(new[] { V(126.4f, 77), V(130, 67.5f) }, 9, -0.5f, 5).Band(new[] { V(118, 52.5f), V(131, 49.5f), V(146, 44) }, 6, -0.62f, 3.6f).EachCell((p, s) => MapBuilder.DistanceToLine(Channel, p, out _) < 4.6f ? Surface.Cracked : s);
            b.Ellipse(V(168, 24), 30, 17, -0.35f, 8).Paint(V(166, 22), 17, Surface.Salt);
            b.Ellipse(V(127.6f, 57.5f), 2.4f, 3.6f, -1.62f, 2).Ellipse(V(138, 41), 4, 2, -1.6f, 2).Ellipse(V(86.5f, 42), 5, 3, -2.1f, 3).Water(-1.3f).Highlands(6, 3.8f, 8).Band(new[] { V(-6, 6.4f), V(4, 10), V(11, 14) }, 4.5f, 0, 2.2f).EachCell((p, c) => p.x < 12 && MapBuilder.DistanceToLine(Track, p, out _) < 4.6f ? Surface.Silt : c);
            b.Road(Track, 3.1f, Surface.Road).Road(Front, 2.6f, Surface.Road);

            // ---- the Ada Merrow
            b.Prop("wreck_freighter_stern", 77.2f, 90).Prop("wreck_freighter_mid", 96.2f, 92).Prop("wreck_freighter_bow", 115.2f, 90.6f);
            b.Prop("decal_oil", 80.4f, 86.2f, 30).Marks("decal_scorch", V(104, 85), 7, 2).Marks("decal_salt_ring", V(96, 80), 16, 4);
            // First gap: choked with her own cargo, and a row of her own fuel drums leading up to it.
            foreach (var p in new[] { (84.2f, 86.4f, "crates"), (87.4f, 86.2f, "net_rack"), (90.0f, 86.9f, "crates"), (85.6f, 88.2f, "wreck_rowboat"), (88.8f, 88.4f, "tyre_stack") }) b.Prop(p.Item3, p.Item1, p.Item2, p.Item1 * 13, "plug");
            foreach (var p in Drums) b.Prop("barrel", p.x, p.y, 0, "drum");
            // Second gap: sealed by people who file things.
            b.Prop("auth_barrier", 104.3f, 88.9f, 0, "seal").Prop("auth_barrier", 107.3f, 88.9f, 0, "seal").Prop("auth_barrier", 84.9f, 90.2f, 0, "seal1").Prop("auth_barrier", 87.9f, 90.2f, 0, "seal1");
            b.Prop("condenser", 86.4f, 94.0f, 0, "cond1").Prop("condenser", 105.5f, 92.8f, 0, "cond2").Prop("condenser", 151.5f, 91.5f, 0, "cond3");
            b.Prop("decal_cordon_mark", 107.5f, 81.5f, 0).Prop("rock_a", 105.6f, 98.5f, 10).Prop("rock_a", 126.8f, 92.5f, 30).Prop("rock_b", 130, 95.4f, 70).Prop("rock_c", 133.5f, 98.6f, 20).Prop("rock_a", 66.8f, 88.6f, 12);

            // ---- the track, screen by screen
            b.Ruts(Track, 4).Ruts(Front, 4, miss: 0.35f);
            b.Prop("wreck_rowboat", 25, 11.5f, 10).Prop("shell_giant", 12, 22.5f, 0).Prop("driftwood", 20.5f, 22, 20).Prop("pier_piling", 33.5f, 11.5f, 5).Prop("pier_piling", 37.3f, 13.2f, 50).Prop("pier_piling", 41.1f, 14.9f, 90).Prop("pier_piling", 44.9f, 16.6f, 130);
            b.Prop("boat_small", 48.5f, 22, 30).Prop("rock_arch", 42.2f, 36.5f, 0).Prop("rock_spire", 35.4f, 33.5f, 0).Prop("rock_a", 49, 38.5f, 50);
            b.Prop("wreck_trawler", 18, 50.5f, 0).Prop("net_rack", 22, 57.5f, 0).Prop("coral_b", 33, 55.5f, 10).Prop("coral_a", 38.5f, 57, 80).Prop("shell_giant", 39.8f, 60.2f, 30);
            b.Prop("wreck_crane", 63, 73.5f, 0).Prop("wreck_tug", 133, 88.5f, 0).Prop("wreck_submersible", 91.5f, 45.8f, 0);
            foreach (var p in Junk) b.Prop("barrel", p.x, p.y, 0, "junk"); b.Prop("crates", 33.6f, 46.4f, 5, "junkpile").Prop("driftwood", 31.5f, 50.6f, 3, "junkpile").Prop("crates", 29.2f, 51.4f, 90, "junkpile").Prop("tyre_stack", 26.6f, 50.2f, 12, "junkpile");
            // ---- the yard behind her
            b.Prop("auth_office", 101.5f, 112.2f, 0).Prop("auth_tank", 107.4f, 112.4f, 0).Prop("auth_crate", 94.6f, 110.8f, 3).Prop("auth_crate", 96, 108.9f, 41).Prop("auth_crate", 109.6f, 105.6f, 12).Prop("auth_floodlight", 93.2f, 106.8f, 0).Prop("auth_floodlight", 111.5f, 101.2f, 0).Prop("sandbags", 93.4f, 102.4f, 3).Prop("sandbags", 112.6f, 107.8f, 8).Prop("decal_cordon_mark", 101.5f, 106.6f, 0).Prop("barrel", 104.2f, 103.4f, 0, "campfuel").Prop("barrel", 105.7f, 102.6f, 0, "campfuel").Prop("barrel", 105.2f, 104.6f, 0, "campfuel").Prop("barrel", 106.8f, 103.9f, 0, "campfuel").Prop("tyre_stack", 100.5f, 101.6f, 2).Prop("driftwood", 86, 110, 8).Prop("radio_mast", 81.5f, 113.5f, 0).Ruts(Back, 8, miss: 0.4f);
            // ---- the pan
            foreach (var p in new[] { V(141, 99), V(160, 97), V(163, 86), V(158, 80), V(139, 85.5f), V(153.5f, 98.5f), V(166, 92) }) b.Prop("salt_pillar", p.x, p.y, p.x * 7); b.Marks("decal_salt_ring", V(150, 89), 9, 5).Marks("decal_tracks", V(147, 88), 8, 3);
            // ---- down the channel
            b.Ruts(Channel, 6, miss: 0.2f).Prop("wreck_barge", 143.5f, 49.5f, 0).Prop("rock_spire", 119, 60.5f, 10).Prop("boat_small", 121.5f, 50, 70).Prop("pier_piling", 136.5f, 59, 3).Prop("pier_piling", 138.4f, 62.6f, 30).Prop("pier_piling", 140.2f, 66.4f, 80).Prop("rock_b", 152.5f, 41, 4);
            foreach (var x in new[] { 126.4f, 129.4f, 132.4f, 135.4f }) b.Prop("auth_barrier", x, 47.4f + (x - 126) * 0.05f, 0, "ford"); b.Prop("barrel", 127.9f, 48.8f, 0, "fordfuel").Prop("barrel", 131, 49, 0, "fordfuel").Prop("barrel", 134, 49.1f, 0, "fordfuel"); b.Prop("auth_crate", 137.6f, 45.2f, 2, "ford").Prop("auth_floodlight", 124.2f, 46.6f, 0, "fordlamp").Prop("decal_cordon_mark", 130.6f, 50.6f, 0);
            // ---- home
            b.Prop("ferry_constancy", 172, 23.5f, 0).Prop("flag_halyard", 150.6f, 29.8f, 0).Prop("lamp_post", 148.3f, 31.6f, 0).Prop("lamp_post", 146.5f, 19, 0).Prop("lamp_post", 155.5f, 34.8f, 0).Prop("shack_b", 141, 18.5f, 0).Prop("shack_a", 160.5f, 39, 0).Prop("water_tower", 170, 40.5f, 0).Prop("windmill", 135, 27.5f, 0).Prop("net_rack", 152, 37, 2).Prop("tyre_stack", 153, 13.2f, 4).Prop("crates", 149.6f, 12.8f, 4).Prop("shack_c", 180, 41, 0).Prop("market_awning", 164.8f, 35.5f, 0).RowH("fence_rope", 128, 136, 20).RowH("fence_rope", 172, 184, 37);

            var keep = new[] { Track, Front, Channel, Back, new[] { V(14, 21.5f), V(31, 21.5f) }, new[] { V(88, 82), V(94, 82) }, new[] { V(107, 81.5f), V(114, 81.5f) }, new[] { V(147, 86), V(154, 86) } }; var wild = new[] { "kelp_dry", "kelp_dry", "kelp_dry", "coral_c", "driftwood" }; var stone = new[] { "rock_a", "rock_c", "coral_b", "coral_a", "shell_giant" };
            b.Strew(new[] { "kelp_dry" }, V(24, 22), 22, 34, 1.5f, keep, 2.6f).Strew(wild, V(44, 48), 30, 46, 2, keep, 3).Strew(stone, V(40, 40), 34, 16, 6, keep, 5).Strew(wild, V(96, 74), 30, 26, 3, keep, 3).Strew(stone, V(140, 60), 46, 20, 7, keep, 6).Strew(wild, V(140, 46), 50, 60, 2.4f, keep, 3.4f).Strew(new[] { "kelp_dry", "driftwood", "coral_c" }, V(100, 112), 24, 22, 3, keep, 3).Strew(new[] { "kelp_dry", "coral_c", "coral_b" }, V(86, 42), 12, 12, 2.2f, keep, 2);
            b.Marks("decal_salt_ring", V(40, 30), 30, 10).Marks("decal_crater", V(120, 70), 30, 4).Ruts(Lay.Curve(2, V(143, 33), V(150, 36), V(158, 33), V(163, 26.5f), V(160, 19.5f)), miss: 0.2f).Prop("decal_oil", 151.4f, 14.6f, 70);

            b.Point("start", 12, 14.5f).Point("start1", 78, 73).Point("start2", 90.5f, 80).Point("start3", 95, 100).Point("start4", 113, 78.5f).Point("start5", 132, 73)
             .Zone("arch", 42, 37, 5).Zone("crest", 62, 66, 8).Zone("ship", 87, 79, 6).Zone("pan", 150, 90, 15).Zone("mouth", 129, 61, 5).Zone("bend", 133, 43, 8).Zone("home", 150.5f, 24, 6)
             .Point("ring1", 91.2f, 82.4f).Point("ring2", 110.6f, 81.6f).Point("ring3", 151, 86).Path("channel", Channel).Path("front", Front).Path("track", Track);
        }
        static readonly Vector2[] Junk = { V(36.4f, 45.6f), V(34.6f, 48.4f), V(31.2f, 48.2f), V(28.6f, 49) };
        static readonly Vector2[] Drums = { V(72.4f, 71.2f), V(75.4f, 72.8f), V(77.2f, 75.6f), V(80.2f, 77.1f), V(82.0f, 79.9f), V(84.9f, 81.2f), V(86.3f, 84.1f) };
        /// <summary>Where the hauler drives: up the track to the first gap, along the hull to the second, on to the junction, out to the pan, and home.</summary>
        static readonly Vector2[] ToFirst = Curve(3, V(42, 66), V(58, 65), V(72, 67), V(81, 73), V(85.6f, 80.4f)), ToSecond = Curve(3, V(85.6f, 80.4f), V(90, 77.6f), V(98, 77.4f), V(104.8f, 81.2f)), ToFork = Curve(3, V(104.8f, 81.2f), V(111, 77), V(120, 75.6f), V(127, 74.5f)), ToPan = Curve(3, V(127, 74.5f), V(136, 79), V(143, 83), V(147, 85.4f)), Home = Curve(3, V(127, 74.5f), V(131, 66), V(127, 55), V(131, 44), V(142, 37), V(147, 27), V(153, 22.6f)), PanHome = Curve(3, V(147, 85.4f), V(141, 81.6f), V(134, 75), V(131, 66), V(127, 55), V(131, 44), V(142, 37), V(147, 27), V(153, 22.6f));
        public override float StartHeading(int stage) => stage switch { 0 => 20, 1 => 50, 2 => 90, 3 => 290, 4 => 10, _ => 250 };
    }
}
