using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Between the interface and the battlefield: under water, with one line about the sea. Then it runs off the ground you are about to fight on.</summary>
    public class LoadingScreen : UiScreen
    {
        static readonly string[] Lines =
        {
            "The sea went out on a Tuesday. Nobody had the washing in.", "Tide tables are still printed every year. Nobody has had the heart to stop.", "Salt gets into the tea first, then the wiring, then the conversation.",
            "You can still find anchors on the Basin floor. Nobody finds the ships that dropped them.", "The old charts are still right about the rocks.", "Nan keeps a boathook by the door. It has been dry for forty-one years and oiled every spring.",
            "Children here learn to swim on the schoolroom floor, lying across chairs.", "Every house in the Basin has a high-water mark. On most of them it is the roof.", "Gulls still come inland at dusk. They circle twice, find nothing and go home.",
            "Dig down two metres and the sand is still damp. People do it just to check.", "The harbour bell at Pilings is rung every evening, in case anyone is coming.", "Old sailors will not whistle indoors. They say the wind takes it personally.",
            "A barnacle can hold its breath for longer than most arguments.", "There are nine words here for mud, and two of them are polite.", "Somebody still paints the bottom of the Constancy every year, against weed.", "The lighthouse is lit at seven. It is there for the lorries now.",
            "Dry rope lies to you.", "A dry boat still wants painting.", "Salt always wins. It just takes its time.", "Mud keeps everything. It gives some of it back.", "Nobody has ever won an argument with an anchor."
        };
        static int _at = -1; static string _last; static bool _back; SeaWord _line; float _t, _born, _lift = -1, _top; Action _done; bool _held, _falling;
        public override bool Washed => false;
        protected override void Build()
        {
            if (!Again) { if (_at < 0) _at = UnityEngine.Random.Range(0, Lines.Length); var m = Game.I.Mission; _back = m != null && m.Id == _last; _last = m?.Id; do _at = (_at + 1) % Lines.Length; while (_back && Lines[_at].Length > 50); _t = 0; _born = Time.realtimeSinceStartup; _lift = -1; _falling = false; _done = null; } Root.pickingMode = PickingMode.Position; float w = Host.Size.x, h = Host.Size.y;
            Water = new SeaTide { Behind = UiRoot.Silt, Waves = 12 }; Water.Jump(1.16f); Root.Add(Water); float px = w < 1500 ? 70 : 88; _line = new SeaWord(Lines[_at], px) { Wet = true, Wrap = Mathf.Min(1380, w - 280), Leading = 1.12f }.Even(); _top = h * 0.46f - _line.TextHeight * 0.5f; _line.At((w - _line.TextWidth) * 0.5f, _top); Root.Add(_line);
        }
        protected internal override void Resized() { if (_lift < 0) Rebuild(); }
        /// <summary>Long enough to read the line once. A machine that loads in no time waits for it, with the mission's clock stopped. Somebody trying a job again gets a short line and no wait.</summary>
        static float Reading => _back ? 0.7f : Mathf.Clamp(0.5f + Lines[_at].Length * 0.026f, 1.4f, 2.6f);
        float Shown => Time.captureFramerate > 0 ? _t : Time.realtimeSinceStartup - _born;
        /// <summary>Called when the mission is running underneath.</summary>
        public void Lift(Action done) { if (UiArgs.Has("seaperf")) Debug.Log($"LOADING took {Time.realtimeSinceStartup - _born:0.00}s"); _done = done; _lift = 0; Root.pickingMode = PickingMode.Ignore; Ui.IgnorePicking(Root); Hold(Shown < Reading); }
        void Hold(bool on) { if (_held == on) return; _held = on; if (on) Time.timeScale = 0; else if (!Game.I.Paused) Time.timeScale = 1; }
        protected override void Closed() => Hold(false);
        public override void Tick(float dt)
        {
            if (Water == null) return; _t += dt; if (_lift < 0 || _held && Shown < Reading) return; Hold(false); _lift += dt; if (!_falling && _lift > 0.05f) { _falling = true; Water.Level = -0.12f; Water.Pace = 0.062f; Water.Splash(52); AudioDirector.PlayUi("splash_large", 0.4f); }
            // The sea takes the words down with it.
            float sunk = Mathf.Max(0, Water.LineAt(Host.Size.x * 0.5f) + 26 - _top); Ui.Move(_line, 0, sunk); _line.style.opacity = 1 - Mathf.Clamp01(sunk / 330); if (_lift > 1.7f) Water.style.opacity = 1 - Mathf.Clamp01((_lift - 1.7f) / 1.3f); if (_lift > 3) { var d = _done; _done = null; d?.Invoke(); }
        }
    }

    /// <summary>The sea comes home: the last pictures, each with the water higher than before, then the name of the thing, then who made it.</summary>
    public class EpilogueScreen : UiScreen
    {
        UiStoryPlayer _story; SeaWord _mark, _under; Gull _gull; float _t; bool _named;
        protected override void Build()
        {
            if (Again && _named) { Name(); return; } if (Again) return; Save.SeenEnding = true; SaveSystem.Save(); _named = false; var panels = UiData.Campaign.Count > 0 ? UiData.Campaign[UiData.Campaign.Count - 1].Outro : new List<StoryPanel>(); if (panels.Count == 0) { Name(); return; }
            _story = new UiStoryPlayer(panels, Name, "Credits", Leave) { ExtraHold = 1.2f, Flood = 0.075f }; Water = _story.Water; Root.Add(_story); FirstFocus = _story;
        }
        static void Leave() => Game.I.SetState(GameState.Credits);
        void Name()
        {
            _named = true; _t = 0; _story = null; Root.Clear(); FirstFocus = null; float w = Host.Size.x, h = Host.Size.y; var art = Ui.Story("float"); if (art == null) art = Ui.TitleArt; Water = new SeaTide { Behind = art, PictureAbove = true, Dusk = 0.74f, Waves = 10, Pace = 0.03f, Zoom = 1.06f }; Water.Jump(1.2f); Root.Add(Water);
            // The title page again, word for word in the same place, only now the ship is afloat.
            _mark = new SeaWord("EBBFALL", 306) { Wet = true, Wear = 1 }; _mark.At(108, h * 0.225f - _mark.TextHeight * 0.5f); Root.Add(_mark); _under = new SeaWord("High water, forty-one years late.", 72) { Wet = true }; _under.At(116, h * 0.385f); _under.style.opacity = 0; Root.Add(_under); _gull = new Gull { Away = true, Scale = 0.8f, Circle = 120, Sky = true }; Root.Add(_gull); Root.Add(Hints((PlayerAction.Confirm, "Credits", Advance)));
        }
        protected internal override void Resized() { if (_named) Rebuild(); }
        public override void Tick(float dt)
        {
            if (!_named) { _story?.Tick(dt); return; } if (Water == null) return; _t += dt; Water.Drift = new Vector2(Mathf.Sin(_t * 0.1f) * 18, 0); if (_t > 0.1f) Water.LevelY = Water.PictureY(Ui.FloatLine); _under.style.opacity = Mathf.Clamp01((_t - 2.4f) / 0.9f); _gull.Away = _t < 1.6f; _gull.Target = new Vector2(Host.Size.x * (0.93f - 0.028f * _t), Host.Size.y * 0.17f); if (_t > 11) Advance();
        }
        public override void Advance() { if (_named) Host.Wash(Leave); else _story?.Advance(); }
        public override bool Back() { if (_named) Host.Wash(Leave); else _story?.End(); return true; }
    }

    /// <summary>Credits come up from the deep through the waterline: green while they are under, painted once they are out. Hold down or A to hurry them.</summary>
    public class CreditsScreen : UiScreen
    {
        static readonly (string head, string[] lines)[] Body =
        {
            ("Halyard Company", new[] { "Oda Fennimore, quartermaster", "Jory Tamsett, scout driver", "Brakka Tull, heavy driver", "Dr Ilse Quennell, hydrologist", "Nan Corrigal, warden of Pilings", "The Marshal, who was never asked for a name" }),
            ("Made for this game", new[] { "Story, words and ten jobs", "Code and tools", "Machines, places and people", "Music, sound and radio voices", "This interface, and the water in it", "All of it original, all of it open" }),
            ("Built with", new[] { "Unity 7", "Blender", "Python" }),
            ("The crew's faces grew from", new[] { "Human Base Meshes by Blender Studio", "Dan Ulrich, Julien Kaspar, Paul Kotelevets", "Given to everyone, CC0" }),
            ("Lettering", new[] { "Big Shoulders, The Big Shoulders Project Authors", "Barlow, The Barlow Project Authors", "Spline Sans Mono, The Spline Sans Mono Project Authors", "SIL Open Font License 1.1" }),
            ("Yours to keep", new[] { "EBBFALL is free software under the MIT licence.", "Take it apart. Put it back together differently." }),
            ("With thanks to", new[] { "Everyone who has ever waited for a tide" })
        };
        VisualElement _roll; float _y, _tall, _v, _t, _drag, _line; bool _home; Gull _gull; SeaWord _end;
        protected override void Build()
        {
            float w = Host.Size.x, h = Host.Size.y; if (!Again) { _y = 0; _v = 0; _home = false; } _t = 0; var art = Save.SeenEnding ? Ui.Story("float") : null; _line = art != null ? Ui.FloatLine : Ui.TitleHorizon; if (art == null) art = Ui.TitleArt;
            Water = new SeaTide { Behind = art, PictureAbove = true, Dusk = 0.9f, Waves = 9, Pace = 0.034f, Zoom = 1.06f }; Water.Jump(1.2f); Root.Add(Water); _gull = new Gull { Scale = 0.8f, Circle = 110, Away = true, Sky = true }; Root.Add(_gull);
            _roll = new VisualElement { pickingMode = PickingMode.Ignore }; _roll.style.position = Position.Absolute; _roll.style.left = 116; _roll.style.top = 0; Root.Add(_roll); float y = 0, px = w < 1500 ? 46 : 54; void Put(SeaWord s, float gap) { s.Wet = true; s.Wrap = w * 0.72f; s.At(0, y); _roll.Add(s); y += s.TextHeight + gap; }
            Put(new SeaWord("EBBFALL", 250) { Wear = 1 }, 0); Put(new SeaWord("Version " + Application.version, 40, SeaPaint.Dim), 120); foreach (var (head, lines) in Body) { Put(new SeaWord(head, 84, SeaPaint.Amber), 14); foreach (var l in lines) Put(new SeaWord(l, px), 10); y += 110; }
            y += h * 0.05f; _end = new SeaWord("High water.", 190) { Wear = 1 }; Put(_end, 0); _tall = y - _end.TextHeight; Root.Add(Hints((PlayerAction.Back, "Title", () => Back())));
            Root.RegisterCallback<PointerMoveEvent>(Drag); Root.RegisterCallback<WheelEvent>(Wheel);
        }
        protected override void Closed() { Root.UnregisterCallback<PointerMoveEvent>(Drag); Root.UnregisterCallback<WheelEvent>(Wheel); }
        protected internal override void Resized() => Rebuild();
        void Drag(PointerMoveEvent e) { if ((e.pressedButtons & 1) != 0) _drag -= e.deltaPosition.y; }
        void Wheel(WheelEvent e) => _v += Mathf.Clamp(e.delta.y, -3, 3) * 260;
        public override void Tick(float dt)
        {
            if (Water == null) return; _t += dt; float h = Host.Size.y; Water.Drift = new Vector2(Mathf.Sin(_t * 0.09f) * 20, Mathf.Cos(_t * 0.07f) * 8) * Sea.Motion; float sea = Water.PictureY(_line); if (_t > 0.1f) { Water.LevelY = sea; if (_t > 2) Water.Pace = 0.05f; } _gull.Away = _t < 3; _gull.Target = new Vector2(Host.Size.x * (0.78f + 0.12f * Mathf.Sin(_t * 0.17f)), h * (0.27f + 0.10f * Mathf.Sin(_t * 0.29f)));
            var kb = Keyboard.current; var pad = Gamepad.current; float push = 0; if (kb != null) push += (kb.downArrowKey.isPressed || kb.sKey.isPressed || kb.spaceKey.isPressed || kb.enterKey.isPressed ? 1 : 0) - (kb.upArrowKey.isPressed || kb.wKey.isPressed ? 1 : 0); if (pad != null) { push -= pad.leftStick.y.ReadValue(); push += (pad.dpad.down.isPressed || pad.buttonSouth.isPressed ? 1 : 0) - (pad.dpad.up.isPressed ? 1 : 0); }
            float end = _tall - (sea - h * 0.37f) + _end.TextHeight * 0.5f; float want = _home && push >= 0 ? 0 : push > 0.2f ? 620 : push < -0.2f ? -620 : 66; _v = Sea.Ease(_v, want, 0.10f, dt); _y = Mathf.Clamp(_y + _v * dt + _drag, 0, end); _drag = 0; _roll.style.translate = new Translate(0, h * 0.30f + 130 - Mathf.Min(1, _t) * 130 - _y);
            // The last words stop where the sea can lift them, and the buoy out there says so.
            if (!_home && _y >= end - 1) { _home = true; Water.Splash(30); AudioDirector.PlayUi("bell_3", 0.9f); } else if (_home && _y < end - 60) _home = false;
        }
        public override bool Back() { Host.Wash(() => Game.I.SetState(GameState.Title)); return true; }
    }
}
