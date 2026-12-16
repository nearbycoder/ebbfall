using UnityEngine;

namespace Ebbfall
{
    public static partial class AudioDirector
    {
        const int PoolSize = 18;                     // plus 6 engine loops: 24 battlefield voices at most

        sealed class Channel { public AudioSource Src; public Sound Sound; public float Gain; public float StartedAt, Length; public bool Ui; }
        static Channel[] _pool;
        static float _sfxBus = 1, _uiBus = 1, _appliedSfx = -1, _appliedUi = -1;

        /// <summary>Centre of hearing: wherever the camera looks, not where the rig is.</summary>
        static Vector2 Ear => CameraRig.I != null ? (Vector2)CameraRig.I.transform.position : Vector2.zero;
        static float Zoom => CameraRig.I != null && CameraRig.I.Cam != null ? Mathf.Clamp(CameraRig.I.Cam.orthographicSize / 10.5f, .8f, 2f) : 1f;

        static float Attenuate(Vector2 pos, float near, float range, out float pan)
        {
            if (CameraRig.I == null) { pan = 0; return 1; }
            var d = pos - Ear; float zoom = Zoom, dist = d.magnitude / zoom;
            pan = Mathf.Clamp(d.x / (21f * zoom), -1, 1) * .62f;
            if (dist <= near) return 1;
            float k = 1 - (dist - near) / Mathf.Max(1, range - near); return k <= 0 ? 0 : k * k;
        }

        static partial void PlayImpl(string id, Vector2 pos, float volume, float pitchJitter)
        {
            if (string.IsNullOrEmpty(id) || !EnsureRunner()) return;
            var s = Find(id); if (s.Clips == null) return;
            float a = Attenuate(pos, s.Def.Near, s.Def.Range, out float pan);
            if (s.Def.Heat > 0) NoteCombat(pos, s.Def.Heat);
            float g = s.Def.Volume * volume * a; if (g < .012f) return;
            Start(s, g, pan, 1 + Random.Range(-pitchJitter, pitchJitter), false);
        }

        static partial void PlayUiImpl(string id, float volume)
        {
            if (string.IsNullOrEmpty(id) || !EnsureRunner()) return;
            var s = Find(id); if (s.Clips == null) return;
            Start(s, s.Def.Volume * volume, 0, 1, true);
        }

        static void Start(Sound s, float gain, float pan, float pitch, bool ui)
        {
            float now = Clock;
            if (now < s.NextAt) return;
            var clip = s.Pick(); if (!Ready(clip)) return;

            // One pass over the pool: a free channel, the quietest instance of this id, the least important voice, and how busy it is.
            Channel free = null, same = null, weakest = null; int count = 0; float crowd = 0, sameScore = float.MaxValue, weakScore = float.MaxValue;
            for (int i = 0; i < _pool.Length; i++)
            {
                var c = _pool[i];
                if (c.Sound == null || !c.Src.isPlaying) { c.Sound = null; if (free == null) free = c; continue; }
                float age = now - c.StartedAt, left = Mathf.Clamp01(1 - age / Mathf.Max(.05f, c.Length));
                crowd += c.Gain * left;
                float loud = c.Gain * (.25f + left);
                if (c.Sound == s) { count++; if (loud < sameScore) { sameScore = loud; same = c; } }
                float score = c.Sound.Def.Priority * 10 + loud; if (score < weakScore) { weakScore = score; weakest = c; }
            }
            Channel ch;
            if (count >= s.Def.MaxVoices) { if (same == null || sameScore > gain * 1.1f) return; ch = same; }
            else if (free != null) ch = free;
            else { if (weakScore > s.Def.Priority * 10 + gain * 1.25f) return; ch = weakest; }

            s.NextAt = now + s.Def.Gap;
            // Fifty guns at once should sound dense, not clipped.
            if (!ui) gain /= 1 + .11f * Mathf.Max(0, crowd - 1.2f);
            ch.Sound = s; ch.Gain = gain; ch.StartedAt = now; ch.Length = clip.length; ch.Ui = ui;
            var src = ch.Src; src.Stop(); src.clip = clip; src.pitch = Mathf.Clamp(pitch, .5f, 2f); src.panStereo = pan; src.priority = Mathf.Clamp(128 - s.Def.Priority * 8, 20, 200);
            src.volume = gain * (ui ? _uiBus : _sfxBus); src.Play();
        }

        static void TickPool()
        {
            if (Mathf.Abs(_sfxBus - _appliedSfx) < .004f && Mathf.Abs(_uiBus - _appliedUi) < .004f) return;
            _appliedSfx = _sfxBus; _appliedUi = _uiBus;
            for (int i = 0; i < _pool.Length; i++) { var c = _pool[i]; if (c.Sound != null) c.Src.volume = c.Gain * (c.Ui ? _uiBus : _sfxBus); }
        }

        static void StopBattlefield()
        {
            if (_pool == null) return;
            foreach (var c in _pool) if (c.Sound != null && !c.Ui) { c.Src.Stop(); c.Sound = null; }
        }
    }
}
