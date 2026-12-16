using System;
using System.Collections;
using System.Linq;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A bench for looking at effects in the real light: -mission sandbox -stage 9 -lab blast|guns|kill|flood|props [-labat x,y] [-ambience Name] with -look and -shotevery.
    /// Clears the field, then repeats the chosen scene round one spot. Never runs without the flag.
    /// </summary>
    public class FxLab : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot() { var mode = Arg("-lab"); if (mode == null) return; var l = new GameObject("FxLab").AddComponent<FxLab>(); DontDestroyOnLoad(l.gameObject); l.StartCoroutine(l.Run(mode)); }
        static string Arg(string name) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, name); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }
        static float F(string s) => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture);

        IEnumerator Run(string mode)
        {
            while (World.I == null || Battle.I == null) yield return null; yield return null; var at = new Vector2(32, 37); var s = Arg("-labat"); if (s != null) { var p = s.Split(','); at = new Vector2(F(p[0]), F(p[1])); }
            foreach (var u in Unit.All.ToArray()) { u.Invulnerable = u.HoldFire = u.Frozen = u.Untargetable = u.Hidden = true; u.Position = new Vector2(8, 88); }
            for (; World.I != null;)
            {
                switch (mode)
                {
                    case "blast": yield return new WaitForSeconds(0.5f); string[] b = { "explosion_small", "explosion_medium", "explosion_large", "explosion_boss" }; float[] x = { -14.5f, -10, -2.5f, 9.5f }; for (int i = 0; i < 4; i++) Fx.Play(b[i], at + new Vector2(x[i], -2)); yield return new WaitForSeconds(7); break;
                    case "guns":
                        string[] f = { "flash_small", "flash_medium", "flash_large", "flash_rocket", "flash_arc" }, h = { "impact_small", "impact_large", "impact_plate", "impact_dirt", "impact_arc", "flak_puff" };
                        for (int i = 0; i < f.Length; i++) Fx.Play(f[i], at + new Vector2(-12 + i * 5, 3), 20, 1, 0.8f); for (int i = 0; i < h.Length; i++) Fx.Play(h[i], at + new Vector2(-12 + i * 4.5f, -3), 200, 1, 0.2f); yield return new WaitForSeconds(0.8f); break;
                    case "kill": case "flood":
                        string[] ids = { "assessor", "collector", "kestrel", "tanker", "auditor", "hauler", "bulwark", "bailiff" }; var row = new Unit[ids.Length];
                        for (int i = 0; i < ids.Length; i++) { row[i] = Unit.Spawn(ids[i], at + new Vector2((i % 4 - 1.5f) * 7, (0.5f - i / 4) * 7), 30 + i * 47, UnitCatalog.Get(ids[i]).Team, "lab"); row[i].HoldFire = row[i].Frozen = true; }
                        yield return new WaitForSeconds(1); for (int i = 0; i < row.Length; i++) { if (row[i] != null && row[i].Alive) row[i].Kill(new DamageInfo { Amount = 60, Direction = Proj.Dir(60 + i * 20), Point = row[i].Pos }); yield return new WaitForSeconds(0.35f); }
                        yield return new WaitForSeconds(4); if (mode == "flood") { World.I.RaiseWater(World.I.Map.HeightAt(at) + 1.3f, 22); yield return new WaitForSeconds(60); } else yield return new WaitForSeconds(6); break;
                    case "props":
                        string[] q = { "barrel", "crates", "shack_a", "shack_b", "boat_small", "auth_toll_booth", "auth_crate", "auth_barrier", "wreck_rowboat", "market_awning" }; int n = 0; foreach (var id in q) { if (Resources.Load<Texture2D>("Art/Props/" + id) == null) continue; World.I.SpawnProp(id, at + new Vector2((n % 5 - 2) * 6, (0.5f - n / 5) * 7), 15); n++; }
                        yield return new WaitForSeconds(1); foreach (var p in World.I.AllProps.ToArray()) if ((p.Position - at).sqrMagnitude < 400) { p.TakeDamage(new DamageInfo { Amount = 9999, Direction = Vector2.right, Point = p.Position, Kind = DamageKind.Explosive }); yield return new WaitForSeconds(0.2f); } yield return new WaitForSeconds(12); break;
                    default: yield break;
                }
            }
        }
    }
}
