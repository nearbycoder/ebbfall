using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>Where the megabytes go. Written next to every build as size-report.txt: totals by folder and kind, then the heaviest assets with their texture format.</summary>
    static class AssetReport
    {
        public static void Write(BuildReport r, string outPath, string tag = "")
        {
            var folder = new SortedDictionary<string, ulong>(); var kinds = new SortedDictionary<string, ulong>(); var each = new List<(string path, ulong size)>();
            foreach (var pack in r.packedAssets) foreach (var c in pack.contents)
            {
                string p = string.IsNullOrEmpty(c.sourceAssetPath) ? "(built in)" : c.sourceAssetPath; var parts = p.Split('/'); string f = p.Contains("/Resources/") ? string.Join("/", parts.Skip(3).Take(System.Math.Min(2, parts.Length - 4))) : string.Join("/", parts.Take(2));
                folder[f] = (folder.TryGetValue(f, out var a) ? a : 0) + c.packedSize; string k = c.type != null ? c.type.Name : "?"; kinds[k] = (kinds.TryGetValue(k, out var b) ? b : 0) + c.packedSize; each.Add((p, c.packedSize));
            }
            var s = new StringBuilder($"{r.summary.platform} total {r.summary.totalSize / 1048576f:0.0} MB in {r.summary.totalTime.TotalSeconds:0} s (asset sizes below are before the archive is compressed)\n\nBY FOLDER\n");
            foreach (var x in folder.OrderByDescending(x => x.Value)) s.AppendLine($"{x.Value / 1048576f,9:0.00} MB  {x.Key}"); s.AppendLine("\nBY KIND"); foreach (var x in kinds.OrderByDescending(x => x.Value)) s.AppendLine($"{x.Value / 1048576f,9:0.00} MB  {x.Key}");
            s.AppendLine("\nHEAVIEST"); foreach (var x in each.GroupBy(x => x.path).Select(g => (path: g.Key, size: (ulong)g.Sum(v => (long)v.size))).OrderByDescending(x => x.size).Take(90)) { var t = AssetDatabase.LoadAssetAtPath<Texture2D>(x.path); s.AppendLine($"{x.size / 1048576f,9:0.00} MB  {x.path}{(t != null ? $"  {t.width}x{t.height} {t.format} mips={t.mipmapCount}" : "")}"); }
            string dir = Path.GetDirectoryName(outPath.TrimEnd('/')); if (r.summary.platform is BuildTarget.StandaloneWindows64 or BuildTarget.StandaloneLinux64) dir = Path.GetDirectoryName(dir);      // beside the folder that ships, not in it
            Directory.CreateDirectory(dir); File.WriteAllText(Path.Combine(dir, $"size-report-{r.summary.platform}{tag}.txt"), s.ToString());
        }
    }
}
