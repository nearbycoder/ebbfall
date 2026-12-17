using UnityEditor;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>The sheet of in-play pieces (Resources/UI/Hud, made by art-src/ui-sea/hud.py). Like the interface atlas it needs smaller levels, or 720p shimmers.</summary>
    public class HudImportRules : AssetPostprocessor
    {
        public override int GetPostprocessOrder() => 11;
        public override uint GetVersion() => 1;
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Ebbfall/Resources/UI/Hud/")) return; var t = (TextureImporter)assetImporter; t.mipmapEnabled = true; t.filterMode = FilterMode.Trilinear; t.mipmapFilter = TextureImporterMipFilter.BoxFilter; t.anisoLevel = 1; t.wrapMode = TextureWrapMode.Clamp; t.alphaIsTransparency = true; t.npotScale = TextureImporterNPOTScale.None;
            One(t, "Standalone", TextureImporterFormat.BC7); One(t, "WebGL", TextureImporterFormat.DXT5Crunched); WebTextures.Fit(context, t, assetPath);
        }
        static void One(TextureImporter t, string name, TextureImporterFormat f) { var p = t.GetPlatformTextureSettings(name); p.name = name; p.overridden = true; p.maxTextureSize = 8192; p.format = f; p.compressionQuality = name == "WebGL" ? 100 : 50; p.crunchedCompression = f == TextureImporterFormat.DXT5Crunched; t.SetPlatformTextureSettings(p); }
    }
}
