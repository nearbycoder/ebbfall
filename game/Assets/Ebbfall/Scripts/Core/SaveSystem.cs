using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    [Serializable] public class MissionRecord { public string Id; public int Bells; public float BestTime; }
    [Serializable] public class RigUpgrades { public string RigId; public int[] Levels = new int[4]; }
    /// <summary>A job that is half done: all that "Last checkpoint" needs, so that it outlives the game being closed. Mission is empty when there is none. See Game.Waiting.</summary>
    [Serializable] public class SavedRun { public string Mission = "", Label = "", Notes = ""; public int Stage, Salvage; public float Time; public string[] Squad = new string[0]; public Difficulty Difficulty; }

    [Serializable]
    public class SettingsData
    {
        public float Master = 0.9f, Music = 0.7f, Sfx = 0.9f, Radio = 0.9f;
        public float ScreenShake = 1f;
        public bool Subtitles = true, DamageNumbers = false, HighContrastMarkers = false, ReduceFlashes = false, Fullscreen = false;
        public float UiScale = 1f;
        public int Quality = 2; // 0 low, 1 medium, 2 high
        /// <summary>Controller rumble and phone buzz, 0 (off) to 1.</summary>
        public float Vibration = 0.8f;
        /// <summary>How strongly stick and thumb aim is pulled onto machines, 0 (off) to 1.</summary>
        public float AimAssist = 1f;
        /// <summary>Size of the thumb rings and buttons on a touch screen, 0.75 to 1.35.</summary>
        public float TouchScale = 1f;
        /// <summary>Left-handed: drive with the right stick or thumb, aim with the left.</summary>
        public bool SwapSticks = false;
    }

    [Serializable]
    public class SaveData
    {
        public int Version = 1;
        public Difficulty Difficulty = Difficulty.Choppy;
        public int Salvage;
        public int SkirmishBest;
        public bool SeenEnding;
        public List<string> UnlockedRigs = new List<string> { "kestrel", "bulwark" };
        public List<MissionRecord> Missions = new List<MissionRecord>();
        public List<RigUpgrades> Upgrades = new List<RigUpgrades>();
        public SettingsData Settings = new SettingsData();
        public SavedRun Run = new SavedRun();

        /// <summary>A change of weather is meant for the job that is waiting as well.</summary>
        public void SetDifficulty(Difficulty d) { Difficulty = d; Run.Difficulty = d; }
        public MissionRecord Record(string id) => Missions.Find(m => m.Id == id);
        public bool IsComplete(string id) => Record(id) != null;
        public int UpgradeLevel(string rig, UpgradeTrack t)
        {
            var u = Upgrades.Find(x => x.RigId == rig);
            return u == null ? 0 : u.Levels[(int)t];
        }
        public void SetUpgradeLevel(string rig, UpgradeTrack t, int level)
        {
            var u = Upgrades.Find(x => x.RigId == rig);
            if (u == null) { u = new RigUpgrades { RigId = rig }; Upgrades.Add(u); }
            u.Levels[(int)t] = level;
        }
    }

    public static class SaveSystem
    {
        // -savekey NAME lets a test of the saving itself write, in a drawer of its own: the player's save has another name and is neither read nor written.
        static readonly string Test = UiArgs.Get("savekey"), Key = Testing ? "ebbfall.test." + Test : "ebbfall.save.v1"; public static bool Testing => !string.IsNullOrEmpty(Test);
        static SaveData _data;
        /// <summary>When true (autopilot / tests) nothing is written to disk.</summary>
        public static bool ReadOnly = Testing;
        public static event Action SettingsChanged;

        public static SaveData Data => _data ??= Load();

        static SaveData Load()
        {
            try
            {
                var json = PlayerPrefs.GetString(Key, "");
                if (!string.IsNullOrEmpty(json)) return JsonUtility.FromJson<SaveData>(json) ?? new SaveData();
            }
            catch (Exception e) { Debug.LogWarning("Save unreadable, starting fresh: " + e.Message); }
            return new SaveData();
        }

        public static void Save()
        {
            if (ReadOnly && !Testing) return;
            PlayerPrefs.SetString(Key, JsonUtility.ToJson(Data));
            PlayerPrefs.Save();
        }

        /// <summary>Throw a test's save away.</summary>
        public static void Wipe() { if (!Testing) return; _data = null; PlayerPrefs.DeleteKey(Key); PlayerPrefs.Save(); }

        public static void NotifySettingsChanged() { Save(); SettingsChanged?.Invoke(); }

        /// <summary>Erase campaign progress but keep the player's settings.</summary>
        public static void ResetCampaign()
        {
            var s = Data.Settings; var best = Data.SkirmishBest;
            _data = new SaveData { Settings = s, SkirmishBest = best };
            Save();
        }
    }
}
