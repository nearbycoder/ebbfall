using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>Command line builds: Unity -batchmode -quit -executeMethod Ebbfall.EditorTools.BuildScript.Dev|Web|Mac|Windows|Linux|Android|IOS|IOSSim -out PATH. The ones that ship pack their data (LZ4HC); the dev player leaves it raw, which builds in seconds.</summary>
    public static class BuildScript
    {
        static string Out(string def) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, "-out"); return i >= 0 ? a[i + 1] : def; }
        static bool Has(string flag) => Array.IndexOf(Environment.GetCommandLineArgs(), flag) >= 0;
        public static void Setup() => ProjectSetup.Run();
        [MenuItem("Ebbfall/Build/Dev player (macOS)")] public static void Dev() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneOSX, Out("Builds/dev/Ebbfall.app"), BuildOptions.None); }
        [MenuItem("Ebbfall/Build/WebGL")]
        public static void Web()
        {
            PlayerSettings.WebGL.template = Directory.Exists("Assets/WebGLTemplates/Ebbfall") ? "PROJECT:Ebbfall" : "APPLICATION:Default";
#if UNITY_WEBGL
            UnityEditor.WebGL.UserBuildSettings.codeOptimization = Has("-quick") ? UnityEditor.WebGL.WasmCodeOptimization.BuildTimes : Has("-fast") ? UnityEditor.WebGL.WasmCodeOptimization.RuntimeSpeedLTO : UnityEditor.WebGL.WasmCodeOptimization.DiskSizeLTO;
#endif
            // Phones first, so that the Library is left as everybody else expects it. -quick leaves them out unless -phone asks for them.
            string path = Out("Builds/web"), small = null; ProjectSetup.Run();
            if (!Has("-quick") || Has("-phone"))
            {
                small = path.TrimEnd('/') + "-phone"; WebTextures.Use(true); var r = Make(BuildTarget.WebGL, small, BuildOptions.None); AssetReport.Write(r, small, "-phone"); if (r.summary.result != BuildResult.Succeeded) { WebTextures.Use(false); Finish(r); return; }
            }
            WebTextures.Use(false); Build(BuildTarget.WebGL, path, BuildOptions.None, () => WebPack.Run(path, small));
        }
        [MenuItem("Ebbfall/Build/macOS")] public static void Mac() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneOSX, Out("Builds/mac/Ebbfall.app"), BuildOptions.CompressWithLz4HC); }
        [MenuItem("Ebbfall/Build/Windows")] public static void Windows() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneWindows64, Out("Builds/windows/Ebbfall.exe"), BuildOptions.CompressWithLz4HC); }
        [MenuItem("Ebbfall/Build/Linux")] public static void Linux() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneLinux64, Out("Builds/linux/Ebbfall.x86_64"), BuildOptions.CompressWithLz4HC); }

        /// <summary>One installable file. The key comes from outside (tools/unity.sh passes it on): updates install over each other only while they are all signed with the same one.</summary>
        [MenuItem("Ebbfall/Build/Android")]
        public static void Android()
        {
            string key = Environment.GetEnvironmentVariable("EBBFALL_KEYSTORE"), pass = Environment.GetEnvironmentVariable("EBBFALL_KEYPASS"); bool own = !string.IsNullOrEmpty(key) && File.Exists(key); PlayerSettings.Android.useCustomKeystore = own;
            if (own) { PlayerSettings.Android.keystoreName = key; PlayerSettings.Android.keystorePass = PlayerSettings.Android.keyaliasPass = pass; PlayerSettings.Android.keyaliasName = "ebbfall"; } else Debug.Log("BUILD android: no EBBFALL_KEYSTORE, signed with the debug key of this machine");
            EditorUserBuildSettings.buildAppBundle = false; Build(BuildTarget.Android, Out("Builds/android/ebbfall.apk"), BuildOptions.CompressWithLz4HC);
        }
        /// <summary>An Xcode project; tools/ios.sh turns it into an app. IOSSim makes the kind the simulator runs.</summary>
        [MenuItem("Ebbfall/Build/iOS")] public static void IOS() { PlayerSettings.iOS.sdkVersion = iOSSdkVersion.DeviceSDK; Build(BuildTarget.iOS, Out("Builds/ios"), BuildOptions.CompressWithLz4HC); }
        public static void IOSSim() { PlayerSettings.iOS.sdkVersion = iOSSdkVersion.SimulatorSDK; Build(BuildTarget.iOS, Out("Builds/ios-sim"), BuildOptions.CompressWithLz4HC); }

        static void Build(BuildTarget target, string path, BuildOptions opt, Action then = null)
        {
            ProjectSetup.Run(); var r = Make(target, path, opt); AssetReport.Write(r, path);
            try { if (r.summary.result == BuildResult.Succeeded) then?.Invoke(); } catch (Exception e) { Debug.LogException(e); Debug.Log("BUILD failed while packing: " + e.Message); if (Application.isBatchMode) EditorApplication.Exit(1); return; }
            Finish(r);
        }
        static BuildReport Make(BuildTarget target, string path, BuildOptions opt) => BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(), locationPathName = path, target = target, targetGroup = BuildPipeline.GetBuildTargetGroup(target), options = opt });
        static void Finish(BuildReport r)
        {
            Debug.Log($"BUILD {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime}"); if (Application.isBatchMode) EditorApplication.Exit(r.summary.result == BuildResult.Succeeded ? 0 : 1);
        }
    }
}
