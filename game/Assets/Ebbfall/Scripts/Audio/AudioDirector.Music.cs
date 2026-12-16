using UnityEngine;

namespace Ebbfall
{
    public static partial class AudioDirector
    {
        /// <summary>
        /// One music deck: a calm stem and an optional combat stem started on the same audio-clock tick. Two decks crossfade.
        /// </summary>
        sealed class Deck
        {
            public AudioSource Calm, Combat; public string Id;
            public float Fade, FadeTo, FadeRate = 1;
            ResourceRequest _a, _b, _single; bool _waiting; AudioClip _ca, _cb;
            public bool Busy => Id != null;

            public void Begin(string id, float fade)
            {
                Clear(); Id = id; Fade = 0; FadeTo = 1; FadeRate = 1 / Mathf.Max(.05f, fade); _waiting = true;
                _a = Resources.LoadAsync<AudioClip>("Audio/Music/" + id + "_calm"); _b = Resources.LoadAsync<AudioClip>("Audio/Music/" + id + "_combat"); _single = null;
            }
            public void Release(float fade) { FadeTo = 0; FadeRate = 1 / Mathf.Max(.05f, fade); if (_waiting) Clear(); }
            public void Clear()
            {
                Calm.Stop(); Combat.Stop(); Calm.clip = Combat.clip = null;
                if (_ca != null) Resources.UnloadAsset(_ca); if (_cb != null) Resources.UnloadAsset(_cb);
                _ca = _cb = null; _a = _b = _single = null; Id = null; _waiting = false; Fade = FadeTo = 0;
            }
            public void Tick(float dt, float calm, float combat)
            {
                if (Id == null) return;
                if (_waiting) { Poll(); return; }
                Fade = Mathf.MoveTowards(Fade, FadeTo, FadeRate * dt);
                if (Fade <= 0 && FadeTo <= 0) { Clear(); return; }
                float f = Mathf.Sin(Fade * Mathf.PI * .5f);
                // Never quite zero: a silent voice may be virtualised by the mixer and come back a buffer late, out of step with its twin.
                Set(Calm, f * (_cb == null ? Mathf.Max(calm, combat) : calm)); if (_cb != null) Set(Combat, f * combat);
            }
            static void Set(AudioSource s, float v) { v = Mathf.Max(.0025f, v); if (Mathf.Abs(s.volume - v) > .001f) s.volume = v; }
            void Poll()
            {
                if (_single != null) { if (!_single.isDone) return; _ca = _single.asset as AudioClip; }
                else
                {
                    if (!_a.isDone || !_b.isDone) return;
                    if (_ca == null) { _ca = _a.asset as AudioClip; _cb = _b.asset as AudioClip; }
                    if (_ca == null) { _single = Resources.LoadAsync<AudioClip>("Audio/Music/" + Id); return; }
                }
                if (_ca == null) { Debug.LogWarning("Audio: no music called '" + Id + "'"); string id = Id; Clear(); Id = id; return; }
                if (!Ready(_ca) | (_cb != null && !Ready(_cb))) { if (_ca.loadState == AudioDataLoadState.Failed) Clear(); return; }
                _waiting = false; double at = AudioSettings.dspTime + .12;
                Calm.clip = _ca; Calm.loop = true; Calm.volume = .0025f; Calm.PlayScheduled(at);
                if (_cb != null) { Combat.clip = _cb; Combat.loop = true; Combat.volume = .0025f; Combat.PlayScheduled(at); }
            }
            public int Drift => Calm.isPlaying && Combat.isPlaying && Calm.clip != null && Combat.clip != null ? Calm.timeSamples - Combat.timeSamples : 0;
        }

        static readonly Deck[] _decks = new Deck[2]; static int _deck;
        static string _musicId;
        static float _script, _heat, _heatHold, _mix, _bossFloor, _alarmFloor, _dim = 1, _dimUntil, _room = 1;
        static string _lastWorldMusic, _lastWorldAmbient;

        static partial void MusicImpl(string id, float fade)
        {
            if (!EnsureRunner()) return;
            if (string.IsNullOrEmpty(id)) { _musicId = null; _decks[0].Release(fade); _decks[1].Release(fade); return; }
            if (id == _musicId) return;
            _musicId = id;
            if (_decks[1 - _deck].Id == id && _decks[1 - _deck].FadeTo <= 0 && _decks[1 - _deck].Fade > 0)
            {   // asked to go straight back to the track that is still fading out
                _decks[_deck].Release(fade); _deck = 1 - _deck; _decks[_deck].FadeTo = 1; _decks[_deck].FadeRate = 1 / Mathf.Max(.05f, fade); return;
            }
            _decks[_deck].Release(fade); _deck = 1 - _deck; _decks[_deck].Begin(id, _decks[1 - _deck].Busy ? fade : Mathf.Min(fade, .6f));
        }

        static partial void IntensityImpl(float v) { EnsureRunner(); _script = Mathf.Clamp01(v); }

        /// <summary>Current blend between the calm and combat stems, 0..1, after smoothing.</summary>
        public static float Intensity => _mix;

        /// <summary>Something violent happened at pos. Only counts if it is close enough to matter to the player.</summary>
        static void NoteCombat(Vector2 pos, float heat)
        {
            var s = SquadController.I; var a = s != null ? s.Active : null; if (a == null) return;
            float d = (a.Position - pos).magnitude; if (d > 30) return;
            _heat = Mathf.Min(1.15f, _heat + heat * Mathf.Clamp01(1.5f - d / 30f)); _heatHold = 2.2f;
        }

        static void TickMusic(float dt)
        {
            if (_heatHold > 0) _heatHold -= Time.deltaTime; else _heat = Mathf.Max(0, _heat - Time.deltaTime / 7f);
            float target = Mathf.Max(_script, Mathf.Clamp01(_heat * 1.15f), _bossFloor, _alarmFloor);
            float rate = target > _mix ? 1.5f : 3.6f; _mix = Mathf.Lerp(_mix, target, 1 - Mathf.Exp(-dt / rate)); if (Mathf.Abs(_mix - target) < .004f) _mix = target;
            _dim = Mathf.MoveTowards(_dim, Clock < _dimUntil ? .22f : 1f, dt * 1.6f);
            // Out in the Basin the score makes room for guns and engines; in the menus it has the room to itself.
            _room = Mathf.MoveTowards(_room, World.I != null ? .85f : 1f, dt * .2f);
            float bus = Mathf.Pow(Mathf.Clamp01(SaveSystem.Data.Settings.Music), 1.15f) * _room * _dim * Mathf.Lerp(1, .52f, _duck) * Mathf.Lerp(1, .55f, _pause);
            float hot = Mathf.SmoothStep(0, 1, _mix);
            float calm = bus * Mathf.Lerp(1, .6f, hot), combat = bus * hot;
            _decks[0].Tick(dt, calm, combat); _decks[1].Tick(dt, calm, combat);

            // Missions change weather through World.FadeAmbience; follow the sound ids that travel with it.
            var w = World.I; if (w == null || w.Ambience == null) { _lastWorldMusic = _lastWorldAmbient = null; return; }
            var am = w.Ambience;
            if (_lastWorldMusic != null && am.MusicId != _lastWorldMusic) Music(am.MusicId, 3f);
            if (_lastWorldAmbient != null && am.AmbientLoop != _lastWorldAmbient) Ambient(am.AmbientLoop);
            _lastWorldMusic = am.MusicId; _lastWorldAmbient = am.AmbientLoop;
        }

        // ---- ambience: one main bed that crossfades, plus rain and moving-water layers driven by the world ----
        sealed class Bed { public AudioSource Src; public string Id; public float Gain, To, Level = 1; }
        static readonly Bed[] _beds = new Bed[4];    // 0, 1 main pair; 2 rain; 3 water
        static int _bed;

        static partial void AmbientImpl(string id, float volume)
        {
            if (!EnsureRunner()) return;
            var cur = _beds[_bed]; if (id != null && Aliases.TryGetValue(id, out var real)) id = real;
            if (string.IsNullOrEmpty(id)) { _beds[0].To = _beds[1].To = 0; return; }
            if (cur.Id == id) { cur.To = 1; cur.Level = volume; return; }
            cur.To = 0; _bed = 1 - _bed; StartBed(_beds[_bed], id, volume);
        }
        static void StartBed(Bed b, string id, float level)
        {
            b.Src.Stop(); b.Id = id; b.Gain = 0; b.To = 1; b.Level = level; b.Src.clip = Resources.Load<AudioClip>("Audio/Sfx/" + id);
            if (b.Src.clip == null) Debug.LogWarning("Audio: no ambience called '" + id + "'");
        }
        /// <summary>World-driven layer: starts when wanted, keeps its last level while it fades away.</summary>
        static void Layer(Bed b, string id, float amount)
        {
            bool on = amount > .02f && _beds[_bed].Id != id;
            if (on && b.Id == null) StartBed(b, id, amount);
            if (b.Id == null) return;
            b.To = on ? 1 : 0; if (on) b.Level = amount;
        }
        static void TickAmbience(float dt)
        {
            var w = World.I;
            Layer(_beds[2], "amb_rain", w != null && w.Ambience != null ? w.Ambience.Rain * .9f : 0);
            Layer(_beds[3], "amb_water", w != null && w.WaterMoving ? 1f : 0);
            float bus = Curve(SaveSystem.Data.Settings.Sfx) * .9f * Mathf.Lerp(1, .62f, _duck) * Mathf.Lerp(1, .35f, _pause);
            for (int i = 0; i < _beds.Length; i++)
            {
                var b = _beds[i]; if (b.Id == null) continue;
                b.Gain = Mathf.MoveTowards(b.Gain, b.To, dt / 2.2f);
                if (b.Gain <= 0 && b.To <= 0) { b.Src.Stop(); b.Src.clip = null; b.Id = null; continue; }
                if (b.Src.clip == null) continue;
                if (!b.Src.isPlaying && Ready(b.Src.clip)) { b.Src.loop = true; b.Src.volume = 0; b.Src.time = Random.Range(0, b.Src.clip.length * .9f); b.Src.Play(); }
                float v = Mathf.Sin(b.Gain * Mathf.PI * .5f) * b.Level * bus; if (Mathf.Abs(v - b.Src.volume) > .001f) b.Src.volume = v;
            }
        }
    }
}
