#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Web builds only: music must be fully decoded. "Compressed in memory" becomes an HTML media element in the browser, which
    /// can neither loop without a gap nor keep two stems in step. Runs after the general import rules.
    /// </summary>
    sealed class AudioImportOverrides : AssetPostprocessor
    {
        public override int GetPostprocessOrder() => 50;
        public override uint GetVersion() => 2;
        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith("Assets/Ebbfall/Resources/Audio/")) return;
            var a = (AudioImporter)assetImporter; a.ambisonic = false;
            if (assetPath.Contains("/Music/"))
            {
                a.loadInBackground = true; var s = a.defaultSampleSettings; s.loadType = AudioClipLoadType.DecompressOnLoad; s.compressionFormat = AudioCompressionFormat.AAC; s.quality = .5f; s.preloadAudioData = true;
                a.SetOverrideSampleSettings("WebGL", s);
            }
        }
    }
}
#endif
