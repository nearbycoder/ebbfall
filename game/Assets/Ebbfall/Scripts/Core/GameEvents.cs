using System;

namespace Ebbfall
{
    /// <summary>Every cross-module notification. Gameplay raises, UI / audio / FX / missions listen.</summary>
    public static class GameEvents
    {
        public static event Action<Unit> UnitSpawned;
        public static event Action<Unit, DamageInfo> UnitDamaged;
        /// <summary>A round reached scenery that can be shot away. True when that was the end of it.</summary>
        public static event Action<Prop, DamageInfo, bool> PropDamaged;
        public static event Action<Unit, DamageInfo> UnitDestroyed;
        public static event Action<Unit> ActiveRigChanged;
        public static event Action<SquadOrder> SquadOrderChanged;
        public static event Action<Objective> ObjectiveChanged;
        public static event Action<DialogueLine> DialogueStarted;
        public static event Action DialogueEnded;
        public static event Action<string, ToastKind> Toast;
        public static event Action<int, int> SalvageChanged;          // mission total, delta
        public static event Action<int> SupportChargesChanged;
        public static event Action<string> CheckpointReached;
        public static event Action<bool> AlarmChanged;                 // stealth missions
        public static event Action<MissionDef> MissionStarted;
        public static event Action<MissionResult> MissionEnded;
        /// <summary>A control hint to show (action, what it does), or (null, null) to take it away. See Hint in Missions/Kit.Prompt.cs.</summary>
        public static event Action<PlayerAction?, string> HintChanged;
        /// <summary>True when the interface draws hints itself; otherwise they are painted beside the rig.</summary>
        public static bool HintHandled => HintChanged != null;
        /// <summary>The interface takes over short words over the battlefield (Fx.Text) and draws them in its own lettering. Returns false when it is not there, and the effects draw them.</summary>
        public static Func<string, UnityEngine.Vector2, UnityEngine.Color, bool> WorldWords;
        public static event Action<string, string> BossChanged;        // unit instance name to show on the boss bar, or null to hide

        public static void RaiseUnitSpawned(Unit u) => UnitSpawned?.Invoke(u);
        public static void RaiseUnitDamaged(Unit u, DamageInfo d) => UnitDamaged?.Invoke(u, d);
        public static void RaisePropDamaged(Prop p, DamageInfo d, bool gone) => PropDamaged?.Invoke(p, d, gone);
        public static void RaiseUnitDestroyed(Unit u, DamageInfo d) => UnitDestroyed?.Invoke(u, d);
        public static void RaiseActiveRigChanged(Unit u) => ActiveRigChanged?.Invoke(u);
        public static void RaiseSquadOrderChanged(SquadOrder o) => SquadOrderChanged?.Invoke(o);
        public static void RaiseObjectiveChanged(Objective o) => ObjectiveChanged?.Invoke(o);
        public static void RaiseDialogueStarted(DialogueLine l) => DialogueStarted?.Invoke(l);
        public static void RaiseDialogueEnded() => DialogueEnded?.Invoke();
        public static void RaiseToast(string text, ToastKind kind = ToastKind.Info) => Toast?.Invoke(text, kind);
        public static void RaiseSalvageChanged(int total, int delta) => SalvageChanged?.Invoke(total, delta);
        public static void RaiseSupportChargesChanged(int n) => SupportChargesChanged?.Invoke(n);
        public static void RaiseCheckpointReached(string id) => CheckpointReached?.Invoke(id);
        public static void RaiseAlarmChanged(bool on) => AlarmChanged?.Invoke(on);
        public static void RaiseMissionStarted(MissionDef d) => MissionStarted?.Invoke(d);
        public static void RaiseMissionEnded(MissionResult r) => MissionEnded?.Invoke(r);
        public static void RaiseHintChanged(PlayerAction? action, string words) => HintChanged?.Invoke(action, words);
        public static void RaiseBossChanged(string unitName, string title) => BossChanged?.Invoke(unitName, title);
    }
}
