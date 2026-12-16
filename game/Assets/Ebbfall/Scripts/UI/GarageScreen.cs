using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>The Constancy's car deck: pick a rig, look it over on the turntable, spend salvage on its four tracks.</summary>
    public class GarageScreen : UiScreen
    {
        public static GameState ReturnTo = GameState.Campaign; static string _last = "kestrel";
        string _rig; Label _salvage, _name, _blurb, _hp; VisualElement _hull, _turret, _shadow, _stage, _tracks, _specs; UiRigArt _art; readonly List<UiButton> _tabs = new List<UiButton>(); readonly UiStat[] _stats = new UiStat[4]; float _shownSalvage;
        static readonly string[] StatNames = { "Armour", "Speed", "Firepower", "Reach" }; static readonly string[] TrackIcons = { "up_armour", "up_engine", "up_primary", "up_special" };

        protected override void Build()
        {
            _tabs.Clear(); Root.Add(SeaBed(0.12f)); var page = Ui.El("page"); Root.Add(page); _shownSalvage = Save.Salvage; _salvage = Ui.Text(Ui.Num(Save.Salvage), "purse-num");
            page.Add(Ui.El("page-head", new UiButton(ReturnTo == GameState.Briefing ? "Briefing" : "Chart", () => Back(), "ghost-dark small", "back"), Heading("Constancy, car deck", "Garage", "on-dark"), Ui.Grow(), Ui.El("purse", Ui.Icon("salvage", "purse-icon"), _salvage, Ui.Text("salvage", "purse-k"))));
            var body = Ui.El("garage-body"); page.Add(body);

            var list = Ui.El("rig-list"); body.Add(list);
            foreach (var id in UnitCatalog.PlayerRigs)
            {
                string rig = id; bool own = Save.UnlockedRigs.Contains(rig); var b = new UiButton(own ? UnitCatalog.Get(rig).Name : "Not yet found", () => Pick(rig, true), "rig-tab", own ? Ui.RigIcon(rig) : "lock"); b.SetEnabled(own); b.userData = rig; var pips = Ui.El("tab-pips"); b.Face.Add(pips); list.Add(b); _tabs.Add(b);
                if (own) b.RegisterCallback<FocusEvent>(_ => { if (UiRoot.UsingPad) Pick(rig, false); });
            }

            _stage = Ui.El("stage"); body.Add(_stage); _name = Ui.Text("", "stage-name"); _blurb = Ui.Text("", "stage-blurb"); _stage.Add(Ui.El("stage-head", _name, _blurb));
            var floor = Ui.El("stage-floor"); floor.generateVisualContent += Turntable; _stage.Add(floor); _art = new UiRigArt(); floor.Add(_art); _specs = Ui.El("stage-specs"); _stage.Add(_specs);
            var stats = Ui.El("stats"); _stage.Add(stats); for (int i = 0; i < 4; i++) { _stats[i] = new UiStat(StatNames[i]); stats.Add(_stats[i]); }

            var sheet = UiSheet.Paper("work-sheet", SheetEdge.Right); body.Add(sheet); sheet.Add(Ui.El("work-head", Ui.Text("Work order", "work-title"), Ui.Grow(), Ui.Text("Fitted by hand, paid in salvage", "work-note"))); _tracks = Ui.El("tracks"); sheet.Add(_tracks);
            Root.Add(Prompts(("Arrows", "D-pad", "Move"), ("Enter", "A", "Fit"), ("Esc", "B", "Back")));
            if (!Save.UnlockedRigs.Contains(_last)) _last = "kestrel"; _rig = null; Pick(_last, false); FirstFocus = _tabs.Find(t => (string)t.userData == _rig);
            UiMotion.In(list, -60, 0, 0); UiMotion.In(sheet, 70, 0, 0.1f);
        }

        void Pick(string rig, bool sound)
        {
            if (rig == _rig) return; _rig = _last = rig; var u = UnitCatalog.Get(rig); _name.text = u.Name; _blurb.text = u.Blurb; foreach (var t in _tabs) t.EnableInClassList("picked", (string)t.userData == rig); _art.Set(u); UiMotion.In(_art, 90, 0, 0, 0.45f); Refresh();
        }
        void Refresh()
        {
            foreach (var t in _tabs)
            {
                var pips = t.Q(className: "tab-pips"); pips.Clear(); if (!t.enabledSelf) continue; int n = 0; foreach (int l in UpgradeCatalog.SavedLevels((string)t.userData)) n += l; pips.Add(Ui.Text(n == 0 ? "As found" : $"{n} of 12 fitted", "tab-note"));
            }
            var u = UnitCatalog.Get(_rig); _specs.Clear(); Spec("LMB", "RT", WeaponCatalog.Get(u.Primary)?.Name); Spec("RMB", "LT", WeaponCatalog.Get(u.Secondary)?.Name); Spec("Space", "A", Ui.Pretty(u.Ability)); Stats(null);
            _tracks.Clear(); for (int i = 0; i < 4; i++) _tracks.Add(Track((UpgradeTrack)i)); Root.Query<UiKey>().ForEach(k => k.Refresh());
        }
        void Spec(string kb, string pad, string what) { if (!string.IsNullOrEmpty(what)) _specs.Add(Ui.El("spec", new UiKey(kb, pad), Ui.Text(what, "spec-t"))); }
        static float Of(RigStats s, int i) => i == 0 ? s.Armour : i == 1 ? s.Speed : i == 2 ? s.Firepower : s.Reach;
        void Stats(int[] preview) { var now = UpgradeCatalog.Stats(_rig); var next = preview == null ? now : UpgradeCatalog.Stats(_rig, preview); for (int i = 0; i < 4; i++) _stats[i].Set(Of(now, i), Of(next, i)); }

        VisualElement Track(UpgradeTrack t)
        {
            int have = Save.UpgradeLevel(_rig, t); var next = UpgradeCatalog.Next(_rig, t); bool afford = next != null && Save.Salvage >= next.Cost;
            var row = new UiButton(next != null ? next.Name : "All fitted", () => Buy(t), "track", TrackIcons[(int)t]); row.ClickSound = null; row.EnableInClassList("maxed", next == null); row.EnableInClassList("poor", next != null && !afford); var f = row.Face; f.Remove(row.Caption);
            var pips = Ui.El("pips3"); for (int l = 0; l < UpgradeCatalog.MaxLevel; l++) pips.Add(Ui.El(l < have ? "pip3 on" : l == have ? "pip3 next" : "pip3"));
            var last = UpgradeCatalog.Get(_rig, t, have); f.Add(Ui.El("track-body", Ui.El("track-top", Ui.Text(UpgradeCatalog.TrackName(t), "track-k"), pips), row.Caption, Ui.Text(next != null ? next.Effect : last != null ? "Nothing left to fit. Last job: " + last.Name.ToLowerInvariant() + "." : "", "track-effect")));
            if (next != null) f.Add(Ui.El("price", Ui.Icon("salvage", "price-icon"), Ui.Text(Ui.Num(next.Cost), "price-n"))); else f.Add(Ui.El("price", Ui.Icon("check", "price-icon")));
            if (next != null && next.ChangesBehaviour) f.Add(Ui.Text("New trick", "trick"));
            void Peek(bool on) { if (next == null || !on) { Stats(null); return; } var lv = UpgradeCatalog.SavedLevels(_rig); lv[(int)t]++; Stats(lv); }
            row.RegisterCallback<PointerEnterEvent>(_ => Peek(true)); row.RegisterCallback<PointerLeaveEvent>(_ => Peek(false)); row.RegisterCallback<FocusEvent>(_ => Peek(true)); row.RegisterCallback<BlurEvent>(_ => Peek(false)); return row;
        }
        void Buy(UpgradeTrack t)
        {
            var row = _tracks[(int)t]; if (!UpgradeCatalog.TryBuy(_rig, t)) { AudioDirector.PlayUi("ui_deny"); UiMotion.Play(row, 0, 0.3f, k => Ui.Move(row, Mathf.Sin(k * 18) * 8 * (1 - k), 0)); return; }
            AudioDirector.PlayUi("ui_buy"); Refresh(); var fresh = _tracks[(int)t]; Host.Focus(fresh); var pips = fresh.Q(className: "pips3"); int lv = Save.UpgradeLevel(_rig, t); if (lv > 0) UiMotion.Thump(pips[lv - 1], 0);
        }

        static void Turntable(MeshGenerationContext m)
        {
            var p = m.painter2D; var r = m.visualElement.contentRect; if (!(r.width > 10)) return; var c = new Vector2(r.width * 0.5f, r.height * 0.5f); float R = Mathf.Min(r.width, r.height) * 0.5f - 4, q = 1;
            void Ring(float k, Color col, float lw, bool fill = false) { p.BeginPath(); for (int i = 0; i <= 72; i++) { float a = i * Mathf.PI / 36; var v = c + new Vector2(Mathf.Cos(a) * R * k, Mathf.Sin(a) * R * k * q); if (i == 0) p.MoveTo(v); else p.LineTo(v); } p.ClosePath(); if (fill) { p.fillColor = col; p.Fill(); } else { p.strokeColor = col; p.lineWidth = lw; p.Stroke(); } }
            Ring(1, Palette.Hex(0xC9BB9F), 0, true); Ring(0.965f, Palette.Bone, 0, true); Ring(0.72f, Ui.Alpha(Palette.Ink, 0.18f), 2); Ring(0.3f, Ui.Alpha(Palette.Ink, 0.12f), 2); p.strokeColor = Ui.Alpha(Palette.Ink, 0.55f); p.lineWidth = 2.5f; p.BeginPath();
            for (int i = 0; i < 72; i++) { float a = i * Mathf.PI / 36, l = i % 6 == 0 ? 0.885f : 0.93f; var d = new Vector2(Mathf.Cos(a), Mathf.Sin(a) * q); p.MoveTo(c + d * R * 0.965f); p.LineTo(c + d * R * l); } p.Stroke();
        }

        public override void Tick(float dt)
        {
            DriftSeaBed(dt); _art.Tick(dt); foreach (var s in _stats) s.Tick(dt);
            if (Mathf.Abs(_shownSalvage - Save.Salvage) > 0.5f) { int was = Mathf.RoundToInt(_shownSalvage); _shownSalvage = Mathf.MoveTowards(_shownSalvage, Save.Salvage, Mathf.Max(60, Mathf.Abs(_shownSalvage - Save.Salvage) * 6) * dt); if (was != Mathf.RoundToInt(_shownSalvage)) _salvage.text = Ui.Num(Mathf.RoundToInt(_shownSalvage)); }
        }
        public override bool Back() { var to = ReturnTo; ReturnTo = GameState.Campaign; Game.I.SetState(to == GameState.Briefing && Game.I.Mission != null ? GameState.Briefing : GameState.Campaign); return true; }
    }

    /// <summary>A rig turning on the spot, drawn from the same sprite sheets the game uses.</summary>
    public class UiRigArt : VisualElement
    {
        readonly VisualElement _shadow = Ui.El("rig-part"), _hull = Ui.El("rig-part"), _turret = Ui.El("rig-part"), _rotor = Ui.El("rig-part"); UnitArt _a; float _t; int _f = -1; float _px;
        public UiRigArt() { Ui.With(this, "rig-art"); pickingMode = PickingMode.Ignore; Add(_shadow); Add(_hull); Add(_turret); Add(_rotor); _shadow.style.opacity = 0.5f; Ui.IgnorePicking(this); }
        public void Set(UnitDef u) { _a = UnitArt.Get(u); _f = -1; _t = 5.2f; Tick(0); }
        static void Put(VisualElement e, UnitSheet s, int f, Vector2 at, float px)
        {
            bool on = s != null && s.Frames != null && s.Frames.Length > 0; Ui.Show(e, on); if (!on) return; var sp = s.Frames[s.Free ? 0 : f % s.Frames.Length]; float w = sp.rect.width / sp.pixelsPerUnit * px, h = sp.rect.height / sp.pixelsPerUnit * px;
            e.style.backgroundImage = Background.FromSprite(sp); e.style.width = w; e.style.height = h; e.style.left = at.x * px - sp.pivot.x / sp.rect.width * w; e.style.top = -at.y * px - (1 - sp.pivot.y / sp.rect.height) * h;
        }
        public void Tick(float dt)
        {
            if (_a == null || _a.Hull == null) return; _t += dt * 3.2f; float cell = Mathf.Max(1, _a.Hull.Cell), size = parent != null ? Mathf.Min(parent.contentRect.width, parent.contentRect.height) : 600; if (!(size > 10)) size = 600; float px = size * 0.86f / cell; int f = 31 - (int)_t % 32; if (f == _f && Mathf.Approximately(px, _px)) return; _f = f; _px = px;
            float head = f * 11.25f * Mathf.Deg2Rad; var m = new Vector2(_a.Mount.x * Mathf.Cos(head) - _a.Mount.y * Mathf.Sin(head), _a.Mount.x * Mathf.Sin(head) + _a.Mount.y * Mathf.Cos(head) + _a.Mount.z * Proj.HeightToY);
            Put(_shadow, _a.Shadow, f, Vector2.zero, px); Put(_hull, _a.Hull, f, Vector2.zero, px); Put(_turret, _a.Turret, f, m, px); Put(_rotor, _a.Rotor, _a.RotorByHeading ? f : (int)(_t * 7), new Vector2(_a.RotorPos.x * Mathf.Cos(head), _a.RotorPos.x * Mathf.Sin(head) + _a.RotorPos.z * Proj.HeightToY), px);
        }
    }

    /// <summary>One stat gauge with the gain from the highlighted upgrade shown in brass.</summary>
    public class UiStat : VisualElement
    {
        readonly VisualElement _fill, _gain; float _v, _g, _tv, _tg;
        public UiStat(string name) { Ui.With(this, "stat"); Add(Ui.Text(name, "stat-k")); var bar = Ui.El("stat-bar"); _gain = Ui.El("stat-gain"); _fill = Ui.El("stat-fill"); bar.Add(_gain); bar.Add(_fill); Add(bar); Ui.IgnorePicking(this); }
        public void Set(float now, float next) { _tv = Mathf.Min(now, next); _tg = Mathf.Max(now, next); }
        public void Tick(float dt) { float k = 1 - Mathf.Exp(-10 * dt); if (Mathf.Abs(_v - _tv) + Mathf.Abs(_g - _tg) < 0.0005f) return; _v = Mathf.Lerp(_v, _tv, k); _g = Mathf.Lerp(_g, _tg, k); Ui.Scale(_fill, _v, 1); Ui.Scale(_gain, _g, 1); }
    }
}
