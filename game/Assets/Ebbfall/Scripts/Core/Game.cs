using System;
using System.Collections;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>App root and top-level flow. The only object in the Boot scene.</summary>
    public class Game : MonoBehaviour
    {
        public static Game I { get; private set; }
        public static event Action<GameState> StateChanged;
        public GameState State { get; private set; } = GameState.Boot;
        public bool Paused { get; private set; }
        public static event Action<bool> PauseChanged;
        public MissionDef Mission { get; private set; }
        public string[] Squad = { "kestrel", "bulwark" };
        public MissionResult LastResult { get; private set; }
        int _checkpointStage; float _checkpointTime; int _checkpointSalvage;

        void Awake()
        {
            if (I != null) { Destroy(gameObject); return; }
            I = this; DontDestroyOnLoad(gameObject); Application.targetFrameRate = Phone.App ? 60 : -1; QualitySettings.vSyncCount = 1; Application.runInBackground = true; Phone.Begin();      // left alone, a phone app runs at 30
            GameEvents.MissionEnded += OnMissionEnded;
            GameEvents.CheckpointReached += OnCheckpoint;
        }
        void Start() { UiRoot.Create(); if (!Dev.DevBoot.TryRun()) SetState(GameState.Title); }

        public void SetState(GameState s) { State = s; Phone.Settle(s, Paused); StateChanged?.Invoke(s); }

        /// <summary>Campaign screen picks a mission: go to its briefing with the default squad.</summary>
        public void OpenBriefing(MissionDef m) { Mission = m; Squad = (string[])m.Squad.Clone(); SetState(GameState.Briefing); }

        public void StartMission(MissionDef m, string[] squad) { Mission = m; Squad = squad; Forget(); StartCoroutine(Load()); }
        /// <summary>Test harness entry: start at a given stage.</summary>
        public void DevStart(MissionDef m, string[] squad, int stage) { Mission = m; Squad = squad; _checkpointStage = stage; _checkpointTime = 0; _checkpointSalvage = 0; StartCoroutine(Load()); }
        public void RetryCheckpoint() => StartCoroutine(Load());
        public void RestartMission() { Forget(); StartCoroutine(Load()); }

        // ---- a job that is half done outlives the game being closed ----
        /// <summary>The stored job that can be carried on with, or null. One that this version of the game does not know, or has made shorter, does not count.</summary>
        public static SavedRun Waiting
        {
            get
            {
                var r = SaveSystem.Data.Run; var m = r == null || string.IsNullOrEmpty(r.Mission) ? null : MissionCatalog.Get(r.Mission); if (m == null || r.Stage < 1 || r.Squad.Length == 0) return null;
                foreach (var rig in r.Squad) if (Array.IndexOf(UnitCatalog.PlayerRigs, rig) < 0) return null; return r.Stage < m.Create().Stages().Length ? r : null;
            }
        }
        /// <summary>Back to the stored checkpoint, exactly as "Last checkpoint" would go there.</summary>
        public void CarryOn()
        {
            var r = Waiting; if (r == null) return; Mission = MissionCatalog.Get(r.Mission); Squad = (string[])r.Squad.Clone(); SaveSystem.Data.Difficulty = r.Difficulty;
            _checkpointStage = r.Stage; _checkpointTime = r.Time; _checkpointSalvage = r.Salvage; if (!string.IsNullOrEmpty(r.Notes)) try { Mission.Create().Unpack(r.Stage, r.Notes); } catch (Exception e) { Debug.LogWarning("Notes of the stored job unreadable: " + e.Message); } RetryCheckpoint();
        }
        void OnCheckpoint(string label)
        {
            var d = MissionDirector.I; if (d == null) return; _checkpointStage = d.CheckpointStage; _checkpointTime = d.Elapsed; _checkpointSalvage = d.Salvage; if (d.Def.IsSkirmish) return;
            SaveSystem.Data.Run = new SavedRun { Mission = d.Def.Id, Stage = d.CheckpointStage, Time = d.Elapsed, Salvage = d.Salvage, Squad = (string[])Squad.Clone(), Difficulty = SaveSystem.Data.Difficulty, Label = label, Notes = d.Script.Pack(d.CheckpointStage) }; SaveSystem.Save();
        }
        /// <summary>From the first minute again. A watch at the lighthouse has no checkpoints and leaves the job that is waiting alone.</summary>
        void Forget() { _checkpointStage = 0; _checkpointTime = 0; _checkpointSalvage = 0; if (Mission.IsSkirmish || SaveSystem.Data.Run.Mission == "") return; SaveSystem.Data.Run = new SavedRun(); SaveSystem.Save(); }
        /// <summary>The game is being left or closed, and a phone or a browser may not bring it back. What a retry would find can have changed since the checkpoint, so it is written down again.</summary>
        void Stow() { var d = MissionDirector.I; var r = SaveSystem.Data.Run; if (d == null || r.Mission != d.Def.Id || r.Stage != d.CheckpointStage) return; r.Notes = d.Script.Pack(r.Stage); SaveSystem.Save(); }
        void OnApplicationPause(bool away) { if (away) { Stow(); Shelve(); } }
        void OnApplicationFocus(bool here) { if (!here) { Stow(); Shelve(); } }
        /// <summary>A phone put away in the middle of a job, or with its notices pulled down over it: the job waits behind the pause menu.</summary>
        void Shelve() { var d = MissionDirector.I; if (Phone.App && State == GameState.Playing && d != null && !d.Over) SetPaused(true); }
        void OnApplicationQuit() => Stow();

        IEnumerator Load()
        {
            SetPaused(false); SetState(GameState.Loading); yield return null; yield return null;
            MissionDirector.TearDown(); yield return null; yield return Resources.UnloadUnusedAssets();
            MissionDirector.Begin(Mission, Squad, _checkpointStage, _checkpointTime, _checkpointSalvage); yield return null; yield return null;
            SetState(GameState.Playing);
        }

        void OnMissionEnded(MissionResult r) { LastResult = r; if (r.Won) Bank(r); else Stow(); StartCoroutine(ToDebrief(r)); }
        IEnumerator ToDebrief(MissionResult r) { yield return new WaitForSeconds(r.Won ? 2.5f : 2f); SetState(GameState.Debrief); }

        static void Bank(MissionResult r)
        {
            var d = SaveSystem.Data; d.Salvage += r.Salvage;
            if (r.Mission.IsSkirmish) { SaveSystem.Save(); return; }
            var rec = d.Record(r.Mission.Id); if (rec == null) { rec = new MissionRecord { Id = r.Mission.Id, BestTime = r.Time }; d.Missions.Add(rec); }
            rec.Bells = Mathf.Max(rec.Bells, r.Bells); rec.BestTime = Mathf.Min(rec.BestTime, r.Time);
            foreach (var u in r.Mission.Unlocks) if (!d.UnlockedRigs.Contains(u)) d.UnlockedRigs.Add(u);
            if (d.Run.Mission == r.Mission.Id) d.Run = new SavedRun(); SaveSystem.Save();
        }

        public void LeaveMission(GameState to) { SetPaused(false); Stow(); MissionDirector.TearDown(); SetState(to); }
        public void SetPaused(bool p) { if (Paused == p) return; Paused = p; Time.timeScale = p ? 0 : 1; Phone.Settle(State, p); PauseChanged?.Invoke(p); }
    }
}
