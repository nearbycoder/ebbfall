using UnityEditor;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>Import settings for the pictures of the pages between missions (Resources/UI/Shore, made by art-src/ui-shore/pack.py), applied after ArtImportRules.</summary>
    public class ShoreImportRules : AssetPostprocessor
    {
        public override int GetPostprocessOrder() => 11;
        public override uint GetVersion() => 2;
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Ebbfall/Resources/UI/Shore/")) return; var t = (TextureImporter)assetImporter; string n = System.IO.Path.GetFileNameWithoutExtension(assetPath); bool mips = n == "crew" || n == "toys", clear = mips || n.StartsWith("rig_") || n.StartsWith("parts_");
            t.textureType = TextureImporterType.Default; t.npotScale = TextureImporterNPOTScale.None; t.wrapMode = TextureWrapMode.Clamp; t.isReadable = false; t.anisoLevel = 1; t.mipmapEnabled = mips; t.filterMode = mips ? FilterMode.Trilinear : FilterMode.Bilinear; t.alphaIsTransparency = clear; t.alphaSource = clear ? TextureImporterAlphaSource.FromInput : TextureImporterAlphaSource.None;
            if (n == "ground") { t.sRGBTexture = false; One(t, "Standalone", TextureImporterFormat.RGB24); One(t, "WebGL", TextureImporterFormat.RGB24); return; }        // heights: block compression would draw staircases along every shore
            One(t, "Standalone", TextureImporterFormat.BC7); One(t, "WebGL", clear ? TextureImporterFormat.DXT5Crunched : TextureImporterFormat.DXT1Crunched); WebTextures.Fit(context, t, assetPath);
        }
        static void One(TextureImporter t, string name, TextureImporterFormat f)
        {
            var p = t.GetPlatformTextureSettings(name); p.name = name; p.overridden = true; p.maxTextureSize = 4096; p.format = f; bool web = f == TextureImporterFormat.DXT1Crunched || f == TextureImporterFormat.DXT5Crunched; p.compressionQuality = web ? 80 : 50; p.crunchedCompression = web; t.SetPlatformTextureSettings(p);
        }
    }
}
