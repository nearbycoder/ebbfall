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

        static void SetPlayer()
        {
            PlayerSettings.companyName = "Halyard Company"; PlayerSettings.productName = "Ebbfall"; PlayerSettings.bundleVersion = "1.0.0";
            PlayerSettings.colorSpace = ColorSpace.Linear; PlayerSettings.runInBackground = true; PlayerSettings.defaultScreenWidth = 1920; PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.Windowed; PlayerSettings.resizableWindow = true; PlayerSettings.SplashScreen.show = false; PlayerSettings.SplashScreen.showUnityLogo = false;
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
