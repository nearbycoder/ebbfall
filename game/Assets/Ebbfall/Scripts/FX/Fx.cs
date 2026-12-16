using UnityEngine;

namespace Ebbfall
{
    /// <summary>Fire-and-forget visual effects. Every call is pooled and safe from anywhere, including before a World exists.</summary>
    public static partial class Fx
    {
        /// <summary>Play an effect by id (explosion_small, flash_large, smoke_screen, splash, weld_pulse, ...). height lifts it off the ground.</summary>
        public static void Play(string id, Vector2 pos, float angleDeg = 0, float scale = 1, float height = 0) { if (!string.IsNullOrEmpty(id)) PlayImpl(id, pos, angleDeg, scale, height); }
        /// <summary>Ground mark that fades slowly: scorch, tracks, crater, oil, wake.</summary>
        public static void Decal(string id, Vector2 pos, float angleDeg = 0, float scale = 1, float life = 40) => DecalImpl(id, pos, angleDeg, scale, life);
        /// <summary>Camera shake, 0..1, attenuated by distance to the camera.</summary>
        public static void Shake(float amount, Vector2 at) => ShakeImpl(amount, at);
        /// <summary>Floating world text such as "+12".</summary>
        public static void Text(string text, Vector2 pos, Color color) { if (GameEvents.WorldWords == null || !GameEvents.WorldWords(text, pos, color)) TextImpl(text, pos, color); }
        static partial void PlayImpl(string id, Vector2 pos, float angleDeg, float scale, float height);
        static partial void DecalImpl(string id, Vector2 pos, float angleDeg, float scale, float life);
        static partial void ShakeImpl(float amount, Vector2 at);
        static partial void TextImpl(string text, Vector2 pos, Color color);
    }
}
