using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Debug = UnityEngine.Debug;

namespace Ebbfall.EditorTools
{
    /// <summary>
    /// Unity's web sound is AAC that never goes below 96 kbit, even for one short mono click, and that was over a third of the download. This packs the same clips
    /// again with the encoder Unity itself uses on a Mac, at 64 kbit for music and beds and 48 for mono sounds. The score has next to nothing above 12 kHz, which is all that 64 kbit gives up. A clip keeps its place and its length in samples, so
    /// loops and layered music still line up; the bytes it no longer needs become an empty box that gzip squeezes to nothing.
    /// On a machine without afconvert the build is simply about 12 MB larger.
    /// </summary>
    static class WebAudio
    {
        const string Tool = "/usr/bin/afconvert"; static readonly byte[] Head = Encoding.ASCII.GetBytes("ftypmp42");

        public static void Shrink(string file)
        {
            if (!File.Exists(Tool)) { Debug.Log("BUILD web audio: no afconvert on this machine, sounds keep Unity's own size"); return; }
            var b = File.ReadAllBytes(file); var clips = Find(b); string dir = Path.GetFullPath(UnityEditor.FileUtil.GetUniqueTempPathInProject()); Directory.CreateDirectory(dir); long was = 0, now = 0; int kept = 0;
            Parallel.ForEach(clips, new ParallelOptions { MaxDegreeOfParallelism = Math.Max(2, Environment.ProcessorCount / 2) }, c =>
            {
                Interlocked.Add(ref was, c.size); var o = Encode(b, c.at, c.size, Path.Combine(dir, c.at.ToString())); int spare = o == null ? 0 : c.size - o.Length;
                if (o == null || spare < 8) { Interlocked.Increment(ref kept); Interlocked.Add(ref now, c.size); return; }
                Buffer.BlockCopy(o, 0, b, c.at, o.Length); Array.Clear(b, c.at + o.Length, spare); int p = c.at + o.Length; b[p] = (byte)(spare >> 24); b[p + 1] = (byte)(spare >> 16); b[p + 2] = (byte)(spare >> 8); b[p + 3] = (byte)spare; b[p + 4] = (byte)'f'; b[p + 5] = (byte)'r'; b[p + 6] = b[p + 7] = (byte)'e'; Interlocked.Add(ref now, o.Length);
            });
            Directory.Delete(dir, true); File.WriteAllBytes(file, b); Debug.Log($"BUILD web audio: {clips.Count} clips, {was / 1048576f:0.0} MB to {now / 1048576f:0.0} MB, {kept} left as they were");
        }

        static List<(int at, int size)> Find(byte[] b)
        {
            var l = new List<(int, int)>(); var s = b.AsSpan(); int from = 0;
            while (true)
            {
                int i = s.Slice(from).IndexOf(Head); if (i < 0) return l; int at = from + i - 4, q = at; bool whole = false;
                while (q + 8 <= b.Length) { int n = Big(b, q); if (n < 8 || q + (long)n > b.Length) break; string t = Encoding.ASCII.GetString(b, q + 4, 4); if (t != "ftyp" && t != "moov" && t != "free" && t != "mdat") break; q += n; if (t == "mdat") { whole = true; break; } }
                if (whole) { l.Add((at, q - at)); from = q; } else from += i + 8;
            }
        }
        static int Big(byte[] b, int i) => b[i] << 24 | b[i + 1] << 16 | b[i + 2] << 8 | b[i + 3];

        static byte[] Encode(byte[] b, int at, int size, string path)
        {
            // The sample description names the number of channels twenty bytes in.
            int d = b.AsSpan(at, size).IndexOf(Encoding.ASCII.GetBytes("mp4a")); bool mono = d > 0 && b[at + d + 21] == 1; string a = path + ".m4a", o = path + ".out.m4a";
            using (var f = File.Create(a)) f.Write(b, at, size);
            var info = new ProcessStartInfo(Tool) { UseShellExecute = false, RedirectStandardError = true, RedirectStandardOutput = true }; foreach (var x in new[] { "-f", "mp4f", "-d", "aac", "-b", mono ? "48000" : "64000", "-s", "2", "-q", "127", a, o }) info.ArgumentList.Add(x);
            using var p = Process.Start(info); p.StandardError.ReadToEnd(); p.WaitForExit(); if (p.ExitCode != 0 || !File.Exists(o)) return null; var r = File.ReadAllBytes(o); return r.Length > 8 && r.AsSpan(4, 8).SequenceEqual(Head) ? r : null;
        }
    }
}
