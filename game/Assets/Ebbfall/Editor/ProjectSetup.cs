using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Ebbfall.EditorTools
{
    /// <summary>Idempotent project configuration: URP 2D assets, layers, player settings, boot scene. Menu: Ebbfall / Set up project.</summary>
    public static class ProjectSetup
    {
        const string Root = "Assets/Ebbfall/";
        [MenuItem("Ebbfall/Set up project")]
        public static void Run()
        {
            SetLayers(); SetRenderPipeline(); SetPanel(); SetPlayer(); SetScene();
            AssetDatabase.SaveAssets(); Debug.Log("EBBFALL setup complete");
        }

        static void SetLayers()
        {
            var tm = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]); var layers = tm.FindProperty("m_SortingLayers");
            string[] want = { Layers.Ground, Layers.Decal, Layers.Shadow, Layers.World, Layers.Air, Layers.Fx, Layers.Overlay };
            for (int i = 0; i < want.Length; i++)
            {
                bool found = false; for (int j = 0; j < layers.arraySize; j++) if (layers.GetArrayElementAtIndex(j).FindPropertyRelative("name").stringValue == want[i]) found = true;
                if (found) continue;
                layers.InsertArrayElementAtIndex(layers.arraySize); var e = layers.GetArrayElementAtIndex(layers.arraySize - 1);
                e.FindPropertyRelative("name").stringValue = want[i]; e.FindPropertyRelative("uniqueID").intValue = 7100 + i; e.FindPropertyRelative("locked").boolValue = false;
            }
            tm.ApplyModifiedProperties();
        }

        static void SetRenderPipeline()
        {
            string rp = Root + "Settings/Ebbfall2DRenderer.asset", pp = Root + "Settings/EbbfallURP.asset";
            var r = AssetDatabase.LoadAssetAtPath<Renderer2DData>(rp);
            if (r == null) { r = ScriptableObject.CreateInstance<Renderer2DData>(); AssetDatabase.CreateAsset(r, rp); ResourceReloader.TryReloadAllNullIn(r, "Packages/com.unity.render-pipelines.universal"); }
            var so = new SerializedObject(r);
            so.FindProperty("m_TransparencySortMode").intValue = (int)TransparencySortMode.Default;
            var ppd = so.FindProperty("m_PostProcessData"); if (ppd != null && ppd.objectReferenceValue == null) ppd.objectReferenceValue = AssetDatabase.LoadAssetAtPath<PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            so.ApplyModifiedProperties(); EditorUtility.SetDirty(r);
            var p = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pp);
            if (p == null) { p = UniversalRenderPipelineAsset.Create(r); AssetDatabase.CreateAsset(p, pp); }
            p.supportsHDR = true; p.msaaSampleCount = 1; p.supportsCameraDepthTexture = false; p.supportsCameraOpaqueTexture = false; EditorUtility.SetDirty(p);
            GraphicsSettings.defaultRenderPipeline = p;
            for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = p; }
        }

        static void SetPanel()
        {
            string path = Root + "Resources/UI/EbbfallPanel.asset";
            if (AssetDatabase.LoadAssetAtPath<PanelSettings>(path) != null) return;
            string tss = Root + "Resources/UI/EbbfallTheme.tss"; if (!File.Exists(tss)) { File.WriteAllText(tss, "@import url(\"unity-theme://default\");\n"); AssetDatabase.ImportAsset(tss); }
            var p = ScriptableObject.CreateInstance<PanelSettings>(); p.scaleMode = PanelScaleMode.ScaleWithScreenSize; p.referenceResolution = new Vector2Int(1920, 1080); p.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight; p.match = 1f;
            p.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(tss); AssetDatabase.CreateAsset(p, path);
        }

        /// <summary>The number players see. tools/release.sh refuses to pack another one, so the files and the game cannot disagree.</summary>
        public const string Version = "1.0.1";
        /// <summary>Phones: one app for phones and tablets, always lying on its side, 64-bit only, nothing asked for that a game does not need.</summary>
        static void SetPhones()
        {
            var v = new System.Version(Version); int code = v.Major * 10000 + v.Minor * 100 + v.Build; var droid = UnityEditor.Build.NamedBuildTarget.Android; var ios = UnityEditor.Build.NamedBuildTarget.iOS; const string id = "com.halyardcompany.ebbfall";
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation; PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false; PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
            foreach (var t in new[] { droid, ios }) { PlayerSettings.SetApplicationIdentifier(t, id); PlayerSettings.SetScriptingBackend(t, ScriptingImplementation.IL2CPP); PlayerSettings.SetManagedStrippingLevel(t, ManagedStrippingLevel.Medium); PlayerSettings.SetIl2CppCodeGeneration(t, UnityEditor.Build.Il2CppCodeGeneration.OptimizeSpeed); }
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64; PlayerSettings.Android.bundleVersionCode = code; PlayerSettings.Android.forceInternetPermission = false; PlayerSettings.Android.forceSDCardPermission = false; PlayerSettings.Android.renderOutsideSafeArea = true;
            // Turns with the phone even when its own rotation is locked: a locked phone held the other way round would show the game upside down.
            PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevel37; PlayerSettings.Android.compileSdkVersion = new AndroidSdkVersionFull(37); PlayerSettings.Android.autoRotationBehavior = AndroidAutoRotationBehavior.Sensor; PlayerSettings.Android.preferredInstallLocation = AndroidPreferredInstallLocation.Auto; PlayerSettings.Android.predictiveBackSupport = true; PlayerSettings.Android.optimizedFramePacing = true; SetAndroidIcon(droid);
            PlayerSettings.iOS.buildNumber = code.ToString(); PlayerSettings.iOS.targetDevice = iOSTargetDevice.iPhoneAndiPad; PlayerSettings.iOS.requiresFullScreen = true; PlayerSettings.iOS.hideHomeButton = false; PlayerSettings.iOS.deferSystemGesturesMode = UnityEngine.iOS.SystemGestureDeferMode.All; PlayerSettings.statusBarHidden = true;
        }

        /// <summary>Android cuts its own shape out of the icon, so it gets the picture in layers (art-src/print/logo/build_android.py): what is behind, the buoy, and the buoy in one colour for phones that tint their icons.</summary>
        static void SetAndroidIcon(UnityEditor.Build.NamedBuildTarget droid)
        {
            Texture2D Icon(string n)
            {
                string path = Root + "Icons/" + n + ".png"; if (AssetImporter.GetAtPath(path) is TextureImporter t && (t.textureCompression != TextureImporterCompression.Uncompressed || t.mipmapEnabled)) { t.textureCompression = TextureImporterCompression.Uncompressed; t.mipmapEnabled = false; t.alphaIsTransparency = true; t.SaveAndReimport(); }
                return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            }
            Texture2D back = Icon("android_back"), front = Icon("android_front"), tint = Icon("android_tint"), flat = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "Icons/app_icon.png"); if (back == null || front == null) return;
            foreach (var kind in PlayerSettings.GetSupportedIconKinds(droid))
            {
                var all = PlayerSettings.GetPlatformIcons(droid, kind); foreach (var i in all) if (i.width == i.height) i.SetTextures(i.maxLayerCount > 2 && tint != null ? new[] { back, front, tint } : i.maxLayerCount > 1 ? new[] { back, front } : new[] { flat });      // the one that is wider than high is for television sets
                PlayerSettings.SetPlatformIcons(droid, kind, all);
            }
        }

        static void SetPlayer()
        {
            SetPhones();
            PlayerSettings.companyName = "Halyard Company"; PlayerSettings.productName = "Ebbfall"; PlayerSettings.bundleVersion = Version;
            PlayerSettings.colorSpace = ColorSpace.Linear; PlayerSettings.runInBackground = true; PlayerSettings.defaultScreenWidth = 1920; PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.Windowed; PlayerSettings.resizableWindow = true; PlayerSettings.SplashScreen.show = false; PlayerSettings.SplashScreen.showUnityLogo = false; PlayerSettings.SplashScreen.backgroundColor = Color.black;      // what Android shows until the first frame, so no grey flash
            PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Standalone, "com.halyardcompany.ebbfall");
            var icon = AssetDatabase.LoadAssetAtPath<Texture2D>(Root + "Icons/app_icon.png"); if (icon != null) PlayerSettings.SetIcons(UnityEditor.Build.NamedBuildTarget.Unknown, new[] { icon }, IconKind.Any);
            // Web: built uncompressed, then WebPack gzips and splits it, because a static host such as GitHub Pages cannot announce a Content-Encoding and Unity's own fallback unpacks 100 MB in JavaScript.
            PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Disabled; PlayerSettings.WebGL.decompressionFallback = false; PlayerSettings.WebGL.dataCaching = false; PlayerSettings.WebGL.nameFilesAsHashes = false;
            PlayerSettings.WebGL.exceptionSupport = WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly; PlayerSettings.WebGL.initialMemorySize = 256; PlayerSettings.WebGL.maximumMemorySize = 2048;
            PlayerSettings.WebGL.threadsSupport = false;
            PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance; PlayerSettings.WebGL.showDiagnostics = false; PlayerSettings.WebGL.debugSymbolMode = WebGLDebugSymbolMode.Off;
            PlayerSettings.stripEngineCode = true; PlayerSettings.SetManagedStrippingLevel(UnityEditor.Build.NamedBuildTarget.WebGL, ManagedStrippingLevel.High); PlayerSettings.SetIl2CppCodeGeneration(UnityEditor.Build.NamedBuildTarget.WebGL, UnityEditor.Build.Il2CppCodeGeneration.OptimizeSize);
            var ps = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]); var ih = ps.FindProperty("activeInputHandler"); if (ih != null) { ih.intValue = 1; ps.ApplyModifiedProperties(); }
            EditorSettings.serializationMode = SerializationMode.ForceText; EditorSettings.defaultBehaviorMode = EditorBehaviorMode.Mode2D;
            // Shaders only found by name at runtime must always be included.
            var gs = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]); var inc = gs.FindProperty("m_AlwaysIncludedShaders"); var have = new HashSet<Object>();
            for (int i = 0; i < inc.arraySize; i++) have.Add(inc.GetArrayElementAtIndex(i).objectReferenceValue);
            foreach (var guid in AssetDatabase.FindAssets("t:Shader", new[] { "Assets/Ebbfall" }))
            {
                var s = AssetDatabase.LoadAssetAtPath<Shader>(AssetDatabase.GUIDToAssetPath(guid)); if (s == null || have.Contains(s)) continue;
                inc.InsertArrayElementAtIndex(inc.arraySize); inc.GetArrayElementAtIndex(inc.arraySize - 1).objectReferenceValue = s;
            }
            gs.ApplyModifiedProperties();
        }

        static void SetScene()
        {
            string path = Root + "Scenes/Boot.unity";
            if (!File.Exists(path))
            {
                var s = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); new GameObject("Game").AddComponent<Game>(); EditorSceneManager.SaveScene(s, path);
            }
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(path, true) };
        }
    }
}
