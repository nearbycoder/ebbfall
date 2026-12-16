using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>Notary drones: circle in a loose ring, then dart across the target in turns.</summary>
    public class SwarmBrain : UnitBrain
    {
        float _angle, _dart, _dir; Vector2 _through;
        protected override void OnAttach() { _angle = Seed * 360; _dir = Seed < 0.5f ? 1 : -1; _dart = Random.Range(1.5f, 4); }
        protected override void Fight(float dt)
        {
            Vector2 t = Target.Pos; float r = 4.6f + Seed * 2.4f; _angle += _dir * dt * (46 + Seed * 26); _dart -= dt; Vector2 goal;
            if (_dart < 0) { if (_dart > -1.1f) goal = _through; else { _dart = Random.Range(2.6f, 5.2f) * Balance.Pace; _angle = Proj.Heading(Unit.Pos - t); goal = t; } } else { goal = t + Proj.Dir(_angle) * r; _through = t + (t - Unit.Pos).normalized * 5.5f; }
            Vector2 d = goal - Unit.Pos; Unit.Control.Move = Avoidance.Bend(Unit, Vector2.ClampMagnitude(d * 0.7f, 1), 1.6f); AimAndFire(dt);
        }
    }

    /// <summary>Bailiffs and Ushers: never sit still, work round to the side or rear, pull back when hurt.</summary>
    public class FlankerBrain : UnitBrain
    {
        float _side, _flip, _retreat; Vector2 _goal;
        protected override void OnAttach() { _side = Seed < 0.5f ? 1 : -1; _flip = Random.Range(4f, 8f); }
        protected override void Decide()
        {
            if (Target == null) return; float range = Unit.PrimaryRange * 0.62f; Vector2 t = Target.Pos, from = Unit.Pos - t; float d = from.magnitude, me = Proj.Heading(from);
            // Aim for the quarter behind the target's gun. Bolder difficulties cut further round.
            float gun = Target.GunHeading, rear = gun + 180 + _side * Mathf.Lerp(75, 35, Balance.Nerve), delta = Mathf.DeltaAngle(me, rear); float stepA = Mathf.Clamp(delta, -48, 48); if (Mathf.Abs(stepA) < 16) stepA = _side * 30; float a = me + stepA;
            if (_retreat <= 0 && Unit.Hp01 < 0.38f && Random.value < 0.25f && Time.time - Unit.LastHitAt < 1.5f) _retreat = Random.Range(2.5f, 4.5f); if (_retreat > 0) { _retreat -= 0.23f; range = Unit.Def.SightRange * 0.95f; a = me + _side * 20; }
            _goal = t + Proj.Dir(a) * Mathf.Lerp(d, range, 0.7f); for (int i = 0; i < 3 && !Standable(_goal); i++) { _side = -_side; a = me + _side * (30 + i * 25); _goal = t + Proj.Dir(a) * range; } _flip -= 0.23f; if (_flip < 0) { _flip = Random.Range(4f, 8f); if (Random.value < 0.4f) _side = -_side; }
        }
        protected override void Fight(float dt) { if (_goal == Vector2.zero) Decide(); Go(_goal, 1.5f, dt, 1, 1.8f); AimAndFire(dt); }
    }

    /// <summary>Assessors and Collectors: take a place in the firing line, keep the thick plate toward you, edge forward, duck behind cover when hurt.</summary>
    public class LineBrain : UnitBrain
    {
        float _bearing = 999, _shift, _cover; Vector2 _goal; Unit _for;
        protected override void Decide()
        {
            if (Target == null) return; float range = Unit.PrimaryRange * Mathf.Lerp(0.82f, 0.62f, Balance.Nerve) * (Unit.Def.Speed < 3.5f ? 0.85f : 1); Vector2 t = Target.Pos, from = Unit.Pos - t; float d = from.magnitude;
            if (_for != Target) { _for = Target; _bearing = Proj.Heading(from) + (Seed - 0.5f) * 70; _shift = Random.Range(4f, 8f); } _shift -= 0.23f; _cover -= 0.23f;
            if (_shift < 0) { _shift = Random.Range(5f, 10f); _bearing += Random.Range(-32f, 32f); }
            // Reloading and badly knocked about: look for something solid to sit behind for a moment.
            if (_cover < -6 && Unit.Hp01 < 0.55f && Unit.Primary != null && Unit.Primary.Ready01 < 0.35f && Random.value < 0.3f && FindCover(t, out var c)) { _goal = c; _cover = Random.Range(1.6f, 2.8f); } if (_cover > 0) return;
            if (Mathf.Abs(Mathf.DeltaAngle(_bearing, Proj.Heading(from))) > 80) _bearing = Proj.Heading(from); _goal = t + Proj.Dir(_bearing) * range; if (!Standable(_goal)) { _bearing = Mathf.LerpAngle(_bearing, Proj.Heading(from), 0.6f) + Random.Range(-20f, 20f); _goal = World.I != null ? World.I.Nav.NearestWalkable(_goal, Unit.Def.Move, Unit.Def.Radius, 8) : _goal; }
            // Already well placed: hold and shoot instead of fussing over the exact spot.
            if (Sees && d < range * 1.12f && d > range * 0.55f && (_goal - Unit.Pos).magnitude < 5) _goal = Unit.Pos;
        }
        bool FindCover(Vector2 threat, out Vector2 best)
        {
            best = default; float bs = 1e9f; for (int i = 0; i < 10; i++) { Vector2 p = Unit.Pos + Proj.Dir(i * 36 + Seed * 30) * (3.5f + i % 3 * 1.6f); if (!Standable(p) || Perception.LineClear(threat, p)) continue; float s = (p - Unit.Pos).magnitude + Mathf.Max(0, 8 - (p - threat).magnitude); if (s < bs) { bs = s; best = p; } } return bs < 1e8f;
        }
        protected override void Fight(float dt)
        {
            if (_goal == Vector2.zero) Decide(); float dist = (_goal - Unit.Pos).magnitude; if (!Sees && _cover <= 0) Go(LastKnown, 3, dt); else if (dist > 1.4f) Go(_goal, 1, dt); else Station(Unit.Pos, 1, dt); if (Unit.Control.Move.sqrMagnitude < 0.05f) Unit.FaceHeading = Proj.Heading(Target.Pos - Unit.Pos); AimAndFire(dt);
        }
    }

    /// <summary>Auditors: stay far back, fire on anything a colleague can see, run when someone gets close.</summary>
    public class ArtilleryBrain : UnitBrain
    {
        Vector2 _goal; float _hold;
        protected override float Score(Unit o, float dist) => base.Score(o, Mathf.Abs(dist - 15) * 0.5f);
        protected override void Decide()
        {
            if (Target == null) return; Vector2 from = Unit.Pos - Target.Pos; float d = from.magnitude, a = Proj.Heading(from); _hold -= 0.23f; if (Perception.LastSeen(Target, 1.2f, out var p, out _)) { LastKnown = p; LastSeenAt = Time.time; }
            float want = d < 12 ? 20 : d > 21 ? 18 : d; if (want == d && _hold > 0) return; _hold = Random.Range(3f, 6f); float bs = 1e9f; _goal = Unit.Pos;
            for (int i = 0; i < 9; i++) { Vector2 q = Target.Pos + Proj.Dir(a + (i - 4) * 22) * (want + Random.Range(-1.5f, 1.5f)); if (!Standable(q)) continue; float s = (q - Unit.Pos).magnitude; if (Unit.All.Count > 1 && d < 12) s += Mathf.Abs(i - 4) * 1.5f; if (s < bs) { bs = s; _goal = q; } }
        }
        protected override void Fight(float dt) { if (_goal == Vector2.zero) Decide(); bool near = (Target.Pos - Unit.Pos).sqrMagnitude < 144; if ((_goal - Unit.Pos).magnitude > 1.6f) Go(_goal, 1.2f, dt); else Station(Unit.Pos, 1, dt); if (!near || Sees) AimAndFire(dt); }
    }

    /// <summary>Summons gunships: line up from distance, make one strafing pass, peel off and come round again.</summary>
    public class GunshipBrain : UnitBrain
    {
        enum Leg { LineUp, Run, Break } Leg _state; float _t, _side = 1; Vector2 _goal, _runDir; bool _fired;
        protected override void OnAttach() { _side = Seed < 0.5f ? 1 : -1; }
        protected override void Fight(float dt)
        {
            Vector2 t = Target.Pos, to = t - Unit.Pos; float d = to.magnitude; _t += dt; Unit.Control.HasAim = true;
            switch (_state)
            {
                case Leg.LineUp:
                    float a = Proj.Heading(-to) + _side * 30; Vector2 slot = t + Proj.Dir(a) * 15; Unit.Control.Move = Avoidance.Bend(Unit, Vector2.ClampMagnitude((slot - Unit.Pos) * 0.4f, 0.85f), 4); Unit.Control.AimPoint = t; Unit.Control.Secondary = d < Unit.EffectiveRange(Unit.Secondary) * 0.9f && Sees && Mathf.Abs(Mathf.DeltaAngle(Unit.Heading, Proj.Heading(to))) < 10 && Mathf.Repeat(_t, 1.6f) < 0.7f;
                    bool lined = d > 11 && Mathf.Abs(Mathf.DeltaAngle(Unit.Heading, Proj.Heading(to))) < 12; if (_t > 2.2f * Balance.Pace && lined && Unit.Primary.Cool <= 0.4f && Perception.TakeToken(this, Target, 2.5f, 3)) { Enter(Leg.Run); _fired = false; _runDir = (t + Target.Velocity * 0.6f * Balance.Lead - Unit.Pos).normalized; Unit.Telegraph(Balance.Telegraph + 0.15f); AudioDirector.Play("gunship_dive", Unit.Pos); } break;
                case Leg.Run:
                    Unit.Control.Move = _runDir; Unit.Control.AimPoint = Unit.Pos + _runDir * 13; if (_t > Balance.Telegraph + 0.15f && !_fired && d < 15) { Unit.Control.Primary = true; if (Unit.Primary.BurstLeft > 0) _fired = true; } if (_t > 2.6f || Vector2.Dot(to, _runDir) < -6) { Enter(Leg.Break); _side = -_side; _goal = Unit.Pos + (Vector2)(Quaternion.Euler(0, 0, _side * 55) * _runDir) * 13; } break;
                default:
                    Unit.Control.Move = Avoidance.Bend(Unit, (_goal - Unit.Pos).normalized, 3); Unit.Control.AimPoint = Unit.Pos + Unit.Control.Move * 10; if (_t > 1.9f || (_goal - Unit.Pos).sqrMagnitude < 6) Enter(Leg.LineUp); break;
            }
            if (World.I != null) { var m = World.I.Map; Vector2 p = Unit.Pos; if (!m.InBounds(p, 4)) Unit.Control.Move += (new Vector2(m.W, m.H) * 0.5f - p).normalized * 0.8f; }
        }
        void Enter(Leg l) { _state = l; _t = 0; }
    }

    /// <summary>Toll guns and Tariff batteries: fixed, patient, deadly inside their range.</summary>
    public class TurretBrain : UnitBrain
    {
        protected override void Act(float dt)
        {
            if (Target != null && Time.time - LastSeenAt < 2.5f) { AimAndFire(dt); return; } Glance(); if (!Unit.Control.HasAim) { float h = Unit.Heading + Mathf.Sin(Time.time * 0.3f + Seed * 20) * 50; Unit.Control.HasAim = true; Unit.Control.AimPoint = Unit.Pos + Proj.Dir(h) * 8; }
        }
    }

    /// <summary>
    /// Ledger searchlights. Sweeps an arc (or the points of a Patrol order). Anything of ours in the beam is lit for everyone;
    /// hold it there long enough and the alarm goes up.
    /// </summary>
    public class SearchlightBrain : UnitBrain
    {
        /// <summary>Half angle of the beam in degrees.</summary>
        public float HalfAngle = 11; public float SweepArc = 65, SweepSpeed = 22;
        float _aim, _base, _lostT, _pause; int _dir = 1; Light2D _light; SpriteRenderer _beam, _pool; Unit _caught; float _beamLen;
        protected override void OnAttach()
        {
            _base = _aim = Unit.Heading; _dir = Seed < 0.5f ? 1 : -1; _beamLen = Unit.Def.SightRange; var go = new GameObject("beam"); go.transform.SetParent(transform, false); _light = go.AddComponent<Light2D>(); _light.lightType = Light2D.LightType.Point; _light.pointLightInnerAngle = HalfAngle * 1.5f; _light.pointLightOuterAngle = HalfAngle * 2.5f; _light.pointLightInnerRadius = _beamLen * 0.5f; _light.pointLightOuterRadius = _beamLen * 1.08f; _light.falloffIntensity = 0.35f; _light.shadowsEnabled = false;
            _beam = Proc.Renderer("cone", transform, Cone, Proc.Additive, Layers.Overlay, -5);
        }
        /// <summary>Wedge with its point at the left edge, drawn one unit long.</summary>
        static Sprite Cone => Proc.Make("cone", 256, 128, 256, (x, y) => { float t = x + 0.5f, w = t * 0.2126f + 0.008f, e = Mathf.Abs(y) / w; float a = Mathf.Clamp01((1 - e) * 5) * Mathf.Clamp01(t * 9) * Mathf.Pow(Mathf.Clamp01((1 - t) * 1.15f), 0.8f); return new Color(1, 1, 1, a * Mathf.Lerp(0.75f, 0.35f, e)); });
        public override void SetOrder(Order o) { base.SetOrder(o); if (o.Kind == OrderKind.Guard) { Home = Unit.Pos; } }
        public override void Tick(float dt)
        {
            Unit.Control = default; _caught = null; float bd = 1e9f; var all = Unit.All; Vector2 me = Unit.Pos;
            for (int i = 0; i < all.Count; i++)
            {
                var u = all[i]; if (!Unit.Hostile(Unit.Team, u.Team) || !u.IsTargetable || u.Hidden) continue; Vector2 d = u.Pos - me; float m = d.magnitude; if (m > _beamLen + u.Def.Radius) continue; float off = Mathf.Abs(Mathf.DeltaAngle(Unit.TurretHeading, Proj.Heading(d))), half = HalfAngle + Mathf.Atan2(u.Def.Radius * 0.5f, m) * Mathf.Rad2Deg; if (off > half || !Perception.LineClear(me, u.Pos)) continue;
                u.LitUntil = Mathf.Max(u.LitUntil, Time.time + 0.4f); if (m < bd) { bd = m; _caught = u; }
            }
            float notice = Balance.Level == Difficulty.Calm ? 1.7f : Balance.Level == Difficulty.Squall ? 0.75f : 1.15f;
            if (_caught != null) { Target = _caught; LastKnown = _caught.Pos; LastSeenAt = Time.time; _lostT = 0; if (!Alerted) { Suspicion += dt / notice * Mathf.Lerp(1.3f, 0.75f, bd / _beamLen); if (Suspicion >= 1) { Suspicion = 1; Alerted = true; Perception.RaiseAlarm(_caught.Pos); } } else { Perception.Report(_caught, Unit); } }
            else { _lostT += dt; if (_lostT > 1.2f) Target = null; if (!Alerted) Suspicion = Mathf.Max(0, Suspicion - dt * 0.35f); else if (_lostT > 9 && !Perception.AlarmOn) { Alerted = false; Suspicion = 0.3f; } }
            // Follow whatever was caught with a lag the player can outrun, otherwise keep sweeping.
            float want, rate; if (_lostT < 2.4f && LastSeenAt > 0) { want = Proj.Heading(LastKnown - me); rate = Alerted ? 34 : 16; } else if (Order.Kind == OrderKind.Patrol && Order.Path != null && Order.Path.Length > 0) { want = Proj.Heading(Order.Path[_leg % Order.Path.Length] - me); rate = SweepSpeed; if (Mathf.Abs(Mathf.DeltaAngle(_aim, want)) < 2) { _pause += dt; if (_pause > 0.9f) { _pause = 0; _leg++; } } }
            else { want = _base + _dir * SweepArc; rate = SweepSpeed; if (Mathf.Abs(Mathf.DeltaAngle(_aim, want)) < 1.5f) { _pause += dt; if (_pause > 0.7f) { _pause = 0; _dir = -_dir; } } if (Perception.AlarmOn) want = Proj.Heading(Perception.AlarmPoint - me) + _dir * 25; }
            _aim = Mathf.MoveTowardsAngle(_aim, want, rate * dt); Unit.Control.HasAim = true; Unit.Control.AimPoint = me + Proj.Dir(_aim) * 10; float h = Unit.TurretHeading;
            Color c = Alerted ? new Color(1, 0.42f, 0.3f) : Color.Lerp(new Color(0.8f, 0.9f, 1), new Color(1, 0.8f, 0.4f), Suspicion); float dark = World.I != null ? Mathf.Clamp01(1.15f - World.I.Ambience.LightIntensity) : 0.5f, lift = Unit.Art != null && Unit.Art.TurretLamps != null ? (Unit.Art.Mount.z + Unit.Art.TurretLamps[0].z) * Proj.HeightToY : 1.6f * Proj.HeightToY;
            _light.color = c; _light.intensity = 0.7f + 1.5f * dark; _light.transform.localPosition = new Vector3(0, 0.2f, 0); _light.transform.localRotation = Quaternion.Euler(0, 0, h - 90); Vector2 f = Proj.Dir(h); Vector2 foot = f * _beamLen, top = new Vector2(0, lift) + f * 0.4f, ray = foot - top; float bl = ray.magnitude; _beam.transform.localPosition = (top + foot) * 0.5f; _beam.transform.localRotation = Quaternion.Euler(0, 0, Proj.Heading(ray)); _beam.transform.localScale = new Vector3(bl, _beamLen * HalfAngle / 11f, 1); c.a = 0.07f + 0.13f * dark; _beam.color = c;
        }
        void LateUpdate() { bool on = !Unit.Hidden; if (_light != null) { _light.enabled = on; _beam.enabled = on; } }
    }
}
