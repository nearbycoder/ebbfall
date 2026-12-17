using System;
using System.Collections;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// One short control hint at a time, painted beside the rig: a picture of the control, what it does in cream. Appears once, goes when done.
    /// <code>yield return Hint.Show(PlayerAction.Primary, "shoot", () => drum.Destroyed, 20);   // or Run(Hint.Show(...)) to carry on meanwhile</code>
    /// The glyph follows the device in use. If the HUD subscribes to GameEvents.HintChanged it draws the hint and this stays out of its way.
    /// </summary>
    public class Hint : MonoBehaviour
    {
        const float Tall = 1.7f; static Hint _i; static int _ticket; PlayerAction? _action; string _words, _laid; TextMesh _text; MeshRenderer _tr; SpriteRenderer _pic; float _a, _age; bool _leaving;
        /// <param name="done">True once the player has done it.</param>
        /// <param name="giveUp">Seconds before it leaves by itself.</param>
        /// <param name="delay">Wait this long first: people who already know never see it.</param>
        public static IEnumerator Show(PlayerAction action, string words, Func<bool> done, float giveUp = 14, float delay = 0)
        {
            for (float t = 0; t < delay; t += Time.deltaTime) { if (done != null && done()) yield break; yield return null; }
            int mine = ++_ticket; Put(action, words); for (float t = 0; t < giveUp && mine == _ticket; t += Time.deltaTime) { if (done != null && done()) break; yield return null; } if (mine == _ticket) Clear();
        }
        /// <summary>"Take the Lamprey", with the button of whichever place on the rope the player hung it. Goes when it is being driven; says nothing once it is lost or if it was never brought.</summary>
        public static IEnumerator Take(string rig, Func<bool> done = null, float giveUp = 9999, float delay = 0, string words = null)
        {
            int Slot() { var s = SquadController.I; if (s != null) for (int i = 0; i < s.Roster.Count && i < 4; i++) { var u = s.InSlot(i); if (u != null && u.Def.Id == rig) return u == s.Active ? -1 : i; } return -1; }
            int at = Slot(); if (at >= 0) yield return Show(PlayerAction.Slot1 + at, words ?? "take the " + UnitCatalog.Get(rig).Name, () => Slot() < 0 || done != null && done(), giveUp, delay);
        }
        public static void Clear() { GameEvents.RaiseHintChanged(null, null); if (_i != null) _i._leaving = true; }
        static void Put(PlayerAction a, string words)
        {
            GameEvents.RaiseHintChanged(a, words); if (GameEvents.HintHandled || World.I == null) return; if (_i == null) { _i = new GameObject("Hint").AddComponent<Hint>(); _i.transform.SetParent(World.I.transform, false); _i._pic = Proc.Renderer("control", _i.transform, ControlArt.Get(a), Proc.Unlit, Layers.Overlay, -46); _i._text = Painted.Text(_i.transform, "", 0.86f, new Color(1, 0.957f, 0.855f), "BarlowCondensed-Bold", TextAnchor.MiddleLeft); _i._tr = _i._text.GetComponent<MeshRenderer>(); }
            _i._action = a; _i._words = words; _i._laid = null; _i._age = 0; _i._leaving = false;
        }
        void OnDestroy() { if (_i == this) _i = null; }
        void LateUpdate()
        {
            var u = SquadController.I != null ? SquadController.I.Active : null; bool show = !_leaving && u != null && SquadController.I.InputEnabled; _a = Mathf.MoveTowards(_a, show ? 1 : 0, Time.deltaTime * 5); if (_action.HasValue) { var g = ControlArt.Get(_action.Value); if (g != _pic.sprite || _laid != _words) { _pic.sprite = g; _laid = _text.text = _words; Lay(); } }
            if (u != null) transform.position = new Vector3(u.Position.x, u.Position.y - u.Def.Radius - 1.55f - (1 - _a) * 0.4f, 0); Painted.Fade(_text, _a); var c = _pic.color; c.a = _a; _pic.color = c;
            // Two presses, then rest: enough to say "push this", not enough to nag.
            _age += Time.deltaTime; float beat = Mathf.Repeat(_age, 2.4f); _pic.transform.localScale = Vector3.one * Tall * (1 - 0.12f * (Mathf.Exp(-Mathf.Pow((beat - 0.35f) * 11, 2)) + Mathf.Exp(-Mathf.Pow((beat - 0.75f) * 11, 2))));
        }
        /// <summary>Centre the pair under the rig.</summary>
        void Lay()
        {
            float k = Tall * _pic.sprite.rect.width / _pic.sprite.rect.height, t = _tr.bounds.size.x, gap = 0.12f, x = -(k + t + gap) * 0.5f; _pic.transform.localPosition = new Vector3(x + k * 0.5f, 0, 0); _text.transform.localPosition = new Vector3(x + k + gap, 0, 0);
        }
    }

    /// <summary>Words on the battlefield in the game's own type, with the soft dark edge that keeps them readable on salt.</summary>
    public static class Painted
    {
        static readonly System.Collections.Generic.Dictionary<string, (Font, Material)> _fonts = new System.Collections.Generic.Dictionary<string, (Font, Material)>(); static bool _hooked;
        /// <param name="height">Height of a capital letter in world units, roughly.</param>
        public static TextMesh Text(Transform parent, string text, float height, Color color, string font = "BigShouldersDisplay-Bold", TextAnchor anchor = TextAnchor.MiddleCenter, string layer = Layers.Overlay, int order = -40)
        {
            if (!_fonts.TryGetValue(font, out var f) || f.Item1 == null || f.Item2 == null)
            {
                var face = Resources.Load<Font>("UI/Fonts/" + font); if (face == null) face = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf"); f = (face, new Material(Shader.Find("Ebbfall/WorldText")) { mainTexture = face.material.mainTexture }); _fonts[font] = f;
                if (!_hooked) { _hooked = true; Font.textureRebuilt += x => { foreach (var v in _fonts.Values) if (v.Item1 == x && v.Item2 != null) v.Item2.mainTexture = x.material.mainTexture; }; }
            }
            var go = new GameObject("Words"); if (parent != null) go.transform.SetParent(parent, false); var t = go.AddComponent<TextMesh>(); t.font = f.Item1; t.fontSize = 72; t.characterSize = height * 10f / 72f * 1.35f; t.anchor = anchor; t.alignment = TextAlignment.Center; t.richText = false; t.color = color; t.text = text;
            var r = go.GetComponent<MeshRenderer>(); r.sharedMaterial = f.Item2; r.sortingLayerName = layer; r.sortingOrder = order; return t;
        }
        public static void Fade(TextMesh t, float a) { var c = t.color; if (Mathf.Abs(c.a - a) < 0.004f) return; c.a = a; t.color = c; var r = t.GetComponent<MeshRenderer>(); if (r.enabled != a > 0.01f) r.enabled = a > 0.01f; }
    }
}
