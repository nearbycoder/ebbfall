using UnityEngine;

namespace Ebbfall
{
    /// <summary>Driving. Input is a direction in world space; each MoveKind turns that into its own kind of momentum.</summary>
    public partial class Unit
    {
        const float FloodTime = 1.1f;              // seconds over your depth before the engine goes
        internal Vector2 Pos;                      // cached transform position, authoritative during a frame
        internal Vector2 LastPos;
        internal float AiBoost = 1;                // squadmates catching up with the leader
        Vector2 _knock; float _spin, _flood, _reverseTime, _stunLeft, _slowLeft, _slow = 1, _hopLeft, _hopTime, _hopHeight, _extraHeight, _sinkT;
        bool _reversing; float _wade, _groundSpeed = 1; internal float Bank, Pitch; internal float TravelSinceTrack; float _lastRam = -9;

        /// <summary>Shove the unit; heavier machines move less.</summary>
        public void Push(Vector2 impulse) { if (Def.Move != MoveKind.Static && !DugIn) _knock += impulse / Mathf.Max(0.6f, Def.Radius * Def.Radius); }
        public void Stun(float seconds) { if (!Def.IsBoss) _stunLeft = Mathf.Max(_stunLeft, seconds); }
        public void Slow(float factor, float seconds) { _slow = Mathf.Min(_slowLeft > 0 ? _slow : 1, Def.IsBoss ? Mathf.Lerp(factor, 1, 0.7f) : factor); _slowLeft = Mathf.Max(_slowLeft, seconds); }
        public float WaterDepth => _wade;
        /// <summary>Top speed right now, after upgrades, ground, slope and water.</summary>
        public float CurrentTopSpeed => Def.Speed * SpeedMultiplier * AiBoost * Mods.Speed * _groundSpeed * (_slowLeft > 0 ? _slow : 1) * (Braced ? 0.35f : 1);
        internal float Mass => Def.Radius * Def.Radius * (Def.Move == MoveKind.Tracked ? 1.7f : Def.Move == MoveKind.Hover ? 0.8f : 1);

        internal void TickMotion(float dt, MapData map)
        {
            LastPos = Pos; if (_stunLeft > 0) _stunLeft -= dt; if (_slowLeft > 0) _slowLeft -= dt;
            if (Sinking) { TickSink(dt); return; }
            TickHeight(dt);
            if (Parent != null) { if (!Parent.Alive) { Kill(new DamageInfo { Kind = DamageKind.Script, Point = Pos }); return; } Pos = Parent.Pos + Rot(ParentOffset, Parent.Heading); Velocity = Parent.Velocity; return; }
            if (Def.Move == MoveKind.Static) return;
            bool held = Frozen || Stunned || DugIn; Vector2 want = held ? Vector2.zero : Vector2.ClampMagnitude(Control.Move, 1); float mag = want.magnitude; if (mag < 0.08f) { want = Vector2.zero; mag = 0; }
            SampleGround(map, want, mag);
            float top = CurrentTopSpeed;
            if (_dashLeft > 0) TickDash(dt, want, mag);
            else if (HeadingLock.HasValue) { Heading = HeadingLock.Value; Velocity = Vector2.MoveTowards(Velocity, want * top, Def.Accel * dt); Pitch = Bank = SideSlip = 0; }
            else switch (Def.Move)
            {
                case MoveKind.Air: TickAir(dt, want, mag, top); break;
                case MoveKind.Hover: TickHover(dt, want, mag, top); break;
                default: TickWheels(dt, want, mag, top); break;
            }
            Pos += (Velocity + _knock) * dt; _knock *= Mathf.Exp(-5f * dt); if (_knock.sqrMagnitude < 0.01f) _knock = Vector2.zero;
        }

        void SampleGround(MapData map, Vector2 want, float mag)
        {
            _groundSpeed = 1; _wade = 0; if (map == null || IsAir) return;
            float h = map.HeightAt(Pos); _wade = Hopping ? 0 : Mathf.Max(0, map.WaterLevel - h); bool hover = Def.Move == MoveKind.Hover, tough = Has(Perk.SoftSandTyres);
            if (!hover)
            {
                switch (map.SurfaceAt(Pos))
                {
                    case Surface.Road: _groundSpeed = Def.Move == MoveKind.Wheeled ? 1.12f : 1.04f; break;
                    case Surface.Deck: _groundSpeed = 1.06f; break;
                    case Surface.Silt: _groundSpeed = tough ? 1 : Def.Move == MoveKind.Wheeled ? 0.93f : 0.97f; break;
                    case Surface.Rock: _groundSpeed = tough ? 1 : 0.92f; break;
                }
                if (_wade > 0.02f) _groundSpeed *= tough && _wade < MapData.WadeDepth ? 0.85f : Mathf.Lerp(0.85f, 0.34f, _wade / MapData.WadeDepth);
            }
            else _groundSpeed = _wade > 0 ? 1.06f : 1;
            if (mag > 0 && _wade < 0.05f)
            {
                // Climbing costs speed, rolling downhill gives a little back.
                Vector2 d = want / mag; float grade = map.HeightAt(Pos + d * 0.9f) - map.HeightAt(Pos - d * 0.9f); grade /= 1.8f;
                _groundSpeed *= Mathf.Clamp(1 - grade * (hover ? 0.9f : 0.75f), 0.4f, 1.12f);
            }
            // Deep water: the hull floods, then the machine is lost. Grace lets a driver reverse out.
            if (!hover && !Hopping && _wade > MapData.WadeDepth + 0.12f && !Invulnerable && !Def.IsBoss) { _flood += Time.deltaTime * Mathf.Clamp(_wade / 0.8f, 0.7f, 1.8f); if (_flood >= FloodTime) BeginSink(); }
            else _flood = Mathf.Max(0, _flood - Time.deltaTime * 0.8f);
        }

        void Turn(float diff, float rate, float dt)
        {
            float want = Mathf.Clamp(diff * 7f, -rate, rate); _spin = Mathf.MoveTowards(_spin, want, rate * 9f * dt); float step = _spin * dt; if (Mathf.Abs(step) > Mathf.Abs(diff) && step * diff > 0) { step = diff; _spin = 0; }
            Heading = Mathf.Repeat(Heading + step, 360);
        }

        void TickWheels(float dt, Vector2 want, float mag, float top)
        {
            bool tracked = Def.Move == MoveKind.Tracked; Vector2 fwd = Forward, side = new Vector2(-fwd.y, fwd.x); float vf = Vector2.Dot(Velocity, fwd), vs = Vector2.Dot(Velocity, side), target = 0, rate = Def.TurnRate * Mods.Turn * (_slowLeft > 0 ? _slow : 1);
            if (mag > 0)
            {
                float diff = Mathf.DeltaAngle(Heading, Proj.Heading(want)), back = 180 - Mathf.Abs(diff), limit = _reversing ? 70 : tracked ? 50 : 42;
                // Wheeled rigs back up for a moment, then swing round: nobody drives a whole map in reverse.
                _reversing = back < limit && (tracked || _reverseTime < 0.9f || Mathf.Abs(vf) < 0.5f && _reverseTime < 1.2f) && !(vf > top * 0.75f && !tracked && IsPlayerControlled == false);
                _reverseTime = back < limit ? _reverseTime + dt : 0;
                if (_reversing) diff = Mathf.DeltaAngle(Heading + 180, Proj.Heading(want));
                float a = Mathf.Abs(diff);
                if (tracked) { Turn(diff, rate, dt); target = top * mag * Mathf.Clamp01(1.25f - a / 62f); }
                else
                {
                    // A wheeled hull needs to roll to steer, but never so much that it feels unresponsive from rest.
                    Turn(diff, rate * Mathf.Lerp(0.6f, 1, Mathf.Clamp01(Mathf.Abs(vf) / (top * 0.35f + 0.1f))), dt); target = top * mag * Mathf.Lerp(1, 0.42f, Mathf.Clamp01((a - 15) / 75));
                }
                if (_reversing) target *= tracked ? -0.72f : -0.62f;
            }
            else
            {
                _reversing = false; _reverseTime = 0;
                if (tracked && FaceHeading.HasValue && !Stunned && !DugIn) Turn(Mathf.DeltaAngle(Heading, FaceHeading.Value), rate * 0.8f, dt); else { _spin = Mathf.MoveTowards(_spin, 0, rate * 9 * dt); }
            }
            float accel = Def.Accel * Mods.Accel, use = Mathf.Abs(target) < Mathf.Abs(vf) || target * vf < 0 ? accel * 1.7f : accel; float before = vf; vf = Mathf.MoveTowards(vf, target, use * dt);
            Surface s = World.I != null ? World.I.Map.SurfaceAt(Pos) : Surface.Silt; float grip = tracked ? 11f : s == Surface.Road || s == Surface.Deck ? 8f : s == Surface.Salt ? 2.6f : 4.6f;
            vs *= Mathf.Exp(-grip * dt); fwd = Forward; side = new Vector2(-fwd.y, fwd.x); Velocity = fwd * vf + side * vs;
            Pitch = Mathf.Lerp(Pitch, Mathf.Clamp((vf - before) / Mathf.Max(0.001f, dt) / accel, -1.5f, 1.5f), 1 - Mathf.Exp(-9 * dt)); Bank = Mathf.Lerp(Bank, Mathf.Clamp(-_spin * vf / 1400f, -1, 1), 1 - Mathf.Exp(-8 * dt)); SideSlip = vs;
        }
        internal float SideSlip;

        void TickHover(float dt, Vector2 want, float mag, float top)
        {
            // Thrust pushes the hull about; the skirt has almost no grip, so momentum carries.
            float a = Def.Accel * Mods.Accel; Vector2 target = want * top, dv = target - Velocity; float use = mag > 0 ? a * (Vector2.Dot(target, Velocity) < 0 ? 1.35f : 1) : a * 0.38f;
            Velocity += Vector2.ClampMagnitude(dv, use * dt); float face = mag > 0 ? Proj.Heading(want) : FaceHeading ?? Heading; Turn(Mathf.DeltaAngle(Heading, face), Def.TurnRate * Mods.Turn, dt);
            Lean(dv, dt);
        }
        /// <summary>Rising air under an aircraft, 0..1, written each frame by whoever knows where the thermals are. It lifts, and height turns into speed.</summary>
        public float Thermal;
        float _cruise, _aimHold;
        /// <summary>0..1 how settled an aircraft is into fast level flight. Builds while it holds a course.</summary>
        public float Cruise01 => _cruise;
        void TickAir(float dt, Vector2 want, float mag, float top)
        {
            float a = Def.Accel * Mods.Accel; if (Team == Team.Authority) { Vector2 d = want * top - Velocity; Velocity += Vector2.ClampMagnitude(d, (mag > 0 ? a : a * 0.6f) * dt); float at = !Def.HasTurret && Control.HasAim ? Proj.Heading(Control.AimPoint - Pos) : mag > 0 ? Proj.Heading(want) : FaceHeading ?? Heading; Turn(Mathf.DeltaAngle(Heading, at), Def.TurnRate * Mods.Turn, dt); Lean(d, dt); return; }
            // Ours: a machine that likes to keep going. Holding a course builds speed, height gained in rising air is spent as speed, flying sideways or backwards is slow.
            float speed = Velocity.magnitude, along = mag > 0.1f && speed > 1 ? Vector2.Dot(Velocity / speed, want / mag) : 0; _cruise = Mathf.MoveTowards(_cruise, mag > 0.7f && along > 0.8f ? 1 : 0, dt * (along > 0.3f ? 0.55f : 1.6f));
            _aimHold = Control.HasAim && (Control.Primary || Control.Secondary) ? 0.9f : _aimHold - dt; float travel = mag > 0 ? Proj.Heading(want) : Heading, face = travel;
            if (Control.HasAim) { float aim = Proj.Heading(Control.AimPoint - Pos); if (_aimHold > 0 || mag < 0.1f) face = aim; else { float off = Mathf.DeltaAngle(travel, aim); face = travel + Mathf.Clamp(off, -55, 55) * (Mathf.Abs(off) > 150 ? 0 : 0.8f); } } else if (mag <= 0) face = FaceHeading ?? Heading;
            Turn(Mathf.DeltaAngle(Heading, face), Def.TurnRate * Mods.Turn, dt); float nose = mag > 0 ? Mathf.Cos(Mathf.DeltaAngle(Heading, travel) * Mathf.Deg2Rad) : 1;
            top *= Mathf.Lerp(0.8f, 1, nose * 0.5f + 0.5f) * (1 + 0.2f * _cruise + 0.11f * Mathf.Min(3.4f, _extraHeight)); Vector2 dv = want * top - Velocity; bool coast = mag <= 0.05f; Velocity += Vector2.ClampMagnitude(dv, (coast ? a * 0.42f : along < -0.2f ? a * 1.25f : a * Mathf.Lerp(1.1f, 0.85f, _cruise)) * dt); Lean(dv, dt);
            // Turns carry the machine over onto its side even when the nose keeps up with the course.
            Bank = Mathf.Clamp(Bank + _spin / Mathf.Max(60, Def.TurnRate) * Mathf.Clamp01(speed / Mathf.Max(1, Def.Speed)) * (1 - Mathf.Exp(-6 * dt)) * 1.6f, -1.6f, 1.6f);
        }
        void Lean(Vector2 dv, float dt)
        {
            Vector2 f = Forward; float k = 1 - Mathf.Exp(-6 * dt), top = Mathf.Max(1, Def.Speed);
            Bank = Mathf.Lerp(Bank, Mathf.Clamp((f.x * (Velocity.y + dv.y * 0.5f) - f.y * (Velocity.x + dv.x * 0.5f)) / top, -1, 1), k); Pitch = Mathf.Lerp(Pitch, Mathf.Clamp(Vector2.Dot(Velocity, f) / top, -1, 1), k); SideSlip = 0;
        }
        void TickDash(float dt, Vector2 want, float mag)
        {
            if (mag > 0) _dashDir = ((Vector2)Vector3.RotateTowards(_dashDir, want / mag, 2.2f * dt, 0)).normalized;
            float k = Mathf.Clamp01(_dashLeft / _dashTime); Velocity = _dashDir * Def.Speed * Mods.Speed * Mathf.Lerp(1.15f, _dashBoost, Mathf.Sqrt(k)); Turn(Mathf.DeltaAngle(Heading, Proj.Heading(_dashDir)), 720, dt); Pitch = Mathf.Lerp(Pitch, 1, 0.2f);
        }

        static int _phases; readonly int _phase = ++_phases;   // keeps a group from bobbing in step
        void TickHeight(float dt)
        {
            float hop = 0; if (_hopLeft > 0) { _hopLeft -= dt; float t = 1 - Mathf.Clamp01(_hopLeft / _hopTime); hop = 4 * t * (1 - t) * _hopHeight; if (_hopLeft <= 0) Landed(); }
            float lift = _updraftLeft > 0 ? 3.4f : IsAir ? 2.6f * Thermal : 0; _extraHeight = Mathf.MoveTowards(_extraHeight, lift, dt * (_updraftLeft > 0 ? 9 : lift > _extraHeight ? 2.6f : IsAir && Team != Team.Authority ? 1.5f : 4.5f)); if (Thermal > 0.4f && AbilityReadyIn > 0) AbilityReadyIn = Mathf.Max(0, AbilityReadyIn - dt * 1.5f);
            float bob = IsAir ? Mathf.Sin(Time.time * 1.7f + _phase % 7) * 0.12f : 0; Height = Def.AirHeight + _extraHeight + hop + bob;
        }
        void Landed() { Fx.Play(_wade > 0.1f ? "splash" : "dust_land", Pos, 0, Def.Radius); AudioDirector.Play("land_thud", Pos, 0.6f); Fx.Shake(0.08f, Pos); }

        // ---- water ----
        void BeginSink()
        {
            Sinking = true; _sinkT = 0; Velocity = Vector2.zero; Control = default; DugIn = false; Fx.Play("splash_big", Pos, 0, Def.Radius); AudioDirector.Play("sink", Pos); if (IsPlayerControlled) GameEvents.RaiseToast(Label + " is going under", ToastKind.Bad);
        }
        void TickSink(float dt)
        {
            _sinkT += dt; Pos += _knock * dt; _knock *= Mathf.Exp(-3 * dt); Heading += 9 * dt; if (Mathf.Repeat(_sinkT, 0.35f) < dt) Fx.Play("bubbles", Pos + Random.insideUnitCircle * Def.Radius * 0.7f, 0, 0.8f);
            if (_sinkT > 2.1f) Kill(new DamageInfo { Kind = DamageKind.Water, Amount = Hp, Point = Pos });
        }

        // ---- collisions ----
        /// <summary>Push out of solid cells. Deepest overlap first so the hull slides along a wall instead of catching on cell corners.</summary>
        internal void CollideTerrain(Ground g)
        {
            if (Def.Move == MoveKind.Static) return; var m = g.Map; float edge = IsAir ? 1f : Def.Radius;
            Vector2 p = new Vector2(Mathf.Clamp(Pos.x, edge, m.W - edge), Mathf.Clamp(Pos.y, edge, m.H - edge)); if (p != Pos) { if (p.x != Pos.x) Velocity.x = 0; if (p.y != Pos.y) Velocity.y = 0; Pos = p; }
            if (IsAir) return; if (Hopping && _hopLeft > 0.12f && !g.Solid((int)Pos.x, (int)Pos.y, true)) { _safe = Pos; _safeSet = true; return; }
            bool hover = Def.Move == MoveKind.Hover; float r = Mathf.Min(Def.Radius * 0.62f, 1.6f); bool hit = false; Vector2 push = Vector2.zero;
            for (int it = 0; it < 4; it++)
            {
                int x0 = Mathf.FloorToInt(Pos.x - r), x1 = Mathf.FloorToInt(Pos.x + r), y0 = Mathf.FloorToInt(Pos.y - r), y1 = Mathf.FloorToInt(Pos.y + r); float best = 0.001f; Vector2 bn = Vector2.zero;
                for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++)
                {
                    if (!g.Solid(x, y, hover)) continue;
                    float cx = Mathf.Clamp(Pos.x, x, x + 1), cy = Mathf.Clamp(Pos.y, y, y + 1), dx = Pos.x - cx, dy = Pos.y - cy, d2 = dx * dx + dy * dy; if (d2 >= r * r) continue;
                    if (d2 > 1e-6f) { float d = Mathf.Sqrt(d2), pen = r - d; if (pen > best) { best = pen; bn = new Vector2(dx / d, dy / d); } }
                    else
                    {
                        // Centre is inside the cell: leave by the nearest open side.
                        float l = Pos.x - x, rt = 1 - l, b = Pos.y - y, t = 1 - b, min = 99; Vector2 n = Vector2.zero;
                        if (l < min && !g.Solid(x - 1, y, hover)) { min = l; n = Vector2.left; } if (rt < min && !g.Solid(x + 1, y, hover)) { min = rt; n = Vector2.right; }
                        if (b < min && !g.Solid(x, y - 1, hover)) { min = b; n = Vector2.down; } if (t < min && !g.Solid(x, y + 1, hover)) { min = t; n = Vector2.up; }
                        if (n == Vector2.zero) { n = (LastPos - Pos).sqrMagnitude > 1e-6f ? (LastPos - Pos).normalized : g.DownSlope(Pos); min = 0.3f; }
                        best = min + r; bn = n; x = x1 + 1; y = y1 + 1;
                    }
                }
                if (bn == Vector2.zero) break; Pos += bn * Mathf.Min(best, 0.6f); push += bn; hit = true;
            }
            // Never let a shove carry the centre through a wall: fall back to the last open ground instead.
            if (_safeSet && (Pos - _safe).sqrMagnitude < 36 && !g.Solid((int)_safe.x, (int)_safe.y, hover) && Walled(g, _safe, Pos, hover)) { Vector2 back = _safe - Pos; Pos = _safe; push += back.sqrMagnitude > 1e-6f ? back.normalized : Vector2.zero; hit = true; }
            else if (!g.Solid((int)Pos.x, (int)Pos.y, hover)) { _safe = Pos; _safeSet = true; }
            if (hit && push.sqrMagnitude > 1e-6f) ScrapeAlong(push.normalized);
        }
        Vector2 _safe; bool _safeSet;
        static bool Walled(Ground g, Vector2 a, Vector2 b, bool hover)
        {
            int n = 1 + (int)((b - a).magnitude / 0.4f); for (int i = 1; i <= n; i++) { var p = Vector2.Lerp(a, b, i / (float)n); if (g.Solid(Mathf.FloorToInt(p.x), Mathf.FloorToInt(p.y), hover)) return true; } return false;
        }
        void ScrapeAlong(Vector2 n)
        {
            float into = -Vector2.Dot(Velocity, n); if (into <= 0) return; Velocity += n * into; _knock -= n * Mathf.Min(0, Vector2.Dot(_knock, n));
            if (into > 4.5f && Time.time > _lastRam + 0.4f) { _lastRam = Time.time; Fx.Shake(0.05f * into / 5, Pos); Fx.Play("impact_small", Pos - n * Def.Radius * 0.8f); AudioDirector.Play("bump", Pos, Mathf.Clamp01(into / 10)); if (_dashLeft > 0) _dashLeft = Mathf.Min(_dashLeft, 0.05f); }
        }

        /// <summary>Resolve two overlapping hulls and any ramming damage between them.</summary>
        internal static void CollidePair(Unit a, Unit b)
        {
            if (a.IsAir != b.IsAir || a.Parent == b || b.Parent == a || a.Parent != null && a.Parent == b.Parent || a.Hopping || b.Hopping || a.Sinking || b.Sinking) return; bool air = a.IsAir;
            float ra = a.BodyRadius * (air ? 1.1f : 0.92f), rb = b.BodyRadius * (air ? 1.1f : 0.92f), dx = b.Pos.x - a.Pos.x, dy = b.Pos.y - a.Pos.y, sum = ra + rb, d2 = dx * dx + dy * dy; if (d2 >= sum * sum) return;
            float d = Mathf.Sqrt(d2); Vector2 n = d > 0.001f ? new Vector2(dx / d, dy / d) : Vector2.right; float pen = sum - d, closing = Vector2.Dot(a.Velocity - b.Velocity, n);
            float ma = a.Def.Move == MoveKind.Static || a.DugIn ? 1e6f : a.Mass, mb = b.Def.Move == MoveKind.Static || b.DugIn ? 1e6f : b.Mass, wa = mb / (ma + mb), wb = 1 - wa; if (ma > 1e5f && mb > 1e5f) return; float soft = air ? 0.2f : 0.8f;
            a.Pos -= n * pen * wa * soft; b.Pos += n * pen * wb * soft;
            if (closing > 0) { a.Velocity -= n * closing * wa * (a._dashLeft > 0 ? 0.15f : 0.9f); b.Velocity += n * closing * wb * 0.9f; }
            if (!air && Hostile(a.Team, b.Team) && closing > 3.2f) { Ram(a, b, n, closing); Ram(b, a, -n, closing); }
        }
        static void Ram(Unit by, Unit victim, Vector2 dir, float speed)
        {
            if (Vector2.Dot(by.Velocity, dir) < 1.5f || Time.time < victim._lastRam + 0.45f) return; float ratio = by.Mass / victim.Mass; bool plough = by.Has(Perk.RamPlough);
            if (ratio < 1.15f && by._dashLeft <= 0) return; victim._lastRam = Time.time;
            float dmg = (speed - 2) * 5.5f * Mathf.Clamp(ratio, 0.7f, 3) * (by._dashLeft > 0 ? 1.7f : 1) * (plough ? 2 : 1); Vector2 at = by.Pos + dir * by.Def.Radius;
            victim.TakeDamage(new DamageInfo { Amount = dmg, Kind = DamageKind.Ram, Source = by, Point = at, Direction = dir }); victim.Push(dir * speed * Mathf.Min(by.Mass, 4) * 1.4f); if (!plough && by._dashLeft <= 0) by.TakeDamage(new DamageInfo { Amount = dmg * 0.12f, Kind = DamageKind.Ram, Source = victim, Point = at, Direction = -dir });
            Fx.Play("impact_large", at, Proj.Heading(dir), 1); Fx.Shake(0.2f, at); AudioDirector.Play("ram", at);
        }
    }
}
