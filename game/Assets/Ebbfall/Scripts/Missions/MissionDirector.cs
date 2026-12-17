using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Runs one mission: builds the world, steps through stages, tracks objectives, decides win or loss.</summary>
    public class MissionDirector : MonoBehaviour
    {
        public static MissionDirector I { get; private set; }
        public MissionDef Def { get; private set; }
        public MissionScript Script { get; private set; }
        public readonly List<Objective> Objectives = new List<Objective>();
        public DialogueLine CurrentLine { get; private set; }
        public float Elapsed { get; private set; }
        public int Salvage { get; private set; }
        public int Kills { get; private set; }
        public int RigsLost { get; private set; }
        public int Stage { get; private set; }
        public int CheckpointStage { get; private set; }
        public bool Over { get; private set; }
        /// <summary>Skirmish wave reached.</summary>
        public int Wave;
        /// <summary>Everything the player chose to bring, held back or not.</summary>
        public string[] SquadIds { get; private set; } = Array.Empty<string>();
        readonly Queue<DialogueLine> _queue = new Queue<DialogueLine>();

        /// <summary>The place nearest to want where a rig can stand without its hull lying over one that is there already. Starts near a wall or the edge of a map used to pile the squad up.</summary>
        static Vector2 Space(Vector2 start, Vector2 want, float heading, UnitDef def)
        {
            var nav = World.I.Nav; Vector2 first = nav.NearestWalkable(want, def.Move, def.Radius); bool Free(Vector2 p) { foreach (var r in SquadController.I.Rigs) { float need = r.Def.Radius + def.Radius + 1.1f; if ((r.Position - p).sqrMagnitude < need * need) return false; } return true; }
            // By road, not in a straight line: the far side of a low wall is a long drive away, and a rig left there misses the first half of the mission.
            var road = new List<Vector2>(); bool Near(Vector2 p) { if (!nav.FindPath(p, start, def.Move, def.Radius, road)) return false; float far = 0; Vector2 at = p; foreach (var q in road) { far += (q - at).magnitude; at = q; } return far < (start - p).magnitude + 3; }
            if (Free(first)) return first;
            for (int ring = 1; ring <= 4; ring++) for (int k = 0; k < 12; k++)
            {
                var p = want + Proj.Dir(heading + 180 + (k % 2 == 0 ? k : -k - 1) * 15) * (ring * 1.7f); if (nav.IsWalkable(p, def.Move, def.Radius) && Free(p) && Near(p)) return p;
            }
            return first;
        }

        public static MissionDirector Begin(MissionDef def, string[] squad, int stage = 0, float elapsed = 0, int salvage = 0)
        {
            var go = new GameObject("Mission"); var d = go.AddComponent<MissionDirector>(); I = d;
            d.Def = def; d.Stage = d.CheckpointStage = stage; d.Elapsed = elapsed; d.Salvage = salvage;
            d.SquadIds = squad; d.Script = def.Create(); d.Script.Director = d;
            var b = new MapBuilder(); d.Script.BuildMap(b);
            World.Create(b.Map, def.Ambience); SquadController.Create(); CameraRig.Create();
            d.Script.Prepare(stage);
            Vector2 start = d.Script.StartPoint(stage); float h = d.Script.StartHeading(stage);
            for (int i = 0; i < squad.Length; i++)
            {
                if (d.Script.HoldBack(stage, squad[i])) continue; var def2 = UnitCatalog.Get(squad[i]); var off = Proj.Dir(h + 180) * (i * 2.6f) + Proj.Dir(h + 90) * ((i % 2 == 0 ? 1 : -1) * (i == 0 ? 0 : 1.8f));
                SquadController.I.AddRig(squad[i], Space(start, start + off, h, def2), h);
            }
            SquadController.I.SetDeckGunCharges(def.DeckGunCharges);
            CameraRig.I.SnapTo(start);
            AudioDirector.Music(def.Ambience.MusicId); AudioDirector.Ambient(def.Ambience.AmbientLoop);
            GameEvents.UnitDestroyed += d.OnUnitDestroyed;
            GameEvents.RaiseMissionStarted(def);
            d.StartCoroutine(d.RunStages()); d.StartCoroutine(d.DialoguePump());
            return d;
        }
        void OnDestroy() { GameEvents.UnitDestroyed -= OnUnitDestroyed; if (I == this) I = null; }

        IEnumerator RunStages()
        {
            yield return null;
            var stages = Script.Stages();
            for (; Stage < stages.Length && !Over; Stage++) yield return StartCoroutine(stages[Stage]);
            if (!Over) Finish(true, null);
        }
        void Update() { if (Over) return; Elapsed += Time.deltaTime; Script.Tick(); Waves.Boredom(this, Time.deltaTime); }

        void OnUnitDestroyed(Unit u, DamageInfo d)
        {
            if (Over) return;
            if (u.Team == Team.Authority) Kills++;
            if (u.Tag == "squad") { RigsLost++; StartCoroutine(CheckSquad()); }
        }
        IEnumerator CheckSquad() { yield return new WaitForSeconds(1.2f); if (!Over && SquadController.I.Rigs.Count == 0) Lose("All rigs lost."); }

        public void AddSalvage(int n) { Salvage += n; GameEvents.RaiseSalvageChanged(Salvage, n); }

        // ---- objectives ----
        public Objective AddObjective(string id, string text, Func<IEnumerable<Vector2>> markers, int target, bool optional)
        {
            var o = Objectives.Find(x => x.Id == id); if (o == null) { o = new Objective { Id = id }; Objectives.Add(o); }
            o.Text = text; o.Markers = markers; o.Target = target; if (target == 0) o.Count = 0; o.Optional = optional; o.State = ObjectiveState.Active; GameEvents.RaiseObjectiveChanged(o); return o;
        }
        public Objective Find(string id) => Objectives.Find(x => x.Id == id);
        public void CompleteObjective(string id) { var o = Find(id); if (o == null || o.State != ObjectiveState.Active) return; o.State = ObjectiveState.Done; o.SecondsLeft = -1; if (o.Target > 0) o.Count = o.Target; GameEvents.RaiseObjectiveChanged(o); }
        public void FailObjective(string id) { var o = Find(id); if (o == null || o.State != ObjectiveState.Active) return; o.State = ObjectiveState.Failed; GameEvents.RaiseObjectiveChanged(o); }
        public void SetCount(string id, int n) { var o = Find(id); if (o == null || o.Count == n) return; o.Count = n; GameEvents.RaiseObjectiveChanged(o); if (o.Target > 0 && n >= o.Target) CompleteObjective(id); }
        public void SetCheckpoint(int stage, string label) { CheckpointStage = stage; GameEvents.RaiseCheckpointReached(label); }

        // ---- dialogue ----
        public void QueueLine(DialogueLine l) => _queue.Enqueue(l);
        /// <summary>Lines queued behind the one on the air.</summary>
        public int LinesWaiting => _queue.Count;
        /// <summary>Drop everything not yet said: the moment has passed.</summary>
        public void HushLines() => _queue.Clear();
        public IEnumerator SayRoutine(DialogueLine l) { _queue.Enqueue(l); yield return null; while (!Over && (CurrentLine == l || _queue.Contains(l))) yield return null; }
        /// <summary>The interface asks the radio to let something else be read first. It is obeyed for three seconds at most.</summary>
        public static Func<bool> HoldLine;
        IEnumerator DialoguePump()
        {
            while (true)
            {
                if (_queue.Count == 0) { yield return null; continue; }
                for (float t = 0; t < 3 && HoldLine != null && HoldLine(); t += Time.deltaTime) yield return null; if (_queue.Count == 0) continue;
                CurrentLine = _queue.Dequeue(); GameEvents.RaiseDialogueStarted(CurrentLine); AudioDirector.Voice(CurrentLine.Speaker, CurrentLine.Text, CurrentLine.Seconds);
                yield return new WaitForSeconds(CurrentLine.Seconds); CurrentLine = null; GameEvents.RaiseDialogueEnded(); yield return new WaitForSeconds(0.15f);
            }
        }

        // ---- ending ----
        public void Lose(string reason) => Finish(false, reason);
        public void Finish(bool won, string reason)
        {
            if (Over) return; Over = true;
            var opt = Objectives.Find(o => o.Optional);
            var r = new MissionResult { Mission = Def, Won = won, Reason = reason, Time = Elapsed, Kills = Kills, RigsLost = RigsLost, Salvage = Salvage, OptionalDone = opt != null && opt.State == ObjectiveState.Done, Wave = Wave };
            r.Bells = won ? 1 + (RigsLost == 0 ? 1 : 0) + (r.OptionalDone || (opt == null && Elapsed <= Def.ParTime) ? 1 : 0) : 0;
            GameEvents.RaiseMissionEnded(r);
        }

        /// <summary>Remove everything belonging to the mission.</summary>
        public static void TearDown()
        {
            for (int i = Unit.All.Count - 1; i >= 0; i--) Unit.All[i].Despawn();
            if (SquadController.I != null) Destroy(SquadController.I.gameObject);
            if (CameraRig.I != null) Destroy(CameraRig.I.gameObject);
            if (World.I != null) Destroy(World.I.gameObject);
            if (I != null) Destroy(I.gameObject);
        }
    }
}
