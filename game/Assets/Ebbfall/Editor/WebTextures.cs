using System.IO;
using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>
    /// The web game is packed twice from one code base. Computers read DXT and BC7. Phones and tablets cannot, and the player would then unpack every sheet
    /// to four bytes a pixel and run out of memory, so they get a second data file in ASTC. Their picture is at most 900 lines high, about 43 pixels to a
    /// unit where the art has 64, so their sheets are also scaled to 0.7, which halves them without showing.
    /// Use(true) switches the import over, Fit translates the settings the folder rules chose, and the page picks the file (WebGLTemplates/Ebbfall/index.html).
    /// </summary>
    public static class WebTextures
    {
        const string Key = "ebbfall/web-textures", Note = "Library/EbbfallPhoneTextures"; // a file, because import workers are separate processes that share nothing else
        public const float SheetScale = 0.7f, PageScale = 0.8f;
        public static bool Phone => File.Exists(Note);

        /// <summary>Re-imports whatever is needed for the next build. Both kinds stay in the Library, so going back costs nothing within a session.</summary>
        public static void Use(bool phone)
        {
            if (phone) { File.WriteAllText(Note, ""); AssetDatabase.RegisterCustomDependency(Key, Hash128.Compute("astc 2")); } else { File.Delete(Note); AssetDatabase.UnregisterCustomDependencyPrefixFilter(Key); }
            EditorUserBuildSettings.webGLBuildSubtarget = phone ? WebGLTextureSubtarget.ASTC : WebGLTextureSubtarget.DXT; AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            // Pictures imported by an older version of these rules do not know that they depend on the switch.
            if (!Right(phone)) { Debug.Log("EBBFALL web textures: importing every picture again"); AssetDatabase.ImportAsset("Assets/Ebbfall/Resources", ImportAssetOptions.ImportRecursive | ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport); }
            if (!Right(phone)) throw new System.Exception("The pictures did not change over to " + (phone ? "ASTC" : "DXT"));
        }
        static bool Right(bool phone)
        {
            foreach (var p in new[] { "Art/Units/kestrel_hull.png", "UI/Sea/atlas.png", "UI/Hud/hud.png", "UI/Shore/chart.png" }) { var t = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Ebbfall/Resources/" + p); if (t != null && t.format.ToString().StartsWith("ASTC") != phone) return false; }
            return true;
        }

        /// <summary>The apps for phones read ASTC too. They are downloaded once and not at every visit, so their sheets keep the full size.</summary>
        public static string App(BuildTarget t) => t == BuildTarget.Android ? "Android" : t == BuildTarget.iOS ? "iPhone" : null;
        /// <summary>Call last in every texture rule. Does nothing unless the pictures are for a phone.</summary>
        public static void Fit(AssetImportContext context, TextureImporter t, string path)
        {
            string app = App(context.selectedBuildTarget); if (app == null) { if (context.selectedBuildTarget != BuildTarget.WebGL) return; context.DependsOnCustomDependency(Key); if (!Phone) return; } var p = t.GetPlatformTextureSettings("WebGL"); if (app != null) { p.name = app; if (p.format is TextureImporterFormat.RG16 or TextureImporterFormat.RGB24 or TextureImporterFormat.RGBA32) t.SetPlatformTextureSettings(p); } bool In(string s) => path.Contains(s);
            if (!p.overridden || p.format is TextureImporterFormat.RG16 or TextureImporterFormat.RGB24 or TextureImporterFormat.RGBA32) return; t.GetSourceTextureWidthAndHeight(out int w, out int h);
            bool ui = In("/UI/"), small = ui && w * h < 200000 || In("/Art/Icons/") || In("/UI/Controls/"), data = In("/Art/Ground/") && (In("_n.") || In("_mask.")) || In("/Sea/noise"), page = In("/Story/") || In("/UI/Shore/") || In("/Portraits/");
            // Cut by pixel numbers in code (the dam), laid out with hair-thin gaps (the effects sheet), or tiled: these keep their size.
            bool whole = small || data || In("/Art/Ground/") || In("/fx_atlas") || In("/dam_wall") || In("/sluice_gate") || ui && !page;
            // Bits per pixel: 4x4 8, 5x5 5.1, 6x6 3.6, 8x8 2. ASTC does not pack like the crunched pictures of the other file, so this is also what keeps the download down.
            p.format = In("/UI/Controls/") || In("/Art/Ground/") && data ? TextureImporterFormat.ASTC_6x6 : small || data ? TextureImporterFormat.ASTC_4x4 : In("_shadow") || In("/Story/") || In("/Art/Ground/") ? TextureImporterFormat.ASTC_8x8 : TextureImporterFormat.ASTC_6x6;
            p.crunchedCompression = false; p.compressionQuality = ui ? 100 : 50; p.maxTextureSize = whole || app != null ? 8192 : Mathf.Max(64, Mathf.RoundToInt(Mathf.Max(w, h) * (page ? PageScale : SheetScale))); t.SetPlatformTextureSettings(p);
        }
        /// <summary>The importer leaves a sheet with smaller levels raw when its sides are no powers of two, yet packs it when asked afterwards.</summary>
        public static void Pack(TextureImporter t, Texture2D tex, string platform = "WebGL")
        {
            if (tex.mipmapCount < 2 || Mathf.IsPowerOfTwo(tex.width) && Mathf.IsPowerOfTwo(tex.height) || !(tex.format is TextureFormat.RGBA32 or TextureFormat.RGB24)) return; var f = t.GetPlatformTextureSettings(platform).format;
            if (f.ToString().StartsWith("ASTC")) EditorUtility.CompressTexture(tex, (TextureFormat)(int)f, 100);
        }
    }
}
