using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Small paper slip that asks before something is lost.</summary>
    public class ConfirmOverlay : UiScreen
    {
        readonly string _title, _body, _yes; readonly Action _act;
        public ConfirmOverlay(string title, string body, string yes, Action act) { _title = title; _body = body; _yes = yes; _act = act; }
        protected override void Build()
        {
            Root.Add(Ui.Layer("dim")); var s = UiSheet.Paper("confirm", SheetEdge.Top | SheetEdge.Bottom); s.Add(Ui.Text(_title, "confirm-title")); s.Add(Ui.Text(_body, "body"));
            var no = new UiButton("Keep it", Host.Pop, "ghost"); s.Add(Ui.El("buttons", no, new UiButton(_yes, () => { Host.Pop(); _act(); }, "primary"))); Root.Add(s); FirstFocus = no; UiMotion.In(s, 0, 40, 0, 0.25f);
        }
    }

    /// <summary>Three sea states to choose from before a new campaign.</summary>
    public class DifficultyOverlay : UiScreen
    {
        protected override void Build()
        {
            Root.Add(SeaBed(0.12f)); var col = Ui.El("sea-states"); Root.Add(col); col.Add(Heading("New campaign", "What is the sea doing?", "centre")); var row = Ui.El("sea-row"); col.Add(row);
            for (int i = 0; i < 3; i++)
            {
                var d = (Difficulty)i; var b = new UiButton(UiData.DifficultyNames[i], () => Begin(d), "sea-card"); var wave = Ui.El("sea-wave"); var w = new UiTide { Level = 0.38f + i * 0.12f, Choppy = 0.35f + i * 1.15f }; wave.Add(w); b.Face.Insert(0, wave); b.Face.Add(Ui.Text(UiData.DifficultyNote(d), "sea-note")); w.Tick(i); _tides.Add(w); row.Add(b); if (i == 1) FirstFocus = b;
                UiMotion.In(b, 0, 60, 0.06f * i, 0.4f);
            }
            col.Add(Ui.Text("You can change this later on the chart.", "sea-foot"));
        }
        readonly List<UiTide> _tides = new List<UiTide>();
        protected override void Closed() => _tides.Clear();
        public override void Tick(float dt) { DriftSeaBed(dt); foreach (var t in _tides) t.Tick(dt); }
        static void Begin(Difficulty d) { SaveSystem.ResetCampaign(); SaveSystem.Data.Difficulty = d; SaveSystem.Save(); if (UiData.Campaign.Count > 0) Game.I.OpenBriefing(UiData.Campaign[0]); else Game.I.SetState(GameState.Campaign); }
    }

    /// <summary>Everything the player can tune, grouped on one sheet so nothing hides behind tabs.</summary>
    public class SettingsOverlay : UiScreen
    {
        ScrollView _scroll;
        protected override void Build()
        {
            // The browser or the window manager may have left full screen behind our back.
            var s = Save.Settings; if (!Application.isBatchMode) s.Fullscreen = Screen.fullScreen; Root.Add(Ui.Layer("dim")); var sheet = UiSheet.Paper("settings", SheetEdge.Left); sheet.Holes = false; Root.Add(sheet);
            sheet.Add(Ui.El("sheet-head", Heading("Harbour office", "Settings"), Ui.Grow(), new UiButton("Done", Host.Pop, "primary small")));
            var cols = Ui.El("settings-cols"); sheet.Add(cols); _scroll = new ScrollView(ScrollViewMode.Vertical); _scroll.AddToClassList("settings-scroll"); _scroll.horizontalScrollerVisibility = ScrollerVisibility.Hidden; cols.Add(_scroll); var l = _scroll.contentContainer;
            string Pct(float v) => Mathf.RoundToInt(v * 100) + "%";
            l.Add(Ui.Text("Sound", "group")); FirstFocus = Add(l, new UiSliderRow("Everything", s.Master, 0, 1, 0.05f, Pct, v => Put(() => s.Master = v)));
            l.Add(new UiSliderRow("Music", s.Music, 0, 1, 0.05f, Pct, v => Put(() => s.Music = v))); l.Add(new UiSliderRow("Guns and engines", s.Sfx, 0, 1, 0.05f, Pct, v => Put(() => s.Sfx = v))); l.Add(new UiSliderRow("Radio", s.Radio, 0, 1, 0.05f, Pct, v => Put(() => s.Radio = v)));
            l.Add(Ui.Text("Picture", "group")); l.Add(new UiChoiceRow("Detail", new[] { "Low", "Medium", "High" }, s.Quality, i => Put(() => s.Quality = i))); l.Add(new UiToggleRow("Fullscreen", s.Fullscreen, v => Put(() => s.Fullscreen = v)));
            l.Add(new UiSliderRow("Interface size", s.UiScale, 0.8f, 1.4f, 0.05f, Pct, v => Put(() => s.UiScale = v))); l.Add(new UiSliderRow("Camera shake", s.ScreenShake, 0, 1, 0.1f, Pct, v => Put(() => s.ScreenShake = v)));
            l.Add(Ui.Text("Reading and comfort", "group")); l.Add(new UiToggleRow("Radio subtitles", s.Subtitles, v => Put(() => s.Subtitles = v))); l.Add(new UiToggleRow("Damage numbers", s.DamageNumbers, v => Put(() => s.DamageNumbers = v)));
            l.Add(new UiToggleRow("Fewer flashes", s.ReduceFlashes, v => Put(() => s.ReduceFlashes = v))); l.Add(new UiToggleRow("Bold markers", s.HighContrastMarkers, v => Put(() => s.HighContrastMarkers = v)));
            var right = Controls(); cols.Add(right);
            if (Game.I.State != GameState.Playing && Save.Missions.Count > 0) { right.Add(Ui.Grow()); right.Add(Ui.El("row-buttons", new UiButton("Reset campaign", () => Host.Push(new ConfirmOverlay("Reset the campaign?", "Missions, bells, upgrades and salvage are all cleared. Settings stay.", "Reset", () => { SaveSystem.ResetCampaign(); Host.Pop(); Game.I.SetState(GameState.Title); })), "ghost small danger"))); }
            UiMotion.In(sheet, 80, 0, 0, 0.3f);
            Root.Add(PromptsAs("ink", ("Up Down", "D-pad", "Move"), ("Left Right", "D-pad", "Change"), ("Esc", "B", "Done")));
        }
        static T Add<T>(VisualElement p, T e) where T : VisualElement { p.Add(e); return e; }
        static void Put(Action a) { a(); SaveSystem.NotifySettingsChanged(); }

        static VisualElement Controls()
        {
            var c = Ui.El("controls"); c.Add(Ui.El("controls-head", Ui.Text("Controls", "group"), Ui.Grow(), Ui.Icon("keyboard", "controls-icon"), Ui.Icon("gamepad", "controls-icon pad-col")));
            void Line(string what, string a, PlayerAction k, PlayerAction? k2 = null)
            {
                string kb = PlayerInput.Glyph(k, InputDeviceKind.Keyboard), gp = PlayerInput.Glyph(k, InputDeviceKind.Gamepad); var l = Ui.El("ctl-keys", new UiKey(kb, kb, "fixed")); var r = Ui.El("ctl-keys", Pad(gp)); if (k2.HasValue) { string kb2 = PlayerInput.Glyph(k2.Value, InputDeviceKind.Keyboard); l.Add(new UiKey(kb2, kb2, "fixed")); r.Add(Pad(PlayerInput.Glyph(k2.Value, InputDeviceKind.Gamepad))); }
                c.Add(Ui.El("ctl", Ui.El("ctl-what", Ui.Text(what, "ctl-name"), Ui.Text(a, "ctl-note")), l, r));
            }
            Line("Drive", "", PlayerAction.Move); Line("Aim", "", PlayerAction.Aim); Line("Main gun", "Hold to keep firing", PlayerAction.Primary); Line("Second weapon", "", PlayerAction.Secondary); Line("Rig ability", "Dash, Brace, Weld and so on", PlayerAction.Ability);
            Line("Change rig", "Or press its number", PlayerAction.SwapPrev, PlayerAction.SwapNext); Line("Squad order", "Follow, Hold, Free fire", PlayerAction.Order); Line("Deck gun", "Call it onto the cursor", PlayerAction.DeckGun); Line("Pause", "", PlayerAction.Pause); return c;
        }
        static UiKey Pad(string g) { var k = new UiKey(g, g, "fixed pad-cap"); k.EnableInClassList("round", g.Length == 1); return k; }
    }

    /// <summary>Pause: the job so far on the left, what the radio has said on the right.</summary>
    public class PauseOverlay : UiScreen
    {
        protected override void Build()
        {
            var d = MissionDirector.I; var def = Game.I.Mission; Root.Add(Ui.Layer("dim")); var page = Ui.El("pause-page"); Root.Add(page);
            var left = UiSheet.Paper("pause-menu", SheetEdge.Right); page.Add(left); left.Add(Heading(def != null ? (def.IsSkirmish ? "Tidewatch" : $"Chart {def.Number:00}") : "Paused", def != null ? def.Title : "Paused")); left.Add(Ui.Text("The clock is stopped.", "pause-note"));
            var resume = new UiButton("Back to work", () => Game.I.SetPaused(false), "primary wide", "play"); left.Add(resume); FirstFocus = resume;
            bool check = d != null && d.CheckpointStage > 0;
            if (check) left.Add(new UiButton("Retry from checkpoint", () => Ask("Back to the checkpoint?", "You lose what has happened since the last stamp.", "Retry", Game.I.RetryCheckpoint), "ghost wide", "checkpoint"));
            left.Add(new UiButton("Restart mission", () => Ask("Restart the mission?", "Everything since the start of this mission is undone.", "Restart", Game.I.RestartMission), "ghost wide", "retry"));
            left.Add(new UiButton("Settings", () => Host.Push(new SettingsOverlay()), "ghost wide", "settings"));
            left.Add(new UiButton(def != null && def.IsSkirmish ? "Leave for the harbour" : "Leave for the chart", () => Ask("Leave the mission?", "Salvage picked up in this mission stays behind.", "Leave", () => Game.I.LeaveMission(def != null && def.IsSkirmish ? GameState.Title : GameState.Campaign)), "ghost wide", "home"));
            if (d != null)
            {
                var facts = Ui.El("pause-facts"); left.Add(Ui.Grow()); left.Add(facts); Fact(facts, "Time", Ui.Clock(d.Elapsed)); Fact(facts, "Kills", Ui.Num(d.Kills)); Fact(facts, "Rigs lost", Ui.Num(d.RigsLost)); Fact(facts, "Salvage", Ui.Num(d.Salvage));
                var right = Ui.El("pause-right"); page.Add(right); var goals = UiSheet.Ink("pause-goals", 0.95f); right.Add(goals); goals.Add(Ui.Text("The job", "ink-group"));
                foreach (var o in d.Objectives) { var row = Ui.El("goal " + o.State.ToString().ToLowerInvariant(), Ui.Icon(o.State == ObjectiveState.Done ? "objective_done" : o.State == ObjectiveState.Failed ? "objective_fail" : o.Optional ? "optional" : "objective", "goal-icon"), Ui.Text(o.Text + (o.Target > 0 ? $"  {o.Count}/{o.Target}" : ""), "goal-text")); goals.Add(row); }
                if (d.Objectives.Count == 0) goals.Add(Ui.Text("Nothing on the sheet yet.", "goal-text"));
                var log = UiSheet.Ink("pause-log", 0.95f); right.Add(log); log.Add(Ui.Text("Radio log", "ink-group")); var sc = new ScrollView(ScrollViewMode.Vertical); sc.AddToClassList("log-scroll"); sc.focusable = false; _log = sc; sc.horizontalScrollerVisibility = ScrollerVisibility.Hidden; log.Add(sc);
                var lines = Host.Hud.Log; string last = null;
                for (int i = 0; i < lines.Count; i++) { var l = lines[i]; var c = CharacterCatalog.Get(l.Speaker); if (l.Speaker != last) { var n = Ui.Text(c.Name, "log-name"); n.style.color = c.Color == Palette.Cobalt ? Palette.Hex(0x93A6F5) : c.Color; sc.Add(n); last = l.Speaker; } sc.Add(Ui.Text(l.Text, "log-line")); }
                if (lines.Count == 0) sc.Add(Ui.Text("Nothing on the air yet.", "log-line")); sc.schedule.Execute(() => sc.scrollOffset = new Vector2(0, 1e6f)).ExecuteLater(60); UiMotion.In(right, 50, 0, 0.05f, 0.3f);
            }
            UiMotion.In(left, -60, 0, 0, 0.28f); Root.Add(Prompts(("Up Down", "D-pad", "Choose"), ("Enter", "A", "Open"), ("Page Up Dn", "R stick", "Radio log"), ("Esc", "B", "Back to work")));
        }
        ScrollView _log;
        protected override void Closed() => _log = null;
        public override void Tick(float dt)
        {
            if (_log == null) return; var kb = Keyboard.current; var pad = Gamepad.current; float v = kb == null ? 0 : (kb.pageDownKey.isPressed ? 1 : 0) - (kb.pageUpKey.isPressed ? 1 : 0); if (pad != null && Mathf.Abs(pad.rightStick.y.ReadValue()) > 0.2f) v -= pad.rightStick.y.ReadValue();
            if (v != 0) _log.scrollOffset += new Vector2(0, v * dt * 1100);
        }
        static void Fact(VisualElement p, string k, string v) => p.Add(Ui.El("fact", Ui.Text(v, "fact-v"), Ui.Text(k, "fact-k")));
        static void Ask(string t, string b, string yes, Action a) => Host.Push(new ConfirmOverlay(t, b, yes, a));
        public override bool Back() { Game.I.SetPaused(false); return true; }
    }
}
