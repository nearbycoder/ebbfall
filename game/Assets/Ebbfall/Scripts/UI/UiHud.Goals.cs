using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Top left: the job list.</summary>
    public partial class UiHud
    {
        class Goal { public Objective O; public VisualElement El, Bar, Fill; public UiIcon Icon; public Label Text, Side; public ObjectiveState State; public int Count = -1, Secs = -1, Bar100 = -1; public float Linger; public string Said; }
        readonly List<Goal> _goals = new List<Goal>(); VisualElement _goalBox, _goalList; Label _goalHead; int _waveShown = -1;

        void BuildGoals()
        {
            _goalBox = Ui.El("hud-goals"); _frame.Add(_goalBox); Keep(1, _goalBox); _goalHead = Ui.Text("", "goals-head"); _goalBox.Add(_goalHead); _goalList = Ui.El("goals-list"); _goalBox.Add(_goalList);
            GameEvents.ObjectiveChanged += OnGoal;
        }
        void ResetGoals()
        {
            _goals.Clear(); _goalList.Clear(); _waveShown = -1; var d = MissionDirector.I; _goalHead.text = d == null ? "" : d.Def.IsSkirmish ? "Tidewatch" : d.Def.Title; if (d != null) foreach (var o in d.Objectives) OnGoal(o);
        }
        void OnGoal(Objective o)
        {
            Goal g = null; foreach (var x in _goals) if (x.O == o) g = x; bool fresh = g == null;
            if (fresh)
            {
                g = new Goal { O = o, Icon = Ui.Icon("objective", "goal-icon"), Text = Ui.Text("", "goal-text"), Side = Ui.Text("", "goal-side"), Fill = Ui.El("goal-fill") }; g.Fill.usageHints = UsageHints.DynamicTransform; g.Bar = Ui.El("goal-bar", g.Fill); g.El = Ui.El("goal", g.Icon, Ui.El("goal-body", Ui.El("goal-line", g.Text, g.Side), g.Bar)); Ui.IgnorePicking(g.El); _goals.Add(g); _goalList.Add(g.El);
                g.State = (ObjectiveState)(-1); UiMotion.In(g.El, -40, 0, 0.05f, 0.4f);
            }
            if (g.Said != o.Text) { g.Said = o.Text; g.Text.text = o.Text; }
            if (g.State != o.State)
            {
                g.State = o.State; g.El.EnableInClassList("done", o.State == ObjectiveState.Done); g.El.EnableInClassList("failed", o.State == ObjectiveState.Failed); g.El.EnableInClassList("optional", o.Optional); g.Icon.Set(o.State == ObjectiveState.Done ? "objective_done" : o.State == ObjectiveState.Failed ? "objective_fail" : o.Optional ? "optional" : "objective"); Ui.Show(g.El, true); g.El.style.opacity = 1; g.Linger = o.State == ObjectiveState.Active ? 0 : 4.5f;
                if (!fresh) Pop(g.Icon);
            }
            Side(g);
        }
        void Side(Goal g)
        {
            var o = g.O; int secs = o.SecondsLeft >= 0 && o.State == ObjectiveState.Active ? Mathf.CeilToInt(o.SecondsLeft) : -1; bool timer = secs >= 0;
            if (timer) { if (secs != g.Secs) { g.Side.text = Ui.Clock(secs); g.Side.EnableInClassList("hurry", secs <= 10); } } else if (g.Count != o.Count || g.Secs >= 0) g.Side.text = o.Target > 0 ? Ui.Num(Mathf.Min(o.Count, o.Target)) + "/" + Ui.Num(o.Target) : "";
            if (g.Count >= 0 && o.Count > g.Count && o.Target > 0) Pop(g.Side); g.Secs = secs; g.Count = o.Count; int b = o.Progress01 >= 0 && o.State == ObjectiveState.Active ? Mathf.RoundToInt(Mathf.Clamp01(o.Progress01) * 200) : -1;
            if (b != g.Bar100) { if ((b < 0) != (g.Bar100 < 0) || g.Bar100 == -1) Ui.Show(g.Bar, b >= 0); g.Bar100 = b; if (b >= 0) Ui.Scale(g.Fill, b / 200f, 1); }
        }
        void TickGoals(float dt)
        {
            for (int i = 0; i < _goals.Count; i++)
            {
                var g = _goals[i]; if (g.State == ObjectiveState.Active) { Side(g); continue; } if (g.Linger <= 0) continue;
                g.Linger -= dt; if (g.Linger < 0.4f) g.El.style.opacity = Mathf.Clamp01(g.Linger / 0.4f); if (g.Linger <= 0) Ui.Show(g.El, false);
            }
            var d = MissionDirector.I; if (d != null && d.Def.IsSkirmish && d.Wave != _waveShown) { _waveShown = d.Wave; _goalHead.text = d.Wave > 0 ? "Tidewatch, wave " + Ui.Num(d.Wave) : "Tidewatch"; }
        }
    }
}
