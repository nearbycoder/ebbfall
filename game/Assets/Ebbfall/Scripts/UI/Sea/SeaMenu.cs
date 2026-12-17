using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Anything that can be chosen. Keyboard, gamepad and mouse share one highlight: pointing at an item focuses it, so there is never a hovered thing
    /// and a focused thing at the same time. Put words or objects inside and react in OnHot, or use the HotChanged event.
    /// </summary>
    public class SeaItem : VisualElement
    {
        public Action Act; public event Action<bool> HotChanged; public string ClickSound = "ui_click"; public bool Hot { get; private set; } static Vector2 _last;
        public SeaItem(Action act, params VisualElement[] inside)
        {
            Act = act; focusable = true; tabIndex = 0; style.flexShrink = 0; foreach (var e in inside) Add(e); this.AddManipulator(new Clickable(Fire));
            RegisterCallback<NavigationSubmitEvent>(e => { Fire(); e.StopPropagation(); }); RegisterCallback<FocusEvent>(_ => Set(true)); RegisterCallback<BlurEvent>(_ => Set(false));
            // Only a pointer that really moved may take the highlight: a page sliding under a resting mouse must not.
            RegisterCallback<PointerMoveEvent>(e => Point(e.position)); RegisterCallback<PointerEnterEvent>(e => Point(e.position));
            RegisterCallback<NavigationMoveEvent>(e => { if (e.direction < NavigationMoveEvent.Direction.Left || e.direction > NavigationMoveEvent.Direction.Down) return; if (!Steer(e.direction)) SeaFocus.Move(this, e.direction); e.StopPropagation(); focusController?.IgnoreEvent(e); });
        }
        /// <summary>An arrow or stick push while this is chosen. Return true to keep it, for sliders and switches; otherwise the highlight moves on.</summary>
        protected virtual bool Steer(NavigationMoveEvent.Direction d) => false;
        void Point(Vector2 at) { if ((at - _last).sqrMagnitude < 4) return; _last = at; if (enabledInHierarchy && focusController?.focusedElement != this) Focus(); }
        void Set(bool on) { if (Hot == on) return; Hot = on; if (on) { UiRoot.FocusSound(); GetFirstAncestorOfType<ScrollView>()?.ScrollTo(this); } OnHot(on); HotChanged?.Invoke(on); }
        protected virtual void OnHot(bool on) { }
        /// <summary>Choose it, as if it was clicked.</summary>
        public void Fire() { if (!enabledInHierarchy || panel == null) return; if (ClickSound != null) AudioDirector.PlayUi(ClickSound); Act?.Invoke(); }
    }

    /// <summary>
    /// Where the highlight goes for an arrow, d-pad or stick push: the nearest thing that really lies that way, straight ahead before sideways, and round
    /// to the other end at the foot of a list. The toolkit's own search skips rows that touch each other. It stays inside the front screen.
    /// </summary>
    public static class SeaFocus
    {
        static readonly List<VisualElement> Found = new List<VisualElement>();
        public static void Move(VisualElement from, NavigationMoveEvent.Direction way)
        {
            var screen = UiRoot.I != null ? UiRoot.I.Front : null; if (screen == null) return; Found.Clear(); Walk(screen.Root, from); bool upright = way == NavigationMoveEvent.Direction.Up || way == NavigationMoveEvent.Direction.Down, back = way == NavigationMoveEvent.Direction.Up || way == NavigationMoveEvent.Direction.Left;
            Rect a = from.worldBound; VisualElement best = null, round = null; float score = float.MaxValue, far = float.MaxValue;
            foreach (var e in Found)
            {
                Rect b = e.worldBound; float ahead, aside; bool there;
                if (upright) { ahead = back ? a.center.y - b.center.y : b.center.y - a.center.y; aside = Mathf.Max(0, Mathf.Max(a.xMin - b.xMax, b.xMin - a.xMax)); there = ahead > a.height * 0.25f; }
                else { ahead = back ? a.xMin - b.center.x : b.center.x - a.xMax; aside = Mathf.Max(0, Mathf.Max(a.yMin - b.yMax, b.yMin - a.yMax)); there = ahead > 0 && (back ? b.xMax < a.center.x : b.xMin > a.center.x); }
                if (there) { float s = Mathf.Abs(ahead) + aside * 2.5f; if (s < score) { score = s; best = e; } } else if (upright) { float s = ahead + aside * 2.5f; if (s < far) { far = s; round = e; } }
            }
            Found.Clear(); (best ?? round)?.Focus();
        }
        static void Walk(VisualElement e, VisualElement not) { if (e.resolvedStyle.display == DisplayStyle.None || e.resolvedStyle.visibility == Visibility.Hidden || !e.enabledInHierarchy) return; if (e != not && e.focusable && e.tabIndex >= 0 && !(e is ScrollView) && e.worldBound.width > 1) Found.Add(e); for (int i = 0; i < e.hierarchy.childCount; i++) Walk(e.hierarchy[i], not); }
    }

    /// <summary>
    /// The sea menu: big painted words down the screen, and the waterline is the cursor. Give it a SeaTide that covers the same screen and it moves the
    /// water to just under the chosen word, floats the buoy beside it, and lets the rest glow under water.
    /// </summary>
    public class SeaMenu : VisualElement
    {
        sealed class Entry : SeaItem { public SeaWord Word; public SeaWord Note; public Entry(Action a) : base(a) { } }
        readonly List<Entry> _items = new List<Entry>(); readonly SeaTide _tide; readonly Buoy _buoy; readonly float _size, _row; int _sel = -1; float _rise; readonly Clock _clock; bool _first = true;
        sealed class Clock : SeaThing { public SeaMenu Of; protected override bool Step(float dt) { Of.Run(dt); return false; } protected override void Paint(SeaPen pen) { } }
        /// <summary>Index of the chosen item.</summary>
        public int Selected => _sel; public event Action<int> Changed; public SeaItem First => _items.Count > 0 ? _items[0] : null; public SeaItem Item(int i) => _items[i]; public int Count => _items.Count;
        /// <summary>Add the buoy to the screen after the menu so it floats over the words.</summary>
        public Buoy Buoy => _buoy;
        public SeaMenu(SeaTide tide, float size = 84, float row = 106, bool buoy = true) { _tide = tide; _size = size; _row = row; pickingMode = PickingMode.Ignore; if (buoy) _buoy = new Buoy(); _clock = new Clock { Of = this }; Add(_clock); }

        /// <summary>note: a short line painted beside the word while it is chosen.</summary>
        public SeaItem Add(string text, Action act, string note = null)
        {
            var e = new Entry(act); e.style.height = _row; e.style.flexDirection = FlexDirection.Row; e.style.alignItems = Align.Center; e.style.alignSelf = Align.FlexStart; e.style.paddingRight = 60; e.style.paddingLeft = 4; e.Word = new SeaWord(text, _size) { Wet = true }; e.Add(e.Word);
            if (note != null) { e.Note = new SeaWord(note, _size * 0.46f, SeaPaint.Cream, SeaFace.Plain) { Wet = true }; e.Note.style.position = Position.Absolute; e.Note.style.opacity = 0; Add(e.Note); } int i = _items.Count; _items.Add(e); e.HotChanged += on => { e.Word.Lit = on; if (on) Choose(i); }; e.Word.style.opacity = 0; Add(e); return e;
        }
        /// <summary>Let go of the water, so a page can drown itself on the way out.</summary>
        public void Release() => _held = false; bool _held = true;
        /// <summary>Take the water again, after another page has had it.</summary>
        public void Hold() => _held = true;
        void Choose(int i) { if (_sel == i) return; bool first = _sel < 0; _sel = i; if (!first) { _tide?.Splash(22); _buoy?.Knock((UnityEngine.Random.value - 0.5f) * 1.6f); if (_tide != null) AudioDirector.PlayUi("splash_small", 0.35f); } Changed?.Invoke(i); }
        /// <summary>Width the buoy has to clear: the chosen word and the one just under water, which it would otherwise hide.</summary>
        float Beside() => Mathf.Max(_items[_sel].Word.TextWidth, _sel + 1 < _items.Count ? _items[_sel + 1].Word.TextWidth : 0);
        void Run(float dt)
        {
            _rise += dt; if (_first && _items.Count > 0 && _items[0].layout.height > 1) { _first = false; if (_sel < 0) _sel = 0; }
            for (int i = 0; i < _items.Count; i++)
            {
                var e = _items[i]; float t = Mathf.Clamp01((_rise - 0.25f - i * 0.07f) * 2.4f); if (e.Word.resolvedStyle.opacity != t || t < 1) { e.Word.style.opacity = t; Ui.Move(e.Word, -36 * (1 - t) * (1 - t), 0); }
                if (e.Note == null) continue; float o = e.Note.resolvedStyle.opacity, w = Sea.Ease(o, i == _sel ? 1 : 0, 0.12f, dt); if (Mathf.Abs(w - o) > 0.002f) e.Note.style.opacity = w; var r = e.layout; float nx = r.x + (_buoy != null && i == _sel ? Beside() + 210 : e.Word.TextWidth + 60), ny = r.y + r.height * 0.5f - e.Note.TextHeight * 0.5f - 6; if (Mathf.Abs(e.Note.layout.x - nx) > 0.5f || Mathf.Abs(e.Note.layout.y - ny) > 0.5f) { e.Note.style.left = nx; e.Note.style.top = ny; }
            }
            if (!_held || UiRoot.I != null && UiRoot.I.Washing || _sel < 0 || _sel >= _items.Count || _tide == null || _tide.panel == null) return; var s = _items[_sel]; if (!(s.layout.height > 1)) return; var b = s.worldBound; float y = _tide.WorldToLocal(new Vector2(b.x, b.yMax)).y - _row * 0.5f + _size * 0.63f; _tide.LevelY = y; if (_buoy != null) _buoy.X = _tide.WorldToLocal(new Vector2(b.x, b.y)).x - UiRoot.I.Edge.x + Beside() + 100;
        }
    }
}
