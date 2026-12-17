using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Screen routing, overlays, scaling, focus and device tracking.</summary>
    public partial class UiRoot
    {
        /// <summary>True when the last thing the player touched was a gamepad.</summary>
        public static bool UsingPad => PlayerInput.UsingGamepad;
        public static event Action DeviceChanged;
        /// <summary>Room for a page in interface units: the panel without the strips beside a phone's notch.</summary>
        public Vector2 Size { get; private set; } = new Vector2(1920, 1080);
        /// <summary>The whole panel, for the sea, the pictures and the HUD, which looks after the notch itself.</summary>
        public Vector2 Whole { get; private set; } = new Vector2(1920, 1080);
        /// <summary>How wide those strips are, left and right. Pages start behind them and the sea runs on to the edge of the glass.</summary>
        public Vector2 Edge { get; private set; }
        public UiHud Hud { get; private set; }
        public UiScreen Current { get; private set; }

        VisualElement _root, _screens, _overlays; Camera _blank; LoadingScreen _curtain;
        readonly Dictionary<GameState, UiScreen> _map = new Dictionary<GameState, UiScreen>();
        struct Layered { public UiScreen Screen; public VisualElement Return; }
        readonly List<Layered> _stack = new List<Layered>();
        VisualElement _lit; int _w, _h; Vector4 _cut; float _scale; GameState _scaledFor; static int _muteFocus; int _pauseFrame; InputDeviceKind _device;

        partial void Build()
        {
            Sea.Init(); _root = Document.rootVisualElement; _root.styleSheets.Add(Resources.Load<StyleSheet>("UI/Ebbfall")); _root.AddToClassList("root"); _root.pickingMode = PickingMode.Ignore;
            Hud = new UiHud(); _root.Add(Hud.Root); _screens = Ui.Layer(); _root.Add(_screens); _overlays = Ui.Layer(); _root.Add(_overlays); _waves = Ui.Layer(); _root.Add(_waves); Hush<NavigationSubmitEvent>(); Hush<NavigationMoveEvent>();
            Register(GameState.Title, new TitleScreen()); Register(GameState.Campaign, new CampaignScreen()); Register(GameState.Briefing, new BriefingScreen()); Register(GameState.Garage, new GarageScreen());
            Register(GameState.Loading, new LoadingScreen()); Register(GameState.Debrief, new DebriefScreen()); Register(GameState.Epilogue, new EpilogueScreen()); Register(GameState.Credits, new CreditsScreen());
            // With no mission camera alive nothing would clear the frame between menu pages.
            _blank = new GameObject("MenuCamera").AddComponent<Camera>(); _blank.transform.SetParent(transform); _blank.cullingMask = 0; _blank.clearFlags = CameraClearFlags.SolidColor; _blank.backgroundColor = Palette.Deep; _blank.orthographic = true; _blank.depth = -100;
            Game.StateChanged += OnState; Game.PauseChanged += OnPause; SaveSystem.SettingsChanged += ApplySettings; ApplySettings();
        }
        void OnDestroy() { Game.StateChanged -= OnState; Game.PauseChanged -= OnPause; SaveSystem.SettingsChanged -= ApplySettings; }
        void Register(GameState s, UiScreen sc) { _map[s] = sc; _screens.Add(sc.Root); Ui.Show(sc.Root, false); }

        // ---- routing ----
        void OnPause(bool on)
        {
            _pauseFrame = Time.frameCount; if (on) Push(new PauseOverlay()); else CloseOverlays(_sea == Sea4.Over);
            if (SquadController.I != null) SquadController.I.enabled = !on;   // otherwise Escape inside Settings would also close the pause menu
        }

        /// <summary>Open a page on top of the one that is there. It may use that page's sea: see UiScreen.Water.</summary>
        public void Push(UiScreen overlay)
        {
            var below = Top; _stack.Add(new Layered { Screen = overlay, Return = _root.focusController?.focusedElement as VisualElement }); _overlays.Add(overlay.Root); below?.Covered(true); overlay.Below = below; overlay.Enter(); Focus(overlay.FirstFocus); Hud.Root.style.opacity = 0;
        }
        public void Pop() => Pop(false);
        void Pop(bool now)
        {
            if (_stack.Count == 0) return; var top = _stack[_stack.Count - 1]; _stack.RemoveAt(_stack.Count - 1); float drain = now ? 0 : top.Screen.Drain();
            // A page that is draining away keeps no key: Enter or pad A just after "Back to work" used to press the line that was still lit.
            if (drain > 0) { if (_root.focusController?.focusedElement is VisualElement held && top.Screen.Root.Contains(held)) held.Blur(); Ui.IgnorePicking(top.Screen.Root); _drains.Add(new Draining { Screen = top.Screen, Left = drain }); } else Clear(top.Screen);
            if (_stack.Count == 0) Hud.Root.style.opacity = 1; Top?.Covered(false); if (top.Return != null && top.Return.panel != null) Focus(top.Return);
        }
        struct Draining { public UiScreen Screen; public float Left; } readonly List<Draining> _drains = new List<Draining>();
        static void Clear(UiScreen s) { s.Exit(); s.Root.RemoveFromHierarchy(); s.Below = null; }
        void Drain(float dt) { for (int i = _drains.Count - 1; i >= 0; i--) { var d = _drains[i]; d.Left -= dt; _drains[i] = d; if (d.Left > 0) continue; _drains.RemoveAt(i); Clear(d.Screen); } }
        void CloseOverlays(bool now = false) { if (now) { foreach (var d in _drains) Clear(d.Screen); _drains.Clear(); } while (_stack.Count > 0) Pop(now); }
        /// <summary>No key reaches a page that the water is closing over.</summary>
        void Hush<T>() where T : EventBase<T>, new() => _root.RegisterCallback<T>(e => { if (!Washing) return; e.StopImmediatePropagation(); _root.focusController?.IgnoreEvent(e); }, TrickleDown.TrickleDown);
        public bool HasOverlay => _stack.Count > 0;
        /// <summary>The page or overlay that has the player's attention.</summary>
        public UiScreen Front => Top;
        UiScreen Top => _stack.Count > 0 ? _stack[_stack.Count - 1].Screen : Current;

        /// <summary>Move focus without playing the navigation tick.</summary>
        public void Focus(VisualElement e) { if (e == null) return; _lit = e; _muteFocus = Time.frameCount + 2; e.schedule.Execute(() => { _muteFocus = Time.frameCount + 2; e.Focus(); }); }
        public static void FocusSound() { if (Time.frameCount > _muteFocus) AudioDirector.PlayUi("ui_hover", 0.6f); }

        // ---- frame ----
        void Update()
        {
            float dt = Time.captureFramerate > 0 ? 1f / Time.captureFramerate : Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            Rescale(false); UiMotion.Tick(dt); ReadDevices(); if (_drains.Count > 0) Drain(dt); if (_sea != Sea4.Still) TickWave(dt); _curtain?.Tick(dt); if (!Washing) { Current?.Tick(dt); for (int i = 0; i < _stack.Count; i++) _stack[i].Screen.Tick(dt); }       // from the bottom up, so that the page in front has the last word on the sea
            var block = Washing ? PickingMode.Position : PickingMode.Ignore; if (_waves.pickingMode != block) _waves.pickingMode = block;
            if (_blank.enabled != (CameraRig.I == null)) _blank.enabled = CameraRig.I == null;
            bool play = Game.I.State == GameState.Playing && !Game.I.Paused; if (UnityEngine.Cursor.visible == play) UnityEngine.Cursor.visible = !play;
        }
        void LateUpdate()
        {
            if (Hud.Visible) Hud.Tick(Time.deltaTime);
            // After everything else this frame has said where it is, so flags, gulls and water never lag behind the picture.
            Sea.Tick(Time.captureFramerate > 0 ? 1f / Time.captureFramerate : Mathf.Min(Time.unscaledDeltaTime, 0.05f), Whole, _h / Mathf.Max(1, Size.y));
        }

        void ReadDevices()
        {
            var kb = Keyboard.current; var pad = Gamepad.current; bool back = false, start = false, move = false, submit = false;
            if (kb != null && kb.anyKey.wasPressedThisFrame)
            {
                back = kb.escapeKey.wasPressedThisFrame; start = back || kb.pKey.wasPressedThisFrame; submit = kb.enterKey.wasPressedThisFrame || kb.spaceKey.wasPressedThisFrame;
                move = kb.upArrowKey.wasPressedThisFrame || kb.downArrowKey.wasPressedThisFrame || kb.leftArrowKey.wasPressedThisFrame || kb.rightArrowKey.wasPressedThisFrame || kb.tabKey.wasPressedThisFrame || kb.wKey.wasPressedThisFrame || kb.sKey.wasPressedThisFrame;
            }
            if (pad != null)
            {
                bool a = pad.buttonSouth.wasPressedThisFrame, b = pad.buttonEast.wasPressedThisFrame, s = pad.startButton.wasPressedThisFrame, nav = pad.dpad.up.wasPressedThisFrame || pad.dpad.down.wasPressedThisFrame || pad.leftStick.up.wasPressedThisFrame || pad.leftStick.down.wasPressedThisFrame || pad.dpad.left.wasPressedThisFrame || pad.dpad.right.wasPressedThisFrame;
                back |= b; start |= s; move |= nav; submit |= a;
            }
            if (_device != PlayerInput.Device) { _device = PlayerInput.Device; DeviceChanged?.Invoke(); }
            var state = Game.I.State;
            if (state == GameState.Playing && _stack.Count == 0)
            {
                // Another module may also listen for the pause key; whoever acts first this frame wins.
                if (start && Time.frameCount != _pauseFrame && !MissionOver) { AudioDirector.PlayUi("ui_open"); Game.I.SetPaused(true); }
                return;
            }
            var top = Top; if (top == null || Washing) return; var focused = _root.focusController?.focusedElement as VisualElement;
            if ((back || start && top is PauseOverlay) && Time.frameCount != _pauseFrame) { AudioDirector.PlayUi("ui_back"); if (!top.Back() && _stack.Count > 0) Pop(); return; }
            bool lost = focused == null || focused.panel == null || !top.Root.Contains(focused);
            // A click on open water takes the highlight away in the toolkit; here it stays where it was. It also waits for words that are not on screen yet.
            if (!lost) _lit = focused; else if (!move && !submit && _lit != null && _lit.panel != null && _lit.enabledInHierarchy && top.Root.Contains(_lit)) Focus(_lit);
            if (lost && move) Focus(top.FirstFocus); else if (lost && submit) top.Advance(); else if (!lost && kb != null && kb.spaceKey.wasPressedThisFrame && focused is SeaItem it) it.Fire();      // the toolkit itself submits on Enter and pad A only
        }
        static bool MissionOver => MissionDirector.I == null || MissionDirector.I.Over;

        // ---- scale and settings ----
        /// <summary>
        /// Height-based scaling so ultra-wide screens gain room instead of size. Narrow windows shrink the interface a little
        /// so the widest page still fits; the HUD takes the player's scale in full, pages are capped because they are already large.
        /// </summary>
        void Rescale(bool force)
        {
            var rt = Panel.targetTexture; int w = rt != null ? rt.width : Screen.width, h = rt != null ? rt.height : Screen.height; if (w < 8 || h < 8) return; var st = _shown == GameState.Loading ? GameState.Playing : _shown;
            float want = SaveSystem.Data.Settings.UiScale; var cut = TouchControls.Cut(w, h); if (!force && w == _w && h == _h && want == _scale && st == _scaledFor && cut == _cut) return;
            // Phones keep some air beside the notch; a page has its own margin, so about two thirds of what they ask for is enough.
            _w = w; _h = h; _scale = want; _scaledFor = st; _cut = cut; Vector2 edge = new Vector2(cut.x, cut.z) * 0.62f / w; float left = 1 - edge.x - edge.y; float s = st == GameState.Playing ? want : Mathf.Clamp(want, 0.85f, 1.1f);
            float units = 1080f / s, wide = units * w / h; float min = st == GameState.Playing ? 1280 : 1680; float room = st == GameState.Playing ? wide : wide * left; if (room < min) { units *= min / room; wide *= min / room; }
            Panel.referenceResolution = new Vector2Int(1920, Mathf.RoundToInt(units)); Whole = new Vector2(wide, units); Edge = edge * wide; Size = new Vector2(wide * left, units);
            foreach (var e in new[] { _screens, _overlays, _waves }) { e.style.left = Edge.x; e.style.right = Edge.y; }
            Hud?.OnResize(Whole); if (!Washing) { Current?.Resized(); for (int i = 0; i < _stack.Count; i++) _stack[i].Screen.Resized(); }
        }
        void ApplySettings()
        {
            var s = SaveSystem.Data.Settings; Proc.TeamLit(Team.Halyard); Proc.TeamLit(Team.Authority); Proc.TeamLit(Team.Neutral);      // bold markers live in the shared materials
            if (Screen.fullScreen != s.Fullscreen && !Application.isBatchMode && !Phone.App) Screen.fullScreen = s.Fullscreen; Rescale(false);
        }
    }
}
