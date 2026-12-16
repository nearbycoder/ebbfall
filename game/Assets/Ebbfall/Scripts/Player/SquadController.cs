using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>The player's rigs: which one is being driven, what the rest are doing, deck-gun call-ins.</summary>
    [DefaultExecutionOrder(-40)]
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
        /// <summary>Every rig the mission started with, living or lost, in slot order. The HUD keeps lost rigs on the roster.</summary>
        public readonly List<string> Roster = new List<string>();
        readonly List<Unit> _slots = new List<Unit>();
        /// <summary>Rig in a squad slot, or null when it has been lost.</summary>
        public Unit InSlot(int i) => i >= 0 && i < _slots.Count && _slots[i] != null && _slots[i].Alive ? _slots[i] : null;

        public static SquadController Create()
        {
            var s = new GameObject("Squad").AddComponent<SquadController>(); I = s; PlayerInput.Flush(); return s;
        }
        void OnDestroy() { if (I == this) I = null; }

        public Unit AddRig(string id, Vector2 pos, float heading)
        {
            // Garage levels go on before the rig is built, so its stats and art are right from the first frame.
            var u = Unit.SpawnWithUpgrades(id, pos, heading, Team.Halyard, "squad", UpgradeCatalog.SavedLevels(id)); Rigs.Add(u); Roster.Add(id); _slots.Add(u);
            u.OnDestroyed += (x, d) => OnRigLost(x);
            if (Active == null) SetActive(u);
            return u;
        }
        void OnRigLost(Unit u)
        {
            Rigs.Remove(u); if (Active != u) return; Active = null; if (Rigs.Count == 0) return;
            // Hand over to whoever is nearest the fight, not whoever happens to be first.
            Unit best = Rigs[0]; float bd = float.MaxValue; foreach (var r in Rigs) { float d = (r.Position - u.Position).sqrMagnitude * (r.Hp01 < 0.25f ? 3 : 1); if (d < bd) { bd = d; best = r; } } SetActive(best);
        }
        public void SetActive(Unit u)
        {
            if (u == null || u == Active) return;
            if (Active != null) { Active.IsPlayerControlled = false; Active.Control = default; }
            Active = u; u.IsPlayerControlled = true; u.Control = default; u.PulseRing(); AudioDirector.PlayUi("swap", 0.7f); GameEvents.RaiseActiveRigChanged(u);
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

        // ---- swapping ----
        public void SwapTo(int slot) { var u = InSlot(slot); if (u != null) SetActive(u); }
        public void Cycle(int dir)
        {
            if (Rigs.Count < 2 || Active == null) return; int i = Rigs.IndexOf(Active); SetActive(Rigs[(i + dir + Rigs.Count) % Rigs.Count]);
        }
        public void CycleOrder() => SetOrder((SquadOrder)(((int)Order + 1) % 3));
    }
}
