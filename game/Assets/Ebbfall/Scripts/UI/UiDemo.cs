using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Interface test switches, read from the command line on top of the DevBoot flags and ignored everywhere else.
    ///   -ui NAME      pause, settings, confirm, difficulty, won, lost, watch, hud, radio: open that state so it can be photographed
    ///   -demo N       the sandbox stands in for campaign mission N, with a full set of texts and nine neighbours on the chart
    ///   -progress N   the first N campaign missions are already done
    ///   -uiscale F    interface size
    /// </summary>
    public static class UiDemo
    {
        static string _mode; static bool _ready;
        static string Arg(string n) { var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, n); return i >= 0 && i + 1 < a.Length ? a[i + 1] : null; }

        public static void OnState(GameState s)
        {
            if (Application.platform == RuntimePlatform.WebGLPlayer || s == GameState.Boot) return;
            if (!_ready)
            {
                _ready = true; _mode = Arg("-ui"); if (Arg("-uiscale") != null) { SaveSystem.Data.Settings.UiScale = float.Parse(Arg("-uiscale"), System.Globalization.CultureInfo.InvariantCulture); SaveSystem.NotifySettingsChanged(); }
                if (Arg("-demo") != null) Dress(int.Parse(Arg("-demo"))); if (Arg("-progress") != null) Progress(int.Parse(Arg("-progress"))); if ((Arg("-demo") ?? Arg("-progress")) != null && s != GameState.Loading) { Game.I.SetState(s); return; }
            }
            if (string.IsNullOrEmpty(_mode)) return; var ui = UiRoot.I; string mode = _mode;
            if (s == GameState.Playing) { _mode = null; ui.StartCoroutine(Play(mode)); }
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
            var d = MissionDirector.I; yield return new WaitForSeconds(1.5f); var sq = SquadController.I;
            switch (mode)
            {
                case "pause": yield return new WaitForSeconds(2); Talk(0); Talk(1); Talk(2); UiRoot.I.Push(new PauseOverlay()); break;   // no time stop, or the harness clock would stop with it
                case "won": d.AddSalvage(237); d.Finish(true, null); break;
                case "lost": d.AddSalvage(64); d.Lose("All rigs lost."); break;
                case "watch": d.Def.IsSkirmish = true; d.Def.Title = "Tidewatch"; d.Wave = 14; d.Finish(false, "The tide took the last rig."); break;
                case "radio": for (int i = 0; i < 3; i++) { Talk(i); yield return new WaitForSeconds(2.5f); } GameEvents.RaiseDialogueEnded(); break;
                case "hud":
                    GameEvents.RaiseToast("Tanker 2 is under fire", ToastKind.Bad); GameEvents.RaiseToast("Pump house secure", ToastKind.Good); Talk(1); yield return new WaitForSeconds(0.8f); d.AddSalvage(45); GameEvents.RaiseCheckpointReached("Second toll station"); GameEvents.RaiseAlarmChanged(true);
                    d.Objectives.Add(new Objective { Id = "demo1", Text = "Hold the pump house", State = ObjectiveState.Active, Progress01 = 0.4f, SecondsLeft = 42, Markers = () => new[] { new Vector2(40, 60) } }); d.Objectives.Add(new Objective { Id = "demo2", Text = "Find the missing sounding book", State = ObjectiveState.Active, Optional = true, Target = 3, Count = 1, Markers = () => new[] { new Vector2(10, 12) } });
                    foreach (var o in d.Objectives) GameEvents.RaiseObjectiveChanged(o);
                    var foe = Unit.Nearest(Vector2.zero, 999, u => u.Team == Team.Authority); if (foe != null) GameEvents.RaiseBossChanged(foe.Label, "Captain Stroud's landship"); SaveSystem.Data.Settings.DamageNumbers = true;
                    for (int i = 0; i < 12 && sq.Active != null; i++) { var me = sq.Active; if (me.Hp01 < 0.3f) yield break; me.TakeDamage(new DamageInfo { Amount = me.MaxHp * 0.09f, Direction = Proj.Dir(i * 77), Point = me.Position, Source = foe }); yield return new WaitForSeconds(0.9f); }
                    break;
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

        /// <summary>Puts a full set of texts on the sandbox mission, so every page can be judged with realistic lengths.</summary>
        static void Dress(int n)
        {
            (string title, string place, string time, string sub, string goal, string extra, int act)[] t =
            {
                ("Salt and Rust", "The Flats, hull 114", "05:40", "Strip a wreck for water condensers before the Authority calls it theirs.", "Cut the condensers out of the wreck", "Bring home the ship's bell", 1),
                ("Toll Road", "The Causeway", "07:15", "The water toll has doubled. Break three stations and bring the tankers out.", "Break the three toll stations", "Leave no toll gun standing", 1),
                ("The Long Haul", "Open flats, storm rising", "11:20", "Four tankers, one salt storm, two roads to Pilings.", "Bring the tankers to Pilings", "Lose no tanker", 1),
                ("Pilings", "Pilings, stilt town", "16:05", "Stroud wants the pump houses. Nan Corrigal is not selling.", "Hold the three pump houses", "Keep all three pumps running", 1),
                ("Glasswater", "Survey station nine", "23:50", "Get a hydrologist out from under forty searchlights.", "Reach Dr Quennell", "Raise no alarm", 2),
                ("Old Marrow", "Marrow Pit", "08:30", "Something the size of a street is eating the ground under Pilings.", "Stop the excavator", "Save the survey trucks", 2),
                ("Thermals", "Thermal canyons", "13:10", "Fly the masts down one at a time.", "Cut the pumping masts", "Take the whole flight home", 2),
                ("Load-Bearing", "Survey lands", "19:45", "Three sub-stations in any order. They will notice each one.", "Put out the three sub-stations", "Leave the hospital line up", 2),
                ("High Ground", "Four hamlets", "04:20", "The first gate has gone. Everyone goes up the hill now.", "Get the haulers to the ridge", "Go back for the goats", 3),
                ("Ebbfall", "Cordon Gates", "06:00", "Open the sea.", "Hold the control house", "Let Lyle leave", 3)
            };
            string[] ids = { "kestrel", "bulwark", "lamprey", "anvil", "sandpiper", "petrel" }; var all = new List<MissionDef>();
            for (int i = 0; i < t.Length; i++)
            {
                var x = t[i]; var m = i + 1 == n ? SandboxMission.Definition : new MissionDef { Id = "demo_" + (i + 1), Create = SandboxMission.Definition.Create }; m.Number = i + 1; m.Act = x.act; m.Title = x.title; m.Location = x.place; m.Time = x.time; m.Subtitle = x.sub; m.Goals = new[] { x.goal, "Come home with at least one rig", "Keep the road open behind you" }; m.Optional = x.extra; m.DeckGunCharges = i == 0 ? 0 : 2; m.ParTime = 480; m.SquadSize = i < 2 ? 2 : 3; m.Required = new[] { "kestrel" }; m.Squad = new[] { "kestrel", "bulwark", "lamprey" }; all.Add(m);
                m.Briefing = Chat(); m.Debrief = Chat(); if (i % 3 == 1) m.Unlocks = new[] { ids[i % 6] }; if (i % 2 == 1) m.Intro = new List<StoryPanel> { new StoryPanel("act" + x.act + "_1", "Jory had never seen the sea. They had seen the hole it left, which was the same shape."), new StoryPanel("act" + x.act + "_2", "The toll went up on a Tuesday. By Wednesday there was a queue, and by Thursday there was a fence round the queue.") };
            }
            UiData.Override = all;
        }
    }
}
