using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>Command line builds: Unity -batchmode -quit -executeMethod Ebbfall.EditorTools.BuildScript.Dev|Web|Mac|Windows|Linux -out PATH. The ones that ship pack their data (LZ4HC); the dev player leaves it raw, which builds in seconds.</summary>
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
            string path = Out("Builds/web"); Build(BuildTarget.WebGL, path, BuildOptions.None, () => WebPack.Run(path));
        }
        [MenuItem("Ebbfall/Build/macOS")] public static void Mac() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneOSX, Out("Builds/mac/Ebbfall.app"), BuildOptions.CompressWithLz4HC); }
        [MenuItem("Ebbfall/Build/Windows")] public static void Windows() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneWindows64, Out("Builds/windows/Ebbfall.exe"), BuildOptions.CompressWithLz4HC); }
        [MenuItem("Ebbfall/Build/Linux")] public static void Linux() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.CoreCLR); Build(BuildTarget.StandaloneLinux64, Out("Builds/linux/Ebbfall.x86_64"), BuildOptions.CompressWithLz4HC); }

        static void Build(BuildTarget target, string path, BuildOptions opt, Action then = null)
        {
            ProjectSetup.Run();
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(), locationPathName = path, target = target, targetGroup = BuildPipeline.GetBuildTargetGroup(target), options = opt });
            AssetReport.Write(r, path); if (r.summary.result == BuildResult.Succeeded) then?.Invoke(); Debug.Log($"BUILD {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime}");
            if (Application.isBatchMode) EditorApplication.Exit(r.summary.result == BuildResult.Succeeded ? 0 : 1);
        }
    }
}
