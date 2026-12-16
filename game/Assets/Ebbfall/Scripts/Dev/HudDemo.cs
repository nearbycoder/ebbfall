using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Everything the in-play interface can say, all asked for at once, so the queue, the sizes and the collisions can be photographed: add -ui hud to a harness run.
    /// -ui boss puts up the chain, -ui order walks through the squad orders, -ui trouble stuns, hunts and drowns the rig, fires the deck gun and loses a rig of the crew.
    /// </summary>
    static class HudDemo
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot() { string m = UiArgs.Get("ui"); if (m == "hud" || m == "boss" || m == "order" || m == "trouble") GameEvents.MissionStarted += _ => MissionDirector.I.StartCoroutine(Play(m)); }

        static System.Collections.IEnumerator Play(string mode)
        {
            yield return new WaitForSeconds(5.5f); var d = MissionDirector.I; var sq = SquadController.I; var foe = Unit.Nearest(Vector2.zero, 999, u => u.Team == Team.Authority);
            if (mode == "order") { for (int i = 0; i < 6; i++) { sq.SetOrder((SquadOrder)((i + 1) % 3)); yield return new WaitForSeconds(2.2f); } yield break; }
            if (mode == "boss") { if (foe == null) yield break; GameEvents.RaiseBossChanged(foe.Label, "Captain Stroud's landship"); foe.Invulnerable = false; for (int i = 0; i < 9 && foe != null && foe.Alive; i++) { yield return new WaitForSeconds(1.1f); foe.TakeDamage(new DamageInfo { Amount = foe.MaxHp * 0.12f, Point = foe.Position, Source = sq.Active }); } yield break; }
            if (mode == "trouble")
            {
                foe = null; sq.SetDeckGunCharges(3); sq.Active.Stun(1.6f); yield return new WaitForSeconds(2.6f); var at = sq.Active.Position; var hunter = Unit.Spawn("auditor", at + new Vector2(17, 3), 180, Team.Authority); yield return new WaitForSeconds(4.5f); sq.FireDeckGun(hunter != null ? hunter.Position : at + new Vector2(12, 0)); yield return new WaitForSeconds(2.2f); if (hunter != null && hunter.Alive) hunter.Kill(); d.AddSalvage(30); yield return new WaitForSeconds(1.5f);
                var lost = sq.InSlot(1); if (lost != null) lost.Kill(); yield return new WaitForSeconds(3); sq.SwapTo(2); yield return new WaitForSeconds(1.5f); sq.SwapTo(0); yield return new WaitForSeconds(1.5f); float dry = World.I.Map.WaterLevel; World.I.RaiseWater(World.I.Map.HeightAt(sq.Active.Position) + 0.75f, 1); yield return new WaitForSeconds(3.2f); World.I.RaiseWater(dry, 1); yield break;
            }
            SaveSystem.Data.Settings.DamageNumbers = true; GameEvents.RaiseToast("Tanker 2 is under fire", ToastKind.Bad); GameEvents.RaiseToast("Pump house secure", ToastKind.Good);
            GameEvents.RaiseDialogueStarted(new DialogueLine("jory", "I can see the first one from here. It has a little roof. Who builds a toll station with a little roof?")); yield return new WaitForSeconds(0.8f); d.AddSalvage(45); GameEvents.RaiseCheckpointReached("Second toll station"); GameEvents.RaiseAlarmChanged(true);
            d.Objectives.Add(new Objective { Id = "demo1", Text = "Hold the pump house", State = ObjectiveState.Active, Progress01 = 0.4f, SecondsLeft = 42, Markers = () => new[] { new Vector2(40, 60) } }); d.Objectives.Add(new Objective { Id = "demo2", Text = "Find the missing sounding book", State = ObjectiveState.Active, Optional = true, Target = 3, Count = 1, Markers = () => new[] { new Vector2(10, 12) } }); foreach (var o in d.Objectives) GameEvents.RaiseObjectiveChanged(o);
            yield return new WaitForSeconds(3); GameEvents.RaiseDialogueEnded(); GameEvents.RaiseHintChanged(PlayerAction.Primary, "put a shell in it");
            for (int i = 0; i < 12 && sq.Active != null; i++) { var me = sq.Active; if (me.Hp01 < 0.3f) break; me.TakeDamage(new DamageInfo { Amount = me.MaxHp * 0.09f, Direction = Proj.Dir(i * 77), Point = me.Position, Source = foe }); yield return new WaitForSeconds(0.9f); }
            GameEvents.RaiseHintChanged(null, null);
        }
    }
}
