using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public static partial class AudioDirector
    {
        // A line on screen becomes: squelch open, murmurs phrased by the punctuation of the text, squelch closed.
        static AudioSource _voice, _squelch;
        static AudioClip[] _cast; static string _speaker;
        static readonly float[] _phrase = new float[24]; static int _phrases, _phraseAt;
        static float _phraseLeft, _wait, _talkLeft, _duck, _duckHold, _pause; static int _lastClip = -1; static bool _onAir, _voicePaused;
        static readonly Dictionary<string, AudioClip[]> _voices = new Dictionary<string, AudioClip[]>();

        static AudioClip[] VoiceClips(string id)
        {
            if (_voices.TryGetValue(id, out var v)) return v;
            var l = new List<AudioClip>(6);
            for (int i = 1; i <= 8; i++) { var c = Resources.Load<AudioClip>("Audio/Sfx/voice_" + id + "_" + i); if (c == null) break; Ready(c); l.Add(c); }
            v = l.Count > 0 ? l.ToArray() : null; _voices[id] = v; return v;
        }

        static partial void VoiceImpl(string characterId, string text, float seconds)
        {
            if (!EnsureRunner()) return;
            _voice.Stop(); _phrases = _phraseAt = 0; _cast = null; _speaker = characterId;
            if (string.IsNullOrEmpty(characterId) || string.IsNullOrEmpty(text) || seconds <= 0) { CloseChannel(); return; }
            _cast = VoiceClips(characterId);
            // Talk for about as long as it takes to say the line, and always finish before the caption goes.
            float budget = Mathf.Max(.4f, Mathf.Min(seconds - .5f, text.Length * .058f)), perChar = budget / text.Length;
            int run = 0;
            for (int i = 0; i <= text.Length; i++)
            {
                bool end = i == text.Length, stop = end || text[i] == '.' || text[i] == '?' || text[i] == '!' || text[i] == ',' || text[i] == ':' || text[i] == ';';
                run++;
                if (stop && run > 6 && _phrases < _phrase.Length) { _phrase[_phrases++] = run * perChar; run = 0; }
            }
            if (_phrases == 0) _phrase[_phrases++] = budget;
            bool sameSpeakerStillOn = _onAir; _onAir = true; _duckHold = seconds; _talkLeft = seconds; _wait = .13f; _phraseLeft = _phrase[0];
            if (!sameSpeakerStillOn) Squelch("radio_on", characterId);
        }

        static void Squelch(string id, string who)
        {
            var s = Find(id); if (s.Clips == null) return; var c = s.Pick(); if (!Ready(c)) return;
            // Lyle has the only clean line in the Basin.
            _squelch.Stop(); _squelch.clip = c; _squelch.volume = RadioBus * (who == "lyle" ? .10f : .24f); _squelch.pitch = who == "dispatch" ? 1.12f : 1f; _squelch.Play();
        }
        static void CloseChannel() { if (!_onAir) return; _onAir = false; _duckHold = 0; Squelch("radio_off", _speaker); }
        static float RadioBus => Curve(SaveSystem.Data.Settings.Radio);

        static void TickRadio(float dt)
        {
            bool paused = Time.timeScale == 0;
            if (paused != _voicePaused) { _voicePaused = paused; if (paused) _voice.Pause(); else _voice.UnPause(); }
            float gdt = Time.deltaTime;
            if (_onAir && !paused)
            {
                _talkLeft -= gdt; _duckHold -= gdt; _wait -= gdt;
                if (_phraseAt < _phrases && _wait <= 0)
                {
                    if (_phraseLeft < .3f) { _phraseAt++; _wait = .17f; if (_phraseAt < _phrases) _phraseLeft = _phrase[_phraseAt] + Mathf.Max(0, _phraseLeft); }
                    else if (_cast != null)
                    {
                        // Pick the clip that fits the rest of the phrase best, avoiding an immediate repeat.
                        int best = -1; float bd = 1e9f;
                        for (int i = 0; i < _cast.Length; i++)
                        {
                            if (!Ready(_cast[i]) || i == _lastClip && _cast.Length > 1) continue;
                            float diff = Mathf.Abs(Mathf.Min(_phraseLeft, 1.5f) - _cast[i].length) + Random.value * .45f; if (diff < bd) { bd = diff; best = i; }
                        }
                        if (best >= 0)
                        {
                            _lastClip = best; var c = _cast[best]; float p = Mathf.Clamp(c.length / Mathf.Max(.3f, _phraseLeft), .95f, 1.07f) * Random.Range(.985f, 1.015f);
                            _voice.clip = c; _voice.pitch = p; _voice.volume = RadioBus * .62f; _voice.Play();
                            _wait = c.length / p + .02f; _phraseLeft -= _wait;
                            if (_speaker == "marshal") { _phraseAt = _phrases; }
                        }
                        else _wait = .1f;
                    }
                    else _phraseAt = _phrases;
                }
                if (_phraseAt >= _phrases && !_voice.isPlaying && _wait <= -.05f || _talkLeft <= 0) { if (_talkLeft <= 0) _voice.Stop(); CloseChannel(); }
            }
            if (_voice.isPlaying) _voice.volume = RadioBus * .62f;
            bool talk = _onAir && RadioBus > .02f;
            _duck = Mathf.MoveTowards(_duck, talk ? 1 : 0, dt / (talk ? .16f : .75f));
            _pause = Mathf.MoveTowards(_pause, paused ? 1 : 0, dt / .25f);
        }
    }
}
