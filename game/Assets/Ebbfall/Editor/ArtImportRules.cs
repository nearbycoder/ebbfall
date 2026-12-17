using UnityEditor;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>
    /// Import settings by folder, so dropping a PNG or WAV in the right place is all an artist has to do.
    /// Sprites carry no mip chain: Unity stores any mip-mapped sheet that is not a power of two as raw RGBA, which made the download and the
    /// graphics memory eight times bigger, and at 64 pixels a unit the art is never drawn smaller than about half size.
    /// Desktop uses BC7 (quick to import, near lossless); the web uses crunched DXT5, about one bit per pixel. Side by side at half as large again as it plays, crunch quality 25 cannot be told from 100 and is a fifth smaller. Phones get ASTC instead (WebTextures).
    /// </summary>
    public class ArtImportRules : AssetPostprocessor
    {
        const string Root = "Assets/Ebbfall/Resources/";
        public override uint GetVersion() => 18;

        int WebQuality => In("/UI/Controls/") ? 90 : In("/UI/") ? 75 : In("/Portraits/") || In("/Ground/") || In("/Story/") ? 55 : In("_shadow") ? 10 : 25;
        bool In(string folder) => assetPath.Contains(folder);
        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Root)) return; var t = (TextureImporter)assetImporter; t.textureType = TextureImporterType.Default; t.alphaIsTransparency = true; t.sRGBTexture = true; t.wrapMode = TextureWrapMode.Clamp; t.filterMode = FilterMode.Bilinear; t.npotScale = TextureImporterNPOTScale.None; t.maxTextureSize = 8192; t.isReadable = false; t.streamingMipmaps = false; t.mipmapEnabled = false; t.mipMapBias = 0;
            bool ground = In("/Art/Ground/"), data = ground && (In("_n.") || In("_mask.")), icon = In("/Art/Icons/"); t.textureCompression = TextureImporterCompression.Compressed; t.crunchedCompression = false; t.GetSourceTextureWidthAndHeight(out int w, out int h);
            if (ground) { t.mipmapEnabled = true; t.wrapMode = TextureWrapMode.Repeat; t.anisoLevel = 1; t.npotScale = TextureImporterNPOTScale.ToNearest; t.sRGBTexture = !data; t.alphaIsTransparency = false; } if (icon || In("/UI/Controls/")) t.mipmapEnabled = true;
            // Small interface pieces keep the best format everywhere: they are cheap and the eye rests on them.
            var web = TextureImporterFormat.DXT5Crunched; if (icon || In("/UI/") && (w * h < 200000 || In("/Controls/"))) web = TextureImporterFormat.BC7; else if (ground && !data && !In("foam") || In("/Art/Story/")) web = TextureImporterFormat.DXT1Crunched;
            // The five ground normal maps are copied into paired targets at load, so only the sea's own one needs smaller levels.
            if (data && !In("water_n")) t.mipmapEnabled = false;
            Platform(t, "Standalone", ground && data ? TextureImporterFormat.BC5 : TextureImporterFormat.BC7, 50); Platform(t, "WebGL", web, WebQuality); WebTextures.Fit(context, t, assetPath);
        }
        static void Platform(TextureImporter t, string name, TextureImporterFormat f, int quality)
        {
            var p = t.GetPlatformTextureSettings(name); p.name = name; p.overridden = true; p.maxTextureSize = 8192; p.format = f; p.compressionQuality = quality; p.crunchedCompression = f == TextureImporterFormat.DXT5Crunched || f == TextureImporterFormat.DXT1Crunched; t.SetPlatformTextureSettings(p);
        }

        /// <summary>Block compression needs sides that divide by four. A sheet that misses by a pixel or two is resampled to fit; its cells are fractions of the width, so nothing else has to know.</summary>
        void OnPostprocessTexture(Texture2D t)
        {
            if (!assetPath.StartsWith(Root)) return; if (In("/Art/Ground/") && In("_n.") && (context.selectedBuildTarget == BuildTarget.WebGL || WebTextures.App(context.selectedBuildTarget) != null)) { Swizzle(t); return; }
            if (WebTextures.App(context.selectedBuildTarget) is string app) { WebTextures.Pack((TextureImporter)assetImporter, t, app); return; }
            if (context.selectedBuildTarget == BuildTarget.WebGL && WebTextures.Phone) { WebTextures.Pack((TextureImporter)assetImporter, t); return; }      // ASTC takes sides of any length
            // The importer leaves a sheet with smaller levels raw when its sides are no powers of two (18 MB for the control pictures), yet packs it when asked afterwards.
            if (context.selectedBuildTarget == BuildTarget.WebGL && t.mipmapCount > 1 && t.format == TextureFormat.RGBA32 && In("/UI/Controls/") && t.width % 4 == 0 && t.height % 4 == 0) { EditorUtility.CompressTexture(t, TextureFormat.DXT5Crunched, WebQuality); return; }
            if (t.width % 4 == 0 && t.height % 4 == 0 || t.mipmapCount > 1) return; int w = (t.width + 2) / 4 * 4, h = (t.height + 2) / 4 * 4; context.LogImportWarning($"{assetPath} is {t.width}x{t.height}; resampled to {w}x{h}. Make its sides divide by four for the crispest result.");
            var src = t.GetPixels32(0); var dst = Resample(src, t.width, t.height, w, h); t.Reinitialize(w, h, TextureFormat.RGBA32, false); t.SetPixels32(dst); t.Apply(false);
            bool web = context.selectedBuildTarget == BuildTarget.WebGL; EditorUtility.CompressTexture(t, web ? TextureFormat.DXT5Crunched : TextureFormat.BC7, web ? WebQuality : 50);
        }
        /// <summary>Crunched DXT5 ruins red against green, but keeps alpha and green apart: x travels in alpha, and shaders read a * r, which suits plain two-channel maps as well.</summary>
        static void Swizzle(Texture2D t)
        {
            for (int m = 0; m < t.mipmapCount; m++) { var px = t.GetPixels32(m); for (int i = 0; i < px.Length; i++) px[i] = new Color32(255, px[i].g, 255, px[i].r); t.SetPixels32(px, m); } t.Apply(false);
        }
        // Catmull-Rom along each axis: at a scale this close to one it stays as sharp as the original.
        static Color32[] Resample(Color32[] s, int w, int h, int nw, int nh)
        {
            var mid = new Color32[nw * h]; for (int x = 0; x < nw; x++) { Weights(x, w, nw, out int a, out var k); for (int y = 0; y < h; y++) mid[y * nw + x] = Mix(s, y * w, 1, a, w, k); }
            var o = new Color32[nw * nh]; for (int y = 0; y < nh; y++) { Weights(y, h, nh, out int a, out var k); for (int x = 0; x < nw; x++) o[y * nw + x] = Mix(mid, x, nw, a, h, k); } return o;
        }
        static void Weights(int i, int n, int m, out int first, out Vector4 k)
        {
            float p = (i + 0.5f) * n / m - 0.5f; int f = Mathf.FloorToInt(p); float t = p - f, t2 = t * t, t3 = t2 * t; first = f - 1; k = new Vector4(-0.5f * t3 + t2 - 0.5f * t, 1.5f * t3 - 2.5f * t2 + 1, -1.5f * t3 + 2 * t2 + 0.5f * t, 0.5f * t3 - 0.5f * t2);
        }
        static Color32 Mix(Color32[] s, int from, int step, int first, int n, Vector4 k)
        {
            float r = 0, g = 0, b = 0, a = 0; for (int j = 0; j < 4; j++) { var c = s[from + Mathf.Clamp(first + j, 0, n - 1) * step]; float q = k[j]; r += c.r * q; g += c.g * q; b += c.b * q; a += c.a * q; } byte B(float v) => (byte)Mathf.Clamp(Mathf.RoundToInt(v), 0, 255); return new Color32(B(r), B(g), B(b), B(a));
        }

        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith(Root + "Audio/")) return;
            var a = (AudioImporter)assetImporter; var s = a.defaultSampleSettings; bool music = In("/Music/"), web = context.selectedBuildTarget == BuildTarget.WebGL;
            // The web player turns everything into AAC in steps (96 kbit up to 0.25, 128 up to about 0.5) and takes no override of its own; WebAudio packs the result tighter after the build.
            s.loadType = music ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad; s.compressionFormat = AudioCompressionFormat.Vorbis; s.quality = web ? (music ? 0.28f : 0.25f) : music ? 0.45f : 0.6f; s.preloadAudioData = true; a.defaultSampleSettings = s;
            a.forceToMono = !music && !In("amb_");
        }
    }
}
