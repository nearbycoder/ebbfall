using System;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Foreclosure, Stroud's landship. It asks one question at a time.
    /// First it grinds forward, both batteries working, and lays ringed broadsides across whoever it is looking at.
    /// From seven tenths hull it also charges: horn, lamps up, a lane of chevrons burning along the ground, then twenty-odd units of landship.
    /// Get out of the lane and it ends up stuck fast, steaming, and soft. At two fifths its plating tears open and it stops pacing itself.
    /// Missions may subclass it or replace it through BrainFactory.
    /// </summary>
    public class ForeclosureBrain : UnitBrain
    {
        /// <summary>0, 1 or 2: rises at seven tenths and two fifths hull.</summary>
        public int Phase => Unit.Hp01 > 0.7f ? 0 : Unit.Hp01 > 0.4f ? 1 : 2;
        /// <summary>Raised once when its plating tears open, at two fifths hull.</summary>
        public event Action Breached;
        /// <summary>Raised when it commits to a charge, and when it ends up stuck after one.</summary>
        public event Action Charging, StuckFast;
        public bool IsStuck => _state == State.Stuck; public bool IsCharging => _state == State.Charge || _state == State.Wind;
        /// <summary>It stays on this ground: centre and half size. Zero size means anywhere.</summary>
        public Rect Ground;
        protected float Broadside = 5, Ram = 6; protected override float Score(Unit o, float dist) => dist - (o.IsPlayerControlled ? 5 : 0);

        enum State { Fight, Wind, Charge, Stuck } State _state; float _t, _shift, _crush, _full, _lane, _gone; bool _torn; Vector2 _goal, _from, _dir; int _last;
        static float WindUp => Balance.Level == Difficulty.Calm ? 2.3f : Balance.Level == Difficulty.Squall ? 1.45f : 1.8f;

        public override void Tick(float dt)
        {
            base.Tick(dt); if (_torn || Unit.Hp01 > 0.4f) return; _torn = true; if (Unit.Dress != null) Unit.Dress.Open = true; Unit.DamageTakenMultiplier = 1.15f; Ram = Mathf.Min(Ram, 3);
            Fx.Play("explosion_large", Unit.Pos, 0, 1, 2.5f); Fx.Play("debris_ceramic", Unit.Pos, 0, 1.6f, 2.5f); AudioDirector.Play("explosion_large", Unit.Pos); Fx.Shake(0.7f, Unit.Pos); Breached?.Invoke();
        }
        protected override void Act(float dt)
        {
            if (_state == State.Fight) { if (Phase > 0 && Target != null && !Unit.HoldFire && !Unit.Frozen && (Ram -= dt) <= 0) Begin(); if (_state == State.Fight) { Hide(dt); base.Act(dt); return; } }
            _t += dt; if (_state == State.Wind) Wind(dt); else if (_state == State.Charge) Run(dt); else { Hide(dt); Unit.Control.Move = Vector2.zero; if (Random.value < dt * 7) Fx.Play("steam", Unit.Pos + Random.insideUnitCircle * 2.4f, 90, 1.5f, 1.2f); if (Target != null && _t > 1.2f) AimAndFire(dt); if (_t >= _full) { _state = State.Fight; Unit.DamageTakenMultiplier = _torn ? 1.15f : 1; Ram = (Phase == 2 ? 8.5f : 13) * Balance.Pace; } }
        }

        // ---- the ordinary fight ----
        protected override void Decide()
        {
            if (Target == null) return; _shift -= 0.23f; if (_shift > 0) return; _shift = 6; Vector2 from = Unit.Pos - Target.Pos; float bearing = Proj.Heading(from) + Random.Range(-45f, 45f), range = Phase == 2 ? 9 : 13; _goal = Target.Pos + Proj.Dir(bearing) * range;
            if (Ground.width > 0) _goal = new Vector2(Mathf.Clamp(_goal.x, Ground.xMin, Ground.xMax), Mathf.Clamp(_goal.y, Ground.yMin, Ground.yMax)); if (World.I != null) _goal = World.I.Nav.NearestWalkable(_goal, Unit.Def.Move, Unit.Def.Radius, 14);
        }
        protected override void Fight(float dt)
        {
            if (_goal != Vector2.zero && (_goal - Unit.Pos).magnitude > 2.5f) Go(_goal, 2, dt, Phase == 2 ? 1.25f : 0.95f); if (Unit.Control.Move.sqrMagnitude < 0.05f) Unit.FaceHeading = Proj.Heading(Target.Pos - Unit.Pos); AimAndFire(dt);
            Broadside -= dt; if (Broadside > 0 || !Sees || Ram < 2 && Phase > 0) return; Broadside = (Phase == 0 ? 9.5f : Phase == 1 ? 10 : 7.5f) * Balance.Pace;
            // A line of shells laid across where the target is heading: run along it and you are caught, cut across and you are clear.
            Vector2 c = Target.Pos + Target.Velocity * 0.9f, axis = Target.Velocity.sqrMagnitude > 2 ? Target.Velocity.normalized : new Vector2(-(Target.Pos - Unit.Pos).normalized.y, (Target.Pos - Unit.Pos).normalized.x); int n = 4 + Phase; var w = WeaponCatalog.Copy("deck_gun"); w.DamageAmount = 46 * Balance.EnemyDamage; w.SplashRadius = 2.5f; w.ImpactFx = "explosion_medium";
            for (int i = 0; i < n; i++) Battle.I.Shots.Incoming(c + axis * ((i - (n - 1) * 0.5f) * 4.1f), w, Unit.Team, 1.15f + i * 0.14f, 0); Fx.Shake(0.3f, Unit.Pos); AudioDirector.Play("fire_cannon", Unit.Pos); for (int i = 0; i < 3; i++) Fx.Play("flash_large", Unit.Pos + Proj.Dir(Unit.Heading + 90) * (i - 1) * 1.6f, Proj.Heading(Target.Pos - Unit.Pos), 1.2f, 2.4f);
        }

        // ---- the charge ----
        /// <summary>How far it could run that way: up to 27 units, less when a cliff, the sea or something that will not break is in the way.</summary>
        float Clear(Vector2 dir)
        {
            var m = World.I.Map; float h = m.HeightAt(Unit.Pos), d = 1.5f; for (; d < 27; d += 1.5f) { Vector2 p = Unit.Pos + dir * (d + Unit.Def.Radius); if (!m.InBounds(p, 3) || m.DepthAt(p) > 1.2f) break; float q = m.HeightAt(p); if (Mathf.Abs(q - h) > 0.7f) break; h = q; var o = World.I.PropAt(p, 0.6f); if (o != null && o.Hp <= 0 && o.Height > 0.6f) break; if (Ground.width > 0 && !Ground.Contains(p)) break; } return d - 1.5f;
        }
        void Begin()
        {
            _dir = (Target.Pos - Unit.Pos).normalized; _lane = Clear(_dir); if (_lane < 9) { Ram = 1.2f; return; }
            _state = State.Wind; _t = 0; _full = WindUp; _from = Unit.Pos; AudioDirector.Play("horn", Unit.Pos, 1, 0); Fx.Shake(0.25f, Unit.Pos); Charging?.Invoke(); Mark(true);
        }
        void Wind(float dt)
        {
            // It keeps turning with its target until the last third of a second, then the lane is fixed.
            Unit.Control.Move = Vector2.zero; float left = _full - _t; if (left > 0.45f && Target != null) { float want = Proj.Heading(Target.Pos + Target.Velocity * 0.35f - Unit.Pos), now = Proj.Heading(_dir); _dir = Proj.Dir(Mathf.MoveTowardsAngle(now, want, dt * 26)); _lane = Mathf.Max(6, Clear(_dir)); _from = Unit.Pos; }
            Unit.Heading = Mathf.MoveTowardsAngle(Unit.Heading, Proj.Heading(_dir), dt * 110); Unit.Control.HasAim = true; Unit.Control.AimPoint = Unit.Pos + _dir * 12; if (Random.value < dt * 24) Fx.Play("track_dust", Unit.Pos - _dir * 3 + Random.insideUnitCircle * 1.6f, Proj.Heading(-_dir), 1.8f); if (Random.value < dt * 5) Fx.Play("smoke_pop", Unit.Pos - _dir * 2.4f, 90, 0.9f, 2.4f);
            Paint(Mathf.Clamp01(_t / _full), 1); if ((_crush -= dt) <= 0) { _crush = 0.25f; for (float d = 2; d < _lane + 3; d += 3) Battle.I.Shots.AddHazard(_from + _dir * d, 3.3f, 0.35f, Unit.Team); }
            if (_t < _full) return; _state = State.Charge; _t = 0; _gone = 0; AudioDirector.Play("ability_dash", Unit.Pos); AudioDirector.Play("fire_rocket", Unit.Pos); Fx.Shake(0.5f, Unit.Pos);
        }
        void Run(float dt)
        {
            float v = Mathf.Lerp(6, 13.5f, _t / 0.55f); Unit.HeadingLock = Proj.Heading(_dir); Unit.Control.Move = _dir; Unit.Velocity = _dir * v; _gone += v * dt; Paint(1, Mathf.Clamp01(1 - _gone / Mathf.Max(1, _lane) * 0.7f));
            Fx.Shake(0.05f, Unit.Pos); Fx.Play("track_dust", Unit.Pos - _dir * 2.6f + Random.insideUnitCircle * 2, Proj.Heading(-_dir), 2.2f); bool hit = false;
            if ((_crush -= dt) <= 0) { _crush = 0.1f; Battle.I.Shots.AddHazard(Unit.Pos + _dir * 5, 4, 0.2f, Unit.Team); World.I.SplashProps(Unit.Pos + _dir * 2.6f, 3.2f, 900, DamageKind.Ram, Unit); var m = World.I.Map; Vector2 p = Unit.Pos + _dir * (Unit.Def.Radius + 0.9f); hit = Mathf.Abs(m.HeightAt(p) - m.HeightAt(Unit.Pos)) > 1 || !m.InBounds(p, 2); if (!hit && _t > 0.5f && (Unit.Pos - _was).magnitude < 0.35f) hit = true; _was = Unit.Pos; }
            if (_gone < _lane && !hit && _t < 3.4f) return; _state = State.Stuck; _t = 0; _full = hit ? 4.6f : 3.6f; Unit.HeadingLock = null; Unit.Velocity *= 0.2f; Unit.DamageTakenMultiplier = 1.7f; Fx.Shake(hit ? 0.9f : 0.5f, Unit.Pos); Fx.Play("dust_land", Unit.Pos + _dir * 2.5f, 0, 2.6f); Fx.Play("steam", Unit.Pos, 90, 2.4f, 2); AudioDirector.Play(hit ? "ram" : "impact_metal", Unit.Pos); Fx.Text("Stuck fast", Unit.Pos + Vector2.up * 3, new Color(1, 0.86f, 0.5f)); StuckFast?.Invoke();
        }
        Vector2 _was;

        // ---- what the player sees of it ----
        Transform _marks; readonly SpriteRenderer[] _arrow = new SpriteRenderer[10]; readonly SpriteRenderer[] _eye = new SpriteRenderer[2]; Light2D _beam; float _show;
        static Sprite Arrow => Proc.Make("charge_chevron", 128, 160, 32, (x, y) =>
        {
            // A worn painted chevron, wide as the hull, pointing along +x; patchy so it reads as light on broken ground.
            float ay = Mathf.Abs(y), d = Mathf.Abs(x + ay * 0.62f - 0.16f) - 0.085f, side = ay - 0.6f, n = Mathf.PerlinNoise(x * 17 + 3, y * 17 + 8) * 0.5f + Mathf.PerlinNoise(x * 41 + 9, y * 41) * 0.5f; return new Color(1, 1, 1, Mathf.Clamp01(0.5f - Mathf.Max(d, side) * 22) * Mathf.Clamp01(0.25f + n * 1.3f));
        });
        void Mark(bool on)
        {
            if (_marks == null)
            {
                _marks = new GameObject("charge lane").transform; _marks.SetParent(World.I.transform, false); for (int i = 0; i < _arrow.Length; i++) _arrow[i] = Proc.Renderer("chevron", _marks, Arrow, Proc.Additive, Layers.Decal, World.OverWater + 900); for (int i = 0; i < 2; i++) _eye[i] = Proc.Renderer("lamp", _marks, Proc.Glow, Proc.Additive, Layers.Air, 900);
                _beam = new GameObject("beam").AddComponent<Light2D>(); _beam.transform.SetParent(_marks, false); _beam.lightType = Light2D.LightType.Point; _beam.pointLightInnerRadius = 2; _beam.pointLightOuterRadius = 28; _beam.pointLightInnerAngle = 14; _beam.pointLightOuterAngle = 34; _beam.falloffIntensity = 0.5f; _beam.color = new Color(1, 0.84f, 0.6f); _beam.shadowsEnabled = false;
            }
            _marks.gameObject.SetActive(on); _show = on ? 1 : 0;
        }
        void Paint(float lit, float alpha)
        {
            if (_marks == null) return; _show = alpha; float h = Proj.Heading(_dir); int n = Mathf.Clamp(Mathf.CeilToInt(_lane / 2.9f), 2, _arrow.Length); for (int i = 0; i < _arrow.Length; i++)
            {
                var a = _arrow[i]; bool on = i < n; if (a.enabled != on) a.enabled = on; if (!on) continue; float at = (i + 0.9f) * (_lane + 3) / n; Vector2 p = _from + _dir * at; a.transform.position = p; a.transform.rotation = Quaternion.Euler(0, 0, h); a.transform.localScale = new Vector3(0.82f, 1.35f, 1);
                // The lane lights from the hull outward, and the last third of the wind-up it all burns red.
                float k = Mathf.Clamp01(lit * n * 1.35f - i), run = Mathf.Repeat(Time.time * 2.6f - i * 0.16f, 1); bool behind = _state == State.Charge && at < _gone; var c = Color.Lerp(new Color(1, 0.62f, 0.16f), new Color(1, 0.16f, 0.05f), Mathf.InverseLerp(0.55f, 0.8f, lit)); c.a = behind ? 0 : k * alpha * (0.34f + 0.5f * Mathf.Exp(-run * 3)); a.color = c;
            }
            float b = Mathf.SmoothStep(0, 1, lit * 1.6f) * alpha; _beam.transform.position = Unit.Pos + _dir * 2.4f; _beam.transform.rotation = Quaternion.Euler(0, 0, h - 90); _beam.intensity = b * 2.1f; for (int i = 0; i < 2; i++) { Vector2 s = new Vector2(-_dir.y, _dir.x) * (i == 0 ? 1.15f : -1.15f); _eye[i].transform.position = Unit.Pos + _dir * 3 + s + Vector2.up * 0.9f; _eye[i].transform.localScale = Vector3.one * (2.2f + 1.6f * b); _eye[i].color = new Color(1, 0.9f, 0.7f, b); }
        }
        void Hide(float dt) { if (_show <= 0 || _marks == null) return; _show = Mathf.MoveTowards(_show, 0, dt * 2.4f); Paint(1, _show); if (_show <= 0) _marks.gameObject.SetActive(false); }
        void OnDestroy() { if (_marks != null) Destroy(_marks.gameObject); }
    }
}
