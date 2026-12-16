using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Every part of the interface kit on a few pages, to judge and to copy from. Open with -ui lab (or ?ui=lab on the web), -labpage N picks a page,
    /// left and right turn them. The grounds are the worst cases the words have to survive: bright salt on the left, dark water on the right.
    /// </summary>
    public class SeaLab : UiScreen
    {
        int _page; float _t, _wait; readonly List<System.Action<float>> _live = new List<System.Action<float>>(); SeaTide _tide;
        public SeaLab() { int.TryParse(UiArgs.Get("labpage") ?? "0", out _page); }
        protected override void Build()
        {
            _live.Clear(); _t = 0; _tide = null; switch (_page) { case 0: Words(); break; case 1: Glass(); break; case 2: Shore(); break; case 3: Gear(); break; default: Tide(); break; }
        }
        public override bool Back() { Host.Pop(); return true; }
        public override void Tick(float dt) { _t += dt; _wait -= dt; foreach (var a in _live) a(dt); var kb = UnityEngine.InputSystem.Keyboard.current; if (kb == null || _page == 3) return; if (kb.rightArrowKey.wasPressedThisFrame) Turn(1); else if (kb.leftArrowKey.wasPressedThisFrame) Turn(-1); }
        void Turn(int d) { _page = (_page + d + 5) % 5; Root.Clear(); Build(); }
        T Put<T>(T e, float x, float y) where T : VisualElement { e.style.position = Position.Absolute; e.style.left = x; e.style.top = y; Root.Add(e); return e; }
        void Ground(Color a, Color b) { float w = Host.Size.x, h = Host.Size.y; var l = new VisualElement { pickingMode = PickingMode.Ignore }; l.style.width = w / 2; l.style.height = h; l.style.backgroundColor = a; Put(l, 0, 0); var r = new VisualElement { pickingMode = PickingMode.Ignore }; r.style.width = w / 2 + 2; r.style.height = h; r.style.backgroundColor = b; Put(r, w / 2, 0); }
        static readonly Color Salt = new Color32(222, 212, 190, 255), Deep = new Color32(16, 28, 34, 255), Sand = new Color32(150, 128, 100, 255);

        void Words()
        {
            Ground(Salt, Deep); float half = Host.Size.x / 2;
            for (int s = 0; s < 2; s++)
            {
                float x = 60 + s * half; Put(new SeaWord("Break the toll stations", 50), x, 40); Put(new SeaWord("2 of 3", 42, SeaPaint.Amber), x, 100); Put(new SeaWord("180 m", 46), x + 190, 98); Put(new SeaWord("Jory", 56, SeaPaint.Coral), x + 380, 92); var lit = new SeaWord("Continue", 88); lit.Lit = true; Put(lit, x, 170); var wet = new SeaWord("Tidewatch", 84, SeaPaint.Glow); wet.Brush.Tide = 2; Put(wet, x + 380, 172);
                Put(new SeaWord("Small plain line, 30 units: hold the pump house until the tide turns.", 30, null, SeaFace.Plain), x, 290); Put(new SeaWord("Form 24 units 0123456789", 24, SeaPaint.Dim, SeaFace.Form), x, 340); var p = new SeaWord("I can see the first one from here. It has a little roof. Who builds a toll station with a little roof?", 40, null, SeaFace.Plain) { Wrap = half - 160 }; Put(p, x, 400); var c = new SeaWord("Centred words\nthat wrap", 64, SeaPaint.Amber) { Wrap = half - 160, Align = 0.5f }; Put(c, x, 520); Put(new SeaWord("SALT 0123", 230), x, 660); Put(new SeaWord("QUICK BROWN FOX jumps over 17 lazy dogs & more?!", 36), x, 940);
            }
        }
        void Glass()
        {
            Ground(Salt, Sand); float[] full = { 1, 0.72f, 0.42f, 0.18f }; string[] rigs = { "bulwark", "kestrel", "lamprey", "petrel" }; for (int i = 0; i < 4; i++) { var p = new Porthole { Rig = Art(rigs[i]), Charge = i == 1 ? 0.45f : 1 }; Put(p, 70 + i * 330, 60); float f = full[i]; float w = 1 + i * 0.4f; _live.Add(dt => { if (_t > w) p.Full = f; }); }
            var crew = new CrewFloats(); Put(crew, 1420, 70); crew.Set(0, Art("sandpiper"), 1); crew.Set(1, Art("anvil"), 1); crew.Set(2, Art("lamprey"), 1); crew.Moor = new Vector2(-60, 40); _live.Add(dt => { if (_t > 1) { crew.Set(0, Art("sandpiper"), 0.9f); crew.Set(1, Art("anvil"), 0.55f); crew.Set(2, Art("lamprey"), 0.25f, _t > 9); } });
            var chain = new ChainBar { Sounds = false }; Put(chain, 60, 380); chain.Announce("Foreclosure", "Captain Stroud's landship", 30); _live.Add(dt => chain.Full = Mathf.Clamp01(1.02f - _t * 0.09f));
            var bell = new SeaBell(190); Put(bell, 1180, 400); var dull = new SeaBell(190, false); Put(dull, 1400, 400); _live.Add(dt => { if (_wait <= 0) { _wait = 4; bell.Ring(1, 0); } });
            var gull = new Gull { Label = "180 m", Target = new Vector2(1250, 760), Face = -20 }; Root.Add(gull); var g2 = new Gull { Label = "40 m", Target = new Vector2(1600, 820), Circle = 90 }; Root.Add(g2); var b = new Buoy { Afloat = false, X = 1780, Y = 560 }; Root.Add(b);
            var tape = new SignalTape(); Put(tape, 60, 800); tape.Say("Jory", "I can see the first one from here. It has a little roof. Who builds a toll station with a little roof?");
        }
        static UnitArt Art(string id) => UnitArt.Get(UnitCatalog.Get(id));
        void Shore()
        {
            Ground(Deep, Sand); var s = new SeaSheet(SeaSheetKind.Paper, 560, 720, -2).Unroll(); Put(s, 50, 60); s.Add(new SeaWord("Salt and Rust", 66).Printed()); s.Add(new SeaWord("The Flats, hull 114, 05:40", 30, null, SeaFace.Form).Printed(SeaPaint.Stamp)); s.Add(new SeaWord("Strip a wreck for water condensers before the Authority calls it theirs.", 38, null, SeaFace.Plain) { Wrap = 440 }.Printed());
            var f = new SeaSheet(SeaSheetKind.Form, 500, 640, 1.5f); Put(f, 660, 90); var title = new SeaWord("Notice of forfeiture", 40, null, SeaFace.Form) { Wrap = 300 }.Printed(SeaPaint.Cobalt); f.Add(title); var scrap = new SeaSheet(SeaSheetKind.Scrap, 360, 210, -4); Put(scrap, 60, 820); scrap.Add(new SeaWord("Tide 06:12", 50).Printed(SeaPaint.Stamp));
            string[] n = { "Thicker plate", "Long barrel", "Wide tracks" }; for (int i = 0; i < 3; i++) { var t = new LuggageTag(n[i], i == 1 ? "350 salvage" : "Fitted", 320, i, 46, 10 + i * 6); Put(t, 1230, 120 + i * 170); if (i == 1) t.Hot = true; if (i == 2) { float at = 6; _live.Add(dt => { if (_t > at) { at = 1e9f; t.Pull(); } }); } }
            for (int i = 0; i < 3; i++) { var b = new BottleNote(250, (BottleNote.State)i, i); Put(b, 480 + i * 290, 840); if (i == 0) { b.Hot = true; float at = 4; _live.Add(dt => { if (_t > at) { at = 1e9f; b.Open(); } }); } } Put(new SeaLantern(130), 1650, 90); Put(new SeaLantern(130, false), 1650, 420); Root.Add(new RopeLine(new Vector2(1180, 700), new Vector2(1860, 660), 16, 1.06f, true) { StartEnd = true, FinishEnd = true });
        }
        void Gear()
        {
            Ground(Deep, Sand); var col = new VisualElement(); Put(col, 110, 90); col.Add(FirstFocus = new SoundingLine("Everything", 0.9f, 0, 1, 0.05f, v => Mathf.RoundToInt(v * 100) + "%", v => { })); col.Add(new SoundingLine("Music", 0.4f, 0, 1, 0.1f, v => Mathf.RoundToInt(v * 100) + "%", v => { })); col.Add(new SoundingLine("Interface size", 1, 0.8f, 1.4f, 0.1f, v => Mathf.RoundToInt(v * 100) + "%", v => { })); col.Add(new CleatSwitch("Radio subtitles", true, v => { })); col.Add(new CleatSwitch("Fewer flashes", false, v => { }));
            foreach (var c in col.Children()) c.style.marginBottom = 26;
        }
        void Tide()
        {
            _tide = new SeaTide { Behind = Resources.Load<Texture2D>("UI/Sea/title_old"), PictureAbove = true, Dusk = 0.6f }; _tide.Jump(0.2f); Root.Add(_tide); var m = new SeaMenu(_tide); Put(m, 120, 200); foreach (var w in new[] { "Back to it", "Last checkpoint", "Start over", "Settings", "Leave" }) m.Add(w, () => _tide.Splash(40)); Root.Add(m.Buoy); FirstFocus = m.First;
        }
        protected override void Closed() => _live.Clear();
    }

    /// <summary>
    /// A small live version of the in-game interface made only from kit parts: flags on a halyard, porthole, crew floats, gull, radio, boss chain and
    /// checkpoint bell, all fed by the running mission. Open with -mission ID -ui sea. The real HUD replaces it; it is here to copy from.
    /// </summary>
    public class SeaScene : UiScreen
    {
        Halyard _flags; Porthole _hull; CrewFloats _crew; Gull _gull; SignalTape _tape; Porthole _radio; ChainBar _chain; SeaBell _bell; Unit _boss; string _bossName; float _talk, _bellUp; readonly List<Unit> _mates = new List<Unit>(); Unit _me; float _mark; int _metres = -1; float _radioIn, _chainIn, _bellIn;
        static UnitArt Art(Unit u) => UnitArt.Get(u.Def);
        protected override void Build()
        {
            Root.pickingMode = PickingMode.Ignore; float w = Host.Size.x, h = Host.Size.y; _me = null; _boss = null; _bossName = null; _talk = _radioIn = _chainIn = _bellIn = 0; _mates.Clear(); Root.Add(new Shade());
            Root.Add(_flags = new Halyard(Mathf.Min(900, w * 0.48f))); _crew = new CrewFloats(); _crew.style.position = Position.Absolute; _crew.style.left = 350; _crew.style.bottom = 28; Root.Add(_crew); _crew.Moor = new Vector2(-70, 46);
            _hull = new Porthole(); _hull.style.position = Position.Absolute; _hull.style.left = 46; _hull.style.bottom = 46; Root.Add(_hull); Root.Add(_gull = new Gull { Away = true });
            _tape = new SignalTape(1080) { Tuck = 90 }; _tape.style.position = Position.Absolute; _tape.style.right = 320; _tape.style.bottom = 188; Root.Add(_tape); _radio = new Porthole(190) { Charge = -1 }; _radio.style.position = Position.Absolute; _radio.style.right = 40; _radio.style.bottom = 60; Root.Add(_radio);
            _chain = new ChainBar(); _chain.style.position = Position.Absolute; _chain.style.left = (w - _chain.style.width.value.value) * 0.5f; _chain.style.top = 10; Root.Insert(1, _chain); _bell = new SeaBell(150); _bell.style.position = Position.Absolute; _bell.style.left = w * 0.5f - 75; _bell.style.top = 24; Root.Add(_bell);
            GameEvents.ObjectiveChanged += OnGoal; GameEvents.DialogueStarted += OnSay; GameEvents.DialogueEnded += OnHush; GameEvents.BossChanged += OnBoss; GameEvents.CheckpointReached += OnBell; var d = MissionDirector.I; if (d != null) foreach (var o in d.Objectives) OnGoal(o);
        }
        protected override void Closed() { GameEvents.ObjectiveChanged -= OnGoal; GameEvents.DialogueStarted -= OnSay; GameEvents.DialogueEnded -= OnHush; GameEvents.BossChanged -= OnBoss; GameEvents.CheckpointReached -= OnBell; }
        /// <summary>Pools of shade behind the two clusters, so bright objects sit on any ground.</summary>
        sealed class Shade : SeaThing { public Shade() { style.position = Position.Absolute; style.left = style.right = style.top = style.bottom = 0; } protected override void Paint(SeaPen pen) { float h = contentRect.height; var c = new Color(0.03f, 0.03f, 0.035f); pen.Pool(215, h - 130, 420, 310, c, 0.62f, 0, 0.9f); pen.Pool(560, h - 60, 420, 170, c, 0.50f, 0, 0.9f); } }
        void OnGoal(Objective o) { if (o.State == ObjectiveState.Active) { string t = o.Target > 0 ? Mathf.Min(o.Count, o.Target) + " of " + o.Target : null; if (_flags.Find(o.Id) == null) _flags.Hoist(o.Id, SeaFlags.For(o), o.Text, t, o.Optional, _flags.Count * 2.6f); else _flags.Say(o.Id, o.Text, t); } else _flags.Lower(o.Id, o.State == ObjectiveState.Failed); }
        void OnSay(DialogueLine l) { var c = CharacterCatalog.Get(l.Speaker); _tape.Say(c.Name, l.Text, 40, l.Speaker == "stroud" || l.Speaker == "dispatch"); _radio.Portrait = Ui.Portrait(l.Speaker, _radio.Glass * 2.2f); _talk = l.Seconds; }
        void OnHush() => _talk = Mathf.Min(_talk, 0.4f);
        void OnBoss(string unit, string title) { _bossName = unit; _boss = null; if (unit != null) _chain.Announce(title ?? unit, "", 5); }
        void OnBell(string id) { _bellUp = 2.6f; _bell.Ring(1, 0); }
        public override void Tick(float dt)
        {
            var sq = SquadController.I; var cam = CameraRig.I; if (sq == null || cam == null) return; var u = sq.Active; var kb = UnityEngine.InputSystem.Keyboard.current; _flags.ShowNames = kb != null && kb.tabKey.isPressed;
            if (u != null) { if (u != _me) { _me = u; _hull.Rig = Art(u); _hull.Full = u.Hp01; Crew(sq); } _hull.Full = u.Hp01; _hull.Charge = u.AbilityReady01; } for (int i = 0; i < _mates.Count && i < 3; i++) { var m = _mates[i]; bool dead = m == null || !m.Alive; _crew.Set(i, Art(m), dead ? 0 : m.Hp01, dead); } if (sq.Rigs.Count > _mates.Count + 1) Crew(sq);
            _talk -= dt; bool on = _talk > 0; if (!on && _tape.Open) _tape.Roll(); _radio.Talk = on && !_tape.Done ? 1 : 0; Ui.Move(_radio, 0, 520 * (1 - (_radioIn = Sea.Ease(_radioIn, on ? 1 : 0, 0.10f, dt))));
            if (_bossName != null && (_boss == null || !_boss.Alive)) { _boss = null; foreach (var x in Unit.All) if (x.Label == _bossName) _boss = x; } Ui.Move(_chain, 0, -350 * (1 - (_chainIn = Sea.Ease(_chainIn, _bossName != null ? 1 : 0, 0.07f, dt)))); if (_bossName != null) _chain.Full = _boss != null ? _boss.Hp01 : 0; _bellUp -= dt; Ui.Move(_bell, 0, -290 * (1 - (_bellIn = Sea.Ease(_bellIn, _bellUp > 0 ? 1 : 0, 0.10f, dt))));
            _mark -= dt; if (_mark <= 0 && u != null) { _mark = 0.2f; _has = false; float best = 1e9f; var d = MissionDirector.I; if (d != null) foreach (var o in d.Objectives) { if (o.State != ObjectiveState.Active || o.Markers == null) continue; foreach (var p in o.Markers()) { float q = (p - u.Position).sqrMagnitude; if (q < best) { best = q; _goal = p; _has = true; } } } }
            _gull.Away = !_has || u == null; if (!_has || u == null) return; float dist = (_goal - u.Position).magnitude; int me = Mathf.RoundToInt(dist); if (me != _metres) { _metres = me; _gull.Label = dist > 9 ? Ui.Metres(me) : ""; }
            Vector3 s = cam.Cam.WorldToViewportPoint(new Vector3(_goal.x, _goal.y, 0)); Vector2 at = new Vector2(s.x * Host.Size.x, (1 - s.y) * Host.Size.y), mid = Host.Size * 0.5f, dir = at - mid; bool off = s.x < 0.1f || s.x > 0.9f || s.y < 0.16f || s.y > 0.84f; if (off) { float k = Mathf.Min((mid.x - 190) / Mathf.Max(1, Mathf.Abs(dir.x)), (mid.y - 170) / Mathf.Max(1, Mathf.Abs(dir.y))); at = mid + dir * k; at.y = Mathf.Max(at.y, 250); _gull.Circle = 0; _gull.Face = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg; } else { _gull.Circle = 84; _gull.Face = null; } _gull.Target = at;
        }
        bool _has; Vector2 _goal;
        void Crew(SquadController sq) { _mates.Clear(); foreach (var r in sq.Rigs) if (r != sq.Active && _mates.Count < 3) _mates.Add(r); for (int i = _mates.Count; i < 3; i++) _crew.Set(i, null, 1); }
    }

    /// <summary>
    /// The sea over the running game, the way a pause page uses it: a snapshot of the mission goes under water and the menu's words glow there.
    /// Open with -mission ID -ui flood. After nine seconds the water drops away again and leaves the pane wet.
    /// </summary>
    public class SeaFlood : UiScreen
    {
        SeaTide _tide; SeaMenu _menu; float _t; bool _down;
        protected override void Build()
        {
            _t = 0; _down = false; _tide = new SeaTide { Waves = 10, Pace = 0.05f, Dim = 0.25f, Dusk = 0.5f }; _tide.Jump(-0.05f); Root.Add(_tide); _tide.Snapshot();
            _menu = new SeaMenu(_tide); _menu.style.position = Position.Absolute; _menu.style.left = 116; _menu.style.top = Host.Size.y * 0.26f; Root.Add(_menu); Root.Add(_menu.Buoy);
            _menu.Add("Back to it", () => Host.Pop(), "The tide waits"); foreach (var w in new[] { "Last checkpoint", "Start over", "Settings", "Leave the job" }) _menu.Add(w, () => _tide.Splash(40)); FirstFocus = _menu.First;
        }
        public override bool Back() { Host.Pop(); return true; }
        public override void Tick(float dt) { _t += dt; if (_t < 9 || _down) return; _down = true; _menu.Release(); _menu.style.display = _menu.Buoy.style.display = DisplayStyle.None; _tide.Level = -0.05f; _tide.Pace = 0.05f; _tide.Dim = 0; _tide.Dusk = 0; }
    }
}
