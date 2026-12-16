using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Curtain between menu and mission: the water closes over the page, then drops away from the battlefield.</summary>
    public class LoadingScreen : UiScreen
    {
        static readonly string[] Tips =
        {
            "Squadmates shoot what you shoot. Point first, then look away.", "The Authority's heavy tanks are slow to turn. Go round.", "Bulwark takes a quarter of the damage from the front while it braces.",
            "A rig in shallow water is slow. A rig in deep water is a wreck.", "Kestrel can run over drones and light cars if it is dashing.", "Anvil cannot hit what is standing next to it. Neither can its driver.",
            "Hold your squad back, scout with one rig, then call them in.", "Smoke blinds missile trucks as well as gunners.", "Salvage is paid out when the job is done, not before.", "Homing missiles lose interest in a hovercraft that skips.",
            "Petrel goes anywhere and survives very little of it.", "Lamprey can weld whoever is close, including whoever is complaining.", "The deck gun takes a few seconds to arrive. Aim where they are going.", "Three bells for a mission done well. One for a mission done."
        };
        static int _tip = -1; UiTide _tide; VisualElement _body; Label _dots;
        protected override void Build()
        {
            if (_tip < 0) _tip = UnityEngine.Random.Range(0, Tips.Length); _tip = (_tip + 1) % Tips.Length; var m = Game.I.Mission; Root.style.opacity = 1; Ui.Move(Root, 0, 0); Root.pickingMode = PickingMode.Position;
            Root.Add(SeaBed(0.18f)); _tide = new UiTide { Level = 0.42f }; _tide.Tick(3); Root.Add(_tide); _body = Ui.El("loading"); Root.Add(_body);
            if (m != null) { _body.Add(Ui.Text(m.IsSkirmish ? "Tidewatch" : $"Chart {m.Number:00}", "over")); _body.Add(Ui.Text(m.Title, "loading-title")); _body.Add(Ui.Text(m.Location + "   " + m.Time, "loading-place")); }
            _body.Add(Ui.El("loading-rule")); _body.Add(Ui.Text(Tips[_tip], "loading-tip"));
        }
        public override void Tick(float dt) { DriftSeaBed(dt); _tide?.Tick(dt); }
        /// <summary>Called when the mission is running underneath.</summary>
        public void Lift(Action done) { Root.pickingMode = PickingMode.Ignore; Ui.IgnorePicking(Root); UiMotion.Play(Root, 0.15f, 0.55f, t => { float k = t * t; Ui.Move(Root, 0, Host.Size.y * 1.15f * k); }, done); }
    }

    /// <summary>After a mission: a stamped haul report for a win, a forfeiture notice from the Authority for a loss.</summary>
    public class DebriefScreen : UiScreen
    {
        UiStoryPlayer _story; UiDialogue _talk; MissionResult _r; readonly List<Counter> _counters = new List<Counter>();
        class Counter { public Label L; public float T, Delay; public int To; public bool Clock; public int Shown = -1; }

        protected override void Build()
        {
            _r = Game.I.LastResult; _story = null; _talk = null; _counters.Clear(); if (_r == null) { Root.Add(SeaBed()); return; }
            if (_r.Mission.IsSkirmish && _r.Wave > Save.SkirmishBest) { _best = true; Save.SkirmishBest = _r.Wave; SaveSystem.Save(); } else _best = false;
            if (_r.Won && _r.Mission.Outro.Count > 0 && !UiData.IsLast(_r.Mission)) { _story = new UiStoryPlayer(_r.Mission.Outro, Report, "Skip"); Root.Add(_story); FirstFocus = _story; } else Report();
        }
        bool _best;
        void Report() { Root.Clear(); _story = null; if (_r.Won) Won(); else if (_r.Mission.IsSkirmish) Watch(); else Lost(); Root.Query<UiKey>().ForEach(k => k.Refresh()); Host.Focus(FirstFocus); }

        void Line(VisualElement p, string k, int to, bool clock, float delay, string note = null)
        {
            var v = Ui.Text("", "report-v"); var row = Ui.El("report-row", Ui.Text(k, "report-k"), Ui.El("report-dots"), v); if (note != null) row.Add(Ui.Text(note, "report-note")); p.Add(row); UiMotion.In(row, 0, 14, delay, 0.25f); _counters.Add(new Counter { L = v, To = to, Clock = clock, Delay = delay + 0.1f });
        }
        VisualElement Frame(string cls) { Root.Add(Ui.Layer("dim heavy")); var page = Ui.El("debrief " + cls); Root.Add(page); return page; }

        void Won()
        {
            var m = _r.Mission; var page = Frame("won"); var s = UiSheet.Paper("report", SheetEdge.Left | SheetEdge.Right); s.CropMarks = true; page.Add(s);
            s.Add(Ui.El("report-head", Ui.Text("Halyard Company", "report-firm"), Ui.Grow(), Ui.Text($"Haul report {m.Number:00}", "report-form"))); s.Add(Ui.Text(m.Title, "report-title")); s.Add(Ui.Text(m.Location + "   " + m.Time, "report-place"));
            var rows = Ui.El("report-rows"); s.Add(rows); Line(rows, "Time", Mathf.FloorToInt(_r.Time), true, 0.45f, "good time " + Ui.Clock(m.ParTime)); Line(rows, "Machines stopped", _r.Kills, false, 0.6f); Line(rows, "Rigs lost", _r.RigsLost, false, 0.75f); Line(rows, "Salvage brought home", _r.Salvage, false, 0.9f);
            if (!string.IsNullOrEmpty(m.Optional)) { var x = Ui.El("report-row", Ui.Text("Extra job", "report-k"), Ui.El("report-dots"), Ui.Text(m.Optional, "report-extra"), Ui.Icon(_r.OptionalDone ? "check" : "cross", _r.OptionalDone ? "report-mark" : "report-mark no")); rows.Add(x); UiMotion.In(x, 0, 14, 1.05f, 0.25f); }
            var bells = Ui.El("bells"); s.Add(bells); bool[] got = { true, _r.RigsLost == 0, _r.Bells - 1 - (_r.RigsLost == 0 ? 1 : 0) > 0 }; string[] why = { "Job done", "No rigs lost", string.IsNullOrEmpty(m.Optional) || got[2] && !_r.OptionalDone ? "In good time" : "The extra job" }; int n = 0;
            for (int i = 0; i < 3; i++)
            {
                var ic = Ui.Icon(got[i] ? "bell" : "bell_empty", got[i] ? "bell-icon got" : "bell-icon"); bells.Add(Ui.El("bell-cell", ic, Ui.Text(why[i], "bell-k"))); if (!got[i]) { ic.style.opacity = 0.35f; continue; }
                n++; int ring = n; float at = 1.7f + i * 0.55f; bool rung = false; UiMotion.Play(ic, at, 1.1f, t => { ic.style.opacity = Mathf.Clamp01(t * 8); float k = t < 0.15f ? Mathf.Lerp(1.8f, 1, t / 0.15f) : 1; Ui.Scale(ic, k, k); ic.style.rotate = new Rotate(Mathf.Sin(t * 26) * 22 * (1 - t) * (1 - t)); if (!rung && t > 0.1f) { rung = true; AudioDirector.PlayUi("bell_" + ring); } });
            }
            var stamp = new UiStamp("Delivered", DateLine(m), Palette.Tide, Palette.Salt, -8, "report-stamp"); s.Add(stamp); UiMotion.Thump(stamp, 1.15f, Ui.Stamp);

            var side = Ui.El("debrief-side"); page.Add(side); _talk = new UiDialogue("stacked"); side.Add(_talk); _talk.Play(m.Debrief); _talk.Finished += () => { if (_talk.focusController?.focusedElement == _talk) Host.Focus(FirstFocus = _afterTalk); }; UiMotion.In(_talk, 60, 0, 0.5f);
            foreach (var u in m.Unlocks) { var def = UnitCatalog.Get(u); var card = UiSheet.Bone("joined", SheetEdge.Left); card.Add(Ui.Icon(Ui.RigIcon(u), "joined-icon")); card.Add(Ui.El("joined-t", Ui.Text("Joins the company", "over"), Ui.Text(def.Name, "joined-name"), Ui.Text(def.Blurb, "joined-blurb"))); side.Add(card); UiMotion.In(card, 60, 0, 1.3f); }
            side.Add(Ui.Grow()); var next = UiData.After(m); var b = Ui.El("buttons column"); side.Add(b);
            if (UiData.IsLast(m)) FirstFocus = Add(b, new UiButton("See the tide in", () => Leave(GameState.Epilogue), "primary wide", "next"));
            else if (next != null) FirstFocus = Add(b, new UiButton("Next: " + next.Title, () => { Game.I.LeaveMission(GameState.Campaign); Game.I.OpenBriefing(next); }, "primary wide", "next"));
            var chart = Add(b, new UiButton("Back to the chart", () => Leave(GameState.Campaign), "ghost-dark wide", "home")); FirstFocus ??= chart; Add(b, new UiButton("Run it again", () => { Game.I.LeaveMission(GameState.Campaign); BriefingScreen.SkipIntroFor = m.Id; Game.I.OpenBriefing(m); }, "ghost-dark wide", "retry"));
            UiMotion.In(s, -80, 0, 0, 0.45f); UiMotion.In(b, 60, 0, 0.8f); _afterTalk = FirstFocus; if (!_talk.Done) FirstFocus = _talk;
        }
        VisualElement _afterTalk;

        void Lost()
        {
            var m = _r.Mission; var page = Frame("lost"); var s = UiSheet.Form("report notice", SheetEdge.Top); page.Add(s); s.Add(Ui.El("notice-band", Ui.Text("Cordon Authority", "notice-firm"), Ui.Grow(), Ui.Text("Form 11-C, third copy", "notice-form")));
            s.Add(Ui.Text("Notice of forfeiture", "report-title")); s.Add(Ui.Text("The vehicles named below were found operating without a licence to continue.", "notice-body"));
            var box = Ui.El("notice-reason", Ui.Text("Reason given", "notice-k"), Ui.Text(string.IsNullOrEmpty(_r.Reason) ? "Not stated." : _r.Reason, "notice-v")); s.Add(box); var rows = Ui.El("report-rows"); s.Add(rows); Line(rows, "Time elapsed", Mathf.FloorToInt(_r.Time), true, 0.4f); Line(rows, "Machines damaged beyond use", _r.Kills, false, 0.55f); Line(rows, "Vehicles forfeited", _r.RigsLost, false, 0.7f); Line(rows, "Salvage confiscated", _r.Salvage, false, 0.85f);
            var stamp = new UiStamp("Repossessed", "No appeal at this window", Palette.Cobalt, Palette.Ceramic, -9, "report-stamp"); s.Add(stamp); UiMotion.Thump(stamp, 1.05f, Ui.Stamp);
            var side = Ui.El("debrief-side"); page.Add(side); side.Add(Ui.Grow()); side.Add(Ui.Text("Nobody signed it.", "lost-line")); var b = Ui.El("buttons column"); side.Add(b); bool check = MissionDirector.I != null && MissionDirector.I.CheckpointStage > 0;
            if (check) FirstFocus = Add(b, new UiButton("Retry from checkpoint", Game.I.RetryCheckpoint, "primary wide", "checkpoint")); var again = Add(b, new UiButton("Start the mission again", Game.I.RestartMission, check ? "ghost-dark wide" : "primary wide", "retry")); FirstFocus ??= again;
            Add(b, new UiButton("Change the crew", () => { var def = m; Game.I.LeaveMission(GameState.Campaign); BriefingScreen.SkipIntroFor = def.Id; Game.I.OpenBriefing(def); }, "ghost-dark wide", "rig_kestrel")); Add(b, new UiButton("Back to the chart", () => Leave(GameState.Campaign), "ghost-dark wide", "home")); side.Add(Ui.Grow());
            UiMotion.In(s, 0, -120, 0, 0.5f); UiMotion.In(b, 60, 0, 0.5f);
        }

        void Watch()
        {
            var m = _r.Mission; var page = Frame("won"); var s = UiSheet.Paper("report", SheetEdge.Left | SheetEdge.Right); page.Add(s); s.Add(Ui.El("report-head", Ui.Text("Halyard Company", "report-firm"), Ui.Grow(), Ui.Text("Night log", "report-form"))); s.Add(Ui.Text(m.Title, "report-title")); s.Add(Ui.Text(string.IsNullOrEmpty(_r.Reason) ? "The watch is over." : _r.Reason, "report-place"));
            var rows = Ui.El("report-rows"); s.Add(rows); Line(rows, "Waves held", _r.Wave, false, 0.4f, "best " + Save.SkirmishBest); Line(rows, "Time on watch", Mathf.FloorToInt(_r.Time), true, 0.55f); Line(rows, "Machines stopped", _r.Kills, false, 0.7f); Line(rows, "Salvage lost to the tide", _r.Salvage, false, 0.85f);
            if (_best) { var stamp = new UiStamp("Best watch", "Entered in the log", Palette.Rust, Palette.Salt, -8, "report-stamp"); s.Add(stamp); UiMotion.Thump(stamp, 1.2f, Ui.Stamp); }
            var side = Ui.El("debrief-side"); page.Add(side); side.Add(Ui.Grow()); var b = Ui.El("buttons column"); side.Add(b); FirstFocus = Add(b, new UiButton("Stand another watch", Game.I.RestartMission, "primary wide", "retry")); Add(b, new UiButton("Go home", () => Leave(GameState.Title), "ghost-dark wide", "home")); side.Add(Ui.Grow()); UiMotion.In(s, -80, 0, 0, 0.45f);
        }

        static string DateLine(MissionDef m) => "Received, Constancy " + (string.IsNullOrEmpty(m.Time) ? "" : m.Time);
        static T Add<T>(VisualElement p, T e) where T : VisualElement { p.Add(e); return e; }
        static void Leave(GameState s) => Game.I.LeaveMission(s);
        public override void Tick(float dt)
        {
            if (_r == null) { Leave(GameState.Title); return; } _story?.Tick(dt); _talk?.Tick(dt);
            foreach (var c in _counters) { if (c.Delay > 0) { c.Delay -= dt; continue; } if (c.T >= 1) continue; c.T = Mathf.Min(1, c.T + dt / 0.7f); int v = Mathf.RoundToInt(c.To * UiMotion.Out(c.T)); if (v == c.Shown) continue; c.Shown = v; c.L.text = c.Clock ? Ui.Clock(v) : Ui.Num(v); if (c.To > 0) AudioDirector.PlayUi(Ui.Tick, 0.6f); }
        }
        public override void Advance() { if (_story != null) _story.Advance(); else _talk?.Advance(); }
        public override bool Back() { if (_story != null) { _story.End(); return true; } Leave(_r != null && _r.Mission.IsSkirmish ? GameState.Title : GameState.Campaign); return true; }
    }

    /// <summary>The sea comes home: the last mission's closing panels over the ending music, then the credits.</summary>
    public class EpilogueScreen : UiScreen
    {
        UiStoryPlayer _story;
        protected override void Build()
        {
            Save.SeenEnding = true; SaveSystem.Save(); var panels = UiData.Campaign.Count > 0 ? UiData.Campaign[UiData.Campaign.Count - 1].Outro : new List<StoryPanel>();
            if (panels.Count == 0) panels = Closing; _story = new UiStoryPlayer(panels, () => Game.I.SetState(GameState.Credits), "Credits") { ExtraHold = 2.5f }; Root.Add(_story); FirstFocus = _story;
        }
        /// <summary>Used only if the finale does not bring its own panels.</summary>
        static readonly List<StoryPanel> Closing = new List<StoryPanel>
        {
            new StoryPanel("epilogue_1", "It took nine hours to let the sea back in. It came over the flats at walking pace."), new StoryPanel("epilogue_2", "The Constancy had not moved in forty-one years. A little after four she lifted off the mud."),
            new StoryPanel("epilogue_3", "Pilings became an island. Nan said that was the idea all along."), new StoryPanel("epilogue_4", "Jory went down to the edge and stood there until it reached their boots.")
        };
        public override void Tick(float dt) => _story.Tick(dt);
        public override void Advance() => _story.Advance();
        public override bool Back() { _story.End(); return true; }
    }

    public class CreditsScreen : UiScreen
    {
        VisualElement _roll; float _y; UiTide _tide;
        static readonly (string head, string[] lines)[] Body =
        {
            ("The company", new[] { "Oda Fennimore, quartermaster", "Jory Tamsett, scout driver", "Brakka Tull, heavy driver", "Dr Ilse Quennell, hydrologist", "Nan Corrigal, warden of Pilings", "The Marshal, who was never asked for a name" }),
            ("Made for this game", new[] { "Story, words and missions", "Code and tools", "Models, renders and effects", "Portraits, panels and icons", "Music, sound and radio voices", "All of it original, all of it open" }),
            ("Built with", new[] { "Unity 6", "Blender", "Python" }),
            ("Type", new[] { "Big Shoulders, The Big Shoulders Project Authors", "Barlow, The Barlow Project Authors", "Spline Sans Mono, The Spline Sans Mono Project Authors", "Used under the SIL Open Font License 1.1" }),
            ("Licence", new[] { "Ebbfall is free software under the MIT licence.", "Take it apart. Put it back together differently." }),
            ("With thanks to", new[] { "Everyone who has ever waited for a tide" })
        };
        protected override void Build()
        {
            Root.Add(SeaBed(0.2f)); _tide = new UiTide { Level = Save.SeenEnding ? 0.34f : 0.16f }; Root.Add(_tide); var view = Ui.El("credits-view"); Root.Add(view); _roll = Ui.El("credits-roll"); _roll.usageHints = UsageHints.DynamicTransform; view.Add(_roll); _y = 0;
            var logo = Ui.Tex("UI/logo"); if (logo != null) { var l = Ui.Picture(logo, "logo credits-logo"); l.RemoveFromClassList("layer"); _roll.Add(l); } else _roll.Add(Ui.Text("EBBFALL", "logo-text"));
            foreach (var (head, lines) in Body) { _roll.Add(Ui.Text(head, "credits-head")); foreach (var s in lines) _roll.Add(Ui.Text(s, "credits-line")); } _roll.Add(Ui.Text("High water.", "credits-end"));
            Root.Add(Prompts(("Esc", "B", "Title")));
            var b = new UiButton("Title", () => Back(), "ghost-dark small credits-back", "back"); Root.Add(b); FirstFocus = b;
        }
        public override void Tick(float dt) { DriftSeaBed(dt); _tide.Tick(dt); float h = _roll.layout.height; if (!(h > 10)) return; _y += dt * 62; float start = Host.Size.y * 0.30f, end = -(h - Host.Size.y * 0.5f); Ui.Move(_roll, 0, Mathf.Max(end, start - Mathf.Max(0, _y - 90))); }
        public override bool Back() { Game.I.SetState(GameState.Title); return true; }
    }
}
