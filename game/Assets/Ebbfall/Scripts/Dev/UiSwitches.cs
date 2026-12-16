using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Interface test switches, read from the command line on top of the DevBoot flags and ignored everywhere else.
    ///   -ui NAME      pause, settings, confirm, difficulty, won, lost, watch, radio: open that state so it can be photographed
    ///                 lab (with -labpage 0..4): every part of the interface kit; sea: the in-game sample made from it, flood: the tide over the running game, check: input tests of the kit (SEACHECK lines in the log)
    ///   -progress N   the first N campaign missions are already done
    ///   -uiscale F    interface size
    ///   -calm         reduced motion, as if Fewer flashes was on
    ///   -keys "..."   play the interface with made-up input, see Dev/UiKeys.cs
    /// </summary>
    public static class UiSwitches
    {
        static string _mode; static bool _ready, _web, _keys;

        public static void OnState(GameState s)
        {
            if (s == GameState.Boot) return;
            if (!_ready)
            {
                _ready = true; _mode = UiArgs.Get("ui"); if (UiArgs.Get("uiscale") != null) { SaveSystem.Data.Settings.UiScale = float.Parse(UiArgs.Get("uiscale"), System.Globalization.CultureInfo.InvariantCulture); SaveSystem.NotifySettingsChanged(); }
                if (UiArgs.Has("calm")) { SaveSystem.Data.Settings.ReduceFlashes = true; SaveSystem.NotifySettingsChanged(); }
                if (UiArgs.Get("progress") != null) Progress(int.Parse(UiArgs.Get("progress"))); if (UiArgs.Get("progress") != null && s != GameState.Loading) { Game.I.SetState(s); return; }
            }
            if (!_keys && UiArgs.Get("keys") != null) { _keys = true; UiRoot.I.StartCoroutine(UiKeys.Run(UiArgs.Get("keys"))); }
            // The harness cannot read the page address, so a web build is steered from here.
            if (s == GameState.Title && Application.platform == RuntimePlatform.WebGLPlayer && !_web) { _web = true; var d = MissionCatalog.Get(UiArgs.Get("mission")); if (d != null) { SaveSystem.ReadOnly = true; Game.I.DevStart(d, d.Squad, 0); if (UiArgs.Has("autopilot")) Autopilot.Enable(true); return; } }
            if (string.IsNullOrEmpty(_mode)) return; var ui = UiRoot.I; string mode = _mode;
            if (s == GameState.Playing) { _mode = null; ui.StartCoroutine(Play(mode)); }
            else if (mode == "lab" && s != GameState.Loading) { _mode = null; ui.Push(new SeaLab()); }
            else if (mode == "check" && s != GameState.Loading) { _mode = null; ui.Push(new SeaChecks()); }
            else if (mode == "settings") { _mode = null; ui.Push(new SettingsOverlay()); }
            else if (mode == "difficulty") { _mode = null; ui.Push(new DifficultyOverlay()); }
            else if (mode == "confirm") { _mode = null; ui.Push(new ConfirmOverlay("Start the log again?", "This clears every mission, bell, rig upgrade and all salvage. Your settings stay as they are.", "Start again", () => { })); }
        }

        static void Progress(int n)
        {
            var d = SaveSystem.Data; d.Missions.Clear(); int i = 0; foreach (var m in UiData.Campaign) { if (i >= n) break; d.Missions.Add(new MissionRecord { Id = m.Id, Bells = 1 + (i * 2 + 2) % 3, BestTime = 300 + i * 47 }); i++; }
        }

        static System.Collections.IEnumerator Play(string mode)
        {
            var d = MissionDirector.I; yield return new WaitForSeconds(1.5f);
            switch (mode)
            {
                case "lab": UiRoot.I.Push(new SeaLab()); break;
                case "sea":
                    UiRoot.I.Push(new SeaScene()); yield return new WaitForSeconds(2); Talk(1); yield return new WaitForSeconds(5); GameEvents.RaiseCheckpointReached("Second toll station"); yield return new WaitForSeconds(3); Talk(2);
                    var big = Unit.Nearest(Vector2.zero, 999, u => u.Team == Team.Authority); if (big != null) GameEvents.RaiseBossChanged(big.Label, "Foreclosure"); break;
                case "flood": yield return new WaitForSeconds(2); UiRoot.I.Push(new SeaFlood()); break;
                case "pause": yield return new WaitForSeconds(2); Talk(0); Talk(1); Talk(2); UiRoot.I.Push(new PauseOverlay()); break;   // no time stop, or the harness clock would stop with it
                case "won": d.AddSalvage(237); d.Finish(true, null); break;
                case "lost": d.AddSalvage(64); d.Lose("All rigs lost."); break;
                case "watch": d.Def.IsSkirmish = true; d.Def.Title = "Tidewatch"; d.Wave = 14; d.Finish(false, "The tide took the last rig."); break;
                case "radio": for (int i = 0; i < 3; i++) { Talk(i); yield return new WaitForSeconds(2.5f); } GameEvents.RaiseDialogueEnded(); break;
            }
        }
        static void Talk(int i) => GameEvents.RaiseDialogueStarted(Chat()[i]);
        static List<DialogueLine> Chat() => new List<DialogueLine>
        {
            new DialogueLine("oda", "Three toll stations between you and the water, Marshal. They have put the price up twice since breakfast."),
            new DialogueLine("jory", "I can see the first one from here. It has a little roof. Who builds a toll station with a little roof?"),
            new DialogueLine("stroud", "Good morning, Halyard. I would ask you to turn round, but I have already filled in the paperwork for your not doing so."),
            new DialogueLine("brakka", "I used to work that station. The gun on the left sticks. Go left.")
        };
    }
}
