using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Asks before something is lost, in the same sea as the page below. Saying yes lets the words go down before anything happens.</summary>
    public class ConfirmOverlay : UiScreen
    {
        /// <summary>The words of the page below need a moment to go before the new ones come.</summary>
        internal const float Wait = -0.9f;
        readonly string _title, _body, _yes, _no; readonly Action _act; SeaMenu _menu; VisualElement _all, _say; float _show, _going = -1;
        public ConfirmOverlay(string title, string body, string yes, Action act, string no = "Keep it") { _title = title; _body = body; _yes = yes; _act = act; _no = no; }
        protected override void Build()
        {
            Borrow(); _show = Again ? 1 : Wait; _going = -1; float w = Host.Size.x, h = Host.Size.y; Root.Add(_all = Ui.Layer()); _all.style.opacity = Mathf.Clamp01(_show); _all.Add(_say = Ui.Layer()); var t = new SeaWord(_title, 118) { Wet = true }; t.At(112, h * 0.13f); _say.Add(t); var b = new SeaWord(_body, 46, null, SeaFace.Plain) { Wrap = Mathf.Min(1180, w - 240), Wet = true }.Even(); b.At(120, h * 0.13f + t.TextHeight + 12); _say.Add(b);
            _menu = new SeaMenu(Water, 84, Mathf.Min(112, h * 0.13f)); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = Mathf.Max(h * 0.50f, h * 0.13f + t.TextHeight + b.TextHeight + 60); _menu.Add(_no, Host.Pop).ClickSound = "ui_back"; _menu.Add(_yes, () => { if (_going >= 0) return; _going = 0; _menu.Release(); Water.Splash(46, 320); Water.Level = Mathf.Max(Water.Level, 0.93f); Water.Pace = 0.07f; AudioDirector.PlayUi("drown_1", 0.6f); }); _all.Add(_menu); _all.Add(_menu.Buoy); FirstFocus = _menu.First;
            _all.Add(Hints((PlayerAction.Confirm, "Select", Choose), (PlayerAction.Back, _no, () => Back())));
        }
        public override void Tick(float dt)
        {
            if (Water == null) return; Water.Waves = Sea.Ease(Water.Waves, 9, 0.05f, dt); Water.Dim = Sea.Ease(Water.Dim, 0.45f, 0.08f, dt); if (_show < 1) { _show = Mathf.Min(1, _show + dt * 4); float k = Mathf.Max(0, _show); _all.style.opacity = k; Ui.Move(_say, 0, 50 * (1 - UiMotion.Out(k))); }
            if (_going < 0) return; _going += dt / 0.55f; float g = Mathf.Clamp01(_going); Ui.Move(_say, 0, g * g * 420); _all.style.opacity = 1 - g * g; if (_going >= 1) { Host.Pop(); _act(); }
        }
        public override bool Back() { if (_going < 0) Host.Pop(); return true; }
        protected internal override void Resized() { if (_going < 0) Rebuild(); }
        protected internal override float Drain() { if (!OwnWater) return 0; _menu.Release(); Water.Level = -0.1f; Water.Pace = 0.09f; UiMotion.Play(_say, 0, 0.2f, t => { _all.style.opacity = 1 - t; Water.Dim = 0.45f * (1 - t); }); return 1; }
    }

    /// <summary>Three kinds of weather to play in. The whole screen's sea shows what each one means before a word is read.</summary>
    public class DifficultyOverlay : UiScreen
    {
        SeaMenu _menu; VisualElement _all, _say; float _show, _gust; int _at = 1;
        static readonly float[] Height = { 2.5f, 13, 33 }, Gloom = { 0, 0.16f, 0.52f }; internal static readonly string[] Note = { "Easy. Tougher rigs, and the Authority is slow to shoot.", "Normal. The way the crew would tell it.", "Hard. They hit hard, and nobody is coming to tow you." };
        protected override void Build()
        {
            Borrow(); _show = Again ? 1 : ConfirmOverlay.Wait; if (!Again) _at = 1; float h = Host.Size.y; Root.Add(_all = Ui.Layer()); _all.style.opacity = Mathf.Clamp01(_show); _all.Add(_say = Ui.Layer()); var t = new SeaWord("What is the sea doing?", 118) { Wet = true }; t.At(112, h * 0.13f); _say.Add(t); var b = new SeaWord("This is how hard the jobs are. Change it whenever you like, in Settings.", 42, null, SeaFace.Plain) { Wet = true }; b.At(120, h * 0.13f + t.TextHeight + 8); _say.Add(b);
            _menu = new SeaMenu(Water, 104, Mathf.Min(138, h * 0.13f)); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = h * 0.42f; for (int i = 0; i < 3; i++) { var d = (Difficulty)i; _menu.Add(UiData.DifficultyNames[i], () => Begin(d), Note[i]); } _menu.Changed += i => { if (i == _at) return; _at = i; _gust = 0.5f; if (i == 2) AudioDirector.PlayUi("thunder_" + UnityEngine.Random.Range(1, 4), 0.4f); }; _all.Add(_menu); _all.Add(_menu.Buoy); FirstFocus = _menu.Item(_at);
            _all.Add(Hints((PlayerAction.Confirm, "Start", Choose), (PlayerAction.Back, "Back", () => Back())));
        }
        public override void Tick(float dt)
        {
            if (Water == null) return; Water.Waves = Sea.Ease(Water.Waves, Height[_at], 0.035f, dt); Water.Dim = Sea.Ease(Water.Dim, Gloom[_at], 0.05f, dt); if (_show < 1) { _show = Mathf.Min(1, _show + dt * 4); float k = Mathf.Max(0, _show); _all.style.opacity = k; Ui.Move(_say, 0, 50 * (1 - UiMotion.Out(k))); }
            // A squall throws the surface about and knocks the buoy; a calm sea leaves both alone.
            if (_at > 0 && (_gust -= dt) <= 0) { float f = _at == 2 ? 1 : 0.3f; _gust = UnityEngine.Random.Range(0.25f, 0.8f) / f; Water.Splash(UnityEngine.Random.Range(8, 20) * f * (UnityEngine.Random.value < 0.5f ? -1 : 1), UnityEngine.Random.value * Host.Size.x); _menu.Buoy.Knock(UnityEngine.Random.Range(-0.7f, 0.7f) * f * Sea.Motion); }
        }
        static void Begin(Difficulty d) => Host.Wash(() => { SaveSystem.ResetCampaign(); SaveSystem.Data.Difficulty = d; SaveSystem.Save(); if (UiData.Campaign.Count > 0) Game.I.OpenBriefing(UiData.Campaign[0]); else Game.I.SetState(GameState.Campaign); });
        public override bool Back() { Host.Pop(); return true; }
        protected internal override void Resized() => Rebuild();
    }

    /// <summary>Heading out while a job is half done: pick it up where it was left, or let go of it and begin at the first minute.</summary>
    public class HalfDoneOverlay : UiScreen
    {
        readonly MissionDef _to; readonly SavedRun _half; readonly Action _fresh; SeaMenu _menu; VisualElement _all, _say; float _show; int _at;
        /// <param name="carry">Light "Carry on" first. Not for somebody who has just picked another crew.</param>
        public HalfDoneOverlay(MissionDef to, SavedRun half, bool carry, Action fresh) { _to = to; _half = half; _at = carry ? 0 : 1; _fresh = fresh; }
        static string Crew(string[] rigs) { string s = ""; for (int i = 0; i < rigs.Length; i++) s += (i == 0 ? "" : i == rigs.Length - 1 ? " and " : ", ") + UnitCatalog.Get(rigs[i]).Name; return s; }
        protected override void Build()
        {
            Borrow(); _show = Again ? 1 : ConfirmOverlay.Wait; float w = Host.Size.x, h = Host.Size.y; string was = MissionCatalog.Get(_half.Mission).Title; bool same = _half.Mission == _to.Id; Root.Add(_all = Ui.Layer()); _all.style.opacity = Mathf.Clamp01(_show); _all.Add(_say = Ui.Layer());
            var t = new SeaWord("Where were we?", 118) { Wet = true }; t.At(112, h * 0.13f); _say.Add(t); var b = new SeaWord((same ? "" : was + " is half done. ") + "Last checkpoint: " + _half.Label + ", with " + Crew(_half.Squad) + ".", 42, null, SeaFace.Plain) { Wrap = Mathf.Min(1180, w - 240), Wet = true }.Even(); b.At(120, h * 0.13f + t.TextHeight + 8); _say.Add(b);
            _menu = new SeaMenu(Water, 104, Mathf.Min(138, h * 0.13f)); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = h * 0.48f; _menu.Add("Carry on", () => Host.Wash(Game.I.CarryOn), same ? "From there, with the same crew" : "Back to " + was);
            _menu.Add(same ? "Start afresh" : "Head out", () => { Host.Pop(); _fresh(); }, same ? "From the first minute, with this crew" : "And let go of " + was); _menu.Changed += i => _at = i; _all.Add(_menu); _all.Add(_menu.Buoy); FirstFocus = _menu.Item(_at);
            _all.Add(Hints((PlayerAction.Confirm, "Select", Choose), (PlayerAction.Back, "Back", () => Back())));
        }
        public override void Tick(float dt) { if (Water == null) return; Water.Waves = Sea.Ease(Water.Waves, 9, 0.05f, dt); Water.Dim = Sea.Ease(Water.Dim, 0.45f, 0.08f, dt); if (_show < 1) { _show = Mathf.Min(1, _show + dt * 4); float k = Mathf.Max(0, _show); _all.style.opacity = k; Ui.Move(_say, 0, 50 * (1 - UiMotion.Out(k))); } }
        public override bool Back() { Host.Pop(); return true; }
        protected internal override void Resized() => Rebuild();
    }

    /// <summary>
    /// Pause: the sea comes up over the battlefield and the choices float in it. The jobs hang on a signal hoist to the right, and what the radio has said
    /// is in a bottle.
    /// </summary>
    public class PauseOverlay : UiScreen
    {
        SeaMenu _menu; VisualElement _deck; readonly List<SeaWord> _words = new List<SeaWord>(); float[] _ride = new float[0]; SignalHoist _hoist; LogBottle _bottle; SeaHints _hints; float _t, _show; bool _sunk, _reading;
        protected override void Build()
        {
            var d = MissionDirector.I; var def = Game.I.Mission; bool skirmish = def != null && def.IsSkirmish; float w = Host.Size.x, h = Host.Size.y; if (!Again) { _t = 0; _sunk = false; } _show = 1;
            Water = new SeaTide { Waves = 11, Pace = 0.075f, Dim = Again ? 0.36f : 0, Dusk = Again ? 0.5f : 0 }; Water.Jump(Again ? 0.6f : -0.07f); Root.Add(Water); Water.Snapshot(); Root.Add(_deck = Ui.Layer());
            var name = new SeaWord(def != null ? def.Title : "Paused", Mathf.Min(118, h * 0.11f)) { Wet = true }; name.At(112, h * 0.065f); _deck.Add(name);
            bool check = d != null && d.CheckpointStage > 0; int rows = check ? 5 : 4; float top = h * 0.065f + name.TextHeight + h * 0.045f, row = Mathf.Min(116, (h - top - 100) / rows); _menu = new SeaMenu(Water, Mathf.Min(84, row * 0.8f), row); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = top; _deck.Add(_menu);
            _menu.Add("Back to work", Resume); if (check) _menu.Add("Last checkpoint", () => Ask("Back to the last checkpoint?", "Everything since then is undone.", "Go back", Game.I.RetryCheckpoint)); _menu.Add("Start over", () => Ask("Start this job over?", "You go back to the first minute.", "Start over", Game.I.RestartMission));
            _menu.Add("Settings", () => Host.Push(new SettingsOverlay())); _menu.Add(skirmish ? "Go home" : "Leave the job", () => Ask(skirmish ? "Go home?" : "Leave the job?", check ? "Everything since the last checkpoint is undone. You can carry on from there another time." : "You lose the salvage picked up out here.", "Leave", () => Game.I.LeaveMission(skirmish ? GameState.Title : GameState.Campaign)));
            _words.Clear(); for (int i = 0; i < _menu.Count; i++) _words.Add(_menu.Item(i).Q<SeaWord>()); _ride = new float[_words.Count]; FirstFocus = _menu.First;
            float x = Mathf.Max(w * 0.60f, 830); if (d != null && d.Objectives.Count > 0) { _hoist = new SignalHoist(d.Objectives, w - x - 20, h); _hoist.At(x, 0); _deck.Add(_hoist); } else _hoist = null;
            _bottle = new LogBottle(Host.Hud.Log, w, h); _deck.Add(_bottle); _deck.Add(_menu.Buoy); _bottle.X = w >= 1700 ? w * 0.53f : Mathf.Max(w * 0.50f, 735); _deck.Add(_bottle.Sheet); _deck.Add(_hints = Hints((PlayerAction.Confirm, "Select", Choose), (PlayerAction.Back, "Back to work", () => Back()))); _reading = false;
        }
        static void Ask(string t, string b, string yes, Action a) => Host.Push(new ConfirmOverlay(t, b, yes, () => Host.Wash(a), "Stay"));
        static void Resume() { if (Game.I.Paused) Game.I.SetPaused(false); else Host.Pop(); }
        protected internal override void Covered(bool on) { _sunk = on; if (on) { _menu.Release(); _bottle.Shut(); } else { _menu.Hold(); Host.Focus(_menu.Item(Mathf.Max(0, _menu.Selected))); } }
        protected internal override void Resized() => Rebuild();
        public override void Tick(float dt)
        {
            if (Water == null) return; _t += dt; if (!_sunk) { Water.Dim = Sea.Ease(Water.Dim, 0.36f, 0.06f, dt); Water.Dusk = Sea.Ease(Water.Dusk, 0.5f, 0.06f, dt); Water.Waves = Sea.Ease(Water.Waves, 11, 0.05f, dt); Water.Warm.a = _menu.Buoy.Lamp * 0.4f * _show; } float want = _sunk ? 0 : 1; if (_show != want) { _show = Mathf.MoveTowards(_show, want, dt * 4); _deck.style.opacity = _show; Ui.Show(_deck, _show > 0); }
            _bottle.Run(dt, Water); if (_reading != _bottle.Open) { _reading = _bottle.Open; _hints.Show(0, !_reading); _hints.Say(1, _reading ? "Roll it up" : "Back to work"); } if (_hoist != null) { float o = _bottle.Open ? 0 : 1; if (_hoist.resolvedStyle.opacity != o) _hoist.style.opacity = Mathf.MoveTowards(_hoist.resolvedStyle.opacity, o, dt * 4); } if (_t < 1.3f) return;
            // What the water touches moves with it: the chosen word rides the swell, the ones below it hang in the current, the dry ones stay put.
            float mean = 0, m = Sea.Motion; for (int i = 0; i < 5; i++) mean += Water.LineAt(Host.Size.x * (i + 0.5f) / 5) / 5; int sel = _menu.Selected;
            for (int i = 0; i < _words.Count; i++) { _ride[i] = Sea.Ease(_ride[i], i < sel ? 0 : i == sel ? 1 : 0.45f, 0.05f, dt); if (_ride[i] < 0.01f) continue; float x = 116 + _words[i].TextWidth * 0.5f, up = Mathf.Clamp(Water.LineAt(x) - mean, -22, 22), hang = i == sel ? 0 : 1; Ui.Move(_words[i], Mathf.Sin(_t * 0.9f - i * 0.8f) * 7 * hang * m * _ride[i], (i == sel ? up * 0.8f : Mathf.Sin(_t * 1.3f - i) * 4 * m) * _ride[i]); _words[i].style.rotate = new Rotate(Mathf.Clamp(Water.SlopeAt(x) * 30, -3, 3) * _ride[i]); }
        }
        protected internal override float Drain()
        {
            _menu.Release(); Water.Level = -0.12f; Water.Pace = 0.10f; Water.Splash(30); AudioDirector.PlayUi("splash_small", 0.6f); float dim = Water.Dim, dusk = Water.Dusk; var sea = Water; UiMotion.Play(_deck, 0, 0.22f, t => { _deck.style.opacity = 1 - t; sea.Dim = dim * (1 - t); sea.Dusk = dusk * (1 - t); sea.Warm.a = 0; }); UiMotion.Play(sea, 1.5f, 1, t => sea.style.opacity = 1 - t); return 2.5f;
        }
        public override bool Back() { if (_bottle.Open) { _bottle.Shut(); Host.Focus(_menu.First); } else Resume(); return true; }
    }

    /// <summary>The jobs as a signal hoist: one rope down the screen into the water, a flag for each job with its name beside it.</summary>
    class SignalHoist : SeaThing
    {
        sealed class Row { public SeaPiece Flag; public float Y, H, Fly, Want, Phase; public bool Lost; }
        readonly List<Row> _rows = new List<Row>(); readonly SeaRope _rope; readonly SeaPiece _strand = SeaArt.Get("rope"); const float X = 34; float _in;
        public SignalHoist(List<Objective> jobs, float width, float height)
        {
            Fix(width, height); _rope = new SeaRope(new Vector2(X, -30), new Vector2(X, height + 30), 20, 1.005f); float y = 74;
            // What has to be done now comes first, then the extras, then what is finished.
            for (int rank = 0; rank < 3; rank++) foreach (var o in jobs)
            {
                if (rank != (o.State != ObjectiveState.Active ? 2 : o.Optional ? 1 : 0)) continue;
                var r = new Row { Flag = SeaArt.Get(SeaFlags.For(o)), H = o.Optional ? 62 : 78, Y = y, Phase = y, Want = o.State == ObjectiveState.Active ? 1 : 0.14f, Lost = o.State == ObjectiveState.Failed }; float left = X + r.H / r.Flag.Aspect + 34; var n = new SeaWord(o.Text, 44) { Wet = true, Wrap = Mathf.Max(220, width - left - 10) }.Even();
                string tally = o.State == ObjectiveState.Done ? "Done" : o.State == ObjectiveState.Failed ? "Lost" : o.Target > 0 ? Mathf.Min(o.Count, o.Target) + " of " + o.Target : o.Optional ? "If you can" : null; float tall = n.TextHeight + (tally != null ? 42 : 0); if (y + Mathf.Max(r.H, tall) > height - 110) return;
                n.At(left, y - 6); Add(n); if (tally != null) { var t = new SeaWord(tally, 38, o.State == ObjectiveState.Done ? SeaPaint.Glow : o.State == ObjectiveState.Failed ? SeaPaint.Coral : SeaPaint.Amber) { Wet = true }; t.At(left, y - 6 + n.TextHeight); Add(t); } _rows.Add(r); y += Mathf.Max(r.H, tall) + 42;
            }
        }
        protected override bool Step(float dt) { _in = Mathf.Min(1, _in + dt * 1.6f); for (int i = 0; i < _rows.Count; i++) { var r = _rows[i]; r.Phase += dt * (3 + Sea.Wind * 1.3f) * (Sea.Calm ? 0.5f : 1); r.Fly = Sea.Ease(r.Fly, r.Want, 0.06f, dt); } _rope.Step(dt, Sea.Wind * 0.30f * Sea.Motion, 0.6f); return true; }
        protected override void Paint(SeaPen pen)
        {
            pen.Wet = true; _rope.Paint(pen, _strand, 11); pen.Reset(); float tall = contentRect.height + 60;
            for (int i = 0; i < _rows.Count; i++) { var r = _rows[i]; float run = UiMotion.Out(Mathf.Clamp01(_in * 1.5f - i * 0.15f)), y = Mathf.Lerp(contentRect.height + 40, r.Y, run); var p = _rope.At((y + 30) / tall, out _); if (r.Lost) pen.Tint = new Color(0.45f, 0.42f, 0.42f); pen.Cloth(r.Flag, p.x, y, r.H / r.Flag.Aspect, r.H, r.Phase, r.Fly, Sea.Wind * Sea.Motion); pen.Reset(); }
        }
    }

    /// <summary>The radio log, adrift in a bottle. Pull the note out and everything that has been said unrolls; up and down, the wheel or a finger read back.</summary>
    class LogBottle : SeaItem
    {
        readonly BottleNote _b; readonly SeaWord _tag; readonly IReadOnlyList<DialogueLine> _log; public readonly SeaSheet Sheet; readonly float _w, _h, _pw, _ph; public float X; float _roll; bool _open; int _back; float _drag, _y; bool _held;
        public bool Open => _open;
        public LogBottle(IReadOnlyList<DialogueLine> log, float w, float h) : base(null)
        {
            _log = log; _w = w; _h = h; ClickSound = null; Act = () => { if (_open) Shut(); else Unroll(); }; style.position = Position.Absolute; style.width = 210; style.height = 150; _b = new BottleNote(190, log.Count > 0 ? BottleNote.State.Sealed : BottleNote.State.Empty, 1.3f, -14); _b.At(10, 60); Add(_b); _tag = new SeaWord("Radio log", 42) { Wet = true }; _tag.At(105 - _tag.TextWidth * 0.5f, 0); Add(_tag); Ui.Show(this, log.Count > 0);
            _pw = Mathf.Min(860, w * 0.52f, w - 705); _ph = h - 130; Sheet = new SeaSheet(SeaSheetKind.Paper, _pw, _ph, 0.8f, 64) { Open = 0 }; Sheet.At(w - _pw - 60, 24); Ui.Show(Sheet, false); Sheet.RegisterCallback<WheelEvent>(e => Read(e.delta.y > 0 ? -1 : 1)); Sheet.RegisterCallback<PointerDownEvent>(e => { focusController?.IgnoreEvent(e); _held = true; _drag = e.position.y; Sheet.CapturePointer(e.pointerId); }); Sheet.RegisterCallback<PointerMoveEvent>(e => { if (!_held) return; float d = e.position.y - _drag; if (Mathf.Abs(d) < 46) return; _drag = e.position.y; Read(d > 0 ? 1 : -1); }); Sheet.RegisterCallback<PointerUpEvent>(e => { _held = false; Sheet.ReleasePointer(e.pointerId); });
        }
        protected override void OnHot(bool on) { _b.Hot = on; _tag.Lit = on; if (!on && _open && !Sheet.Contains(focusController?.focusedElement as VisualElement)) Shut(); }
        protected override bool Steer(NavigationMoveEvent.Direction d) { if (!_open) return false; if (d == NavigationMoveEvent.Direction.Up) { Read(1); return true; } if (d == NavigationMoveEvent.Direction.Down) { Read(-1); return true; } Shut(); return false; }
        void Unroll() { if (_log.Count == 0) return; _open = true; _back = 0; _b.Open(); Fill(); Ui.Show(Sheet, true); Sheet.Unroll(); AudioDirector.PlayUi("ui_page"); }
        public void Shut() { if (!_open) return; _open = false; Sheet.Open = 0; _b.Set(BottleNote.State.Sealed); _b.Nudge(2); AudioDirector.PlayUi("ui_page", 0.6f); }
        void Read(int d) { int b = Mathf.Clamp(_back + d, 0, Mathf.Max(0, _log.Count - _fit)); if (b == _back) return; _back = b; Fill(); AudioDirector.PlayUi("ui_tick"); }
        int _fit = 1;
        /// <summary>Newest at the foot, as many as fit; the name only where the speaker changes.</summary>
        void Fill()
        {
            Pour(false); if (_y0 > 0) Pour(true);
        }
        float _y0;
        void Pour(bool up)
        {
            Sheet.Page.Clear(); float wide = _pw - 128, y = _ph - 64 * 1.6f - 10; if (up) y -= _y0; _y0 = 0; int end = _log.Count - 1 - _back; _fit = 0;
            for (int i = end; i >= 0; i--)
            {
                var l = _log[i]; bool named = i == 0 || _log[i - 1].Speaker != l.Speaker; var t = new SeaWord(l.Text, 34, null, SeaFace.Plain) { Wrap = wide }.Printed(); var n = named || !up && y < 190 ? new SeaWord(CharacterCatalog.Get(l.Speaker).Name, 40).Printed(l.Speaker == "stroud" || l.Speaker == "dispatch" || l.Speaker == "lyle" ? SeaPaint.Cobalt : SeaPaint.Stamp) : null;
                y -= t.TextHeight + (n != null ? n.TextHeight + 16 : 6); if (y < -6) break; if (n != null) { n.At(0, y); Sheet.Page.Add(n); } t.At(0, y + (n != null ? n.TextHeight : 0)); Sheet.Page.Add(t); _fit++;
            }
            if (_fit == _log.Count && !up) _y0 = y; _fit = Mathf.Max(1, _fit);
        }
        public void Run(float dt, SeaTide sea)
        {
            float line = sea.LineAt(X); _y = Mathf.Abs(_y - line) > 400 ? line : Sea.Ease(_y, line, 0.35f, dt); float left = X - 105, top = Mathf.Min(_y, _h - 120) - 106; style.left = left; style.top = top; _b.Lie = -14 + Mathf.Clamp(sea.SlopeAt(X) * 50, -12, 12); if (!_open && Sheet.style.display == DisplayStyle.Flex && (_roll += dt) > 0.7f) { _roll = 0; Ui.Show(Sheet, false); } if (_open) _roll = 0;
        }
    }
}
