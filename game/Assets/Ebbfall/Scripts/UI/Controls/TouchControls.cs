using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Runs the controls every frame, before anything asks for them, and draws the thumb sticks and buttons of a touch screen: two real stick caps that
    /// ride under the thumbs, and the controller's own LT, A, X and Y around the right one. They are only there while the player uses touch, and each
    /// button only while it would do something. Starts itself; nothing else has to know about it except by leaving the lower part of the screen free.
    /// </summary>
    [DefaultExecutionOrder(-60)]
    public class TouchControls : MonoBehaviour
    {
        public static TouchControls I { get; private set; }
        /// <summary>The sticks and buttons are on the screen.</summary>
        public static bool Showing => I != null && I._show > 0.01f;
        UIDocument _doc; VisualElement _root, _turn; Knob _left, _right; Key[] _keys; float _show; Vector2Int _laid; float _laidScale; bool _laidSwap; Rect _laidSafe;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (I != null) return; var go = new GameObject("Controls"); DontDestroyOnLoad(go); I = go.AddComponent<TouchControls>(); PlayerInput.DeviceChanged -= OnDevice; PlayerInput.DeviceChanged += OnDevice; PlayerInput.Begin(); Haptics.Hook(); TouchInput.Taken = InterfaceAt;
        }
        static void OnDevice(InputDeviceKind k) { if (k != InputDeviceKind.Gamepad) Haptics.Stop(); ControlArt.Refresh(); }
        void OnApplicationFocus(bool on) { if (!on) { Haptics.Stop(); TouchInput.Release(); } }
        void OnDestroy() { Haptics.Stop(); if (I == this) I = null; }

        /// <summary>A finger on something that can be tapped, such as a crew float, is not a thumb on a stick.</summary>
        static bool InterfaceAt(Vector2 px)
        {
            var d = UiRoot.I != null ? UiRoot.I.Document : null; var r = d != null ? d.rootVisualElement : null; if (r == null || r.panel == null) return false; var hit = r.panel.Pick(ToPanel(px)); return hit != null && hit != r;
        }

        static bool Driving { get { var s = SquadController.I; return Game.I != null && Game.I.State == GameState.Playing && !Game.I.Paused && s != null && (s.InputEnabled && s.ControlOverride == null || PlayerInput.Forced == InputDeviceKind.Touch); } }

        void Update()
        {
            bool drive = Driving; var rt = UiRoot.I != null ? UiRoot.I.Panel.targetTexture : null; TouchInput.View = rt != null ? new Vector2(rt.width, rt.height) : new Vector2(Screen.width, Screen.height); if (_root != null) Usable(drive); PlayerInput.Sense(drive); Haptics.Tick(Time.unscaledDeltaTime, drive); bool want = drive && PlayerInput.UsingTouch && (UiRoot.I == null || UiRoot.I.Front == null && !UiRoot.I.Flooded); if (want && _root == null) Build(); if (_root == null) return;
            _show = Mathf.MoveTowards(_show, want ? 1 : 0, Time.unscaledDeltaTime * 5); bool on = _show > 0; if (_root.resolvedStyle.display == DisplayStyle.Flex != on) _root.style.display = on ? DisplayStyle.Flex : DisplayStyle.None; if (!on) return;
            Lay(); _root.style.opacity = _show; bool tall = TouchInput.View.y > TouchInput.View.x * 1.05f; _turn.style.display = tall ? DisplayStyle.Flex : DisplayStyle.None;
            if (PlayerInput.Forced.HasValue && SquadController.I.Active != null) { var c = SquadController.I.Active.Control; TouchInput.Pretend(_left.Home, _right.Home, c.Move, c.AimPoint - SquadController.I.Active.Position, c.Primary, c.Secondary); }
            _left.Show(TouchInput.Drive, Time.unscaledDeltaTime, false); _right.Show(TouchInput.Aim, Time.unscaledDeltaTime, TouchInput.Firing); foreach (var k in _keys) k.Show(Time.unscaledDeltaTime);
        }

        static void Usable(bool drive)
        {
            var s = SquadController.I; var u = drive ? s.Active : null; TouchInput.Pause.Usable = drive; TouchInput.Ability.Usable = u != null; TouchInput.Second.Usable = u != null && u.Secondary != null; TouchInput.DeckGun.Usable = u != null && s.DeckGunCharges > 0; TouchInput.Order.Usable = u != null && s.Rigs.Count > 1;
        }

        void Build()
        {
            if (UiRoot.I == null) return; _doc = gameObject.AddComponent<UIDocument>(); _doc.panelSettings = UiRoot.I.Panel; _doc.sortingOrder = 5; _root = _doc.rootVisualElement; _root.pickingMode = PickingMode.Ignore; _root.style.position = Position.Absolute; _root.style.left = _root.style.top = _root.style.right = _root.style.bottom = 0; _root.style.display = DisplayStyle.None;
            _left = new Knob(PlayerAction.Move); _right = new Knob(PlayerAction.Aim); _root.Add(_left); _root.Add(_right); _keys = new Key[TouchInput.Buttons.Length]; for (int i = 0; i < _keys.Length; i++) { _keys[i] = new Key(TouchInput.Buttons[i]); _root.Add(_keys[i]); }
            _turn = new Label("Turn it sideways") { pickingMode = PickingMode.Ignore }; _turn.style.position = Position.Absolute; _turn.style.left = _turn.style.right = 0; _turn.style.top = Length.Percent(38); _turn.style.unityTextAlign = TextAnchor.MiddleCenter; _turn.style.fontSize = 84; _turn.style.color = new Color(1, 0.957f, 0.855f); _turn.style.textShadow = new TextShadow { offset = new Vector2(0, 4), blurRadius = 14, color = new Color(0, 0.03f, 0.04f, 0.95f) };
            var face = Resources.Load<Font>("UI/Fonts/BigShouldersDisplay-Bold"); if (face != null) _turn.style.unityFontDefinition = new StyleFontDefinition(face); _root.Add(_turn); _laid = default;
        }

        // The layout, in ring radii. Every button keeps a clear gap to the stick and to its neighbour, dials included, and its picture stands on the far side from the thumb.
        const float Edge = 0.34f, HomeX = 1.25f, HomeY = 1.15f, Far = 2.2f, KeySize = 0.5f, DeedFar = 2.84f, DeedSize = 0.30f;
        /// <summary>How much of a corner the bare stick takes, and the stick with its buttons: from the edge of the safe area, in ring radii.</summary>
        public const float Stick = Edge + HomeX + 1.30f; public const float FanWide = Edge + HomeX + DeedFar + DeedSize, FanTall = Edge + HomeY + DeedFar + DeedSize, MenuSize = Edge + KeySize * 1.9f;

        /// <summary>Thumbs are the same size on every device, so this is laid out in real distances, held between sensible shares of the screen. A phone is told from a tablet by its shape, since a browser's idea of an inch is only a guess.</summary>
        void Lay()
        {
            var size = Vector2Int.RoundToInt(TouchInput.View); var st = SaveSystem.Data.Settings; var safe = Safe(size); if (size == _laid && st.TouchScale == _laidScale && st.SwapSticks == _laidSwap && safe == _laidSafe) return; _laid = size; _laidScale = st.TouchScale; _laidSwap = st.SwapSticks; _laidSafe = safe;
            float h = Mathf.Min(size.x, size.y), shape = Mathf.Max(size.x, size.y) / Mathf.Max(1, h), phone = Mathf.InverseLerp(1.45f, 1.7f, shape), pt = Mathf.Max(60, Screen.dpi) / 96f, k = Mathf.Clamp(st.TouchScale, 0.6f, 1.5f), ring = Mathf.Clamp(50 * pt, h * Mathf.Lerp(0.066f, 0.122f, phone), h * Mathf.Lerp(0.080f, 0.132f, phone)) * k, key = ring * KeySize; TouchInput.Ring = ring;
            Vector2 a = new Vector2(safe.xMin + (Edge + HomeX) * ring, safe.yMin + (Edge + HomeY) * ring), b = new Vector2(safe.xMax - (Edge + HomeX) * ring, a.y); bool swap = st.SwapSticks; _left.Home = swap ? b : a; _right.Home = swap ? a : b; _left.Radius = _right.Radius = ring;
            // The buttons fan out on the side of the aiming thumb that faces the middle: second weapon and ability nearest, the rarer two at the ends.
            Vector2 Round(float deg, float far) { float r = deg * Mathf.Deg2Rad; return _right.Home + new Vector2(Mathf.Cos(r) * (swap ? -1 : 1), Mathf.Sin(r)) * (far * ring); } void Put(TouchInput.Button t, float deg) { t.Radius = key; t.Center = Round(deg, Far); foreach (var q in _keys) q.Pictured(t, Round(deg - 12, DeedFar), ring * DeedSize); }
            Put(TouchInput.DeckGun, 72); Put(TouchInput.Second, 110); Put(TouchInput.Ability, 148); Put(TouchInput.Order, 186);
            TouchInput.Pause.Radius = key * 0.9f; TouchInput.Pause.Center = new Vector2(safe.xMax - Edge * ring - key, safe.yMax - Edge * ring - key);
        }
        /// <summary>What a notch, round corners and the home bar take from a picture of this size, in pixels: left, top, right, bottom. UiRoot asks every frame and TouchInput.Inset keeps the answer.</summary>
        internal static Vector4 Cut(int w, int h) { var safe = Safe(new Vector2Int(w, h)); return TouchInput.Inset = new Vector4(safe.xMin, h - safe.yMax, w - safe.xMax, safe.yMin); }
        /// <summary>The part of the picture nothing covers. A browser knows about the notch but Unity does not ask it, so the web build does.</summary>
        static Rect Safe(Vector2Int size)
        {
            if (_notch.HasValue) { var n = _notch.Value; return Rect.MinMaxRect(n.x, n.w, size.x - n.z, size.y - n.y); }
            if (size.x != Screen.width || size.y != Screen.height) return new Rect(0, 0, size.x, size.y);
#if UNITY_WEBGL && !UNITY_EDITOR
            float now = Time.unscaledTime; if (now > _asked) { _asked = now + 1; _web = new Vector4(EbbInset(0), EbbInset(1), EbbInset(2), EbbInset(3)); } return Rect.MinMaxRect(_web.x, _web.w, size.x - _web.z, size.y - _web.y);
#else
            return Screen.safeArea;
#endif
        }
#if UNITY_WEBGL && !UNITY_EDITOR
        static float _asked = -1; static Vector4 _web;
        [System.Runtime.InteropServices.DllImport("__Internal")] static extern float EbbInset(int side);
#endif
        /// <summary>Test switch: -notch 132,0,132,63 pretends the screen has these insets, in pixels: left, top, right, bottom.</summary>
        static readonly Vector4? _notch = Notch();
        static Vector4? Notch() { var p = UiArgs.Get("notch")?.Split(','); if (p == null || p.Length != 4) return null; var v = Vector4.zero; for (int i = 0; i < 4; i++) v[i] = float.Parse(p[i], System.Globalization.CultureInfo.InvariantCulture); return v; }

        static Vector2 ToPanel(Vector2 px) => new Vector2(px.x, TouchInput.View.y - px.y) * (UiRoot.I.Size.y / Mathf.Max(1, TouchInput.View.y));
        static float Units(float px) => px * UiRoot.I.Size.y / Mathf.Max(1, TouchInput.View.y);
        static void Place(VisualElement e, Vector2 at, float size) { e.style.left = at.x - size / 2; e.style.top = at.y - size / 2; e.style.width = e.style.height = size; }
        static VisualElement Picture(string id) => Picture(ControlArt.Get(id));
        static VisualElement Picture(Sprite s) { var e = new VisualElement { pickingMode = PickingMode.Ignore }; e.style.position = Position.Absolute; if (s != null) e.style.backgroundImage = new StyleBackground(s); e.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain); e.style.backgroundRepeat = new BackgroundRepeat(Repeat.NoRepeat, Repeat.NoRepeat); return e; }

        /// <summary>A stick: the ring it moves in and the rubber cap that rides under the thumb.</summary>
        class Knob : VisualElement
        {
            public Vector2 Home; public float Radius; Vector2 _at, _cap; float _awake, _fire; bool _set; readonly VisualElement _ring, _hot, _top, _deed;
            /// <param name="what">What this thumb does, painted on the cap while nobody holds it.</param>
            public Knob(PlayerAction what) { pickingMode = PickingMode.Ignore; style.position = Position.Absolute; _ring = Picture("thumb_ring"); _hot = Picture("thumb_fire"); _top = Picture("thumb_cap"); _deed = Picture(ControlArt.Deed(what, null)); Add(_ring); Add(_hot); Add(_top); Add(_deed); }
            public void Show(TouchInput.Thumb t, float dt, bool firing)
            {
                // Wakes at once where the thumb lands, drifts home when it lifts.
                Vector2 to = t.Active ? t.Origin : Home; if (!_set || t.Active) _at = to; else _at = Vector2.Lerp(to, _at, Mathf.Exp(-9 * dt)); _set = true; Vector2 push = t.Push * Radius; _cap = t.Active ? push : Vector2.Lerp(Vector2.zero, _cap, Mathf.Exp(-22 * dt));
                _awake = Mathf.MoveTowards(_awake, t.Active ? 1 : 0, dt * (t.Active ? 14 : 3)); _fire = Mathf.MoveTowards(_fire, firing ? 1 : 0, dt * 12); style.opacity = Mathf.Lerp(0.80f, 1, _awake);
                var c = ToPanel(_at); float r = Units(Radius); var k = new Vector2(_cap.x, -_cap.y) * (r / Mathf.Max(1, Radius)); Place(_ring, c, r * 2.5f); Place(_hot, c, r * 2.5f); _hot.style.opacity = _fire; Place(_top, c + k, r * 1.42f); Place(_deed, c + k, r * 0.92f); _deed.style.opacity = 1 - _awake;
            }
        }

        /// <summary>One of the controller's buttons under a thumb. It turns thin while the driven rig is right under it, as it can be near the edge of a map. Its picture waits until the mission's name on the ground has been read.</summary>
        class Key : VisualElement
        {
            readonly TouchInput.Button _b; readonly VisualElement _pic, _deed; readonly Dial _dial; Vector2 _deedAt; float _deedR; Sprite _does; float _in, _press, _ready = 1, _flash, _thin, _wait = 1; readonly Label _count;
            public Key(TouchInput.Button b)
            {
                _b = b; pickingMode = PickingMode.Ignore; style.position = Position.Absolute; _dial = new Dial(); Add(_dial); _pic = Picture(b == TouchInput.Second ? "pad_lt" : b == TouchInput.Ability ? "pad_a" : b == TouchInput.DeckGun ? "pad_x" : b == TouchInput.Order ? "pad_y" : "pad_menu"); Add(_pic); _deed = Picture((Sprite)null); Add(_deed);
                if (b == TouchInput.DeckGun) { _count = new Label { pickingMode = PickingMode.Ignore }; _count.style.position = Position.Absolute; _count.style.color = new Color(1, 0.78f, 0.36f); _count.style.textShadow = new TextShadow { offset = new Vector2(0, 2), blurRadius = 8, color = new Color(0, 0.03f, 0.04f, 1) }; var f = Resources.Load<Font>("UI/Fonts/BigShouldersDisplay-Bold"); if (f != null) _count.style.unityFontDefinition = new StyleFontDefinition(f); _count.style.unityTextAlign = TextAnchor.MiddleCenter; Add(_count); }
            }
            /// <summary>Where the picture of what this button does stands.</summary>
            public void Pictured(TouchInput.Button b, Vector2 at, float r) { if (b == _b) { _deedAt = at; _deedR = r; } }
            int _shown = -1;
            public void Show(float dt)
            {
                _in = Mathf.MoveTowards(_in, _b.Usable && (_b == TouchInput.Pause || !HudTitle.Speaking) ? 1 : 0, dt * 6); bool on = _in > 0; style.display = on ? DisplayStyle.Flex : DisplayStyle.None; if (!on) return; _press = Mathf.MoveTowards(_press, _b.Held ? 1 : 0, dt * (_b.Held ? 20 : 8));
                var u = SquadController.I != null ? SquadController.I.Active : null; float ready = u == null ? 1 : _b == TouchInput.Ability ? (u.AbilityReadyIn <= 0 ? 1 : u.AbilityReady01) : _b == TouchInput.Second ? u.SecondaryReady01 : 1; if (ready >= 1 && _ready < 1) _flash = 1; _ready = ready; _flash = Mathf.MoveTowards(_flash, 0, dt * 2.5f);
                var c = ToPanel(_b.Center); float r = Units(_b.Radius), grow = _in * (1 - 0.13f * _press + 0.16f * _flash); Place(_pic, c, r * 2.25f * grow); Place(_dial, c, r * 2.75f * _in); _dial.Set(ready, _flash); bool over = (c - HudView.Rig).sqrMagnitude < (r * 1.3f + HudView.Girth) * (r * 1.3f + HudView.Girth); _thin = Mathf.MoveTowards(_thin, over ? 1 : 0, dt * 4); style.opacity = 1 - 0.55f * _thin; if (_b != TouchInput.Pause) { var does = ControlArt.Deed(_b.Action, u); if (does != _does) { _does = does; _deed.style.backgroundImage = does != null ? new StyleBackground(does) : new StyleBackground(StyleKeyword.None); } Place(_deed, ToPanel(_deedAt), Units(_deedR) * 2.6f * (_in + 0.12f * _flash)); _wait = Mathf.MoveTowards(_wait, HudTitle.Speaking ? 1 : 0, dt * 3); _deed.style.opacity = 1 - _wait; }
                _pic.style.unityBackgroundImageTintColor = ready < 1 ? new Color(0.50f, 0.52f, 0.54f) : _b.Held ? new Color(1, 0.86f, 0.62f) : Color.white;
                if (_count != null) { int n = SquadController.I != null ? SquadController.I.DeckGunCharges : 0; if (n != _shown) { _shown = n; _count.text = n.ToString(); } _count.style.fontSize = r * 0.9f; _count.style.left = c.x + r * 0.62f; _count.style.top = c.y - r * 0.1f; _count.style.width = r; _count.style.height = r; }
            }
        }

        /// <summary>The bright arc round a button that fills as it recharges.</summary>
        class Dial : VisualElement
        {
            float _ready = 1, _flash; public Dial() { pickingMode = PickingMode.Ignore; style.position = Position.Absolute; generateVisualContent += Draw; }
            public void Set(float ready, float flash) { if (Mathf.Abs(ready - _ready) < 0.004f && Mathf.Abs(flash - _flash) < 0.01f && (ready < 1) == (_ready < 1)) return; _ready = ready; _flash = flash; MarkDirtyRepaint(); }
            void Draw(MeshGenerationContext m)
            {
                if (_ready >= 1 && _flash <= 0) return; var r = contentRect; var p = m.painter2D; var c = r.center; float q = r.width * 0.5f * 0.93f; p.lineCap = LineCap.Round; p.lineWidth = r.width * 0.052f;
                if (_ready < 1) { p.strokeColor = new Color(0.02f, 0.05f, 0.06f, 0.6f); p.BeginPath(); p.Arc(c, q, 0, 360); p.Stroke(); p.strokeColor = new Color(1, 0.72f, 0.26f); p.BeginPath(); p.Arc(c, q, -90, -90 + 360 * Mathf.Clamp01(_ready)); p.Stroke(); }
                else { p.strokeColor = new Color(1, 0.86f, 0.55f, _flash); p.BeginPath(); p.Arc(c, q * (1 + 0.06f * (1 - _flash)), 0, 360); p.Stroke(); }
            }
        }
    }
}
