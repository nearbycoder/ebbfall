using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Foreclosure, Stroud's landship: grinds forward on its orders with both batteries working different targets, and walks a
    /// ringed broadside across the squad. Gets quicker as it is hurt. Missions may subclass or replace it through BrainFactory.
    /// </summary>
    public class ForeclosureBrain : UnitBrain
    {
        /// <summary>0, 1 or 2: rises at two thirds and one third hull.</summary>
        public int Phase => Unit.Hp01 > 0.66f ? 0 : Unit.Hp01 > 0.33f ? 1 : 2;
        protected float Broadside = 7; float _bearing, _shift; Vector2 _goal;
        protected override float Score(Unit o, float dist) => dist - (o.IsPlayerControlled ? 5 : 0);
        /// <summary>Raised once when its plating tears open, at two fifths hull.</summary>
        public event System.Action Breached; bool _torn;
        public override void Tick(float dt)
        {
            base.Tick(dt); if (_torn || Unit.Hp01 > 0.4f) return; _torn = true; if (Unit.Dress != null) Unit.Dress.Open = true;
            Fx.Play("explosion_large", Unit.Pos, 0, 1, 2.5f); Fx.Play("debris_ceramic", Unit.Pos, 0, 1.6f, 2.5f); AudioDirector.Play("explosion_large", Unit.Pos); Fx.Shake(0.7f, Unit.Pos); Breached?.Invoke();
        }
        protected override void Decide()
        {
            if (Target == null) return; _shift -= 0.23f; if (_shift > 0) return; _shift = 6; Vector2 from = Unit.Pos - Target.Pos; _bearing = Proj.Heading(from) + Random.Range(-45f, 45f); float range = Phase == 2 ? 9 : 14; _goal = Target.Pos + Proj.Dir(_bearing) * range; if (World.I != null) _goal = World.I.Nav.NearestWalkable(_goal, Unit.Def.Move, Unit.Def.Radius, 14);
        }
        protected override void Fight(float dt)
        {
            if (_goal != Vector2.zero && (_goal - Unit.Pos).magnitude > 2.5f) Go(_goal, 2, dt, Phase == 2 ? 1.25f : 0.9f); if (Unit.Control.Move.sqrMagnitude < 0.05f) Unit.FaceHeading = Proj.Heading(Target.Pos - Unit.Pos); AimAndFire(dt);
            Broadside -= dt; if (Broadside > 0 || !Sees) return; Broadside = (Phase == 0 ? 13 : Phase == 1 ? 10 : 7.5f) * Balance.Pace;
            // A line of shells laid across where the target is heading: run along it and you are caught, cut across and you are clear.
            Vector2 c = Target.Pos + Target.Velocity * 0.9f, axis = Target.Velocity.sqrMagnitude > 2 ? Target.Velocity.normalized : new Vector2(-(Target.Pos - Unit.Pos).normalized.y, (Target.Pos - Unit.Pos).normalized.x); int n = 4 + Phase; var w = WeaponCatalog.Copy("deck_gun"); w.DamageAmount = 46 * Balance.EnemyDamage; w.SplashRadius = 2.5f; w.ImpactFx = "explosion_medium";
            for (int i = 0; i < n; i++) Battle.I.Shots.Incoming(c + axis * ((i - (n - 1) * 0.5f) * 4.1f), w, Unit.Team, 1.15f + i * 0.14f, 0); Fx.Shake(0.3f, Unit.Pos); AudioDirector.Play("fire_cannon", Unit.Pos);
        }
    }

    /// <summary>
    /// Old Marrow. The excavator walks its orders and barely notices people. Its plating shrugs off everything while it stands on its
    /// four crawlers; each one lost slows it and makes it throw more. With the last gone it drops, the shutter over the core blows
    /// open and the heart can be shot. The hull bar counts crawlers and core together.
    /// Missions: spawn "old_marrow" facing 0 or 180 (it crab-walks and never turns), give it MoveTo or FollowPath, listen to LegBroken and CoreOpened.
    /// </summary>
    public class MarrowBrain : UnitBrain
    {
        public const string LegTag = "marrow_leg";
        /// <summary>The four crawlers, destroyed ones set to null. Ordinary units, so markers and aim assist work on them.</summary>
        public readonly Unit[] Legs = new Unit[4];
        public int LegsLeft { get { int n = 0; foreach (var l in Legs) if (l != null && l.Alive) n++; return n; } }
        public bool CoreOpen { get; private set; }
        /// <summary>Raised when a crawler goes, with the number still standing.</summary>
        public event System.Action<int> LegBroken;
        public event System.Action CoreOpened;
        /// <summary>Where the bucket wheel bites.</summary>
        public Vector2 Wheel => Unit.Pos + Unit.Rot(Unit.Art.Wheel != null ? Unit.Art.WheelMount : new Vector3(5.4f, 0, 0), Unit.Heading);

        static readonly Vector3[] Feet = { new Vector3(2.55f, -2.85f), new Vector3(2.55f, 2.85f), new Vector3(-2.65f, -2.85f), new Vector3(-2.65f, 2.85f) };
        float _lob = 4, _grind, _ring = 3, _crush, _dust, _core; bool _built;
        protected override bool NeedsWarning(WeaponDef w) => false;

        void Build()
        {
            _built = true; Unit.HeadingLock = Unit.Heading = Mathf.Abs(Mathf.DeltaAngle(Unit.Heading, 180)) < 90 ? 180 : 0; Unit.BodyRadius = 3; Unit.Shielded = Unit.Untargetable = true; var feet = Unit.Art.Legs ?? Feet;
            for (int i = 0; i < 4; i++)
            {
                int n = i; var l = Unit.Spawn("marrow_leg", Unit.Pos + Unit.Rot(feet[i], Unit.Heading), Unit.Heading, Unit.Team, LegTag); if (l.Brain != null) { Destroy(l.Brain); l.Brain = null; } l.Parent = Unit; l.ParentOffset = feet[i]; l.MaxHp = l.Hp = Unit.MaxHp * 0.16f; l.OnDestroyed += (u, d) => Broken(n); Legs[i] = l;
            }
            _core = Unit.MaxHp * 0.36f;
        }
        void Broken(int i)
        {
            Legs[i] = null; if (Unit == null || !Unit.Alive) return; Unit.Dress?.BreakLeg(i); int left = LegsLeft; Unit.SpeedMultiplier = left / 4f; Fx.Shake(0.8f, Unit.Pos); AudioDirector.Play("land_thud", Unit.Pos); LegBroken?.Invoke(left); if (left > 0) { GameEvents.RaiseToast(left == 1 ? "One crawler left" : left + " crawlers left", ToastKind.Good); _lob = Mathf.Min(_lob, 1.2f); return; }
            CoreOpen = true; Unit.Shielded = Unit.Untargetable = false; Unit.BodyRadius = 2.6f; Unit.Hp = _core; if (Unit.Dress != null) { Unit.Dress.Open = true; Unit.Dress.WheelSpeed = 0.35f; } Fx.Play("explosion_boss", Unit.Pos, 0, 0.8f, 1.5f); Fx.Play("dust_land", Unit.Pos, 0, 5); AudioDirector.Play("explosion_large", Unit.Pos); Fx.Shake(1, Unit.Pos); GameEvents.RaiseToast("The core is open", ToastKind.Good); CoreOpened?.Invoke();
        }
        protected override void Fight(float dt) { if (Order.Kind == OrderKind.Guard || Order.Kind == OrderKind.Idle) Unit.Control.Move = Vector2.zero; else FollowOrder(dt); }
        public override void Tick(float dt)
        {
            if (!_built) Build(); base.Tick(dt); if (!CoreOpen) { float h = _core; foreach (var l in Legs) if (l != null && l.Alive) h += l.Hp; Unit.Hp = Mathf.Min(Unit.Hp, h); }
            if (Target != null && Time.time - LastSeenAt < 4)
            {
                _lob -= dt; if (_lob <= 0) { _lob = (CoreOpen ? 3 : Mathf.Lerp(3.4f, 6.5f, LegsLeft / 4f)) * Balance.Pace; Lob(); }
                // With its heart bare it vents in rings. Stand in the gap.
                if (CoreOpen) { _ring -= dt; if (_ring <= 0) { _ring = 5.5f * Balance.Pace; Vent(); } }
            }
            float walk = Unit.Velocity.magnitude; _dust -= dt; if (_dust <= 0 && walk > 0.15f) { _dust = 0.16f; foreach (var l in Legs) if (l != null && l.Alive) Fx.Play("dust", l.Pos + Random.insideUnitCircle * 1.4f, Proj.Heading(-Unit.Velocity), 1.5f); }
            // Scenery in the way is eaten.
            _crush -= dt; if (_crush <= 0) { _crush = 0.4f; if (World.I != null && walk > 0.1f) { World.I.SplashProps(Wheel, 2.6f, 160, DamageKind.Ram, null); World.I.SplashProps(Unit.Pos, 4, 120, DamageKind.Ram, null); } if (!CoreOpen) Fx.Play("impact_dirt", Wheel + new Vector2(Random.Range(-1f, 1f), -0.6f), 90, 1.6f); }
            // Bucket wheel: anything in front of the hull is ground down, friend or foe alike.
            _grind -= dt; if (_grind > 0) return; _grind = 0.3f; Vector2 wheel = Wheel; Battle.I.Shots.AddHazard(wheel + Unit.Forward * 1.5f, 4, 0.35f, Unit.Team); var all = Unit.All; for (int i = all.Count - 1; i >= 0; i--) { if (i >= all.Count) continue; var u = all[i]; if (u == Unit || u.Parent == Unit || u.IsAir || !u.IsTargetable) continue; float r = 2.1f + u.Def.Radius * 0.7f; if ((u.Pos - wheel).sqrMagnitude > r * r) continue; Vector2 d = (u.Pos - Unit.Pos).normalized; u.Push(d * 12); u.TakeDamage(new DamageInfo { Amount = 16 * (u.Team == Team.Halyard ? Balance.EnemyDamage : 1), Kind = DamageKind.Ram, Source = Unit, Point = wheel, Direction = d }); Fx.Play("sparks", u.Pos, 0, 1.4f, 1); }
        }
        WeaponDef _rock;
        WeaponDef Rock { get { if (_rock == null) { _rock = WeaponCatalog.Copy("deck_gun"); _rock.DamageAmount = 40 * Balance.EnemyDamage; _rock.SplashRadius = 2.7f; _rock.ImpactFx = "explosion_dirt"; _rock.TrailFx = "trail_shell"; _rock.Speed = 13; _rock.Shake = 0.15f; } return _rock; } }
        void Lob()
        {
            int n = 3 + (4 - LegsLeft) / 2; Vector2 from = Wheel; AudioDirector.Play("marrow_throw", from); Fx.Play("explosion_dirt", from, 0, 1.4f, 2);
            for (int i = 0; i < n; i++) { Vector2 at = Target.Pos + Target.Velocity * (0.5f + i * 0.25f) + Random.insideUnitCircle * (i == 0 ? 0.6f : 5.5f); Battle.I.Shots.Lob(new Shot { W = Rock, Owner = Unit, Team = Unit.Team, From = from, FromZ = 4, Aim = at, Power = 1, Range = 40 }); }
        }
        void Vent()
        {
            Fx.Play("explosion_medium", Unit.Pos, 0, 1.6f, 3); AudioDirector.Play("marrow_throw", Unit.Pos); float gap = Random.value * 360; for (int i = 0; i < 11; i++) { float a = gap + 36 + i * 28.8f; Battle.I.Shots.Lob(new Shot { W = Rock, Owner = Unit, Team = Unit.Team, From = Unit.Pos, FromZ = 5, Aim = Unit.Pos + Proj.Dir(a) * 9.5f, Power = 0.85f, Range = 40 }); }
        }
    }
}
