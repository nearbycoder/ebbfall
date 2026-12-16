#if !UNITY_WEBGL || UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Photographs the long strip of seabed that the website is painted on, with the game's own terrain, props and light.
    /// Run a dev player with: -batchmode -siteground DIR. Writes ground_00.png, ground_01.png ... from top to bottom (40 x 10 units each, 64 px per unit).
    /// Positions below are written as (x, s): s counts downwards from the top of the page, like the page itself.
    /// </summary>
    public class SiteGround : MonoBehaviour
    {
        const int W = 72, H = 240, Tall = 224, Wide = 40, Strip = 8, Px = 64; const float Left = 16;
        static string _dir;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, "-siteground"); if (i < 0 || i + 1 >= a.Length) return;
            _dir = a[i + 1]; new GameObject("SiteGround").AddComponent<SiteGround>();
        }

        static Vector2 P(float x, float s) => new Vector2(Left + x, H - 8 - s);
        static Vector2[] L(params float[] v) { var r = new Vector2[v.Length / 2]; for (int i = 0; i < r.Length; i++) r[i] = P(v[i * 2], v[i * 2 + 1]); return r; }
        static void Put(MapBuilder b, string id, float x, float s, int variant = -1, float rot = 0) { var p = P(x, s); b.Prop(id, p.x, p.y, rot, null, variant); }
        static void Salt(MapBuilder b, float x, float s, float rx, float ry) { var c = P(x, s); b.EachCell((p, cur) => { float dx = (p.x - c.x) / rx, dy = (p.y - c.y) / ry, d = Mathf.Sqrt(dx * dx + dy * dy) + (Mathf.PerlinNoise(p.x * .21f + 3, p.y * .21f) - .5f) * .55f; return d < 1 && cur != Surface.Road && cur != Surface.Deck ? Surface.Salt : cur; }); }

        static MapData Build()
        {
            var b = new MapBuilder(); var road = L(21, -8, 20, 4, 18, 14, 22, 26, 17, 36, 22, 45, 17, 54, 22.5f, 63, 17.5f, 72, 22, 81, 20, 90, 20, 104, 25, 113, 27.5f, 122, 25, 133, 31, 141, 34.5f, 149, 34.5f, 160, 29, 167.5f, 21, 172, 20, 182, 20, 192, 20, 232);
            b.Size(W, H, 2031).Base(Surface.Silt).Dunes(0.42f, 13).Patches(Surface.Cracked, 10, 0.34f, 3).Patches(Surface.Salt, 12, 0.30f, 5);
            // the pit Old Marrow has eaten
            b.Ellipse(P(12.5f, 121), 13, 9.5f, -0.30f, 1.1f).Ellipse(P(11.5f, 121), 11, 7.4f, -0.82f, 0.9f).EachCell((p, cur) => { float dx = (p.x - Left - 12) / 12.4f, dy = (H - 8 - p.y - 121) / 8.6f; return dx * dx + dy * dy < 1 && cur != Surface.Road ? Surface.Rock : cur; });
            // pools by the road, and then the shore
            b.Ellipse(P(5, 34), 5, 3.2f, -1.4f, 4).Ellipse(P(35, 70), 4.6f, 3.4f, -1.4f, 4).Ellipse(P(3, 158), 5, 3, -1.3f, 4);
            b.EachVertex((p, h) => { float s = H - 8 - p.y, t = Mathf.Clamp01((s - 190 - Mathf.Sin(p.x * .17f) * 2.2f - Mathf.Sin(p.x * .43f + 1) * .9f) / 18f); return h - t * t * (3 - 2 * t) * 3.4f; });
            b.Water(-0.95f).Road(road, 4.6f);
            // quiet pale ground where the words go
            Salt(b, 30, 22, 9, 5); Salt(b, 28, 40, 8, 4); Salt(b, 10, 49, 8, 4); Salt(b, 29, 58, 8, 4); Salt(b, 9, 67, 8, 4); Salt(b, 30, 76, 8, 4); Salt(b, 10, 85, 8, 4); Salt(b, 30, 101, 8, 5); Salt(b, 12, 134, 9, 5); Salt(b, 18, 147, 15, 6); Salt(b, 18, 159, 15, 11); Salt(b, 20, 177, 15, 6);

            Put(b, "wreck_freighter_bow", 5, 20); Put(b, "wreck_rowboat", 13.5f, 27); Put(b, "bones_leviathan", 33, 31);
            Put(b, "wreck_trawler", 4, 41); Put(b, "wreck_crane", 36, 49); Put(b, "wreck_tug", 4, 58.5f); Put(b, "water_tower", 37, 64); Put(b, "wreck_barge", 5, 76.5f); Put(b, "windmill", 37, 84);
            // the toll wall
            for (float x = 2; x <= 14; x += 4) Put(b, "auth_wall_h", x, 92); for (float x = 26; x <= 38; x += 4) Put(b, "auth_wall_h", x, 92);
            Put(b, "auth_wall_post", 16.4f, 92); Put(b, "auth_wall_post", 23.7f, 92); Put(b, "auth_floodlight", 13, 95); Put(b, "auth_floodlight", 27.5f, 95.5f); Put(b, "auth_office", 6, 99); Put(b, "auth_pylon", 2.5f, 106); Put(b, "auth_pylon", 38, 108); Put(b, "auth_tank", 37, 97); Put(b, "decal_cordon_mark", 20, 97);
            Put(b, "sandbags", 14, 88.6f); Put(b, "sandbags", 26.4f, 87.2f);
            Put(b, "rock_spire", 37, 115); Put(b, "rock_arch", 35, 135); Put(b, "wreck_submersible", 4, 142);
            // the last houses before the water
            Put(b, "shack_a", 2, 174); Put(b, "shack_b", 38.5f, 172); Put(b, "lamp_post", 14.5f, 186); Put(b, "lamp_post", 25.5f, 185); Put(b, "net_rack", 34, 179.5f); Put(b, "boat_small", 12, 192); Put(b, "boat_small", 31, 191, 1); Put(b, "pier_piling", 27, 195); Put(b, "pier_piling", 29, 196.5f); Put(b, "pier_piling", 10, 197); Put(b, "flag_halyard", 26, 188);
            Put(b, "decal_tracks", 9, 30); Put(b, "decal_crater", 31, 112); Put(b, "decal_scorch", 28, 94); Put(b, "decal_salt_ring", 12, 110); Put(b, "decal_oil", 25, 49); Put(b, "decal_crater", 30, 88);
            string[] low = { "driftwood", "kelp_dry", "coral_a", "coral_b", "rock_c", "shell_giant" }, rocks = { "rock_a", "rock_b", "rock_c", "rock_spire", "salt_pillar" };
            for (float s = 14; s < 188; s += 9) { foreach (float x in new[] { -4f, 3f, 37f, 44f }) { var c = P(x, s); b.Scatter(rocks, c, 5, 2, 5); b.Scatter(low, c, 6, 3, 3); } }
            return b.Map;
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(_dir); yield return null; yield return null;
            if (UiRoot.I != null) UiRoot.I.gameObject.SetActive(false);
            var world = World.Create(Build(), new Ambience { GlobalLight = new Color(1f, 0.93f, 0.83f), LightIntensity = 1.02f, Dust = 0, Fog = 0, Bloom = 0, Vignette = 0, Wind = new Vector2(1.2f, -0.3f) });
            foreach (var g in world.GetComponentsInChildren<GullFlock>(true)) g.gameObject.SetActive(false);
            var cam = new GameObject("SiteCamera").AddComponent<Camera>(); cam.orthographic = true; cam.orthographicSize = Strip * 0.5f; cam.aspect = (float)Wide / Strip; cam.nearClipPlane = -50; cam.farClipPlane = 50; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Palette.Deep; cam.enabled = false; cam.GetUniversalAdditionalCameraData().renderPostProcessing = false;
            var rt = new RenderTexture(Wide * Px, Strip * Px, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 1 }; cam.targetTexture = rt; var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            for (int i = 0; i < 30; i++) yield return null;
            Time.timeScale = 0;   // one still sea across every strip
            for (int i = 0, s = 0; s < Tall; i++, s += Strip)
            {
                var c = P(Wide * 0.5f, s + Strip * 0.5f); cam.transform.position = new Vector3(c.x, c.y, 0); yield return null; cam.Render(); yield return new WaitForEndOfFrame(); cam.Render();
                RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); tex.Apply(); RenderTexture.active = null; File.WriteAllBytes(Path.Combine(_dir, $"ground_{i:00}.png"), tex.EncodeToPNG());
            }
            Debug.Log("SITEGROUND done"); Application.Quit(0);
        }
    }
}
#endif
