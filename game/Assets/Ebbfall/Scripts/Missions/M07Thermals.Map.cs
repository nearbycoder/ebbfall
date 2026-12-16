using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>The Pumping Canyons: a tableland airstrip in the south, a deep winding canyon full of pumping masts, the last ridge, and the Gates behind it.</summary>
    public partial class M07Thermals
    {
        internal const int W = 140, H = 252; internal const float Deep = -9, Slurry = -9.35f, WallY = 200;
        static Vector2 V(float x, float y) => new Vector2(x, y);
        /// <summary>Middle of the canyon floor, from the dry wash in the south to the foot of the last ridge.</summary>
        internal static readonly Vector2[] Bed = Carve.Curve(3, V(113, 50), V(109, 66), V(96, 82), V(78, 92), V(63, 106), V(60, 122), V(72, 136), V(83, 150), V(76, 166), V(64, 178), V(62, 194));
        static readonly Vector2[] Wet = Carve.Shift(Bed, 3.6f), Track = Carve.Shift(Bed, -4.2f);
        static readonly Vector2[] WestRoad = Carve.Curve(3, V(44, 14), V(58, 20), V(65, 32), V(60, 46), V(44, 54), V(28, 64), V(24, 84), V(30, 104), V(27, 124), V(30, 142), V(22, 162), V(30, 180), V(46, 190), V(62, 194));
        static readonly Vector2[] EastRoad = Carve.Curve(3, V(44, 14), V(66, 12), V(92, 16), V(112, 30), V(113, 50)), EastRim = Carve.Curve(3, V(112, 34), V(126, 48), V(126, 74), V(112, 100), V(96, 116), V(104, 136), V(108, 156), V(98, 176), V(82, 190), V(62, 194));
        static readonly Vector2[] Strip = { V(8, 12.5f), V(46.5f, 30.5f) };
        /// <summary>Six masts: distance along the canyon, and which side of it (positive is west).</summary>
        static readonly Vector2[] MastAt = { V(52, -9.5f), V(72, 9.5f), V(92, -10), V(109, 9.5f), V(127, -9.5f), V(144, 9.5f) };

        /// <summary>A place `along` units down the canyon and `left` units to the west side of its middle.</summary>
        internal static Vector2 Spot(float along, float left) => Carve.Spot(Bed, along, left, out _);
        internal static Vector2 Mast(int i) => Spot(MastAt[i].x, MastAt[i].y);
        static float N(float x, float y, float s, float o) => Carve.Noise(x, y, s, o);
        static float Ease(float t) => Carve.Ease(t);
        static float _runLength; static float[] _sum;
        /// <summary>Height of the canyon floor along its length: a wash down into it, and the long climb out to the ridge.</summary>
        static float FloorAt(float s) => s < 34 ? Mathf.Lerp(0, Deep, Ease((s - 3) / 34f)) : Mathf.Lerp(Deep, 3.2f, Ease((s - (_runLength - 36)) / 36f));

        public override void BuildMap(MapBuilder b)
        {
            _sum = new float[Bed.Length]; for (int i = 1; i < Bed.Length; i++) _sum[i] = _sum[i - 1] + (Bed[i] - Bed[i - 1]).magnitude; _runLength = _sum[Bed.Length - 1]; b.Size(W, H, 707).Base(Surface.Cracked, 0).Dunes(0.5f, 17).Patches(Surface.Silt, 15, 0.42f).Water(Slurry);
            // Tableland with the airstrip, and the comb of rock the first thermal carries you over.
            b.Poly(new[] { V(-4, -4), V(46, -4), V(48, 14), V(45, 27), V(30, 34), V(12, 33), V(-4, 30) }, 2.8f, 2.2f);
            b.Band(Carve.Curve(3, V(76, 26), V(84, 38), V(82, 52), V(90, 64)), 5, 4.6f, 2); b.Band(new[] { V(58, 64), V(72, 72), V(84, 73) }, 4, 3.6f, 2);
            b.Band(Carve.Curve(3, V(-4, 45), V(14, 46), V(30, 41.5f), V(46, 39), V(60, 37), V(70, 44), V(72, 56)), 6.5f, -6, 2.4f);      // the South Cut
            foreach (var s in Slots) b.Band(s, 2.2f, -5.2f, 2);
            b.Ellipse(V(16, 112), 9, 12, 2.8f, 2).Ellipse(V(124, 118), 10, 8, 3, 2.2f).Ellipse(V(12, 190), 9, 10, 3.4f, 2.2f).Ellipse(V(122, 190), 13, 9, 3.2f, 2.2f).Ellipse(V(130, 24), 7, 9, 3, 2);
            b.EachVertex(Canyon);
            // The mesa where the buggy ends up: an island of high ground beside the west road.
            b.Ellipse(Mesa, 9.5f, 8, 3, 1.8f); Edge(b);
            b.Grade(WestRoad, 4.2f, Surface.Road); b.Grade(EastRoad, 4.4f, Surface.Road); b.Grade(EastRim, 4, Surface.Road); b.Grade(new[] { V(29, 142), Mesa + V(-4, -4), Mesa }, 3.4f, Surface.Rock);
            // Every mast stands on a level floor wide enough to drive round it, open to the middle of the canyon.
            for (int i = 0; i < 6; i++) { float f = FloorAt(MastAt[i].x); var pad = new[] { Spot(MastAt[i].x, 0), Mast(i) }; b.EachVertex((p, h) => { float d = MapBuilder.DistanceToLine(pad, p, out _); return d > 8.4f || h < f ? h : Mathf.Lerp(f, h, Ease((d - 6.2f) / 2.2f)); }); }
            b.EachVertex((p, h) => { float d = MapBuilder.DistanceToLine(Bed, p, out _); if (d > 24 || h > -7.6f) return h; float k = MapBuilder.DistanceToLine(Wet, p, out _); float ford = 1; foreach (var f in Fords) ford = Mathf.Min(ford, Mathf.Clamp01(((p - f).magnitude - 3.5f) / 3)); return Mathf.Lerp(Mathf.Lerp(-9.62f, -10.5f, ford), h, Ease((k - 1.6f) / 2.3f)); });
            b.Road(Track, 3.6f, Surface.Road, false); b.Road(Strip, 6.5f, Surface.Deck, true, 2.8f);
            // North of the ridge the ground falls away to the pools at the foot of the wall, and behind the wall there is only sea.
            b.EachVertex((p, h) => { if (p.y < 190) return h; float ridge = 193.5f + (N(p.x, 3, 9, 4) - 0.5f) * 3 - Mathf.Abs(p.x - 62) * 0.02f; float north = Mathf.Lerp(h, -9.1f + (N(p.x, p.y, 7, 9) - 0.5f) * 1.5f, Ease((p.y - ridge) / 3.2f)); return p.y > WallY + 1 ? -14 : north; });
            b.EachCell((p, s) => p.y > 195 ? Surface.Rock : s == Surface.Road || s == Surface.Deck ? s : b.Map.HeightAt(p) < -8 ? (N(p.x, p.y, 6, 2) < 0.5f ? Surface.Silt : Surface.Cracked) : Steep(b, p) ? Surface.Rock : s);

            b.Point("start", 15, 16).Point("start1", 104, 72).Point("start2", 28, 146).Point("start3", 40, 150).Point("start4", 23, 166);
            b.Zone("mouth", 106, 70, 9).Zone("ridge", 63, 190, 7).Point("mesa", Mesa.x, Mesa.y);
            Dress(b);
        }
        /// <summary>Bare rock shows along the brow and the foot of every cliff.</summary>
        static bool Steep(MapBuilder b, Vector2 p) { int x = (int)p.x, y = (int)p.y, r = Mathf.FloorToInt(N(p.x, p.y, 4, 21) * 4 - 0.6f); if (r < 0) return false; for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) if (b.Map.InBounds(x + i, y + j) && b.Map.CellSlope(x + i, y + j) > 0.8f) return true; return false; }
        internal static readonly Vector2 Mesa = new Vector2(38, 152);
        static readonly Vector2[][] Slots = { new[] { V(10, 74), V(26, 76), V(44, 84), V(60, 96) }, new[] { V(134, 94), V(118, 90), V(100, 88) }, new[] { V(134, 128), V(114, 126), V(92, 136) }, new[] { V(4, 134), V(20, 133), V(40, 130), V(58, 124) }, new[] { V(130, 166), V(112, 164), V(92, 160) }, new[] { V(10, 172), V(30, 172), V(52, 170) } };
        static readonly Vector2[] Fords = { Spot(40, 3.6f), Spot(72, 3.6f), Spot(109, 3.6f), Spot(144, 3.6f) };

        /// <summary>Three bands of cliff with ledges between them. Ledges swell and pinch, so in places the wall goes straight down.</summary>
        static float Canyon(Vector2 p, float h)
        {
            float d = MapBuilder.DistanceToLine(Bed, p, out float t); if (d > 34) return h; int i = Mathf.Min((int)t, Bed.Length - 2); float s = Mathf.Lerp(_sum[i], _sum[i + 1], t - i); Vector2 dir = Bed[i + 1] - Bed[i]; float side = dir.x * (p.y - Bed[i].y) - dir.y * (p.x - Bed[i].x) > 0 ? 1 : -1;
            float f = FloorAt(s), half = 8.4f + (N(p.x, p.y, 11, 1) - 0.5f) * 6; for (int m = 0; m < MastAt.Length; m++) if (MastAt[m].y * side > 0) half += 5.2f * Mathf.Exp(-Sq((s - MastAt[m].x) / 9f)); if (s < 20) half = Mathf.Lerp(5, half, s / 20);
            float l1 = Mathf.Lerp(0.2f, 6, Ease(N(p.x, p.y, 9, 5 + side) * 1.6f - 0.35f)), l2 = Mathf.Lerp(0.4f, 5.5f, Ease(N(p.x, p.y, 12, 8 - side) * 1.6f - 0.3f)), at = half; float y = f;
            for (int k = 0; k < 3; k++) { float level = k == 2 ? h : -6 + 3 * k; if (level < f + 0.5f && k < 2) continue; float run = Mathf.Max(1.6f, (level - y) * 0.62f); y = Mathf.Lerp(y, level, Ease((d - at) / run)); at += run + (k == 0 ? l1 : l2); if (d < at - (k == 0 ? l1 : l2)) break; }
            return y;
        }
        static float Sq(float x) => x * x;
        /// <summary>High broken ground round the map, so no straight border ever shows. Open to the north, where the wall stands.</summary>
        static void Edge(MapBuilder b)
        {
            float Rim(Vector2 p) => Mathf.Min(p.y, Mathf.Min(p.x, W - p.x)) - 3.5f - (N(p.x, p.y, 15, 12) * 0.7f + N(p.x, p.y, 6, 13) * 0.3f - 0.35f) * 9;
            b.EachVertex((p, h) => Mathf.Max(h, Mathf.Lerp(3.4f + (N(p.x, p.y, 5, 14) - 0.5f) * 0.6f, h, Ease(Rim(p) / 1.8f)))); b.EachCell((p, s) => Rim(p) < 0.6f ? Surface.Rock : s);
        }
        static readonly string[] Stones = { "rock_a", "rock_a", "rock_c", "rock_b" }, Litter = { "kelp_dry", "coral_a", "coral_c", "driftwood", "rock_a" }, Deadwood = { "kelp_dry", "driftwood", "kelp_dry", "coral_a" };
        void Dress(MapBuilder b)
        {
            for (int i = 0; i < 6; i++)
            {
                var m = Mast(i); float side = MastAt[i].y > 0 ? -1 : 1; b.Paint(m, 4.6f, Surface.Road); b.Prop("auth_pump_mast", m.x, m.y, 0, "mast" + i);
                // Each mast feeds a slurry main that runs to the canyon wall, and has its own floodlight and stores.
                b.TilesH("auth_pipe_h", side > 0 ? m.x + 1.4f : m.x - 9.4f, side > 0 ? m.x + 9.4f : m.x - 1.4f, m.y + 0.6f, "lamps" + i); b.Prop("auth_floodlight", m.x + side * 2.3f, m.y - 2, 0, "lamps" + i).Prop("auth_crate", m.x + side * 4.1f, m.y + 2, 10, null).Prop("auth_crate", m.x + side * 6.1f, m.y + 1.9f, 10, null);   // hard against the pipe: nothing to get wedged behind
                b.Prop("decal_oil", m.x - side * 3, m.y - 2, i * 70).Prop("decal_tracks", m.x - side * 4, m.y - 5.6f, 20 + i * 31);
            }
            // ---- the strip: one runway ending in mid-air
            b.Prop("windmill", 8, 25).Prop("shack_b", 22, 29.5f).Prop("shack_a", 33, 9).Prop("water_tower", 24, 8).Prop("flag_halyard", 14.5f, 21.5f).Prop("pump_house", 14, 30).Prop("crates", 27, 12.2f).Prop("barrel", 29.4f, 11.2f).Prop("barrel", 30.6f, 12).Prop("tyre_stack", 19, 23.2f).Prop("tyre_stack", 27, 26.8f).Prop("tyre_stack", 35, 30.2f).Prop("lamp_post", 11, 10.5f).Prop("lamp_post", 37, 18.2f).Prop("crates", 18, 10.2f).Prop("fence_rope", 41, 31.4f, 0).Prop("wreck_rowboat", 5.5f, 18);
            for (int i = 0; i < 5; i++) b.Prop("decal_paint_arrow", 14 + i * 6.4f, 15.6f + i * 3, 25); b.Prop("decal_tracks", 18, 17, 25).Prop("decal_tracks", 24, 19.6f, 25).Prop("decal_tracks", 31, 23, 25).Prop("decal_oil", 12, 14);
            // ---- landmarks along the way
            b.Prop("rock_arch", 114.6f, 60).Prop("rock_spire", 82, 34, 0, null, 0).Prop("rock_spire", 84.5f, 45, 0, null, 1).Prop("rock_spire", 88, 59, 0, null, 0).Prop("rock_b", 81, 39).Prop("rock_b", 86, 54).Prop("rock_c", 66, 68).Prop("rock_spire", 75, 72.5f, 0, null, 1);
            b.Prop("wreck_trawler", 48, 72).Prop("shell_giant", 122, 61.4f).Prop("wreck_freighter_bow", 100, 48).Prop("wreck_freighter_mid", 101, 37).Prop("wreck_barge", 84, 23).Prop("wreck_submersible", 12, 92).Prop("rock_spire", 16, 112, 0, null, 0).Prop("rock_spire", 123, 118, 0, null, 1).Prop("rock_spire", 12, 189, 0, null, 0).Prop("rock_spire", 121, 190, 0, null, 0).Prop("salt_pillar", 18, 106).Prop("wreck_tug", 120, 142).Prop("wreck_crane", 14, 152);
            // ---- the Authority's road along the east rim
            b.Prop("auth_toll_booth", 121, 84).Prop("auth_office", 119.5f, 72, 0, "rimlamps").Prop("auth_bunker", 114, 148, 0, "rimlamps").Prop("auth_tank", 117, 110).Prop("auth_tank", 121, 106).Prop("auth_dish", 113, 110).Prop("auth_crate", 115, 78).Prop("auth_crate", 116.5f, 79).Prop("auth_floodlight", 122, 79, 0, "rimlamps");
            foreach (var r in new[] { WestRoad, EastRoad, EastRim, Track }) b.Beside("decal_tracks", r, 8.5f, 0.5f, 5, 1e4f, null, 0.5f);
            int strewn = b.Map.Props.Count; foreach (var (x, y, r, n) in new[] { (70, 20, 14, 8), (100, 36, 13, 8), (20, 56, 14, 7), (60, 58, 12, 6), (16, 84, 12, 7), (44, 96, 12, 8), (126, 96, 10, 6), (40, 116, 10, 6), (118, 134, 10, 7), (12, 128, 9, 6), (46, 142, 9, 5), (104, 170, 11, 7), (16, 170, 10, 6), (90, 182, 10, 6), (44, 182, 9, 5) }) { b.Scatter(Stones, V(x, y), r, n / 2, 4).Scatter(Litter, V(x, y), r, n, 2.6f); }
            for (float s = 44; s < 152; s += 7.5f) { var p = Spot(s, b.Rand(-3, 3)); b.Scatter(Deadwood, p, 8, 3, 3).Scatter(new[] { "rock_a", "rock_c" }, p, 12, 2, 3.2f); }
            // Nothing loose may lie where somebody has to drive, or against the foot of a mast.
            var keep = new[] { WestRoad, EastRoad, EastRim, Track }; for (int i = b.Map.Props.Count - 1; i >= strewn; i--) { var q = b.Map.Props[i]; bool solid = q.Id.StartsWith("rock") || q.Id.StartsWith("coral"); float near = 99; foreach (var l in keep) near = Mathf.Min(near, MapBuilder.DistanceToLine(l, q.Pos, out _)); for (int m = 0; m < 6; m++) near = Mathf.Min(near, (Mast(m) - q.Pos).magnitude - 5); foreach (var f in Fords) near = Mathf.Min(near, (f - q.Pos).magnitude - 2); if (near < (solid ? 4.6f : 2.6f)) b.Map.Props.RemoveAt(i); }
            b.Prop("bones_leviathan", Spot(84, 1).x, Spot(84, 1).y - 2).Prop("wreck_rowboat", Spot(62, 7).x, Spot(62, 7).y).Prop("shell_giant", 50.9f, 126.4f);
        }
    }
}
