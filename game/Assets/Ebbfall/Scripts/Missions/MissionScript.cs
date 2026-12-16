using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public enum ObjectiveState { Active, Done, Failed }

    public class Objective
    {
        public string Id, Text; public ObjectiveState State; public bool Optional;
        public int Count, Target;                       // Target > 0 shows "2 / 3"
        public float Progress01 = -1;                   // >= 0 shows a bar (hold zones, timers)
        public float SecondsLeft = -1;                  // >= 0 shows a countdown
        /// <summary>World positions for HUD arrows, minimap pips and the autopilot.</summary>
        public Func<IEnumerable<Vector2>> Markers;
    }

    /// <summary>
    /// Base class for every mission. A mission is a map plus an ordered list of stages. Each stage is a coroutine that
    /// spawns its own enemies and returns when finished. Retrying a checkpoint rebuilds the map and restarts at that
    /// stage, so a stage must not assume anything spawned by an earlier one; put carry-over state in Prepare.
    /// </summary>
    public abstract class MissionScript
    {
        public MissionDirector Director;
        public MissionDef Def => Director.Def;
        protected World World => World.I;
        protected SquadController Squad => SquadController.I;

        public abstract void BuildMap(MapBuilder b);
        public abstract IEnumerator[] Stages();
        /// <summary>Where the squad appears when starting at a stage. Default: point "start", or "start1", "start2"... when defined.</summary>
        public virtual Vector2 StartPoint(int stage) => World.Map.Points.TryGetValue("start" + stage, out var p) ? p : World.Point("start");
        public virtual float StartHeading(int stage) => 90;
        /// <summary>Apply world changes earlier stages would have made (water level, opened gates, dead turrets).</summary>
        public virtual void Prepare(int stage) { }
        /// <summary>Called every frame while the mission runs.</summary>
        public virtual void Tick() { }

        // ---- helpers for stage coroutines ----
        protected IEnumerator Say(string speaker, string text, float seconds = 0) => Director.SayRoutine(new DialogueLine(speaker, text, seconds));
        /// <summary>Queue dialogue without blocking the stage.</summary>
        protected void Chatter(string speaker, string text) => Director.QueueLine(new DialogueLine(speaker, text));
        protected WaitForSeconds Wait(float s) => new WaitForSeconds(s);
        protected WaitUntil Until(Func<bool> f) => new WaitUntil(f);
        protected Coroutine Run(IEnumerator r) => Director.StartCoroutine(r);

        protected Objective Goal(string id, string text, Func<IEnumerable<Vector2>> markers = null, int target = 0, bool optional = false) => Director.AddObjective(id, text, markers, target, optional);
        protected void Complete(string id) => Director.CompleteObjective(id);
        protected void Progress(string id, int count) => Director.SetCount(id, count);
        protected void FailGoal(string id) => Director.FailObjective(id);
        protected void Checkpoint(int nextStage, string label) => Director.SetCheckpoint(nextStage, label);
        protected void Lose(string reason) => Director.Lose(reason);

        protected Unit Enemy(string id, Vector2 pos, float heading = 270, string tag = "enemy") => Unit.Spawn(id, pos, heading, Team.Authority, tag);
        protected List<Unit> Group(string tag, Order order, Vector2 around, float spread, params string[] ids)
        {
            var l = new List<Unit>();
            for (int i = 0; i < ids.Length; i++)
            {
                float a = i * 2.4f, r = ids.Length == 1 ? 0 : spread * Mathf.Sqrt((i + 0.5f) / ids.Length); var def = UnitCatalog.Get(ids[i]);
                var p = World.Nav.NearestWalkable(around + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r, def.Move, def.Radius);
                var u = Enemy(ids[i], p, 270, tag); if (u.Brain != null && order != null) u.Brain.SetOrder(order); l.Add(u);
            }
            return l;
        }
        protected Vector2 P(string point) => World.Point(point);
        protected bool SquadIn(string zone) { var z = World.Zone(zone); return Squad.Active != null && z.Contains(Squad.Active.Position); }
        protected bool AllSquadIn(string zone) { var z = World.Zone(zone); foreach (var r in Squad.Rigs) if (!z.Contains(r.Position)) return false; return Squad.Rigs.Count > 0; }
        protected Func<IEnumerable<Vector2>> At(string pointOrZone) => () => new[] { World.Map.Zones.TryGetValue(pointOrZone, out var z) ? z.Center : World.Point(pointOrZone) };
        protected Func<IEnumerable<Vector2>> TagMarkers(string tag) => () => { var l = new List<Vector2>(); foreach (var u in Unit.All) if (u.Tag == tag) l.Add(u.Position); return l; };
        /// <summary>Camera cutaway: pans to a point, holds, returns control.</summary>
        protected IEnumerator LookAt(Vector2 p, float seconds, float size = 0)
        {
            CameraRig.I.Focus = p; CameraRig.I.FocusSize = size; Squad.InputEnabled = false; yield return new WaitForSeconds(seconds);
            CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; Squad.InputEnabled = true;
        }
    }
}
