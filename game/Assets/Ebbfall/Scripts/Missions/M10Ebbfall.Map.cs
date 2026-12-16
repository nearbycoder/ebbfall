using UnityEngine;
using static Ebbfall.Relief;
using static Ebbfall.Lay;

namespace Ebbfall
{
    /// <summary>
    /// Below the Cordon Gates, 144 x 176. South to north: surf with the Constancy in it, a wired beach, the Rise (cliffs, three ways through), the Strand
    /// (a broad causeway climbing gently from 1.7 to 3.05, salt pans either side), the Gatehouse on its hill, the tailrace basin, and nine sluices in the wall.
    /// The sea starts at -0.15 and stands at 1.85 when the ninth is open. What is left then is the Strand, and it has the slope of a beach on purpose.
    /// </summary>
    public partial class M10Ebbfall
    {
        public const float WallY = 168, SluiceY = 164.4f, LedgeY = 156.5f; public static float SluiceX(int i) => 8 + 16 * i;
        static readonly Vector2 House = V(72, 133);
        static readonly Vector2[] BeachRoad = Line(V(78, 14), V(75, 26), V(71, 38), V(72, 50), V(72, 62));
        static readonly Vector2[] StrandRoad = Line(V(72, 60), V(73, 74), V(71, 90), V(72, 104), V(72, 120));
        static readonly Vector2[] Gully = Line(V(40, 22), V(26, 32), V(19, 44), V(22, 56), V(28, 68), V(38, 76), V(54, 79));
        static readonly Vector2[] EastWay = Line(V(98, 28), V(116, 36), V(123, 48), V(118, 60), V(110, 72), V(104, 86), V(90, 89));
        static readonly Vector2[] WestRoad = Line(V(2, 118), V(16, 121), V(32, 125), V(46, 129), V(58, 131)); static readonly Vector2[] EastRoad = Line(V(142, 114), V(128, 119), V(112, 125), V(98, 129), V(86, 131));
        static readonly Vector2[] Spur = Line(V(58, 137), V(48, 142), V(37, 146), V(27, 150), V(22, 156)); static readonly Vector2[] Ledge = { V(18, LedgeY), V(40, LedgeY), V(64, LedgeY), V(99, LedgeY) };
        static readonly Vector2[] Rise = { V(-4, 51), V(20, 49), V(44, 52), V(62, 50), V(84, 50), V(104, 52), V(126, 49), V(148, 52) };

        static float Lerps(float x, params float[] k) { for (int i = 2; i < k.Length; i += 2) if (x <= k[i]) return Mathf.Lerp(k[i - 1], k[i + 1], Mathf.InverseLerp(k[i - 2], k[i], x)); return k[k.Length - 1]; }
        static float N(float x, float y) => Mathf.PerlinNoise(x, y) - 0.5f;
        static float StrandHeight(float y) => Lerps(y, 58, 1.7f, 116, 3.05f);

        public override void BuildMap(MapBuilder b)
        {
            b.Size(144, 176, 77).Base(Surface.Silt);
            b.EachVertex((p, h) => Lerps(p.y + Mathf.Sin(p.x * 0.06f) * 2.4f + N(p.x * 0.11f, 3) * 5, 0, -1.9f, 10, -0.8f, 22, -0.12f, 48, 0.5f, 58, 0.28f, 104, 0.2f, 116, 0.5f, 140, 0.35f, 151, -0.45f, 162, -1.1f, 176, -1.1f)).Dunes(0.3f, 11);
            b.Patches(Surface.Salt, 14, 0.34f).Patches(Surface.Cracked, 8, 0.34f, 5).EachCell((p, s) => p.y < 30 ? Surface.Silt : p.y > 142 ? Surface.Rock : p.y > 56 && p.y < 112 && s == Surface.Silt && Mathf.Abs(p.x - 72) > 26 ? Surface.Salt : s);
            // Old pools in the pans, and the tailrace scoured out below the gates.
            b.Ellipse(V(26, 96), 12, 9, -0.5f, 6).Ellipse(V(118, 104), 11, 8, -0.45f, 6).Ellipse(V(120, 78), 7, 6, -0.3f, 5).Ellipse(V(34, 62), 6, 4, -0.2f, 4); for (int i = 0; i < 9; i++) b.Ellipse(V(SluiceX(i), 160), 7, 5, -1.5f, 5);

            // The hill first, then the Strand running down from it.
            b.EachVertex((p, h) => { float r = new Vector2((p.x - House.x) / 31, (p.y - House.y) / 18).magnitude + N(p.x * 0.13f, p.y * 0.13f) * 0.1f; if (r > 1.16f) return h; float up = r < 0.42f ? 3.15f : Mathf.Lerp(3.15f, 1.15f, (r - 0.42f) / 0.58f); return Mathf.Lerp(Mathf.Max(h, up), h, Mathf.SmoothStep(0, 1, (r - 1) / 0.16f)); });
            b.EachCell((p, s) => new Vector2((p.x - House.x) / 26, (p.y - House.y) / 15).magnitude < 1 ? Surface.Cracked : s);
            b.EachVertex((p, h) => { if (p.y < 52 || p.y > 126) return h; float half = 21.5f + N(p.y * 0.12f, p.x > 72 ? 5 : 9) * 7 + N(p.y * 0.4f, p.x > 72 ? 2 : 7) * 2, d = Mathf.Max(Mathf.Abs(p.x - 72) - half, 57.5f - p.y); return d > 1.7f ? h : Mathf.Max(h, Mathf.Lerp(StrandHeight(p.y), h, Mathf.SmoothStep(0, 1, d / 1.7f))); });

            b.Scarp(Rise, 6, 2.3f);
            b.Scarp(new[] { V(3, 30), V(6, 44) }, 5, 1.8f).Scarp(new[] { V(141, 26), V(138, 46) }, 5, 1.8f).Scarp(new[] { V(8, 72), V(14, 80) }, 5, 2.6f).Scarp(new[] { V(134, 88), V(130, 94) }, 5, 2.6f).Scarp(new[] { V(40, 112), V(34, 108) }, 3.5f, 1.9f).Scarp(new[] { V(106, 110), V(113, 113) }, 3.5f, 1.9f).Scarp(new[] { V(8, 140), V(10, 150) }, 5, 2.8f).Scarp(new[] { V(134, 138), V(131, 148), V(120, 152) }, 5, 2.8f).Scarp(new[] { V(96, 150), V(103, 151) }, 3, 1.5f);
            b.EachVertex((p, h) => { float d = Mathf.Min(p.x, 144 - p.x) + N(p.y * 0.12f, 3.3f) * 6; return p.y > 27 && d < 4.6f ? Mathf.Max(h, Mathf.Lerp(h + 2.8f, h, Mathf.Clamp01((d - 2.6f) / 1.6f))) : h; }).EachCell((p, s) => p.y > 27 && Mathf.Min(p.x, 144 - p.x) < 4 ? Surface.Rock : s);

            b.Grade(BeachRoad, new[] { -0.32f, 0.02f, 0.42f, 1.15f, 1.8f }, 8, Surface.Road, 3).Grade(Gully, new[] { 0.0f, 0.2f, 0.5f, 0.6f, 0.4f, 0.8f, 2.15f }, 6.5f, null, 2.5f).Grade(EastWay, new[] { 0.1f, 0.35f, 0.7f, 0.5f, 0.35f, 0.9f, 2.4f }, 6.5f, null, 2.5f);
            b.Grade(StrandRoad, new[] { 1.75f, 2.1f, 2.45f, 2.78f, 3.1f }, 9, Surface.Road, 1);
            b.Grade(new[] { V(36, 106), V(54, 104) }, new[] { 0.3f, 2.75f }, 6, null, 2.5f).Grade(new[] { V(108, 70), V(91, 68) }, new[] { 0.35f, 1.95f }, 6, null, 2.5f);
            b.Grade(WestRoad, new[] { 0.45f, 0.55f, 0.8f, 1.7f, 3.0f }, 6, Surface.Road, 2.5f).Grade(EastRoad, new[] { 0.5f, 0.6f, 0.85f, 1.75f, 3.0f }, 6, Surface.Road, 2.5f);
            b.Grade(Spur, new[] { 2.7f, 2.0f, 1.8f, 2.1f, 2.85f }, 5, Surface.Rock, 1.8f).Grade(Ledge, new[] { 2.85f, 2.85f }, 5, Surface.Deck, 0.9f); for (int i = 1; i < 6; i++) b.Grade(new[] { V(SluiceX(i), LedgeY), V(SluiceX(i), 161) }, new[] { 2.85f, 2.85f }, 3, Surface.Deck, 0.8f);
            b.Water(LevelAt[0]);

            b.Point("start", 78, 17.5f).Point("start0", 78, 17.5f).Point("start1", 72, 55).Point("start2", 72, 124).Point("start3", 66, 126).Point("start4", 70, 126).Point("start5", 72, 127);
            b.Point("landship", 72, 108).Point("meet", 72, 84).Point("pin", SluiceX(5), 160.4f).Point("west", 5, 119).Point("east", 139, 115.5f);
            b.Zone("rise", 72, 54, 6).Zone("house", 72, 127.5f, 11).Zone("gatehouse", 72, 126, 6); b.Path("strand", StrandRoad).Path("ledge", Join(Spur, Ledge)).Path("westroad", WestRoad).Path("eastroad", EastRoad);
            Dress(b);
        }

        void Dress(MapBuilder b)
        {
            // ---- the wall and its nine gates
            for (int i = 0; i < 9; i++) b.Prop("dam_wall", 8 + i * 16, WallY, 0, null, i); for (int i = 0; i < 9; i++) b.Prop("sluice_gate", SluiceX(i), SluiceY, 0, "sluice" + i);
            // ---- the Constancy, nose out, ramp down in the surf
            b.Prop("ferry_constancy", 101, 12.5f, 0, "constancy").Prop("wreck_rowboat", 60, 14, 0, "floater").Prop("boat_small", 124, 18, 0, "floater").Prop("wreck_barge", 36, 13.5f, 0, "floater_big");
            // ---- the beach: wire, barriers, craters, two bunkers on the Rise
            for (int i = 0; i < 13; i++) { float x = 22 + i * 8.2f; if (Mathf.Abs(x - 73) < 6) continue; b.Prop(i % 3 == 1 ? "sandbags" : "fence_rope", x, 27.5f + (i * 7 % 5) * 0.6f, 0); }
            for (int i = 0; i < 9; i++) { float x = 34 + i * 9.4f; if (Mathf.Abs(x - 72) < 5) continue; b.Prop("auth_barrier", x, 35.5f + (i * 5 % 4) * 0.7f, 0, "cover"); }
            b.Marks("decal_crater", V(62, 33), 14, 7).Marks("decal_crater", V(94, 33), 14, 6).Marks("decal_scorch", V(76, 32), 18, 5);
            b.Prop("auth_bunker", 57, 43.5f, 0, "bunker").Prop("auth_bunker", 88.5f, 43, 0, "bunker").Prop("sandbags", 63.5f, 41.8f).Prop("sandbags", 81.5f, 41.6f).Prop("auth_floodlight", 64.5f, 46.8f, 0, "beach_lamp").Prop("auth_floodlight", 80.5f, 46.4f, 0, "beach_lamp").Prop("auth_crate", 92.8f, 44.5f).Prop("auth_crate", 52, 44.6f).Prop("barrel", 60.8f, 46).Prop("barrel", 61.6f, 46.5f).Prop("barrel", 85.5f, 46.8f);
            b.Prop("wreck_trawler", 48, 31, 0).Prop("wreck_freighter_bow", 124, 29, 0).Prop("wreck_tug", 25, 27.5f).Prop("bones_leviathan", 110, 22.5f).Prop("wreck_crane", 12, 37).Prop("pier_piling", 64, 18).Prop("pier_piling", 61, 20.5f).Prop("pier_piling", 66, 23).Prop("driftwood", 54, 22).Prop("driftwood", 87, 24, 30);
            // ---- the pans either side of the Strand
            b.Prop("auth_pump_mast", 24, 84.5f).Prop("auth_pump_mast", 121, 92).Prop("auth_pylon", 36, 69.5f).Prop("auth_pylon", 33, 90).Prop("auth_pylon", 37.5f, 115.5f).Prop("auth_pylon", 108, 63.5f).Prop("auth_pylon", 110, 97.5f).Prop("auth_pylon", 109, 116.5f);
            b.RowV("auth_pipe_v", 16, 88, 112).RowV("auth_pipe_v", 129, 64, 84).Prop("survey_station", 20, 66).Prop("wreck_submersible", 114, 77).Prop("wreck_rowboat", 28, 100, 0, "floater").Prop("boat_small", 116, 106, 0, "floater").Prop("wreck_trawler", 18, 104, 0, "floater_big").Prop("auth_tank", 124, 68.5f).Prop("auth_tank", 119, 67).Prop("decal_salt_ring", 30, 78).Prop("decal_salt_ring", 104, 106).Prop("decal_salt_ring", 126, 110);
            // ---- the Strand: somewhere to hide from a landship, nothing that will stop it
            b.Ruts(StrandRoad).Ruts(BeachRoad).Posts(StrandRoad, "auth_floodlight", 13, 6.6f, "strand_lamp", false, 0.08f, 0.9f);
            float[,] walls = { { 59, 67 }, { 85, 72.5f }, { 58, 82 }, { 86, 84 }, { 60, 95 }, { 84.5f, 97.5f } }; for (int i = 0; i < 6; i++) { b.Prop("auth_wall_h", walls[i, 0], walls[i, 1], 0, "cover").Prop("auth_wall_post", walls[i, 0] - 2.6f, walls[i, 1]).Prop("auth_wall_post", walls[i, 0] + 2.6f, walls[i, 1]); }
            b.Prop("auth_barrier", 66, 77, 0, "cover").Prop("auth_barrier", 78.5f, 90, 0, "cover").Prop("sandbags", 54, 89.5f).Prop("sandbags", 90, 78).Prop("sandbags", 65, 102).Prop("sandbags", 80, 107).Prop("auth_crate", 56, 73.5f).Prop("auth_crate", 89.5f, 92).Prop("barrel", 62.5f, 88).Prop("barrel", 63.3f, 88.7f).Prop("barrel", 83, 78.6f).Prop("decal_cordon_mark", 72, 98).Prop("decal_paint_arrow", 72, 68, 90);
            // ---- the Gatehouse
            b.Prop("control_house", House.x, House.y + 2.5f, 0, "house").Prop("auth_floodlight", 63, 131, 0, "yard_lamp").Prop("auth_floodlight", 81.5f, 131, 0, "yard_lamp").Prop("auth_floodlight", 63.5f, 139.6f, 0, "yard_lamp").Prop("auth_floodlight", 80.8f, 139.4f, 0, "yard_lamp").Prop("sandbags", 60, 125.5f).Prop("sandbags", 84, 125.8f).Prop("sandbags", 56, 135.5f).Prop("sandbags", 88.5f, 135.8f).Prop("auth_dish", 84.5f, 139).Prop("auth_crate", 66, 138.8f).Prop("auth_crate", 78.6f, 138.6f).Prop("radio_mast", 59.5f, 139.5f).Prop("auth_toll_booth", 78.5f, 118.5f).Prop("auth_barrier", 66.5f, 117.4f, 0, "cover").Prop("decal_helipad", 72, 124).Prop("barrel", 57.6f, 129);
            b.Posts(WestRoad, "auth_floodlight", 12, 4, "road_lamp", false, 0.15f, 0.75f).Posts(EastRoad, "auth_floodlight", 12, 4, "road_lamp", false, 0.15f, 0.75f);
            // ---- along the wall foot
            for (int i = 0; i < 6; i++) b.Prop("auth_floodlight", 24 + i * 13.5f, 154.6f, 0, "ledge_lamp"); b.Prop("auth_crate", 32, 158.3f).Prop("auth_crate", 64.5f, 158.4f).Prop("sandbags", 50, 154.9f).Prop("auth_barrier", 76, 158.2f, 0, "cover");
            b.Prop("wreck_freighter_stern", 116, 141, 0, "floater_big").Prop("rock_spire", 15, 146).Prop("rock_spire", 127, 144).Prop("rock_b", 43, 152.5f).Prop("rock_b", 106, 146).Prop("sluice_pin", SluiceX(5), 160.4f, 0, "pin");

            string[] sea = { "kelp_dry", "kelp_dry", "coral_a", "coral_b", "driftwood", "rock_a" }, pan = { "salt_pillar", "kelp_dry", "kelp_dry", "rock_a", "coral_c" }, top = { "kelp_dry", "rock_a", "rock_c", "kelp_dry" };
            var off = new[] { StrandRoad, BeachRoad, Gully, EastWay, WestRoad, EastRoad, Spur, Ledge }; b.Strew(sea, V(72, 34), 70, 60, 3.4f, off, 4.2f).Strew(pan, V(24, 88), 30, 34, 4, off, 4.4f).Strew(pan, V(120, 88), 30, 34, 4, off, 4.4f).Strew(top, V(72, 88), 24, 18, 4.4f, off, 6).Strew(top, V(72, 132), 34, 18, 4.2f, off, 4.5f).Strew(sea, V(72, 148), 66, 26, 4.4f, off, 4);
        }
    }
}
