using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// The wave between two pages. The sea closes over what is on screen, the page changes while nobody can see it, and the water runs off the new one.
    /// Every change of state goes through here by itself. Anything that has to happen under cover of the water, such as leaving a mission, goes in Wash.
    /// </summary>
    public partial class UiRoot
    {
        enum Sea4 { Still, Rising, Over, Falling }
        VisualElement _waves; SeaTide _wave, _lent; Sea4 _sea; Action _under; float _seaT, _fade; GameState _shown = GameState.Boot; GameState? _next; static Texture2D _silt;
        /// <summary>The sea is closing over the old page: whatever was chosen there has been chosen.</summary>
        public bool Washing => _sea == Sea4.Rising || _sea == Sea4.Over;
        /// <summary>Washing, or the water still stands over the part of the screen the thumbs use, with its words in it.</summary>
        public bool Flooded => Washing || _sea == Sea4.Falling && Deep(_wave) || _curtain != null && Deep(_curtain.Water);
        bool Deep(SeaTide t) => t != null && t.LineAt(Size.x * 0.8f) < Size.y * 0.62f;

        /// <summary>Water too thick to see through, the same on every page that is under it, so one can take over from another unnoticed.</summary>
        internal static Texture2D Silt
        {
            get
            {
                if (_silt != null) return _silt; _silt = new Texture2D(1, 16, TextureFormat.RGBA32, false) { name = "Silt", wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
                for (int y = 0; y < 16; y++) _silt.SetPixel(0, y, Color.Lerp(new Color(0.09f, 0.13f, 0.13f), new Color(0.31f, 0.36f, 0.31f), Mathf.Pow(y / 15f, 1.4f))); _silt.Apply(false, true); return _silt;
            }
        }

        /// <summary>Let the sea close over the screen, then do something: usually Game.SetState, StartMission or LeaveMission. A second call while it rises is ignored.</summary>
        public void Wash(Action then)
        {
            if (Washing) return; _under = then; _seaT = 0; _sea = Sea4.Rising; var own = Own; AudioDirector.PlayUi("splash_large", 0.5f);
            if (own != null && own.panel != null) { _lent = own; own.Level = 1.16f; own.Pace = Mathf.Max(own.Pace, 0.10f); own.Splash(34); } else { _lent = null; if (_wave == null) RaiseWave(-0.07f); _fade = 1; _wave.style.opacity = 1; _wave.Level = 1.16f; _wave.Pace = 0.105f; _wave.Splash(60); }
        }
        /// <summary>The sea the front page stands in: its own, or that of the story playing on it.</summary>
        SeaTide Own => Top == null ? null : Top.Water ?? (UiStoryPlayer.Live != null && UiStoryPlayer.Live.panel != null ? UiStoryPlayer.Live.Water : null);
        void RaiseWave(float level) { DropWave(); _wave = new SeaTide { Behind = Silt, Waves = 13, pickingMode = PickingMode.Ignore }; _waves.Add(_wave); _wave.Jump(level); _fade = 1; }
        void DropWave() { if (_wave != null) { _wave.RemoveFromHierarchy(); _wave = null; } }

        /// <summary>Is every part of the surface above (or, sunk, below) the edge of the screen?</summary>
        bool Over(SeaTide t) { for (int i = 0; i <= 8; i++) if (t.LineAt(Size.x * i / 8) > -4) return false; return true; }
        bool Gone(SeaTide t) { for (int i = 0; i <= 8; i++) if (t.LineAt(Size.x * i / 8) < Size.y + 8) return false; return true; }

        void TickWave(float dt)
        {
            _seaT += dt;
            switch (_sea)
            {
                case Sea4.Rising:
                    var t = _lent ?? _wave; if (!Over(t) && _seaT < 1.4f) return;
                    if (_lent != null) { if (_wave == null) { RaiseWave(1.16f); _fade = 0; } _fade += dt / 0.14f; _wave.style.opacity = Mathf.Clamp01(_fade); if (_fade < 1) return; }      // the page's own sea is over; ours comes up inside it
                    _sea = Sea4.Over; _lent = null; _wave.style.opacity = 1; var go = _under; _under = null; var next = _next; _next = null; if (next.HasValue) Change(next.Value); go?.Invoke(); if (_sea == Sea4.Over) Fall(); return;
                case Sea4.Falling:
                    if (_wave == null) { _sea = Sea4.Still; return; } if (_seaT < 0.05f) return;        // a page that has just been built needs a frame to lay itself out
                    if (Own != null) { _fade -= dt / 0.28f; _wave.style.opacity = Mathf.Clamp01(_fade); if (_fade <= 0) { DropWave(); _sea = Sea4.Still; } return; }
                    if (_wave.Level > 0.5f) { _wave.Level = -0.09f; _wave.Pace = 0.072f; _wave.Splash(30); } if (_seaT > 4.2f || _seaT > 0.5f && Sea.Calm && Gone(_wave)) { DropWave(); _sea = Sea4.Still; } return;
            }
        }
        void Fall() { _sea = Sea4.Falling; _seaT = 0; _fade = 1; }

        void OnState(GameState s)
        {
            if (_sea == Sea4.Over) { Change(s); return; }
            bool world = MissionDirector.I != null, page = _map.TryGetValue(s, out var next);
            // The page the player was on stays up until the water has closed over it. A mission that has already been taken down leaves nothing to cover.
            if (page && s != GameState.Loading && next.Washed && _shown != GameState.Boot && _shown != GameState.Loading && (_shown != GameState.Playing || world))
            {
                if (_sea == Sea4.Rising) { _next = s; return; }
                _next = s; Wash(null); return;
            }
            Finish(); bool bare = page && _shown != GameState.Boot && _shown != s && s != GameState.Loading; Change(s); if (bare && Own == null) { RaiseWave(1.16f); Fall(); }
        }
        void Finish() { _next = null; _under = null; _lent = null; DropWave(); _sea = Sea4.Still; }

        void Change(GameState s)
        {
            CloseOverlays(true); UiMotion.Clear(Hud.Root); _curtain?.Exit(); _curtain = null; _shown = s;
            var old = Current; Current = null;
            if (s == GameState.Playing && old is LoadingScreen l) { _curtain = l; l.Lift(() => { if (_curtain != l) return; l.Exit(); _curtain = null; }); } else old?.Exit();
            if (s == GameState.Loading && _wave != null) { DropWave(); _sea = Sea4.Still; }        // the loading page is the same water
            Hud.SetVisible(s == GameState.Playing); Rescale(true);
            if (_map.TryGetValue(s, out var next)) { Current = next; next.Enter(); Focus(next.FirstFocus); }
            Dev.UiSwitches.OnState(s);
        }
    }
}
