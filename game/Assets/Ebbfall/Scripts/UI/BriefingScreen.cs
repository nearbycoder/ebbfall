using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Haul order: story panels, then the job sheet, the plan of the ground, the crew and the radio.</summary>
    public class BriefingScreen : UiScreen
    {
        UiStoryPlayer _story; UiDialogue _talk; UiPlan _plan; MapPlan _map; readonly List<string> _squad = new List<string>(); readonly Dictionary<string, UiButton> _cards = new Dictionary<string, UiButton>(); Label _crew; UiButton _launch; VisualElement _slots; MissionDef _m; int _wait;
        /// <summary>Set when coming back from the garage so the story is not told twice.</summary>
        public static string SkipIntroFor; static string[] _keepSquad;

        protected override void Build()
        {
            _m = Game.I.Mission; _cards.Clear(); _squad.Clear(); _map = null; _story = null; _talk = null;
            if (_m == null) { _wait = -1; Root.Add(SeaBed()); return; }
            bool again = SkipIntroFor == _m.Id; SkipIntroFor = null; _squad.AddRange(again && _keepSquad != null ? _keepSquad : Game.I.Squad); Trim();
            if (_m.Intro.Count > 0 && !again) { _story = new UiStoryPlayer(_m.Intro, Sheet, "Skip to the job"); Root.Add(_story); FirstFocus = _story; } else Sheet(again);
        }
        void Trim()
        {
            foreach (var r in _m.Required) if (!_squad.Contains(r)) _squad.Insert(0, r); _squad.RemoveAll(r => !Save.UnlockedRigs.Contains(r) && Array.IndexOf(_m.Required, r) < 0 && Array.IndexOf(_m.Squad, r) < 0);
            while (_squad.Count > Mathf.Max(1, _m.SquadSize)) { int i = _squad.FindLastIndex(r => Array.IndexOf(_m.Required, r) < 0); if (i < 0) break; _squad.RemoveAt(i); }
        }
        void Sheet() => Sheet(false);
        void Sheet(bool quiet)
        {
            Root.Clear(); _story = null; Root.Add(SeaBed(0.13f)); var page = Ui.El("page"); Root.Add(page);
            string over = _m.IsSkirmish ? "Tidewatch, endless" : $"Haul order {_m.Number:00}   Act {new string('I', Mathf.Clamp(_m.Act, 1, 3))}";
            page.Add(Ui.El("page-head", new UiButton("Chart", () => Back(), "ghost-dark small", "back"), Heading(over, _m.Title, "on-dark"), Ui.Grow(), Ui.El("place", Ui.Text(_m.Location, "place-name"), Ui.Text(_m.Time, "place-time")), new UiFlag(_m.Number, "head-flag")));
            var body = Ui.El("brief-body"); page.Add(body); var left = Ui.El("brief-left"); body.Add(left); var sheets = Ui.El("brief-sheets"); left.Add(sheets);

            var order = UiSheet.Paper("order", SheetEdge.Top); sheets.Add(order); order.Add(Ui.Text(_m.Subtitle, "order-lead")); order.Add(Ui.Text("What needs doing", "group"));
            for (int i = 0; i < _m.Goals.Length; i++) order.Add(Ui.El("order-goal", Ui.Text((i + 1).ToString(), "order-num"), Ui.Text(_m.Goals[i], "order-text")));
            if (!string.IsNullOrEmpty(_m.Optional)) { order.Add(Ui.Text("If you can manage it", "group")); order.Add(Ui.El("order-goal optional", Ui.Icon("bell", "order-bell"), Ui.Text(_m.Optional, "order-text"))); }
            order.Add(Ui.Grow()); var terms = Ui.El("terms"); order.Add(terms); Term(terms, "Deck gun", _m.DeckGunCharges == 0 ? "Out of reach" : _m.DeckGunCharges == 1 ? "1 call" : _m.DeckGunCharges + " calls"); if (!_m.IsSkirmish) Term(terms, "Good time", Ui.Clock(_m.ParTime)); Term(terms, "Sea state", UiData.DifficultyNames[(int)Save.Difficulty]);

            var mid = UiSheet.Bone("plan-sheet"); mid.CropMarks = true; sheets.Add(mid); _plan = new UiPlan(); mid.Add(_plan); mid.Add(Ui.El("plan-foot", Ui.Text("Plan of the ground", "plan-title"), Ui.Grow(), Ui.Text("Heights in metres. Surveyed by Halyard Company.", "plan-note")));

            var crew = Ui.El("crew"); body.Add(crew); _crew = Ui.Text("", "crew-count"); crew.Add(Ui.El("crew-head", Ui.Text("Crew", "crew-title"), Ui.Grow(), _crew)); var grid = Ui.El("crew-grid"); crew.Add(grid);
            var pool = new List<string>(); foreach (var r in UnitCatalog.PlayerRigs) if (Save.UnlockedRigs.Contains(r) || Array.IndexOf(_m.Required, r) >= 0 || Array.IndexOf(_m.Squad, r) >= 0) pool.Add(r);
            foreach (var id in pool) { string rig = id; var b = new UiButton(UnitCatalog.Get(rig).Name, () => Toggle(rig), "crew-card", Ui.RigIcon(rig)); b.Face.Add(Ui.Text(Role(rig), "crew-role")); b.Face.Add(Ui.El("crew-tick", Ui.Icon(Array.IndexOf(_m.Required, rig) >= 0 ? "lock" : "check", "crew-tick-icon"))); grid.Add(b); _cards[rig] = b; }
            crew.Add(Ui.Grow()); crew.Add(new UiButton("Garage", () => { SkipIntroFor = _m.Id; _keepSquad = _squad.ToArray(); GarageScreen.ReturnTo = GameState.Briefing; Game.I.SetState(GameState.Garage); }, "ghost-dark wide", "salvage"));
            _launch = new UiButton("Head out", Launch, "primary launch", "play"); _launch.ClickSound = "ui_buy"; crew.Add(_launch);

            _talk = new UiDialogue("brief-talk"); left.Add(_talk); bool talk = !quiet && _m.Briefing.Count > 0; if (talk) _talk.Play(_m.Briefing); else Ui.Show(_talk, false); _talk.Finished += () => { if (_talk.focusController?.focusedElement == _talk) Host.Focus(_launch); };
            Paint(); Ui.IgnorePicking(_plan); FirstFocus = talk ? _talk : _launch; Host.Focus(FirstFocus); _wait = 2; Root.Query<UiKey>().ForEach(k => k.Refresh());
            UiMotion.In(order, -70, 0, 0.05f); UiMotion.In(mid, 0, 50, 0.12f); UiMotion.In(crew, 70, 0, 0.19f); UiMotion.In(_talk, 0, 60, 0.35f);
        }
        static void Term(VisualElement p, string k, string v) => p.Add(Ui.El("term", Ui.Text(k, "term-k"), Ui.Text(v, "term-v")));
        public static string Role(string rig) { var b = UnitCatalog.Get(rig).Blurb ?? ""; int dot = b.IndexOf('.'); return dot > 0 ? b.Substring(0, dot) : b; }

        void Toggle(string rig)
        {
            if (Array.IndexOf(_m.Required, rig) >= 0) { Nudge(_cards[rig]); return; }
            if (_squad.Contains(rig)) { if (_squad.Count > 1) _squad.Remove(rig); else Nudge(_cards[rig]); }
            else
            {
                if (_squad.Count >= _m.SquadSize) { int i = _squad.FindLastIndex(r => Array.IndexOf(_m.Required, r) < 0); if (i < 0) { Nudge(_cards[rig]); return; } _squad.RemoveAt(i); }
                _squad.Add(rig);
            }
            Paint();
        }
        static void Nudge(VisualElement e) { AudioDirector.PlayUi("ui_deny"); UiMotion.Play(e, 0, 0.3f, t => Ui.Move(e, Mathf.Sin(t * 18) * 8 * (1 - t), 0)); }
        void Paint() { foreach (var kv in _cards) { kv.Value.EnableInClassList("picked", _squad.Contains(kv.Key)); kv.Value.EnableInClassList("required", Array.IndexOf(_m.Required, kv.Key) >= 0); } _crew.text = $"{_squad.Count} of {_m.SquadSize}"; _launch.SetEnabled(_squad.Count > 0); }
        void Launch() { var order = new List<string>(); foreach (var r in _squad) order.Add(r); Game.I.StartMission(_m, order.ToArray()); }

        public override void Tick(float dt)
        {
            if (_wait < 0) { _wait = 0; Game.I.SetState(GameState.Campaign); return; }
            DriftSeaBed(dt); _story?.Tick(dt); _talk?.Tick(dt);
            if (_wait > 0 && --_wait == 0) { _map = MapPlan.For(_m); if (_map != null) _plan.Set(_map, _map.Map.Points.TryGetValue("start", out var s) ? s : (Vector2?)null); }   // one frame later, so the page appears before the map is worked out
        }
        public override void Advance() { if (_story != null) _story.Advance(); else _talk?.Advance(); }
        public override bool Back() { if (_story != null) { _story.End(); return true; } Game.I.SetState(_m != null && _m.IsSkirmish ? GameState.Title : GameState.Campaign); return true; }
        protected override void Closed() { _map?.Dispose(); _map = null; }
    }
}
