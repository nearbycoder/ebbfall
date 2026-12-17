using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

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
        /// <summary>What a retry at this stage finds in the script's statics (which road, which trucks are gone), as text, so that it is still there after the game was closed. Null when the stage says it all.</summary>
        public virtual string Pack(int stage) => null;
        /// <summary>Put back what Pack gave. Called on a script of its own, before the mission is built at that stage.</summary>
        public virtual void Unpack(int stage, string notes) { }
        /// <summary>Called every frame while the mission runs.</summary>
        public virtual void Tick() { }
        /// <summary>True for a rig of the squad that is not there yet when starting at this stage. Bring it in with Arrive.</summary>
        public virtual bool HoldBack(int stage, string rig) => false;

        // ---- helpers for stage coroutines ----
        protected IEnumerator Say(string speaker, string text, float seconds = 0) => Director.SayRoutine(new DialogueLine(speaker, text, seconds));
        /// <summary>Queue dialogue without blocking the stage.</summary>
        protected void Chatter(string speaker, string text) => Director.QueueLine(new DialogueLine(speaker, text));
        /// <summary>Small talk, speaker then text, pair by pair. Only said when the radio is not already behind; otherwise dropped whole.</summary>
        protected void Aside(params string[] lines) { if (Director.LinesWaiting == 0) for (int i = 0; i + 1 < lines.Length; i += 2) Chatter(lines[i], lines[i + 1]); }
        /// <summary>News that matters now: drops whatever was still waiting, so nobody comments on a fight that is over.</summary>
        protected void Cue(params string[] lines) { Director.HushLines(); for (int i = 0; i + 1 < lines.Length; i += 2) Chatter(lines[i], lines[i + 1]); }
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
        /// <summary>Bring in a rig that was held back. Returns null when the player did not pick it, or it is already here.</summary>
        protected Unit Arrive(string rig, Vector2 pos, float heading)
        {
            if (System.Array.IndexOf(Director.SquadIds, rig) < 0 || Squad.Roster.Contains(rig)) return null; var def = UnitCatalog.Get(rig); return Squad.AddRig(rig, World.Nav.NearestWalkable(pos, def.Move, def.Radius), heading);
        }
        /// <summary>A breather: the crews weld what they can. Every living rig gets back this share of its hull over about two seconds. Good right after a Checkpoint, where a retry starts whole anyway.</summary>
        protected void PatchUp(float share = 0.35f) => Run(Patching(share));
        IEnumerator Patching(float share)
        {
            float spark = 0; for (float t = 0; t < 2; t += Time.deltaTime) { spark -= Time.deltaTime; foreach (var r in Squad.Rigs) { if (r.Hp >= r.MaxHp) continue; r.Heal(r.MaxHp * share * Time.deltaTime / 2); if (spark <= 0) Fx.Play("sparks", r.Position + Random.insideUnitCircle * r.Def.Radius * 0.7f, 90, 0.55f, 0.7f); } if (spark <= 0) { if (Squad.Active != null && Squad.Active.Hp01 < 0.99f) AudioDirector.Play("repair", Squad.Active.Position, 0.4f); spark = 0.28f; } yield return null; }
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
