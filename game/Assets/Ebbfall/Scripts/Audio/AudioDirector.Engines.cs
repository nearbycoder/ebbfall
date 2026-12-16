using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public static partial class AudioDirector
    {
        const int EngineVoices = 6;
        sealed class EngineSlot { public AudioSource Src; public EngineLoop Loop, Next; public float Fade; }
        static readonly List<EngineLoop> _engines = new List<EngineLoop>(48);
        static readonly Dictionary<string, AudioClip> _engineClips = new Dictionary<string, AudioClip>();
        static EngineSlot[] _slots; static float _nextPick;

        /// <summary>
        /// Give a unit an engine note that follows its speed and throttle. Called for every spawned unit already; calling it again is harmless.
        /// Returns null for things that do not move.
        /// </summary>
        public static EngineLoop AttachEngine(Unit u)
        {
            if (u == null || u.Def == null || u.Def.Move == MoveKind.Static || string.IsNullOrEmpty(u.Def.EngineSfx)) return null;
            if (u.TryGetComponent<EngineLoop>(out var e)) return e;
            e = u.gameObject.AddComponent<EngineLoop>(); e.Init(u); return e;
        }
        internal static void Register(EngineLoop e) { if (!_engines.Contains(e)) _engines.Add(e); }
        internal static void Unregister(EngineLoop e) => _engines.Remove(e);

        static AudioClip EngineClip(string id)
        {
            if (_engineClips.TryGetValue(id, out var c)) return c;
            c = Resources.Load<AudioClip>("Audio/Sfx/" + id); if (c == null) Debug.LogWarning("Audio: no engine called '" + id + "'"); _engineClips[id] = c; return c;
        }

        static void TickEngines(float dt)
        {
            float gdt = Time.deltaTime;
            for (int i = _engines.Count - 1; i >= 0; i--)
            {
                var e = _engines[i]; if (e == null || e.Unit == null) { _engines.RemoveAt(i); continue; }
                if (gdt > 0) e.Tick(gdt);
                bool boss = e.Unit.Def.IsBoss, mine = e.Unit.IsPlayerControlled;
                float a = Attenuate(e.Unit.Position, boss ? 12 : 5, boss ? 60 : 30, out e.Pan);
                e.Audible = e.Unit.Alive ? a * e.Gain * (boss ? 1.5f : mine ? 1.1f : .7f) : 0;
            }
            if (Clock >= _nextPick) { _nextPick = Clock + .18f; AssignEngines(); }

            float bus = _sfxBus * .40f * Mathf.Lerp(1, 0, _pause);
            for (int s = 0; s < _slots.Length; s++)
            {
                var sl = _slots[s]; bool live = sl.Loop != null && sl.Next == sl.Loop;
                sl.Fade = Mathf.MoveTowards(sl.Fade, live ? 1 : 0, dt / (live ? .35f : .18f));
                if (!live && sl.Fade <= 0)
                {
                    if (sl.Src.isPlaying) sl.Src.Stop();
                    if (sl.Loop != null) sl.Loop.Slot = -1;
                    sl.Loop = sl.Next; if (sl.Loop == null) continue;
                    sl.Loop.Slot = s; var c = EngineClip(sl.Loop.ClipId); if (!Ready(c)) { sl.Loop.Slot = -1; sl.Loop = sl.Next = null; continue; }
                    sl.Src.clip = c; sl.Src.loop = true; sl.Src.volume = 0; sl.Src.time = Random.Range(0, c.length * .95f); sl.Src.Play();
                }
                if (sl.Loop == null) { if (sl.Src.isPlaying) sl.Src.volume = Mathf.Max(0, sl.Src.volume - dt * 4); continue; }
                sl.Src.volume = Mathf.Min(1, sl.Loop.Audible * sl.Fade * bus); sl.Src.pitch = Mathf.Clamp(sl.Loop.Pitch, .7f, 1.5f); sl.Src.panStereo = sl.Loop.Pan;
            }
        }

        /// <summary>Hand the six channels to the six most audible engines. Current holders get a small bonus so channels do not flap.</summary>
        static void AssignEngines()
        {
            for (int s = 0; s < _slots.Length; s++) { var l = _slots[s].Loop; if (l == null || l.Audible < .01f) _slots[s].Next = null; }
            for (int s = 0; s < _slots.Length; s++)
            {
                // Find the loudest engine that nobody is playing yet.
                EngineLoop best = null; float ba = .02f;
                for (int i = 0; i < _engines.Count; i++) { var e = _engines[i]; if (e.Audible > ba && !Claimed(e)) { ba = e.Audible; best = e; } }
                if (best == null) return;
                int weak = -1; float wa = float.MaxValue;
                for (int k = 0; k < _slots.Length; k++) { float a = _slots[k].Next == null ? 0 : _slots[k].Next.Audible * 1.25f; if (a < wa) { wa = a; weak = k; } }
                if (ba <= wa) return;
                _slots[weak].Next = best;
            }
        }
        static bool Claimed(EngineLoop e) { for (int k = 0; k < _slots.Length; k++) if (_slots[k].Next == e) return true; return false; }
    }
}
