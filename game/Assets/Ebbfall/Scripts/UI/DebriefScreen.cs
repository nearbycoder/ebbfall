using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// After a job. Won: the story, the talk, then three ship's bells the player rings, and what was earned in paint. Lost: the Authority's form comes down
    /// and is stamped, and trying again means throwing it in the sea. Tidewatch ends in the night log.
    /// </summary>
    public class DebriefScreen : UiScreen
    {
        enum Part { Story, Talk, Bells, Choice }
        MissionResult _r; Part _part; bool _best; UiStoryPlayer _story; LampTalk _talk, _keep; SeaHints _hints; float _t, _next, _since; SeaMenu _menu; float _menuTop, _menuRow;
        readonly BellItem[] _bells = new BellItem[3]; RopeLine _rope; SeaItem _pull; int _rung; readonly bool[] _got = new bool[3]; readonly string[] _why = new string[3]; readonly List<Sum> _sums = new List<Sum>(); JoinedRig _joined; Gull _gull; float _gone, _peal, _chimed; int _pealed;
        SeaSheet _sheet; StampMark _stamp; float _fall, _throw = -1; Action _then; bool _thud;

        protected override void Build()
        {
            _r = Game.I.LastResult; _story = null; _talk = _keep = null; _menu = null; _sheet = null; _stamp = null; _joined = null; _gull = null; _pull = null; _rope = null; _sums.Clear(); _throw = -1; _t = _since = 0; if (_r == null) return; var m = _r.Mission;
            if (!Again) { _best = m.IsSkirmish && _r.Wave > Save.SkirmishBest; if (_best) { Save.SkirmishBest = _r.Wave; SaveSystem.Save(); } _part = Part.Story; }
            if (!_r.Won) { _part = Part.Choice; Paper(); return; }
            if (Again) { if (_part == Part.Talk) Talk(); else { _part = Part.Choice; Bells(); } return; }
            if (m.Outro.Count > 0 && !UiData.IsLast(m)) { _story = new UiStoryPlayer(m.Outro, () => Ashore(true), "Skip", () => Ashore(false)); Water = _story.Water; Root.Add(_story); FirstFocus = _story; } else if (m.Debrief.Count > 0) Talk(); else Bells();
        }
        void Ashore(bool talk) { Root.Clear(); _story = null; FirstFocus = null; if (talk && _r.Mission.Debrief.Count > 0) Talk(); else Bells(); Host.Focus(FirstFocus); }
        /// <summary>The last picture of the story stays up behind everything that follows.</summary>
        void Behind() { var m = _r.Mission; var art = m.Outro.Count > 0 && !UiData.IsLast(m) ? Ui.Story(m.Outro[m.Outro.Count - 1].Image) : null; Water = new SeaTide { PictureAbove = true, Waves = 9, Pace = 0.05f, Dim = 0.40f, Dusk = 0.62f, Zoom = 1.08f }; if (art != null) Water.Behind = art; else if (MissionDirector.I != null) Water.Snapshot(); else Water.Behind = Shore.Tex("hull"); Water.Jump(Again ? 0.12f : 1.16f); Water.Level = 0.12f; Root.Add(Water); }

        void Talk() { _part = Part.Talk; Behind(); Water.Dim = 0.52f; float h = Host.Size.y; Root.Add(_talk = _keep = new LampTalk(_r.Mission.Debrief, Host.Size, h * 0.375f, h * 0.215f, () => { _hints?.RemoveFromHierarchy(); _talk = null; Bells(); Host.Focus(FirstFocus); })); Root.Add(_hints = Hints((PlayerAction.Confirm, "Go on", _talk.Advance), (PlayerAction.Back, "Skip", _talk.End))); FirstFocus = _talk; }

        // ---- won ----
        void Bells()
        {
            bool still = _part == Part.Choice; if (_keep == null) Behind(); if (!still) _part = Part.Bells; var m = _r.Mission; Vector2 size = Host.Size; float w = size.x, h = size.y, s = Mathf.Min(h / 1080, w / 1720); _t = 0; _rung = 0; _next = 1.6f;
            var o = new SeaWord("Haul order " + m.Number + ", delivered", 46, SeaPaint.Amber); o.At(104, h * 0.055f); Root.Add(o); var t = new SeaWord(m.Title, 150 * s); if (t.TextWidth > w * 0.42f) t.Size = 150 * s * w * 0.42f / t.TextWidth; t.At(98, h * 0.055f + o.TextHeight - 8 * s); Root.Add(t); foreach (var e in new[] { o, t }) Arrive(e, 0.1f);
            float y = h * 0.055f + o.TextHeight + t.TextHeight + 8 * s, row = 78 * s; bool quick = _r.Time <= m.ParTime; Count("Time", _r.Time, true, y, 0.5f, m.ParTime > 0 ? (quick ? "under " : "good time ") + Ui.Clock(m.ParTime) : null); Count("Machines stopped", _r.Kills, false, y + row, 0.7f); Count("Rigs lost", _r.RigsLost, false, y + row * 2, 0.9f); Count("Salvage", _r.Salvage, false, y + row * 3, 1.1f).Plus = true; _menuTop = Mathf.Max(h * 0.665f, y + row * 4 + 22 * s); _menuRow = Mathf.Min(100 * s, (h - 40 - _menuTop) / 3);

            bool extra = !string.IsNullOrEmpty(m.Optional); _got[0] = true; _got[1] = _r.RigsLost == 0; _got[2] = _r.Bells - 1 - (_got[1] ? 1 : 0) > 0; _why[0] = "Job done"; _why[1] = _got[1] ? "Everyone home" : _r.RigsLost == 1 ? "One rig lost" : _r.RigsLost + " rigs lost"; _why[2] = extra && _r.OptionalDone ? m.Optional : _got[2] ? "In good time" : extra ? "Missed: " + char.ToLowerInvariant(m.Optional[0]) + m.Optional.Substring(1) : "Over time";
            float wide = Mathf.Min(212 * s, w * 0.12f), from = w * 0.565f, gap = Mathf.Min(290 * s, (w - from - wide * 0.5f - 60) / 2); _joined = null;
            if (m.Unlocks.Length > 0) { float jw = Mathf.Min(450 * s, w * 0.25f); Root.Add(_joined = new JoinedRig(m.Unlocks[0], jw, Water) { X = from + gap, Y = h * 0.325f }); var n = new SeaWord(UnitCatalog.Get(m.Unlocks[0]).Name + " joins you", 62 * s, SeaPaint.Amber) { Wet = true }; n.At(from + gap - n.TextWidth * 0.5f, h * 0.325f + jw * Shore.HungTall - 18 * s); n.style.opacity = 0; _joined.Name = n; Root.Add(n); }
            _rope = new RopeLine(new Vector2(w * 0.45f, -40), new Vector2(w + 50 + Host.Edge.y, -20), 21 * s, 1.035f, true, 22); Root.Add(_rope); for (int i = 0; i < 3; i++) { var b = _bells[i] = new BellItem(this, i, wide, gap * 0.98f, _why[i], s) { X = from + gap * i + wide * 0.10f }; Root.Add(b); }
            _gull = new Gull { Scale = 0.9f, Away = true }; Root.Add(_gull); if (still) { for (int i = 0; i < 3; i++) if (_got[i]) _bells[i].Bell.Won = true; _rung = 3; foreach (var b in _bells) b.Say(); foreach (var q in _sums) q.Finish(); _joined?.Rise(true); Choice(); return; }
            _pull = new SeaItem(Ring) { ClickSound = null }; _pull.style.position = Position.Absolute; _pull.style.left = _pull.style.top = _pull.style.right = _pull.style.bottom = 0; Root.Add(_pull); Root.Add(_hints = Hints((PlayerAction.Confirm, "Ring", Ring), (PlayerAction.Back, "Skip", SkipBells))); FirstFocus = _pull;
        }
        void Arrive(VisualElement e, float wait) { if (Again || _part == Part.Choice) return; e.style.opacity = 0; UiMotion.Play(e, wait, 0.4f, a => { e.style.opacity = a; Ui.Move(e, -46 * (1 - UiMotion.Out(a)), 0); }); }
        Sum Count(string name, float to, bool clock, float y, float wait, string note = null) { var q = new Sum(name, to, clock, wait, note, Mathf.Min(Host.Size.y / 1080, Host.Size.x / 1720)); q.style.left = 104; q.style.top = y; Root.Add(q); _sums.Add(q); return q; }
        /// <summary>The next bell: it rings if it was earned, and only knocks if it was not.</summary>
        void Ring()
        {
            if (_part != Part.Bells || _rung >= 3 || _t < 0.5f) return; int i = _rung++; _next = 1.05f; var b = _bells[i]; b.Say(); if (_got[i]) { int n = 0; for (int k = 0; k <= i; k++) if (_got[k]) n++; b.Bell.Ring(1.1f, n); _rope.Rope.Pluck(Mathf.RoundToInt(b.On * 21), new Vector2(0, 7)); Water.Splash(9, b.X); } else { b.Bell.Nudge(1.2f); AudioDirector.PlayUi("land_thud", 0.5f); } if (_rung == 3) _next = 0.9f;
        }
        void SkipBells() { if (_part != Part.Bells) return; while (_rung < 3) { int i = _rung++; _bells[i].Say(); if (_got[i]) _bells[i].Bell.Ring(0.7f, i == 0 ? 1 : 0); } foreach (var q in _sums) q.Finish(); Choice(); }
        void Choice()
        {
            _part = Part.Choice; _since = _t; _pull?.RemoveFromHierarchy(); _pull = null; _hints?.RemoveFromHierarchy(); foreach (var b in _bells) b.Free(); _joined?.Rise(false); if (!Again) AudioDirector.PlayUi("ui_good", 0.5f); var m = _r.Mission; var next = UiData.After(m); Menu(_menuTop, _menuRow);
            if (UiData.IsLast(m)) _menu.Add("See the tide in", () => Go(() => Game.I.LeaveMission(GameState.Epilogue))); else if (next != null) _menu.Add("Next job", () => Go(() => Brief(next)), next.Title); _menu.Add("Back to the chart", () => Go(() => Game.I.LeaveMission(GameState.Campaign))); _menu.Add("Run it again", () => Go(() => { BriefingScreen.Known(m, Game.I.Squad); Brief(m); }));
            Root.Add(_menu); Root.Add(_menu.Buoy); Root.Add(_hints = Hints((PlayerAction.Confirm, "Select", Choose), (PlayerAction.Back, "Chart", () => Back()))); FirstFocus = _menu.First; if (!Again) Host.Focus(FirstFocus);
        }
        void Menu(float top, float row) { _menu = new SeaMenu(Water, Mathf.Min(84, row * 0.84f), row); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = top; }
        static void Brief(MissionDef m) { Game.I.SetPaused(false); MissionDirector.TearDown(); Game.I.OpenBriefing(m); }
        /// <summary>Whoever was still ringing, or still shooting, has not read the choices yet.</summary>
        bool Hasty => !Again && _t < _since + 0.75f;
        void Go(Action then) { if (_gone > 0 || Hasty) return; _gone = 1; _menu?.Release(); Host.Wash(() => { _gone = 0; then(); }); }
        /// <summary>A bell rung for the fun of it. All three close together and the ship answers.</summary>
        internal void Play(int i)
        {
            _bells[i].Bell.Ring(0.9f, i + 1); Water.Splash(6, _bells[i].X); _rope.Rope.Pluck(Mathf.RoundToInt(_bells[i].On * 21), new Vector2(0, 5)); if (_peal <= 0) _pealed = 0; _pealed |= 1 << i; _peal = 1.6f; if (_pealed != 7 || _chimed > 0) return; _pealed = 0; _chimed = 4; AudioDirector.PlayUi("horn", 0.9f); Water.Splash(60); _menu?.Buoy.Knock(2); _gull.Place(new Vector2(Host.Size.x + 120, Host.Size.y * 0.5f)); _gull.Away = false;
        }

        // ---- lost, and the night log ----
        void Paper()
        {
            var m = _r.Mission; bool log = m.IsSkirmish; Vector2 size = Host.Size; float w = size.x, h = size.y, s = Mathf.Min(h / 1080, w / 1720); Water = new SeaTide { Waves = log ? 8 : 12, Pace = 0.06f, Dim = log ? 0.45f : 0.55f, Dusk = 0.6f, PictureAbove = true }; Water.Jump(Again ? 0.2f : 1.16f); Water.Level = 0.12f; Root.Add(Water); if (MissionDirector.I != null) Water.Snapshot(); else Water.Behind = Shore.Tex("hull"); _fall = Again ? 1 : -0.55f; _thud = Again;
            string reason = string.IsNullOrEmpty(_r.Reason) ? log ? "The watch is over." : "The job is lost." : _r.Reason; var t = new SeaWord(log ? _r.Wave == 1 ? "One wave" : _r.Wave + " waves" : "Not this tide", 140 * s) { Wet = true }; t.At(98, h * 0.075f); Root.Add(t); var b = new SeaWord(reason, 50, null, SeaFace.Plain) { Wrap = w * 0.42f, Wet = true }; b.At(106, h * 0.075f + t.TextHeight - 4 * s); Root.Add(b); Arrive2(t, 0.2f); Arrive2(b, 0.35f);

            float pw = Mathf.Min(770 * s, w * 0.42f), ph = Mathf.Min(h * 0.80f, pw * 1.125f), k = pw / 770; _sheet = new SeaSheet(log ? SeaSheetKind.Paper : SeaSheetKind.Form, pw, ph, log ? 1.6f : -2.2f, 74 * k); Color ink = log ? SeaPaint.Print : Color.Lerp(SeaPaint.Cobalt, Color.black, 0.2f); var face = log ? SeaFace.Plain : SeaFace.Form;
            void Put(string text, float px, SeaFace f, float gap, Color? c = null) { var e = new SeaWord(text, px * k, null, f) { Wrap = pw - 150 * k }.Printed(c ?? ink); e.style.marginBottom = gap * k; _sheet.Add(e); }
            void Row(string a, string c) { var r = new VisualElement { pickingMode = PickingMode.Ignore }; r.style.flexDirection = FlexDirection.Row; r.style.justifyContent = Justify.SpaceBetween; r.style.alignItems = Align.FlexEnd; r.style.marginBottom = 12 * k; r.Add(new SeaWord(a, 36 * k, null, face).Printed(ink)); r.Add(new SeaWord(c, 46 * k, null, log ? SeaFace.Stencil : SeaFace.Form).Printed(ink)); _sheet.Add(r); }
            if (log) { Put("Corrigal's Light", 40, SeaFace.Plain, 0); Put("Night log", 92, SeaFace.Stencil, 22); Row("Waves held", _r.Wave.ToString()); Row("Most waves", Save.SkirmishBest.ToString()); Row("Time on watch", Ui.Clock(_r.Time)); Row("Longest watch", Ui.Clock(Mathf.Max(_r.Time, PlayerPrefs.GetFloat("ebbfall.tidewatch.longest", 0)))); Row("Machines stopped", Ui.Num(_r.Kills)); Row("Salvage brought in", Ui.Num(_r.Salvage)); }
            else
            {
                // The form is printed with rules of its own; the typewriter keeps to them. v is a height on the sheet's picture, 0..1.
                float u = 54.6f / pw, e = u * 656 / 845, pitch = 0.0583f * (ph - 120) / (1 - 2 * e), left = 62 * k; float Rule(int i) => 60 + (0.2604f + i * 0.0583f - e) / (1 - 2 * e) * (ph - 120); SeaWord At(string text, float px, SeaFace f, float x, float rest, bool right = false) { var q = new SeaWord(text, px, null, f).Printed(ink); q.At(right ? pw - x - q.TextWidth : x, rest - px * (f == SeaFace.Form ? 0.955f : 0.935f)); _sheet.hierarchy.Add(q); return q; }
                At("Cordon Authority", 54 * k, SeaFace.Stencil, left, Rule(-3) + pitch * 0.46f); At("Notice of forfeiture", 70 * k, SeaFace.Stencil, left, Rule(0) - 7 * k); string[] body = { "The vehicles named below were", "found operating without a", "licence to continue." }; for (int i = 0; i < 3; i++) At(body[i], 34 * k, SeaFace.Form, left, Rule(1 + i) - 6 * k);
                (string, string)[] lines = { ("Time elapsed", Ui.Clock(_r.Time)), ("Machines damaged", Ui.Num(_r.Kills)), ("Vehicles forfeited", _r.RigsLost.ToString()), ("Salvage confiscated", Ui.Num(_r.Salvage)) }; for (int i = 0; i < 4; i++) { At(lines[i].Item1, 34 * k, SeaFace.Form, left, Rule(5 + i) - 6 * k); At(lines[i].Item2, 42 * k, SeaFace.Form, left, Rule(5 + i) - 6 * k, true); }
            }
            _sheet.At(w - pw - 92, h * 0.045f); _sheet.style.transformOrigin = new TransformOrigin(Length.Percent(50), Length.Percent(50)); Root.Add(_sheet); string mark = log ? _best ? "Best watch" : null : "Repossessed"; if (mark != null) { _stamp = new StampMark(mark, 92 * k, log ? SeaPaint.Stamp : SeaPaint.Stamp, pw * 0.80f, Again); _stamp.At(pw * 0.10f, ph * (log ? 0.70f : 0.772f)); _sheet.hierarchy.Add(_stamp); }

            bool check = MissionDirector.I != null && MissionDirector.I.CheckpointStage > 0; int rows = log ? 2 : check ? 4 : 3; float row = Mathf.Min(112 * s, h * 0.54f / rows); Menu(h - 74 * s - row * rows, row);
            if (log) { _menu.Add("Stand another watch", () => Go(Game.I.RestartMission)); _menu.Add("Go home", () => Go(() => Game.I.LeaveMission(GameState.Title))); }
            else { if (check) _menu.Add("Last checkpoint", () => Throw(Game.I.RetryCheckpoint)); _menu.Add("Start over", () => Throw(Game.I.RestartMission)); _menu.Add("Change the crew", () => Throw(() => { BriefingScreen.Known(m, Game.I.Squad); Brief(m); })); _menu.Add("Back to the chart", () => Go(() => Game.I.LeaveMission(GameState.Campaign))); }
            Root.Add(_menu); Root.Add(_menu.Buoy); Root.Add(_hints = Hints((PlayerAction.Confirm, "Select", Choose), (PlayerAction.Back, log ? "Title" : "Chart", () => Back()))); FirstFocus = _menu.First;
        }
        void Arrive2(VisualElement e, float wait) { if (Again) return; e.style.opacity = 0; UiMotion.Play(e, wait, 0.45f, a => { e.style.opacity = a; Ui.Move(e, 0, 50 * (1 - UiMotion.Out(a))); }); }
        /// <summary>Their form goes in the sea, and then we try again.</summary>
        void Throw(Action then) { if (_throw >= 0 || _gone > 0 || Hasty) return; _throw = 0; _then = then; _menu.Release(); AudioDirector.PlayUi("ui_page"); }
        void TickPaper(float dt)
        {
            if (_fall < 1) { _fall += dt / 0.34f; float f = Mathf.Clamp01(_fall), z = Mathf.Lerp(1.55f, 1, f * f); _sheet.style.opacity = Mathf.Clamp01(_fall * 5); _sheet.style.scale = new Scale(new Vector3(z, z, 1)); Ui.Move(_sheet, 0, -Host.Size.y * 0.55f * (1 - f * f)); if (_fall >= 1 && !_thud) { _thud = true; AudioDirector.PlayUi("land_thud", 0.8f); Water.Splash(16); if (_stamp != null) _stamp.Wait = 0.55f; } }
            if (_throw < 0) return; float was = _throw; _throw += dt / 0.62f; float k = Mathf.Clamp01(_throw), c = Mathf.Clamp01(k * 2.4f), q = Mathf.Clamp01((k - 0.28f) / 0.72f), size = Mathf.Lerp(1, 0.16f, 1 - (1 - c) * (1 - c)); _sheet.style.scale = new Scale(new Vector3(size, size * Mathf.Lerp(1, 0.8f, c), 1)); _sheet.style.rotate = new Rotate(-2.2f + c * 30 + q * 430); float sea = Water.LineAt(Host.Size.x * 0.6f) - Host.Size.y * 0.45f; Ui.Move(_sheet, -Host.Size.x * 0.20f * q, -240 * 4 * q * (1 - q) * 0.8f + (sea + 90) * q * q); if (q > 0.9f) _sheet.style.opacity = 1 - (q - 0.9f) * 10;
            if (was < 0.94f && _throw >= 0.94f) { Water.Splash(58, Host.Size.x * 0.56f); AudioDirector.PlayUi("splash_small"); } if (was < 1.3f && _throw >= 1.3f) { var go = _then; _then = null; Go(go); }
        }

        public override void Tick(float dt)
        {
            if (_r == null) { Game.I.LeaveMission(GameState.Title); return; } if (_story != null) { _story.Tick(dt); return; } if (Water == null) return; _t += dt; if (_keep != null) { _keep.Tick(dt); if (_keep.panel == null) _keep = null; } if (_part == Part.Talk) return;
            if (_sheet != null) { TickPaper(dt); return; } Water.Dim = Sea.Ease(Water.Dim, 0.40f, 0.05f, dt); Water.Drift = new Vector2(Mathf.Sin(_t * 0.13f) * 14, Mathf.Cos(_t * 0.17f) * 8) * Sea.Motion; foreach (var q in _sums) q.Tick(dt);
            for (int i = 0; i < _rope.Rope.Load.Length; i++) _rope.Rope.Load[i] = 0; for (int i = 0; i < 3; i++) { var b = _bells[i]; float a = _rope.Rope.P[0].x, z = _rope.Rope.P[21].x; b.On = Mathf.InverseLerp(a, z, b.X); _rope.Rope.Load[Mathf.Clamp(Mathf.RoundToInt(b.On * 21), 1, 20)] += 1.1f; b.Hang(_rope.Rope.At(b.On, out _).y); }
            _peal -= dt; _chimed -= dt; if (_chimed > 0) _gull.Target = new Vector2(Mathf.Lerp(-300, Host.Size.x, _chimed / 4), Host.Size.y * (0.42f + 0.05f * Mathf.Sin(_t * 2))); else _gull.Away = true; if (_part == Part.Bells && (_next -= dt) <= 0) { if (_rung < 3) Ring(); else Choice(); }
        }
        protected internal override void Resized() { if (_story == null && _gone <= 0 && _throw < 0) Rebuild(); }
        public override void Advance() { if (_story != null) _story.Advance(); else if (_part == Part.Talk) _talk?.Advance(); else if (_part == Part.Bells) Ring(); }
        public override bool Back()
        {
            if (_story != null) { _story.End(); return true; } if (_part == Part.Talk && _talk != null) { _talk.End(); return true; } if (_part == Part.Bells) { SkipBells(); return true; } if (_r != null && _throw < 0) Go(() => Game.I.LeaveMission(_r.Mission.IsSkirmish ? GameState.Title : GameState.Campaign)); return true;
        }
        protected override void Closed() { _gone = 0; }
    }

    /// <summary>One of the three bells with the reason painted under it. After the report it can be rung for nothing.</summary>
    class BellItem : SeaItem
    {
        readonly DebriefScreen _page; readonly int _i; readonly SeaWord _why; readonly float _wide; public readonly SeaBell Bell; public float X, On;
        public BellItem(DebriefScreen page, int i, float bell, float wide, string why, float s) : base(null)
        {
            _page = page; _i = i; _wide = wide; ClickSound = null; Act = () => _page.Play(_i); focusable = false; pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.width = wide; Bell = new SeaBell(bell, false); Bell.At((wide - bell) * 0.5f, 0); Add(Bell); _why = new SeaWord(why, 40 * s) { Wrap = wide - 10, Align = 0.5f }.Even(); _why.At(0, bell * 1.02f); _why.style.opacity = 0; Add(_why); style.height = bell * 1.02f + _why.TextHeight + 8;
        }
        public void Hang(float y) { style.left = X - _wide * 0.5f; style.top = y - 6; }
        /// <summary>Show what it stands for.</summary>
        public void Say() { UiMotion.Play(_why, 0.15f, 0.35f, k => { _why.style.opacity = k; Ui.Move(_why, (_wide - _why.TextWidth) * 0.5f, 18 * (1 - UiMotion.Out(k))); }); }
        public void Free() { focusable = true; pickingMode = PickingMode.Position; }
        protected override void OnHot(bool on) { _why.Lit = on; if (on) Bell.Nudge(0.7f); }
    }

    /// <summary>A line of the report: its name, a number that runs up, and a remark.</summary>
    class Sum : VisualElement
    {
        readonly SeaWord _n; readonly float _to; readonly bool _clock; float _wait, _k; int _shown = -1; public bool Plus;
        public Sum(string name, float to, bool clock, float wait, string note, float s)
        {
            _to = Mathf.Floor(to); _clock = clock; _wait = wait; pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.flexDirection = FlexDirection.Row; style.alignItems = Align.Center; style.height = 78 * s; style.opacity = 0; var k = new SeaWord(name, 46 * s, null, SeaFace.Plain); k.style.marginRight = Mathf.Max(20, 372 * s - k.TextWidth); Add(k); Add(_n = new SeaWord("", 72 * s, name == "Salvage" ? SeaPaint.Amber : SeaPaint.Cream)); if (note != null) { var q = new SeaWord(note, 42 * s, SeaPaint.Amber); q.style.marginLeft = 26; Add(q); }
        }
        public void Finish() { _wait = 0; _k = 1; style.opacity = 1; Write(); }
        void Write() { int v = Mathf.RoundToInt(_to * UiMotion.Out(_k)); if (v == _shown) return; _shown = v; _n.Text = _clock ? Ui.Clock(v) : (Plus ? "+" : "") + Ui.Num(v); }
        public void Tick(float dt) { if (_wait > 0) { _wait -= dt; return; } if (_k >= 1 && _shown >= 0) return; int was = _shown; _k = Mathf.Min(1, _k + dt / 0.8f); style.opacity = Mathf.Clamp01(_k * 5); Write(); if (was != _shown && _to > 0) AudioDirector.PlayUi("ui_count", 0.22f); }
    }

    /// <summary>A rig that has just joined, hauled up out of the sea on a rope.</summary>
    class JoinedRig : SeaThing
    {
        readonly string _id; readonly float _wide; readonly SeaTide _sea; readonly SeaPiece _rope = SeaArt.Get("rope"), _ring = SeaArt.Get("ring"); readonly Vector2[] _line = new Vector2[2]; Swing _s; float _up = -1, _v, _y; bool _out; public float X, Y; public SeaWord Name;
        public JoinedRig(string id, float wide, SeaTide sea) { _id = id; _wide = wide; _sea = sea; At(0, 0); }
        public void Rise(bool now) { if (_up >= 0) return; _up = now ? 1 : 0; _y = now ? 0 : 900; _out = now; if (now && Name != null) Name.style.opacity = 1; }
        protected override bool Step(float dt)
        {
            if (_up < 0) return false; _up += dt; for (float l = dt; l > 0; l -= 0.0167f) { float q = Mathf.Min(l, 0.0167f); _v += (-_y * 9 - _v * 4.6f) * q; _y += _v * q; } if (!_out && _y < 330) { _out = true; _sea.Splash(64, X); _s.Push(1.1f * Sea.Motion); AudioDirector.PlayUi("splash_large", 0.8f); AudioDirector.PlayUi("swap_rig", 0.7f); } _s.Step(dt, 2.7f, 0.6f, Mathf.Sin(Sea.T * 0.7f) * 0.02f * Sea.Motion); if (Name != null && _up > 1.1f) Name.style.opacity = Mathf.Min(1, (_up - 1.1f) * 3); return true;
        }
        protected override void Paint(SeaPen pen)
        {
            if (_up < 0) return; float y = Y + _y; _line[0] = new Vector2(X, -20); _line[1] = new Vector2(X, y + 10); pen.Rope(_rope, _line, 2, 11); pen.Pic(_ring, X, y + 4, 46); pen.Pool(X, y + _wide * 0.62f, _wide * 0.7f, _wide * 0.5f, new Color(1, 0.66f, 0.32f), 0.32f * Sea.Lamp, 1, 1.5f); pen.Wet = true; pen.Expose = 0.28f; pen.Around(X, y, _s.Angle); Shore.Hung(pen, _id, 0, 0, _wide); pen.Home(); pen.Reset();
        }
    }

    /// <summary>A rubber stamp: a word in a double rule, struck once, with the ink thin in places.</summary>
    class StampMark : SeaThing
    {
        readonly SeaText _t = new SeaText(); readonly SeaPen.Brush _b = new SeaPen.Brush { Print = true, Stain = 0, Wear = 1 }; readonly string _word; readonly float _size, _wide, _tall; readonly Color _ink; float _k; bool _hit; public float Wait = 1e6f;
        public StampMark(string word, float size, Color ink, float wide, bool there) { _word = word; _size = size; _ink = ink; _b.Colour = ink; Text(); if (_t.Width > wide - 60) { _size *= (wide - 60) / _t.Width; Text(); } _wide = _t.Width + _size * 0.62f; _tall = _size * 1.5f; Fix(wide, _tall); style.rotate = new Rotate(-9); if (there) { _k = 1; _hit = true; Wait = 0; } }
        void Text() => _t.Set(_word, _size, SeaFace.Stencil, 0, 0, 0, 0.03f);
        protected override void Shown() => Text();
        protected override bool Step(float dt) { if (_hit && _k >= 1) return false; if ((Wait -= dt) > 0) return false; _k = Mathf.Min(1, _k + dt / 0.13f); if (_k >= 1 && !_hit) { _hit = true; AudioDirector.PlayUi("ui_stamp"); var p = parent; if (p != null) UiMotion.Play(p, 0, 0.28f, t => Ui.Move(p, Mathf.Sin(t * 22) * 5 * (1 - t), (1 - t) * 10)); } return true; }
        protected override void Paint(SeaPen pen)
        {
            if (_k <= 0) return; float z = Mathf.Lerp(2.1f, 1, _k * _k), w = _wide, h = _tall, r = _size * 0.075f; pen.Around(contentRect.width * 0.5f, h * 0.5f, 0, z); pen.Alpha = Mathf.Clamp01(_k * 1.4f) * 0.92f;
            for (int i = 0; i < 2; i++) { float e = i * r * 2.1f, t = i == 0 ? r : r * 0.45f, x0 = -w * 0.5f + e, y0 = -h * 0.5f + e, x1 = w * 0.5f - e, y1 = h * 0.5f - e; pen.Stroke(x0, y0 + t * 0.5f, x1 - x0, t, _ink, 0.86f); pen.Stroke(x0, y1 - t * 0.5f, x1 - x0, t, _ink, 0.80f); pen.Stroke(x0, (y0 + y1) * 0.5f, t, y1 - y0, _ink, 0.84f); pen.Stroke(x1 - t, (y0 + y1) * 0.5f, t, y1 - y0, _ink, 0.78f); }
            pen.Text(_t, -_t.Width * 0.5f, -_t.Height * 0.5f, _b); pen.Alpha = 1; pen.Home();
        }
    }
}
