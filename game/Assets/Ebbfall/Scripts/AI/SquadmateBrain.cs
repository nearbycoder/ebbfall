using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Rigs the player is not driving. Follow keeps a loose formation and shoots what it can reach; Hold stays put; Free fire hunts
    /// near the leader. They step out of the player's way, fall back when badly hurt and use their abilities sensibly.
    /// </summary>
    public class SquadmateBrain : UnitBrain
    {
        Vector2 _hold; SquadOrder _last = (SquadOrder)(-1); bool _moving; float _retreat, _side, _ability, _shift; Vector2 _fightGoal; static readonly List<Vector2> _trail = new List<Vector2>(); static Unit _trailOf; static float _leadHeading;
        protected override void OnAttach() { _side = Seed < 0.5f ? 1 : -1; Alerted = true; Suspicion = 1; _hold = Unit.Pos; }
        protected override float NoticeTime(float d, Unit t) => 0.05f;
        protected override bool NeedsWarning(WeaponDef w) => false;
        public override void SetOrder(Order o) { base.SetOrder(o); _hold = o.Kind == OrderKind.Guard || o.Kind == OrderKind.MoveTo ? o.Point : Unit.Pos; }

        static Unit Leader => SquadController.I != null ? SquadController.I.Active : null;
        /// <summary>In a stealth mission the squad waits for the player to start the shooting.</summary>
        bool WeaponsFree { get { if (!Perception.Stealth || Perception.AlarmOn) return true; var l = Leader; if (l != null && Time.time - l.LastFiredAt < 4) return true; return Time.time - Unit.LastHitAt < 5 || Target != null && Target.Brain != null && Target.Brain.Alerted; } }

        public override void Tick(float dt) { Unit.AiBoost = 1; Alerted = true; base.Tick(dt); }
        protected override void Act(float dt)
        {
            var lead = Leader; if (lead == null || Unit.Tag != "squad") { base.Act(dt); return; } TrackLeader(lead); var order = SquadController.I.Order; if (order != _last) { _last = order; _hold = Unit.Pos; Path.Clear(); }
            bool fight = Target != null && Time.time - LastSeenAt < 3 && WeaponsFree; _retreat -= dt; _ability -= dt;
            if (Unit.Hp01 < 0.28f && _retreat < -4 && Time.time - Unit.LastHitAt < 1.5f) _retreat = 5; if (Unit.Hp01 > 0.5f) _retreat = Mathf.Min(_retreat, 0);
            Vector2 slot = Slot(lead); bool scripted = Order.Kind == OrderKind.MoveTo || Order.Kind == OrderKind.Retreat;
            if (scripted) { if (!Arrived && Go(Order.Point, 2, dt)) Arrived = true; }
            else if (_retreat > 0 && Unit.LastAttacker != null) { Vector2 away = (lead.Pos - Unit.LastAttacker.Pos).normalized; Vector2 p = lead.Pos + away * 8; if (World.I != null) p = World.I.Nav.NearestWalkable(p, Unit.Def.Move, Unit.Def.Radius, 8); Go(p, 2, dt); }
            else if (order == SquadOrder.Hold) Station(_hold, 2.4f, dt);
            else if (order == SquadOrder.FreeFire && fight && (Unit.Pos - lead.Pos).sqrMagnitude < 26 * 26) Hunt(dt);
            else if (fight && (lead.Pos - Unit.Pos).sqrMagnitude < 15 * 15) CombatStation(lead, dt);
            else Follow(lead, slot, dt);
            GiveWay(lead, dt); if (fight && !scripted) { AimAndFire(dt); } else if (!Unit.Control.HasAim) { Unit.Control.HasAim = Unit.Def.HasTurret; Unit.Control.AimPoint = Unit.Pos + Proj.Dir(Unit.Heading + Mathf.Sin(Time.time * 0.4f + Seed * 9) * 25) * 10; }
            if (!WeaponsFree) { Unit.Control.Primary = Unit.Control.Secondary = false; } UseKit(lead, fight, order);
        }

        // ---- movement ----
        static void TrackLeader(Unit l)
        {
            if (_trailOf != l) { _trailOf = l; _trail.Clear(); _leadHeading = l.Heading; } if (_trail.Count == 0 || (_trail[_trail.Count - 1] - l.Pos).sqrMagnitude > 2.2f) { _trail.Add(l.Pos); if (_trail.Count > 24) _trail.RemoveAt(0); } if (l.Velocity.sqrMagnitude > 2) _leadHeading = Mathf.LerpAngle(_leadHeading, Proj.Heading(l.Velocity), 1 - Mathf.Exp(-1.5f * Time.deltaTime));
        }
        int Index(Unit lead) { int n = 0; var r = SquadController.I.Rigs; for (int i = 0; i < r.Count; i++) { if (r[i] == lead) continue; if (r[i] == Unit) return n; n++; } return n; }
        Vector2 Slot(Unit lead)
        {
            int i = Index(lead); float gap = lead.Def.Radius + Unit.Def.Radius; Vector2 off = i == 0 ? new Vector2(-2.6f - gap, gap * 0.5f + 1.5f) : i == 1 ? new Vector2(-2.6f - gap, -gap * 0.5f - 1.5f) : new Vector2(-6.4f - gap, i % 2 == 0 ? 0.4f : -2); Vector2 p = lead.Pos + Unit.Rot(off, _leadHeading);
            if (Standable(p) && Perception.LineClear(lead.Pos, p)) return p; int k = _trail.Count - 1 - (i + 1) * 3; return _trail.Count > 0 ? _trail[Mathf.Clamp(k, 0, _trail.Count - 1)] : lead.Pos;
        }
        void Follow(Unit lead, Vector2 slot, float dt)
        {
            float d = (slot - Unit.Pos).magnitude; if (_moving ? d < 1.1f : d > 2.3f) _moving = !_moving;
            if (!_moving) { Vector2 off = Unit.Pos - lead.Pos; float room = Unit.Def.Radius + lead.Def.Radius + 1.1f; if (off.sqrMagnitude < room * room && !Unit.IsAir) Unit.Control.Move = Avoidance.Bend(Unit, off.normalized * 0.55f, 0.8f); else Station(Unit.Pos, 1, dt); return; }
            // Slow rigs get a tow when they fall behind so the squad is never strung out across the map.
            Unit.AiBoost = Mathf.Lerp(1, 1.75f, Mathf.Clamp01((d - 5) / 12)); Go(slot, 1, dt, Mathf.Clamp(d / 3.5f, 0.45f, 1));
        }
        void CombatStation(Unit lead, float dt)
        {
            Vector2 t = Target.Pos, axis = (t - lead.Pos).normalized, side = new Vector2(-axis.y, axis.x); float ahead, range = Unit.PrimaryRange; switch (Unit.Def.Id) { case "bulwark": ahead = 2; break; case "kestrel": ahead = 1; break; case "lamprey": ahead = 0.5f; break; case "anvil": ahead = -5; break; default: ahead = -0.5f; break; }
            _shift -= dt; if (_shift < 0) { _shift = Random.Range(3f, 6f); int n = Index(lead); _fightGoal = lead.Pos + axis * (ahead - n / 2 * 2.5f) + side * (n % 2 == 0 ? 1 : -1) * (4.6f + n / 2 * 3.6f + Random.Range(-0.6f, 0.9f)); if (Unit.Def.Id == "lamprey") _fightGoal = Vector2.MoveTowards(_fightGoal, t, Mathf.Max(0, (t - _fightGoal).magnitude - range * 0.8f) * 0.7f); if (!Standable(_fightGoal)) _fightGoal = World.I.Nav.NearestWalkable(_fightGoal, Unit.Def.Move, Unit.Def.Radius, 6); }
            if ((_fightGoal - lead.Pos).sqrMagnitude > 100) _shift = 0; Station(_fightGoal, 1.8f, dt); if (Unit.Control.Move.sqrMagnitude < 0.05f) Unit.FaceHeading = Proj.Heading(t - Unit.Pos);
        }
        void Hunt(float dt)
        {
            _shift -= dt; Vector2 t = Target.Pos, from = Unit.Pos - t; float r = Mathf.Clamp(Unit.PrimaryRange * (Unit.Def.Id == "anvil" ? 0.8f : 0.68f), Unit.Primary.Def.MinRange + 2, 22); if (_shift < 0 || (_fightGoal - t).magnitude > Unit.PrimaryRange) { _shift = Random.Range(1.2f, 2.6f); float a = Proj.Heading(from) + _side * (Unit.Def.Speed > 7 ? 45 : 18); _fightGoal = t + Proj.Dir(a) * r; if (!Standable(_fightGoal)) { _side = -_side; _fightGoal = World.I.Nav.NearestWalkable(_fightGoal, Unit.Def.Move, Unit.Def.Radius, 8); } } if (!Sees) Go(LastKnown, 4, dt); else Station(_fightGoal, 1.5f, dt); if (Unit.Control.Move.sqrMagnitude < 0.05f) Unit.FaceHeading = Proj.Heading(-from);
        }
        /// <summary>Clear the lane the player, or a convoy truck, is driving down before they have to push.</summary>
        void GiveWay(Unit lead, float dt)
        {
            if (Unit.DugIn) return; if (lead.IsAir == Unit.IsAir && ClearOf(lead, lead.Control.Move.sqrMagnitude > 0.1f ? lead.Control.Move.normalized * Mathf.Max(3, lead.Velocity.magnitude) : lead.Velocity) || Unit.IsAir) return;
            var all = Unit.All; for (int i = 0; i < all.Count; i++) { var u = all[i]; if (u.Team == Unit.Team && u.Brain is ConvoyBrain c && !c.Arrived && (u.Pos - Unit.Pos).sqrMagnitude < 100 && ClearOf(u, u.Forward * Mathf.Max(4.5f, u.Velocity.magnitude))) return; }
        }
        bool ClearOf(Unit u, Vector2 v)
        {
            float sp = v.magnitude; if (sp < 1.5f) return false; Vector2 dir = v / sp, d = Unit.Pos - u.Pos; float along = Vector2.Dot(d, dir), reach = sp * 0.9f + u.Def.Radius + Unit.Def.Radius; if (along < -0.5f || along > reach) return false;
            float lat = dir.x * d.y - dir.y * d.x, need = u.Def.Radius + Unit.Def.Radius + 0.7f; if (Mathf.Abs(lat) > need) return false; Vector2 side = new Vector2(-dir.y, dir.x) * (lat >= 0 ? 1 : -1); if (!Standable(Unit.Pos + side * 2)) side = Standable(Unit.Pos - side * 2) ? -side : dir; Unit.Control.Move = (side + dir * 0.35f).normalized; Unit.AiBoost = 1.6f; return true;
        }

        // ---- abilities and secondaries ----
        void UseKit(Unit lead, bool fight, SquadOrder order)
        {
            if (Unit.DugIn) { bool leave = !fight && order != SquadOrder.Hold || (lead.Pos - Unit.Pos).sqrMagnitude > 400 && order != SquadOrder.Hold; if (leave && _ability <= 0) { Unit.Control.Ability = true; _ability = 1.5f; } return; }
            if (_ability > 0 || Unit.AbilityReadyIn > 0) return; bool hit = Time.time - Unit.LastHitAt < 0.8f, use = false;
            switch (Unit.Def.Ability)
            {
                case "dash": use = fight && hit && Unit.Hp01 < 0.55f && Unit.Control.Move.sqrMagnitude > 0.3f && Avoidance.DryAhead(Unit, Unit.Control.Move, 9); break;
                case "brace": use = fight && hit && Unit.Hp01 < 0.8f && Target != null && Vector2.Dot((Target.Pos - Unit.Pos).normalized, Unit.Forward) > 0.6f; break;
                case "skip": use = Unit.MissilesInbound > 0 && MissileClose() || hit && Unit.Hp01 < 0.4f; break;
                case "updraft": use = Unit.MissilesInbound > 0 || hit && Unit.Hp01 < 0.45f; break;
                case "weld": { float need = 0; var all = Unit.All; for (int i = 0; i < all.Count; i++) if (all[i].Team == Unit.Team && (all[i].Pos - Unit.Pos).sqrMagnitude < 60) need += 1 - all[i].Hp01; use = need > 0.55f; break; }
                case "dig_in": use = fight && Target != null && (Target.Pos - Unit.Pos).magnitude < Unit.PrimaryRange * 1.25f && (Target.Pos - Unit.Pos).magnitude > 8 && (lead.Pos - Unit.Pos).sqrMagnitude < 200 && lead.Velocity.sqrMagnitude < 9; break;
            }
            if (use) { Unit.Control.Ability = true; _ability = 1; }
            if (fight && Unit.Secondary != null && Target != null) { float d = (Target.Pos - Unit.Pos).magnitude; if (Unit.Secondary.Def.Projectile == ProjectileKind.Mine) Unit.Control.Secondary = d < 9 && hit && !Target.IsAir; else if (Unit.Secondary.Def.Projectile == ProjectileKind.Smoke) Unit.Control.Secondary = lead.Hp01 < 0.4f && Time.time - lead.LastHitAt < 1; else if (Unit.Secondary.Def.Projectile == ProjectileKind.Bomb) Unit.Control.Secondary = d < 2.5f && !Target.IsAir; }
        }
        bool MissileClose() => Unit.MissilesInbound > 0 && Seed * 0.6f + 0.4f > Random.value;
    }
}
