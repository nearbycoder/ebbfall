using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>A bot that plays missions by driving the active rig toward objective markers and shooting what it sees.</summary>
    public class Autopilot : MonoBehaviour
    {
        static Autopilot _i; public bool God;
        public static void Enable(bool god) { if (_i == null) { _i = new GameObject("Autopilot").AddComponent<Autopilot>(); DontDestroyOnLoad(_i.gameObject); } _i.God = god; }
        void Update()
        {
            var s = SquadController.I; if (s == null) return;
            if (s.ControlOverride == null) s.ControlOverride = Drive;
            if (God) foreach (var r in s.Rigs) r.Invulnerable = true;
        }
        UnitControl Drive(Unit u) => default;
    }
}
