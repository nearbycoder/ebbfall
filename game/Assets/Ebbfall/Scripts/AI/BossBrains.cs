using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Old Marrow. The excavator walks its orders and barely notices people. Its plating shrugs off everything while it stands on its
    /// four crawlers; each one lost slows it and makes it throw more. With the last gone it drops, the shutter over the core blows
    /// open and the heart can be shot. The hull bar counts crawlers and core together. Wherever the wheel goes, the ground is cut.
    /// Missions: spawn "old_marrow" facing 0 or 180 (it crab-walks), give it MoveTo or FollowPath, listen to LegBroken and CoreOpened. Optional:
    /// Working (digs along its orders and ignores the fight), Chase (walk at a moving point, turning round when it has to), Haul (straight through everything), OpenWhen (keeps the heart
    /// shut until it returns true), Falling (take over its death), Daze, Hatch, OpenBelt, Break.
    /// </summary>
    public class MarrowBrain : UnitBrain
    {
        public const string LegTag = "marrow_leg", BeltTag = "marrow_belt";
        /// <summary>The four crawlers, destroyed ones set to null. Ordinary units, so markers and aim assist work on them.</summary>
        public readonly Unit[] Legs = new Unit[4];
        public int LegsLeft { get { int n = 0; foreach (var l in Legs) if (l != null && l.Alive) n++; return n; } }
        /// <summary>The conveyor at the tail, once OpenBelt has bared it.</summary>
        public Unit Belt { get; private set; } public bool BeltLost { get; private set; }
        /// <summary>On its belly: every crawler is gone.</summary>
        public bool Floored { get; private set; }
        public bool CoreOpen { get; private set; }
        /// <summary>Raised when a crawler goes, with the number still standing.</summary>
        public event System.Action<int> LegBroken;
        public event System.Action CoreOpened, BeltBroken;
        /// <summary>Raised once when the heart gives out. With a listener the machine does not blow up: it stands there, untouchable, for the listener to bring down.</summary>
        public event System.Action Falling;
        public System.Func<bool> OpenWhen; public System.Func<Vector2> Chase; public bool Working, Still;
        /// <summary>Walk straight through these points and whatever stands between them: no path finding, buildings are eaten. Null to stop.</summary>
        public Vector2[] Haul { get => _haul; set { _haul = value; _hop = 0; if (value != null) { Chase = null; SetOrder(Order.Guard(Unit.Pos)); } } }
        public bool Hauled => _haul != null && _hop >= _haul.Length;
        /// <summary>Own speed, 1 = its usual walk.</summary>
        public float Gait = 1;
        /// <summary>Where the bucket wheel bites.</summary>
        public Vector2 Wheel => Unit.Pos + Unit.Rot(Unit.Art.Wheel != null ? Unit.Art.WheelMount : new Vector3(5.4f, 0, 0), Unit.Heading);
        public Vector2 Tail => Unit.Pos + Unit.Rot(new Vector3(-7.9f, 0, 0), Unit.Heading);
        /// <summary>Heart in the middle of the hull, and how high above the ground it is drawn.</summary>
        public Vector2 Core => Unit.Pos + Unit.Rot(new Vector3(-0.55f, 0, 0), Unit.Heading);

        static readonly Vector3[] Feet = { new Vector3(2.55f, -2.85f), new Vector3(2.55f, 2.85f), new Vector3(-2.65f, -2.85f), new Vector3(-2.65f, 2.85f) };
        const float LegPart = 0.16f, CorePart = 0.36f, Reserve = 0.05f;
        float _lob = 4, _grind, _ring = 3, _crush, _dust, _core, _bite, _daze, _behind, _turning, _turnWait = 6, _point, _spill, _creak; bool _built, _felled, _turned; Vector2[] _haul; int _hop;
        protected override bool NeedsWarning(WeaponDef w) => false;

        void Build()
        {
            _built = true; Unit.HeadingLock = Unit.Heading = Mathf.Abs(Mathf.DeltaAngle(Unit.Heading, 180)) < 90 ? 180 : 0; Unit.BodyRadius = 3; Unit.Shielded = Unit.Untargetable = true; var feet = Unit.Art.Legs ?? Feet;
            for (int i = 0; i < 4; i++) { int n = i; var l = Part(feet[i], Unit.MaxHp * LegPart, LegTag); l.OnDestroyed += (u, d) => Broken(n); Legs[i] = l; } _core = Unit.MaxHp * (CorePart + Reserve);
        }
        Unit Part(Vector3 at, float hp, string tag)
        {
            var l = Unit.Spawn("marrow_leg", Unit.Pos + Unit.Rot(at, Unit.Heading), Unit.Heading, Unit.Team, tag); if (l.Brain != null) { Destroy(l.Brain); l.Brain = null; } l.Parent = Unit; l.ParentOffset = at; l.MaxHp = l.Hp = hp; return l;
        }
        void Broken(int i)
        {
            Legs[i] = null; if (Unit == null || !Unit.Alive) return; Unit.Dress?.BreakLeg(i); int left = LegsLeft; Fx.Shake(0.8f, Unit.Pos); AudioDirector.Play("land_thud", Unit.Pos); Daze(left > 0 ? 2.2f : 0); LegBroken?.Invoke(left); if (left > 0) { GameEvents.RaiseToast(left == 1 ? "One crawler left" : left + " crawlers left", ToastKind.Good); _lob = Mathf.Max(_lob, 2.6f); return; }
            Floor(false);
        }
        void Floor(bool quiet)
        {
            Floored = true; Chase = null; if (Belt != null && Belt.Alive) Belt.Despawn(); Unit.BodyRadius = 2.6f; Unit.Hp = Mathf.Min(Unit.Hp, _core); if (Unit.Dress != null) Unit.Dress.Open = true; if (!quiet) { Fx.Play("explosion_boss", Unit.Pos, 0, 0.8f, 1.5f); for (int i = 0; i < 8; i++) Fx.Play("dust_land", Unit.Pos + Proj.Dir(i * 45) * 3, 0, 3); AudioDirector.Play("explosion_large", Unit.Pos); Fx.Shake(1, Unit.Pos); } if (OpenWhen == null) Open();
        }
        void Open()
        {
            CoreOpen = true; Unit.Shielded = Unit.Untargetable = false; Unit.Hp = _core; Fx.Play("explosion_medium", Core, 0, 1.4f, 3); Fx.Light(Core, new Color(1, 0.55f, 0.2f), 14, 2.4f, 0.8f, 3); AudioDirector.Play("explosion_large", Unit.Pos); Fx.Shake(0.6f, Unit.Pos); GameEvents.RaiseToast("The heart is open", ToastKind.Good); CoreOpened?.Invoke();
        }

        // ---- for the mission ----
        /// <summary>Take crawlers away without any show, for a start at a checkpoint. Broken(0) leaves it whole.</summary>
        public void Break(params int[] legs) { if (!_built) Build(); foreach (int i in legs) { var l = Legs[i]; Legs[i] = null; if (l != null) l.Despawn(); Unit.Dress?.BreakLeg(i); } Unit.Hp = Unit.MaxHp * (CorePart + Reserve + LegPart * LegsLeft); if (LegsLeft == 0) Floor(true); }
        /// <summary>Stunned for a while: it stands and stops throwing.</summary>
        public void Daze(float seconds) { _daze = Mathf.Max(_daze, seconds); _lob = Mathf.Max(_lob, seconds + 1); }
        public bool Dazed => _daze > 0;
        /// <summary>Drones fall out of its belly.</summary>
        public void Hatch(int n, string tag = "brood")
        {
            for (int i = 0; i < n; i++) { Vector2 at = Unit.Pos + new Vector2((i - (n - 1) * 0.5f) * 1.6f, -1.2f); var d = Unit.Spawn("notary", at, 270, Unit.Team, tag); if (Target != null) d.Brain.SetOrder(Order.Attack(Target)); Fx.Play("dust", at, 270, 1.2f, 0.6f); Fx.Play("sparks", at, 270, 0.9f, 1); } Fx.Light(Unit.Pos, new Color(0.5f, 0.75f, 1), 8, 1.6f, 0.5f, 1.5f); AudioDirector.Play("marrow_throw", Unit.Pos, 0.6f);
        }
        /// <summary>The housing round the tail conveyor tears: shooting it out robs the machine of almost half its speed.</summary>
        public void OpenBelt(float hp)
        {
            if (Belt != null || BeltLost) return; Belt = Part(new Vector3(-7.6f, 0, 0), hp, BeltTag); Belt.Label = "Conveyor"; Belt.BodyRadius = 1.5f; Fx.Play("explosion_medium", Tail, 0, 0.9f, 2); Belt.OnDestroyed += (u, d) =>
            {
                BeltLost = true; if (Unit == null || !Unit.Alive) return; Fx.Play("explosion_large", Tail, 0, 1, 1.6f); for (int i = 0; i < 6; i++) Fx.Play("explosion_dirt", Tail + Random.insideUnitCircle * 2.2f, 0, 1, 0.5f); Fx.Shake(0.5f, Tail); if (Dig.Here != null) Dig.Here.Heap(Tail, 3, 0.7f); Daze(2); BeltBroken?.Invoke();
            };
        }
        /// <summary>Swing the whole machine round to face the other way, behind a wall of its own dust.</summary>
        public void Turn() { if (_turning <= 0) { _turning = 3.2f; _turned = false; _turnWait = 13; AudioDirector.Play("horn", Unit.Pos); } }
        public bool West => Mathf.Abs(Mathf.DeltaAngle(Unit.Heading, 180)) < 90;

        protected override void Fight(float dt) { if (Order.Kind == OrderKind.Guard || Order.Kind == OrderKind.Idle) Unit.Control.Move = Vector2.zero; else FollowOrder(dt); }
        public override void Tick(float dt)
        {
            if (!_built) Build(); if (_felled) { Unit.Control = default; Unit.SpeedMultiplier = 0; return; }
            if (Chase != null && (_point -= dt) <= 0) { _point = 0.9f; Vector2 to = Chase(); if ((to - Order.Point).sqrMagnitude > 1 || Order.Kind != OrderKind.AttackMove) SetOrder(Order.AttackMove(to)); }
            base.Tick(dt); if (_haul != null) { while (_hop < _haul.Length && (_haul[_hop] - Unit.Pos).sqrMagnitude < 2) _hop++; Unit.Control.Move = _hop < _haul.Length ? (_haul[_hop] - Unit.Pos).normalized : Vector2.zero; } if (_daze > 0) _daze -= dt; int left = LegsLeft; bool stop = _daze > 0 || _turning > 0 || Still || Floored; Unit.SpeedMultiplier = stop ? 0.001f : Gait * Mathf.Max(left / 4f, 0.3f) * (BeltLost ? 0.58f : 1); if (stop) Unit.Control.Move = Vector2.zero;
            if (!CoreOpen) { float h = Floored ? _core : _core + 1; foreach (var l in Legs) if (l != null && l.Alive) h += l.Hp; Unit.Hp = Mathf.Min(Unit.Hp, h); if (Floored && OpenWhen()) Open(); }
            else if (Falling != null && Unit.Hp <= Unit.MaxHp * Reserve) { _felled = true; Unit.Hp = 1; Unit.Invulnerable = Unit.Untargetable = true; Unit.HoldFire = true; Falling(); return; }
            if (Unit.Dress != null) Unit.Dress.WheelSpeed = Mathf.MoveTowards(Unit.Dress.WheelSpeed, Floored ? 0.3f : _daze > 0 || _turning > 0 ? 0.15f : 1, dt * 0.9f);
            if (!Working && Target != null && Time.time - LastSeenAt < 4)
            {
                _lob -= dt; if (_lob <= 0 && _turning <= 0) { _lob = (Floored ? 3.4f : Mathf.Lerp(3.6f, 6.5f, left / 4f)) * Balance.Pace; Lob(); }
                // On its belly it vents in rings. Stand in the gap.
                if (Floored) { _ring -= dt; if (_ring <= 0) { _ring = 5.8f * Balance.Pace; Vent(); } }
                if (Chase != null) { float ahead = (Target.Pos.x - Unit.Pos.x) * (West ? -1 : 1); _behind = ahead < -2.5f ? _behind + dt : 0; _turnWait -= dt; if (_behind > 2.6f && _turnWait <= 0) Turn(); }
            }
            if (_turning > 0) Turning(dt); Dust(dt);
            // Scenery in the way is eaten.
            float walk = Unit.Velocity.magnitude; _crush -= dt; if (_crush <= 0) { _crush = 0.4f; if (World.I != null && walk > 0.1f) { World.I.SplashProps(Wheel, 2.6f, 160, DamageKind.Ram, null); World.I.SplashProps(Unit.Pos, 4, 120, DamageKind.Ram, null); } }
            // Bucket wheel: anything in front of the hull is ground down, friend or foe alike.
            _grind -= dt; if (_grind > 0) return; _grind = 0.3f; Vector2 wheel = Wheel; if (!Floored) Battle.I.Shots.AddHazard(wheel + Unit.Forward * 1.5f, 4, 0.35f, Unit.Team); var all = Unit.All; for (int i = all.Count - 1; i >= 0; i--) { if (i >= all.Count) continue; var u = all[i]; if (u == Unit || u.Parent == Unit || u.IsAir || !u.IsTargetable) continue; float r = (Floored ? 1.2f : 2.1f) + u.Def.Radius * 0.7f; if ((u.Pos - wheel).sqrMagnitude > r * r) continue; Vector2 d = (u.Pos - Unit.Pos).normalized; u.Push(d * 12); u.TakeDamage(new DamageInfo { Amount = 16 * (u.Team == Team.Halyard ? Balance.EnemyDamage : 1), Kind = DamageKind.Ram, Source = Unit, Point = wheel, Direction = d }); Fx.Play("sparks", u.Pos, 0, 1.4f, 1); }
        }
        void Dust(float dt)
        {
            float walk = Unit.Velocity.magnitude; var view = CameraRig.I != null ? CameraRig.I.View : default; bool seen = Waves.Seen(Unit.Pos, 10); _dust -= dt; if (_dust <= 0 && walk > 0.1f && seen) { _dust = 0.2f; foreach (var l in Legs) if (l != null && l.Alive) Fx.Play("dust", l.Pos + Random.insideUnitCircle * 1.4f, Proj.Heading(-Unit.Velocity), 1.3f); }
            if (Floored || _daze > 0 || _turning > 0) return; _bite -= dt; if (_bite <= 0) { _bite = 0.3f; Vector2 w = Wheel + new Vector2(0, -0.3f); if (Dig.Here != null) Dig.Here.Bite(w, 2.1f, 0.8f); if (seen) { Fx.Play("impact_dirt", w + new Vector2(Random.Range(-1.2f, 1.2f), Random.Range(-1.2f, 0.2f)), 90, 1.5f); if (Random.value < 0.5f) Fx.Play("debris_stone", w, 90, 1.1f, 0.5f); Fx.Shake(0.07f, w); } }
            // What it does not want falls off the back.
            _spill -= dt; if (_spill <= 0 && !BeltLost) { _spill = 0.17f; if (seen) Fx.Play("dust", Tail + Random.insideUnitCircle * 0.5f, 270, 0.9f, 1.4f); if (Random.value < 0.3f) { if (seen) Fx.Play("debris_stone", Tail, 270, 0.7f, 1.8f); if (Dig.Here != null) Dig.Here.Heap(Tail + Random.insideUnitCircle * 1.2f, 3.4f, 0.24f); } }
        }
        void Turning(float dt)
        {
            float was = _turning; _turning -= dt; _creak -= dt; if (_creak <= 0) { _creak = 0.09f; float a = Random.value * 360; Vector2 at = Unit.Pos + new Vector2(Mathf.Cos(a) * 6.5f, Mathf.Sin(a) * 3.4f); Fx.Play("dust_land", at, 0, 2.2f + 1.5f * Mathf.Sin(Mathf.Clamp01((3.2f - _turning) / 2.6f) * Mathf.PI)); Fx.Shake(0.14f, Unit.Pos); }
            if (_turned || _turning > 1.5f) return; _turned = true; Unit.HeadingLock = Unit.Heading = West ? 0 : 180; AudioDirector.Play("land_thud", Unit.Pos); Fx.Shake(0.5f, Unit.Pos); for (int i = 0; i < 12; i++) Fx.Play("dust_land", Unit.Pos + new Vector2(Mathf.Cos(i * 0.52f) * 6.5f, Mathf.Sin(i * 0.52f) * 2.6f - 0.6f), 0, 4.2f);
        }
        WeaponDef _rock, _rubble, _slag;
        WeaponDef Rock { get { if (_rock == null) { _rock = WeaponCatalog.Copy("deck_gun"); _rock.DamageAmount = 40 * Balance.EnemyDamage; _rock.SplashRadius = 2.7f; _rock.ImpactFx = "explosion_dirt"; _rock.TrailFx = "trail_shell"; _rock.Speed = 13; _rock.Shake = 0.15f; } return _rock; } }
        /// <summary>Same throw, but it only scuffs the ground: a fight with it lasts minutes and the floor should not end up as an egg box.</summary>
        WeaponDef Rubble { get { if (_rubble == null) { var w = WeaponCatalog.Copy("deck_gun"); w.DamageAmount = Rock.DamageAmount; w.SplashRadius = 2.35f; w.ImpactFx = "explosion_dirt"; w.TrailFx = "trail_shell"; w.Speed = 13; w.Shake = 0.12f; _rubble = w; } return _rubble; } }
        WeaponDef Slag { get { if (_slag == null) { var w = WeaponCatalog.Copy("deck_gun"); w.DamageAmount = 34 * Balance.EnemyDamage; w.SplashRadius = 1.2f; w.ImpactFx = "impact_large"; w.TrailFx = "trail_shell"; w.Speed = 13; w.Shake = 0.06f; _slag = w; } return _slag; } }
        void Lob()
        {
            int n = 3 + (4 - LegsLeft) / 2; Vector2 from = Wheel; AudioDirector.Play("marrow_throw", from); Fx.Play("explosion_dirt", from, 0, 1.4f, 2);
            for (int i = 0; i < n; i++) { Vector2 at = Target.Pos + Target.Velocity * (0.5f + i * 0.25f) + Random.insideUnitCircle * (i == 0 ? 0.6f : 5.5f); Battle.I.Shots.Lob(new Shot { W = i == 0 && !Floored ? Rock : Rubble, Owner = Unit, Team = Unit.Team, From = from, FromZ = 4, Aim = at, Power = 1, Range = 40 }); }
        }
        void Vent()
        {
            Fx.Play("explosion_small", Unit.Pos, 0, 1.7f, 4); Fx.Play("sparks", Unit.Pos, 90, 2.2f, 4); AudioDirector.Play("marrow_throw", Unit.Pos); float gap = Random.value * 360; for (int i = 0; i < 20; i++) { bool far = i >= 8; float a = gap + 32 + (far ? (i - 8) * 26.9f : i * 42.2f); Battle.I.Shots.Lob(new Shot { W = Slag, Owner = Unit, Team = Unit.Team, From = Unit.Pos, FromZ = 5, Aim = Unit.Pos + Proj.Dir(a) * (far ? 10.4f : 6.6f), Power = 1, Range = 40 }); }
        }
    }
}
