using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>
    /// Turns a plain web build into something any static host can serve fast: the data and code files are cut into pieces, gzipped, named after their
    /// contents and listed in index.html. The page (WebGLTemplates/Ebbfall) fetches the pieces side by side, unpacks them with the browser's own
    /// DecompressionStream and keeps them in its cache, so a second visit downloads nothing. The data exists twice, for computers and for phones
    /// (see WebTextures); a visitor fetches one of the two, and the code is the same for both.
    /// </summary>
    public static class WebPack
    {
        const int Piece = 12 << 20;                      // raw bytes per piece: small enough to load side by side and to stay far below the 100 MB file limit
        const string Mark = "/*PACK*/null";

        public static void Run(string dir, string phoneDir = null)
        {
            string build = Path.Combine(dir, "Build"), index = Path.Combine(dir, "index.html"), html = File.ReadAllText(index); int at = html.IndexOf(Mark, StringComparison.Ordinal);
            if (at < 0) { Debug.Log("BUILD web pack skipped: the template has no pack slot"); return; }
            string data = One(build, "*.data"), code = One(build, "*.wasm"); if (data == null || code == null) { Debug.LogError("BUILD web pack: no data or code file in " + build); return; }
            WebAudio.Shrink(data); var json = new StringBuilder("{"); long total = 0, raw = 0, small = 0, smallRaw = 0;
            json.Append("\"data\":").Append(Cut(data, build, Piece, ref total, ref raw));
            if (phoneDir != null)
            {
                // The data holds tables that belong to one particular build of the code. Both come out of the same scripts, so a difference means something went wrong.
                string from = Path.Combine(phoneDir, "Build"), phone = One(from, "*.data"); foreach (var f in new[] { "*.wasm", "*.framework.js" }) if (!File.ReadAllBytes(One(from, f)).AsSpan().SequenceEqual(File.ReadAllBytes(One(build, f)))) throw new Exception("the phone build has different code: " + f);
                WebAudio.Shrink(phone); json.Append(",\"phone\":").Append(Cut(phone, build, Piece, ref small, ref smallRaw));
            }
            long codeAt = total, codeRaw = raw; json.Append(",\"code\":").Append(Cut(code, build, int.MaxValue, ref total, ref raw)).Append('}'); small += total - codeAt; smallRaw += raw - codeRaw;
            // The two scripts keep their names, so a browser could pair yesterday's copy with today's code: their contents go into the address.
            using (var sha = SHA256.Create()) foreach (var f in new[] { One(build, "*.framework.js"), One(build, "*.loader.js") }) html = html.Replace(Path.GetFileName(f), Path.GetFileName(f) + "?" + BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(f)), 0, 4).Replace("-", "").ToLowerInvariant());
            File.WriteAllText(index, html.Replace(Mark, json.ToString())); File.Delete(data); File.Delete(code); if (phoneDir != null) Directory.Delete(phoneDir, true);
            // Pieces of an earlier build in the same folder would be published along with the new ones.
            string listed = json.ToString(); foreach (var f in Directory.GetFiles(build)) if (!f.EndsWith(".gzp")) { total += new FileInfo(f).Length; small += new FileInfo(f).Length; } else if (!listed.Contains(Path.GetFileName(f))) File.Delete(f);
            if (phoneDir != null) Debug.Log($"BUILD web pack for phones: {small / 1048576f:0.0} MB to download, {smallRaw / 1048576f:0.0} MB unpacked");
            Debug.Log($"BUILD web pack: {total / 1048576f:0.0} MB to download, {raw / 1048576f:0.0} MB unpacked, largest file {Directory.GetFiles(build).Max(f => new FileInfo(f).Length) / 1048576f:0.0} MB");
        }

        static string One(string dir, string pattern) => Directory.GetFiles(dir, pattern).FirstOrDefault();

        static string Cut(string file, string dir, int size, ref long total, ref long raw)
        {
            var all = File.ReadAllBytes(file); raw += all.Length; int n = (int)((all.LongLength + size - 1) / size); var made = new byte[n][];
            Parallel.For(0, n, i =>
            {
                using var m = new MemoryStream(); using (var z = new GZipStream(m, System.IO.Compression.CompressionLevel.SmallestSize, true)) z.Write(all, (int)((long)i * size), (int)Math.Min(size, all.Length - (long)i * size));
                made[i] = m.ToArray();
            });
            var names = new List<string>(); using var sha = SHA256.Create();
            for (int i = 0; i < n; i++)
            {
                string name = BitConverter.ToString(sha.ComputeHash(made[i]), 0, 8).Replace("-", "").ToLowerInvariant() + ".gzp"; File.WriteAllBytes(Path.Combine(dir, name), made[i]); total += made[i].Length;
                names.Add($"[\"{name}\",{made[i].Length},{Math.Min(size, all.Length - (long)i * size)}]");
            }
            return "[" + string.Join(",", names) + "]";
        }
    }
}
