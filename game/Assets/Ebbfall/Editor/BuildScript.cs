using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Ebbfall.EditorTools
{
    /// <summary>Command line builds: Unity -batchmode -quit -executeMethod Ebbfall.EditorTools.BuildScript.Dev|Web|Mac|Windows|Linux -out PATH</summary>
    public static class BuildScript
    {
        static string Out(string def) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, "-out"); return i >= 0 ? a[i + 1] : def; }
        public static void Setup() => ProjectSetup.Run();
        [MenuItem("Ebbfall/Build/Dev player (macOS)")] public static void Dev() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); Build(BuildTarget.StandaloneOSX, Out("Builds/dev/Ebbfall.app"), BuildOptions.None); }
        [MenuItem("Ebbfall/Build/WebGL")] public static void Web() { PlayerSettings.WebGL.template = Directory.Exists("Assets/WebGLTemplates/Ebbfall") ? "PROJECT:Ebbfall" : "APPLICATION:Default"; Build(BuildTarget.WebGL, Out("Builds/web"), BuildOptions.None); }
        [MenuItem("Ebbfall/Build/macOS")] public static void Mac() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); UnityEditor.OSXStandalone.UserBuildSettings.architecture = OSArchitecture.x64ARM64; Build(BuildTarget.StandaloneOSX, Out("Builds/mac/Ebbfall.app"), BuildOptions.None); }
        [MenuItem("Ebbfall/Build/Windows")] public static void Windows() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); Build(BuildTarget.StandaloneWindows64, Out("Builds/windows/Ebbfall.exe"), BuildOptions.None); }
        [MenuItem("Ebbfall/Build/Linux")] public static void Linux() { PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); Build(BuildTarget.StandaloneLinux64, Out("Builds/linux/Ebbfall.x86_64"), BuildOptions.None); }

        static void Build(BuildTarget target, string path, BuildOptions opt)
        {
            ProjectSetup.Run();
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(), locationPathName = path, target = target, targetGroup = BuildPipeline.GetBuildTargetGroup(target), options = opt });
            Debug.Log($"BUILD {r.summary.result} {r.summary.totalSize / 1048576} MB {r.summary.totalTime}");
            if (Application.isBatchMode) EditorApplication.Exit(r.summary.result == BuildResult.Succeeded ? 0 : 1);
        }
    }
}
