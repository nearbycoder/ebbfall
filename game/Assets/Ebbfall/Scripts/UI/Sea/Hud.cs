using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Everything on the screen while playing. At rest three things: flags, porthole, crew floats. The rest arrives, says its piece and leaves, one voice at a time
    /// (HudFloor). Built once; the parts draw and move themselves, this class only tells them what has happened and where things are.
    /// </summary>
    public sealed partial class UiHud
    {
        public readonly VisualElement Root = Ui.Layer("hud");
        public bool Visible { get; private set; }
        /// <summary>Every radio line heard this mission, for the pause screen.</summary>
        public readonly List<DialogueLine> Log = new List<DialogueLine>(128);
        static SettingsData Settings => SaveSystem.Data.Settings;

        readonly VisualElement _stage = Ui.Layer(), _moor = Ui.Layer(), _top = Ui.Layer(); readonly HudFloor _floor = new HudFloor(); readonly HudEdge _edge = new HudEdge(); readonly HudGulls _gulls = new HudGulls(); readonly HudNear _near = new HudNear(); readonly HudHalyard _flags; readonly Porthole _hull = new Porthole { Counted = true }; readonly HudFloats _crew = new HudFloats();
        readonly HudBits _bits = new HudBits(); readonly HudTally _tally = new HudTally(); readonly HudRadio _radio = new HudRadio(); readonly HudBell _bell = new HudBell(); readonly HudSpeech _speech = new HudSpeech(); readonly HudCount _count = new HudCount(); readonly HudPeek _peek = new HudPeek(); readonly HudAim _aim = new HudAim(); readonly Moorings _shade; readonly HudTeach _teach = new HudTeach();
        Vector2 _size = new Vector2(1920, 1080), _hullAt; float _k = 1, _in, _age, _bellFor, _bossIn; bool _ended, _touch; int _afloat = -1; Unit _me; readonly UnitArt[] _arts = new UnitArt[HudFloats.Slots]; readonly Unit[] _who = new Unit[HudFloats.Slots]; readonly float[] _heads = new float[HudFloats.Slots];
        ChainBar _chain; HudJaw _jaw; VisualElement _boss; Unit _bossUnit; string _bossWanted; float _bossDead; float _bossFoot; PlayerAction? _told; string _toldWords;

        public UiHud()
        {
            _flags = new HudHalyard(_floor); _shade = new Moorings(_moor); _moor.style.position = Position.Absolute; _moor.style.transformOrigin = new TransformOrigin(0, 0); _moor.style.width = 760; _moor.style.height = 268; _crew.At(304, 93); _hull.At(0, 0); _moor.Add(_crew); _moor.Add(_hull);
            foreach (var e in new VisualElement[] { _edge, _gulls, _shade, _near, _top, _flags, _moor, _tally, _bits, _radio, _bell, _count, _speech, _peek, _aim }) _stage.Add(e); Ui.Show(Root, false); GameEvents.MissionStarted += OnStarted; GameEvents.MissionEnded += OnEnded; GameEvents.ObjectiveChanged += o => { if (_live) _flags.Raise(o); _teach.Forgive(); };
            GameEvents.DialogueStarted += OnLine; GameEvents.DialogueEnded += () => _radio.Hush(); GameEvents.Toast += OnToast; GameEvents.CheckpointReached += OnCheckpoint; GameEvents.AlarmChanged += OnAlarm; GameEvents.BossChanged += OnBoss; GameEvents.SalvageChanged += (_, n) => { if (Visible && n > 0) _bits.Gain(n); };
            GameEvents.SupportChargesChanged += n => _flags.Shells(n); GameEvents.SquadOrderChanged += o => { if (Visible && !_ended && _age > 1 && SquadController.I != null && SquadController.I.Rigs.Count > 1) _near.Order(o); }; GameEvents.HintChanged += (a, w) => { _told = a; _toldWords = w; _teach.Told(a, w); }; GameEvents.UnitDamaged += OnDamaged; GameEvents.UnitDestroyed += OnDestroyed; GameEvents.PropDamaged += (p, d, gone) => { if (Visible && SquadController.I != null && d.Source == SquadController.I.Active) _aim.Hit(gone); };
            GameEvents.WorldWords = (text, at, c) => { if (!Visible || c.a <= 0 || string.IsNullOrEmpty(text)) return false; _near.Words(text, at, c); return true; };
            PlayerInput.DeviceChanged += _ => Layout(); MissionDirector.HoldLine = () => Visible && !_ended && _floor.Waits && (MissionDirector.I.LinesWaiting < 3 || HudTitle.Speaking); HudArt.Strokes();
        }

        public void SetVisible(bool on) { if (on == Visible) return; Visible = on; Ui.Show(Root, on); if (on) { Root.Add(_stage); Layout(); Tick(0); } else { _stage.RemoveFromHierarchy(); _floor.Clear(); _speech.Strike(); HudTitle.Strike(); } }
        public void OnResize(Vector2 s) { _size = s; Layout(); }

        // ---- where things are ----
        /// <summary>A small picture, from a large interface size or a touch screen: fewer birds, smaller words, a smaller radio.</summary>
        bool _snug; float _left; float Type(float size) => _snug ? Mathf.Round(size * 0.82f) : size;
        void Layout()
        {
            float W = _size.x, H = _size.y; _touch = PlayerInput.UsingTouch; Notch(H); _snug = H < 900; _k = _touch ? 0.8f : Mathf.Clamp(H / 1000, 0.82f, 1); HudView.Size = _size; int afloat = Mathf.Max(1, _crew.Afloat); float deep = 268 * _k, wide = (304 + afloat * 146) * _k; _moor.style.scale = new Scale(new Vector3(_k, _k, 1));
            _hullAt = _touch ? new Vector2((W - wide) * 0.5f, 24) : new Vector2(46 + _notch.x, H - deep - 40 - _notch.w * 0.6f); _moor.style.left = _hullAt.x; _moor.style.top = _hullAt.y; _flags.Inset = _notch.x; _flags.Span(_touch ? Mathf.Min(560 + _notch.x, _hullAt.x - 40) : Mathf.Min(900, W * 0.48f) + _notch.x); _flags.ShowShells = !_touch; _crew.Tap = _touch; _left = _hullAt.x + wide + 26;
            for (int i = 0; i < HudView.Keep.Length; i++) HudView.Keep[i] = default; HudView.Keep[HudView.Corner] = _touch ? new Rect(_hullAt.x - 10, 0, wide + 20, deep + 44) : new Rect(0, _hullAt.y - 20, _hullAt.x + wide + 14, H); Thumbs(W, H);
            // The radio gets what is left of the foot of the screen. Where that is too short for words the crew's floats are drawn together while somebody speaks.
            float pane = _snug || _touch ? 0.8f : 1, right = W - 44 - _notch.z, left = _left; _bunch = false; if (_touch) { left = HudView.Keep[HudView.LeftThumb].xMax + 14; right = HudView.Keep[HudView.RightThumb].xMin - 14; pane = 0.7f; } else if (afloat > 1 && HudRadio.Paper(left, right, pane) < 640) { _bunch = true; left -= (afloat * 146 - (afloat * HudFloats.Close + 42)) * _k; }
            _radio.Layout(new Vector2(W, H - _notch.w * 0.6f), left, right, pane, _snug ? 40 : 46); _peek.Layout(_size); _peek.Left = _touch ? 40 : _left; _bits.To = _hullAt + Vector2.one * 134 * _k; _bits.Girth = 100 * _k; _bell.Size = _size; _bossFoot = _touch ? deep + 34 : 8; if (_boss != null) Hang();
            _gulls.Limit = _snug || _touch ? 1 : H < 1200 ? 2 : 3; _gulls.Head = _touch ? 60 : _snug ? 130 : 190; _gulls.Foot = _snug || _touch ? 90 : 150; _shade.Touch = _touch; _shade.K = _k; _shade.Place(_hullAt, _size); _tally.Spot = _touch ? new Vector2(_hullAt.x + 262 * _k, deep + 4) : new Vector2(_hullAt.x + 238 * _k, _hullAt.y - 30);
        }
        bool _bunch;
        /// <summary>The thumb sticks and buttons of a touch screen, in interface units.</summary>
        void Thumbs(float W, float H)
        {
            if (!_touch) return; float r = TouchInput.Ring * H / Mathf.Max(1, TouchInput.View.y), stick = r * TouchControls.Stick, wide = r * TouchControls.FanWide, tall = r * TouchControls.FanTall, menu = r * TouchControls.MenuSize, foot = _notch.w; bool swap = Settings.SwapSticks; float lw = _notch.x + (swap ? wide : stick), rw = _notch.z + (swap ? stick : wide), lh = foot + (swap ? tall : stick), rh = foot + (swap ? stick : tall);
            HudView.Keep[HudView.LeftThumb] = new Rect(0, H - lh, lw, lh); HudView.Keep[HudView.RightThumb] = new Rect(W - rw, H - rh, rw, rh); HudView.Keep[HudView.Menu] = new Rect(W - _notch.z - menu, 0, _notch.z + menu, _notch.y + menu); _ring = TouchInput.Ring;
        }
        float _ring; Vector4 _notch, _inset;
        /// <summary>What a notch, a rounded corner or a home bar takes from each side of the screen, in interface units: left, top, right, bottom. A phone has them with a controller in hand too.</summary>
        void Notch(float H) { _inset = TouchInput.Inset; _notch = _inset * (H / Mathf.Max(1, TouchInput.View.y)); }
        /// <summary>The words across the screen: beside or under the bell, under a chain, right of whatever hangs on the rope, or between the thumbs.</summary>
        void Say(string main, string sub, Color colour, float size)
        {
            float W = _size.x, H = _size.y, y = 64, from = _flags.Used + 50, to = W - 40; size = Type(size);
            if (_touch) { if (_radio.On) { y = 268 * _k + 64; from = 40; } else { y = H - (sub != null ? 190 : 150); from = HudView.Keep[HudView.LeftThumb].xMax + 14; to = HudView.Keep[HudView.RightThumb].xMin - 14; } }
            else if (_boss != null && !_bossFar) { y = _bossFoot + 150; from = 60; to = W - 60; }
            else if (_bell.Up > 0.1f || _bellFor > 0) { if (_snug) { y = 56; from = _bell.X + 100; } else { y = 196; float half = Mathf.Min(_bell.X, W - _bell.X) - 60; from = _bell.X - half; to = _bell.X + half; } }
            _speech.Say(main, sub, colour, y, size, from, to);
        }
        /// <summary>The bell hangs in the middle unless something on the rope is already there.</summary>
        void HangBell() { if (_bell.Up > 0.02f) return; if (_touch) { float a = HudView.Keep[HudView.Corner].xMax, b = HudView.Keep[HudView.Menu].xMin; _bell.X = (a + b) * 0.5f; } else { _bell.X = Mathf.Max(_size.x * 0.5f, _flags.Used + 110); if (_boss != null && !_bossFar) { float end = _bossAt + _bossWide + 84; if (end < _size.x - 90) _bell.X = end; } } }
        /// <summary>What has moved since the last frame, for everyone who looks for a free place.</summary>
        void Keep()
        {
            HangBell(); var k = HudView.Keep; k[HudView.Bell] = _bell.Up > 0.1f ? new Rect(_bell.X - 80, 0, 160, 190) : default; k[HudView.Flags] = new Rect(0, 0, Mathf.Max(_flags.Used + 10, _flags.Rests.xMax), Mathf.Max(_flags.Foot, _flags.Rests.yMax)); k[HudView.Names] = _flags.Reads; k[HudView.Radio] = _radio.Up > 0.25f ? _radio.Area : default; var say = _speech.Area; k[HudView.Words] = say.width > 0 ? new Rect(say.x - 20, say.y - 10, say.width + 40, say.height + 20) : default; k[HudView.Boss] = _boss != null && _bossIn > 0.5f ? new Rect(_bossAt, 0, _bossWide, _bossFoot + 140) : default; _crew.Bunch = _bunch && _radio.Up > 0.02f;
            _count.Spot = _touch ? new Vector2(_size.x * 0.5f, _radio.Up > 0.1f ? 268 * _k + 110 : _size.y - 120) : new Vector2(Mathf.Max(_size.x * 0.5f, _flags.Used + 130), _boss != null && !_bossFar ? _bossFoot + 230 : _snug ? 110 : 150);
        }

        // ---- a mission begins ----
        bool _live; float _since;
        void OnStarted(MissionDef m)
        {
            Log.Clear(); _floor.Clear(); _ended = false; _in = 0; _age = 0; _me = null; _bellFor = 0; _afloat = -1; _told = null; _flags.Strike(); _crew.Strike(); _gulls.Strike(); _near.Strike(); _bits.Strike(); _radio.Strike(); _bell.Strike(); _speech.Strike(); _peek.Strike(); _aim.Strike(); _teach.Strike(); _count.Set(-1); _edge.Low = 0; NoBoss(); for (int i = 0; i < _arts.Length; i++) { _arts[i] = null; _who[i] = null; }
            _live = true; _titled = false; var d = MissionDirector.I; var sq = SquadController.I; if (d == null) return; foreach (var o in d.Objectives) _flags.Raise(o); if (sq != null) _flags.Shells(sq.DeckGunCharges); _hull.Full = 1; Layout(); _run = d; if (_early.unit != null) { var e = _early; _early = default; OnBoss(e.unit, e.title); _bossFar = _boss != null; _floor.Drop("boss"); _flags.Short = false; }
        }
        MissionDirector _run; (string unit, string title) _early; bool _bossFar; string _bossTitle;
        bool _titled;
        /// <summary>The name of the job goes on the ground once, at the first start and not on a retry, and nothing else speaks until the wave has taken it.</summary>
        void Title()
        {
            _titled = true; var d = MissionDirector.I; if (d == null || d.Stage > 0) return; var m = d.Def; string place = m.IsSkirmish ? m.Location : string.IsNullOrEmpty(m.Time) ? m.Location : m.Location + ", " + m.Time.ToLowerInvariant(); HudTitle.Show(m.Title, place); _floor.Ask(HudVoice.Title, "title", HudTitle.Lasts, null, null, 1);
        }
        void OnEnded(MissionResult r)
        {
            if (!Visible) return; _ended = true; _floor.Clear(); _radio.Hush(); _count.Set(-1); HudTitle.Strike(); float y = _size.y * (r.Won ? 0.22f : 0.20f), big = Mathf.Min(170, _size.x * 0.095f), to = _size.x - 60; if (r.Won) { HangBell(); _bell.Ring(); _bellFor = 9; _speech.Say("Job done", r.Mission.Title, SeaPaint.Amber, y, big, 60, to); } else { _edge.Drown = true; _edge.Low = 0.9f; _speech.Say(r.Mission.IsSkirmish ? "Watch over" : "Rigs forfeit", r.Reason, SeaPaint.Coral, y, big, 60, to); }
        }

        // ---- things that speak ----
        void OnLine(DialogueLine l) { if (Log.Count > 240) Log.RemoveAt(0); Log.Add(l); if (_ended || !Visible) return; _radio.Say(l, Settings.Subtitles); if (_floor.Now == HudVoice.Notice) _floor.Drop(_floor); if (_touch && _speech.On && _radio.On) _speech.Shift(268 * _k + 64, 40, _size.x - 40); }      // between the thumbs there is room for one of them
        void OnToast(string text, ToastKind kind)
        {
            if (!Visible || _ended || string.IsNullOrEmpty(text)) return; var c = kind == ToastKind.Bad ? SeaPaint.Coral : kind == ToastKind.Info ? SeaPaint.Cream : SeaPaint.Amber; bool bad = kind == ToastKind.Bad;
            _floor.Ask(bad ? HudVoice.Alert : HudVoice.Notice, text, 1.5f + text.Length * 0.045f, () => { Say(text, null, c, 66); if (bad) AudioDirector.PlayUi("ui_deny", 0.5f); }, _speech.Hush, bad ? 7 : 12);
        }
        void OnCheckpoint(string label)
        {
            if (!Visible || _ended) return; HangBell(); _bell.Ring(); _bellFor = 7; _floor.Ask(HudVoice.Bell, "bell", 2.6f, () => { _bellFor = 3; Say(string.IsNullOrEmpty(label) ? "Checkpoint" : label, "Progress saved", SeaPaint.Amber, 76); }, () => { _speech.Hush(); _bellFor = Mathf.Min(_bellFor, 0.2f); }, 7);
        }
        void OnAlarm(bool on) { _flags.Alarm = on; if (on && Visible && !_ended) _floor.Ask(HudVoice.Alert, "alarm", 2.2f, () => Say("Alarm raised", null, SeaPaint.Coral, 84), _speech.Hush, 3); else _floor.Drop("alarm"); }

        // ---- something big ----
        void NoBoss() { _boss?.RemoveFromHierarchy(); _boss = null; _chain = null; _jaw = null; _bossUnit = null; _bossWanted = null; _bossIn = 0; _bossDead = 0; _bossFar = false; _flags.Short = false; }
        void OnBoss(string unit, string title)
        {
            if (_run != MissionDirector.I) { _early = (unit, title); return; }      // said while the mission is still being laid out
            if (string.IsNullOrEmpty(unit)) { _bossWanted = null; return; } bool same = _boss != null && _bossWanted == unit && _bossDead <= 0; if (title == unit) title = null;
            if (!same)
            {
                NoBoss(); _bossWanted = unit; FindBoss(); float full = _bossUnit != null ? _bossUnit.Hp01 : 1, room = Mathf.Min(_size.x - 860, 1060); if (room < 560) room = Mathf.Min(_size.x - 300, 620);
                if (unit.Contains("Marrow")) { _jaw = new HudJaw(Mathf.Clamp(Mathf.FloorToInt(room / 92), 6, 11)); _jaw.Full = full; _boss = _jaw; } else { _chain = new ChainBar(Mathf.Clamp(Mathf.FloorToInt((room - 100) / 62), 8, 15)); _chain.Full = full; _boss = _chain; } _top.Add(_boss); Hang(); 
            }
            _bossTitle = title; Announce();
        }
        void Announce() { _bossFar = false; _flags.Short = !_touch; string unit = _bossWanted, title = _bossTitle; _floor.Ask(HudVoice.Boss, "boss", 3.4f, () => Say(unit, title, SeaPaint.Cream, 96), _speech.Hush, 12); }
        void Hang() { float k = _touch ? 0.72f : 1; _bossWide = (_boss is HudJaw j ? j.W : _boss.style.width.value.value) * k; _boss.style.position = Position.Absolute; _boss.style.transformOrigin = new TransformOrigin(0, 0); _boss.style.scale = new Scale(new Vector3(k, k, 1)); _bossAt = _touch ? (_size.x - _bossWide) * 0.5f : Mathf.Max((_size.x - _bossWide) * 0.5f, Mathf.Min(_flags.Right + 24, _size.x - _bossWide - 24)); _boss.style.left = _bossAt; _boss.style.top = _bossFoot; } float _bossAt, _bossWide;
        void FindBoss() { var all = Unit.All; for (int i = 0; i < all.Count; i++) if (all[i].Label == _bossWanted || all[i].Def.Name == _bossWanted) { _bossUnit = all[i]; return; } }
        void Big(float dt)
        {
            if (_boss == null) return; bool on = _bossWanted != null && !_ended; if (on && _bossUnit is null) FindBoss(); if (_bossFar) { var me = SquadController.I.Active; if (on && me != null && _bossUnit != null && (_bossUnit.Hp01 < 0.995f || (me.Position - _bossUnit.Position).sqrMagnitude < 23 * 23)) Announce(); else on = false; } bool dead = !(_bossUnit is null) && (_bossUnit == null || !_bossUnit.Alive); if (dead) { _bossDead += dt; if (_bossDead > 2.6f) on = false; } float full = _bossUnit is null ? 1 : dead ? 0 : _bossUnit.Hp01; if (_chain != null) _chain.Full = full; else _jaw.Full = full;
            if (!_touch && Mathf.Abs(_flags.Right + 24 - _bossAt) > 3 && (_flags.Right + 24 > _bossAt || _bossIn < 0.5f)) Hang(); float want = on && _in > 0.3f ? 1 : 0; _bossIn = Sea.Ease(_bossIn, want, 0.07f, dt); Ui.Move(_boss, 0, -380 * (1 - _bossIn)); if (!on && _bossIn < 0.01f && (!_bossFar || dead)) NoBoss();
        }

        // ---- blows ----
        void OnDamaged(Unit u, DamageInfo d)
        {
            if (!Visible || SquadController.I == null) return; var me = SquadController.I.Active; if (me == null) return;
            if (u == me) { var from = d.Direction.sqrMagnitude > 0.01f ? -d.Direction : d.Source != null ? d.Source.Position - u.Position : Vector2.zero; float f = Mathf.Clamp01(d.Amount / Mathf.Max(20, me.MaxHp * 0.14f)); if (from != Vector2.zero && d.Kind != DamageKind.Water) _near.Hit(Proj.Heading(from), f); if (f > 0.6f) _edge.Jar(f * 0.7f); }
            else if (d.Source == me && Unit.Hostile(u.Team, me.Team)) _aim.Hit(false);
            if (Settings.DamageNumbers && d.Amount >= 0.5f && (u == me || d.Source != null && d.Source.Team == Team.Halyard)) _near.Number(u, d.Amount, u == me);
        }
        void OnDestroyed(Unit u, DamageInfo d) { if (!Visible || SquadController.I == null) return; _near.Forget(u); if (d.Source != null && d.Source == SquadController.I.Active && u.Team == Team.Authority) _aim.Hit(true); }

        // ---- every frame ----
        /// <summary>Called after the camera moved. dt is game time, so nothing advances while paused.</summary>
        public void Tick(float dt)
        {
            var sq = SquadController.I; var rig = CameraRig.I; var d = MissionDirector.I; if (sq == null || rig == null || World.I == null || d == null) return; if (_touch != PlayerInput.UsingTouch || TouchInput.Inset != _inset || _touch && TouchInput.Ring != _ring) Layout(); _age += dt; if (!_titled && _age > 0.1f && !UiRoot.I.Washing) Title();
            var me = sq.Active; HudView.Cam = rig.Cam; HudView.Size = _size; if (me != null) { HudView.Rig = HudView.At(me.Position, me.Height); HudView.Girth = me.Def.Radius * HudView.Scale; }
            bool on = sq.InputEnabled && !_ended && !HudTitle.Speaking && _age > 0.2f; float real = Mathf.Min(Time.unscaledDeltaTime, 0.05f); if (Time.captureFramerate > 0) real = 1f / Time.captureFramerate; _in = Sea.Ease(_in, on ? 1 : 0, on ? 0.075f : 0.13f, real); bool peek = on && PlayerInput.Peek;
            float hide = (1 - _in) * (_touch ? -420 : 440); Ui.Move(_moor, 0, hide); _shade.Show(_in, _peek.Up); Rigs(sq, me, dt); _flags.Away = !on; _flags.Peek = peek; _tally.Set(on && d.Def != null && d.Def.IsSkirmish && d.Wave > 0, d.Wave, d.Salvage); _crew.Peek = peek; _near.Away = !on; _near.Peek = peek; _peek.On = peek; _gulls.Away = !on || peek; _gulls.Gather(d.Objectives, me, dt); _gulls.Look(rig.Cam, _size, HudView.Rig); _radio.Duck = peek; Keep();
            _floor.Tick(dt, _radio.On || _near.Speaking || !on && !_ended && !HudTitle.Speaking); _near.Quiet = !_radio.On && !_floor.Busy; _radio.Yield = _touch && _floor.Busy; _radio.Tick(real); if (!_ended && _bellFor > 0) { _bellFor -= dt; if (_bellFor <= 0) _bell.Leave(); }
            Hints(sq, me, dt, on); Aim(sq, me, on && !peek, rig.Cam, dt); Big(real); Clocks(d); _flags.Counting = _count.On; _flags.Remind(dt, on && !_radio.On && !_floor.Busy && !_near.Hinting && Count(d) > 0); if (!_ended) { float low = me == null || !on ? 0 : Mathf.Clamp01((0.34f - me.Hp01) / 0.26f), wet = me != null && on ? me.Drown01 : 0; _edge.Drown = wet > low; _edge.Low = Mathf.Max(low, wet); }
        }
        void Rigs(SquadController sq, Unit me, float dt)
        {
            int n = Mathf.Min(sq.Roster.Count, HudFloats.Slots); for (int i = 0; i < n; i++) { var u = sq.InSlot(i); if (u != null && u != _who[i]) { _who[i] = u; _arts[i] = UnitArt.Get(u.Def); } if (_arts[i] == null) continue; _crew.Set(i, _arts[i], u != null ? u.Hp01 : 0, u == null, u != null && u == me, u != null ? u.Heading : 90, _who[i] is null ? "" : NameOf(i, u)); }
            int a = _crew.Afloat; if (a != _afloat) { _afloat = a; Layout(); } if (me == null) { _hull.Full = 0; return; }
            if (me != _me) { _me = me; _hull.Rig = UnitArt.Get(me.Def); _hull.Full = me.Hp01; _hull.Charge = me.AbilityReady01; } _hull.Heading = me.Heading; _hull.Full = Mathf.Min(me.Hp01, 1 - me.Drown01 * 0.98f); _hull.Charge = string.IsNullOrEmpty(me.Def.Ability) ? -1 : me.AbilityActive01 > 0 && !me.DugIn ? me.AbilityActive01 * 0.98f : me.AbilityReady01;
        }
        readonly string[] _names = new string[HudFloats.Slots];
        string NameOf(int i, Unit u) { if (u != null) _names[i] = u.Def.Name; return _names[i] ?? ""; }

        void Aim(SquadController sq, Unit me, bool on, Camera cam, float dt)
        {
            _aim.On = on && me != null; if (!_aim.On) return; Vector2 at = HudView.At(sq.AimPoint);
            // The mark sits on the raw pointer when there is one, so it never trails the camera by a frame.
            if (!PlayerInput.UsingStick && sq.ControlOverride == null && Mouse.current != null && Screen.width > 0) { var mp = Mouse.current.position.ReadValue(); at = new Vector2(mp.x / Screen.width * _size.x, (1 - mp.y / Screen.height) * _size.y); }
            float d = Vector2.Distance(me.Position, sq.AimPoint), min = me.Primary != null ? me.Primary.Def.MinRange : 0; _aim.Set(at, me, sq.AimTarget != null && Unit.Hostile(sq.AimTarget.Team, me.Team) || sq.AimProp != null && Perception.Reaches(me, sq.AimProp), me.HoldFire ? 0 : d > me.PrimaryRange + 0.5f ? 1 : d < min ? 2 : 0, me.Control.Primary, Mathf.Max(dt, 0.001f));
        }
        /// <summary>What the mission wants to teach comes first; when it has nothing to say, the things nobody has tried yet.</summary>
        void Hints(SquadController sq, Unit me, float dt, bool on)
        {
            var a = _told; string w = _toldWords; if (on && !_ended) _teach.Watch(sq, me, dt); if (!a.HasValue && on && !_ended) { _teach.Tick(sq, me, dt, !_radio.On && !_floor.Busy && !_count.On); a = _teach.Action; w = _teach.Words; } if (_ended) a = null; _near.Hint(a, w);
            int slot = a == PlayerAction.Slot1 ? 0 : a == PlayerAction.Slot2 ? 1 : a == PlayerAction.Slot3 ? 2 : a == PlayerAction.Slot4 ? 3 : -1; _crew.Point = slot >= 0 && sq.InSlot(slot) != null && sq.InSlot(slot) != me ? slot : -1; _flags.Point = a == PlayerAction.DeckGun;
        }
        static int Count(MissionDirector d) { int n = 0; for (int i = 0; i < d.Objectives.Count; i++) if (d.Objectives[i].State == ObjectiveState.Active) n++; return n; }
        /// <summary>The shortest clock of any job counts down in the middle for its last ten seconds.</summary>
        void Clocks(MissionDirector d) { float s = 999; if (!_ended) for (int i = 0; i < d.Objectives.Count; i++) { var o = d.Objectives[i]; if (o.State == ObjectiveState.Active && o.SecondsLeft > 0.02f && o.SecondsLeft < s) s = o.SecondsLeft; } _count.Set(s < 10.5f && !_floor.Busy ? Mathf.CeilToInt(s) : -1); }

        /// <summary>Soft shade on the ground under the porthole and floats, so bright things sit on any ground.</summary>
        sealed class Moorings : SeaThing
        {
            public new bool Touch; public float K = 1; Vector2 _p, _s; float _a; readonly VisualElement _of; public Moorings(VisualElement of) { _of = of; At(0, 0); }
            public void Place(Vector2 p, Vector2 s) { _p = p; _s = s; base.Touch(); } /// <param name="dim">How far the whole field is darkened behind the chart.</param>
            public void Show(float a, float dim) { if (Mathf.Abs(a - _a) < 0.002f && Mathf.Abs(dim - _dim) < 0.002f) return; _a = a; _dim = dim; base.Touch(); } float _dim;
            protected override void Paint(SeaPen pen) { var c = new Color(0.03f, 0.03f, 0.035f); if (_dim > 0.01f) { pen.Alpha = Sea.Smooth(0, 1, _dim); pen.Pool(_s.x * 0.5f, _s.y * 0.5f, _s.x * 0.95f, _s.y, c, 0.62f, 0, 0.55f); } if (_a < 0.01f) { pen.Alpha = 1; return; } pen.Alpha = _a; float x = _p.x + 134 * K, y = _p.y + 134 * K; pen.Pool(x, y, 330 * K, 280 * K, c, 0.62f, 0, 0.9f); pen.Pool(x + 340 * K, y + 40 * K, 330 * K, 170 * K, c, 0.46f, 0, 0.9f); pen.Alpha = 1; }
        }
    }

    /// <summary>The watch's own count, painted by the floats while Tidewatch is played: which wave this is, and what there is to build with.</summary>
    public class HudTally : SeaThing
    {
        readonly SeaText _wave = new SeaText(), _sum = new SeaText(); readonly SeaPen.Brush _cream = new SeaPen.Brush(), _amber = new SeaPen.Brush { Colour = SeaPaint.Amber }; readonly HudPiece _gear = HudArt.Get("bit2"); bool _on; int _w = -1, _n = -1; float _in, _bump, _turn, _room;
        /// <summary>Left end of the line, in interface units.</summary>
        public Vector2 Spot; public HudTally() { At(0, 0); }
        public void Set(bool on, int wave, int salvage)
        {
            _on = on; if (!on) return; if (wave != _w) { _w = wave; _wave.Set("Wave " + Ui.Num(wave), 50); _bump = 1; _room = _wave.Width; } if (salvage != _n) { if (salvage > _n) _bump = 1; _n = salvage; _sum.Set(Ui.Num(salvage) + " salvage", 50); }
        }
        protected override void Shown() { _w = _n = -1; }
        protected override bool Step(float dt) { float was = _in; _in = Sea.Ease(_in, _on ? 1 : 0, 0.12f, dt); if (_in < 0.004f && !_on) { _in = 0; return was > 0; } _bump *= Mathf.Pow(0.93f, dt * 60); _turn += _bump * dt * 5 * Sea.Motion; return true; }
        protected override void Paint(SeaPen pen)
        {
            if (_in < 0.01f || _w < 0) return; float x = Spot.x, y = Spot.y + (1 - _in) * 30, g = x + _room + 52; pen.Alpha = _in; pen.Text(_wave, x, y, _cream); float mid = y + _wave.Height * 0.5f; pen.Pool(g + 3, mid + 5, 34, 34, new Color(0.02f, 0.02f, 0.022f), 0.8f); pen.Expose = 0.9f + _bump * 0.5f; pen.Hud(_gear, g, mid, 50 * (1 + 0.2f * _bump * Sea.Motion), _turn); pen.Expose = 0; pen.Text(_sum, g + 30, y, _amber); pen.Alpha = 1;
        }
    }

    /// <summary>
    /// Controls the missions never explain, offered once each when nothing else is going on and something nearby makes them useful. Doing it, or being shown it
    /// twice, ends the lesson for good; the chart is mentioned once and makes way for anybody who speaks. What a mission did explain but nobody has tried comes
    /// back twice at most, unless it is done or the job has moved on.
    /// </summary>
    public sealed class HudTeach
    {
        const string Key = "ebb.taught"; const int Look = 2; int _again; static int _known = -1; int _now = -1, _shown; float _quiet, _for, _rest, _age, _was2 = 1, _was3 = 1; bool _foe; float _look; Unit _me;
        public PlayerAction? Action { get; private set; } public string Words { get; private set; }
        static int Known { get { if (_known < 0) _known = SaveSystem.ReadOnly ? 0 : PlayerPrefs.GetInt(Key, 0); return _known; } }
        static void Learn(int i) { if ((Known & 1 << i) != 0) return; _known |= 1 << i; if (!SaveSystem.ReadOnly) PlayerPrefs.SetInt(Key, _known); }
        public void Strike() { _now = -1; _quiet = _for = _age = 0; _rest = 0; _shown = 0; Action = null; _given = _owed = null; _was2 = _was3 = 1; }
        public void Tick(SquadController sq, Unit me, float dt, bool quiet)
        {
            if (me == null) { Action = null; _now = -1; return; } if (me != _me) { _me = me; _was2 = me.SecondaryReady01; _was3 = me.AbilityReady01; } _age += dt; _rest -= dt; _quiet = quiet ? _quiet + dt : 0; if (me.SecondaryReady01 < _was2 - 0.2f) Learn(0); if (me.AbilityReady01 < _was3 - 0.2f) Learn(1); if (PlayerInput.Peek) Learn(2); _was2 = me.SecondaryReady01; _was3 = me.AbilityReady01;
            if (_owed.HasValue) { _now = -1; _owedFor += dt; bool say = _owedFor > 9 && (quiet || Action.HasValue); Action = say ? _owed : null; Words = _owedWords; if (_owedFor > 19) { _owedFor = -6; if (++_again > 1) { _owed = null; Action = null; } } return; } if (_now < 0) Action = null; if (_now == Look && !quiet && _for > 0.2f) { if (_for > 2.5f) Learn(Look); _now = -1; Action = null; _rest = 25; return; }
            if (_now == Look && _for > 6) Learn(Look); if (_now >= 0) { _for += dt; if ((Known & 1 << _now) != 0 || _for > 8) { if (_for > 8 && (_shown & 1 << (_now + 4)) != 0) Learn(_now); _shown |= _for > 8 ? 1 << (_now + 4) : 0; _now = -1; Action = null; _rest = 14; } return; }
            _look -= dt; if (_look <= 0) { _look = 0.5f; _foe = Unit.Nearest(me.Position, 15, Foe) != null; } if (_rest > 0 || _quiet < 1.2f || _age < 30) return;
            if ((Known & 1) == 0 && _foe && me.Secondary != null && me.SecondaryReady01 >= 1) Offer(0, PlayerAction.Secondary, Low(me.Secondary.Def.Name)); else if ((Known & 2) == 0 && _foe && _age > 55 && !string.IsNullOrEmpty(me.Def.Ability) && me.AbilityReady01 >= 1) Offer(1, PlayerAction.Ability, What(me.Def.Ability)); else if ((Known & 4) == 0 && !_foe && _age > 45 && _quiet > 5 && me.MissilesInbound == 0 && Time.time - me.LastHitAt > 6 && Unit.Nearest(me.Position, 26, Foe) == null) Offer(2, PlayerAction.Peek, "hold to see everything");
        }
        // ---- what the mission explained ----
        PlayerAction? _given, _owed; string _givenWords, _owedWords; bool _tried; float _owedFor; Vector2 _from; Unit _first; SquadOrder _order; int _shells;
        public void Told(PlayerAction? a, string words) { if (a.HasValue) { _given = a; _givenWords = words; _tried = false; _owed = null; _from = new Vector2(1e6f, 0); } else { if (_given.HasValue && !_tried) { _owed = _given; _owedWords = _givenWords; _owedFor = 0; _again = 0; } _given = null; } }
        /// <summary>The job has moved on, so the old advice no longer fits.</summary>
        public void Forgive() { _owed = null; }
        public void Watch(SquadController sq, Unit me, float dt)
        {
            var a = _given ?? _owed; if (!a.HasValue || me == null || _tried) return; if (_from.x > 1e5f) { _from = me.Position; _first = me; _order = sq.Order; _shells = sq.DeckGunCharges; _was = me.AbilityReady01; } bool did = a.Value switch { PlayerAction.Move => (me.Position - _from).sqrMagnitude > 4, PlayerAction.Primary => me.Control.Primary, PlayerAction.Secondary => me.Control.Secondary, PlayerAction.Ability => me.AbilityReady01 < _was - 0.2f, PlayerAction.Peek => PlayerInput.Peek, PlayerAction.Aim => true, _ => me != _first || sq.Order != _order || sq.DeckGunCharges < _shells }; _was = me.AbilityReady01; if (!did) return; _tried = true; _owed = null;
        }
        float _was;
        static readonly System.Predicate<Unit> Foe = u => u.Team == Team.Authority && !u.Hidden;
        void Offer(int i, PlayerAction a, string words) { _now = i; _for = 0; Action = a; Words = words; }
        static string Low(string s) => string.IsNullOrEmpty(s) ? "second weapon" : char.ToLowerInvariant(s[0]) + s.Substring(1);
        static string What(string ability) => ability switch { "dash" => "dash out of trouble", "brace" => "brace against a hit", "skip" => "skip over the fire", "dig_in" => "dig in, shoot further", "weld" => "weld the crew", "updraft" => "climb out of reach", _ => "special" };
    }
}
