using UnityEditor;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>Import settings by folder, so dropping a PNG or WAV in the right place is all an artist has to do.</summary>
    public class ArtImportRules : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Ebbfall/Resources/")) return;
            var t = (TextureImporter)assetImporter; t.textureType = TextureImporterType.Default; t.mipmapEnabled = false; t.alphaIsTransparency = true; t.sRGBTexture = true; t.wrapMode = TextureWrapMode.Clamp; t.filterMode = FilterMode.Bilinear; t.npotScale = TextureImporterNPOTScale.None; t.maxTextureSize = 4096; t.textureCompression = TextureImporterCompression.Compressed; t.isReadable = false;
            bool crunch = true;
            if (assetPath.Contains("/Art/Portraits/")) { t.mipmapEnabled = true; t.mipMapBias = -0.4f; }
            if (assetPath.Contains("/Art/Units/") || assetPath.Contains("/Art/Props/")) { t.mipmapEnabled = true; t.mipMapBias = -0.6f; t.streamingMipmaps = false; }
            if (assetPath.Contains("/Art/Ground/")) { t.mipmapEnabled = true; t.wrapMode = TextureWrapMode.Repeat; t.anisoLevel = 1; t.npotScale = TextureImporterNPOTScale.ToNearest; if (assetPath.Contains("_n.") || assetPath.Contains("_mask.")) t.sRGBTexture = false; }
            if (assetPath.Contains("/Art/Icons/") || assetPath.Contains("/UI/")) { crunch = false; t.textureCompression = TextureImporterCompression.CompressedHQ; t.mipmapEnabled = assetPath.Contains("/Art/Icons/"); }
            t.crunchedCompression = crunch; t.compressionQuality = 80;
        }
        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith("Assets/Ebbfall/Resources/Audio/")) return;
            var a = (AudioImporter)assetImporter; var s = a.defaultSampleSettings; bool music = assetPath.Contains("/Music/");
            s.loadType = music ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad; s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = music ? 0.45f : 0.6f; s.preloadAudioData = true; a.defaultSampleSettings = s;
            a.forceToMono = !music && !assetPath.Contains("amb_");
        }
    }
}
