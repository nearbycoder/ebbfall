using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// A haul order, outside on the Constancy's plates. First the story, then the talk through lamplit portholes, then the job in chalk on the hull and the
    /// rigs on a rope above the water: hook up the ones that go. Heading out lets the rope go.
    /// </summary>
    public class BriefingScreen : UiScreen
    {
        enum Part { Story, Talk, Job }
        /// <summary>Set when coming back from the garage, or for a job that is run again, so the story is not told twice.</summary>
        public static string SkipIntroFor; static string[] _keepSquad; static string _heard;
        /// <summary>Tell the next story whatever was told before.</summary>
        public static void Forget() => _heard = null;
        /// <summary>The next time this job opens: no story, and the crew that last went out is still on the rope.</summary>
        public static void Known(MissionDef m, string[] crew) { SkipIntroFor = m.Id; _keepSquad = crew; }
        Part _part; UiStoryPlayer _story; LampTalk _talk; MissionDef _m; readonly List<string> _squad = new List<string>(); CrewRope _rope; readonly List<CrewHook> _hooks = new List<CrewHook>(); SeaWord _count, _about; HeadOut _go; SeaHints _hints; int _wait; float _t, _refused, _leave; readonly List<SeaWord> _chalk = new List<SeaWord>(); readonly List<string> _text = new List<string>(); int _line; MapPlan _map; string _hot; Vector2 _side; VisualElement _deck; bool _sunk; float _show = 1;

        protected override void Build()
        {
            _m = Game.I.Mission; _story = null; _talk = null; _rope = null; _hooks.Clear(); _leave = -1; _wait = 0; if (_m == null) { _wait = -1; return; }
            if (Again) { Hull(); if (_part == Part.Talk) Talk(); else Job(); return; }
            var half = Game.Waiting; if (half != null && half.Mission == _m.Id && SkipIntroFor != _m.Id) Known(_m, half.Squad);
            bool again = SkipIntroFor == _m.Id || _heard == _m.Id; if (SkipIntroFor != _m.Id) _keepSquad = null; SkipIntroFor = null; _squad.Clear(); _squad.AddRange(again && _keepSquad != null ? _keepSquad : Game.I.Squad); _keepSquad = null; Trim();
            if (_m.Intro.Count > 0 && !again) { _part = Part.Story; _story = new UiStoryPlayer(_m.Intro, () => Ashore(true), "Skip to the job", () => Ashore(false)); Water = _story.Water; Root.Add(_story); FirstFocus = _story; } else { Hull(); if (again || _m.Briefing.Count == 0) Job(); else Talk(); }
        }
        /// <summary>Out of the story and alongside the ship, under cover of the wave.</summary>
        void Ashore(bool talk) { Root.Clear(); _story = null; FirstFocus = null; Hull(); if (talk && _m.Briefing.Count > 0) Talk(); else Job(); Host.Focus(FirstFocus); }
        void Hull() { Water = new SeaTide { Behind = Shore.Tex("hull"), PictureAbove = true, Waves = 9, Pace = 0.05f, Zoom = 1 }; Water.Jump(Again ? Line : 1.16f); Water.Level = Line; Root.Add(Water); }
        const float Line = 0.145f; float Side => Mathf.Min(Host.Size.y * 0.37f, Host.Size.x * 0.235f);

        void Talk()
        {
            _part = Part.Talk; float h = Host.Size.y; _talk = new LampTalk(_m.Briefing, Host.Size, h * 0.375f, h * 0.215f, () => { _hints?.RemoveFromHierarchy(); Job(); Host.Focus(FirstFocus); }); Root.Add(_talk); Root.Add(_hints = Hints((PlayerAction.Confirm, "Go on", _talk.Advance), (PlayerAction.Back, "Skip", _talk.End))); FirstFocus = _talk; _keep = _talk;
        }
        LampTalk _keep;

        void Trim()
        {
            foreach (var r in _m.Required) if (!_squad.Contains(r)) _squad.Insert(0, r); _squad.RemoveAll(r => !Save.UnlockedRigs.Contains(r) && Array.IndexOf(_m.Required, r) < 0 && Array.IndexOf(_m.Squad, r) < 0);
            while (_squad.Count > Mathf.Max(1, _m.SquadSize)) { int i = _squad.FindLastIndex(r => Array.IndexOf(_m.Required, r) < 0); if (i < 0) break; _squad.RemoveAt(i); }
        }

        void Job()
        {
            _part = Part.Job; Root.Add(_deck = Ui.Layer()); _sunk = false; _show = 1; _heard = _m.Id; _talk = null; _t = 0; _line = 0; _refused = 0; _chalk.Clear(); _text.Clear(); Vector2 size = Host.Size; float w = size.x, h = size.y, s = Mathf.Min(h / 1080, w / 1720); float side = Side, room = w - side - 250;
            string over = _m.IsSkirmish ? _m.Location + ", all night" : "Haul order " + _m.Number + ", " + _m.Location + ", " + (_m.Time ?? "").ToLowerInvariant(); var o = new SeaWord(over, 46, SeaPaint.Amber); o.At(104, h * 0.163f); _deck.Add(o); var t = new SeaWord(_m.Title, 150 * s); if (t.TextWidth > room) t.Size = 150 * s * room / t.TextWidth; float y = h * 0.163f + o.TextHeight - 8 * s; t.At(98, y); _deck.Add(t); y += t.TextHeight - 2 * s + t.Tail * 0.8f; foreach (var e in new[] { o, t }) { var k = e; if (Again) continue; k.style.opacity = 0; UiMotion.Play(k, 0.1f, 0.4f, a => { k.style.opacity = a; Ui.Move(k, -46 * (1 - UiMotion.Out(a)), 0); }); }
            // The job in chalk, a line at a time.
            int n = _m.Goals.Length + (string.IsNullOrEmpty(_m.Optional) ? 0 : 1); float row = Mathf.Min(60 * s, (h * 0.585f - y) / Mathf.Max(1, n)), px = Mathf.Clamp(row * 0.86f, 34, 50);
            for (int i = 0; i < n; i++) { bool extra = i == _m.Goals.Length; var c = Shore.Chalked("", px); c.Colour = extra ? SeaPaint.Amber : Shore.Chalk; c.At(104, y + i * row); _chalk.Add(c); _text.Add(extra ? "If you can: " + char.ToLowerInvariant(_m.Optional[0]) + _m.Optional.Substring(1) : (i + 1) + ".  " + _m.Goals[i]); _deck.Add(c); }
            _wait = 2;       // the plan is worked out two frames later, behind the water

            // The crew's rope runs from the stern to the eye in the plating.
            var eye = new Vector2(Mathf.Min(w * 0.5f + 380 * s, w * 0.698f), h * 0.5645f); var pool = new List<string>(); foreach (var r in UnitCatalog.PlayerRigs) if (Save.UnlockedRigs.Contains(r) || Array.IndexOf(_m.Required, r) >= 0 || Array.IndexOf(_m.Squad, r) >= 0) pool.Add(r);
            float gap = Mathf.Min(pool.Count < 4 ? 370 * s : 320 * s, (eye.x - 110) / pool.Count), from = Mathf.Max(60 + gap * 0.5f, (eye.x - 60) * 0.5f - gap * (pool.Count - 1) * 0.5f); _deck.Add(_rope = new CrewRope(new Vector2(-50 - Host.Edge.x, h * 0.555f), eye, Mathf.Min(372 * s, gap * 1.72f), s, Water, pool.Count)); _hooks.Clear();
            for (int i = 0; i < pool.Count; i++) { string rig = pool[i]; int at = _rope.Add(rig, from + gap * i); var k = new CrewHook(this, rig, gap, h * 0.345f, Mathf.Min(42 * s, gap * 0.19f)); k.style.left = from + gap * (i - 0.5f); k.style.top = h * 0.560f; _deck.Add(k); _hooks.Add(k); k.Index = at; }

            float rx = eye.x + 74 * s; _deck.Add(_count = new SeaWord("", 54, SeaPaint.Amber)); _count.At(rx, h * 0.598f); _deck.Add(_about = new SeaWord("", 40, null, SeaFace.Plain) { Wrap = w - rx - 60 }); _about.At(rx, h * 0.598f + _count.TextHeight); _side = new Vector2(rx, h * 0.598f); _deck.Add(_go = new HeadOut(this, Launch, Mathf.Min(150 * s, (w - rx - 60) / 3.55f))); _go.style.left = rx - 8; _go.style.top = h * 0.715f; FirstFocus = _go;
            _deck.Add(_hints = Hints((PlayerAction.Confirm, "Head out", Choose), (PlayerAction.DeckGun, "Garage", Garage), (PlayerAction.Back, _m.IsSkirmish ? "Title" : "Chart", () => Back()))); if (Again) foreach (var c in _chalk) { c.Text = _text[_line++]; } Rehang(true); Look(null);
        }
        void Terms(float side) { string gun = _m.DeckGunCharges == 0 ? "no deck gun" : "deck gun " + (_m.DeckGunCharges == 1 ? "once" : _m.DeckGunCharges == 2 ? "twice" : _m.DeckGunCharges + " times"); var c = Shore.Chalked(_m.ParTime > 0 && !_m.IsSkirmish ? "Good time " + Ui.Clock(_m.ParTime) + ", " + gun : char.ToUpperInvariant(gun[0]) + gun.Substring(1), 40); float room = Host.Size.x - 60 - _side.x; if (c.TextWidth > room) c.Size = 40 * room / c.TextWidth; c.At(_side.x, Host.Size.y * 0.168f + side - 2); _deck.Add(c); c.style.opacity = 0; UiMotion.Play(c, Again ? 0 : 1.2f, 0.4f, k => c.style.opacity = k); }
        /// <summary>What a rig is for, in a few words.</summary>
        public static string Role(string rig) { var b = UnitCatalog.Get(rig).Blurb ?? ""; int dot = b.IndexOf('.'); return dot > 0 ? b.Substring(0, dot) : b; }

        void Rehang(bool now) { for (int i = 0; i < _hooks.Count; i++) _rope.Set(i, _squad.IndexOf(_hooks[i].Rig), now); _count.Text = "Crew " + _squad.Count + " of " + _m.SquadSize; }
        /// <summary>The highlight moved to a rig, or to Head out (null).</summary>
        internal void Look(string rig)
        {
            if (_hints == null || _rope == null) return; _hot = rig; for (int i = 0; i < _hooks.Count; i++) _rope.Light(i, _hooks[i].Rig == rig); if (_refused > 0) return; _count.style.opacity = 1; _about.At(_side.x, _side.y + _count.TextHeight); _about.Colour = SeaPaint.Cream; _about.Text = rig == null ? "" : Role(rig); _hints.Say(0, rig == null ? "Head out" : _squad.Contains(rig) ? "Let it down" : "Hook it up");
        }
        internal void Toggle(int i)
        {
            if (_leave >= 0) return; string rig = _hooks[i].Rig; if (Array.IndexOf(_m.Required, rig) >= 0) { Refuse(i, "This job cannot be done without the " + UnitCatalog.Get(rig).Name + "."); return; }
            if (_squad.Contains(rig)) { if (_squad.Count > 1) _squad.Remove(rig); else { Refuse(i, "Somebody has to go."); return; } }
            else { if (_squad.Count >= _m.SquadSize) { int j = _squad.FindLastIndex(r => Array.IndexOf(_m.Required, r) < 0); if (j < 0) { Refuse(i, "There is no room for one more."); return; } _squad.RemoveAt(j); } _squad.Add(rig); }
            _refused = 0; Rehang(false); Look(rig);
        }
        void Refuse(int i, string why) { AudioDirector.PlayUi("ui_deny"); _rope.Shake(i); _count.style.opacity = 0; _about.At(_side.x, _side.y + 4); _about.Text = why; _about.Colour = SeaPaint.Coral; _refused = 2.6f; }

        void Garage() { if (_leave >= 0) return; Known(_m, _squad.ToArray()); GarageScreen.ReturnTo = GameState.Briefing; Game.I.SetState(GameState.Garage); }
        /// <summary>Heading out lets go of a job that is half done, this one or another. Ask first, and offer to carry on with it.</summary>
        void Launch()
        {
            var half = _m.IsSkirmish ? null : Game.Waiting; if (_leave >= 0) return; if (half == null) { Off(); return; }
            bool crew = half.Squad.Length == _squad.Count; foreach (var r in half.Squad) crew &= _squad.Contains(r); Host.Push(new HalfDoneOverlay(_m, half, half.Mission != _m.Id || crew, Off));
        }
        protected internal override void Covered(bool on) { _sunk = on; if (!on && Water != null) { Water.Level = Line; Water.Pace = 0.06f; } }
        void Off() { if (_leave >= 0) return; _leave = 0; _heard = null; Look(null); AudioDirector.PlayUi("horn", 0.8f); _rope.Drop(); }

        public override void Tick(float dt)
        {
            if (_wait < 0) { _wait = 0; Game.I.SetState(GameState.Campaign); return; } if (_m == null) return; if (_part == Part.Story) { _story?.Tick(dt); return; } _t += dt; Water.Drift = new Vector2(Mathf.Sin(_t * 0.31f) * 5, Mathf.Sin(_t * 0.47f) * 4) * Sea.Motion; if (_keep != null) { _keep.Tick(dt); if (_keep.panel == null) _keep = null; } if (_part != Part.Job) return;
            if (!_sunk) { Water.Dim = Sea.Ease(Water.Dim, 0, 0.08f, dt); Water.Waves = Sea.Ease(Water.Waves, 9, 0.05f, dt); } float want = _sunk ? 0 : 1; if (_show != want) { _show = Mathf.MoveTowards(_show, want, dt * 4); _deck.style.opacity = _show; Ui.Show(_deck, _show > 0); }
            if (_wait > 0 && --_wait == 0) { float side = Side; _map ??= MapPlan.For(_m); if (_map != null) { var p = new ChalkPlan(_map, side, Again ? 0 : 0.7f); p.At(Host.Size.x - 62 - side, Host.Size.y * 0.168f); _deck.Insert(_deck.IndexOf(_rope), p); } Terms(side); }
            if (_line < _chalk.Count && _t > 0.55f + _line * 0.34f) { _chalk[_line].Type(_text[_line], 64); _line++; AudioDirector.PlayUi("ui_tick", 0.5f); } if (_refused > 0 && (_refused -= dt) <= 0) Look(_hot); if (!_sunk && Shore.Pressed(PlayerAction.DeckGun)) Garage();
            if (_leave >= 0) { float was = _leave, end = 0.55f + _squad.Count * 0.17f; _leave += dt; if (was < end && _leave >= end) Host.Wash(() => Game.I.StartMission(_m, _squad.ToArray())); }
        }
        protected internal override void Resized() { if (_part != Part.Story && _leave < 0) Rebuild(); }
        public override void Advance() { if (_part == Part.Story) _story?.Advance(); else if (_part == Part.Talk) _talk?.Advance(); }
        public override bool Back()
        {
            if (_part == Part.Story && _story != null) { _story.End(); return true; } if (_part == Part.Talk && _talk != null) { _talk.End(); return true; } if (_leave >= 0) return true; Game.I.SetState(_m != null && _m.IsSkirmish ? GameState.Title : GameState.Campaign); return true;
        }
        protected override void Closed() { if (Again) return; _map?.Dispose(); _map = null; _keep = null; }
    }

    /// <summary>The way out: the biggest words on the page, standing at the waterline.</summary>
    class HeadOut : SeaItem
    {
        readonly BriefingScreen _page; readonly SeaWord _w; float _lean;
        public HeadOut(BriefingScreen page, Action act, float size) : base(act) { _page = page; ClickSound = null; style.position = Position.Absolute; Add(_w = new SeaWord("Head out", size) { Wet = true }); _w.style.transformOrigin = new TransformOrigin(0, Length.Percent(70)); style.paddingLeft = 8; style.paddingRight = 20; }
        protected override void OnHot(bool on) { _w.Lit = on; _w.Colour = on ? SeaPaint.Amber : SeaPaint.Cream; float from = _lean, to = on ? 1 : 0; UiMotion.Play(this, 0, 0.22f, k => { _lean = Mathf.Lerp(from, to, UiMotion.Out(k)); float z = 1 + 0.05f * _lean; _w.style.scale = new Scale(new Vector3(z, z, 1)); }); if (!on) return; _page.Look(null); if (SeaTide.Top != null && layout.width > 1) SeaTide.Top.Splash(14, layout.center.x); }
    }

    /// <summary>The place on the rope where one rig can be chosen. The rope draws the rig; this is what the pointer and the highlight touch.</summary>
    class CrewHook : SeaItem
    {
        readonly BriefingScreen _page; readonly SeaWord _name; public readonly string Rig; public int Index;
        public CrewHook(BriefingScreen page, string rig, float wide, float tall, float size) : base(null) { _page = page; Rig = rig; Act = () => _page.Toggle(Index); ClickSound = null; style.position = Position.Absolute; style.width = wide; style.height = tall; _name = new SeaWord(UnitCatalog.Get(rig).Name, size) { Wet = true }; _name.At((wide - _name.TextWidth) * 0.5f, tall - _name.TextHeight * 1.1f); Add(_name); }
        protected override void OnHot(bool on) { _name.Lit = on; if (on) _page.Look(Rig); }
    }

    /// <summary>
    /// The rigs of the crew on one heavy rope. A rig that goes hangs high with a brass number on it, the others are let down until the sea has them, and the
    /// rope gives under every one of them. Covers the page; it knows nothing about who may go.
    /// </summary>
    class CrewRope : SeaThing
    {
        sealed class Rig { public string Id; public float X, Y, V, Hot, Shake, Fall = -1; public int Place = -1, Knot; public bool Lit, Gone; public Swing S; public float Wait; }
        readonly SeaRope _rope; readonly SeaPiece _strand = SeaArt.Get("hawser"), _thin = SeaArt.Get("rope"), _ring = SeaArt.Get("ring"); readonly SeaPiece[] _tally = new SeaPiece[4]; readonly SeaWord[] _no = new SeaWord[4]; readonly List<Rig> _r = new List<Rig>(); readonly Vector2 _a, _b; readonly Vector2[] _two = new Vector2[2]; readonly float _wide, _s, _full; readonly SeaTide _sea;
        public CrewRope(Vector2 a, Vector2 b, float wide, float scale, SeaTide sea, int count) { _full = Mathf.Clamp01((count - 2) / 4f); _a = a; _b = b; _wide = wide; _s = scale; _sea = sea; _rope = new SeaRope(a, b, 24, 0.992f + 0.014f * _full); for (int i = 0; i < 4; i++) { _tally[i] = SeaArt.Get("tally" + (i + 1)); Add(_no[i] = new SeaWord((i + 1).ToString(), 50 * scale)); _no[i].At(0, 0); _no[i].visible = false; _no[i].usageHints = UsageHints.DynamicTransform; } At(0, 0); }
        public int Add(string id, float x) { _r.Add(new Rig { Id = id, X = x, Knot = Mathf.Clamp(Mathf.RoundToInt((x - _a.x) / (_b.x - _a.x) * 23), 1, 22) }); return _r.Count - 1; }
        float Low => 96 * _s;
        /// <summary>place: 0.. in the crew, -1 stays behind.</summary>
        public void Set(int i, int place, bool now)
        {
            var r = _r[i]; bool up = place >= 0, was = r.Place >= 0; r.Place = place; if (now) { r.Y = up ? 0 : Low; return; } if (up == was) return; r.S.Push((up ? 1 : -1) * 0.9f * Sea.Motion); _sea.Splash(up ? 16 : 34, r.X); AudioDirector.PlayUi(up ? "swap_rig" : "splash_large", up ? 0.7f : 0.45f); if (up) AudioDirector.PlayUi("splash_small", 0.4f);
        }
        public void Light(int i, bool on) => _r[i].Lit = on;
        public void Shake(int i) { _r[i].Shake = 1; _r[i].S.Push(1.6f * Sea.Motion); }
        /// <summary>Let go of the crew, one after another.</summary>
        public void Drop() { foreach (var r in _r) if (r.Place >= 0) { r.Fall = 0; r.Wait = 0.12f + r.Place * 0.17f; } }
        protected override bool Step(float dt)
        {
            for (int i = 0; i < _rope.Load.Length; i++) _rope.Load[i] = 0; foreach (var r in _r)
            {
                r.Hot = Sea.Ease(r.Hot, r.Lit ? 1 : 0, 0.14f, dt); r.Shake = Mathf.Max(0, r.Shake - dt * 2.4f); r.S.Step(dt, 3.1f, 0.8f, Mathf.Sin(Sea.T * 0.8f + r.X) * 0.022f * Sea.Motion + Sea.Wind * 0.004f);
                if (r.Fall >= 0) { if ((r.Wait -= dt) > 0) continue; if (r.Fall == 0) { _rope.Pluck(r.Knot, new Vector2(0, -9)); AudioDirector.PlayUi("ui_open", 0.6f); } r.Fall += dt; r.V += 3600 * dt; r.Y += r.V * dt; if (!r.Gone && r.Y > 90 * _s) { r.Gone = true; _sea.Splash(46, r.X); AudioDirector.PlayUi("splash_large", 0.8f); } continue; }
                float to = r.Place >= 0 ? -12 * r.Hot * _s : Low; for (float l = dt; l > 0; l -= 0.0167f) { float q = Mathf.Min(l, 0.0167f); r.V += ((to - r.Y) * 46 - r.V * 8.4f) * q; r.Y += r.V * q; } _rope.Load[r.Knot] += (r.Place >= 0 ? 0.9f : 0.25f) * (0.25f + 0.75f * _full);
            }
            _rope.Step(dt, Sea.Wind * 0.5f * Sea.Motion); Numbers(); return true;
        }
        /// <summary>The number stamped in the brass is hard to read, so the same number is painted over it.</summary>
        void Numbers()
        {
            for (int i = 0; i < 4; i++)
            {
                Rig on = null; foreach (var r in _r) if (r.Place == i && r.Fall < 0) on = r; _no[i].visible = on != null; if (on == null) continue; var p = Hook(on); float a = Tilt(on); var n = _no[i];
                n.style.rotate = new Rotate(new Angle(a, AngleUnit.Radian)); n.style.translate = new Translate(p.x + 30 * _s - Mathf.Sin(a) * 28 * _s - n.TextWidth * 0.5f, p.y + 14 * _s + Mathf.Cos(a) * 28 * _s - n.TextHeight * 0.5f);
            }
        }
        static float Tilt(Rig r) => Mathf.Sin(Sea.T * 1.7f + r.X) * 0.07f * Sea.Motion + r.S.Angle - 0.12f;
        Vector2 Hook(Rig r) => _rope.At(Mathf.InverseLerp(_a.x, _b.x, r.X), out _);
        protected override void Paint(SeaPen pen)
        {
            foreach (var r in _r) if (r.Hot > 0.02f) pen.Pool(r.X, _a.y + 250 * _s + r.Y * 0.7f, _wide * 0.62f, _wide * 0.62f, new Color(1, 0.74f, 0.44f), r.Hot * 0.30f * Sea.Lamp, 1, 1.5f);
            pen.Pool(_b.x, _b.y, 46 * _s, 46 * _s, new Color(0.01f, 0.01f, 0.01f), 0.9f); _rope.Paint(pen, _strand, 19 * _s);
            foreach (var r in _r) { var p = Hook(r); if (r.Y > 3 && r.Fall < 0) { _two[0] = p; _two[1] = p + new Vector2(0, r.Y + 8); pen.Rope(_thin, _two, 2, 8 * _s); } pen.Shadow(_ring, p.x + 4, p.y + 8, 52 * _s, 0, 0.5f, 0.5f, 0.6f, 6); pen.Pic(_ring, p.x, p.y + 6 * _s, 52 * _s); }
            foreach (var r in _r) { var p = Hook(r); float shake = Mathf.Sin(r.Shake * 26) * 9 * r.Shake; pen.Wet = true; pen.Shade = r.Place < 0 ? -0.20f * (1 - r.Hot) : 0; pen.Expose = 0.16f + r.Hot * 0.22f; pen.Around(p.x + shake, p.y + r.Y - 2 * _s, r.S.Angle); Shore.Hung(pen, r.Id, 0, 0, _wide); pen.Home(); pen.Reset(); }
            foreach (var r in _r) if (r.Place >= 0 && r.Fall < 0) { var p = Hook(r); var t = _tally[Mathf.Clamp(r.Place, 0, 3)]; pen.Around(p.x + 30 * _s, p.y + 14 * _s, Tilt(r)); pen.Shadow(t, 4, 34 * _s, 66 * _s, 0, 0.5f, 0.5f, 0.6f, 8); pen.Expose = 0.25f; pen.Pic(t, 0, 28 * _s, 66 * _s); pen.Reset(); pen.Home(); }
        }
    }
}
