using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>One full-screen page or overlay. The tree is rebuilt every time it opens, so it always reflects current data.</summary>
    public abstract class UiScreen
    {
        public readonly VisualElement Root = Ui.El("screen");
        protected static SaveData Save => SaveSystem.Data;
        protected static UiRoot Host => UiRoot.I;
        /// <summary>Focused when the page opens or when the player first touches a key or pad.</summary>
        public VisualElement FirstFocus;
        public bool Open { get; private set; }

        public void Enter() { Root.Clear(); FirstFocus = null; Open = true; Build(); Ui.Show(Root, true); Root.Query<UiKey>().ForEach(k => k.Refresh()); }
        public void Exit() { if (!Open) return; Open = false; Closed(); Ui.Show(Root, false); Root.Clear(); }
        protected abstract void Build();
        protected virtual void Closed() { }
        public virtual void Tick(float dt) { }
        /// <summary>Escape / B. Return true when handled.</summary>
        public virtual bool Back() => false;
        /// <summary>Enter / A while nothing on the page has focus, or a click on empty paper.</summary>
        public virtual void Advance() { }

        /// <summary>Dark sea-bed backdrop with slowly drifting contour lines, shared by the plain pages.</summary>
        protected VisualElement SeaBed(float lineAlpha = 0.16f)
        {
            var bg = Ui.Layer("seabed"); _contours = Ui.Picture(Ui.Tex("UI/Tex/contours"), "contours"); _contours.style.unityBackgroundImageTintColor = Ui.Alpha(Palette.Foam, lineAlpha); _contours.usageHints = UsageHints.DynamicTransform; bg.Add(_contours); return bg;
        }
        VisualElement _contours; float _drift;
        protected void DriftSeaBed(float dt) { if (_contours == null) return; _drift += dt; Ui.Move(_contours, -60 + Mathf.Sin(_drift * 0.05f) * 60, -40 + Mathf.Cos(_drift * 0.037f) * 40); }

        protected static VisualElement Heading(string over, string title, string cls = null) => Ui.El("heading " + cls, Ui.Text(over, "over"), Ui.Text(title, "title"));
        /// <summary>Key prompts along the bottom of a page.</summary>
        protected static VisualElement Prompts(params (string kb, string pad, string what)[] items) => PromptsAs(null, items);
        protected static VisualElement PromptsAs(string cls, params (string kb, string pad, string what)[] items)
        {
            var r = Ui.El("prompts " + cls); r.pickingMode = PickingMode.Ignore; foreach (var i in items) r.Add(Ui.El("prompt", new UiKey(i.kb, i.pad), Ui.Text(i.what, "prompt-text"))); Ui.IgnorePicking(r); return r;
        }
    }
}
