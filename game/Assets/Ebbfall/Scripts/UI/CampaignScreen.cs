using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The chart of the Meridin Basin on its table, with real water on it. Every job that is open floats there as a bottle with a note in it; twine runs along
    /// the jobs that are done. The Constancy is the garage and Corrigal's Light is Tidewatch. A lantern follows the highlight. Each job done lets a little more sea in,
    /// and the wave that does it leaves the next bottle.
    /// </summary>
    public class CampaignScreen : UiScreen
    {
        static string _last, _shown; SeaChart _chart; VisualElement _deck, _say; readonly List<ChartThing> _things = new List<ChartThing>(); ChartThing _at, _comes; ChartTwine _twine; SeaWord _over, _name, _sub, _best, _weather; BellRow _bells; SeaHints _hints; readonly Gull[] _gulls = new Gull[2]; readonly float[] _scare = new float[2];
        BottleNote _open; MissionDef _going; SeaSheet _sheet; float _t, _go, _turn, _note, _wave; bool _swept;

        protected override void Build()
        {
            Vector2 size = Host.Size; float w = size.x, h = size.y; _things.Clear(); _at = _comes = null; _going = null; _sheet = null; _go = 0; _swept = false; _wave = -1; if (!Again) { _t = 0; _note = 0; }
            var list = UiData.Campaign; int done = 0; foreach (var m in list) if (Save.IsComplete(m.Id)) done++; float far = (float)done / Mathf.Max(1, list.Count); var next = UiData.NextMission();
            _chart = new SeaChart { Level = 0.165f + 0.435f * Mathf.Pow(far, 1.15f), Rough = Roughness(Save.Difficulty), House = ChartSites.Light + new Vector2(-42, -152), Beam = 0.45f, BeamAngle = 0.9f }; _chart.Fit(size); Root.Add(_chart);
            Root.Add(_deck = Ui.Layer()); _twine = new ChartTwine(_chart, list); _deck.Add(_twine);
            bool arrive = !Again && next != null && _shown != next.Id; if (next != null) _shown = next.Id; if (arrive && done > 0) _chart.Level = 0.165f + 0.435f * Mathf.Pow((done - 1f) / list.Count, 1.15f);

            var ship = new ChartThing(this, Garage) { Over = "The Constancy", Name = "Garage", Sub = Ui.Num(Save.Salvage) + " salvage to spend" }; Put(ship, new ChartToy(0, 224 * _chart.Scale), ChartSites.Home, 300, 190); Tag(ship, "Garage", 84 * Mathf.Max(0.9f, _chart.Scale)); ship.Reach = 330;
            var watch = MissionCatalog.Skirmish; var light = new ChartThing(this, () => Uncork(watch)) { Mission = watch, Over = watch.Location + ", all night", Name = watch.Title, Sub = Save.SkirmishBest > 0 ? "Best watch: wave " + Save.SkirmishBest : watch.Subtitle }; Put(light, new ChartToy(1, 190 * _chart.Scale), ChartSites.Light + new Vector2(0, -92), 250, 250); Tag(light, "Tidewatch", 140 * _chart.Scale); light.Reach = 360;
            ChartThing first = null; foreach (var m in list)
            {
                bool ok = Save.IsComplete(m.Id); if (!ok && !UiData.IsOpen(m)) continue; var mission = m; var r = Save.Record(m.Id); var t = new ChartThing(this, () => Uncork(mission)) { Mission = m, Over = m.Location + ", " + (m.Time ?? "").ToLowerInvariant(), Name = m.Title, Sub = m.Subtitle, Record = r };
                float wide = (m == next ? 226 : 168) * Mathf.Min(1.1f, _chart.Scale); t.Bottle = new BottleNote(wide, ok ? BottleNote.State.Empty : BottleNote.State.Sealed, m.Number * 1.3f, ChartSites.Lie(m.Number)); Put(t, t.Bottle, ChartSites.Place(m), Mathf.Max(wide + 20, 190), 120); if (ok) { var b = new BellRow(34) { Won = r.Bells }; b.At(Mathf.Max(wide + 20, 190) * 0.5f - b.Width * 0.5f, 96); t.Add(b); }
                if (m == next) { first = t; if (arrive) { _comes = t; t.style.opacity = 0; } }
            }
            foreach (var t in _things) if (first == null && t.Mission != null && t.Mission.Id == _last) first = t; if (first == null) first = _things.Count > 2 ? _things[_things.Count - 1] : ship; if (!arrive && _last != null) foreach (var t in _things) if (t.Key == _last) first = t; FirstFocus = first;

            for (int i = 0; i < 2; i++) { _gulls[i] = new Gull { Scale = 0.62f + i * 0.2f }; _gulls[i].Place(new Vector2(w * (i == 0 ? 1.1f : -0.1f), h * 0.2f)); _deck.Add(_gulls[i]); _scare[i] = 0; }
            Root.Add(new ChartShade(new Vector2(w * 0.17f, h * 0.15f), new Vector2(Mathf.Min(w * 0.30f, 620), h * 0.24f))); Root.Add(_say = Ui.Layer()); _over = new SeaWord("", 44, SeaPaint.Amber); _name = new SeaWord("", Mathf.Min(168, h * 0.156f)); _sub = new SeaWord("", 48, null, SeaFace.Plain) { Wrap = Mathf.Min(900, w * 0.5f) }; _best = new SeaWord("", 42, SeaPaint.Amber); _bells = new BellRow(62); foreach (var e in new[] { _over, _name, _sub, _best }) _say.Add(e); _say.Add(_bells);
            _weather = new SeaWord("", 40, null, SeaFace.Plain); _weather.style.opacity = 0; Root.Add(_weather); Root.Add(_hints = Hints((PlayerAction.Confirm, "Open", Choose), (PlayerAction.DeckGun, Weather, Change), (PlayerAction.Back, "Title", () => Back())));
            Water = new SeaTide { Behind = UiRoot.Silt, Waves = 12, Pace = 0.072f }; Water.Jump(Again ? -0.08f : 1.16f); Water.Level = -0.08f; Root.Add(Water); Look(first, true); if (Again) _chart.Settle(); if (!arrive && !Again) _twine.Grown = 1; else if (arrive) _twine.Grown = 0; if (arrive) _wave = 0; else _twine.Grown = 1; if (arrive && done > 0) _rise = 0.165f + 0.435f * Mathf.Pow(far, 1.15f); else _rise = _chart.Level;
        }
        float _rise;
        static float Roughness(Difficulty d) => d == Difficulty.Calm ? 0.08f : d == Difficulty.Choppy ? 0.42f : 1;
        static string Weather => "Difficulty: " + UiData.DifficultyNames[(int)Save.Difficulty].ToLowerInvariant();

        void Put(ChartThing t, VisualElement e, Vector2 site, float wide, float tall)
        {
            Vector2 p = _chart.ToPage(site); p.x = Mathf.Clamp(p.x, wide * 0.42f, Host.Size.x - wide * 0.42f); t.Site = site; t.Key = t.Mission != null ? t.Mission.Id : "garage"; t.style.position = Position.Absolute; t.style.width = wide; t.style.height = tall; t.style.left = p.x - wide * 0.5f; t.style.top = p.y - tall * 0.5f; e.style.position = Position.Absolute; float ew = e is BottleNote b ? b.style.width.value.value : ((ChartToy)e).Wide, eh = e is BottleNote b2 ? b2.style.height.value.value : ((ChartToy)e).Tall; e.style.left = (wide - ew) * 0.5f; e.style.top = (tall - eh) * 0.5f; t.Inner = e; t.Add(e); _things.Add(t); _deck.Add(t);
        }
        static void Tag(ChartThing t, string word, float below) { var w = new SeaWord(word, 44); w.At(t.style.width.value.value * 0.5f - w.TextWidth * 0.5f, t.style.height.value.value * 0.5f + below - w.TextHeight * 0.5f); t.Label = w; t.Add(w); }

        /// <summary>A thing on the chart has the highlight: carry the lantern there and say what it is.</summary>
        internal void Look(ChartThing t, bool now = false)
        {
            if (t == null || _at == t || _going != null) return; _at = t; if (t.Mission != null || t.Key == "garage") _last = t.Key; _chart.Lantern = t.Site; _chart.Reach = t.Reach; _turn = now ? 1 : 0;
            bool done = t.Record != null; _over.Text = t.Over; _name.Text = t.Name; float big = Mathf.Min(168, Host.Size.y * 0.156f), room = _chart.ToPage(ChartSites.Light).x - 116 * _chart.Scale - 98; _name.Size = big; if (_name.TextWidth > room) _name.Size = big * room / _name.TextWidth; _sub.Text = t.Sub; bool next = t.Bottle != null && !done; var half = Game.Waiting; _best.Text = done ? "Best time " + Ui.Clock(t.Record.BestTime) : half != null && half.Mission == t.Key ? "Half done: " + half.Label : next ? "Next job" : ""; _bells.Won = done ? t.Record.Bells : 0; Ui.Show(_bells, done);
            float y = Host.Size.y * 0.060f; _over.At(104, y); _name.At(98, y + _over.TextHeight - 14); y += _over.TextHeight - 14 + _name.TextHeight - 10 + _name.Tail; _sub.At(104, y); y += _sub.TextHeight + 10; _bells.At(104, y); _best.At(done ? 104 + _bells.Width + 26 : 104, y + (done ? 10 : 0)); _hints?.Say(0, t.Key == "garage" ? "Go aboard" : t.Key == "tidewatch" ? "Keep watch" : done ? "Run it again" : "Open the note");
        }

        /// <summary>An arrow or stick push on the chart. The jobs follow the twine, so left and right walk along it; anything else is the nearest thing that really lies that way.</summary>
        internal void Walk(ChartThing from, NavigationMoveEvent.Direction d)
        {
            Vector2 way = d == NavigationMoveEvent.Direction.Left ? Vector2.left : d == NavigationMoveEvent.Direction.Right ? Vector2.right : d == NavigationMoveEvent.Direction.Up ? Vector2.down : Vector2.up; ChartThing best = null; float low = float.MaxValue;
            foreach (var t in _things)
            {
                if (t == from) continue; Vector2 to = t.Site - from.Site; float far = Mathf.Max(1, to.magnitude), c = Vector2.Dot(to, way) / far; if (c <= 0.5f) continue; float s = far / (c * c);
                if (c > 0.6f && t.Bottle != null && from.Bottle != null && Mathf.Abs(t.Mission.Number - from.Mission.Number) == 1) s *= 0.1f; if (s < low) { low = s; best = t; }
            }
            best?.Focus();
        }
        void Garage() { if (_going != null || _go > 0) return; _go = 1; GarageScreen.ReturnTo = GameState.Campaign; Game.I.SetState(GameState.Garage); }
        /// <summary>Pull the cork. A first run shows what the note says before the sea comes over; a job that is known goes at once.</summary>
        void Uncork(MissionDef m)
        {
            if (_going != null || m == null) { if (_going != null) _go = 9; return; } if (_comes != null && _comes.Mission == m) { _wave = Mathf.Max(_wave, 1); return; } _going = m; _go = 0; _last = m.Id; if (_at?.Bottle == null || m.IsSkirmish) { _go = 9; return; }
            _open = _at.Bottle; if (_at.Record != null) _open.Set(BottleNote.State.Sealed); _open.Open(); AudioDirector.PlayUi("ui_page"); _chart.Reach = 620; if (_at.Record != null) { _go = 0.95f; return; }
            float w = 560, x = _chart.ToPage(_at.Site).x, y = _chart.ToPage(_at.Site).y; float tall = 150; var words = new List<SeaWord> { new SeaWord("Haul order " + m.Number, 52).Printed(), }; foreach (var g in m.Goals) words.Add(new SeaWord(g, 34, null, SeaFace.Plain) { Wrap = w - 112 }.Printed()); foreach (var e in words) tall += e.TextHeight + 12; _sheet = new SeaSheet(SeaSheetKind.Paper, w, tall, -2.4f); foreach (var e in words) { e.style.marginBottom = 12; _sheet.Add(e); }
            _sheet.At(Mathf.Clamp(x + 110, 40, Host.Size.x - w - 40), Mathf.Clamp(y - tall * 0.75f, 30, Host.Size.y - tall - 110)); _sheet.Unroll(); _deck.Add(_sheet); _hints.Say(0, "Go on");
        }

        void Change()
        {
            Save.SetDifficulty((Difficulty)(((int)Save.Difficulty + 1) % 3)); SaveSystem.Save(); _hints.Say(1, Weather); _chart.Rough = Roughness(Save.Difficulty); _weather.Text = DifficultyOverlay.Note[(int)Save.Difficulty]; _weather.At(104, Host.Size.y - 74 - _weather.TextHeight * 0.5f + 12); _note = 4.5f; if (Save.Difficulty == Difficulty.Squall) AudioDirector.PlayUi("thunder_" + Random.Range(1, 4), 0.4f); else AudioDirector.PlayUi("splash_small", 0.5f); foreach (var t in _things) t.Bottle?.Nudge((Random.value - 0.5f) * 2);
        }

        public override void Tick(float dt)
        {
            if (_chart == null) return; _t += dt; float h = Host.Size.y, m = Sea.Motion; _chart.BeamAngle += dt * (_at != null && _at.Key == "tidewatch" ? 0.85f : 0.34f) * (Sea.Calm ? 0.5f : 1); _chart.Beam = Sea.Ease(_chart.Beam, _at != null && _at.Key == "tidewatch" ? 1.25f : 0.5f, 0.05f, dt); if (Shore.Pressed(PlayerAction.DeckGun) && _going == null) Change();
            float o = Sea.Ease(_weather.resolvedStyle.opacity, _note > 0 ? 1 : 0, 0.12f, dt); _note -= dt; _weather.style.opacity = o; if (_turn < 1) { _turn = Mathf.Min(1, _turn + dt * 5); _say.style.opacity = _turn; Ui.Move(_say, -26 * (1 - _turn) * (1 - _turn), 0); }
            // The wave: the sea comes in from the gates, lifts everything it passes, and leaves a bottle behind.
            if (_wave >= 0 && !_swept) { _wave += dt; if (_wave > 1.0f) { _swept = true; _chart.Bore(); _chart.Level = _rise; AudioDirector.PlayUi("splash_large", 0.8f); } }
            if (_chart.BoreRunning) foreach (var t in _things)
            {
                float d = _chart.BoreAt - t.Site.x; if (t.Hit || d > 0) continue; t.Hit = true; t.Bottle?.Nudge(-3.2f); if (t != _comes) continue; _comes = null; AudioDirector.PlayUi("splash_small"); AudioDirector.PlayUi("ui_note", 0.7f); UiMotion.Play(t, 0, 0.9f, k => { float e = UiMotion.Out(k); Ui.Move(t, 210 * (1 - e), -46 * (1 - e)); t.style.opacity = Mathf.Clamp01(k * 4); });
            }
            if (_swept) _twine.Grown = Mathf.MoveTowards(_twine.Grown, 1, dt * 0.55f);
            foreach (var t in _things) if (t.Inner != null && (t.Bottle != null || t.Key == "garage")) { float s = t.Site.x * 0.013f, a = (2 + 6 * _chart.Rough) * m * (t.Bottle != null ? 1 : 0.45f); Ui.Move(t.Inner, Mathf.Sin(_t * 0.7f + s) * a, Mathf.Cos(_t * 0.9f + s * 1.7f) * a); }
            for (int i = 0; i < 2; i++)      // one out over the gates, one over the twine: never across a name
            {
                var g = _gulls[i]; float a = _t * (0.16f + i * 0.05f) + i * 2.4f; Vector2 c = _chart.ToPage(i == 0 ? ChartSites.Light + new Vector2(420, -150) : new Vector2(1150, 660)); g.Target = c + new Vector2(Mathf.Cos(a) * (190 + i * 230), Mathf.Sin(a * 1.3f) * (70 + i * 70)) * _chart.Scale; g.Circle = 46; var ms = UnityEngine.InputSystem.Mouse.current; if (_scare[i] > 0) { _scare[i] -= dt; g.Target += new Vector2(520 * (i == 0 ? 1 : -1), -420); g.Circle = 0; }
                else if (ms != null && PlayerInput.Device == InputDeviceKind.Keyboard && ms.delta.ReadValue().sqrMagnitude > 2) { Vector2 q = RuntimePanelUtils.ScreenToPanel(Root.panel, new Vector2(ms.position.ReadValue().x, Screen.height - ms.position.ReadValue().y)); if ((q - g.Where).sqrMagnitude < 70 * 70) { _scare[i] = 1.6f; AudioDirector.PlayUi("ui_hover", 0.5f); } }
            }
            if (_going != null && _go < 100) { _go += dt; if (_go > (_sheet != null ? 1.55f : 1.1f)) { _go = 100; Game.I.OpenBriefing(_going); } }
        }
        protected internal override void Resized() { if (_going == null) Rebuild(); }
        public override bool Back() { if (_going != null) return true; BriefingScreen.Forget(); Game.I.SetState(GameState.Title); return true; }
        protected override void Closed() { _things.Clear(); _open = null; }
    }

    /// <summary>The corner the lantern does not reach, so the words on it stay bright.</summary>
    public class ChartShade : SeaThing
    {
        readonly Vector2 _at, _size; public ChartShade(Vector2 at, Vector2 size) { _at = at; _size = size; At(0, 0); }
        protected override void Paint(SeaPen pen) { pen.Pool(_at.x, _at.y, _size.x, _size.y, new Color(0.02f, 0.016f, 0.01f), 0.62f, 0, 1.3f); }
    }

    /// <summary>Something on the chart that can be chosen: a bottle, the ship, the lighthouse.</summary>
    public class ChartThing : SeaItem
    {
        readonly CampaignScreen _page; public string Key, Over, Name, Sub; public MissionDef Mission; public MissionRecord Record; public Vector2 Site; public VisualElement Inner; public BottleNote Bottle; public SeaWord Label; public float Reach = 430; public bool Hit;
        public ChartThing(CampaignScreen page, System.Action act) : base(act) { _page = page; ClickSound = null; }
        protected override bool Steer(NavigationMoveEvent.Direction d) { _page.Walk(this, d); return true; }
        protected override void OnHot(bool on) { if (Bottle != null) Bottle.Hot = on; if (Inner is ChartToy t) t.Hot = on; if (Label != null) Label.Lit = on; if (on) _page.Look(this); }
    }

    /// <summary>The Constancy or the lighthouse, small enough to stand on a chart.</summary>
    public class ChartToy : SeaThing
    {
        static readonly Rect[] Uv = { new Rect(8 / 1024f, 1 - (8 + 276) / 512f, 600 / 1024f, 276 / 512f), new Rect(616 / 1024f, 1 - (8 + 483) / 512f, 400 / 1024f, 483 / 512f) }; readonly int _i; float _hot; public readonly float Wide, Tall; public bool Hot;
        public ChartToy(int which, float wide) { _i = which; Wide = wide; Tall = wide * (which == 0 ? 276f / 600 : 483f / 400); Fix(Wide, Tall); }
        protected override bool Step(float dt) { float was = _hot; _hot = Sea.Ease(_hot, Hot ? 1 : 0, 0.14f, dt); return Mathf.Abs(_hot - was) > 0.0005f || _hot > 0.01f; }
        protected override void Paint(SeaPen pen)
        {
            float w = Wide * (1 + _hot * 0.06f), h = Tall * (1 + _hot * 0.06f), x = Wide * 0.5f, y = Tall * 0.5f; if (_i == 0) pen.Pool(x + w * 0.03f, y + h * 0.18f, w * 0.56f, h * 0.46f, Color.black, 0.62f); else { pen.Pool(x - w * 0.10f, y + h * 0.36f, w * 0.52f, h * 0.17f, Color.black, 0.72f); pen.Pool(x + w * 0.26f, y + h * 0.40f, w * 0.36f, h * 0.15f, Color.black, 0.62f); } if (_hot > 0.01f) pen.Pool(x, y, w * 0.75f, h * 0.85f, new Color(1, 0.70f, 0.34f), _hot * 0.34f * Sea.Lamp, 1, 2);
            pen.Expose = 0.12f + _hot * 0.30f; pen.Image(Shore.Tex("toys"), Uv[_i], x, y, w, h); pen.Reset(); if (_i == 1) pen.Pool(x - w * 0.233f, y - h * 0.26f, w * 0.40f, w * 0.40f, new Color(1, 0.82f, 0.46f), (0.6f + _hot * 0.4f) * Sea.Lamp, 1, 2);
        }
    }

    /// <summary>Up to three little ship's bells in a row: bright ones are earned.</summary>
    public class BellRow : SeaThing
    {
        readonly SeaPiece _p = SeaArt.Get("bell"); readonly float _s; int _won; public float Width => _s * 3.1f;
        public BellRow(float size) { _s = size; Fix(Width, size); }
        public int Won { get => _won; set { if (_won == value) return; _won = value; Touch(); } }
        protected override void Paint(SeaPen pen) { for (int i = 0; i < 3; i++) { float x = _s * (0.5f + i * 1.05f); bool on = i < _won; pen.Shadow(_p, x + _s * 0.06f, _s * 0.60f, _s, 0, 0.5f, 0.5f, 0.6f, _s * 0.12f); pen.Shade = on ? 0 : -0.72f; pen.Expose = on ? 0.5f : 0; pen.Pic(_p, x, _s * 0.5f, _s); pen.Reset(); } }
    }

    /// <summary>Twine pulled round a brass pin at every job, from the first one to the one that is next.</summary>
    public class ChartTwine : SeaThing
    {
        readonly SeaPiece _rope = SeaArt.Get("rope"), _ring = SeaArt.Get("ring"); readonly Vector2[] _pts = new Vector2[200]; readonly Vector2[] _pins = new Vector2[16]; int _n, _pinned, _from; float _grown = 1, _drawn = -1;
        public ChartTwine(SeaChart chart, IReadOnlyList<MissionDef> list)
        {
            At(0, 0); var p = new List<Vector2>(); foreach (var m in list) if (SaveSystem.Data.IsComplete(m.Id) || UiData.IsOpen(m)) p.Add(chart.ToPage(ChartSites.Place(m)) + new Vector2(0, 26 * chart.Scale));
            for (int i = 0; i < p.Count - 1 && _n < 180; i++) { if (i == p.Count - 2) _from = _n; Vector2 a = p[Mathf.Max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Mathf.Min(p.Count - 1, i + 2)]; for (int j = 0; j < 12; j++) { float t = j / 12f; Vector2 q = 0.5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t), s = Vector2.Lerp(b, c, t); _pts[_n++] = Vector2.Lerp(s, q, 0.45f); } }
            if (p.Count > 1) _pts[_n++] = p[p.Count - 1]; foreach (var q in p) if (_pinned < _pins.Length) _pins[_pinned++] = q;
        }
        /// <summary>How far the newest stretch has been pulled, 0..1.</summary>
        public float Grown { get => _grown; set => _grown = value; }
        protected override bool Step(float dt) { if (_grown == _drawn) return false; _drawn = _grown; return true; }
        protected override void Paint(SeaPen pen) { int n = _n == 0 ? 0 : _from + Mathf.RoundToInt((_n - _from) * _grown); pen.Expose = 0.25f; pen.Rope(_rope, _pts, n, 7); pen.Reset(); for (int i = 0; i < _pinned; i++) { if (i == _pinned - 1 && _grown < 1 && _pinned > 1) break; pen.Shadow(_ring, _pins[i].x + 3, _pins[i].y + 5, 30, 0, 0.5f, 0.5f, 0.6f, 5); pen.Expose = 0.3f; pen.Pic(_ring, _pins[i].x, _pins[i].y, 30); pen.Reset(); } }
    }

    /// <summary>Where each job lies on the chart, in chart units. art-src/ui-shore/chart.py digs the sea bed at the same places, so every bottle has water under it.</summary>
    public static class ChartSites
    {
        static readonly Vector2[] Sites = { new Vector2(240, 838), new Vector2(486, 676), new Vector2(762, 800), new Vector2(1006, 628), new Vector2(1290, 770), new Vector2(1196, 462), new Vector2(1496, 590), new Vector2(1668, 800), new Vector2(1404, 236), new Vector2(1716, 300) };
        public static readonly Vector2 Light = new Vector2(1044, 322), Home = new Vector2(196, 560);
        static readonly float[] Lies = { -14, 12, -22, 8, -9, 17, -16, 11, -19, 14 };
        public static Vector2 Place(MissionDef m) => Sites[Mathf.Clamp(m.Number - 1, 0, Sites.Length - 1)];
        public static float Lie(int number) => Lies[Mathf.Clamp(number - 1, 0, Lies.Length - 1)];
    }
}
