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
        public static bool UsingPad { get; private set; }
        public static event Action DeviceChanged;
        /// <summary>Panel size in interface units.</summary>
        public Vector2 Size { get; private set; } = new Vector2(1920, 1080);
        public UiHud Hud { get; private set; }
        public UiScreen Current { get; private set; }

        VisualElement _root, _screens, _overlays; Camera _blank; LoadingScreen _curtain;
        readonly Dictionary<GameState, UiScreen> _map = new Dictionary<GameState, UiScreen>();
        struct Layered { public UiScreen Screen; public VisualElement Return; }
        readonly List<Layered> _stack = new List<Layered>();
        int _w, _h; float _scale; GameState _scaledFor; static int _muteFocus; int _pauseFrame;

        partial void Build()
        {
            _root = Document.rootVisualElement; _root.styleSheets.Add(Resources.Load<StyleSheet>("UI/Ebbfall")); _root.styleSheets.Add(Resources.Load<StyleSheet>("UI/EbbfallHud")); _root.AddToClassList("root"); _root.pickingMode = PickingMode.Ignore;
            Hud = new UiHud(); _root.Add(Hud.Root); _screens = Ui.Layer(); _root.Add(_screens); _overlays = Ui.Layer(); _root.Add(_overlays);
            Register(GameState.Title, new TitleScreen()); Register(GameState.Campaign, new CampaignScreen()); Register(GameState.Briefing, new BriefingScreen()); Register(GameState.Garage, new GarageScreen());
            Register(GameState.Loading, new LoadingScreen()); Register(GameState.Debrief, new DebriefScreen()); Register(GameState.Epilogue, new EpilogueScreen()); Register(GameState.Credits, new CreditsScreen());
            // With no mission camera alive nothing would clear the frame between menu pages.
            _blank = new GameObject("MenuCamera").AddComponent<Camera>(); _blank.transform.SetParent(transform); _blank.cullingMask = 0; _blank.clearFlags = CameraClearFlags.SolidColor; _blank.backgroundColor = Palette.Deep; _blank.orthographic = true; _blank.depth = -100;
            Game.StateChanged += OnState; Game.PauseChanged += OnPause; SaveSystem.SettingsChanged += ApplySettings; ApplySettings();
        }
        void OnDestroy() { Game.StateChanged -= OnState; Game.PauseChanged -= OnPause; SaveSystem.SettingsChanged -= ApplySettings; }
        void Register(GameState s, UiScreen sc) { _map[s] = sc; _screens.Add(sc.Root); Ui.Show(sc.Root, false); }

        // ---- routing ----
        void OnState(GameState s)
        {
            CloseOverlays(); UiMotion.Clear(Hud.Root); _curtain?.Exit(); _curtain = null;
            var old = Current; Current = null;
            if (s == GameState.Playing && old is LoadingScreen l) { _curtain = l; l.Lift(() => { l.Exit(); _curtain = null; }); } else old?.Exit();
            Hud.SetVisible(s == GameState.Playing); Rescale(true);
            if (_map.TryGetValue(s, out var next)) { Current = next; next.Enter(); Focus(next.FirstFocus); }
            UiDemo.OnState(s);
        }
        void OnPause(bool on)
        {
            _pauseFrame = Time.frameCount; if (on) Push(new PauseOverlay()); else CloseOverlays();
            if (SquadController.I != null) SquadController.I.enabled = !on;   // otherwise Escape inside Settings would also close the pause menu
        }

        public void Push(UiScreen overlay)
        {
            _stack.Add(new Layered { Screen = overlay, Return = _root.focusController?.focusedElement as VisualElement }); overlay.Root.AddToClassList("overlay"); _overlays.Add(overlay.Root); overlay.Enter(); Focus(overlay.FirstFocus); Hud.Root.style.opacity = 0;
        }
        public void Pop()
        {
            if (_stack.Count == 0) return; var top = _stack[_stack.Count - 1]; _stack.RemoveAt(_stack.Count - 1); top.Screen.Exit(); top.Screen.Root.RemoveFromHierarchy(); if (_stack.Count == 0) Hud.Root.style.opacity = 1; if (top.Return != null && top.Return.panel != null) Focus(top.Return);
        }
        void CloseOverlays() { while (_stack.Count > 0) Pop(); }
        public bool HasOverlay => _stack.Count > 0;
        UiScreen Top => _stack.Count > 0 ? _stack[_stack.Count - 1].Screen : Current;

        /// <summary>Move focus without playing the navigation tick.</summary>
        public void Focus(VisualElement e) { if (e == null) return; _muteFocus = Time.frameCount + 2; e.schedule.Execute(() => { _muteFocus = Time.frameCount + 2; e.Focus(); }); }
        public static void FocusSound() { if (Time.frameCount > _muteFocus) AudioDirector.PlayUi("ui_hover", 0.6f); }

        // ---- frame ----
        void Update()
        {
            float dt = Time.captureFramerate > 0 ? 1f / Time.captureFramerate : Mathf.Min(Time.unscaledDeltaTime, 0.05f);
            Rescale(false); UiMotion.Tick(dt); ReadDevices(); Current?.Tick(dt); if (_stack.Count > 0) _stack[_stack.Count - 1].Screen.Tick(dt);
            if (_blank.enabled != (CameraRig.I == null)) _blank.enabled = CameraRig.I == null;
            bool play = Game.I.State == GameState.Playing && !Game.I.Paused; if (UnityEngine.Cursor.visible == play) UnityEngine.Cursor.visible = !play;
        }
        void LateUpdate() { if (Hud.Visible) Hud.Tick(Time.deltaTime); }

        void ReadDevices()
        {
            var kb = Keyboard.current; var pad = Gamepad.current; var mouse = Mouse.current; bool back = false, start = false, move = false, submit = false; bool was = UsingPad;
            if (kb != null && kb.anyKey.wasPressedThisFrame)
            {
                UsingPad = false; back = kb.escapeKey.wasPressedThisFrame; start = back || kb.pKey.wasPressedThisFrame; submit = kb.enterKey.wasPressedThisFrame || kb.spaceKey.wasPressedThisFrame;
                move = kb.upArrowKey.wasPressedThisFrame || kb.downArrowKey.wasPressedThisFrame || kb.leftArrowKey.wasPressedThisFrame || kb.rightArrowKey.wasPressedThisFrame || kb.tabKey.wasPressedThisFrame || kb.wKey.wasPressedThisFrame || kb.sKey.wasPressedThisFrame;
            }
            if (mouse != null && (mouse.leftButton.wasPressedThisFrame || mouse.delta.ReadValue().sqrMagnitude > 16)) UsingPad = false;
            if (pad != null)
            {
                bool a = pad.buttonSouth.wasPressedThisFrame, b = pad.buttonEast.wasPressedThisFrame, s = pad.startButton.wasPressedThisFrame, nav = pad.dpad.up.wasPressedThisFrame || pad.dpad.down.wasPressedThisFrame || pad.leftStick.up.wasPressedThisFrame || pad.leftStick.down.wasPressedThisFrame || pad.dpad.left.wasPressedThisFrame || pad.dpad.right.wasPressedThisFrame;
                if (a || b || s || nav || pad.rightTrigger.wasPressedThisFrame || pad.rightStick.ReadValue().sqrMagnitude > 0.2f || pad.leftStick.ReadValue().sqrMagnitude > 0.2f) UsingPad = true; back |= b; start |= s; move |= nav; submit |= a;
            }
            if (was != UsingPad) { _root.Query<UiKey>().ForEach(k => k.Refresh()); DeviceChanged?.Invoke(); }
            var state = Game.I.State;
            if (state == GameState.Playing && _stack.Count == 0)
            {
                // Another module may also listen for the pause key; whoever acts first this frame wins.
                if (start && Time.frameCount != _pauseFrame && !MissionOver) { AudioDirector.PlayUi("ui_open"); Game.I.SetPaused(true); }
                return;
            }
            var top = Top; if (top == null) return; var focused = _root.focusController?.focusedElement as VisualElement;
            if ((back || start && top is PauseOverlay) && Time.frameCount != _pauseFrame) { AudioDirector.PlayUi("ui_back"); if (!top.Back() && _stack.Count > 0) Pop(); return; }
            bool lost = focused == null || focused.panel == null || !top.Root.Contains(focused);
            if (lost && move) Focus(top.FirstFocus); else if (lost && submit) top.Advance();
        }
        static bool MissionOver => MissionDirector.I == null || MissionDirector.I.Over;

        // ---- scale and settings ----
        /// <summary>
        /// Height-based scaling so ultra-wide screens gain room instead of size. Narrow windows shrink the interface a little
        /// so the widest page still fits; the HUD takes the player's scale in full, pages are capped because they are already large.
        /// </summary>
        void Rescale(bool force)
        {
            var rt = Panel.targetTexture; int w = rt != null ? rt.width : Screen.width, h = rt != null ? rt.height : Screen.height; if (w < 8 || h < 8) return; var st = Game.I != null ? Game.I.State : GameState.Boot;
            float want = SaveSystem.Data.Settings.UiScale; if (!force && w == _w && h == _h && want == _scale && st == _scaledFor) return;
            _w = w; _h = h; _scale = want; _scaledFor = st; float s = st == GameState.Playing ? want : Mathf.Clamp(want, 0.85f, 1.1f);
            float units = 1080f / s, wide = units * w / h; float min = st == GameState.Playing ? 1280 : 1680; if (wide < min) { units *= min / wide; wide = min; }
            Panel.referenceResolution = new Vector2Int(1920, Mathf.RoundToInt(units)); Size = new Vector2(wide, units);
            _root.EnableInClassList("narrow", wide < 1760); _root.EnableInClassList("wide", wide > 2300); _root.EnableInClassList("short", units < 960); Hud?.OnResize(Size);
        }
        void ApplySettings()
        {
            var s = SaveSystem.Data.Settings; _root.EnableInClassList("high-contrast", s.HighContrastMarkers); if (Screen.fullScreen != s.Fullscreen && !Application.isBatchMode) Screen.fullScreen = s.Fullscreen; Rescale(false);
        }
    }
}
