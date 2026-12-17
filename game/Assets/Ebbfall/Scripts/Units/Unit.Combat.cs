using UnityEngine;

namespace Ebbfall
{
    /// <summary>One fitted weapon: a private copy of its stats (upgrades edit the copy) plus reload state.</summary>
    public class WeaponSlot
    {
        public readonly WeaponDef Def; public readonly bool IsSecondary;
        /// <summary>Seconds until the next salvo.</summary>
        public float Cool;
        public int BurstLeft; internal float BurstTimer; internal int Shots;
        public float Ready01 => Def.Cooldown <= 0.25f ? 1 : 1 - Mathf.Clamp01(Cool / Def.Cooldown);
        public WeaponSlot(WeaponDef d, bool secondary) { Def = d; IsSecondary = secondary; }
    }

    /// <summary>Guns, armour, abilities and dying.</summary>
    public partial class Unit
    {
        float _braceLeft, _dashLeft, _dashTime = 0.5f, _dashBoost = 2.4f, _updraftLeft, _soaked, _weldLeft, _weldTick, _digHold, _turretSpin; Vector2 _dashDir; bool _abilityHeld;
        /// <summary>Ability uses left before the recharge has to finish (2 with Skipping stone).</summary>
        public int AbilityCharges { get; private set; } = 1;
        public int MaxAbilityCharges => Has(Perk.SkippingStone) ? 2 : 1;
        internal float Recoil, HitFlash, AimLine, AimLineTime = 1; internal Vector2 RecoilDir; float _rechargeLeft, _flashAt = -9;
        /// <summary>False while scripts hide the unit or it is out of reach (Updraft, mid-Skip).</summary>
        public bool IsTargetable => Alive && !Untargetable && !Climbing && !Sinking && !(Hopping && Height > 0.8f);
        /// <summary>True for player-side rigs currently driven by the AI.</summary>
        public bool IsSquadmate => Tag == "squad" && !IsPlayerControlled;
        internal UnitArt Art;

        partial void OnSpawned()
        {
            Pos = LastPos = transform.position; Mods = UpgradeCatalog.Mods(Def.Id, Upgrades); MaxHp = Def.MaxHp * Mods.Hp; Hp = MaxHp; AbilityCharges = MaxAbilityCharges; Height = Def.AirHeight;
            if (!string.IsNullOrEmpty(Def.Primary))
            {
                var w = WeaponCatalog.Copy(Def.Primary); w.DamageAmount *= Mods.PrimaryDamage; w.Cooldown *= Mods.PrimaryCooldown; w.Range *= Mods.PrimaryRange; w.SplashRadius *= Mods.PrimarySplash; w.Burst += Mods.PrimaryBurst;
                if (Has(Perk.GullSeekers)) w.TurnRate = 150; if (Has(Perk.OpenCircuit)) w.ChainTargets += 3; if (Has(Perk.BurstRounds)) { w.SplashRadius = 1.1f; w.ImpactFx = "impact_large"; } Primary = new WeaponSlot(w, false);
            }
            if (!string.IsNullOrEmpty(Def.Secondary))
            {
                var w = WeaponCatalog.Copy(Def.Secondary); w.DamageAmount *= Mods.SecondaryDamage; w.Cooldown *= Mods.SecondaryCooldown; w.SplashRadius *= Mods.SecondarySplash; w.Burst += Mods.SecondaryBurst; w.MaxAlive += Mods.SecondaryMaxAlive; Secondary = new WeaponSlot(w, true);
            }
            if (Team == Team.Authority) { if (Primary != null) Primary.Cool = Random.Range(0.1f, 0.5f) * Primary.Def.Cooldown; if (Secondary != null) Secondary.Cool = Random.Range(0.3f, 0.8f) * Secondary.Def.Cooldown; }
            Battle.Ensure(); Art = UnitArt.Get(Def); BuildVisual();
            if (Brain == null) Brain = BrainFactory.Attach(this);
        }

        // ---- per-frame ----
        internal void TickCombat(float dt)
        {
            AbilityActive01 = 0;
            if (_braceLeft > 0) { _braceLeft -= dt; AbilityActive01 = _braceLeft / (4 * Mods.AbilityDuration); if (_braceLeft <= 0) EndBrace(); }
            if (_dashLeft > 0) { _dashLeft -= dt; AbilityActive01 = _dashLeft / _dashTime; }
            if (_updraftLeft > 0) { _updraftLeft -= dt; AbilityActive01 = _updraftLeft / UpdraftTime; }
            if (_weldLeft > 0) TickWeld(dt); if (DugIn) AbilityActive01 = 1;
            if (_rechargeLeft > 0) { _rechargeLeft -= dt; if (_rechargeLeft <= 0) { AbilityCharges = Mathf.Min(MaxAbilityCharges, AbilityCharges + 1); _rechargeLeft = AbilityCharges < MaxAbilityCharges ? AbilityCooldownTime : 0; } }
            AbilityReadyIn = AbilityCharges > 0 ? 0 : Mathf.Max(0, _rechargeLeft);
            if (HitFlash > 0) HitFlash = Mathf.Max(0, HitFlash - dt * 7); Recoil = Mathf.Lerp(Recoil, 0, 1 - Mathf.Exp(-9 * dt)); if (AimLine > 0) AimLine -= dt;
            if (Sinking) return;
            TickTurret(dt);
            bool press = Control.Ability && !_abilityHeld; _abilityHeld = Control.Ability; if (press && !Frozen) TryAbility();
            if (DugIn && IsPlayerControlled) { _digHold = Control.Move.sqrMagnitude > 0.3f ? _digHold + dt : 0; if (_digHold > 0.5f) PackUp(); }
            bool can = !HoldFire && !Stunned; TickSlot(Primary, can && Control.Primary, dt); TickSlot(Secondary, can && Control.Secondary, dt);
            PrimaryReady01 = Primary?.Ready01 ?? 1; SecondaryReady01 = Secondary?.Ready01 ?? 1;
        }

        void TickTurret(float dt)
        {
            if (!Def.HasTurret) { TurretHeading = Heading; return; }
            float want = Control.HasAim ? Proj.Heading(Control.AimPoint - TurretGround) : Def.Move == MoveKind.Static ? TurretHeading : Heading, diff = Mathf.DeltaAngle(TurretHeading, want), rate = Def.TurretTurnRate * (Stunned ? 0 : Control.HasAim ? 1 : 0.5f);
            float ws = Mathf.Clamp(diff * 11f, -rate, rate); _turretSpin = Mathf.MoveTowards(_turretSpin, ws, Mathf.Max(200, rate) * 10f * dt); float step = _turretSpin * dt; if (Mathf.Abs(step) > Mathf.Abs(diff) && step * diff > 0) { step = diff; _turretSpin = 0; }
            TurretHeading = Mathf.Repeat(TurretHeading + step, 360);
        }

        void TickSlot(WeaponSlot s, bool trigger, float dt)
        {
            if (s == null) return; float rate = DugIn ? 1.4f : 1; if (s.Cool > 0) s.Cool -= dt * rate;
            if (s.BurstLeft > 0) { s.BurstTimer -= dt * rate; int guard = 0; while (s.BurstLeft > 0 && s.BurstTimer <= 0 && guard++ < 4) { s.BurstTimer += s.Def.BurstInterval; s.BurstLeft--; Shoot(s); } return; }
            if (!trigger || s.Cool > 0) return; if (!Aligned(s)) return;
            s.Cool = Mathf.Max(0, s.Cool + s.Def.Cooldown); if (s.Cool < s.Def.Cooldown * 0.5f) s.Cool = s.Def.Cooldown; s.BurstLeft = s.Def.Burst - 1; s.BurstTimer = s.Def.BurstInterval; s.Cool += (s.Def.Burst - 1) * s.Def.BurstInterval; Shoot(s);
        }

        /// <summary>Big guns wait for the turret so a click never wastes a shell into the dirt.</summary>
        bool Aligned(WeaponSlot s)
        {
            var k = s.Def.Projectile; if (!Control.HasAim || k == ProjectileKind.Mine || k == ProjectileKind.Bomb) return true;
            float tol = k == ProjectileKind.Bullet || k == ProjectileKind.Arc ? 30 : k == ProjectileKind.Missile ? 40 : 9; if (!Def.HasTurret) tol = Mathf.Max(tol, 20);
            return Mathf.Abs(Mathf.DeltaAngle(GunHeading, Proj.Heading(Control.AimPoint - (Def.HasTurret ? TurretGround : Pos)))) <= tol;      // from where the turret turns, or a mount set far back never lines up on something close
        }
        public float EffectiveRange(WeaponSlot s) => s == null ? 0 : s.Def.Range * (DugIn ? 1.4f * Mods.DugInRange : 1);
        /// <summary>Range of the main gun including Dig in and upgrades.</summary>
        public float PrimaryRange => EffectiveRange(Primary);
        internal static Vector2 Rot(Vector3 v, float deg) { float r = deg * Mathf.Deg2Rad, c = Mathf.Cos(r), s = Mathf.Sin(r); return new Vector2(v.x * c - v.y * s, v.x * s + v.y * c); }
        internal Vector2 TurretGround => Art == null ? Pos : Pos + Rot(Art.Mount, Heading);
        /// <summary>Ground position (x, y) and height (z) of a muzzle.</summary>
        public Vector3 Muzzle(bool secondary, int index)
        {
            var set = secondary && Art.Muzzles2 != null ? Art.Muzzles2 : Art.Muzzles; var m = set[index % set.Length];
            Vector2 g = Def.HasTurret ? TurretGround + Rot(m, TurretHeading) : Pos + Rot(m, Heading); return new Vector3(g.x, g.y, Height + m.z + (Def.HasTurret ? Art.Mount.z : 0));
        }

        void Shoot(WeaponSlot s)
        {
            var w = s.Def; int index = s.Shots++; Vector3 mz = Muzzle(s.IsSecondary, index); Vector2 from = mz; float gun = GunHeading, range = EffectiveRange(s); LastFiredAt = Time.time; LitUntil = Mathf.Max(LitUntil, Time.time + 1.1f);
            Vector2 aim = Control.HasAim ? Control.AimPoint : Pos + Proj.Dir(gun) * range * 0.8f, to = aim - from; Vector2 dir = Proj.Dir(gun);
            if (to.sqrMagnitude > 1 && Mathf.Abs(Mathf.DeltaAngle(gun, Proj.Heading(to))) < (Def.HasTurret ? 12 : 22)) dir = to.normalized;
            float power = DamageMultiplier * Balance.DamageDealt(this); bool heavy = Has(Perk.BellRinger) && !s.IsSecondary && s.Shots % 3 == 0; if (heavy) power *= 2;
            var shot = new Shot { W = w, Owner = this, Team = Team, From = from, FromZ = mz.z, Power = power, Heavy = heavy, Perks = s.IsSecondary ? Mods.Perks & ~(Perk.PiercingRounds | Perk.BurstRounds) : Mods.Perks, Range = range, Mark = Control.Mark != null && !Control.Mark.Destroyed ? Control.Mark : null };
            switch (w.Projectile)
            {
                case ProjectileKind.Mine: shot.From = Pos - Forward * (Def.Radius + 0.5f); Battle.I.Shots.LayMine(shot); break;
                case ProjectileKind.Bomb: shot.From = Pos; shot.FromZ = Height; shot.Dir = Velocity; Battle.I.Shots.Drop(shot); break;
                case ProjectileKind.Arc: Battle.I.Shots.Arc(shot, aim); break;
                case ProjectileKind.Mortar:
                case ProjectileKind.Smoke:
                    float d = Mathf.Clamp(Vector2.Distance(aim, Pos), w.MinRange, range); shot.Aim = Pos + (aim - Pos).normalized * d + Random.insideUnitCircle * d * w.SpreadDeg * 0.0175f; shot.Life = Mods.SecondaryLife; Battle.I.Shots.Lob(shot); break;
                default:
                    float spread = w.SpreadDeg * (Random.value + Random.value - 1); float c = Mathf.Cos(spread * Mathf.Deg2Rad), n = Mathf.Sin(spread * Mathf.Deg2Rad); shot.Dir = new Vector2(dir.x * c - dir.y * n, dir.x * n + dir.y * c);
                    shot.Aim = aim; shot.Lock = w.TurnRate > 0 ? FindLock(w, aim, range) : null; shot.AimZ = AimHeight(aim, shot.Lock); Battle.I.Shots.Fire(shot); break;
            }
            bool big = w.Projectile == ProjectileKind.Shell || w.Projectile == ProjectileKind.Mortar || w.Projectile == ProjectileKind.Smoke; Recoil = Mathf.Max(Recoil, Mathf.Clamp(w.Recoil * 2.2f, 0.06f, 1)); RecoilDir = -dir; if (big) { Push(-dir * w.Recoil * 5f); _rockV += w.Recoil * 4; }
            if (w.Projectile != ProjectileKind.Arc || index % 2 == 0) { Fx.Play(w.FlashFx, from, gun, heavy ? 1.4f : 1, mz.z); AudioDirector.Play(w.FireSfx, Pos, IsPlayerControlled ? 1 : 0.75f); }
            if (w.Shake > 0) Fx.Shake(w.Shake * (IsPlayerControlled ? 1 : 0.45f), Pos);
            Perception.Noise(Pos, big ? 26 : w.Projectile == ProjectileKind.Mine ? 3 : 18, this); WeaponFired?.Invoke(this, w);
        }
        float AimHeight(Vector2 aim, Unit locked)
        {
            if (locked != null) return locked.Height + 0.6f; float best = 2.2f * 2.2f, z = 0.65f;
            for (int i = 0; i < _all.Count; i++) { var u = _all[i]; if (!u.IsAir || !Hostile(Team, u.Team)) continue; float d = (u.Pos - aim).sqrMagnitude; if (d < best) { best = d; z = u.Height + 0.4f; } }
            return z;
        }
        Unit FindLock(WeaponDef w, Vector2 aim, float range)
        {
            if (!IsPlayerControlled && Brain != null && Brain.Target != null && Brain.Target.IsTargetable) return Brain.Target;
            Unit best = null; float bs = 9; for (int i = 0; i < _all.Count; i++)
            {
                var u = _all[i]; if (!Hostile(Team, u.Team) || !u.IsTargetable || (u.IsAir ? !w.HitsAir : !w.HitsGround) || (u.Pos - Pos).sqrMagnitude > range * range * 1.2f) continue;
                if (Mathf.Abs(Mathf.DeltaAngle(GunHeading, Proj.Heading(u.Pos - Pos))) > 40) continue; float d = Vector2.Distance(u.Pos, aim); if (d < bs) { bs = d; best = u; }
            }
            return best;
        }
        /// <summary>Show a thin aiming line for a moment so a heavy shot can be read and dodged.</summary>
        public void Telegraph(float seconds) { AimLine = AimLineTime = seconds; }

        // ---- taking damage ----
        float _clank;
        float ModifyIncoming(DamageInfo d)
        {
            float a = d.Amount * DamageTakenMultiplier; if (d.Kind == DamageKind.Script || d.Kind == DamageKind.Water) return a;
            if (Shielded) { if (d.Source != null && d.Source.IsPlayerControlled && Time.time > _clank) { _clank = Time.time + 4; Fx.Text("Plating holds", d.Point + new Vector2(0, 1), Palette.Bone); } if (d.Kind != DamageKind.Arc) Fx.Play("impact_plate", d.Point, Proj.Heading(-d.Direction), 1, 1); return 0; }
            if (Climbing || Dashing && d.Kind == DamageKind.Ram) return 0; if (MarkedUntil > Time.time) a *= 1.35f; if (DugIn) a *= Mods.DugInDamageTaken;
            if (d.Kind != DamageKind.Arc && d.Direction.sqrMagnitude > 0.01f)
            {
                float facing = -Vector2.Dot(d.Direction.normalized, Forward);
                if (facing > 0.64f) { a *= Def.FrontArmour * Mods.Front; if (Braced) { _soaked += a * 0.75f; a *= 0.25f; Fx.Play("impact_plate", d.Point, Proj.Heading(-d.Direction)); } }
                else if (Braced && facing > 0.25f) { _soaked += a * 0.4f; a *= 0.6f; }
                else if (facing < -0.5f && Def.FrontArmour < 1 && !Has(Perk.ReinforcedRear)) a *= 1.25f;
            }
            return a * Balance.DamageTaken(this);
        }
        partial void OnHurt(DamageInfo d)
        {
            // One flash per burst: under steady fire a machine must not turn into a white silhouette, least of all a boss.
            if (d.Amount > 1 && Time.time - _flashAt > (Def.IsBoss || Parent != null ? 0.45f : 0.15f)) { _flashAt = Time.time; HitFlash = Mathf.Max(HitFlash, Mathf.Clamp(d.Amount / 24f, 0.3f, 1) * (Def.IsBoss ? 0.28f : 1)); } LastHitAt = Time.time; if (d.Source != null && d.Source.Team != Team) { LastAttacker = d.Source; if (Brain != null) Brain.OnAttacked(d.Source); }
            if (d.Amount > 20 && d.Kind != DamageKind.Script) Push(d.Direction * Mathf.Min(d.Amount, 90) * 0.055f);
        }

        // ---- abilities ----
        const float UpdraftTime = 2.5f;
        /// <summary>Use the rig's ability if it is ready. Player, AI and scripts all come through here.</summary>
        public bool TryAbility()
        {
            if (!Alive || Stunned || Sinking || string.IsNullOrEmpty(Def.Ability) || AbilityCharges <= 0 && !DugIn) return false; Vector2 dir = Control.Move.sqrMagnitude > 0.1f ? Control.Move.normalized : Forward;
            switch (Def.Ability)
            {
                case "dash":
                    _dashDir = dir; _dashTime = _dashLeft = 0.55f; _dashBoost = 2.7f; Fx.Play("dash_burst", Pos, Proj.Heading(dir)); AudioDirector.Play("ability_dash", Pos); Fx.Shake(0.08f, Pos);
                    if (Has(Perk.SkidSmoke)) { Battle.I.Fields.AddSmoke(Pos - dir * 1.5f, 3.4f, 5, Team, false); if (Secondary != null) Secondary.Cool = 0; } break;
                case "brace": _braceLeft = 4 * Mods.AbilityDuration; _soaked = 0; Fx.Play("brace", Pos, Heading); AudioDirector.Play("ability_brace", Pos); break;
                case "skip":
                    _dashDir = dir; _dashTime = _dashLeft = 0.5f; _dashBoost = 2.5f; _hopTime = _hopLeft = 0.62f; _hopHeight = 2.1f; Fx.Play("chaff", Pos, Proj.Heading(dir), 1, 1); Fx.Play(_wade > 0 ? "splash_big" : "dust_land", Pos, 0, 1.2f); AudioDirector.Play("ability_skip", Pos); BreakLocks(); break;
                case "dig_in": if (DugIn) { PackUp(); return true; } DugIn = true; _digHold = 0; Velocity = Vector2.zero; Fx.Play("dust_land", Pos, 0, 1.6f); AudioDirector.Play("ability_dig", Pos); Fx.Shake(0.1f, Pos); break;
                case "weld": _weldLeft = 1.5f; _weldTick = 0; AudioDirector.Play("ability_weld", Pos); if (Has(Perk.RepairBuoy)) Battle.I.Fields.AddRepair(Pos, 6.5f, 10, Team, 0.03f); break;
                case "updraft": _updraftLeft = UpdraftTime; Fx.Play("updraft", Pos, 0, 1); AudioDirector.Play("ability_updraft", Pos); BreakLocks(); break;
                default: return false;
            }
            AbilityCharges--; if (_rechargeLeft <= 0) _rechargeLeft = AbilityCooldownTime; AbilityReadyIn = AbilityCharges > 0 ? 0 : _rechargeLeft; return true;
        }
        void PackUp() { DugIn = false; _digHold = 0; AbilityCharges = 0; _rechargeLeft = AbilityCooldownTime; AudioDirector.Play("ability_dig", Pos, 0.7f); Fx.Play("dust_land", Pos, 0, 1.2f); }
        /// <summary>Every missile following this unit loses it.</summary>
        public void BreakLocks() { if (Battle.I != null) Battle.I.Shots.BreakLocks(this); }
        void EndBrace()
        {
            if (!Has(Perk.ReturnToSender)) return; float dmg = Mathf.Min(170, 25 + _soaked * 0.8f); Fx.Play("shockwave", Pos, 0, 6); Fx.Shake(0.35f, Pos); AudioDirector.Play("shockwave", Pos);
            for (int i = _all.Count - 1; i >= 0; i--) { var u = _all[i]; if (!Hostile(Team, u.Team) || u.IsAir) continue; Vector2 to = u.Pos - Pos; float d = to.magnitude; if (d > 6 + u.Def.Radius) continue; to /= Mathf.Max(0.1f, d); u.Push(to * 14); u.TakeDamage(new DamageInfo { Amount = dmg * Mathf.Lerp(1, 0.5f, d / 6), Kind = DamageKind.Explosive, Source = this, Point = u.Pos, Direction = to }); }
        }
        void TickWeld(float dt)
        {
            _weldLeft -= dt; _weldTick -= dt; AbilityActive01 = Mathf.Max(0, _weldLeft / 1.5f); if (_weldTick > 0) return; _weldTick = 0.3f; Fx.Play("weld_pulse", Pos, 0, 8);
            for (int i = 0; i < _all.Count; i++) { var u = _all[i]; if (u.Team != Team || (u.Pos - Pos).sqrMagnitude > 64) continue; if (u.Hp < u.MaxHp) { u.Heal(u.MaxHp * (u == this ? 0.04f : 0.07f)); Fx.Play("weld_spark", u.Pos + Random.insideUnitCircle * u.Def.Radius * 0.6f, 0, 1, u.Height + 0.8f); } }
        }

        // ---- dying ----
        partial void OnKilled(DamageInfo d)
        {
            Battle.Ensure().OnUnitKilled(this, d); Destroy(gameObject);
        }
    }
}
