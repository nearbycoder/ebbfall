using System.Collections;
using System.Globalization;
using System.IO;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Plays the interface from a list of made-up key presses, pad buttons, clicks and taps, through the real input path: add -keys "..." to a harness run.
    ///   w:1.5 wait | k:DownArrow tap a key | h:S:1 hold it | p:South tap a pad button | s:0,-1 push the left stick | m:.3,.5 move the mouse (share of the screen from
    ///   the top left) | c:.3,.5 click | d:.3,.5,.6,.5 drag | t:.3,.5 tap with a finger | td:.3,.5,.6,.5 drag with a finger | play:1 from here the fingers are for the thumb controls of a mission, play:0 for pages again | shot or shot:name save a picture, also while paused | burst:8,0.1 pictures that far apart | until:Playing wait for that state |
    ///   until:Debrief,300 wait longer than the usual 40 s | stage:2,300 wait until that checkpoint is reached | quit close the game, in the middle of whatever it is doing | wipe throw the save of a -savekey test away |
    ///   say log page, state and highlight | is:PauseOverlay an error unless that page is in front | at:Settings an error unless that is highlighted |
    ///   half:m01,2,kestrel,bulwark an error unless that job is stored half done, half:none unless none is | in:m01,2,kestrel,bulwark an error unless that job runs from that checkpoint with that crew
    /// Its clock is frames, so it works while the game is paused.
    /// </summary>
    static class UiKeys
    {
        static int _n; static string _dir; static Keyboard _kb; static Mouse _ms; static Gamepad _gp; static Touchscreen _ts; static float _t;
        static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        // The toolkit flips screen positions with the window's height even when the interface is drawn into a picture.
        static Vector2 At(string x, string y) => new Vector2(F(x) * W, (_play ? H : Screen.height) - F(y) * H); static bool _play;
        static int W => UiRoot.I.Panel.targetTexture != null ? UiRoot.I.Panel.targetTexture.width : Screen.width; static int H => UiRoot.I.Panel.targetTexture != null ? UiRoot.I.Panel.targetTexture.height : Screen.height;
        static IEnumerator Frames(int n) { while (n-- > 0) { yield return null; _t += 1f / Mathf.Max(1, Time.captureFramerate); } }
        static IEnumerator Wait(float s) => Frames(Mathf.RoundToInt(s * Mathf.Max(1, Time.captureFramerate)));

        public static IEnumerator Run(string script)
        {
            _dir = UiArgs.Get("shotdir"); InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus; _kb = Keyboard.current ?? InputSystem.AddDevice<Keyboard>(); _ms = Mouse.current ?? InputSystem.AddDevice<Mouse>(); yield return Frames(4);
            foreach (var raw in script.Split(new[] { ' ', ';' }, System.StringSplitOptions.RemoveEmptyEntries))
            {
                int c = raw.IndexOf(':'); string op = c < 0 ? raw : raw.Substring(0, c), arg = c < 0 ? "" : raw.Substring(c + 1); var a = arg.Split(',', ':');
                switch (op)
                {
                    case "w": yield return Wait(F(arg)); break;
                    case "k": case "h": var key = (Key)System.Enum.Parse(typeof(Key), a[0], true); InputSystem.QueueStateEvent(_kb, new KeyboardState(key)); yield return op == "h" ? Wait(F(a[1])) : Frames(3); InputSystem.QueueStateEvent(_kb, new KeyboardState()); yield return Frames(3); break;
                    case "p": _gp ??= InputSystem.AddDevice<Gamepad>(); yield return Frames(1); InputSystem.QueueStateEvent(_gp, new GamepadState().WithButton((GamepadButton)System.Enum.Parse(typeof(GamepadButton), a[0], true))); yield return Frames(3); InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return Frames(3); break;
                    case "s": _gp ??= InputSystem.AddDevice<Gamepad>(); yield return Frames(1); InputSystem.QueueStateEvent(_gp, new GamepadState { leftStick = new Vector2(F(a[0]), F(a[1])) }); yield return Frames(3); InputSystem.QueueStateEvent(_gp, new GamepadState()); yield return Frames(3); break;
                    case "m": yield return Point(At(a[0], a[1]), false); break;
                    case "c": var p = At(a[0], a[1]); yield return Point(p + Vector2.one * 3, false); yield return Point(p, false); yield return Point(p, true); yield return Point(p, false); break;
                    case "d": Vector2 from = At(a[0], a[1]), to = At(a[2], a[3]); yield return Point(from, false); for (int i = 0; i <= 8; i++) yield return Point(Vector2.Lerp(from, to, i / 8f), true); yield return Point(to, false); break;
                    case "t": _ts ??= InputSystem.AddDevice<Touchscreen>(); yield return Frames(1); Touch(At(a[0], a[1]), UnityEngine.InputSystem.TouchPhase.Began); yield return Frames(3); Touch(At(a[0], a[1]), UnityEngine.InputSystem.TouchPhase.Ended); yield return Frames(3); break;
                    case "play": _play = arg == "1"; break;
                    case "td": _ts ??= InputSystem.AddDevice<Touchscreen>(); yield return Frames(1); Touch(At(a[0], a[1]), UnityEngine.InputSystem.TouchPhase.Began); yield return Frames(2); for (int i = 1; i <= 8; i++) { Touch(Vector2.Lerp(At(a[0], a[1]), At(a[2], a[3]), i / 8f), UnityEngine.InputSystem.TouchPhase.Moved); yield return Frames(2); } Touch(At(a[2], a[3]), UnityEngine.InputSystem.TouchPhase.Ended); yield return Frames(3); break;
                    case "shot": yield return Shot(arg); break;
                    case "burst": for (int i = 0; i < (int)F(a[0]); i++) { yield return Shot(""); yield return Wait(F(a[1])); } break;
                    case "until": for (float end = _t + (a.Length > 1 ? F(a[1]) : 40); _t < end && (Game.I.State.ToString() != a[0] || UiRoot.I.Washing);) yield return Frames(1); if (Game.I.State.ToString() != a[0]) Debug.LogError("UIKEYS FAIL waited for " + arg + ", have " + Now); else Debug.Log("UIKEYS " + Now); break;
                    case "stage": for (float end = _t + (a.Length > 1 ? F(a[1]) : 40); _t < end && (MissionDirector.I == null || MissionDirector.I.CheckpointStage < int.Parse(a[0]));) yield return Frames(1); if (MissionDirector.I == null || MissionDirector.I.CheckpointStage < int.Parse(a[0])) Debug.LogError("UIKEYS FAIL waited for checkpoint " + arg + ", have " + Now); else Debug.Log("UIKEYS ok " + Job + ", " + Now); break;
                    case "half": var r = Game.Waiting; string half = r == null ? "none" : r.Mission + "," + r.Stage + "," + string.Join(",", r.Squad); if (half != arg) Debug.LogError("UIKEYS FAIL wanted " + arg + " stored, have " + half); else Debug.Log("UIKEYS ok stored " + half + (r == null ? "" : $" \"{r.Label}\" {r.Time:0.0}s salvage {r.Salvage} {r.Difficulty} notes [{r.Notes}]")); break;
                    case "in": if (!Job.StartsWith(arg + " ")) Debug.LogError("UIKEYS FAIL wanted " + arg + " running, have " + Job); else Debug.Log("UIKEYS ok running " + Job); break;
                    case "quit": Debug.Log("UIKEYS quit " + Now); DevBoot.End(); yield break;
                    case "wipe": SaveSystem.Wipe(); break;
                    case "say": Debug.Log("UIKEYS " + Now); break;
                    case "is": if (UiRoot.I.Front == null || UiRoot.I.Front.GetType().Name != arg) Debug.LogError("UIKEYS FAIL wanted " + arg + ", have " + Now); else Debug.Log("UIKEYS ok " + Now); break;
                    case "at": if (Lit != arg.Replace('_', ' ')) Debug.LogError("UIKEYS FAIL wanted " + arg + " lit, have " + Now); else Debug.Log("UIKEYS ok " + Now); break;
                    default: Debug.LogError("UIKEYS does not know " + raw); break;
                }
            }
            Debug.Log("UIKEYS done " + Now); Time.timeScale = 1;       // or a run that ends on the pause page would never end
        }
        static string Lit { get { var f = UiRoot.I.Document.rootVisualElement.focusController?.focusedElement as UnityEngine.UIElements.VisualElement; if (f == null) return "nothing"; foreach (var e in UnityEngine.UIElements.UQueryExtensions.Query<SeaWord>(f).ToList()) return e.Text; return f.GetType().Name; } }
        static string Job { get { var d = MissionDirector.I; return d == null ? "nothing" : d.Def.Id + "," + d.CheckpointStage + "," + string.Join(",", d.SquadIds) + $" stage {d.Stage} at {d.Elapsed:0.0}s salvage {d.Salvage} {Balance.Level} notes [{d.Script.Pack(d.CheckpointStage)}]"; } }
        static string Now => $"{_t:0.0}s page {(UiRoot.I.Front == null ? "none" : UiRoot.I.Front.GetType().Name)} state {Game.I.State} paused {Game.I.Paused} washing {UiRoot.I.Washing} device {PlayerInput.Device} lit {Lit}, {UiRoot.I.Size.x:0}x{UiRoot.I.Size.y:0} units, {Fidelity.Describe}, {SaveSystem.Data.Difficulty}, {SaveSystem.Data.Missions.Count} done, {SaveSystem.Data.Salvage} salvage";
        static IEnumerator Point(Vector2 at, bool down) { var s = new MouseState { position = at, delta = at - _ms.position.ReadValue() }; if (down) s = s.WithButton(MouseButton.Left); InputSystem.QueueStateEvent(_ms, s); yield return Frames(2); }
        static void Touch(Vector2 at, UnityEngine.InputSystem.TouchPhase phase) => InputSystem.QueueStateEvent(_ts, new TouchState { touchId = 1, position = at, phase = phase });

        static IEnumerator Shot(string name)
        {
            yield return new WaitForEndOfFrame(); var ui = UiRoot.I.Panel.targetTexture; if (_dir == null || ui == null) yield break; var outRt = RenderTexture.GetTemporary(W, H, 0, RenderTextureFormat.ARGB32); var cmd = new CommandBuffer(); var mat = new Material(Shader.Find("Hidden/Ebbfall/Composite")); mat.SetTexture("_UiTex", ui); var cam = CameraRig.I != null ? CameraRig.I.Cam.targetTexture : null;
            if (cam != null) cmd.Blit(cam, outRt, mat, 0); else { cmd.SetRenderTarget(outRt); cmd.ClearRenderTarget(false, true, Palette.Deep); cmd.Blit(ui, outRt, mat, 1); } Graphics.ExecuteCommandBuffer(cmd); cmd.Release(); var read = new Texture2D(W, H, TextureFormat.RGB24, false); var was = RenderTexture.active; RenderTexture.active = outRt; read.ReadPixels(new Rect(0, 0, W, H), 0, 0); read.Apply(); RenderTexture.active = was; RenderTexture.ReleaseTemporary(outRt);
            File.WriteAllBytes(Path.Combine(_dir, $"k{_n++:00}{(name == "" ? "" : "_" + name)}.png"), read.EncodeToPNG()); Object.Destroy(read); Object.Destroy(mat);
        }
    }
}
