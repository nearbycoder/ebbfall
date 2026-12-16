#if !UNITY_WEBGL || UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Headless audio checks, off unless asked for on the command line (combine with the DevBoot flags and "-fps 0", which runs the
    /// game in real time; the audio clock does not follow the fixed frame step in batch mode):
    ///   -audiocapture FILE.wav   record exactly what the player would hear, without playing it on this machine
    ///   -audiotest               exercise every id, stem sync, ducking and voice limits; prints one AUDIOTEST line
    /// </summary>
    sealed class AudioSelfTest : MonoBehaviour
    {
        string _path; FileStream _out; long _bytes; int _channels, _rate; volatile bool _rec; readonly object _gate = new object();
        readonly float[] _ring = new float[1 << 19]; long _write, _read; byte[] _pcm = new byte[1 << 16];

        internal static void TryStart(GameObject ear)
        {
            var args = Environment.GetCommandLineArgs(); int c = Array.IndexOf(args, "-audiocapture"), t = Array.IndexOf(args, "-audiotest"); if (c < 0 && t < 0) return;
            var s = ear.AddComponent<AudioSelfTest>(); Application.targetFrameRate = 60;
            if (c >= 0 && c + 1 < args.Length)
            {
                AudioDirector.Muted = false; s._path = Path.GetFullPath(args[c + 1]); Directory.CreateDirectory(Path.GetDirectoryName(s._path)); s._rate = AudioSettings.outputSampleRate;
                s._out = File.Create(s._path); s._out.Write(new byte[44], 0, 44); s._rec = true;
            }
            if (t >= 0) s.StartCoroutine(s.Run());
        }

        // Audio thread: copy the finished mix, then silence it so a test run never makes a noise.
        void OnAudioFilterRead(float[] data, int channels)
        {
            if (_rec) lock (_gate) { _channels = channels; for (int i = 0; i < data.Length; i++) _ring[(int)((_write + i) & (_ring.Length - 1))] = data[i]; _write += data.Length; }
            Array.Clear(data, 0, data.Length);
        }

        void LateUpdate()
        {
            if (!_rec) return; int n = 0;
            lock (_gate) { if (_write - _read > _ring.Length) { Console.WriteLine("AUDIOCAPTURE lost samples in a long frame"); _read = _write - _ring.Length; } while (_read < _write && n < _pcm.Length - 1) { short v = (short)Mathf.Clamp(_ring[(int)(_read++ & (_ring.Length - 1))] * 32767f, -32768, 32767); _pcm[n++] = (byte)v; _pcm[n++] = (byte)(v >> 8); } }
            _out.Write(_pcm, 0, n); _bytes += n;
        }

        void OnApplicationQuit()
        {
            if (!_rec) return; _rec = false; _out.Seek(0, SeekOrigin.Begin); var w = new BinaryWriter(_out); var a = System.Text.Encoding.ASCII; int ch = Mathf.Max(1, _channels);
            w.Write(a.GetBytes("RIFF")); w.Write((uint)(36 + _bytes)); w.Write(a.GetBytes("WAVEfmt ")); w.Write(16); w.Write((short)1); w.Write((short)ch); w.Write(_rate);
            w.Write(_rate * ch * 2); w.Write((short)(ch * 2)); w.Write((short)16); w.Write(a.GetBytes("data")); w.Write((uint)_bytes); w.Close();
            Console.WriteLine($"AUDIOCAPTURE {_path} {_bytes / 2 / ch / (float)_rate:0.0}s at {_rate} Hz");
        }

        IEnumerator Run()
        {
            for (int i = 0; i < 30; i++) yield return null;
            yield return AudioDirector.SelfTest();
        }
    }

    public static partial class AudioDirector
    {
        internal static IEnumerator SelfTest()
        {
            int missing = 0; string names = "";
            void Need(bool ok, string id) { if (!ok) { missing++; names += id + " "; } }
            foreach (var kv in Defs) Need(Find(kv.Key).Clips != null, kv.Key);
            foreach (var w in WeaponCatalog.All.Values) Need(w.FireSfx == null || Find(w.FireSfx).Clips != null, w.FireSfx);
            foreach (var u in UnitCatalog.All.Values) Need(EngineClip(u.EngineSfx) != null, u.EngineSfx);
            foreach (var c in CharacterCatalog.All.Keys) Need(VoiceClips(c) != null && VoiceClips(c).Length == 6, "voice_" + c);
            foreach (var a in new[] { "amb_wind", "amb_storm", "amb_night", "amb_town", "amb_water", "amb_rain", "amb_machinery" }) Need(Resources.Load<AudioClip>("Audio/Sfx/" + a) != null, a);
            yield return null;

            // Every track starts, its stems match in length and stay in step while the blend moves.
            int worst = 0, unequal = 0, played = 0; long moved = 0; double dsp = AudioSettings.dspTime;
            foreach (var id in new[] { "title", "garage", "flats", "causeway", "storm", "pilings", "night", "thermals", "marrow", "flood", "finale", "ending" })
            {
                Music(id, .2f); float until = Clock + 6; var d = _decks[_deck];
                while (Clock < until && !(d.Id == id && d.Calm.isPlaying)) yield return null;
                if (!d.Calm.isPlaying) { Need(false, "music_" + id); continue; }
                played++; if (d.Combat.clip != null && d.Combat.clip.samples != d.Calm.clip.samples) unequal++;
                int from = d.Calm.timeSamples, off = int.MaxValue;   // the mixer may step between the two reads, so only an offset present in every frame is real
                for (int k = 0; k < 40; k++) { SetIntensity(k % 20 < 10 ? 1 : 0); off = Mathf.Min(off, Mathf.Abs(d.Drift)); yield return null; }
                worst = Mathf.Max(worst, off);
                moved += Mathf.Max(0, d.Calm.timeSamples - from);
            }
            dsp = AudioSettings.dspTime - dsp;
            SetIntensity(0);

            // Throw far more at the pool than it can hold.
            int peak = 0; var ids = new System.Collections.Generic.List<string>(Defs.Keys);
            for (int k = 0; k < 240; k++)
            {
                for (int j = 0; j < 6; j++) Play(ids[(k * 7 + j * 13) % ids.Count], Ear + new Vector2(Mathf.Sin(k + j) * 15, Mathf.Cos(k * 2) * 9));
                int n = 0; foreach (var c in _pool) if (c.Src.isPlaying) n++; peak = Mathf.Max(peak, n); yield return null;
            }
            Voice("oda", "Testing the long wire, one, two. If you can hear this, so can they.", 5); float duck = 0; for (int k = 0; k < 90; k++) { duck = Mathf.Max(duck, _duck); yield return null; }
            Console.WriteLine($"AUDIOTEST missing={missing} [{names.Trim()}] tracks={played}/12 unequalStems={unequal} worstDriftSamples={worst} musicSamplesPlayed={moved} dspSeconds={dsp:0.0} peakVoices={peak}/{PoolSize} duck={duck:0.00}");
        }
    }
}
#endif
