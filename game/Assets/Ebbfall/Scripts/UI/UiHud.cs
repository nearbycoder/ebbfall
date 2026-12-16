using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// In-mission display. Built once and reused. Everything that changes per frame moves by transform, scale or opacity;
    /// text and layout only change when a value the player can read changes.
    /// </summary>
    public partial class UiHud
    {
        public readonly VisualElement Root = Ui.Layer("hud");
        public bool Visible { get; private set; }
        /// <summary>Every radio line heard this mission, for the pause screen.</summary>
        public readonly List<DialogueLine> Log = new List<DialogueLine>(128);

        readonly VisualElement _world = Ui.Layer(), _frame = Ui.Layer("hud-frame"), _barTop = Ui.El("cine top"), _barBottom = Ui.El("cine bottom"); Vector2 _size = new Vector2(1920, 1080); float _frameAlpha = 1, _cine; bool _ended;
        static SettingsData Settings => SaveSystem.Data.Settings;

        public UiHud()
        {
            Root.Add(_world); Root.Add(_barTop); Root.Add(_barBottom); Root.Add(_frame);
            BuildWorld(); BuildRig(); BuildGoals(); BuildMap(); BuildNotices(); Ui.IgnorePicking(Root); Ui.Show(Root, false);
            GameEvents.MissionStarted += _ => ResetAll(); GameEvents.MissionEnded += OnEnded;
        }
        public void SetVisible(bool on)
        {
            if (on == Visible) return; Visible = on; Ui.Show(Root, on); if (on) { Root.Query<UiKey>().ForEach(k => k.Refresh()); Tick(0); }
        }
        public void OnResize(Vector2 s) { _size = s; ResizeWorld(); }
        void ResetAll()
        {
            Log.Clear(); _ended = false; _cine = 0; _frameAlpha = 1; _frame.style.opacity = 1; ResetRig(); ResetGoals(); ResetMap(); ResetNotices(); ResetWorld();
        }

        /// <summary>Called after the camera moved. dt is game time, so nothing advances while paused.</summary>
        public void Tick(float dt)
        {
            var sq = SquadController.I; var cam = CameraRig.I; if (sq == null || cam == null || World.I == null) return;
            bool cut = !sq.InputEnabled || _ended; _cine = Mathf.MoveTowards(_cine, !sq.InputEnabled && !_ended ? 1 : 0, dt * 3f); float a = Mathf.MoveTowards(_frameAlpha, cut ? 0 : 1, dt * 3f);
            if (a != _frameAlpha) { _frameAlpha = a; _frame.style.opacity = a; }
            if (_cineShown != _cine) { _cineShown = _cine; float k = Mathf.SmoothStep(0, 1, _cine); Ui.Move(_barTop, 0, -90 * (1 - k)); Ui.Move(_barBottom, 0, 90 * (1 - k)); }
            TickRig(sq, dt); TickGoals(dt); TickMap(sq, dt); TickNotices(dt); TickWorld(sq, cam.Cam, dt, cut);
        }
        float _cineShown = -1;
    }
}
