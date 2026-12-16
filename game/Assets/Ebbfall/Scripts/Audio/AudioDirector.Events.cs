using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public static partial class AudioDirector
    {
        static readonly Dictionary<Objective, int> _seen = new Dictionary<Objective, int>();
        static float _liveAt = float.MaxValue; static bool _hooked; static float _wasPrimary = 1, _wasSecondary = 1; static Unit _wasActive;
        static bool Live => MissionDirector.I != null && Clock >= _liveAt;

        static void Hook()
        {
            if (_hooked) return; _hooked = true;
            GameEvents.UnitSpawned += u => AttachEngine(u);
            GameEvents.UnitDamaged += OnDamaged;
            GameEvents.UnitDestroyed += (u, d) => NoteCombat(u.Position, .3f);
            GameEvents.ActiveRigChanged += u => { if (Live) PlayUi("swap_rig"); };
            GameEvents.SquadOrderChanged += o => { if (Live) PlayUi("order"); };
            GameEvents.ObjectiveChanged += OnObjective;
            GameEvents.CheckpointReached += _ => PlayUi("checkpoint");
            GameEvents.SalvageChanged += (total, delta) => { if (delta > 0) PlayUi("pickup_salvage"); };
            GameEvents.AlarmChanged += on => { _alarmFloor = on ? .7f : 0; if (on) PlayUi("alarm"); };
            GameEvents.BossChanged += (unit, title) => _bossFloor = string.IsNullOrEmpty(unit) && string.IsNullOrEmpty(title) ? 0 : .85f;
            GameEvents.MissionStarted += _ => { TakeListener(); _seen.Clear(); _liveAt = Clock + .6f; _wasActive = null; };
            GameEvents.MissionEnded += OnMissionEnded;
            Game.StateChanged += OnState; if (Game.I != null && Game.I.State != GameState.Boot && Game.I.State != GameState.Playing) OnState(Game.I.State);
        }

        static void OnDamaged(Unit u, DamageInfo d)
        {
            bool ours = u.Team == Team.Halyard, byUs = d.Source != null && d.Source.Team == Team.Halyard;
            if (ours || byUs) NoteCombat(u.Position, u.IsPlayerControlled ? .12f : .05f);
        }

        static void OnObjective(Objective o)
        {
            int key = (int)o.State * 100000 + o.Count; bool known = _seen.TryGetValue(o, out int old); _seen[o] = key;
            if (known && old == key) return;
            if (o.State == ObjectiveState.Done) PlayUi("objective_done"); else if (o.State == ObjectiveState.Failed) PlayUi("objective_fail");
            else PlayUi("objective_new", known ? .6f : 1f);
        }

        static void OnMissionEnded(MissionResult r)
        {
            _bossFloor = _alarmFloor = _script = 0; _heat = 0; _liveAt = float.MaxValue; _dimUntil = Clock + (r.Won ? 5.2f : 6f);
            PlayUi(r.Won ? "mission_win" : "mission_lose");
        }

        static void OnState(GameState s)
        {
            // Screens may ask for something else; asking twice for the same track is harmless.
            switch (s)
            {
                case GameState.Title: Music("title", 2.5f); Ambient("amb_water", .4f); break;
                case GameState.Campaign: case GameState.Briefing: case GameState.Garage: Music("garage", 1.8f); Ambient("amb_town", .45f); break;
                case GameState.Debrief: StopBattlefield(); Music("garage", 4f); Ambient("amb_town", .4f); break;
                case GameState.Epilogue: case GameState.Credits: Music("ending", 2.5f); Ambient("amb_water", .5f); break;
                case GameState.Loading: StopBattlefield(); _script = _heat = _bossFloor = _alarmFloor = 0; _liveAt = float.MaxValue; _dimUntil = 0; break;
            }
        }

        /// <summary>A soft breech clack when the slow guns of the rig you are driving come back.</summary>
        static void TickReload()
        {
            var s = SquadController.I; var u = s != null ? s.Active : null;
            if (u != _wasActive || u == null) { _wasActive = u; _wasPrimary = _wasSecondary = 1; if (u == null) return; _wasPrimary = u.PrimaryReady01; _wasSecondary = u.SecondaryReady01; return; }
            if (Came(ref _wasPrimary, u.PrimaryReady01, u.Def.Primary) | Came(ref _wasSecondary, u.SecondaryReady01, u.Def.Secondary)) PlayUi("reload_ready");
        }
        static bool Came(ref float was, float now, string weapon)
        {
            bool edge = was < 1 && now >= 1; was = now; if (!edge || string.IsNullOrEmpty(weapon)) return false;
            return WeaponCatalog.All.TryGetValue(weapon, out var w) && w.Cooldown >= 2f;
        }
    }
}
