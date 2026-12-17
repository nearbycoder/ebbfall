#if UNITY_IOS
using System.IO;
using UnityEditor;
using UnityEditor.Callbacks;
using UnityEditor.iOS.Xcode;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>What Unity has no setting for in the Xcode project of the iPhone app: lines of the Info.plist, an icon without see-through corners, a launch screen of plain dark sea, and no paths of the building computer in the code.</summary>
    static class IosPost
    {
        [PostProcessBuild(90)]
        static void Run(BuildTarget target, string dir) { if (target != BuildTarget.iOS) return; Plist(dir); Icon(dir); Launch(dir); Project(dir); if (PlayerSettings.iOS.sdkVersion == iOSSdkVersion.SimulatorSDK) Switches(dir); }

        static void Plist(string dir)
        {
            string path = Path.Combine(dir, "Info.plist"); var p = new PlistDocument(); p.ReadFromFile(path); var r = p.root;
            r.SetBoolean("ITSAppUsesNonExemptEncryption", false);      // the game encrypts nothing, so the question need not be asked at every upload
            // With this set the system hands over every button of a controller and does not press things on the screen by itself.
            r.SetBoolean("GCSupportsControllerUserInteraction", true); var pads = r.CreateArray("GCSupportedGameControllers"); pads.AddDict().SetString("ProfileName", "ExtendedGamepad");
            r.SetString("LSApplicationCategoryType", "public.app-category.games"); r.SetBoolean("UIRequiresFullScreen", true); p.WriteToFile(path);
        }

        /// <summary>One opaque picture of 1024 pixels; Xcode makes every smaller size from it. The artwork has round corners cut out for computers, which a phone would fill with black beside its own rounding.</summary>
        static void Icon(string dir)
        {
            var sets = Directory.GetDirectories(dir, "AppIcon.appiconset", SearchOption.AllDirectories); if (sets.Length == 0) throw new BuildFailed("no icon set in the Xcode project"); var t = new Texture2D(2, 2, TextureFormat.RGBA32, false); t.LoadImage(File.ReadAllBytes("Assets/Ebbfall/Icons/app_icon.png")); int n = t.width; var px = t.GetPixels32(); var to = new Color32[px.Length];
            for (int y = 0; y < n; y++) for (int x = 0; x < n; x++)
            {
                var c = px[y * n + x]; if (c.a < 255)
                {
                    // Continue the picture outwards: what lies as far inside the round edge as this pixel lies outside it.
                    Vector2 at = new Vector2(x, y), mid = new Vector2(x < n / 2 ? n * 0.23f : n * 0.77f, y < n / 2 ? n * 0.23f : n * 0.77f), way = (mid - at).normalized; float d = 0; while (d < n && At(px, n, at + way * d).a < 255) d++; c = At(px, n, at + way * (d * 2 + 3)); c.a = 255;
                }
                to[y * n + x] = c;
            }
            var o = new Texture2D(n, n, TextureFormat.RGB24, false); o.SetPixels32(to); o.Apply(); var png = o.EncodeToPNG(); Object.DestroyImmediate(t); Object.DestroyImmediate(o);
            foreach (var set in sets)
            {
                foreach (var f in Directory.GetFiles(set)) File.Delete(f); File.WriteAllBytes(Path.Combine(set, "icon-1024.png"), png);
                File.WriteAllText(Path.Combine(set, "Contents.json"), "{ \"images\" : [ { \"filename\" : \"icon-1024.png\", \"idiom\" : \"universal\", \"platform\" : \"ios\", \"size\" : \"1024x1024\" } ], \"info\" : { \"author\" : \"xcode\", \"version\" : 1 } }\n");
            }
        }
        static Color32 At(Color32[] px, int n, Vector2 p) => px[Mathf.Clamp(Mathf.RoundToInt(p.y), 0, n - 1) * n + Mathf.Clamp(Mathf.RoundToInt(p.x), 0, n - 1)];

        /// <summary>Until the first frame the phone shows one colour, the same the game starts from. Unity would show its logo.</summary>
        static void Launch(string dir)
        {
            var c = Palette.Deep; string F(float v) => v.ToString("0.####", System.Globalization.CultureInfo.InvariantCulture);
            foreach (var f in Directory.GetFiles(dir, "LaunchScreen*.storyboard", SearchOption.AllDirectories)) File.WriteAllText(f, $@"<?xml version=""1.0"" encoding=""UTF-8""?>
<document type=""com.apple.InterfaceBuilder3.CocoaTouch.Storyboard.XIB"" version=""3.0"" toolsVersion=""15702"" targetRuntime=""iOS.CocoaTouch"" propertyAccessControl=""none"" useAutolayout=""YES"" launchScreen=""YES"" useTraitCollections=""YES"" useSafeAreas=""YES"" colorMatched=""YES"" initialViewController=""EBB-vc-001"">
    <dependencies><deployment identifier=""iOS""/><plugIn identifier=""com.apple.InterfaceBuilder.IBCocoaTouchPlugin"" version=""15704""/><capability name=""documents saved in the Xcode 8 format"" minToolsVersion=""8.0""/></dependencies>
    <scenes><scene sceneID=""EBB-sc-001""><objects>
        <viewController id=""EBB-vc-001"" sceneMemberID=""viewController""><view key=""view"" contentMode=""scaleToFill"" id=""EBB-vw-001""><rect key=""frame"" x=""0.0"" y=""0.0"" width=""844"" height=""390""/><autoresizingMask key=""autoresizingMask"" widthSizable=""YES"" heightSizable=""YES""/><color key=""backgroundColor"" red=""{F(c.r)}"" green=""{F(c.g)}"" blue=""{F(c.b)}"" alpha=""1"" colorSpace=""custom"" customColorSpace=""sRGB""/></view></viewController>
        <placeholder placeholderIdentifier=""IBFirstResponder"" id=""EBB-fr-001"" sceneMemberID=""firstResponder""/>
    </objects></scene></scenes>
</document>
");
        }

        static void Project(string dir)
        {
            string path = PBXProject.GetPBXProjectPath(dir); var p = new PBXProject(); p.ReadFromFile(path);
            foreach (var t in new[] { p.GetUnityMainTargetGuid(), p.GetUnityFrameworkTargetGuid() }) p.AddBuildProperty(t, "OTHER_CFLAGS", "-ffile-prefix-map=$(PROJECT_DIR)=.");
            p.WriteToFile(path);
        }
        /// <summary>Simulator only: Unity keeps the launch arguments of an iPhone app to itself, and the test switches of Scripts/Dev are read from there (simctl launch ... -mission m01 -autopilot).</summary>
        static void Switches(string dir)
        {
            string path = Path.Combine(dir, "Il2CppOutputProject/IL2CPP/libil2cpp/il2cpp-api.cpp"), was = "il2cpp::utils::Environment::SetMainArgs(argv, argc);", s = File.ReadAllText(path); if (!s.Contains(was)) throw new BuildFailed("launch arguments");
            File.WriteAllText(path, "#include <crt_externs.h>\n" + s.Replace(was, "il2cpp::utils::Environment::SetMainArgs((const char* const*)*_NSGetArgv(), *_NSGetArgc());"));
        }
        sealed class BuildFailed : System.Exception { public BuildFailed(string why) : base("The iPhone project is not as expected: " + why) { } }
    }
}
#endif
