using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Pictures of the real controls: Xbox buttons, key caps, the mouse, thumbs. Made by art-src/blender/ui_controls.py.
    /// One cell is one world unit, so the same sprites can stand on the ground.
    /// </summary>
    public static class ControlArt
    {
        [Serializable] class Cell { public string id = ""; public int x, y, w, h; }
        [Serializable] class Sheet { public int width = 1, height = 1; public Cell[] cells = new Cell[0]; }
        [Serializable] class Spot { public string id = ""; public float x, y; }
        [Serializable] class PadFile { public int width = 1, height = 1; public Spot[] spots = new Spot[0]; }
        static readonly Dictionary<string, Sprite> _all = new Dictionary<string, Sprite>(); static Dictionary<PlayerAction, Vector2> _spots; static Sprite _pad, _none; static bool _loaded;

        /// <summary>The player picked up something else; fetch the pictures again.</summary>
        public static event Action Changed;
        /// <summary>Tell every glyph to fetch its picture again, after a setting changed what a control means.</summary>
        public static void Refresh() => Changed?.Invoke();

        static void Load()
        {
            if (_loaded) return; _loaded = true; Read("controls"); Read("thumbs"); Read("deeds");
        }
        static void Read(string name)
        {
            var t = Resources.Load<Texture2D>("UI/Controls/" + name); var j = Resources.Load<TextAsset>("UI/Controls/" + name); if (t == null || j == null) { Debug.LogWarning("No control pictures called " + name); return; }
            var s = JsonUtility.FromJson<Sheet>(j.text); float kx = t.width / (float)s.width, ky = t.height / (float)s.height; foreach (var c in s.cells) _all[c.id] = Sprite.Create(t, new Rect(c.x * kx, t.height - (c.y + c.h) * ky, c.w * kx, c.h * ky), Vector2.one * 0.5f, c.h * ky, 0, SpriteMeshType.FullRect);
        }

        /// <summary>The picture for an action on the device in use.</summary>
        public static Sprite Get(PlayerAction a) => Get(a, PlayerInput.Device);
        public static Sprite Get(PlayerAction a, InputDeviceKind d) => Get(Id(a, d));
        /// <summary>A picture by name: pad_a, key_space, mouse_left, touch_two. The full list is in Resources/UI/Controls/controls.json.</summary>
        public static Sprite Get(string id)
        {
            Load(); if (_all.TryGetValue(id, out var s) && s != null) return s; Debug.LogWarning("No control picture called " + id); if (_none == null) _none = Sprite.Create(Texture2D.whiteTexture, new Rect(0, 0, 4, 4), Vector2.one * 0.5f, 4); return _none;
        }

        /// <summary>What the control does, as a small stencilled picture: rockets, dash, shield. Null when there is nothing to show. Made by art-src/ui-sea/deeds.py.</summary>
        public static Sprite Deed(PlayerAction a, Unit rig)
        {
            string id = a switch { PlayerAction.Secondary => rig != null && rig.Secondary != null ? rig.Secondary.Def.Id : null, PlayerAction.Ability => rig != null ? rig.Def.Ability : null, PlayerAction.DeckGun => "deck_gun", PlayerAction.Order => "order", PlayerAction.SwapNext => "swap", PlayerAction.Move => "drive", PlayerAction.Aim => "aim", _ => null };
            Load(); return id != null && _all.TryGetValue("do_" + id, out var s) ? s : null;
        }

        static string Id(PlayerAction a, InputDeviceKind d)
        {
            bool lefty = SaveSystem.Data.Settings.SwapSticks; string P(string key, string pad, string touch) => d == InputDeviceKind.Gamepad ? pad : d == InputDeviceKind.Touch ? touch : key;
            switch (a)
            {
                case PlayerAction.Move: return P("key_wasd", lefty ? "pad_rs" : "pad_ls", lefty ? "touch_right" : "touch_left");
                case PlayerAction.Aim: return P("mouse_move", lefty ? "pad_ls" : "pad_rs", lefty ? "touch_left" : "touch_right");
                case PlayerAction.Primary: return P("mouse_left", "pad_rt", lefty ? "touch_left" : "touch_right");
                case PlayerAction.Secondary: return P("mouse_right", "pad_lt", "pad_lt");
                case PlayerAction.Ability: return P("key_space", "pad_a", "pad_a");
                case PlayerAction.Slot1: return P("key_1", "pad_up", "touch_tap");
                case PlayerAction.Slot2: return P("key_2", "pad_right", "touch_tap");
                case PlayerAction.Slot3: return P("key_3", "pad_down", "touch_tap");
                case PlayerAction.Slot4: return P("key_4", "pad_left", "touch_tap");
                case PlayerAction.SwapPrev: return P("key_q", "pad_lb", "touch_tap");
                case PlayerAction.SwapNext: return P("key_e", "pad_rb", "touch_tap");
                case PlayerAction.Order: return P("key_f", "pad_y", "pad_y");
                case PlayerAction.DeckGun: return P("key_x", "pad_x", "pad_x");
                case PlayerAction.Peek: return P("key_tab", "pad_view", "touch_two");
                case PlayerAction.Confirm: return P("key_enter", "pad_a", "touch_tap");
                case PlayerAction.Back: return P("key_esc", "pad_b", "pad_b");
                default: return P("key_esc", "pad_menu", "pad_menu");
            }
        }

        /// <summary>The whole controller, for the settings page.</summary>
        public static Sprite Pad { get { if (_pad == null) { var t = Resources.Load<Texture2D>("UI/Controls/pad"); if (t != null) _pad = Sprite.Create(t, new Rect(0, 0, t.width, t.height), Vector2.one * 0.5f, 100, 0, SpriteMeshType.FullRect); } return _pad; } }
        /// <summary>Where each control sits on <see cref="Pad"/>: 0..1 from the top left corner. <c>Slot1</c> is the middle of the D-pad.</summary>
        public static IReadOnlyDictionary<PlayerAction, Vector2> PadSpots
        {
            get
            {
                if (_spots != null) return _spots; _spots = new Dictionary<PlayerAction, Vector2>(); var j = Resources.Load<TextAsset>("UI/Controls/pad"); if (j == null) return _spots; var f = JsonUtility.FromJson<PadFile>(j.text);
                foreach (var s in f.spots) if (Enum.TryParse(s.id == "Slots" ? "Slot1" : s.id, out PlayerAction a)) _spots[a] = new Vector2(s.x / f.width, s.y / f.height); return _spots;
            }
        }
    }
}
