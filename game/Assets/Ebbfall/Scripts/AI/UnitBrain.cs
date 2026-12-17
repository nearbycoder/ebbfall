using System;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>What a unit has been told to do. Brains interpret orders according to their archetype.</summary>
    public enum OrderKind { Idle, Guard, MoveTo, AttackMove, FollowPath, Escort, Attack, Retreat, Patrol }

    public class Order
    {
        public OrderKind Kind; public Vector2 Point; public Vector2[] Path; public Unit Target; public float Radius = 4; public bool Loop;
        public static Order Guard(Vector2 p, float radius = 14) => new Order { Kind = OrderKind.Guard, Point = p, Radius = radius };
        public static Order MoveTo(Vector2 p) => new Order { Kind = OrderKind.MoveTo, Point = p };
        public static Order AttackMove(Vector2 p) => new Order { Kind = OrderKind.AttackMove, Point = p };
        public static Order FollowPath(Vector2[] path, bool loop = false) => new Order { Kind = OrderKind.FollowPath, Path = path, Loop = loop };
        public static Order Patrol(params Vector2[] path) => new Order { Kind = OrderKind.Patrol, Path = path, Loop = true };
        public static Order Escort(Unit u, float radius = 6) => new Order { Kind = OrderKind.Escort, Target = u, Radius = radius };
        public static Order Attack(Unit u) => new Order { Kind = OrderKind.Attack, Target = u };
        public static Order Retreat(Vector2 p) => new Order { Kind = OrderKind.Retreat, Point = p };
    }

    /// <summary>Picks the brain named in UnitDef.Brain. Missions can register their own, e.g. for a boss.</summary>
    public static class BrainFactory
    {
        static readonly Dictionary<string, Func<GameObject, UnitBrain>> _custom = new Dictionary<string, Func<GameObject, UnitBrain>>();
        /// <summary>Use a custom brain for an archetype id: BrainFactory.Register("boss_marrow", go =&gt; go.AddComponent&lt;MarrowBrain&gt;()).</summary>
        public static void Register(string id, Func<GameObject, UnitBrain> make) => _custom[id] = make;
        public static UnitBrain Attach(Unit u)
        {
            var go = u.gameObject; UnitBrain b;
            if (_custom.TryGetValue(u.Def.Brain, out var f)) b = f(go);
            else switch (u.Def.Brain)
            {
                case "swarm": b = go.AddComponent<SwarmBrain>(); break;
                case "flanker": b = go.AddComponent<FlankerBrain>(); break;
                case "line": b = go.AddComponent<LineBrain>(); break;
                case "artillery": b = go.AddComponent<ArtilleryBrain>(); break;
                case "gunship": b = go.AddComponent<GunshipBrain>(); break;
                case "turret": b = go.AddComponent<TurretBrain>(); break;
                case "searchlight": b = go.AddComponent<SearchlightBrain>(); break;
                case "convoy": b = go.AddComponent<ConvoyBrain>(); break;
                case "boss_marrow": b = go.AddComponent<MarrowBrain>(); break;
                case "boss_foreclosure": b = go.AddComponent<ForeclosureBrain>(); break;
                default: b = u.Team == Team.Halyard && u.Def.Ability != null ? go.AddComponent<SquadmateBrain>() : (UnitBrain)go.AddComponent<LineBrain>(); break;
            }
            b.Attach(u); return b;
        }
    }

    /// <summary>
    /// Drives one unit by writing Unit.Control. The base class looks, listens, remembers, follows orders and handles aiming and
    /// trigger discipline; archetypes decide how to move in a fight. Battle calls Tick once per frame.
    /// </summary>
    public class UnitBrain : MonoBehaviour
    {
        public Unit Unit; public Order Order = new Order { Kind = OrderKind.Idle };
        /// <summary>Current hostile this brain is fighting, if any.</summary>
        public Unit Target;
        /// <summary>0..1. Stealth: how close this unit is to noticing the player. 1 = alerted.</summary>
        public float Suspicion;
        public bool Alerted;
        public bool Arrived;                 // reached the end of MoveTo / FollowPath
        public virtual void SetOrder(Order o) { Order = o; Arrived = false; Home = o.Kind == OrderKind.Guard || o.Kind == OrderKind.AttackMove ? o.Point : Unit != null ? Unit.Pos : Home; _leg = 0; Path.Clear(); if (o.Kind == OrderKind.Attack || o.Kind == OrderKind.AttackMove) { Suspicion = 1; Alerted = true; } }

        // ---- convoy options, settable on any brain but only used by ConvoyBrain ----
        /// <summary>Gap kept to the vehicle ahead on the same path.</summary>
        public float Spacing = 6.5f;
        /// <summary>Stop while a hostile is within StopRange.</summary>
        public bool StopForEnemies; public float StopRange = 13;
        /// <summary>When above 0, wait until a squad rig is within this distance.</summary>
        public float EscortRange;

        /// <summary>Where this unit returns to when a fight is over.</summary>
        public Vector2 Home;
        public Vector2 LastKnown { get; protected set; }
        public float LastSeenAt { get; protected set; } = -99;
        protected readonly PathFollower Path = new PathFollower(); protected Avoidance.Stuck Stuck; protected int _leg; protected bool Sees; protected float Seed;
        /// <summary>The target is in view but every round stops at something low in between: for how long, up to three seconds.</summary>
        protected float ShortFor; bool _short; protected bool MustMoveUp => ShortFor > 1.2f && !Unit.IsAir && !Unit.Def.IsBoss && Unit.Def.Move != MoveKind.Static;
        float _think, _acquired = -99, _lookUntil; Vector2 _lookAt, _aimErr, _errGoal; float _errT; readonly Trigger _p = new Trigger(), _s = new Trigger();
        class Trigger { public float Wait, Windup; public bool Armed; public Vector2 Locked; public int Fired = -1; }

        internal void Attach(Unit u) { Unit = u; Home = u.Pos; Seed = Random.value; _think = Random.value * 0.25f; OnAttach(); }
        protected virtual void OnAttach() { }

        /// <summary>One frame of thought. Sets Unit.Control.</summary>
        public virtual void Tick(float dt)
        {
            Unit.Control = default; Unit.FaceHeading = null; _think -= dt; if (_think <= 0) { float step = 0.2f + Random.value * 0.07f; _think = step; Look(step); _short = Sees && Target != null && Perception.Short(Unit, Target); Decide(); }
            ShortFor = Mathf.Clamp(ShortFor + (_short ? dt : -dt), 0, 3);
            if (Target != null && (!Target.Alive || !Unit.Hostile(Unit.Team, Target.Team))) { Target = null; Sees = false; }
            _errT -= dt; if (_errT <= 0) { _errT = Random.Range(0.5f, 1.1f); _errGoal = Random.insideUnitCircle; } _aimErr = Vector2.Lerp(_aimErr, _errGoal, 1 - Mathf.Exp(-3 * dt));
            Act(dt);
        }

        // ---- senses ----
        protected virtual float NoticeTime(float dist01, Unit t) => Perception.Stealth ? Mathf.Lerp(0.45f, 2.2f, dist01) * (t.LitUntil > Time.time ? 0.5f : 1) : Mathf.Lerp(0.05f, 0.4f, dist01);
        void Look(float step)
        {
            Unit best = null; float bs = float.MaxValue; var all = Unit.All; bool authority = Unit.Team == Team.Authority;
            if (Order.Kind == OrderKind.Attack && Order.Target != null && Order.Target.Alive) { best = Order.Target; Sees = Perception.CanSee(Unit, best); LastKnown = best.Pos; LastSeenAt = Time.time; if (Sees) Perception.Report(best, Unit); Set(best); Alerted = true; return; }
            for (int i = 0; i < all.Count; i++)
            {
                var o = all[i]; if (!Unit.Hostile(Unit.Team, o.Team) || !o.IsTargetable) continue; float d = (o.Pos - Unit.Pos).magnitude; if (d > Unit.Def.SightRange || !CanHurt(o)) continue; float s = Score(o, d); if (s >= bs) continue; if (!Perception.CanSee(Unit, o)) continue; bs = s; best = o;
            }
            if (best != null)
            {
                float d = (best.Pos - Unit.Pos).magnitude; if (!Alerted) { Suspicion += step / NoticeTime(Mathf.Clamp01(d / Mathf.Max(1, Unit.Def.SightRange)), best); _lookAt = best.Pos; _lookUntil = Time.time + 2.5f; if (Suspicion >= 1) { Suspicion = 1; Alert(best.Pos); Share(); } else { Sees = false; return; } }
                Sees = true; LastKnown = best.Pos; LastSeenAt = Time.time; Perception.Report(best, Unit); Set(best); return;
            }
            Sees = false;
            // Nothing in view. Trust a fresh report from a neighbour, or the alarm.
            if (authority && (Alerted || Perception.AlarmOn)) for (int i = 0; i < all.Count; i++) { var o = all[i]; if (!Unit.Hostile(Unit.Team, o.Team) || !o.IsTargetable || !CanHurt(o)) continue; if (Perception.LastSeen(o, 2.5f, out var pos, out var by) && (Perception.AlarmOn || by != null && (by.Pos - Unit.Pos).sqrMagnitude < 22 * 22)) { LastKnown = pos; LastSeenAt = Time.time - 0.5f; if (Target == null) Set(o); break; } }
            if (Target != null && Time.time - LastSeenAt > 5) Target = null;
            if (!Alerted) Suspicion = Mathf.Max(0, Suspicion - step * 0.22f); else if (Time.time - LastSeenAt > (Perception.Stealth ? 11 : 16) && !Perception.AlarmOn && Order.Kind != OrderKind.AttackMove && Order.Kind != OrderKind.Attack) { Alerted = false; Suspicion = 0.35f; }
        }
        void Set(Unit t) { if (t == Target) return; Target = t; _acquired = Time.time; _aimErr = Random.insideUnitCircle * 1.6f; _p.Armed = _s.Armed = false; }
        protected bool CanHurt(Unit o) { var a = Unit.Primary; var b = Unit.Secondary; return o.IsAir ? a != null && a.Def.HitsAir || b != null && b.Def.HitsAir : true; }
        /// <summary>Lower is better. Nearby, already engaged, wounded and valuable targets first; crowded ones last.</summary>
        protected virtual float Score(Unit o, float dist) { float s = dist; if (o == Target) s -= 4; s -= o.Def.Threat * 0.35f + (1 - o.Hp01) * 2; if (Unit.Team == Team.Authority) { s += Perception.Attackers(o, this) * 1.6f; if (o.IsPlayerControlled) s -= Balance.Nerve * 2; } return s; }
        /// <summary>Become fully alert and look toward a point.</summary>
        public virtual void Alert(Vector2 at) { if (!Alerted) { Alerted = true; _acquired = Time.time; } Suspicion = 1; if (Time.time - LastSeenAt > 1) { LastKnown = at; LastSeenAt = Time.time - 1.5f; } _lookAt = at; _lookUntil = Time.time + 3; }
        void Share() { var all = Unit.All; for (int i = 0; i < all.Count; i++) { var u = all[i]; if (u != Unit && u.Team == Unit.Team && u.Brain != null && !u.Brain.Alerted && (u.Pos - Unit.Pos).sqrMagnitude < (Perception.Stealth ? 100 : 324)) u.Brain.Alert(LastKnown); } }
        public virtual void OnAttacked(Unit by) { if (Unit.IsPlayerControlled) return; if (!Alerted) { Alert(by.Pos); Share(); } if (Target == null) { LastKnown = by.Pos; LastSeenAt = Time.time - 1; } _lookAt = by.Pos; _lookUntil = Time.time + 2; }
        public virtual void OnNoise(Vector2 at, float dist01, Unit by)
        {
            if (Alerted) { if (Target == null && Time.time - LastSeenAt > 2) { LastKnown = at; LastSeenAt = Time.time - 2; } return; } Suspicion = Mathf.Min(1, Suspicion + Mathf.Lerp(Perception.Stealth ? 0.6f : 1, 0.08f, dist01)); _lookAt = at; _lookUntil = Time.time + 3.5f; if (Suspicion >= 1) { Alert(at); Share(); }
        }

        // ---- behaviour ----
        /// <summary>Slow decisions, about five times a second.</summary>
        protected virtual void Decide() { }
        protected bool MayFight => Order.Kind != OrderKind.Retreat && Order.Kind != OrderKind.MoveTo && Order.Kind != OrderKind.FollowPath;
        protected float Leash => Order.Kind == OrderKind.Guard ? Order.Radius + 8 : Order.Kind == OrderKind.Idle ? 18 : Order.Kind == OrderKind.Escort ? Order.Radius + 7 : 1e4f;
        protected Vector2 Anchor => Order.Kind == OrderKind.Escort && Order.Target != null ? Order.Target.Pos : Home;
        protected virtual void Act(float dt)
        {
            bool fresh = Target != null && Time.time - LastSeenAt < 3.5f;
            if (fresh && MayFight) { bool tooFar = (Unit.Pos - Anchor).sqrMagnitude > Leash * Leash; if (tooFar) { Go(Anchor, 2, dt); AimAndFire(dt); } else if (MustMoveUp) { Go(Target.Pos, 3.5f, dt); AimAndFire(dt); } else Fight(dt); }
            else if (Alerted && MayFight && Time.time - LastSeenAt < 11 && (LastKnown - Anchor).sqrMagnitude < Leash * Leash * 1.2f && LastSeenAt > -50) { Go(LastKnown, 3, dt); if ((Unit.Pos - LastKnown).sqrMagnitude < 12) LastSeenAt = Mathf.Min(LastSeenAt, Time.time - 8.5f); Glance(); AimAndFire(dt); }
            else { FollowOrder(dt); Glance(); if (fresh) AimAndFire(dt); }
        }
        /// <summary>Move and shoot with a live target. Default: hold still and fire.</summary>
        protected virtual void Fight(float dt) { Unit.FaceHeading = Proj.Heading(Target.Pos - Unit.Pos); AimAndFire(dt); }
        protected void Glance() { if (Time.time < _lookUntil && !Unit.Control.HasAim) { Unit.Control.HasAim = true; Unit.Control.AimPoint = _lookAt; if (Unit.Control.Move == Vector2.zero) Unit.FaceHeading = Proj.Heading(_lookAt - Unit.Pos); } }

        protected virtual void FollowOrder(float dt)
        {
            switch (Order.Kind)
            {
                case OrderKind.Idle: case OrderKind.Guard: case OrderKind.Attack:
                    Vector2 slot = Order.Kind == OrderKind.Guard && (Unit.Pos - Home).magnitude < Mathf.Max(3, Order.Radius * 0.6f) ? Unit.Pos : Home; if ((Unit.Pos - slot).magnitude > 2) Go(slot, 1.5f, dt); else Idle(dt); break;
                case OrderKind.MoveTo: case OrderKind.AttackMove: case OrderKind.Retreat: if (!Arrived && Go(Order.Point, 2.2f, dt)) { Arrived = true; Home = Order.Point; } if (Arrived) Idle(dt); break;
                case OrderKind.Escort: if (Order.Target == null || !Order.Target.Alive) { Home = Unit.Pos; Order = Order.Guard(Unit.Pos, 10); break; } float a = Seed * 360 + Time.time * 3; Go(Order.Target.Pos + Proj.Dir(a) * Order.Radius * 0.75f, 1.6f, dt); break;
                case OrderKind.FollowPath: case OrderKind.Patrol:
                    if (Order.Path == null || Order.Path.Length == 0 || Arrived) { Idle(dt); break; } if (Go(Order.Path[Mathf.Min(_leg, Order.Path.Length - 1)], 2.4f, dt, Order.Kind == OrderKind.Patrol ? 0.55f : 1)) { _leg++; if (_leg >= Order.Path.Length) { if (Order.Loop) _leg = 0; else { Arrived = true; Home = Unit.Pos; } } } break;
            }
        }
        protected virtual void Idle(float dt)
        {
            Vector2 v = Avoidance.Bend(Unit, Vector2.zero, 0.4f); Unit.Control.Move = v; if (Unit.Def.HasTurret && !Unit.Control.HasAim) { float h = Unit.Heading + Mathf.Sin(Time.time * 0.35f + Seed * 20) * 38; Unit.Control.HasAim = true; Unit.Control.AimPoint = Unit.Pos + Proj.Dir(h) * 10; }
        }

        /// <summary>Drive toward a point along a path, avoiding neighbours and incoming fire. True on arrival.</summary>
        protected bool Go(Vector2 goal, float arrive, float dt, float speed = 1, float spread = 1.2f)
        {
            Vector2 dir = Path.Direction(Unit, goal, arrive); bool there = dir == Vector2.zero; Vector2 want = dir * speed; if (Battle.I.Shots.InDanger(Unit.Pos, Unit.Def.Radius, Unit.Team, out var away)) want = (away + want * 0.3f).normalized;
            want = Avoidance.Bend(Unit, want, spread); want = Stuck.Apply(Unit, want, dt); if (Stuck.Count > 2) { Path.Clear(); } Unit.Control.Move = want; return there || Stuck.Count > 5 && (Unit.Pos - goal).sqrMagnitude < 36;
        }
        /// <summary>Keep station at a point without pathing jitter: only moves when out of place.</summary>
        protected void Station(Vector2 at, float slack, float dt) { if ((Unit.Pos - at).magnitude > slack) Go(at, slack * 0.6f, dt); else { Vector2 v = Vector2.zero; if (Battle.I.Shots.InDanger(Unit.Pos, Unit.Def.Radius, Unit.Team, out var away)) v = away; Unit.Control.Move = Avoidance.Bend(Unit, v, 0.8f); } }
        protected bool Standable(Vector2 p) => World.I == null || World.I.Map.InBounds(p, 3) && World.I.Nav.IsWalkable(p, Unit.Def.Move, Unit.Def.Radius);

        // ---- gunnery ----
        /// <summary>Aim at a target, leading imperfectly. Error shrinks the longer the target is tracked and grows with its speed.</summary>
        protected Vector2 AimAt(Unit t, WeaponSlot s)
        {
            float d = Vector2.Distance(t.Pos, Unit.Pos), settle = Mathf.Clamp01((Time.time - _acquired) / 5), err, lead; if (Unit.Team == Team.Authority) { err = Balance.AimError; lead = Balance.Lead * (0.8f + 0.4f * Seed); } else { err = 2f; lead = 0.75f; }
            err *= Mathf.Lerp(1.5f, 0.7f, settle) * (0.7f + t.Velocity.magnitude * 0.09f); float fly = s == null || s.Def.Speed > 400 ? 0 : s.Def.Projectile == ProjectileKind.Mortar ? Mathf.Clamp(d / s.Def.Speed, 0.65f, 2.6f) : d / s.Def.Speed;
            return t.Pos + t.Velocity * fly * lead + _aimErr * d * err * Mathf.Deg2Rad;
        }
        protected virtual void AimAndFire(float dt)
        {
            if (Target == null) return; bool vis = Sees || Time.time - LastSeenAt < 0.6f; Vector2 at = vis ? AimAt(Target, Unit.Primary) : LastKnown; Unit.Control.HasAim = true; Unit.Control.AimPoint = at; if (Unit.HoldFire) return;
            Unit.Control.Primary = Pull(_p, Unit.Primary, Target, dt, true); Unit.Control.Secondary = Pull(_s, Unit.Secondary, Target, dt, false); if (_p.Windup > 0 && _p.Windup < 0.16f) Unit.Control.AimPoint = _p.Locked;
        }
        /// <summary>Heavy guns and missiles take more of the target's attention than machine guns.</summary>
        static float TokenCost(WeaponDef w) => w.Projectile == ProjectileKind.Bullet ? 1 : w.Projectile == ProjectileKind.Flak ? 1.2f : 2;
        protected virtual bool NeedsWarning(WeaponDef w) => Unit.Team == Team.Authority && (w.Projectile == ProjectileKind.Shell || w.Projectile == ProjectileKind.Missile);
        bool Pull(Trigger g, WeaponSlot s, Unit t, float dt, bool main)
        {
            if (s == null) return false; if (s.BurstLeft > 0) return true; if (g.Wait > 0) { g.Wait -= dt; return false; } float d = Vector2.Distance(t.Pos, Unit.Pos) - t.Def.Radius * 0.5f; bool indirect = s.Def.Projectile == ProjectileKind.Missile || s.Def.Projectile == ProjectileKind.Mortar;
            bool ok = s.Cool <= 0.02f && d <= Unit.EffectiveRange(s) * 0.97f && d >= s.Def.MinRange && (t.IsAir ? s.Def.HitsAir : s.Def.HitsGround) && t.IsTargetable && Time.time - _acquired > Balance.Reaction * (Unit.Team == Team.Authority ? 1 : 0.5f) && (indirect ? Time.time - LastSeenAt < 1.5f : Sees) && !(_short && Perception.Flat(s.Def));
            if (ok && s.Def.Projectile != ProjectileKind.Missile && s.Def.Projectile != ProjectileKind.Arc) ok = Mathf.Abs(Mathf.DeltaAngle(Unit.GunHeading, Proj.Heading(Unit.Control.AimPoint - Unit.Pos))) < (s.Def.Projectile == ProjectileKind.Bullet ? 9 : 5) + (Unit.Def.HasTurret ? 0 : 8);
            if (ok && !indirect && Unit.Team == Team.Authority && AllyInTheWay(t)) ok = false; if (!ok) { if (!g.Armed) return false; g.Windup -= dt; if (g.Windup <= 0) g.Armed = false; return false; }
            if (!g.Armed)
            {
                float hold = s.Def.Burst * s.Def.BurstInterval + (NeedsWarning(s.Def) ? Balance.Telegraph : 0) + 0.5f; if (!Perception.TakeToken(this, t, TokenCost(s.Def) * (Unit.Def.Move == MoveKind.Static ? 0.7f : 1), hold)) { g.Wait = Random.Range(0.2f, 0.5f); return false; }
                g.Armed = true; g.Windup = NeedsWarning(s.Def) ? Balance.Telegraph : 0; if (g.Windup > 0) { Unit.Telegraph(g.Windup); if (s.Def.Projectile == ProjectileKind.Missile) AudioDirector.Play("missile_lock", t.Pos, 0.6f); else AudioDirector.Play("gun_ready", Unit.Pos, 0.5f); }
            }
            if (g.Windup > 0) { bool was = g.Windup >= 0.16f; g.Windup -= dt; if (was && g.Windup < 0.16f) g.Locked = Unit.Control.AimPoint; if (g.Windup > 0) return false; }
            g.Armed = false; g.Wait = Unit.Team == Team.Authority ? (Balance.Pace - 0.82f + Random.Range(0, 0.35f)) * Mathf.Max(0.4f, s.Def.Cooldown * 0.5f) : 0; return true;
        }
        bool AllyInTheWay(Unit t)
        {
            Vector2 a = Unit.Pos, ab = t.Pos - a; float l = ab.magnitude; if (l < 2) return false; ab /= l; var all = Unit.All; for (int i = 0; i < all.Count; i++) { var u = all[i]; if (u == Unit || u.Team != Unit.Team || u.IsAir) continue; Vector2 d = u.Pos - a; float k = Vector2.Dot(d, ab); if (k < 0.5f || k > l - 1) continue; if ((d - ab * k).sqrMagnitude < u.Def.Radius * u.Def.Radius * 0.7f) return true; } return false;
        }
    }
}
