using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Sill Works, at the foot of the Gates. A walled switchyard in the middle; a horseshoe of dry lock canal round three sides of it; the drone
    /// field to the west, the freight park to the east, the lock and its substation to the north under the wall. The roads cross the canal on
    /// causeways and the slipways go down into it, so there are two ways to everywhere, and the one below ground is not there for ever.
    /// </summary>
    public partial class M08LoadBearing
    {
        internal const int W = 150, H = 151; internal const float Bed = -3, Dry = -3.04f, Flood = -0.85f, WallY = 142.8f;
        static Vector2 V(float x, float y) => new Vector2(x, y); static Vector2 Mir(Vector2 p) => new Vector2(W - p.x, p.y);
        static Vector2[] Mirror(Vector2[] l) { var r = new Vector2[l.Length]; for (int i = 0; i < l.Length; i++) r[i] = Mir(l[i]); return r; }
        internal static readonly Vector2 EastSub = V(122, 80), WestSub = V(27, 79), NorthSub = V(49, 127), House = V(75, 83), LockGate = V(75, 138);
        // ---- the canal
        static readonly Vector2[] Stem = { V(75, 141), V(75, 122), V(75, 106) }, WestArm = Carve.Curve(2, V(75, 106), V(62, 104.5f), V(51, 98), V(47.5f, 85), V(48, 68), V(52, 53), V(56, 44)), EastArm = Mirror(WestArm);
        // ---- the roads
        static readonly Vector2[] South = Carve.Curve(2, V(75, -3), V(75, 12), V(74, 24), V(75, 42), V(75, 66)), WestRoad = Carve.Curve(2, V(74, 23), V(58, 20), V(38, 25), V(24, 38), V(19, 54), V(19, 78), V(19, 100), V(24, 113), V(38, 119), V(56, 119.5f), V(75, 120)), EastRoad = Carve.Curve(2, V(74, 23), V(92, 20), V(112, 25), V(126, 38), V(131, 54), V(131, 78), V(131, 100), V(126, 113), V(112, 119), V(94, 119.5f), V(75, 120));
        static readonly Vector2[] WestGate = Carve.Curve(2, V(19, 91), V(30, 90), V(39, 84), V(47.5f, 81.5f), V(60, 81.5f)), EastGate = Carve.Curve(2, V(131, 91), V(120, 90), V(111, 84), V(102.5f, 81.5f), V(90, 81.5f));
        /// <summary>The helicopter pads of the drone field.</summary>
        internal static readonly Vector2[] Pads = { V(11.5f, 66), V(31, 64), V(11.5f, 95), V(32, 99) };
        internal static readonly Vector2[] Pylons = { V(39, 93), V(62, 92), V(111, 93), V(88, 92), V(57.5f, 112.5f), V(67, 95), V(9, 110), V(33, 109.5f), V(92.5f, 112.5f), V(117, 109.5f), V(141, 110) };

        public override void BuildMap(MapBuilder b)
        {
            b.Size(W, H, 808).Base(Surface.Silt, 0).Dunes(0.45f, 19).Patches(Surface.Cracked, 13, 0.40f).Patches(Surface.Salt, 11, 0.16f, 3).Water(Dry);
            // Made ground: concrete slabs for the yard, the drone field and the freight park, the north bank a storey up under the wall.
            b.Slab(57, 63, 93, 100, 0.9f, 1.2f, Surface.Deck); b.Slab(7, 57, 41, 103, 0.3f, 3, Surface.Road); b.Slab(109, 57, 143, 103, 0.3f, 3, Surface.Road); foreach (var p in Pads) b.Slab(p.x - 5.5f, p.y - 5.5f, p.x + 5.5f, p.y + 5.5f, 0.3f, 1, Surface.Deck);
            foreach (var r in new[] { new Rect(21.5f, 74, 11, 10), new Rect(111, 70, 6, 11), new Rect(119, 63, 6, 9), new Rect(117, 75, 10.5f, 10), new Rect(134.6f, 61, 6, 9), new Rect(112, 93, 6, 7) }) b.EachCell((p, s) => r.Contains(p) ? Surface.Deck : s); b.Slab(26, 115.5f, 124, 152, 0.6f, 3);
            // The ridge the pylons march along, broken where the ring road goes through, and spoil heaps in the corners.
            b.Band(new[] { V(-4, 111), V(13, 110) }, 7, 3.2f, 1.8f).Band(new[] { V(29, 109), V(42, 110) }, 5.5f, 3.2f, 1.8f).Band(Mirror(new[] { V(-4, 111), V(13, 110) }), 7, 3.2f, 1.8f).Band(Mirror(new[] { V(29, 109), V(42, 110) }), 5.5f, 3.2f, 1.8f);
            b.Ellipse(V(36, 45), 9, 5.5f, 2.9f, 2).Ellipse(V(116, 44), 8, 6, 3, 2).Ellipse(V(50, 8), 8, 5, 2.6f, 2).Ellipse(V(101, 8), 9, 5, 2.8f, 2).Ellipse(V(8, 33), 6, 9, 3.4f, 2).Ellipse(V(142, 30), 6, 9, 3.2f, 2);
            // Settling ponds, long since dry.
            foreach (var p in new[] { new Rect(62, 46, 9, 12), new Rect(80, 46, 9, 12), new Rect(22, 7, 15, 10), new Rect(112, 6, 14, 10) }) { b.Slab(p.xMin - 1.6f, p.yMin - 1.6f, p.xMax + 1.6f, p.yMax + 1.6f, 0.5f, 1.4f, Surface.Road); b.Slab(p.xMin + 2, p.yMin + 2, p.xMax - 2, p.yMax - 2, -0.72f, 2.6f, Surface.Salt); }
            b.EachVertex(Rim); b.EachCell((p, s) => EdgeOf(p) < 0.4f ? Surface.Rock : s); var roads = new[] { South, WestRoad, EastRoad, WestGate, EastGate }; var grades = new float[roads.Length][]; for (int i = 0; i < roads.Length; i++) grades[i] = Level(b, roads[i]);
            b.EachVertex(Trench); b.EachCell(Lining);
            for (int i = 0; i < roads.Length; i++) b.Grade(roads[i], 5, Surface.Road, grades[i], 1.9f);
            b.Slab(58, 64, 92, 99, 0.9f, 0.6f);
            // Slipways: where a machine can get down into the canal, and where one that floats can get out again.
            foreach (var m in new[] { false, true }) { Vector2 f(float x, float y) => m ? Mir(V(x, y)) : V(x, y); b.Grade(new[] { f(48, 66), f(44.5f, 66), f(35, 66) }, 5, Surface.Deck, new[] { Bed, Bed, 0.3f }, 1.5f); b.Grade(new[] { f(55.5f, 45), f(58.2f, 38), f(60, 30), f(60, 26) }, 8.2f, Surface.Deck, new[] { Bed, Bed * 0.8f, 0.1f, 0.2f }, 1.9f); }
            b.Grade(new[] { V(75, 108), V(75, 105), V(75, 97) }, 6, Surface.Deck, new[] { Bed, Bed, 0.9f }, 1.6f);
            b.EachCell((p, s) => s != Surface.Deck && s != Surface.Road && Steep(b, p) ? Surface.Rock : s);

            b.Point("start", 75, 13).Point("start1", 75, 25).Point("start2", 129.5f, 47).Point("start3", 20.5f, 47).Point("start4", 75, 30).Point("start5", 62, 119).Point("start6", 128, 108).Point("start7", 22, 108).Point("start8", 75, 47);
            b.Zone("crossroads", 75, 24, 8).Zone("yard", 75, 80, 18); Dress(b);
        }
        /// <summary>The grade of a road as the ground was before the canal was dug, so it crosses on a bank instead of dipping in.</summary>
        static float[] Level(MapBuilder b, Vector2[] line) { var h = new float[line.Length]; for (int i = 0; i < h.Length; i++) h[i] = b.Map.HeightAt(line[i]); for (int k = 0; k < 14; k++) for (int i = 1; i < h.Length - 1; i++) h[i] = Mathf.Lerp(h[i], (h[i - 1] + h[i + 1]) * 0.5f, 0.6f); return h; }
        static float EdgeOf(Vector2 p) => Mathf.Min(p.y + (Mathf.Abs(p.x - 75) < 6 ? 6 : 0), Mathf.Min(p.x, W - p.x)) - 2.6f - Carve.Noise(p.x, p.y, 14, 3) * 5 - Carve.Noise(p.x, p.y, 5, 4) * 2.5f;
        static float Rim(Vector2 p, float h) => p.y > 135 ? h : Mathf.Lerp(3.6f + (Carve.Noise(p.x, p.y, 5, 5) - 0.5f) * 0.7f, h, Carve.Ease(EdgeOf(p) / 1.7f + (p.y > 112 ? (p.y - 112) / 20 : 0)));
        static float ToCanal(Vector2 p) => Mathf.Min(MapBuilder.DistanceToLine(Stem, p, out _), Mathf.Min(MapBuilder.DistanceToLine(WestArm, p, out _), Mathf.Min(MapBuilder.DistanceToLine(EastArm, p, out _), (p - V(75, 106)).magnitude - 3.5f)));
        /// <summary>Straight-sided, concrete, three metres deep, with a silted bed that holds a skin of water in its hollows.</summary>
        static float Trench(Vector2 p, float h) { float d = ToCanal(p); return d > 6.4f ? h : Mathf.Lerp(Bed + (Carve.Noise(p.x, p.y, 4, 8) - 0.5f) * 0.28f, h, Carve.Ease((d - 4.2f) / 1.9f)); }
        static Surface Lining(Vector2 p, Surface s) { float d = ToCanal(p); return d < 4.1f ? (Carve.Noise(p.x, p.y, 4, 9) > 0.45f ? Surface.Silt : Surface.Cracked) : d < 7.6f ? Surface.Deck : s; }
        static bool Steep(MapBuilder b, Vector2 p) { int x = (int)p.x, y = (int)p.y, r = Mathf.FloorToInt(Carve.Noise(p.x, p.y, 4, 21) * 3.4f - 0.5f); if (r < 0) return false; for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) if (b.Map.InBounds(x + i, y + j) && b.Map.CellSlope(x + i, y + j) > 0.8f) return true; return false; }

        static readonly string[] Stones = { "rock_a", "rock_c", "rock_b", "rock_a" }, Weeds = { "kelp_dry", "driftwood", "kelp_dry", "coral_a", "rock_a" };
        void Dress(MapBuilder b)
        {
            // ---- the wall at the end of everything, and the lock at its foot
            for (int i = 0; i < 10; i++) b.Prop("dam_wall", 3 + i * 16, WallY, 0, "gates"); b.Prop("sluice_gate", LockGate.x, LockGate.y, 0, "lock");
            // ---- switchyard
            b.TilesH("auth_wall_h", 58, 70, 63.6f).TilesH("auth_wall_h", 80, 92, 63.6f).TilesH("auth_wall_h", 58, 70, 99.4f).TilesH("auth_wall_h", 80, 92, 99.4f);
            foreach (float x in new[] { 57.4f, 92.6f }) { b.TilesV("auth_wall_v", x, 64.5f, 76.5f).TilesV("auth_wall_v", x, 86.5f, 98.5f); foreach (float y in new[] { 63.6f, 77.2f, 86, 99.4f }) b.Prop("auth_wall_post", x, y); } foreach (float y in new[] { 63.6f, 99.4f }) b.Prop("auth_wall_post", 70.4f, y).Prop("auth_wall_post", 79.6f, y);
            b.Prop("control_house", House.x, House.y, 0, "house").Prop("auth_office", 64, 72, 0, "lamps_yard").Prop("auth_dish", 87, 70.5f).Prop("auth_tank", 61, 87).Prop("auth_tank", 61.5f, 78).Prop("auth_crate", 84, 66.5f).Prop("auth_crate", 86.4f, 66.2f).Prop("auth_crate", 89, 76.6f).Prop("auth_barrier", 68.6f, 68.2f).Prop("auth_barrier", 81.4f, 68.2f).Prop("sandbags", 75, 74.4f).Prop("barrel", 83, 78).Prop("barrel", 84.1f, 78.6f).Prop("auth_toll_booth", 82.6f, 61.2f, 0, "lamps_yard");
            foreach (var p in new[] { V(60, 67), V(90, 67), V(60, 96.5f), V(90, 96.5f), V(68, 78), V(82, 88) }) b.Prop("auth_floodlight", p.x, p.y, 0, "lamps_yard");
            b.TilesH("auth_pipe_h", 78, 90, 93.6f).TilesV("auth_pipe_v", 84.5f, 80, 88).Prop("decal_cordon_mark", 75, 76.5f).Prop("decal_paint_arrow", 75, 67, 90).Prop("decal_oil", 66, 84).Prop("decal_oil", 87, 83, 120);
            // ---- west: the drone field
            b.Prop("auth_substation", WestSub.x, WestSub.y, 0, "sub_west"); foreach (var p in Pads) b.Prop("decal_helipad", p.x, p.y, 0); b.Prop("radio_mast", 36.5f, 74, 0, "mast_west").Prop("auth_dish", 12, 74).Prop("auth_dish", 12, 86.5f).Prop("auth_dish", 37.5f, 69.6f).Prop("auth_office", 11.8f, 80.5f, 0, "lamps_west").Prop("auth_office", 25, 98.5f, 0, "lamps_west").Prop("auth_tank", 24.5f, 70.5f).Prop("auth_crate", 27.6f, 69.4f).Prop("auth_crate", 14.5f, 61).Prop("auth_crate", 27, 60.6f).Prop("auth_crate", 29.6f, 60.2f).Prop("barrel", 24, 64).Prop("barrel", 25.1f, 64.7f);
            foreach (var p in new[] { V(9, 59.5f), V(39, 60), V(8.6f, 101), V(38.5f, 101), V(24, 87), V(23.4f, 73.8f), V(34, 86) }) b.Prop("auth_floodlight", p.x, p.y, 0, "lamps_west");
            b.TilesH("auth_wall_h", 5, 13, 56.2f).TilesH("auth_wall_h", 25, 41, 56.2f).TilesH("auth_wall_h", 5, 13, 103.6f).TilesH("auth_wall_h", 25, 41, 103.6f).Prop("auth_wall_post", 13.6f, 56.2f).Prop("auth_wall_post", 24.4f, 56.2f).Prop("auth_wall_post", 13.6f, 103.6f).Prop("auth_wall_post", 24.4f, 103.6f).Prop("auth_toll_booth", 15.5f, 53.4f, 0, "lamps_west");
            // ---- east: the freight park, stacks of seized goods with lanes between them
            b.Prop("auth_substation", EastSub.x, EastSub.y, 0, "sub_east").Prop("auth_bunker", 113.4f, 60.4f, 0, "lamps_east").Prop("auth_office", 138.4f, 79.5f, 0, "lamps_east").Prop("auth_office", 125, 98.5f, 0, "lamps_east").Prop("auth_tank", 139, 93).Prop("auth_tank", 139, 87.4f).Prop("auth_tank", 139, 98.6f).Prop("auth_toll_booth", 135.6f, 53.4f, 0, "lamps_east").Prop("barrel", 126.4f, 88).Prop("barrel", 127.5f, 87.4f).Prop("barrel", 111.6f, 71.4f);
            for (int i = 0; i < 5; i++) for (int k = 0; k < 2; k++) { b.Prop("auth_crate", 112.4f + k * 2.2f + i % 2 * 0.3f, 71.4f + i * 1.7f, i * 40 + k); if (i < 4) b.Prop("auth_crate", 120.5f + k * 2.2f, 64.5f + i * 1.7f, i * 50 + k * 7).Prop("auth_crate", 136.4f + k * 2.2f, 63 + i * 1.7f, i * 31 + k * 9); if (i < 3) b.Prop("auth_crate", 113.5f + k * 2.2f, 95 + i * 1.7f, i * 23 + k * 5); }
            foreach (var p in new[] { V(141, 59.5f), V(110.4f, 58.6f), V(141.4f, 101), V(111, 101), V(126, 87), V(126.6f, 73), V(116, 86), V(118.4f, 71) }) b.Prop("auth_floodlight", p.x, p.y, 0, "lamps_east");
            b.TilesH("auth_wall_h", 109, 125, 56.2f).TilesH("auth_wall_h", 137, 145, 56.2f).TilesH("auth_wall_h", 109, 125, 103.6f).TilesH("auth_wall_h", 137, 145, 103.6f).Prop("auth_wall_post", 125.6f, 56.2f).Prop("auth_wall_post", 136.4f, 56.2f).Prop("auth_wall_post", 125.6f, 103.6f).Prop("auth_wall_post", 136.4f, 103.6f);
            // ---- north: the lock and what runs it
            b.Prop("auth_substation", NorthSub.x, NorthSub.y, 0, "sub_north").Prop("pump_house", 90, 128, 0, "lamps_north").Prop("auth_office", 61.5f, 128, 0, "lamps_north").Prop("auth_office", 108, 127.4f, 0, "lamps_north").Prop("auth_tank", 100.5f, 127.4f).Prop("auth_tank", 117, 126.6f).Prop("auth_dish", 38, 127).Prop("auth_crate", 41, 123).Prop("auth_crate", 43.4f, 122.6f).Prop("auth_crate", 103, 123).Prop("auth_barrier", 66, 116.4f).Prop("auth_barrier", 84, 116.4f);
            foreach (var p in new[] { V(41.4f, 130), V(56, 123), V(67.4f, 125), V(82.6f, 125), V(89, 124.6f), V(113, 124), V(32, 123.5f) }) b.Prop("auth_floodlight", p.x, p.y, 0, "lamps_north"); b.TilesH("auth_pipe_h", 94, 106, 131.4f).TilesV("auth_pipe_v", 85.4f, 126, 134);
            // ---- pylons and the checkpoint on the south road
            foreach (var p in Pylons) b.Prop("auth_pylon", p.x, p.y); b.Prop("auth_toll_booth", 79, 43.6f, 0, "lamps_south").Prop("auth_barrier", 70.6f, 44).Prop("sandbags", 69.4f, 41).Prop("auth_floodlight", 80.6f, 40, 0, "lamps_south").Prop("auth_floodlight", 69.6f, 47, 0, "lamps_south").Prop("auth_crate", 83, 40.4f);
            // ---- what was here before the works
            b.Prop("wreck_freighter_stern", 34, 13.5f).Prop("wreck_trawler", 92, 33).Prop("wreck_crane", 103, 34.4f).Prop("bones_leviathan", 118, 11).Prop("wreck_tug", 50, 27.4f).Prop("wreck_barge", 137, 46).Prop("wreck_submersible", 14, 46).Prop("shell_giant", 88, 14).Prop("windmill", 62, 12).Prop("wreck_rowboat", 48, 90).Prop("wreck_tug", 102, 74.4f, 0, "afloat").Prop("boat_small", 47, 60, 0, "afloat").Prop("boat_small", 91.5f, 104.6f, 0, "afloat");
            var keep = new[] { South, WestRoad, EastRoad, WestGate, EastGate }; foreach (var r in keep) b.Beside("decal_tracks", r, 7.5f, 0.6f, 4, 1e4f, null, 0.5f); foreach (var c in new[] { WestArm, EastArm }) b.Beside("decal_tracks", c, 9, -0.8f, 8, 1e4f, null, 0.5f);
            int from = b.Map.Props.Count; foreach (var (x, y, r, n) in new[] { (60, 30, 12, 8), (90, 26, 12, 8), (30, 32, 13, 9), (122, 24, 13, 9), (48, 14, 12, 7), (102, 15, 12, 7), (12, 20, 11, 7), (138, 18, 10, 7), (44, 46, 11, 8), (106, 44, 11, 8), (9, 48, 8, 5), (142, 50, 7, 4), (62, 60, 7, 3), (88, 60, 7, 3), (14, 118, 11, 7), (136, 118, 11, 7), (48, 107, 8, 5), (102, 107, 8, 5) }) b.Scatter(Stones, V(x, y), r, n / 2, 3.6f).Scatter(Weeds, V(x, y), r, n, 2.6f);
            foreach (var c in new[] { WestArm, EastArm, Stem }) b.Beside("kelp_dry", c, 11, 2.8f, 5, 1e4f, null, 3).Beside("driftwood", c, 17, -3, 9, 1e4f, null, 3);
            for (int i = b.Map.Props.Count - 1; i >= from; i--) { var q = b.Map.Props[i]; float near = 99; foreach (var l in keep) near = Mathf.Min(near, MapBuilder.DistanceToLine(l, q.Pos, out _)); bool solid = q.Id.StartsWith("rock") || q.Id.StartsWith("coral"); if (near < (solid ? 4.6f : 2.8f) || (solid || q.Id == "driftwood") && ToCanal(q.Pos) < (q.Pos.y > 100 ? 13 : 6) || solid && b.Map.SurfaceAt(q.Pos) == Surface.Deck || b.Map.SurfaceAt(q.Pos) == Surface.Road) b.Map.Props.RemoveAt(i); }
            foreach (var (x, y, n) in new[] { (27, 88, 3), (122, 74, 3), (66, 74, 3), (84, 74, 2), (49, 121, 2) }) for (int i = 0; i < n; i++) b.Prop(i % 2 == 0 ? "decal_oil" : "decal_crater", x + b.Rand(-4, 4), y + b.Rand(-3, 3), b.Rand(0, 360));
        }
    }
}
