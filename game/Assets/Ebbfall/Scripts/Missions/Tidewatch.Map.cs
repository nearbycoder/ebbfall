using UnityEngine;
using static Ebbfall.Relief;
using static Ebbfall.Lay;

namespace Ebbfall
{
    /// <summary>
    /// Corrigal's Light, 124 x 116. One knoll that never drowns, a shoulder of ground round it that nearly never does, four causeways, flats between
    /// them cut by creeks, and four islets with something worth fetching. Heights are chosen against the five marks of the tide board, so every mark
    /// is a different battlefield: 1 everything is ground, 2 the creeks fill, 3 the flats are a ford, 4 the causeways are a ford, 5 there is only the hill.
    /// </summary>
    public partial class Tidewatch
    {
        /// <summary>Sea level at marks 1 to 5 of the board.</summary>
        static readonly float[] Mark = { 0, -0.55f, -0.1f, 0.35f, 0.8f, 1.25f };
        const float Flat = 0.04f, Cause = 0.55f, Shoulder = 1.06f, Top = 2.05f; static readonly Vector2 Light = V(62, 61), Gauge = V(53.2f, 52.6f);
        static readonly Vector2[] North = Line(V(66, 117), V(62, 104), V(67, 92), V(64, 80), V(62, 70)), East = Line(V(125, 66), V(110, 61), V(97, 66), V(84, 60), V(72, 60)), South = Line(V(56, -1), V(62, 12), V(56, 26), V(61, 40), V(62, 51)), West = Line(V(-1, 50), V(14, 55), V(28, 49), V(42, 57), V(52, 60));
        static readonly Vector2[][] Roads = { North, East, South, West };
        struct Islet { public Vector2 At; public float Rx, Ry; } static readonly Islet[] Islets = { new Islet { At = V(95, 92), Rx = 12, Ry = 8.5f }, new Islet { At = V(27, 88), Rx = 11, Ry = 8.5f }, new Islet { At = V(27, 23), Rx = 12, Ry = 8 }, new Islet { At = V(96, 25), Rx = 11, Ry = 8.5f } };

        /// <summary>The pads, so that nothing grows on them and the mission can put them down. Name, kind (0 gun, 1 wall, 2 buoy), place, heading.</summary>
        static readonly (string, int, Vector2, float)[] Pad = { ("n gun", 0, V(69.6f, 75.4f), 80), ("e gun", 0, V(79.2f, 65.6f), 10), ("s gun", 0, V(67, 45.4f), 280), ("w gun", 0, V(45.6f, 62.4f), 190), ("n wall", 1, V(61.4f, 77), 90), ("e wall", 1, V(81, 58), 0), ("s wall", 1, V(57.6f, 44), 270), ("w wall", 1, V(44, 55.8f), 180), ("buoy", 2, V(62, 50.6f), 90), ("ship gun", 0, V(88.4f, 94.6f), 200), ("bone buoy", 2, V(24, 19.4f), 90), ("salt gun", 0, V(33.8f, 85.6f), 320) };
        /// <summary>Units from the edge of the atoll, which has no corners.</summary>
        static float Edge(Vector2 p) { const float R = 34; float x = Mathf.Min(p.x, 124 - p.x), y = Mathf.Min(p.y, 116 - p.y), e = Mathf.Min(x, y); if (x < R && y < R) e = Mathf.Min(e, R - new Vector2(R - x, R - y).magnitude); return e + Noise(p.x * 0.13f, p.y * 0.13f) * 6 + Noise(p.x * 0.05f + 3, p.y * 0.05f) * 5; }
        static float Noise(float x, float y) => Mathf.PerlinNoise(x, y) - 0.5f;
        /// <summary>0 at the centre of an oval, 1 on its edge, wobbling so nothing is a ring.</summary>
        static float Oval(Vector2 p, Vector2 c, float rx, float ry, float salt) { var d = new Vector2((p.x - c.x) / rx, (p.y - c.y) / ry); float a = Mathf.Atan2(d.y, d.x); return d.magnitude * (1 + 0.16f * Mathf.Sin(a * 3 + salt) + 0.10f * Mathf.Sin(a * 5 + salt * 2.3f)) + Noise(p.x * 0.35f + salt, p.y * 0.35f) * 0.14f; }

        public override void BuildMap(MapBuilder b)
        {
            b.Size(124, 116, 31).Base(Surface.Silt);
            b.EachVertex((p, h) => Flat + Noise(p.x * 0.07f, p.y * 0.07f) * 0.16f);
            // Creeks: they wander round the hill and out through the flats, and are the first thing to fill.
            var creeks = new[] { Line(V(80, 118), V(78, 98), V(84, 84), V(80, 74), V(90, 70)), Line(V(44, 118), V(48, 100), V(40, 86), V(46, 74), V(34, 66)), Line(V(80, -2), V(76, 16), V(84, 32), V(78, 44), V(92, 50), V(126, 46)), Line(V(40, -2), V(42, 14), V(34, 34), V(44, 44), V(30, 42), V(-2, 36)) }; foreach (var c in creeks) b.Grade(c, new[] { -0.5f, -0.46f, -0.52f }, 5.5f, null, 4);
            // The hill: shoulder, then top.
            b.EachVertex((p, h) => { float r = Oval(p, Light, 21, 18, 1.2f); if (r < 1.3f) h = Mathf.Lerp(Mathf.Max(h, Shoulder + (1 - r) * 0.14f), h, Mathf.SmoothStep(0, 1, (r - 1) / 0.3f)); float t = Oval(p, Light + V(0.5f, 1), 11.5f, 8.8f, 4); return t < 1.25f ? Mathf.Lerp(Top, h, Mathf.SmoothStep(0, 1, (t - 0.8f) / 0.45f)) : h; });
            for (int i = 0; i < 4; i++) { var s = Islets[i]; int k = i; b.EachVertex((p, h) => { float r = Oval(p, s.At, s.Rx, s.Ry, k * 1.7f); return r > 1.4f ? h : Mathf.Max(h, Mathf.Lerp(1.6f, h, Mathf.SmoothStep(0, 1, (r - 0.8f) / 0.6f))); }); }
            for (int i = 0; i < 4; i++) b.Grade(Roads[i], new[] { 0.62f, Cause, Cause - 0.04f, 0.66f, 1.5f }, 6.5f, i % 2 == 0 ? Surface.Road : (Surface?)null, 3.2f);
            // Ways up onto the islets from the nearest road, a little lower than the road itself.
            b.Grade(new[] { V(68, 90), V(80, 93), V(90, 92) }, new[] { 0.5f, 0.42f, 1.55f }, 5, null, 3).Grade(new[] { V(60, 98), V(46, 92), V(32, 88) }, new[] { 0.5f, 0.42f, 1.55f }, 5, null, 3).Grade(new[] { V(56, 22), V(44, 20), V(32, 23) }, new[] { 0.5f, 0.42f, 1.55f }, 5, null, 3).Grade(new[] { V(60, 14), V(78, 18), V(91, 24) }, new[] { 0.5f, 0.42f, 1.55f }, 5, null, 3);
            b.Scarp(new[] { V(17, 70), V(23, 73), V(29, 71) }, 3.5f, 1.7f).Scarp(new[] { V(104, 77), V(110, 74) }, 3.5f, 1.8f).Scarp(new[] { V(12, 36), V(18, 33) }, 3.5f, 1.6f).Scarp(new[] { V(108, 42), V(113, 38) }, 4, 1.9f).Scarp(new[] { V(86, 108), V(93, 106) }, 3.5f, 1.8f).Scarp(new[] { V(74, 6), V(80, 8) }, 3.5f, 1.7f);
            // The reef: a broken wall of old coral, open where the roads and the sea come through.
            b.EachVertex((p, h) => { float e = Edge(p); if (e > 7) return h; float gap = 99; foreach (var r in Roads) gap = Mathf.Min(gap, (p - r[0]).magnitude); float open = Mathf.SmoothStep(0, 1, (gap - 7 - Noise(p.x * 0.3f, p.y * 0.3f) * 5) / 2.2f); return Mathf.Max(h, Mathf.Lerp(h, 2.7f + Noise(p.x * 0.2f, p.y * 0.2f), open * Mathf.Clamp01((6.4f - e) / 1.5f))); });
            b.EachCell((p, s) => { float h = b.Map.HeightAt(p); if (Edge(p) < 8 && h > 1.4f) return Surface.Rock; if (s == Surface.Road) return s; return h > 1.5f ? Surface.Cracked : h > 0.95f ? Surface.Silt : h < -0.25f ? Surface.Silt : Noise(p.x * 0.09f + 7, p.y * 0.09f) > 0.06f ? Surface.Salt : s; });
            b.Water(Mark[2]).Point("start", 62, 54.5f).Point("light", Light.x, Light.y).Zone("hill", Light.x, Light.y - 5, 12);
            Dress(b);
        }

        void Dress(MapBuilder b)
        {
            b.Prop("light_tower", Light.x, Light.y + 1.5f, 0, "light").Prop("tide_gauge", Gauge.x, Gauge.y, 0, "gauge");
            // ---- Nan's yard: somebody has lived here for forty years
            b.Prop("water_tower", 53.4f, 66.2f).Prop("crates", 58, 66.8f).Prop("net_rack", 71.6f, 65.8f).Prop("boat_small", 72.8f, 55.8f, 0, "floater").Prop("barrel", 53.4f, 60.6f).Prop("barrel", 52.7f, 61.2f).Prop("barrel", 68.9f, 63.4f).Prop("lamp_post", 58.4f, 53.8f).Prop("lamp_post", 71.8f, 53.4f).Prop("lamp_post", 64.5f, 69.6f).Prop("flag_halyard", 59.3f, 69.4f).Prop("tyre_stack", 70.6f, 68.4f).Prop("driftwood", 49, 57.6f).Prop("fence_rope", 50.6f, 63).Prop("market_awning", 73.8f, 62.4f);
            b.Posts(North, "lamp_post", 17, 4, "road_lamp", false, 0.16f, 0.7f).Posts(East, "lamp_post", 17, 4, "road_lamp", false, 0.16f, 0.7f).Posts(South, "lamp_post", 17, -4, "road_lamp", false, 0.16f, 0.7f).Posts(West, "lamp_post", 17, 4, "road_lamp", false, 0.16f, 0.7f); foreach (var r in Roads) b.Ruts(r);
            // ---- north-east: the freighter that started the light. North-west: the salt works. South-west: the leviathan. South-east: a survey post nobody came back for.
            b.Prop("wreck_freighter_bow", 97, 95).Prop("wreck_crane", 88, 89.6f).Prop("crates", 100.5f, 88.4f).Prop("barrel", 92, 88).Prop("wreck_rowboat", 84, 98, 0, "floater");
            b.Prop("windmill", 25, 92).Prop("shack_b", 32, 91).Prop("shack_a", 20.5f, 88.6f).Prop("salt_pillar", 36.5f, 83.4f).Prop("salt_pillar", 17, 82).Prop("decal_salt_ring", 40, 82).Prop("crates", 27.5f, 86.6f);
            b.Prop("bones_leviathan", 27, 26).Prop("bones_rib", 38, 17.6f).Prop("bones_skull", 17.6f, 20.4f).Prop("shell_giant", 33.6f, 18.4f);
            b.Prop("survey_dome", 98, 28).Prop("radio_mast", 90.4f, 28.4f).Prop("survey_station", 103.4f, 21.4f).Prop("crates", 92.6f, 20);
            // ---- out on the flats
            b.Prop("wreck_trawler", 88, 77, 0, "floater_big").Prop("wreck_tug", 38, 74.6f, 0, "floater_big").Prop("wreck_barge", 80, 36, 0, "floater_big").Prop("wreck_submersible", 44, 33.4f).Prop("wreck_freighter_mid", 78, 104.5f).Prop("wreck_rowboat", 40, 48.6f, 0, "floater").Prop("boat_small", 104, 52, 0, "floater").Prop("rock_arch", 12, 64).Prop("rock_spire", 109, 82.4f).Prop("rock_spire", 21, 99).Prop("rock_spire", 105, 14.6f).Prop("rock_b", 50, 14.6f).Prop("pier_piling", 47, 45.6f).Prop("pier_piling", 49.4f, 42.8f).Prop("pier_piling", 45, 42.4f).Prop("pier_piling", 78.6f, 73.4f).Prop("pier_piling", 81, 76.6f).Prop("decal_salt_ring", 100, 74).Prop("decal_salt_ring", 22, 58.4f).Prop("decal_salt_ring", 70, 30);
            string[] flats = { "kelp_dry", "kelp_dry", "coral_a", "coral_b", "coral_c", "rock_a", "driftwood", "salt_pillar" }, top = { "kelp_dry", "rock_a", "rock_c" }; var off = new System.Collections.Generic.List<Vector2[]>(Roads); foreach (var p in Pad) off.Add(new[] { p.Item3, p.Item3 + V(0.1f, 0) }); b.Strew(flats, V(62, 58), 70, 150, 4.6f, off.ToArray(), 4.6f).Strew(top, Light, 18, 14, 4.4f, off.ToArray(), 4.8f);
        }
    }
}
