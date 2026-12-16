using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The picture of a control, for the device in use, that swaps itself when the player picks up something else.
    /// <code>row.Add(new ControlGlyph(PlayerAction.Ability, 56));</code>
    /// </summary>
    public class ControlGlyph : VisualElement
    {
        readonly InputDeviceKind? _only; string _id; float _size; PlayerAction _action; bool _held; IVisualElementScheduledItem _pulse;
        /// <param name="size">Height in interface units; wide keys are wider. 44 is the smallest that still reads.</param>
        /// <param name="only">Always show this device's control, for the settings page.</param>
        public ControlGlyph(PlayerAction action, float size = 56, InputDeviceKind? only = null) : this(size) { _action = action; _only = only; Redraw(); }
        /// <summary>One fixed picture by name, such as "pad_rt".</summary>
        public ControlGlyph(string id, float size = 56) : this(size) { _id = id; Redraw(); }
        ControlGlyph(float size)
        {
            _size = size; pickingMode = PickingMode.Ignore; AddToClassList("control-glyph"); style.flexShrink = 0; style.backgroundSize = new BackgroundSize(BackgroundSizeType.Contain); style.backgroundRepeat = new BackgroundRepeat(Repeat.NoRepeat, Repeat.NoRepeat);
            style.transitionProperty = new StyleList<StylePropertyName>(new System.Collections.Generic.List<StylePropertyName> { "scale", "-unity-background-image-tint-color" }); style.transitionDuration = new StyleList<TimeValue>(new System.Collections.Generic.List<TimeValue> { new TimeValue(90, TimeUnit.Millisecond) });
            RegisterCallback<AttachToPanelEvent>(_ => { ControlArt.Changed -= Redraw; ControlArt.Changed += Redraw; Redraw(); }); RegisterCallback<DetachFromPanelEvent>(_ => ControlArt.Changed -= Redraw);
        }
        public PlayerAction Action { get => _action; set { if (_action == value && _id == null) return; _action = value; _id = null; Redraw(); } }
        public float Size { get => _size; set { _size = value; Redraw(); } }
        /// <summary>Pressed in.</summary>
        public bool Held { get => _held; set { if (_held == value) return; _held = value; Settle(); } }
        /// <summary>One bounce, to draw the eye.</summary>
        public void Pulse() { style.scale = new Scale(Vector2.one * 1.28f); _pulse?.Pause(); _pulse = schedule.Execute(Settle); _pulse.ExecuteLater(120); }
        void Settle() { style.scale = new Scale(Vector2.one * (_held ? 0.86f : 1)); style.unityBackgroundImageTintColor = _held ? new Color(1, 0.86f, 0.62f) : Color.white; }
        void Redraw() { var s = _id != null ? ControlArt.Get(_id) : _only.HasValue ? ControlArt.Get(_action, _only.Value) : ControlArt.Get(_action); style.backgroundImage = new StyleBackground(s); style.height = _size; style.width = _size * s.rect.width / s.rect.height; }
    }
}
