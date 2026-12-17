using UnityEditor;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>
    /// Import settings for the interface sheets in Resources/UI/Sea, applied after ArtImportRules.
    /// They need mips (soft shadows are read from the small ones, and 720p must not shimmer), the lettering and the noise are numbers rather than
    /// colours, and the atlas repeats sideways because rope and tape run across its whole width.
    /// </summary>
    public class SeaImportRules : AssetPostprocessor
    {
        public override int GetPostprocessOrder() => 10;
        public override uint GetVersion() => 4;
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Ebbfall/Resources/UI/Sea/")) return; var t = (TextureImporter)assetImporter; string n = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            t.mipmapEnabled = true; t.filterMode = FilterMode.Trilinear; t.npotScale = TextureImporterNPOTScale.None; t.mipmapFilter = TextureImporterMipFilter.BoxFilter; t.anisoLevel = 1; t.wrapMode = TextureWrapMode.Clamp;
            if (n == "letters") { t.sRGBTexture = false; t.alphaIsTransparency = false; t.alphaSource = TextureImporterAlphaSource.None; Both(t, TextureImporterFormat.RG16, TextureImporterFormat.RG16); }
            else if (n == "noise") { t.sRGBTexture = false; t.alphaIsTransparency = false; t.alphaSource = TextureImporterAlphaSource.FromInput; t.wrapMode = TextureWrapMode.Repeat; Both(t, TextureImporterFormat.RGBA32, TextureImporterFormat.BC7); }
            else if (n == "atlas") { t.alphaIsTransparency = true; t.wrapModeU = TextureWrapMode.Repeat; t.wrapModeV = TextureWrapMode.Clamp; Both(t, TextureImporterFormat.BC7, TextureImporterFormat.DXT5Crunched); }
            else { t.alphaIsTransparency = false; t.mipmapEnabled = false; Both(t, TextureImporterFormat.BC7, TextureImporterFormat.DXT1Crunched); }
            WebTextures.Fit(context, t, assetPath);
        }
        static void Both(TextureImporter t, TextureImporterFormat desk, TextureImporterFormat web) { One(t, "Standalone", desk); One(t, "WebGL", web); }
        static void One(TextureImporter t, string name, TextureImporterFormat f) { var p = t.GetPlatformTextureSettings(name); p.name = name; p.overridden = true; p.maxTextureSize = 8192; p.format = f; p.compressionQuality = name == "WebGL" ? 100 : 50; p.crunchedCompression = f == TextureImporterFormat.DXT1Crunched || f == TextureImporterFormat.DXT5Crunched; t.SetPlatformTextureSettings(p); }
    }
}
