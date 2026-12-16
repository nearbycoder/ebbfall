using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>The chart of the Meridin Basin. Missions are buoys on a pencilled route; finished legs are inked in and, late on, the sea returns to the paper.</summary>
    public class CampaignScreen : UiScreen
    {
        const float Aspect = 4f / 3f;
        static string _last; VisualElement _chart, _route, _panel, _bells; readonly List<UiButton> _marks = new List<UiButton>(); MissionDef _sel; Label _over, _title, _place, _sum, _best; VisualElement _goals; UiButton _go; float _t; UiBuoyRing _ring;

        protected override void Build()
        {
            _marks.Clear(); _sel = null; Root.Add(SeaBed(0.14f)); var page = Ui.El("campaign"); Root.Add(page); var table = Ui.El("chart-table"); page.Add(table); _chart = Ui.El("chart"); table.Add(_chart);
            table.RegisterCallback<GeometryChangedEvent>(_ => { float w = table.contentRect.width, h = table.contentRect.height, cw = Mathf.Min(w, h * Aspect); _chart.style.width = cw; _chart.style.height = cw / Aspect; ChartSites.Settle(_marks, cw, cw / Aspect); });
            var list = UiData.Campaign; int done = 0; foreach (var m in list) if (Save.IsComplete(m.Id)) done++; float far = (float)done / Mathf.Max(1, list.Count);
            _chart.Add(Ui.Picture(Ui.Tex("UI/Tex/chart"), "chart-img")); if (far >= 0.8f && far < 1) _chart.Add(Ui.Picture(Ui.Tex("UI/Tex/chart_sea1"), "chart-img")); if (far >= 1) _chart.Add(Ui.Picture(Ui.Tex("UI/Tex/chart_sea2"), "chart-img"));
            _route = Ui.Layer(); _route.generateVisualContent += DrawRoute; _chart.Add(_route); _ring = new UiBuoyRing(); _chart.Add(_ring);
            MissionDef pick = null; foreach (var m in list) if (m.Id == _last) pick = m; pick = UiData.NextMission() ?? pick ?? (list.Count > 0 ? list[0] : null);
            foreach (var m in list) Marker(m);

            _panel = UiSheet.Paper("chart-panel", SheetEdge.Left); page.Add(_panel); Panel();
            Root.Add(PromptsAs("left", ("Arrows", "D-pad", "Choose"), ("Enter", "A", "Open"), ("Esc", "B", "Title")));
            if (pick != null) { Select(pick); FirstFocus = _marks.Find(b => b.userData == pick); } UiMotion.In(_panel, 80, 0, 0.05f); UiMotion.Fade(_chart, 0, 1, 0.4f);
        }

        void Marker(MissionDef m)
        {
            bool open = UiData.IsOpen(m), done = Save.IsComplete(m.Id); var b = new UiButton(m.Number.ToString(), () => Click(m), "buoy " + (done ? "done" : open ? "open" : "locked")) { userData = m }; var pos = ChartSites.Place(m); b.style.left = Length.Percent(pos.x * 100); b.style.bottom = Length.Percent(pos.y * 100);
            if (open || done) { var tag = Ui.El("buoy-tag", Ui.Text(m.Title, "buoy-name")); if (done) { var r = Save.Record(m.Id); var bl = Ui.El("buoy-bells"); for (int i = 0; i < 3; i++) bl.Add(Ui.Icon(i < r.Bells ? "bell" : "bell_empty", i < r.Bells ? "buoy-bell got" : "buoy-bell")); tag.Add(bl); } b.Add(tag); }
            b.RegisterCallback<FocusEvent>(_ => Select(m)); b.RegisterCallback<PointerEnterEvent>(_ => b.BringToFront()); _chart.Add(b); _marks.Add(b); UiMotion.Play(b, 0.15f + m.Number * 0.035f, 0.3f, t => { float k = t <= 0 ? 0 : UiMotion.Back(t); Ui.Scale(b, k, k); });
        }
        void Click(MissionDef m) { if (_sel == m && UiData.IsOpen(m) && UiRoot.UsingPad) { OpenSel(); return; } Select(m); if (UiData.IsOpen(m)) Host.Focus(_go); }

        void Panel()
        {
            _over = Ui.Text("", "over"); _title = Ui.Text("", "panel-title"); _place = Ui.Text("", "panel-place"); _sum = Ui.Text("", "panel-sum"); _goals = Ui.El("panel-goals"); _best = Ui.Text("", "panel-best"); _bells = Ui.El("panel-bells");
            _panel.Add(_over); _panel.Add(_title); _panel.Add(_place); _panel.Add(_sum); _panel.Add(_goals); _panel.Add(Ui.Grow()); _panel.Add(Ui.El("panel-record", _bells, Ui.Grow(), _best));
            _go = new UiButton("Open the haul order", OpenSel, "primary wide", "next"); _panel.Add(_go); _panel.Add(new UiButton("Garage", () => { GarageScreen.ReturnTo = GameState.Campaign; Game.I.SetState(GameState.Garage); }, "ghost wide", "salvage"));
            var sea = Ui.El("sea-switch"); _panel.Add(sea); var note = Ui.Text(UiData.DifficultyNote(Save.Difficulty), "sea-switch-note"); sea.Add(new UiChoiceRow("Sea state", UiData.DifficultyNames, (int)Save.Difficulty, i => { Save.Difficulty = (Difficulty)i; SaveSystem.Save(); note.text = UiData.DifficultyNote((Difficulty)i); })); sea.Add(note);
            _panel.Add(Ui.El("panel-foot", Ui.Icon("salvage", "panel-salvage"), Ui.Text(Ui.Num(Save.Salvage), "panel-salvage-n"), Ui.Text("salvage in hand", "panel-salvage-k")));
        }
        void Select(MissionDef m)
        {
            if (_sel == m) return; _sel = m; bool open = UiData.IsOpen(m); if (open) _last = m.Id; var r = Save.Record(m.Id); foreach (var b in _marks) b.EnableInClassList("picked", b.userData == m);
            _over.text = $"Chart {m.Number:00}   Act {new string('I', Mathf.Clamp(m.Act, 1, 3))}"; _title.text = open ? m.Title : "Uncharted"; _place.text = open ? m.Location + "   " + m.Time : "Finish the job before this one"; _sum.text = open ? m.Subtitle : "The sounding book is blank here.";
            _goals.Clear(); if (open) { foreach (var g in m.Goals) _goals.Add(Ui.El("panel-goal", Ui.Icon(r != null ? "objective_done" : "objective", "panel-goal-icon"), Ui.Text(g, "panel-goal-text"))); if (!string.IsNullOrEmpty(m.Optional)) _goals.Add(Ui.El("panel-goal", Ui.Icon("bell", "panel-goal-icon"), Ui.Text(m.Optional, "panel-goal-text soft"))); }
            _bells.Clear(); for (int i = 0; i < 3; i++) _bells.Add(Ui.Icon(r != null && i < r.Bells ? "bell" : "bell_empty", r != null && i < r.Bells ? "panel-bell got" : "panel-bell")); _best.text = r != null ? "Best time " + Ui.Clock(r.BestTime) : open ? "Not run yet" : ""; _go.SetEnabled(open); _go.Caption.text = r != null ? "Run it again" : "Open the haul order";
            _ring.At(ChartSites.Place(m)); _t = 0; foreach (var e in _goals.Children()) UiMotion.In(e, 14, 0, 0, 0.2f);
        }
        void OpenSel() { if (_sel != null && UiData.IsOpen(_sel)) Game.I.OpenBriefing(_sel); }

        void DrawRoute(MeshGenerationContext c)
        {
            var p = c.painter2D; var r = _route.contentRect; if (!(r.width > 10)) return; var list = UiData.Campaign; p.lineCap = LineCap.Round;
            for (int i = 1; i < list.Count; i++)
            {
                Vector2 a = At(list[i - 1], r), b = At(list[i], r), pa = i > 1 ? At(list[i - 2], r) : a, nb = i + 1 < list.Count ? At(list[i + 1], r) : b; bool done = Save.IsComplete(list[i].Id), open = UiData.IsOpen(list[i]); Vector2 c1 = a + (b - pa) / 6, c2 = b - (nb - a) / 6;
                if (!open) { p.SetDashPattern(3, 12); p.strokeColor = Ui.Alpha(Palette.Ink, 0.3f); p.lineWidth = 3; } else if (!done) { p.SetDashPattern(14, 10); p.strokeColor = Palette.Rust; p.lineWidth = 4.5f; } else { p.SetDashPattern(1, 0); p.strokeColor = Palette.Rust; p.lineWidth = 4.5f; }
                if (done) p.dashPattern = null; p.BeginPath(); p.MoveTo(a); p.BezierCurveTo(c1, c2, b); p.Stroke();
            }
            p.dashPattern = null;
        }
        static Vector2 At(MissionDef m, Rect r) { var v = ChartSites.Place(m); return new Vector2(v.x * r.width, (1 - v.y) * r.height); }
        public override void Tick(float dt) { DriftSeaBed(dt); _t += dt; _ring.Tick(_t); }
        public override bool Back() { Game.I.SetState(GameState.Title); return true; }
        protected override void Closed() => _marks.Clear();
    }

    /// <summary>Expanding sounding ring under the selected buoy.</summary>
    public class UiBuoyRing : VisualElement
    {
        public UiBuoyRing() { Ui.With(this, "buoy-ring"); pickingMode = PickingMode.Ignore; usageHints = UsageHints.DynamicTransform; generateVisualContent += m => { var p = m.painter2D; var c = contentRect.center; p.strokeColor = Palette.Rust; p.lineWidth = 4; p.BeginPath(); p.Arc(c, contentRect.width * 0.5f - 3, 0, 360); p.ClosePath(); p.Stroke(); }; }
        public void At(Vector2 pos) { style.left = Length.Percent(pos.x * 100); style.bottom = Length.Percent(pos.y * 100); }
        public void Tick(float t) { float k = Mathf.Repeat(t * 0.6f, 1); Ui.Scale(this, 0.45f + k * 0.75f, 0.45f + k * 0.75f); style.opacity = (1 - k) * 0.9f; }
    }

    /// <summary>Where each mission sits on the printed chart.</summary>
    public static class ChartSites
    {
        /// <summary>Where the printed chart shows each job, by mission number. Used when a mission does not say.</summary>
        public static readonly Vector2[] Sites =
        {
            new Vector2(0.100f, 0.150f), new Vector2(0.165f, 0.275f), new Vector2(0.285f, 0.455f), new Vector2(0.405f, 0.295f), new Vector2(0.555f, 0.375f), new Vector2(0.475f, 0.600f),
            new Vector2(0.700f, 0.235f), new Vector2(0.790f, 0.455f), new Vector2(0.655f, 0.685f), new Vector2(0.335f, 0.790f), new Vector2(0.865f, 0.800f)
        };
        /// <summary>Lettering and ornaments already printed on the chart, as x, y, width, height from the bottom left.</summary>
        static readonly Rect[] Printed =
        {
            new Rect(0.03f, 0.86f, 0.18f, 0.11f), new Rect(0.885f, 0.04f, 0.10f, 0.15f), new Rect(0.163f, 0.130f, 0.06f, 0.055f), new Rect(0.255f, 0.325f, 0.09f, 0.05f), new Rect(0.537f, 0.300f, 0.046f, 0.03f), new Rect(0.443f, 0.483f, 0.07f, 0.03f), new Rect(0.690f, 0.147f, 0.064f, 0.03f),
            new Rect(0.395f, 0.857f, 0.09f, 0.03f), new Rect(0.630f, 0.750f, 0.076f, 0.03f), new Rect(0.790f, 0.700f, 0.055f, 0.055f), new Rect(0.770f, 0.840f, 0.060f, 0.05f), new Rect(0.755f, 0.530f, 0.095f, 0.05f), new Rect(0.190f, 0.370f, 0.035f, 0.08f)
        };
        static readonly string[] Sides = { "", "left", "below", "above" };
        static float Shared(Rect a, Rect b) => Mathf.Max(0, Mathf.Min(a.xMax, b.xMax) - Mathf.Max(a.xMin, b.xMin)) * Mathf.Max(0, Mathf.Min(a.yMax, b.yMax) - Mathf.Max(a.yMin, b.yMin));
        /// <summary>Gives every name plate the side of its buoy where it covers the least.</summary>
        public static void Settle(List<UiButton> marks, float w, float h)
        {
            var taken = new List<Rect>(); foreach (var b in marks) { var p = Place((MissionDef)b.userData); taken.Add(new Rect(p.x * w - 30, (1 - p.y) * h - 30, 60, 60)); }
            for (int i = 0; i < marks.Count; i++)
            {
                var tag = marks[i].Q(className: "buoy-tag"); if (tag == null) continue; var m = (MissionDef)marks[i].userData; var at = taken[i].center; float tw = m.Title.Length * 11.5f + 28 + (tag.childCount > 1 ? 68 : 0), best = 1e9f; int side = 0; Rect spot = default; const float th = 36;
                for (int k = 0; k < 4; k++)
                {
                    var r = k == 0 ? new Rect(at.x + 36, at.y - 24, tw, th) : k == 1 ? new Rect(at.x - 36 - tw, at.y - 24, tw, th) : k == 2 ? new Rect(at.x - 26, at.y + 32, tw, th) : new Rect(at.x - 26, at.y - 70, tw, th); float cost = k * 90;
                    for (int j = 0; j < taken.Count; j++) if (j != i) cost += Shared(r, taken[j]) * 4; foreach (var q in Printed) cost += Shared(r, new Rect(q.x * w, (1 - q.yMax) * h, q.width * w, q.height * h)); cost += (r.width * r.height - Shared(r, new Rect(24, 24, w - 48, h - 48))) * 6;
                    if (cost < best) { best = cost; side = k; spot = r; }
                }
                for (int k = 1; k < 4; k++) tag.EnableInClassList(Sides[k], k == side); taken.Add(spot);
            }
        }
        /// <summary>Keeps markers off the chart border whatever a mission asks for.</summary>
        public static Vector2 Place(MissionDef m)
        {
            var p = m.ChartPos == Vector2.zero && m.Number < Sites.Length ? Sites[Mathf.Max(0, m.Number)] : m.ChartPos; return new Vector2(Mathf.Clamp(p.x, 0.07f, 0.93f), Mathf.Clamp(p.y, 0.08f, 0.92f));
        }
    }
}
