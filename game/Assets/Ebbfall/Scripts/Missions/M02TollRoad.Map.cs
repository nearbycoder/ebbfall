using System.Collections.Generic;
using UnityEngine;
using static Ebbfall.Lay;

namespace Ebbfall
{
    /// <summary>
    /// The Meridin Causeway. A road on a bank, a man's height above a salt works that nobody works any more: white pans, brine gone the colour of old roses.
    /// It climbs the map in two steps, with a toll station on each riser and a walled yard at the top. Every corner can be cut through the pans.
    /// </summary>
    public partial class M02TollRoad
    {
        const float Deck = 1.6f;
        static readonly Vector2[] Way = Curve(2.5f, V(-6, 22), V(20, 22), V(52, 22), V(61, 24.5f), V(64, 33), V(64, 50), V(67, 56), V(75, 58), V(94, 58), V(112, 58), V(121, 60.5f), V(124, 69), V(124, 86), V(127, 92), V(135, 94), V(152, 94));
        static readonly Vector2[] East = { V(186, 94), V(206, 94) };

        public override void BuildMap(MapBuilder b)
        {
            b.Size(200, 124, 77).Base(Surface.Silt).Dunes(0.16f, 15).Patches(Surface.Cracked, 12, 0.42f, 3).Patches(Surface.Salt, 13, 0.36f, 6);
            // The salt works: banks in a grid, some pans still wet, most of them crust.
            foreach (var p in Pans) { b.Slab(p.x - 1.4f, p.y - 1.4f, p.z + 1.4f, p.w + 1.4f, 0.26f, 1.2f, Surface.Silt); } foreach (var p in Pans) { bool wet = ((int)(p.x * 3 + p.y) % 5) < 2; b.Slab(p.x, p.y, p.z, p.w, wet ? -0.52f : -0.1f, 1.3f, wet ? Surface.Cracked : Surface.Salt); } b.Water(-0.26f);
            b.Highlands(4, 3.2f, 7);
            // The bank, the yard on its slab, the road east.
            b.Band(Way, 9, Deck, 1.25f).Slab(150, 78, 188, 110, Deck, 1.25f, Surface.Deck).Band(East, 9, Deck, 1.25f).Road(Way, 7.8f, Surface.Deck, false, Deck).Road(East, 7.8f, Surface.Deck, false, Deck);
            // Ways down and up again.
            foreach (var r in Ramps) b.Ramp(r[0], r[1], 5.6f, r[2].x, r[2].y, 1.6f, Surface.Silt);

            // ---- Station One
            b.Prop("auth_toll_booth", 62, 39, 0, "gate1", 0).Prop("auth_barrier", 67.2f, 39.3f, 0, "gate1").Prop("sandbags", 67.1f, 41.6f, 9).Prop("auth_crate", 61.2f, 46.6f, 2).Prop("auth_floodlight", 68.3f, 45.2f, 0);
            // ---- Station Two: his
            b.Prop("auth_toll_booth", 122, 74, 0, "booth2", 0).Prop("auth_barrier", 127.2f, 74.3f, 0, "gate2").Prop("sandbags", 127.4f, 77.4f, 9).Prop("auth_office", 113.6f, 72, 0).Prop("auth_crate", 121.2f, 81.8f, 5).Prop("auth_floodlight", 128.2f, 80.6f, 0).Prop("lamp_post", 119, 67.6f, 0, "hislamp");
            b.Ellipse(V(97, 88), 8, 6.5f, 0.9f, 5).Paint(V(97, 88), 7, Surface.Cracked).Prop("radio_mast", 97, 88.5f, 0, "mast").Prop("auth_crate", 100.6f, 86.4f, 1).Prop("auth_crate", 92.8f, 90.6f, 7).Prop("sandbags", 96.4f, 84.6f, 2);
            // ---- Station Three: the yard
            b.RowH("auth_wall_h", 150, 166, 79).RowH("auth_wall_h", 171, 179, 79).RowH("auth_wall_h", 185, 189, 79).RowH("auth_wall_h", 150, 190, 110.4f).RowV("auth_wall_v", 150.2f, 79.5f, 87.5f).RowV("auth_wall_v", 150.2f, 100.5f, 108.5f).RowV("auth_wall_v", 188.4f, 79.5f, 87.5f).RowV("auth_wall_v", 188.4f, 100.5f, 108.5f);
            foreach (var p in new[] { V(150.2f, 88.6f), V(150.2f, 99.6f), V(188.4f, 88.6f), V(188.4f, 99.6f) }) b.Prop("auth_wall_post", p.x, p.y, 0);
            foreach (var y in new[] { 91.2f, 93.2f, 95.2f, 97.2f }) b.Prop("auth_crate", 150.4f + (y * 7 % 1) * 0.6f, y, y, "gate3"); b.Prop("auth_barrier", 180.5f, 79, 0, "weak").Prop("auth_barrier", 183.5f, 79, 0, "weak").Marks("decal_scorch", V(181, 77.6f), 1.6f, 2);
            b.Prop("auth_office", 160, 104.8f, 0).Prop("auth_tank", 171.5f, 105.6f, 0).Prop("auth_tank", 178, 105.6f, 0).Prop("auth_crate", 165.6f, 103.4f, 3).Prop("auth_crate", 184.6f, 104.4f, 9).Prop("auth_crate", 154.4f, 82.6f, 3).Prop("auth_crate", 157, 83.4f, 6).Prop("auth_floodlight", 166, 99.6f, 0).Prop("auth_floodlight", 174.5f, 82.2f, 0).Prop("decal_cordon_mark", 163, 94, 0).Prop("decal_cordon_mark", 112, 58, 0).Prop("auth_dish", 185, 84.5f, 0);
            foreach (var p in Barrels) b.Prop("barrel", p.x, p.y, 0, "barrels");

            // ---- pipes and pylons, marching
            b.RowH("auth_pipe_h", 2, 74, 14.6f).RowH("auth_pipe_h", 80, 166, 14.6f).RowV("auth_pipe_v", 167, 15, 67).RowV("auth_pipe_v", 167, 71, 83).Prop("decal_oil", 167.4f, 68.6f, 0); b.Prop("auth_tank", 171.4f, 17.5f, 0).Prop("wreck_barge", 77, 20, 0);      // a length of the pipe is missing: without the gap the south wall is the whole map away
            foreach (var p in new[] { V(12.5f, 34), V(30.5f, 34), V(48, 34.5f), V(51, 50.5f), V(57, 66), V(75, 67.5f), V(92, 67.5f), V(109, 82), V(112, 97.5f), V(128, 103), V(144, 103) }) b.Prop("auth_pylon", p.x, p.y, p.x);
            foreach (var p in new[] { (6f, 26.2f), (45, 26.2f), (82, 62.2f), (104, 62.2f) }) b.Prop("auth_floodlight", p.Item1, p.Item2, 0);
            for (float d = 8; d < Convoy.Length(Way) - 6; d += 13) { var p = Convoy.PointAt(Way, d, out float h); b.Prop("decal_paint_arrow", p.x, p.y, h); } b.Ruts(Way, 4, miss: 0.5f);

            // ---- what the sea and the salt trade left
            b.Prop("wreck_trawler", 27, 47, 0).Prop("windmill", 10.5f, 42, 0).Prop("shack_b", 17, 55.5f, 0).Prop("net_rack", 22.5f, 56.5f, 4).Prop("wreck_rowboat", 44, 8.6f, 20).Prop("boat_small", 98, 8.4f, 40).Prop("windmill", 88, 44.5f, 0).Prop("shack_c", 93.5f, 41, 0).Prop("water_tower", 101.5f, 46.5f, 0).Prop("wreck_tug", 151, 47, 0).Prop("wreck_submersible", 187, 34, 0).Prop("shack_a", 76, 96, 0).Prop("windmill", 70, 102, 0).Prop("boat_small", 64, 88, 15).Prop("wreck_trawler", 137, 66.5f, 0).Prop("shack_b", 33, 101, 0).Prop("wreck_crane", 40, 84, 0);
            var keep = new[] { Way, East, new[] { V(168, 14), V(168.5f, 84) }, new[] { V(182, 60), V(182, 84) }, new[] { V(2, 14.6f), V(166, 14.6f) }, new[] { V(16, 29.5f), V(41, 29.5f) }, Ramps[0], Ramps[1], Ramps[2], Ramps[3], Ramps[4], Ramps[5], Ramps[6] }; var keepShort = new Vector2[keep.Length][]; for (int i = 0; i < keep.Length; i++) keepShort[i] = keep[i].Length == 3 ? new[] { keep[i][0], keep[i][1] } : keep[i];
            b.Strew(new[] { "salt_pillar" }, V(100, 60), 100, 44, 6, keepShort, 6.5f).Strew(new[] { "kelp_dry", "driftwood", "coral_c", "kelp_dry" }, V(100, 60), 100, 90, 3, keepShort, 6).Strew(new[] { "rock_c", "coral_a", "coral_b", "crates", "tyre_stack" }, V(100, 60), 100, 30, 7, keepShort, 7);
            b.Marks("decal_salt_ring", V(100, 55), 80, 22).Marks("decal_oil", V(168, 94), 12, 2).Marks("decal_scorch", V(64, 33), 6, 3).Ruts(Curve(2, V(98, 62), V(97, 72), V(97.5f, 82), V(105, 90.5f), V(117, 93.4f)), miss: 0.15f);

            b.Point("start", 9, 22).Point("start1", 72, 57.5f).Point("start2", 123.5f, 85).Point("start3", 136, 92).Point("start4", 160, 94)
             .Zone("gate1", 64, 48, 6).Zone("gate2", 124, 84, 6).Zone("yard", 168, 94, 17).Point("gun1", 64, 44.4f).Point("gun2", 124, 79.6f).Point("gun3a", 157, 87.4f).Point("gun3b", 157, 100).Point("clamps", 170, 91.5f).Path("way", Way);
        }
        static readonly Vector4[] Pans = MakePans();
        static Vector4[] MakePans()
        {
            var l = new List<Vector4>(); void Grid(float x0, float y0, int nx, int ny, float w, float h) { for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) { float x = x0 + i * (w + 3), y = y0 + j * (h + 3); l.Add(new Vector4(x, y, x + w, y + h)); } }
            Grid(8, 60, 3, 3, 12, 9); Grid(76, 22, 4, 2, 11, 8); Grid(134, 22, 2, 3, 13, 9); Grid(172, 44, 1, 2, 14, 10); Grid(62, 70, 2, 1, 12, 9); Grid(134, 58, 2, 1, 13, 9); return l.ToArray();
        }
        /// <summary>Top, bottom, then the heights there.</summary>
        static readonly Vector2[][] Ramps = { new[] { V(38, 24.5f), V(38, 33), V(Deck, 0) }, new[] { V(64.5f, 54), V(55, 57.5f), V(Deck, 0) }, new[] { V(98, 60), V(98, 69), V(Deck, 0) }, new[] { V(125, 91), V(115, 93.5f), V(Deck, 0) }, new[] { V(140, 92), V(140, 82.5f), V(Deck, 0) }, new[] { V(169.4f, 81), V(169.4f, 70), V(Deck, 0) }, new[] { V(182, 81), V(182, 70), V(Deck, 0) } };
        static readonly Vector2[] Barrels = { V(153.8f, 104.2f), V(154.8f, 103.8f), V(153.6f, 85.4f) };
        public override float StartHeading(int stage) => stage == 0 || stage == 1 ? 0 : stage == 2 ? 80 : 0;
    }
}
