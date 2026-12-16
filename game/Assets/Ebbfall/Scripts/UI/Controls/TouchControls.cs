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
            bool drive = Driving; var rt = UiRoot.I != null ? UiRoot.I.Panel.targetTexture : null; TouchInput.View = rt != null ? new Vector2(rt.width, rt.height) : new Vector2(Screen.width, Screen.height); if (_root != null) Usable(drive); PlayerInput.Sense(drive); Haptics.Tick(Time.unscaledDeltaTime, drive); bool want = drive && PlayerInput.UsingTouch; if (want && _root == null) Build(); if (_root == null) return;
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
            _left = new Knob(); _right = new Knob(); _root.Add(_left); _root.Add(_right); _keys = new Key[TouchInput.Buttons.Length]; for (int i = 0; i < _keys.Length; i++) { _keys[i] = new Key(TouchInput.Buttons[i]); _root.Add(_keys[i]); }
            _turn = new Label("Turn it sideways") { pickingMode = PickingMode.Ignore }; _turn.style.position = Position.Absolute; _turn.style.left = _turn.style.right = 0; _turn.style.top = Length.Percent(38); _turn.style.unityTextAlign = TextAnchor.MiddleCenter; _turn.style.fontSize = 84; _turn.style.color = new Color(1, 0.957f, 0.855f); _turn.style.textShadow = new TextShadow { offset = new Vector2(0, 4), blurRadius = 14, color = new Color(0, 0.03f, 0.04f, 0.95f) };
            var face = Resources.Load<Font>("UI/Fonts/BigShouldersDisplay-Bold"); if (face != null) _turn.style.unityFontDefinition = new StyleFontDefinition(face); _root.Add(_turn); _laid = default;
        }

        /// <summary>Thumbs are the same size on every device, so this is laid out in real distances, held between sensible shares of the screen.</summary>
        void Lay()
        {
            var size = Vector2Int.RoundToInt(TouchInput.View); var st = SaveSystem.Data.Settings; var safe = size.x == Screen.width && size.y == Screen.height ? Screen.safeArea : new Rect(0, 0, size.x, size.y); if (size == _laid && st.TouchScale == _laidScale && st.SwapSticks == _laidSwap && safe == _laidSafe) return; _laid = size; _laidScale = st.TouchScale; _laidSwap = st.SwapSticks; _laidSafe = safe;
            float h = Mathf.Min(size.x, size.y), mm = Mathf.Max(60, Screen.dpi) / 25.4f, k = Mathf.Clamp(st.TouchScale, 0.6f, 1.5f), ring = Mathf.Clamp(9.4f * mm, h * 0.095f, h * 0.165f) * k, key = ring * 0.60f, edge = ring * 0.34f; TouchInput.Ring = ring;
            Vector2 a = new Vector2(safe.xMin + edge + ring * 1.25f, safe.yMin + edge + ring * 1.15f), b = new Vector2(safe.xMax - edge - ring * 1.25f, a.y); bool swap = st.SwapSticks; _left.Home = swap ? b : a; _right.Home = swap ? a : b; _left.Radius = _right.Radius = ring;
            // The buttons fan out on the side of the aiming thumb that faces the middle: second weapon and ability nearest, the rarer two at the ends.
            float far = ring * 1.95f; void Put(TouchInput.Button t, float deg) { float r = deg * Mathf.Deg2Rad; t.Radius = key; t.Center = _right.Home + new Vector2(Mathf.Cos(r) * (swap ? -1 : 1), Mathf.Sin(r)) * far; }
            Put(TouchInput.DeckGun, 78); Put(TouchInput.Second, 116); Put(TouchInput.Ability, 154); Put(TouchInput.Order, 192);
            TouchInput.Pause.Radius = key * 0.78f; TouchInput.Pause.Center = new Vector2(safe.xMax - edge - key, safe.yMax - edge - key);
        }

        static Vector2 ToPanel(Vector2 px) => new Vector2(px.x, TouchInput.View.y - px.y) * (UiRoot.I.Size.y / Mathf.Max(1, TouchInput.View.y));
        static float Units(float px) => px * UiRoot.I.Size.y / Mathf.Max(1, TouchInput.View.y);
        static void Place(VisualElement e, Vector2 at, float size) { e.style.left = at.x - size / 2; e.style.top = at.y - size / 2; e.style.width = e.style.height = size; }
        static VisualElement Picture(string id) { var e = new VisualElement { pickingMode = PickingMode.Ignore }; e.style.position = Position.Absolute; e.style.backgroundImage = new StyleBackground(ControlArt.Get(id)); e.style.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain); e.style.backgroundRepeat = new BackgroundRepeat(Repeat.NoRepeat, Repeat.NoRepeat); return e; }

        /// <summary>A stick: the ring it moves in and the rubber cap that rides under the thumb.</summary>
        class Knob : VisualElement
        {
            public Vector2 Home; public float Radius; Vector2 _at, _cap; float _awake, _fire; bool _set; readonly VisualElement _ring, _hot, _top;
            public Knob() { pickingMode = PickingMode.Ignore; style.position = Position.Absolute; _ring = Picture("thumb_ring"); _hot = Picture("thumb_fire"); _top = Picture("thumb_cap"); Add(_ring); Add(_hot); Add(_top); }
            public void Show(TouchInput.Thumb t, float dt, bool firing)
            {
                // Wakes at once where the thumb lands, drifts home when it lifts.
                Vector2 to = t.Active ? t.Origin : Home; if (!_set || t.Active) _at = to; else _at = Vector2.Lerp(to, _at, Mathf.Exp(-9 * dt)); _set = true; Vector2 push = t.Push * Radius; _cap = t.Active ? push : Vector2.Lerp(Vector2.zero, _cap, Mathf.Exp(-22 * dt));
                _awake = Mathf.MoveTowards(_awake, t.Active ? 1 : 0, dt * (t.Active ? 14 : 3)); _fire = Mathf.MoveTowards(_fire, firing ? 1 : 0, dt * 12); style.opacity = Mathf.Lerp(0.62f, 1, _awake);
                var c = ToPanel(_at); float r = Units(Radius); var k = new Vector2(_cap.x, -_cap.y) * (r / Mathf.Max(1, Radius)); Place(_ring, c, r * 2.5f); Place(_hot, c, r * 2.5f); _hot.style.opacity = _fire; Place(_top, c + k, r * 1.42f);
            }
        }

        /// <summary>One of the controller's buttons under a thumb.</summary>
        class Key : VisualElement
        {
            readonly TouchInput.Button _b; readonly VisualElement _pic; readonly Dial _dial; float _in, _press, _ready = 1, _flash; readonly Label _count;
            public Key(TouchInput.Button b)
            {
                _b = b; pickingMode = PickingMode.Ignore; style.position = Position.Absolute; _dial = new Dial(); Add(_dial); _pic = Picture(b == TouchInput.Second ? "pad_lt" : b == TouchInput.Ability ? "pad_a" : b == TouchInput.DeckGun ? "pad_x" : b == TouchInput.Order ? "pad_y" : "pad_menu"); Add(_pic);
                if (b == TouchInput.DeckGun) { _count = new Label { pickingMode = PickingMode.Ignore }; _count.style.position = Position.Absolute; _count.style.color = new Color(1, 0.78f, 0.36f); _count.style.textShadow = new TextShadow { offset = new Vector2(0, 2), blurRadius = 8, color = new Color(0, 0.03f, 0.04f, 1) }; var f = Resources.Load<Font>("UI/Fonts/BigShouldersDisplay-Bold"); if (f != null) _count.style.unityFontDefinition = new StyleFontDefinition(f); _count.style.unityTextAlign = TextAnchor.MiddleCenter; Add(_count); }
            }
            int _shown = -1;
            public void Show(float dt)
            {
                _in = Mathf.MoveTowards(_in, _b.Usable ? 1 : 0, dt * 6); bool on = _in > 0; style.display = on ? DisplayStyle.Flex : DisplayStyle.None; if (!on) return; _press = Mathf.MoveTowards(_press, _b.Held ? 1 : 0, dt * (_b.Held ? 20 : 8));
                var u = SquadController.I != null ? SquadController.I.Active : null; float ready = u == null ? 1 : _b == TouchInput.Ability ? (u.AbilityReadyIn <= 0 ? 1 : u.AbilityReady01) : _b == TouchInput.Second ? u.SecondaryReady01 : 1; if (ready >= 1 && _ready < 1) _flash = 1; _ready = ready; _flash = Mathf.MoveTowards(_flash, 0, dt * 2.5f);
                var c = ToPanel(_b.Center); float r = Units(_b.Radius), grow = _in * (1 - 0.13f * _press + 0.16f * _flash); Place(_pic, c, r * 2.25f * grow); Place(_dial, c, r * 2.75f * _in); _dial.Set(ready, _flash); style.opacity = _b == TouchInput.Pause ? 0.85f : 1;
                _pic.style.unityBackgroundImageTintColor = ready < 1 ? new Color(0.50f, 0.52f, 0.54f) : _b.Held ? new Color(1, 0.86f, 0.62f) : Color.white;
                if (_count != null) { int n = SquadController.I != null ? SquadController.I.DeckGunCharges : 0; if (n != _shown) { _shown = n; _count.text = n.ToString(); } _count.style.fontSize = r * 0.9f; _count.style.left = c.x + r * 0.55f; _count.style.top = c.y - r * 1.5f; _count.style.width = r; _count.style.height = r; }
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
