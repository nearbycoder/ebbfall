using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Character bust on a flat colour with a halftone. Falls back to initials.</summary>
    public class UiPortrait : VisualElement
    {
        readonly VisualElement _img, _tone; readonly Label _initial; string _id;
        public UiPortrait(string cls = null)
        {
            Ui.With(this, "portrait " + cls); pickingMode = PickingMode.Ignore; _tone = Ui.Layer("portrait-tone"); Add(_tone); _initial = Ui.Text("", "portrait-initial"); Add(_initial); _img = Ui.Layer("portrait-img"); Add(_img);
        }
        public void Set(string id)
        {
            if (_id == id) return; _id = id; var c = CharacterCatalog.Get(id); var t = Ui.Portrait(id); style.backgroundColor = Color.Lerp(c.Color, Palette.Ink, 0.12f);
            _img.style.backgroundImage = t != null ? new StyleBackground(t) : new StyleBackground(StyleKeyword.None); var n = c.Name; int sp = n.LastIndexOf(' '); _initial.text = t != null ? "" : sp > 0 ? n.Substring(0, 1) + n[sp + 1] : n.Substring(0, 1);
        }
    }

    /// <summary>Radio conversation stepped by the player: portrait, name, typed line. Used in briefings and debriefs.</summary>
    public class UiDialogue : VisualElement
    {
        readonly UiPortrait _portrait = new UiPortrait(); readonly Label _name, _role, _count; readonly UiTyped _line = new UiTyped("say"); readonly VisualElement _next, _tab; readonly UiSheet _sheet; List<DialogueLine> _lines; int _i = -1; float _wait, _blip;
        public event Action Finished; public bool Done { get; private set; }
        public UiDialogue(string cls = null)
        {
            Ui.With(this, "dialogue " + cls); focusable = true; tabIndex = 0; var sheet = _sheet = UiSheet.Ink("dialogue-sheet", 0.96f); Edge(false); Add(sheet);
            _name = Ui.Text("", "say-name"); _role = Ui.Text("", "say-role"); _count = Ui.Text("", "say-count"); _tab = Ui.El("say-tab", _name); _next = Ui.El("say-next", new UiKey("Enter", "A"), Ui.Text("Go on", "prompt-text"));
            sheet.Add(_portrait); sheet.Add(Ui.El("say-body", Ui.El("say-head", _tab, _role, Ui.Grow(), _count), _line, _next)); RegisterCallback<ClickEvent>(_ => Advance());
            RegisterCallback<NavigationSubmitEvent>(e => { Advance(); e.StopPropagation(); }); RegisterCallback<FocusEvent>(_ => Edge(true)); RegisterCallback<BlurEvent>(_ => Edge(false));
        }
        void Edge(bool on) { _sheet.Line = on ? Palette.Brass : Ui.Alpha(Palette.Bone, 0.35f); _sheet.LineWidth = on ? 4 : 2; _sheet.MarkDirtyRepaint(); }
        public void Play(List<DialogueLine> lines) { _lines = lines; _i = -1; Done = false; Ui.Show(this, lines != null && lines.Count > 0); if (lines == null || lines.Count == 0) { Done = true; return; } Step(); }
        void Step()
        {
            if (_i + 1 >= _lines.Count) { if (!Done) { Done = true; _next.style.opacity = 0; focusable = false; Finished?.Invoke(); } return; }
            _i++; var l = _lines[_i]; var c = CharacterCatalog.Get(l.Speaker); bool other = _i == 0 || _lines[_i - 1].Speaker != l.Speaker; _portrait.Set(l.Speaker); _name.text = c.Name; _role.text = c.Role; _tab.style.backgroundColor = c.Color;
            _name.style.color = c.Color.grayscale > 0.5f ? Palette.Ink : Palette.Salt; _count.text = $"{_i + 1}/{_lines.Count}"; _line.Type(l.Text); _wait = 0; AudioDirector.Voice(l.Speaker, l.Text, Mathf.Min(l.Seconds, l.Text.Length / 40f));
            if (other) UiMotion.Play(_portrait, 0, 0.3f, t => { _portrait.style.opacity = Mathf.Clamp01(t * 2); Ui.Move(_portrait, -24 * (1 - UiMotion.Out(t)), 0); });
        }
        /// <summary>Finish typing, or move on.</summary>
        public void Advance() { if (Done || _lines == null) return; if (!_line.Done) { _line.Finish(); return; } AudioDirector.PlayUi(Ui.Tick); Step(); }
        public void Tick(float dt)
        {
            if (_lines == null || _i < 0) return; _line.Tick(dt); if (Done || !_line.Done) { if (!Done) _next.style.opacity = 0; return; }
            _blip += dt; _next.style.opacity = 0.65f + 0.35f * Mathf.Sin(_blip * 4); _wait += dt; if (_wait > 2.2f + _lines[_i].Text.Length * 0.025f) Step();
        }
    }

    /// <summary>Full-screen story panels: slow pan across the print, typed caption on a paper strip.</summary>
    public class UiStoryPlayer : VisualElement
    {
        readonly List<StoryPanel> _panels; readonly Action _done; readonly VisualElement _stage, _pips; readonly UiTyped _cap = new UiTyped("caption"); readonly UiSheet _strip; VisualElement _img; int _i = -1; float _t, _hold; bool _over; public float ExtraHold;
        static readonly Vector4[] Pans = { new Vector4(-26, 8, 22, -10), new Vector4(24, -8, -24, 8), new Vector4(0, 18, 0, -20), new Vector4(-20, -12, 22, 12) };
        public UiStoryPlayer(List<StoryPanel> panels, Action done, string skip = "Skip")
        {
            _panels = panels; _done = done; focusable = true; Ui.With(this, "story"); _stage = Ui.Layer(); Add(_stage); Add(Ui.Layer("story-shade")); _pips = Ui.El("pips"); _strip = UiSheet.Paper("caption-strip", SheetEdge.Left); _strip.Add(_cap); _strip.Add(Ui.El("caption-foot", _pips, Ui.Grow(), new UiKey("Enter", "A"), Ui.Text("Next", "prompt-text"), Ui.Space(22), new UiKey("Esc", "B"), Ui.Text(skip, "prompt-text"))); Add(_strip);
            for (int k = 0; k < panels.Count; k++) _pips.Add(Ui.El("pip")); RegisterCallback<ClickEvent>(_ => Advance()); RegisterCallback<NavigationSubmitEvent>(e => { Advance(); e.StopPropagation(); }); Next();
        }
        void Next()
        {
            if (_over) return; if (_i + 1 >= _panels.Count) { End(); return; }
            _i++; _t = _hold = 0; var p = _panels[_i]; var tex = Ui.Story(p.Image); var old = _img; _img = Ui.Picture(tex, "story-img"); _img.usageHints = UsageHints.DynamicTransform; if (tex == null) _img.Add(Blank(_i)); _stage.Add(_img);
            UiMotion.Fade(_img, 0, 1, _i == 0 ? 0.8f : 0.6f, 0, () => old?.RemoveFromHierarchy()); _cap.Type(p.Caption, 38); if (_i == 0) UiMotion.In(_strip, 0, 60, 0.35f, 0.5f); else AudioDirector.PlayUi(Ui.Page);
            for (int k = 0; k < _pips.childCount; k++) _pips[k].EnableInClassList("on", k <= _i);
        }
        /// <summary>Printed stand-in for a panel whose art is not present.</summary>
        static VisualElement Blank(int i) { var b = Ui.Layer("seabed"); var c = Ui.Picture(Ui.Tex("UI/Tex/contours"), "contours"); c.style.unityBackgroundImageTintColor = Ui.Alpha(i % 2 == 0 ? Palette.Brass : Palette.Foam, 0.4f); b.Add(c); var t = new UiTide("story-tide"); t.Tick(i); b.Add(t); return b; }
        public void Advance() { if (_over) return; if (!_cap.Done) { _cap.Finish(); return; } Next(); }
        public void End() { if (_over) return; _over = true; _done?.Invoke(); }
        public void Tick(float dt)
        {
            if (_over) return; _t += dt; _cap.Tick(dt); var v = Pans[_i % Pans.Length]; float k = Mathf.SmoothStep(0, 1, Mathf.Clamp01(_t / 14f)); Ui.Move(_img, Mathf.Lerp(v.x, v.z, k), Mathf.Lerp(v.y, v.w, k)); float z = 1.07f + 0.035f * k; Ui.Scale(_img, z, z);
            if (_cap.Done) { _hold += dt; if (_hold > 3.2f + ExtraHold + _panels[_i].Caption.Length * 0.03f) Next(); }
        }
    }
}
