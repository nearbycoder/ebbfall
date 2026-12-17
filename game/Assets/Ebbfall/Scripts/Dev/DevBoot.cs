using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Headless test harness. Run a standalone player with -batchmode and these flags:
    ///   -mission ID [-stage N] [-squad a,b,c]   jump straight into a mission
    ///   -screen Title|Campaign|Briefing|Garage|Credits|Epilogue     open a menu screen (Briefing uses -mission)
    ///   -autopilot [-god]                       let the Autopilot play (god: squad cannot die)
    ///   -shotdir DIR -shotevery S               save PNGs of game + UI every S game seconds
    ///   -seconds S                              quit after S game seconds, or 6 after the mission ends unless -keys is playing
    ///   -nohud                                  leave the interface out of the PNGs
    ///   -savekey NAME                           save for real, in a drawer of its own (see SaveSystem), starting from what is in there: for tests of the saving, see tools/savetest.sh
    ///   -res 1920x1080   -fps 60                virtual resolution and fixed step (runs as fast as it can)
    /// Writes a one-line JSON summary to stdout prefixed with "DEVRESULT" and exits 0, or 2 if exceptions were logged.
    /// </summary>
    public class DevBoot : MonoBehaviour
    {
        static string[] _args; int _w = 1920, _h = 1080; RenderTexture _camRt, _uiRt, _out; Texture2D _read;
        int _shots; float _next, _every = 5, _limit = 30; string _dir; int _errors; string _firstError; bool _done; MissionResult _result;

        static string Arg(string name) { int i = Array.IndexOf(_args, name); return i >= 0 && i + 1 < _args.Length ? _args[i + 1] : null; }
        static bool Has(string name) => Array.IndexOf(_args, name) >= 0;
        static float F(string s) => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture);

        public static bool TryRun()
        {
            _args = Environment.GetCommandLineArgs();
            if (!Has("-mission") && !Has("-screen")) return false;
            SaveSystem.ReadOnly = true;
            var d = new GameObject("DevBoot").AddComponent<DevBoot>(); DontDestroyOnLoad(d.gameObject); d.Begin(); return true;
        }

        void Begin()
        {
            Application.logMessageReceived += (m, s, t) => { if (t == LogType.Exception || t == LogType.Error || t == LogType.Assert) { _errors++; if (_firstError == null) _firstError = m + " | " + s; } };
            if (Arg("-res") != null) { var p = Arg("-res").Split('x'); _w = int.Parse(p[0]); _h = int.Parse(p[1]); }
            Time.captureFramerate = Arg("-fps") != null ? int.Parse(Arg("-fps")) : 60; QualitySettings.vSyncCount = 0;
            _dir = Arg("-shotdir"); if (Arg("-shotevery") != null) _every = F(Arg("-shotevery")); if (Arg("-seconds") != null) _limit = F(Arg("-seconds")); if (Arg("-shotfrom") != null) _next = F(Arg("-shotfrom"));
            if (_dir != null)
            {
                Directory.CreateDirectory(_dir);
                _camRt = new RenderTexture(_w, _h, 24, RenderTextureFormat.ARGB32); _uiRt = new RenderTexture(_w, _h, 24, RenderTextureFormat.ARGB32); _out = new RenderTexture(_w, _h, 0, RenderTextureFormat.ARGB32);
                _read = new Texture2D(_w, _h, TextureFormat.RGB24, false);
                UiRoot.I.Panel.targetTexture = _uiRt; UiRoot.I.Panel.clearColor = true; UiRoot.I.Panel.colorClearValue = Color.clear;
            }
            GameEvents.MissionEnded += r => _result = r;
            var save = SaveSystem.Data; if (!SaveSystem.Testing)
            {
                foreach (var r in UnitCatalog.PlayerRigs) if (!save.UnlockedRigs.Contains(r)) save.UnlockedRigs.Add(r);
                if (save.Salvage < 900) save.Salvage = 900; save.Run = new SavedRun();      // whatever the owner of this machine has left half done must not turn up in a test
            }
            string mid = Arg("-mission"); var m = mid != null ? MissionCatalog.Get(mid) : null;
            if (mid != null && m == null) { Debug.LogError("Unknown mission " + mid); Quit(); return; }
            if (Has("-screen"))
            {
                var st = (GameState)Enum.Parse(typeof(GameState), Arg("-screen"), true);
                if (m != null) Game.I.OpenBriefing(m);
                Game.I.SetState(st); if (Has("-autopilot")) Autopilot.Enable(Has("-god"));
            }
            else
            {
                var squad = Arg("-squad") != null ? Arg("-squad").Split(',') : m.Squad;
                Game.I.DevStart(m, squad, Arg("-stage") != null ? int.Parse(Arg("-stage")) : 0);
                if (Probe.Wanted) { _limit = 1e6f; Probe.Begin(); }
                if (Has("-autopilot")) Autopilot.Enable(Has("-god"));
            }
            StartCoroutine(Loop());
        }

        IEnumerator Loop()
        {
            float start = Time.time; float endAt = -1;
            while (Time.time - start < _limit)
            {
                yield return null;
                if (_dir != null && CameraRig.I != null && CameraRig.I.Cam.targetTexture != _camRt) CameraRig.I.Cam.targetTexture = _camRt;
                if (_dir != null && Time.time - start >= _next) { _next += _every; yield return Shot(); }
                if (_result != null && endAt < 0 && !Has("-keys")) endAt = Time.time + 6;
                if (endAt > 0 && Time.time > endAt) break;
            }
            if (_dir != null) yield return Shot();
            Quit();
        }

        IEnumerator Shot()
        {
            yield return new WaitForEndOfFrame();
            var cmd = new CommandBuffer();
            var mat = new Material(Shader.Find("Hidden/Ebbfall/Composite"));
            mat.SetTexture("_UiTex", Has("-nohud") ? (Texture)Texture2D.blackTexture : _uiRt);
            if (CameraRig.I != null) cmd.Blit(_camRt, _out, mat, 0); else { cmd.SetRenderTarget(_out); cmd.ClearRenderTarget(false, true, Palette.Deep); cmd.SetGlobalFloat("_x", 0); cmd.Blit(_uiRt, _out, mat, 1); }
            Graphics.ExecuteCommandBuffer(cmd); cmd.Release();
            var prev = RenderTexture.active; RenderTexture.active = _out; _read.ReadPixels(new Rect(0, 0, _w, _h), 0, 0); _read.Apply(); RenderTexture.active = prev;
            File.WriteAllBytes(Path.Combine(_dir, $"shot_{_shots++:000}.png"), _read.EncodeToPNG()); Destroy(mat);
        }

        internal static void End() => FindAnyObjectByType<DevBoot>()?.Quit();
        void Quit()
        {
            if (_done) return; _done = true; var d = MissionDirector.I;
            string obj = ""; if (d != null) foreach (var o in d.Objectives) obj += $"{o.Id}:{o.State}:{o.Count}/{o.Target};";
            string Esc(string s) => s == null ? "" : s.Replace("\\", "/").Replace("\"", "'").Replace("\n", " ");
            string won = _result == null ? "null" : _result.Won ? "true" : "false";
            Console.WriteLine($"DEVRESULT {{\"won\":{won},\"reason\":\"{Esc(_result?.Reason)}\",\"elapsed\":{(d != null ? d.Elapsed : 0):0.0},\"stage\":{(d != null ? d.Stage : -1)},\"kills\":{(d != null ? d.Kills : 0)},\"rigsLost\":{(d != null ? d.RigsLost : 0)},\"salvage\":{(d != null ? d.Salvage : 0)},\"shots\":{_shots},\"errors\":{_errors},\"firstError\":\"{Esc(_firstError)}\",\"objectives\":\"{Esc(obj)}\"}}");
            Application.Quit(_errors > 0 ? 2 : 0);
        }
    }
}
