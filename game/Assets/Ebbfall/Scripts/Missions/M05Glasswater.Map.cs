using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Survey Station Nine. A black lake with the lit dome on an islet in the middle; a causeway runs north from it to a walled yard.
    /// We come in from the south-east, along the south shore, and leave the same way, across the water.
    /// </summary>
    public partial class M05Glasswater
    {
        static Vector2 V(float x, float y) => new Vector2(x, y);
        static readonly Vector2 Dome = V(64, 60), Landing = V(36.5f, 25), Winch = V(59.5f, 88.4f), TideHut = V(95, 65.5f), Gauge = V(40, 63.5f), Out = V(107, 13), Substation = V(79, 22.5f);
        static readonly Vector2[] Causeway = { V(64, 97), V(64, 84), V(64, 74), V(64, 64) }, Track = Relief.Line(V(124, 12), V(112, 12), V(100, 14), V(86, 12), V(70, 14), V(54, 12), V(42, 16), V(34, 24), V(22, 32), V(16, 44), V(18, 58), V(21, 70), V(27, 81), V(38, 90), V(50, 91));
        /// <summary>Where a rig disappears: x, y and radius of every reed bed.</summary>
        static readonly Vector3[] Beds = { new Vector3(100.5f, 15.5f, 3), new Vector3(86.5f, 9.6f, 3), new Vector3(73, 10.4f, 3.2f), new Vector3(57, 9.6f, 3), new Vector3(46, 13.4f, 3), new Vector3(33, 28.5f, 2.8f), new Vector3(23.5f, 36, 3), new Vector3(12.8f, 47.5f, 3), new Vector3(23.4f, 55.5f, 2.8f), new Vector3(15, 66, 3), new Vector3(24.5f, 76.5f, 3), new Vector3(37, 86.4f, 2.8f), new Vector3(97.5f, 69.5f, 2.2f), new Vector3(44.5f, 59.5f, 2.2f) };

        public override void BuildMap(MapBuilder b)
        {
            b.Size(120, 106, 45).Base(Surface.Silt, 0.3f).Dunes(0.36f, 17).Patches(Surface.Cracked, 12, 0.42f).Patches(Surface.Salt, 11, 0.36f, 1);
            b.Ellipse(V(64, 56), 29, 19, -1.7f, 10).Ellipse(V(91, 60), 11, 13, -1.6f, 8).Ellipse(V(36, 58), 5, 9, -1.4f, 8).Ellipse(V(84, 43), 9, 7, -1.6f, 8);
            b.Ellipse(V(67, 58.6f), 12.5f, 6.6f, 0.32f, 4.6f).Ellipse(TideHut, 5, 3.6f, 0.22f, 4.4f).Grade(Relief.Line(V(57, 58.5f), V(50, 59.5f), V(44, 61), V(38, 62)), new[] { 0.26f, 0.1f, 0.14f, 0.28f }, 4.6f, null, 4.6f).Grade(Relief.Line(V(78, 58.6f), V(83, 61), V(88, 63.4f), V(93, 65)), new[] { 0.2f, -0.2f, -0.22f, 0.15f }, 4.4f, null, 4);
            // Room for tracks: round the dome to the door, and past the dish to the ford. If the Sandpiper is lost, whoever is left has to get to both huts.
            b.Grade(Relief.Line(V(62, 67), V(58.4f, 63.4f), V(57, 58.5f)), new[] { 0.34f, 0.24f, 0.26f }, 4.4f, null, 3).Grade(Relief.Line(V(74, 54), V(80, 54.4f), V(82.6f, 58), V(85, 61.8f)), new[] { 0.3f, 0.12f, -0.12f, -0.2f }, 4.4f, null, 3);
            b.Highlands(6, 3.8f, 8).Scarp(Relief.Line(V(0, 92), V(12, 88), V(22, 94), V(34, 100)), 11, 3.4f).Scarp(Relief.Line(V(94, 104), V(104, 92), V(118, 84)), 13, 3.4f).Scarp(Relief.Line(V(88, 101), V(96, 94)), 8, 3);
            b.Grade(Causeway, new[] { 0.42f, 0.42f, 0.4f, 0.36f }, 5, Surface.Road, 3.4f).Road(Track, 4.4f, Surface.Silt, true);
            b.PaintPoly(new[] { V(45.5f, 84.6f), V(82.5f, 84.6f), V(82.5f, 98), V(45.5f, 98) }, Surface.Road).PaintPoly(new[] { V(66, 55), V(79, 55), V(79, 63), V(66, 63) }, Surface.Road).Water(0);
            b.Ellipse(V(6, 103), 13, 9, 3.6f, 7).Ellipse(V(114, 102), 12, 9, 3.6f, 7);

            // ---- the station ----
            b.Prop("survey_dome", Dome.x, Dome.y, 0, "dome").Prop("survey_station", 72.4f, 60, 0, "station").Prop("auth_dish", 78.2f, 57.2f).Prop("auth_crate", 68.6f, 55.6f).Prop("pier_piling", 57.6f, 55.2f).Prop("pier_piling", 59.4f, 53.8f).Prop("boat_small", 55.8f, 53.4f, 12).Prop("lamp_post", 68, 64.6f, 0, "isle");
            b.Prop("shack_c", Gauge.x - 1, Gauge.y + 2.6f, 0, "hut", 0).Prop("pier_piling", 36.4f, 60.4f).Prop("pier_piling", 37.8f, 59.4f).Prop("net_rack", 44.8f, 64.8f).Prop("boat_small", 34.4f, 58.4f, 70);
            b.Prop("shack_a", TideHut.x - 0.6f, TideHut.y + 2.4f, 0, "hut", 0).Prop("pier_piling", 87.4f, 67.2f).Prop("pier_piling", 100, 64.4f).Prop("crates", 98.8f, 66.4f).Prop("boat_small", 90.4f, 61.2f, 30);
            // ---- the north yard: a wall along the water with the causeway gate in it ----
            b.RowH("auth_wall_h", 44, 60, 84).RowH("auth_wall_h", 68, 84, 84).Prop("auth_wall_h", 62, 84, 0, "gate").Prop("auth_wall_h", 66, 84, 0, "gate").RowV("auth_wall_v", 44, 84, 88).RowV("auth_wall_v", 44, 93.6f, 97.6f).Prop("auth_wall_post", 44, 84).Prop("auth_wall_post", 60, 84).Prop("auth_wall_post", 68, 84).Prop("auth_wall_post", 84, 84).RowV("auth_wall_v", 84, 84, 96);
            b.Prop("auth_office", 55, 95.2f, 0, "yard").Prop("auth_bunker", 75, 95, 0, "yard").Prop("auth_toll_booth", 56.8f, 89.4f, 0, "winch").Prop("radio_mast", 81, 89).Prop("auth_crate", 46.3f, 86.6f).Prop("auth_crate", 46.2f, 95.8f).Prop("auth_crate", 71, 88.4f).Prop("auth_tank", 79.4f, 95.2f).Prop("decal_helipad", 74, 89.6f).Prop("auth_barrier", 48, 93.6f);
            // ---- south shore ----
            b.Prop("auth_substation", Substation.x, Substation.y, 0, "sub").Prop("auth_barrier", 74.6f, 18.8f).Prop("auth_barrier", 83.6f, 18.8f).Prop("auth_crate", 84.2f, 22);
            b.Prop("wreck_barge", 94.5f, 20, 0).Prop("wreck_trawler", 66, 19.4f).Prop("rock_c", 81, 13.6f).Prop("rock_b", 51, 15.6f).Prop("rock_a", 78.6f, 8.6f).Prop("wreck_tug", 40.5f, 20.6f).Prop("rock_a", 61, 13).Prop("rock_a", 91.4f, 13.4f).Prop("wreck_rowboat", 104, 19, 30).Prop("bones_leviathan", 110, 25);
            // ---- west shore ----
            b.Prop("wreck_rowboat", 19, 39.4f, 80).Prop("rock_c", 18.4f, 48.8f).Prop("rock_b", 14.6f, 56.4f).Prop("wreck_crane", 12.6f, 35.4f).Prop("rock_spire", 10, 61).Prop("rock_b", 21.4f, 66.2f).Prop("rock_a", 18.6f, 73.4f).Prop("rock_b", 31.6f, 84).Prop("shell_giant", 11, 72.5f).Prop("rock_a", 33.6f, 93.6f);
            // ---- lamps ----
            foreach (var y in new[] { 79f, 73f, 67.4f }) b.Prop("lamp_post", 61, y, 0, "cause").Prop("lamp_post", 67, y - 3, 0, "cause");
            b.Prop("auth_floodlight", 48, 96.8f, 0, "yardlamp").Prop("auth_floodlight", 70, 97, 0, "yardlamp");
            foreach (var r in Beds) for (int i = 0; i < 9; i++) { float a = i * 2.4f + r.x, d = r.z * 0.92f * Mathf.Sqrt((i + 0.35f) / 9); b.Prop("kelp_dry", r.x + Mathf.Cos(a) * d, r.y + Mathf.Sin(a) * d * 0.85f, i * 53); }
            b.Ruts(Track, 6, 1e4f, 0.5f); var keep = new[] { Track, Causeway }; b.Strew(new[] { "driftwood", "rock_a", "coral_a", "coral_b" }, V(60, 52), 66, 70, 4, keep, 3.6f).Strew(new[] { "coral_c", "coral_a", "driftwood" }, V(60, 12), 50, 24, 3, keep, 3.4f);
            for (int i = b.Map.Props.Count - 1; i >= 0; i--) { var p = b.Map.Props[i]; if (p.Id == "rock_a" || p.Id == "driftwood" || p.Id.StartsWith("coral")) if ((p.Pos - Landing).magnitude < 4 || (p.Pos - V(56.6f, 22.6f)).magnitude < 2.8f || (p.Pos - Winch).magnitude < 4.5f || (p.Pos - V(62.5f, 55)).magnitude < 5 || (p.Pos - V(58.6f, 63.4f)).magnitude < 3.6f || p.Pos.y > 83 && p.Pos.x > 43 && p.Pos.x < 85 || Vector2.Distance(p.Pos, TideHut) < 6 || Vector2.Distance(p.Pos, Gauge) < 6) b.Map.Props.RemoveAt(i); }

            b.Point("start", 108.5f, 13).Point("start1", Landing.x, Landing.y).Point("start2", Landing.x, Landing.y).Point("start3", 63, 54.6f).Point("start4", 42.4f, 60.4f);
            b.Zone("landing", Landing.x, Landing.y, 4).Zone("isle", 62.5f, 54.8f, 4).Zone("winch", Winch.x, Winch.y, 3.4f).Zone("out", Out.x, Out.y, 6).Zone("tidehut", TideHut.x, TideHut.y - 1.6f, 3.4f).Zone("gauge", Gauge.x + 1.4f, Gauge.y - 1.6f, 3.4f);
        }
    }
}
