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
            I = this; DontDestroyOnLoad(gameObject); Application.targetFrameRate = -1; QualitySettings.vSyncCount = 1; Application.runInBackground = true;
            GameEvents.MissionEnded += OnMissionEnded;
            GameEvents.CheckpointReached += _ => { var d = MissionDirector.I; if (d != null) { _checkpointStage = d.CheckpointStage; _checkpointTime = d.Elapsed; _checkpointSalvage = d.Salvage; } };
        }
        void Start() { UiRoot.Create(); if (!Dev.DevBoot.TryRun()) SetState(GameState.Title); }

        public void SetState(GameState s) { State = s; StateChanged?.Invoke(s); }

        /// <summary>Campaign screen picks a mission: go to its briefing with the default squad.</summary>
        public void OpenBriefing(MissionDef m) { Mission = m; Squad = (string[])m.Squad.Clone(); SetState(GameState.Briefing); }

        public void StartMission(MissionDef m, string[] squad) { Mission = m; Squad = squad; _checkpointStage = 0; _checkpointTime = 0; _checkpointSalvage = 0; StartCoroutine(Load()); }
        /// <summary>Test harness entry: start at a given stage.</summary>
        public void DevStart(MissionDef m, string[] squad, int stage) { Mission = m; Squad = squad; _checkpointStage = stage; _checkpointTime = 0; _checkpointSalvage = 0; StartCoroutine(Load()); }
        public void RetryCheckpoint() => StartCoroutine(Load());
        public void RestartMission() { _checkpointStage = 0; _checkpointTime = 0; _checkpointSalvage = 0; StartCoroutine(Load()); }

        IEnumerator Load()
        {
            SetPaused(false); SetState(GameState.Loading); yield return null; yield return null;
            MissionDirector.TearDown(); yield return null; yield return Resources.UnloadUnusedAssets();
            MissionDirector.Begin(Mission, Squad, _checkpointStage, _checkpointTime, _checkpointSalvage); yield return null; yield return null;
            SetState(GameState.Playing);
        }

        void OnMissionEnded(MissionResult r) { LastResult = r; if (r.Won) Bank(r); StartCoroutine(ToDebrief(r)); }
        IEnumerator ToDebrief(MissionResult r) { yield return new WaitForSeconds(r.Won ? 2.5f : 2f); SetState(GameState.Debrief); }

        static void Bank(MissionResult r)
        {
            var d = SaveSystem.Data; d.Salvage += r.Salvage;
            if (r.Mission.IsSkirmish) { SaveSystem.Save(); return; }
            var rec = d.Record(r.Mission.Id); if (rec == null) { rec = new MissionRecord { Id = r.Mission.Id, BestTime = r.Time }; d.Missions.Add(rec); }
            rec.Bells = Mathf.Max(rec.Bells, r.Bells); rec.BestTime = Mathf.Min(rec.BestTime, r.Time);
            foreach (var u in r.Mission.Unlocks) if (!d.UnlockedRigs.Contains(u)) d.UnlockedRigs.Add(u);
            SaveSystem.Save();
        }

        public void LeaveMission(GameState to) { SetPaused(false); MissionDirector.TearDown(); SetState(to); }
        public void SetPaused(bool p) { if (Paused == p) return; Paused = p; Time.timeScale = p ? 0 : 1; PauseChanged?.Invoke(p); }
    }
}
