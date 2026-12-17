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
    /// hold it there long enough and the alarm goes up. The wedge on the ground is exactly what the lamp can see: wrecks and walls
    /// cut a shadow out of it, and a wire of light runs from the lens to whatever it has caught, amber first, then red.
    /// </summary>
    public class SearchlightBrain : UnitBrain
    {
        /// <summary>Half angle of the beam in degrees.</summary>
        public float HalfAngle = 11; public float SweepArc = 65, SweepSpeed = 22;
        /// <summary>Length of the beam in units; starts at the unit's sight range. Changes are eased.</summary>
        public float Reach;
        /// <summary>No power: the lamp dies with a stutter, sees nothing and stands still. Set back to false to relight it.</summary>
        public bool Dark;
        /// <summary>Glued to a point instead of sweeping, e.g. the rig everybody is after.</summary>
        public System.Func<Vector2?> Track;
        /// <summary>Raised when this lamp is the one that gives the alarm.</summary>
        public static event System.Action<SearchlightBrain, Unit> Caught;
        float _aim, _base, _lostT, _pause, _power = 1, _click, _flare; int _dir = 1; Light2D _light; SpriteRenderer _beam, _lens; Unit _caught; float _beamLen;
        const int Rays = 19, Rings = 5; Mesh _fan; MeshRenderer _fanR; LineRenderer _wire; readonly Vector3[] _v = new Vector3[Rays * Rings]; readonly Color[] _c = new Color[Rays * Rings]; readonly float[] _far = new float[Rays]; int _beat; float _open;
        static readonly float[] RingAt = { 0.03f, 0.3f, 0.66f };
        protected override void OnAttach()
        {
            _base = _aim = Unit.Heading; _dir = Seed < 0.5f ? 1 : -1; Reach = _beamLen = Unit.Def.SightRange; _open = _beamLen; _beat = Seed < 0.5f ? 0 : 1; var go = new GameObject("beam"); go.transform.SetParent(transform, false); _light = go.AddComponent<Light2D>(); _light.lightType = Light2D.LightType.Point; _light.pointLightInnerAngle = HalfAngle * 1.5f; _light.pointLightOuterAngle = HalfAngle * 2.5f; _light.falloffIntensity = 0.35f; _light.shadowsEnabled = false;
            _beam = Proc.Renderer("cone", transform, Cone, Proc.Additive, Layers.Overlay, -5); _lens = Proc.Renderer("lens", transform, Proc.Glow, Proc.Additive, Layers.Overlay, -4);
            _fan = new Mesh { name = "Beam" }; _fan.MarkDynamic(); var uv = new Vector2[_v.Length]; for (int i = 0; i < uv.Length; i++) uv[i] = new Vector2(0.5f, 0.5f); var t = new int[(Rays - 1) * (Rings - 1) * 6]; int n = 0; for (int r = 0; r < Rings - 1; r++) for (int i = 0; i < Rays - 1; i++) { int a = r * Rays + i; t[n++] = a; t[n++] = a + Rays; t[n++] = a + 1; t[n++] = a + 1; t[n++] = a + Rays; t[n++] = a + Rays + 1; }
            _fan.vertices = _v; _fan.uv = uv; _fan.triangles = t; _fan.bounds = new Bounds(Vector3.zero, Vector3.one * 90); if (_fanMat == null) _fanMat = new Material(Proc.Additive) { mainTexture = Proc.Pixel.texture, name = "Beam" };
            var f = new GameObject("fan"); f.transform.SetParent(transform, false); f.AddComponent<MeshFilter>().sharedMesh = _fan; _fanR = f.AddComponent<MeshRenderer>(); _fanR.sharedMaterial = _fanMat; _fanR.sortingLayerName = Layers.Decal; _fanR.sortingOrder = World.OverWater + 50;
            _wire = new GameObject("wire").AddComponent<LineRenderer>(); _wire.transform.SetParent(transform, false); _wire.sharedMaterial = _fanMat; _wire.positionCount = 2; _wire.useWorldSpace = true; _wire.sortingLayerName = Layers.Overlay; _wire.sortingOrder = -3; _wire.enabled = false;
        }
        static Material _fanMat; void OnDestroy() { if (_fan != null) Destroy(_fan); }
        /// <summary>Wedge with its point at the left edge, drawn one unit long.</summary>
        static Sprite Cone => Proc.Make("cone", 256, 128, 256, (x, y) => { float t = x + 0.5f, w = t * 0.2126f + 0.008f, e = Mathf.Abs(y) / w; float a = Mathf.Clamp01((1 - e) * 5) * Mathf.Clamp01(t * 9) * Mathf.Pow(Mathf.Clamp01((1 - t) * 1.15f), 0.8f); return new Color(1, 1, 1, a * Mathf.Lerp(0.75f, 0.35f, e)); });
        public override void SetOrder(Order o) { base.SetOrder(o); if (o.Kind == OrderKind.Guard) { Home = Unit.Pos; } }
        /// <summary>Will the beam pass over this point within so many seconds? `pad` is the size of the thing standing there.</summary>
        public bool Lights(Vector2 p, float seconds, float pad, out float side)
        {
            side = 0; if (Dark) return false; Vector2 d = p - Unit.Pos; float m = d.magnitude; if (m > _beamLen + pad) return false; float off = Mathf.DeltaAngle(Unit.TurretHeading, Proj.Heading(d)), half = HalfAngle + Mathf.Atan2(pad, Mathf.Max(0.5f, m)) * Mathf.Rad2Deg, go = Target != null ? 0 : _dir * SweepSpeed * seconds; if (SweepArc < 180 && Target == null) go = Mathf.Clamp(Mathf.DeltaAngle(_base, _aim) + go, -SweepArc, SweepArc) - Mathf.DeltaAngle(_base, _aim);
            if (off < Mathf.Min(0, go) - half || off > Mathf.Max(0, go) + half || !Perception.LineClear(Unit.Pos, p)) return false; side = Mathf.Abs(off) < half ? (off * _dir > half * 0.4f ? _dir : -_dir) : Mathf.Sign(off); return true;
        }
        /// <summary>Put the sweep somewhere, so several lamps keep a rhythm the player can learn. An arc of 180 or more goes round and round like a lighthouse.</summary>
        public SearchlightBrain Sweep(float heading, float arc, float speed, float start = 0, int dir = 1) { _base = heading; SweepArc = arc; SweepSpeed = speed; _aim = heading + start * arc; Unit.TurretHeading = _aim; _dir = dir; return this; }
        public override void Tick(float dt)
        {
            Unit.Control = default; _caught = null; _power = Mathf.MoveTowards(_power, Dark ? 0 : 1, dt * 1.6f); _beamLen = Mathf.MoveTowards(_beamLen, Reach, dt * 9); float bd = 1e9f; var all = Unit.All; Vector2 me = Unit.Pos;
            if (Dark) { Target = null; Alerted = false; Suspicion = 0; Unit.Control.HasAim = true; Unit.Control.AimPoint = me + Proj.Dir(_aim) * 10; Show(me, dt); return; }
            for (int i = 0; i < all.Count; i++)
            {
                var u = all[i]; if (!Unit.Hostile(Unit.Team, u.Team) || !u.IsTargetable || u.Hidden) continue; Vector2 d = u.Pos - me; float m = d.magnitude; if (m > _beamLen + u.Def.Radius * 0.4f) continue; float off = Mathf.Abs(Mathf.DeltaAngle(Unit.TurretHeading, Proj.Heading(d))), half = HalfAngle + Mathf.Atan2(u.Def.Radius * 0.4f, m) * Mathf.Rad2Deg; if (off > half || !Perception.LineClear(me, u.Pos)) continue;
                u.LitUntil = Mathf.Max(u.LitUntil, Time.time + 0.4f); if (m < bd) { bd = m; _caught = u; }
            }
            float notice = Balance.Level == Difficulty.Calm ? 1.7f : Balance.Level == Difficulty.Squall ? 0.75f : 1.15f;
            if (_caught != null) { Target = _caught; LastKnown = _caught.Pos; LastSeenAt = Time.time; _lostT = 0; if (!Alerted) { Suspicion += dt / notice * Mathf.Lerp(1.3f, 0.75f, bd / _beamLen); _click -= dt * (3 + 11 * Suspicion); if (_click <= 0) { _click = 1; AudioDirector.Play("ui_tick", _caught.Pos, 0.45f + 0.5f * Suspicion, 0.02f); } if (Suspicion >= 1) { Suspicion = 1; Alerted = true; _flare = 1; if (!Perception.AlarmOn) { Caught?.Invoke(this, _caught); Fx.Light(Unit.Pos, new Color(1, 0.35f, 0.2f), 9, 2.2f, 0.6f, 4); } Perception.RaiseAlarm(_caught.Pos); } } else { Perception.Report(_caught, Unit); } }
            else { _lostT += dt; if (_lostT > 1.2f) Target = null; if (!Alerted) Suspicion = Mathf.Max(0, Suspicion - dt * 0.35f); else if (_lostT > 9 && !Perception.AlarmOn) { Alerted = false; Suspicion = 0.3f; } }
            // Follow whatever was caught with a lag the player can outrun, otherwise keep sweeping.
            float want, rate; Vector2? pinned = Track?.Invoke(); if (pinned.HasValue) { want = Proj.Heading(pinned.Value - me); rate = 46; } else if (_lostT < 2.4f && LastSeenAt > 0) { want = Proj.Heading(LastKnown - me); rate = Alerted ? 34 : 16; } else if (Order.Kind == OrderKind.Patrol && Order.Path != null && Order.Path.Length > 0) { want = Proj.Heading(Order.Path[_leg % Order.Path.Length] - me); rate = SweepSpeed; if (Mathf.Abs(Mathf.DeltaAngle(_aim, want)) < 2) { _pause += dt; if (_pause > 0.9f) { _pause = 0; _leg++; } } }
            else if (SweepArc >= 180 && !Perception.AlarmOn) { want = _aim + _dir * 60; rate = SweepSpeed; }
            else { want = _base + _dir * SweepArc; rate = SweepSpeed; if (Mathf.Abs(Mathf.DeltaAngle(_aim, want)) < 1.5f) { _pause += dt; if (_pause > 0.7f) { _pause = 0; _dir = -_dir; } } if (Perception.AlarmOn) want = Proj.Heading(Perception.AlarmPoint - me) + _dir * 25; }
            _aim = Mathf.MoveTowardsAngle(_aim, want, rate * dt); Unit.Control.HasAim = true; Unit.Control.AimPoint = me + Proj.Dir(_aim) * 10; Show(me, dt);
        }
        void Show(Vector2 me, float dt)
        {
            float p = _power <= 0 || _power >= 1 ? _power : _power * (Mathf.PerlinNoise(Time.time * 22, Seed * 9) > 0.42f ? 1 : 0.15f), h = Unit.TurretHeading; bool on = p > 0.01f && !Unit.Hidden, seen = Waves.Seen(me, _beamLen + 2); _flare = Mathf.MoveTowards(_flare, 0, dt * 0.8f);
            _light.enabled = _beam.enabled = _lens.enabled = _fanR.enabled = on && seen; if (!on || !seen) { _wire.enabled = false; return; }
            Color c = Alerted ? new Color(1, 0.36f, 0.24f) : Color.Lerp(new Color(0.8f, 0.9f, 1), new Color(1, 0.74f, 0.3f), Mathf.Clamp01(Suspicion * 2.2f)); float dark = World.I != null ? Mathf.Clamp01(1.15f - World.I.Ambience.LightIntensity) : 0.5f, lift = Unit.Art != null && Unit.Art.TurretLamps != null ? (Unit.Art.Mount.z + Unit.Art.TurretLamps[0].z) * Proj.HeightToY : 1.6f * Proj.HeightToY;
            if ((_beat++ & 1) == 0) Fan(me, h, c.linear, (0.1f + 0.17f * dark) * p);
            _light.color = c; _light.intensity = (0.7f + 1.5f * dark) * p; _light.pointLightInnerRadius = _open * 0.5f; _light.pointLightOuterRadius = _open * 1.08f; _light.transform.localPosition = new Vector3(0, 0.2f, 0); _light.transform.localRotation = Quaternion.Euler(0, 0, h - 90);
            Vector2 f = Proj.Dir(h), foot = f * _open, top = new Vector2(0, lift) + f * 0.4f, ray = foot - top; _beam.transform.localPosition = (top + foot) * 0.5f; _beam.transform.localRotation = Quaternion.Euler(0, 0, Proj.Heading(ray)); _beam.transform.localScale = new Vector3(ray.magnitude, _open * HalfAngle / 11f, 1); var b = c; b.a = (0.03f + 0.07f * dark) * p; _beam.color = b;
            float s = 1.5f + 1.4f * Suspicion + 3 * _flare; _lens.transform.localPosition = top; _lens.transform.localScale = new Vector3(s, s, 1); b.a = p * (0.6f + 0.4f * Suspicion); _lens.color = b;
            bool wire = _caught != null && Suspicion > 0.02f || _flare > 0.25f && Target != null; _wire.enabled = wire; if (!wire) return; var t = _caught != null ? _caught : Target; if (t == null) { _wire.enabled = false; return; } var lin = c.linear; lin.a = Mathf.Clamp01(0.25f + Suspicion * 0.75f) * p; _wire.startColor = lin; _wire.endColor = lin; _wire.startWidth = 0.05f; _wire.endWidth = 0.06f + 0.14f * Suspicion; _wire.SetPosition(0, (Vector2)transform.position + top); _wire.SetPosition(1, Proj.Lift(t.Pos, 0.6f + t.Height));
        }
        Vector2 Ray(float h, int i) => Proj.Dir(h + (i == 0 ? -1.06f : i == Rays - 1 ? 1.06f : Mathf.Lerp(-1, 1, (i - 1) / (Rays - 3f))) * HalfAngle);
        /// <summary>The lit ground, ray by ray, stopping at whatever stands in the way.</summary>
        void Fan(Vector2 me, float h, Color c, float a)
        {
            float sum = 0; var nav = World.I?.Nav; for (int i = 0; i < Rays; i++) { float far = _beamLen; if (nav != null && nav.Raycast(me, me + Ray(h, i) * _beamLen, out var hit)) far = Mathf.Max(1.2f, (hit - me).magnitude + 0.4f); _far[i] = far; if (i >= 5 && i < Rays - 5) sum += far; }
            // What stands in the way is known cell by cell. Light does not end in squares: round the steps off, and let the last yard fade.
            for (int pass = 0; pass < 2; pass++) { float last = _far[0]; for (int i = 1; i < Rays - 1; i++) { float was = _far[i]; _far[i] = Mathf.Min(was + 0.5f, (last + 2 * was + _far[i + 1]) * 0.25f); last = was; } _far[0] = _far[1]; _far[Rays - 1] = _far[Rays - 2]; }
            for (int i = 0; i < Rays; i++)
            {
                Vector2 d = Ray(h, i); float far = _far[i], edge = i == 1 || i == Rays - 2 ? 1.7f : 1; bool rim = i == 0 || i == Rays - 1;
                for (int r = 0; r < Rings; r++) { float at = r < 3 ? far * RingAt[r] : r == 3 ? Mathf.Max(far * 0.72f, far - 1.1f) : far + 0.35f; int v = r * Rays + i; _v[v] = new Vector3(d.x * at, d.y * at + 0.02f, 0); c.a = rim || r == 4 ? 0 : a * edge * Mathf.Lerp(1.25f, 0.7f, at / _beamLen); _c[v] = c; }
            }
            _open = Mathf.Lerp(_open, sum / (Rays - 10), 0.35f); _fan.SetVertices(_v); _fan.SetColors(_c);
        }
    }
}
