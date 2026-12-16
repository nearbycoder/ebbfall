using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>The player's rigs: which one is being driven, what the rest are doing, deck-gun call-ins.</summary>
    public partial class SquadController : MonoBehaviour
    {
        public static SquadController I { get; private set; }
        public readonly List<Unit> Rigs = new List<Unit>();      // living rigs, in squad slot order
        public Unit Active { get; private set; }
        public SquadOrder Order { get; private set; } = SquadOrder.Follow;
        public int DeckGunCharges { get; private set; }
        /// <summary>World point under the cursor / right stick.</summary>
        public Vector2 AimPoint;
        public bool InputEnabled = true;
        /// <summary>When set, replaces human input entirely (autopilot, cutscenes).</summary>
        public System.Func<Unit, UnitControl> ControlOverride;

        public static SquadController Create()
        {
            var s = new GameObject("Squad").AddComponent<SquadController>(); I = s; return s;
        }
        void OnDestroy() { if (I == this) I = null; }

        public Unit AddRig(string id, Vector2 pos, float heading)
        {
            var u = Unit.Spawn(id, pos, heading, Team.Halyard, "squad"); Rigs.Add(u);
            for (int i = 0; i < 4; i++) u.Upgrades[i] = SaveSystem.Data.UpgradeLevel(id, (UpgradeTrack)i);
            u.OnDestroyed += (x, d) => OnRigLost(x);
            if (Active == null) SetActive(u);
            return u;
        }
        void OnRigLost(Unit u) { Rigs.Remove(u); if (Active == u) { Active = null; if (Rigs.Count > 0) SetActive(Rigs[0]); } }
        public void SetActive(Unit u)
        {
            if (u == null || u == Active) return;
            if (Active != null) Active.IsPlayerControlled = false;
            Active = u; u.IsPlayerControlled = true; GameEvents.RaiseActiveRigChanged(u);
        }
        public void SetOrder(SquadOrder o) { Order = o; GameEvents.RaiseSquadOrderChanged(o); }
        public void SetDeckGunCharges(int n) { DeckGunCharges = n; GameEvents.RaiseSupportChargesChanged(n); }
        /// <summary>Call the Constancy's deck gun onto a point. Returns false with no charges left.</summary>
        public bool FireDeckGun(Vector2 at)
        {
            if (DeckGunCharges <= 0) return false;
            SetDeckGunCharges(DeckGunCharges - 1); LaunchDeckGun(at); return true;
        }
        partial void LaunchDeckGun(Vector2 at);
    }
}
