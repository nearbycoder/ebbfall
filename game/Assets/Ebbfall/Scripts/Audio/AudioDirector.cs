using UnityEngine;

namespace Ebbfall
{
    /// <summary>All sound goes through here. Safe to call with ids that do not exist yet (logs once in the editor).</summary>
    public static partial class AudioDirector
    {
        /// <summary>One-shot at a world position, distance-attenuated and panned.</summary>
        public static void Play(string id, Vector2 pos, float volume = 1, float pitchJitter = 0.06f) => PlayImpl(id, pos, volume, pitchJitter);
        /// <summary>Non-positional UI / stinger one-shot.</summary>
        public static void PlayUi(string id, float volume = 1) => PlayUiImpl(id, volume);
        /// <summary>Crossfade to a music track. Ids: title, flats, causeway, storm, pilings, night, thermals, marrow, flood, finale, ending, garage.</summary>
        public static void Music(string id, float fade = 2f) => MusicImpl(id, fade);
        /// <summary>0 = calm layer only, 1 = full combat layer. Smoothed internally.</summary>
        public static void SetIntensity(float v) => IntensityImpl(v);
        public static void Ambient(string id, float volume = 1) => AmbientImpl(id, volume);
        /// <summary>Radio murmur for a character while a line is on screen.</summary>
        public static void Voice(string characterId, string text, float seconds) => VoiceImpl(characterId, text, seconds);
        static partial void PlayImpl(string id, Vector2 pos, float volume, float pitchJitter);
        static partial void PlayUiImpl(string id, float volume);
        static partial void MusicImpl(string id, float fade);
        static partial void IntensityImpl(float v);
        static partial void AmbientImpl(string id, float volume);
        static partial void VoiceImpl(string characterId, string text, float seconds);
    }
}
