using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>One full-screen page or overlay. The tree is rebuilt every time it opens, so it always reflects current data.</summary>
    public abstract class UiScreen
    {
        public readonly VisualElement Root = new VisualElement();
        protected static SaveData Save => SaveSystem.Data;
        protected static UiRoot Host => UiRoot.I;
        /// <summary>Focused when the page opens or when the player first touches a key or pad.</summary>
        public VisualElement FirstFocus;
        public bool Open { get; private set; }

        public void Enter() { Root.Clear(); FirstFocus = null; Open = true; Build(); Ui.Show(Root, true); }
        public void Exit() { if (!Open) return; Open = false; Closed(); Ui.Show(Root, false); Root.Clear(); Water = null; }
        protected UiScreen() => Root.AddToClassList("layer");
        protected abstract void Build();
        protected virtual void Closed() { }
        public virtual void Tick(float dt) { }
        /// <summary>Escape / B. Return true when handled.</summary>
        public virtual bool Back() => false;
        /// <summary>
        /// The sea of this page, if it has one. Set it in Build. A page opened on top finds it in Below.Water and moves that instead of bringing a second
        /// one, and the wave between pages rises out of it.
        /// </summary>
        public SeaTide Water { get; protected set; }
        /// <summary>The page this one was opened on, for overlays.</summary>
        public UiScreen Below { get; internal set; }
        /// <summary>For overlays: the sea of the page below, or a new one over whatever is there. Level, waves and the rest are yours until you close.</summary>
        protected SeaTide Borrow()
        {
            if (Below != null && Below.Water != null && Below.Water.panel != null) return Water = Below.Water; Water = new SeaTide { Dim = 0.5f }; Water.Jump(-0.06f); Root.Add(Water); return Water;
        }
        /// <summary>Did this overlay bring its own sea?</summary>
        protected bool OwnWater => Water != null && (Below == null || Below.Water != Water);
        /// <summary>Build the page again where it is, after the window has changed, with the highlight on the same thing.</summary>
        protected void Rebuild()
        {
            int at = -1, n = 0; var f = Root.focusController?.focusedElement as VisualElement; if (f != null && Root.Contains(f)) Root.Query<SeaItem>().ForEach(e => { if (e == f) at = n; n++; });
            Again = true; Closed(); Root.Clear(); Water = null; FirstFocus = null; Build(); Again = false; if (at >= 0) { var all = Root.Query<SeaItem>().ToList(); if (at < all.Count) Host.Focus(all[at]); } if (Host.Front != this) Covered(true);
        }
        /// <summary>True while Build runs a second time for a new window size: things should simply be there instead of arriving.</summary>
        protected bool Again { get; private set; }
        /// <summary>Choose whatever is highlighted, for a Select pair that is clicked.</summary>
        protected void Choose() { if (Root.focusController?.focusedElement is SeaItem i && Root.Contains(i)) i.Fire(); else if (FirstFocus is SeaItem f) Host.Focus(f); }
        /// <summary>Another page has been opened on this one, or has gone again: take the words out of its way and put them back.</summary>
        protected internal virtual void Covered(bool on) { }
        /// <summary>The window or the interface size changed. Pages that place things by hand rebuild here.</summary>
        protected internal virtual void Resized() { }
        /// <summary>An overlay is closing. Return the seconds its water needs to run off; it stays on screen that long, out of reach of the player.</summary>
        protected internal virtual float Drain() => 0;
        /// <summary>False for a page that arrives by itself, without the wave.</summary>
        public virtual bool Washed => true;

        /// <summary>Enter / A while nothing on the page has focus, or a click on empty paper.</summary>
        public virtual void Advance() { }

        /// <summary>
        /// The two or three controls of a page along its foot: the picture of the button and a painted word. Each pair can be clicked and tapped, so touch
        /// players always have a way back. Leave act out for a pair that only explains.
        /// </summary>
        protected internal static SeaHints Hints(params (PlayerAction key, string what, Action act)[] items) => new SeaHints(items);
    }

    /// <summary>Controls along the foot of a page. See UiScreen.Hints.</summary>
    public class SeaHints : VisualElement
    {
        sealed class Pair : VisualElement { public PlayerAction Key; public SeaWord Word; public ControlGlyph Glyph; public bool Acts; }
        readonly Pair[] _p;
        public SeaHints((PlayerAction key, string what, Action act)[] items, float size = 40)
        {
            pickingMode = PickingMode.Ignore; style.position = Position.Absolute; style.right = 44; style.bottom = 18; style.flexDirection = FlexDirection.Row; style.alignItems = Align.Center; _p = new Pair[items.Length];
            for (int i = 0; i < items.Length; i++)
            {
                var it = items[i]; var e = _p[i] = new Pair { Key = it.key, Acts = it.act != null, Word = new SeaWord(it.what, size), Glyph = new ControlGlyph(it.key, 56) }; e.style.flexDirection = FlexDirection.Row; e.style.alignItems = Align.Center; e.style.height = 88; e.style.paddingLeft = e.style.paddingRight = 16; e.Word.style.marginLeft = 14; e.Add(e.Glyph); e.Add(e.Word); Add(e);
                if (it.act == null) { e.pickingMode = PickingMode.Ignore; continue; } e.RegisterCallback<PointerEnterEvent>(_ => e.Word.Lit = true); e.RegisterCallback<PointerLeaveEvent>(_ => e.Word.Lit = false); e.AddManipulator(new Clickable(() => { e.Glyph.Pulse(); AudioDirector.PlayUi(it.key == PlayerAction.Back ? "ui_back" : "ui_click"); it.act(); }));
            }
            RegisterCallback<AttachToPanelEvent>(_ => { ControlArt.Changed += Sort; Sort(); }); RegisterCallback<DetachFromPanelEvent>(_ => ControlArt.Changed -= Sort);
        }
        /// <summary>Change the word of a pair.</summary>
        public void Say(int i, string what) => _p[i].Word.Text = what;
        public void Show(int i, bool on) { _p[i].userData = on ? null : this; Sort(); }
        /// <summary>On a touch screen one taps the thing itself, so a picture of a finger beside "Select" says nothing.</summary>
        void Sort() { bool thumb = PlayerInput.UsingTouch; style.bottom = thumb ? 0 : 18;      /* a taller pair for a thumb, the words at the same height */ foreach (var e in _p) { e.style.height = thumb ? 124 : 88; e.style.paddingLeft = e.style.paddingRight = thumb ? 26 : 16; Ui.Show(e.Glyph, !thumb); Ui.Show(e, e.userData == null && !(PlayerInput.UsingTouch && (e.Key == PlayerAction.Confirm || !e.Acts))); } }
    }
}
