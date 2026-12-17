using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Everything a round needs to know at the moment it leaves the gun.</summary>
    public struct Shot
    {
        public WeaponDef W; public Unit Owner, Lock; public Team Team; public Vector2 From, Aim, Dir; public float FromZ, AimZ, Power, Range, Life; public bool Heavy; public Perk Perks; public Prop Mark;
    }

    /// <summary>Pooled rounds in flight: bullets, shells, rockets, missiles, mortar bombs, mines, welding arcs and their warning marks.</summary>
    public class Shots
    {
        /// <summary>A round stopped this close to the thing a mission wants shot still counts: a hull that leans on a barrier must not save it.</summary>
        public const float Beside = 1.6f;
        class Round
        {
            public GameObject Go; public Transform T, GlowT, ShadowT; public SpriteRenderer Body, Glow, Shadow; public WeaponDef W; public ProjectileKind Kind; public Unit Owner, Lock, Skip; public Team Team;
            public Vector2 P, V, From, To; public float Z, Z0, Z1, AbsA, AbsB, AimDist, Travel, Max, Time, Life, Power, Trail, Hit, Friendly, Delay, Wobble, LifeMul; public int Pierce; public bool Heavy, Arc, Shown, Whistled; public Perk Perks; public Marker Mark; public Prop At;
        }
        class Mine { public GameObject Go; public SpriteRenderer Body, Lamp; public Vector2 P; public Team Team; public Unit Owner; public float Age, Power; public WeaponDef W; public bool Dead; public float Fuse = -1; }
        internal class Marker { public GameObject Go; public SpriteRenderer Ring, Fill, Inner; public float Radius, Time, Life; public Team Team; public Vector2 P; public bool Live, Quiet, Outline; }
        class Bolt { public LineRenderer L; public float Life; }

        readonly Transform _root; readonly List<Round> _live = new List<Round>(128); readonly Stack<Round> _free = new Stack<Round>(); readonly List<Mine> _mines = new List<Mine>(); readonly List<Marker> _marks = new List<Marker>(); readonly Stack<Marker> _freeMarks = new Stack<Marker>();
        readonly List<Bolt> _bolts = new List<Bolt>(); readonly Vector3[] _pts = new Vector3[9]; readonly List<Unit> _hit = new List<Unit>(8);
        static readonly Color Warm = new Color(1f, 0.66f, 0.3f), Cold = new Color(0.5f, 0.66f, 1f);
        public int LiveCount => _live.Count;
        public Shots(Transform root) { _root = new GameObject("Shots").transform; _root.SetParent(root, false); }

        // ------------------------------------------------------------------ launching
        Round Take(in Shot s, ProjectileKind kind)
        {
            Round r; if (_free.Count > 0) r = _free.Pop();
            else
            {
                r = new Round(); r.Body = Proc.Renderer("round", _root, null, Proc.Unlit, Layers.Fx, 2); r.Go = r.Body.gameObject; r.T = r.Go.transform; r.Glow = Proc.Renderer("glow", r.T, Proc.Glow, Proc.Additive, Layers.Fx, 1); r.GlowT = r.Glow.transform;
                r.Shadow = Proc.Renderer("shadow", _root, Proc.Glow, Proc.Unlit, Layers.Shadow); r.ShadowT = r.Shadow.transform;
            }
            r.W = s.W; r.Kind = kind; r.Owner = s.Owner; r.Lock = s.Lock; r.Skip = null; r.Team = s.Team; r.P = r.From = s.From; r.Z = r.Z0 = s.FromZ; r.Z1 = s.AimZ; r.Power = s.Power; r.Heavy = s.Heavy; r.Perks = s.Perks; r.Travel = r.Time = r.Trail = r.Delay = r.Friendly = 0; r.Max = s.Range; r.LifeMul = s.Life <= 0 ? 1 : s.Life;
            r.Pierce = (s.Perks & Perk.PiercingRounds) != 0 && kind == ProjectileKind.Bullet ? 1 : 0; r.At = s.Mark; r.Arc = false; r.Shown = true; r.Whistled = false; r.Mark = null; r.Wobble = Random.value * 6.28f; r.Go.SetActive(true); _live.Add(r); return r;
        }

        /// <summary>Direct-fire and homing rounds.</summary>
        public void Fire(in Shot s)
        {
            var w = s.W; var r = Take(s, w.Projectile); bool foe = s.Team == Team.Authority; Color c = foe ? Cold : Warm; float speed = w.Speed * (w.Projectile == ProjectileKind.Bullet ? Random.Range(0.96f, 1.05f) : 1);
            r.V = s.Dir.normalized * speed; r.AimDist = Mathf.Max(1.5f, Vector2.Distance(s.Aim, s.From)); if (World.I != null) { r.AbsA = World.I.Map.HeightAt(s.From) + s.FromZ; r.AbsB = World.I.Map.HeightAt(s.Aim) + s.AimZ; } else { r.AbsA = s.FromZ; r.AbsB = s.AimZ; }
            // Parked against a plate, a long barrel reaches over it: the round starts from the hull, where the plate still is in the way.
            if (r.At != null && s.Owner != null) { Vector2 hull = s.Owner.Pos, d = s.From - hull; for (float k = 0.2f; k <= 1; k += 0.1f) if (r.At.DistanceTo(hull + d * k) < 0.05f) { r.P = hull + d * Mathf.Max(0, k - 0.1f); break; } }
            switch (w.Projectile)
            {
                // Shells and rockets burst just past the point aimed at, so splash can be placed; bullets carry to full range.
                case ProjectileKind.Shell: r.Max = Mathf.Min(s.Range + 1, r.AimDist + 1.1f); Look(r, Proc.Tracer(foe), Proc.Hot, Color.white, s.Heavy ? 2.6f : 2f, s.Heavy ? 4.2f : 3.1f, c, s.Heavy ? 2.4f : 1.7f); break;
                case ProjectileKind.Rocket: r.Max = Mathf.Min(s.Range + 1, r.AimDist + 1.4f); Look(r, RoundSprites.Rocket(foe), Proc.Unlit, Color.white, 0.8f, 0.8f, c, 0.95f); r.GlowT.localPosition = new Vector3(-0.42f, 0, 0); break;
                case ProjectileKind.Missile: r.Max = 70; r.Life = 5.2f; Look(r, RoundSprites.Missile(foe), Proc.Unlit, Color.white, 1.15f, 1.15f, c, 1.3f); r.GlowT.localPosition = new Vector3(-0.5f, 0, 0); if (r.Lock != null) r.Lock.MissilesInbound++; r.V = s.Dir.normalized * speed * 0.5f; break;
                case ProjectileKind.Flak: r.Max = Mathf.Clamp(r.AimDist + 0.3f, 2, s.Range); Look(r, Proc.Tracer(foe), Proc.Hot, Color.white, 1.2f, 2.4f, c, 1.1f); break;
                default: r.Max = s.Range * Random.Range(0.97f, 1.04f); Look(r, Proc.Tracer(foe), Proc.Hot, Color.white, 1.9f, foe ? 1.9f : 1.7f, c, 0.8f); break;
            }
            r.Shadow.enabled = w.Projectile == ProjectileKind.Missile; Draw(r);
        }
        static void Look(Round r, Sprite s, Material m, Color c, float len, float wid, Color glow, float glowSize)
        {
            r.Body.sprite = s; r.Body.sharedMaterial = m; r.Body.color = c; r.T.localScale = new Vector3(len, wid, 1); r.Glow.enabled = glowSize > 0; r.Glow.color = new Color(glow.r, glow.g, glow.b, 0.55f); r.GlowT.localScale = new Vector3(glowSize / len, glowSize / wid, 1); r.GlowT.localPosition = m == Proc.Hot ? new Vector3(0.36f, 0, 0) : Vector3.zero; r.Body.sortingLayerName = Layers.Fx;
        }

        /// <summary>Mortar-style arc onto s.Aim, with a landing mark.</summary>
        public void Lob(in Shot s)
        {
            var r = Take(s, s.W.Projectile); r.Arc = true; r.To = s.Aim; float d = Vector2.Distance(s.From, s.Aim); r.Life = Mathf.Clamp(d / s.W.Speed, 0.65f, 2.6f); r.Z1 = Mathf.Clamp(d * 0.42f, 3, 11); Look(r, RoundSprites.Shell, Proc.Unlit, Color.white, 0.75f, 0.75f, s.Team == Team.Authority ? Cold : Warm, 0.8f); r.Shadow.enabled = true;
            if (s.W.Projectile == ProjectileKind.Mortar) r.Mark = Mark(s.Aim, s.W.SplashRadius, r.Life, s.Team); Draw(r);
        }
        /// <summary>Bombs fall from the aircraft and keep its forward speed.</summary>
        public void Drop(in Shot s)
        {
            var r = Take(s, ProjectileKind.Bomb); r.Arc = true; float fall = Mathf.Sqrt(Mathf.Max(0.5f, s.FromZ) / 5.5f); r.Life = fall; r.To = s.From + s.Dir * fall * 0.85f; r.Z1 = 0; Look(r, RoundSprites.Bomb, Proc.Unlit, Color.white, 0.8f, 0.8f, Warm, 0); r.Shadow.enabled = true; r.Mark = null; Draw(r);
        }
        /// <summary>A shell from far away: warning ring first, then it comes down on the mark.</summary>
        public void Incoming(Vector2 at, WeaponDef w, Team team, float delay, float friendly)
        {
            var s = new Shot { W = w, Team = team, From = at + new Vector2(-7, 3), Aim = at, FromZ = 34, Power = 1, Range = 999 }; var r = Take(s, ProjectileKind.Mortar); r.Arc = true; r.To = at; r.Life = delay + 0.5f; r.Delay = delay; r.Z1 = 0; r.Friendly = friendly;
            Look(r, RoundSprites.Shell, Proc.Unlit, Color.white, 1.5f, 1.5f, Warm, 2.4f); r.Mark = Mark(at, w.SplashRadius, r.Life, team, team != Team.Authority); r.Shown = false; r.Go.SetActive(false); r.Shadow.enabled = false;
        }

        // ------------------------------------------------------------------ stepping
        public void Tick(float dt, Ground g)
        {
            for (int i = _live.Count - 1; i >= 0; i--) { if (i >= _live.Count) continue; var r = _live[i]; bool done = r.Arc ? StepArc(r, dt) : StepDirect(r, dt, g); if (done) { Release(r); int at = i < _live.Count && _live[i] == r ? i : _live.IndexOf(r); if (at >= 0) { _live[at] = _live[_live.Count - 1]; _live.RemoveAt(_live.Count - 1); } } else Draw(r); }
            TickMines(dt); TickMarks(dt);
            for (int i = 0; i < _bolts.Count; i++) { var b = _bolts[i]; if (b.Life <= 0) continue; b.Life -= dt; if (b.Life <= 0) b.L.enabled = false; else { float k = b.Life / 0.1f; b.L.widthMultiplier = 0.2f * k; } }
        }
        void Release(Round r) { if (r.Kind == ProjectileKind.Missile && r.Lock != null) r.Lock.MissilesInbound = Mathf.Max(0, r.Lock.MissilesInbound - 1); r.Owner = r.Lock = r.Skip = null; r.At = null; r.Go.SetActive(false); r.Shadow.enabled = false; r.Mark = null; _free.Push(r); }

        bool StepDirect(Round r, float dt, Ground g)
        {
            r.Time += dt; if (r.W.TurnRate > 0) Steer(r, dt); Vector2 a = r.P, step = r.V * dt; float len = step.magnitude; bool end = false;
            if (r.Travel + len >= r.Max) { len = Mathf.Max(0.001f, r.Max - r.Travel); step = step.normalized * len; end = true; }
            // Sweep against hulls: nearest hit along this frame's segment wins.
            Vector2 dir = step / Mathf.Max(1e-5f, len); var all = Unit.All; Unit best = null; float bt = float.MaxValue; bool flak = r.Kind == ProjectileKind.Flak; float extra = r.Team == Team.Halyard ? 0.16f : 0.04f; if (r.Kind == ProjectileKind.Missile) extra += 0.15f;
            for (int i = 0; i < all.Count; i++)
            {
                var u = all[i]; if (!Unit.Hostile(r.Team, u.Team) || u == r.Skip || !u.IsTargetable && !u.Shielded || (u.IsAir ? !r.W.HitsAir : !r.W.HitsGround)) continue;
                float hr = u.BodyRadius * 0.86f + extra + (flak && u.IsAir ? r.W.SplashRadius * 0.5f : 0); Vector2 to = u.Pos - a; float t = Vector2.Dot(to, dir); if (t < -hr || t > len + hr) continue; float tc = Mathf.Clamp(t, 0, len), d2 = (a + dir * tc - u.Pos).sqrMagnitude; if (d2 > hr * hr) continue;
                float entry = Mathf.Max(0, t - Mathf.Sqrt(Mathf.Max(0, hr * hr - (to - dir * t).sqrMagnitude))); if (entry <= len && entry < bt) { bt = entry; best = u; }
            }
            // Terrain and props, sampled every half unit. A short arming distance lets guns fire over the rock they hide behind.
            if (g != null && r.Kind != ProjectileKind.Missile || g != null && r.Travel > 3)
            {
                bool aimed = r.At != null && !r.At.Destroyed; int n = Mathf.Max(1, Mathf.CeilToInt(len / (aimed ? 0.3f : 0.45f))); for (int i = 1; i <= n; i++)
                {
                    float at = len * i / n; if (at > bt) break; float trav = r.Travel + at; Vector2 p = a + dir * at; if (aimed && r.At.DistanceTo(p) < 0.1f) { r.P = p; r.Travel = trav; HitMark(r, p, dir); return true; } if (trav < 1.4f) continue; float abs = Abs(r, trav);
                    if (g.Stops(p, abs)) { if (best != null && bt <= at) break; if (aimed && r.At.Owed && World.I.Map.HeightAt(p) <= abs + 0.12f) continue; if (aimed && r.At.Beckoning && r.At.DistanceTo(p) < Beside) { r.P = r.At.Nearest(p); HitMark(r, r.P, dir); return true; } r.P = p; HitWall(r, p, dir); return true; }
                }
            }
            if (best != null) { r.P = a + dir * bt; r.Travel += bt; return HitUnit(r, best, dir); }
            for (int i = 0; i < _mines.Count; i++) { var m = _mines[i]; if (m.Dead || !Unit.Hostile(r.Team, m.Team) || m.Age < 0.8f || r.Kind == ProjectileKind.Missile) continue; float t = Mathf.Clamp(Vector2.Dot(m.P - a, dir), 0, len); if ((a + dir * t - m.P).sqrMagnitude < 0.36f && r.Z < 1.1f) { r.P = m.P; m.Fuse = 0; HitWall(r, m.P, dir); return true; } }
            r.P = a + step; r.Travel += len; r.Z = World.I != null ? Mathf.Max(0.15f, Abs(r, r.Travel) - World.I.Map.HeightAt(r.P)) : Mathf.Lerp(r.Z0, r.Z1, Mathf.Clamp01(r.Travel / r.AimDist));
            if (!string.IsNullOrEmpty(r.W.TrailFx)) { r.Trail += len; float gap = r.Kind == ProjectileKind.Shell ? 0.9f : 0.5f; if (r.Trail > gap) { r.Trail = 0; Fx.Play(r.W.TrailFx, r.P, Proj.Heading(dir), r.Heavy ? 1.4f : 1, r.Z); } }
            if (end || r.Kind == ProjectileKind.Missile && r.Time > r.Life) { Expire(r, dir); return true; }
            return false;
        }
        static float Abs(Round r, float travel) => r.Kind == ProjectileKind.Missile ? Mathf.Lerp(r.AbsA, r.AbsB, travel / r.AimDist) + Mathf.Sin(Mathf.Clamp01(travel / Mathf.Max(3, r.AimDist)) * Mathf.PI) * 1.4f : Mathf.Lerp(r.AbsA, r.AbsB, travel / r.AimDist);

        void Steer(Round r, float dt)
        {
            float speed = r.W.Speed; bool missile = r.Kind == ProjectileKind.Missile; if (missile) speed *= Mathf.Lerp(0.5f, 1, r.Time * 2); float h = Proj.Heading(r.V), turn = r.W.TurnRate * Mathf.Clamp01(r.Time * 3); var t = r.Lock;
            if (t != null && (!t.Alive || !t.IsTargetable)) { if (missile) t.MissilesInbound = Mathf.Max(0, t.MissilesInbound - 1); r.Lock = t = null; }
            if (t != null)
            {
                Vector2 to = t.Pos + t.Velocity * Mathf.Min(0.35f, Vector2.Distance(t.Pos, r.P) / r.W.Speed * 0.5f) - r.P; float diff = Mathf.DeltaAngle(h, Proj.Heading(to)); h += Mathf.Clamp(diff, -turn * dt, turn * dt);
                // Once it has flown past it does not come back: a sharp turn at the last moment is a real defence.
                if (missile && Mathf.Abs(diff) > 100 && to.sqrMagnitude < 16) { t.MissilesInbound = Mathf.Max(0, t.MissilesInbound - 1); r.Lock = null; r.Life = Mathf.Min(r.Life, r.Time + 0.7f); }
            }
            else if (missile) { h += Mathf.Sin(r.Time * 9 + r.Wobble) * 70 * dt; r.Life = Mathf.Min(r.Life, r.Time + 1.4f); }
            r.V = Proj.Dir(h) * speed;
        }

        bool StepArc(Round r, float dt)
        {
            r.Time += dt;
            if (r.Delay > 0)
            {
                float left = r.Life - r.Time; if (!r.Whistled && left < 0.95f) { r.Whistled = true; AudioDirector.Play("shell_incoming", r.To, 0.8f); }
                if (left > 0.5f) return false; if (!r.Shown) { r.Shown = true; r.Go.SetActive(true); r.Shadow.enabled = true; } float f = 1 - Mathf.Clamp01(left / 0.5f); r.P = Vector2.Lerp(r.From, r.To, f); r.Z = Mathf.Lerp(34, 0, f);
            }
            else
            {
                float t = Mathf.Clamp01(r.Time / r.Life); Vector2 last = r.P; r.P = Vector2.Lerp(r.From, r.To, t); r.Z = r.Kind == ProjectileKind.Bomb ? Mathf.Lerp(r.Z0, 0, t * t) : Mathf.Lerp(r.Z0, 0, t) + 4 * t * (1 - t) * r.Z1; r.V = (r.P - last) / Mathf.Max(1e-4f, dt);
                if (!string.IsNullOrEmpty(r.W.TrailFx)) { r.Trail += dt; if (r.Trail > 0.05f) { r.Trail = 0; Fx.Play(r.W.TrailFx, r.P, 0, 0.8f, r.Z); } }
            }
            if (r.Time < r.Life) return false; r.P = r.To; r.Z = 0; Land(r); return true;
        }
        void Land(Round r)
        {
            if (r.Kind == ProjectileKind.Smoke) { Battle.I.Fields.AddSmoke(r.P, r.W.SplashRadius, 9 * r.LifeMul, r.Team, (r.Perks & Perk.SpotterSmoke) != 0); AudioDirector.Play("smoke_pop", r.P); return; }
            Blast(r, null, Vector2.zero);
            if ((r.Perks & Perk.ClusterShell) != 0 && r.W.Projectile == ProjectileKind.Mortar) { float a = Random.value * 360; for (int i = 0; i < 5; i++) Bomblet(r, r.P + Proj.Dir(a + i * 72 + Random.Range(-18f, 18f)) * Random.Range(2.4f, 4.2f)); }
            if ((r.Perks & Perk.BurningOil) != 0 && r.Kind == ProjectileKind.Bomb) Battle.I.Fields.AddFire(r.P, 2.1f, 5.5f, r.Team, 16, r.Owner);
        }
        WeaponDef _bomblet;
        void Bomblet(Round from, Vector2 at)
        {
            if (_bomblet == null) { _bomblet = WeaponCatalog.Copy("siege_mortar"); _bomblet.DamageAmount = 34; _bomblet.SplashRadius = 1.8f; _bomblet.ImpactFx = "explosion_small"; _bomblet.TrailFx = null; _bomblet.Shake = 0.08f; }
            var r = Take(new Shot { W = _bomblet, Owner = from.Owner, Team = from.Team, From = from.P, FromZ = 0.4f, Power = from.Power, Range = 99 }, ProjectileKind.Mortar); r.Arc = true; r.To = at; r.Life = Random.Range(0.38f, 0.62f); r.Z1 = 1.9f; Look(r, RoundSprites.Shell, Proc.Unlit, Color.white, 0.4f, 0.4f, Warm, 0.5f); r.Shadow.enabled = true;
        }

        // ------------------------------------------------------------------ impacts
        bool HitUnit(Round r, Unit u, Vector2 dir)
        {
            if (r.W.SplashRadius > 0) { Blast(r, u, dir); if (r.Heavy) { u.Stun(0.9f); u.Push(dir * 9); } }
            else
            {
                u.TakeDamage(new DamageInfo { Amount = r.W.DamageAmount * r.Power, Kind = r.W.Damage, Source = r.Owner, Point = r.P, Direction = dir }); Fx.Play(r.W.ImpactFx, r.P, Proj.Heading(-dir), 1, r.Z);
                if (Random.value < 0.5f) AudioDirector.Play("hit_metal", r.P, 0.5f); if (r.Pierce > 0) { r.Pierce--; r.Skip = u; r.Power *= 0.7f; return false; }
            }
            return true;
        }
        void HitWall(Round r, Vector2 p, Vector2 dir)
        {
            if (r.W.SplashRadius > 0) { Blast(r, null, dir); return; }
            Fx.Play("impact_dirt", p, Proj.Heading(-dir), 1, r.Z); PropDamage.Hit(p, new DamageInfo { Amount = r.W.DamageAmount * r.Power, Kind = r.W.Damage, Source = r.Owner, Point = p, Direction = dir });
        }
        /// <summary>It reached what it was aimed at, so that and not a neighbour takes the round.</summary>
        void HitMark(Round r, Vector2 p, Vector2 dir)
        {
            if (r.W.SplashRadius > 0) { Blast(r, null, dir); return; } Fx.Play(r.W.ImpactFx, p, Proj.Heading(-dir), 1, Mathf.Min(r.Z, 0.5f)); if (Random.value < 0.4f) AudioDirector.Play("hit_metal", p, 0.4f); r.At.TakeDamage(new DamageInfo { Amount = r.W.DamageAmount * r.Power, Kind = r.W.Damage, Source = r.Owner, Point = p, Direction = dir });
        }
        void Expire(Round r, Vector2 dir) { if (r.W.SplashRadius > 0) Blast(r, null, dir); else if (Random.value < 0.6f) Fx.Play("impact_dirt", r.P, Proj.Heading(-dir), 0.7f); }
        void Blast(Round r, Unit direct, Vector2 dir)
        {
            var w = r.W; float radius = w.SplashRadius * (r.Heavy ? 1.6f : 1); bool wet = direct == null && r.Z < 1 && World.I != null && World.I.Map.DepthAt(r.P) > 0.15f;
            Fx.Play(w.ImpactFx, r.P, Random.value * 360, r.Heavy ? 1.5f : 1, r.Z); if (wet) Fx.Play(radius > 2 ? "splash_big" : "splash", r.P, 0, radius); else if (r.Z < 1 && radius > 1.2f) Fx.Decal(radius > 2.4f ? "crater" : "scorch", r.P, Random.value * 360, radius * 0.8f, 45);
            if (w.Projectile != ProjectileKind.Bullet && w.Projectile != ProjectileKind.Flak) { Fx.Shake(Mathf.Clamp(radius * 0.09f + w.DamageAmount * 0.0011f, 0.04f, 0.6f), r.P); Perception.Noise(r.P, 16 + radius * 3, r.Owner); }
            AudioDirector.Play(w.Projectile == ProjectileKind.Bullet ? "hit_metal" : w.Projectile == ProjectileKind.Flak ? "flak_pop" : radius > 2.8f ? "explosion_large" : radius > 2f ? "explosion_medium" : "explosion_small", r.P, w.Projectile == ProjectileKind.Bullet ? 0.4f : 1);
            float dmg = w.DamageAmount * r.Power; Battle.Explode(r.P, radius, dmg, w.Damage, r.Team, r.Owner, direct, w.SplashFalloff, w.HitsAir && (r.Z > 0.9f || w.Projectile == ProjectileKind.Flak), w.HitsGround, r.Friendly, dir); SetOffMines(r.P, radius);
        }

        // ------------------------------------------------------------------ arc welder
        public void Arc(in Shot s, Vector2 aim)
        {
            Vector2 at = s.From; float heading = Proj.Heading(aim - at), range = s.Range; Unit first = null; float bs = float.MaxValue; var all = Unit.All;
            for (int i = 0; i < all.Count; i++)
            {
                var u = all[i]; if (!Unit.Hostile(s.Team, u.Team) || !u.IsTargetable) continue; float d = Vector2.Distance(u.Pos, at) - u.BodyRadius; if (d > range) continue; float off = Mathf.Abs(Mathf.DeltaAngle(heading, Proj.Heading(u.Pos - at))); if (off > 38 && d > 1.5f) continue;
                float score = d + off * 0.08f; if (score < bs) { bs = score; first = u; }
            }
            if (Spark(s, aim, first != null) || Scenery(s, aim, first != null)) return;
            if (first == null) { Vector2 end = at + Proj.Dir(heading + Random.Range(-14f, 14f)) * Mathf.Min(range * 0.55f, 4); BoltLine(at, s.FromZ, end, 0.1f, 0.5f); return; }
            _hit.Clear(); Unit cur = first; Vector2 from = at; float fz = s.FromZ, power = 1; bool open = (s.Perks & Perk.OpenCircuit) != 0;
            for (int n = 0; n <= s.W.ChainTargets && cur != null; n++)
            {
                _hit.Add(cur); BoltLine(from, fz, cur.Pos, cur.Height + 0.6f, 1); Vector2 dir = (cur.Pos - from).normalized; var pos = cur.Pos; float z = cur.Height + 0.6f; Fx.Play(s.W.ImpactFx, pos + Random.insideUnitCircle * cur.Def.Radius * 0.5f, 0, 1, z); if (open) cur.Slow(0.55f, 0.8f); cur.LitUntil = Time.time + 1;
                cur.TakeDamage(new DamageInfo { Amount = s.W.DamageAmount * s.Power * power, Kind = DamageKind.Arc, Source = s.Owner, Point = pos, Direction = dir }); power *= 0.7f; from = pos; fz = z; Unit next = null; float bd = 5.2f;
                for (int i = 0; i < all.Count; i++) { var u = all[i]; if (!Unit.Hostile(s.Team, u.Team) || !u.IsTargetable || _hit.Contains(u)) continue; float d = Vector2.Distance(u.Pos, pos) - u.BodyRadius; if (d < bd) { bd = d; next = u; } }
                cur = next;
            }
        }
        /// <summary>
        /// What can be broken can be shorted out. Only for the rig being driven, and only where it points: a squadmate has no business welding somebody's house.
        /// With a machine in reach the cursor has to be right on the thing; otherwise the arc takes the first thing along its line.
        /// </summary>
        bool Scenery(in Shot s, Vector2 aim, bool busy)
        {
            if (World.I == null || s.Owner == null || !s.Owner.IsPlayerControlled) return false; Vector2 d = aim - s.From; float far = d.magnitude; d = far < 0.1f ? Proj.Dir(s.Owner.GunHeading) : d / far; var p = far < s.Range + 2 ? World.I.PropAt(aim, busy ? 0.3f : 1.2f) : null; if (!Breaks(p, s)) p = null;
            if (p == null) { if (busy) return false; for (float t = 0.6f; t < s.Range && p == null; t += 0.6f) { p = World.I.PropAt(s.From + d * t, 0.3f); if (!Breaks(p, s)) p = null; } if (p == null) return false; }
            Vector2 dir = (p.Position - s.From).normalized, at = s.From + dir * Mathf.Max(0.5f, p.DistanceTo(s.From) + 0.4f); float z = Mathf.Min(1.4f, p.Height * 0.6f);
            BoltLine(s.From, s.FromZ, at, z, 1); Fx.Play(s.W.ImpactFx, at + Random.insideUnitCircle * 0.4f, 0, 1.1f, z); p.TakeDamage(new DamageInfo { Amount = s.W.DamageAmount * s.Power * 4, Kind = DamageKind.Arc, Source = s.Owner, Point = at, Direction = dir }); return true;
        }
        /// <summary>An arc finds a mine as well as a machine, or a Lamprey on its own could never clear a minefield. Aimed like Scenery: right on it while something is fighting back, near its line otherwise.</summary>
        bool Spark(in Shot s, Vector2 aim, bool busy)
        {
            if (s.Owner == null || !s.Owner.IsPlayerControlled) return false; Mine best = null; float bs = busy ? 0.9f : 12, heading = Proj.Heading(aim - s.From);
            foreach (var m in _mines) { if (m.Dead || m.Fuse >= 0 || m.Age < 0.8f || !Unit.Hostile(s.Team, m.Team) || (m.P - s.From).sqrMagnitude > s.Range * s.Range) continue; float off = busy ? (m.P - aim).magnitude : Mathf.Abs(Mathf.DeltaAngle(heading, Proj.Heading(m.P - s.From))); if (off < bs) { bs = off; best = m; } }
            if (best == null) return false; BoltLine(s.From, s.FromZ, best.P, 0.15f, 1); Fx.Play(s.W.ImpactFx, best.P, 0, 1, 0.2f); best.Fuse = 0; return true;
        }
        static bool Breaks(Prop p, in Shot s) => p != null && !p.Destroyed && p.Hp > 0 && p.DistanceTo(s.From) <= s.Range;
        /// <summary>Crackling line between two lifted points. Also used by scripted machinery.</summary>
        public void BoltLine(Vector2 a, float za, Vector2 b, float zb, float strength)
        {
            Bolt bolt = null; for (int i = 0; i < _bolts.Count; i++) if (_bolts[i].Life <= 0) { bolt = _bolts[i]; break; }
            if (bolt == null)
            {
                if (_bolts.Count > 23) return; var l = new GameObject("bolt").AddComponent<LineRenderer>(); l.transform.SetParent(_root, false); l.sharedMaterial = Proc.Additive; l.sortingLayerName = Layers.Fx; l.sortingOrder = 3; l.positionCount = _pts.Length; l.numCapVertices = 2; l.numCornerVertices = 2; l.textureMode = LineTextureMode.Stretch; bolt = new Bolt { L = l }; _bolts.Add(bolt);
            }
            Vector3 p = Proj.Lift(a, za), q = Proj.Lift(b, zb), n = new Vector3(-(q - p).y, (q - p).x, 0).normalized; float len = (q - p).magnitude; for (int i = 0; i < _pts.Length; i++) { float t = i / (float)(_pts.Length - 1); _pts[i] = Vector3.Lerp(p, q, t) + n * (i == 0 || i == _pts.Length - 1 ? 0 : Random.Range(-1f, 1f) * Mathf.Min(0.45f, len * 0.09f)); }
            bolt.L.SetPositions(_pts); bolt.L.startColor = new Color(0.62f, 0.95f, 1, strength); bolt.L.endColor = new Color(0.45f, 0.8f, 1, strength); bolt.L.widthMultiplier = 0.2f; bolt.L.enabled = true; bolt.Life = 0.1f;
        }

        // ------------------------------------------------------------------ mines
        internal void LayMine(in Shot s)
        {
            if (s.W.MaxAlive > 0) { int n = 0; Mine oldest = null; foreach (var m in _mines) if (!m.Dead && m.Owner == s.Owner) { n++; if (oldest == null || m.Age > oldest.Age) oldest = m; } if (n >= s.W.MaxAlive && oldest != null) { Object.Destroy(oldest.Go); _mines.Remove(oldest); } }
            PlaceMine(s.From, s.Team, s.Owner, s.W, s.Power); AudioDirector.Play(s.W.FireSfx, s.From);
        }
        internal void PlaceMine(Vector2 at, Team team, Unit owner, WeaponDef w, float power)
        {
            var b = Proc.Renderer("mine", _root, RoundSprites.Mine(team == Team.Authority), Proc.Lit, Layers.World, Layers.SortY(at.y, -3)); b.transform.position = at; var l = Proc.Renderer("lamp", b.transform, Proc.Glow, Proc.Additive, Layers.World, Layers.SortY(at.y, -2)); l.transform.localScale = Vector3.one * 0.7f; l.transform.localPosition = new Vector3(0, 0.12f, 0);
            l.color = team == Team.Authority ? new Color(1, 0.3f, 0.16f) : new Color(0.3f, 1, 0.85f); _mines.Add(new Mine { Go = b.gameObject, Body = b, Lamp = l, P = at, Team = team, Owner = owner, W = w, Power = power });
        }
        void TickMines(float dt)
        {
            var all = Unit.All;
            for (int i = _mines.Count - 1; i >= 0; i--)
            {
                var m = _mines[i]; m.Age += dt; bool armed = m.Age > 0.8f; float blink = Mathf.Repeat(m.Age * (m.Fuse >= 0 ? 12 : 1.1f), 1) < 0.22f ? 1 : 0.12f; var c = m.Lamp.color; c.a = armed ? blink : 0.5f; m.Lamp.color = c;
                if (armed && m.Fuse < 0) for (int j = 0; j < all.Count; j++) { var u = all[j]; if (!Unit.Hostile(m.Team, u.Team) || u.IsAir || !u.IsTargetable || u.Dashing && u.Hopping) continue; float r = u.Def.Radius * 0.8f + 0.75f; if ((u.Pos - m.P).sqrMagnitude < r * r) { m.Fuse = 0.16f; AudioDirector.Play("mine_click", m.P); break; } }
                if (m.Fuse >= 0) { m.Fuse -= dt; if (m.Fuse < 0) Boom(m); }
                if (m.Dead) { Object.Destroy(m.Go); _mines.Remove(m); }
            }
        }
        void Boom(Mine m)
        {
            if (m.Dead) return; m.Dead = true; float dmg = m.W.DamageAmount * m.Power * (m.Team == Team.Authority ? 0.55f * Balance.EnemyDamage : 1); Fx.Play(m.W.ImpactFx, m.P, 0, 1); Fx.Decal("crater", m.P, Random.value * 360, m.W.SplashRadius * 0.7f, 45); Fx.Shake(0.25f, m.P); AudioDirector.Play("explosion_medium", m.P);
            Battle.Explode(m.P, m.W.SplashRadius, dmg, DamageKind.Explosive, m.Team, m.Owner, null, 0.5f, false); SetOffMines(m.P, m.W.SplashRadius);
        }
        void SetOffMines(Vector2 at, float radius) { foreach (var m in _mines) if (!m.Dead && m.Fuse < 0 && (m.P - at).sqrMagnitude < radius * radius) m.Fuse = Random.Range(0.1f, 0.25f); }
        /// <summary>Take one away without a bang, for Dev.Probe.</summary>
        public void ClearMine(Vector2 at) { foreach (var m in _mines) if ((m.P - at).sqrMagnitude < 0.01f) m.Dead = true; }
        /// <summary>For sticks and thumbs: the mine a player means who points this way, within `cone` degrees.</summary>
        public bool MineAlong(Vector2 from, float heading, float cone, float reach, Team team, out Vector2 at)
        {
            at = default; float best = 1e9f; foreach (var m in _mines) { if (m.Dead || !Unit.Hostile(m.Team, team)) continue; Vector2 d = m.P - from; float far = d.magnitude, off = Mathf.Abs(Mathf.DeltaAngle(heading, Proj.Heading(d))); if (far > reach || off > cone || off + far * 0.7f >= best || !Perception.LineClear(from, m.P)) continue; best = off + far * 0.7f; at = m.P; } return best < 1e9f;
        }
        /// <summary>Nearest live mine hostile to a team, for AI and autopilot avoidance.</summary>
        public bool NearestMine(Vector2 p, Team team, float range, out Vector2 at) { at = default; float b = range * range; bool any = false; foreach (var m in _mines) if (!m.Dead && Unit.Hostile(m.Team, team)) { float d = (m.P - p).sqrMagnitude; if (d < b) { b = d; at = m.P; any = true; } } return any; }

        /// <summary>Steering away from hostile mines near the way ahead: round the side that is already closer to the wanted direction. Zero when the way is clear.</summary>
        public Vector2 MinePush(Unit u, Vector2 want)
        {
            Vector2 sum = Vector2.zero, w = want.sqrMagnitude > 0.01f ? want.normalized : Vector2.zero, ahead = u.Pos + u.Velocity * 0.22f; float keep = u.Def.Radius * 0.8f + 0.75f;
            for (int i = 0; i < _mines.Count; i++)
            {
                var m = _mines[i]; if (m.Dead || !Unit.Hostile(m.Team, u.Team)) continue; Vector2 d = ahead - m.P; float q = d.sqrMagnitude, reach = keep + 2f; if (q > reach * reach) continue;
                float l = Mathf.Sqrt(Mathf.Max(0.01f, q)), k = Mathf.Clamp01(1 - (l - keep) / 2f); Vector2 n = d / l; if (w != Vector2.zero && Vector2.Dot(n, w) > 0.35f && l > keep) continue; Vector2 side = new Vector2(-n.y, n.x); if (Vector2.Dot(side, w) < 0) side = -side; sum += (n * Mathf.Lerp(0.3f, 1.5f, k) + side * (1 - k) * 0.7f) * Mathf.Lerp(0.4f, 1.5f, k);
            }
            return sum;
        }

        // ------------------------------------------------------------------ warning marks
        internal Marker Mark(Vector2 at, float radius, float life, Team team, bool quiet = false, bool outline = false)
        {
            Marker m; if (_freeMarks.Count > 0) m = _freeMarks.Pop();
            else { var go = new GameObject("mark"); go.transform.SetParent(_root, false); m = new Marker { Go = go, Ring = Proc.Renderer("ring", go.transform, Proc.Ring(0.05f, 24, 0.62f), Proc.Unlit, Layers.Decal, World.OverWater + 900), Fill = Proc.Renderer("fill", go.transform, Proc.Disc, Proc.Unlit, Layers.Decal, World.OverWater + 898), Inner = Proc.Renderer("inner", go.transform, Proc.Ring(0.045f, 0), Proc.Unlit, Layers.Decal, World.OverWater + 899) }; }
            m.P = at; m.Radius = radius; m.Life = life; m.Time = 0; m.Team = team; m.Live = true; m.Quiet = quiet; m.Outline = outline; m.Go.transform.position = at; m.Go.SetActive(true); _marks.Add(m); return m;
        }
        /// <summary>Warn about something scripted that will hit this circle in `seconds`. AI gets out of the way too.</summary>
        public void Warn(Vector2 at, float radius, float seconds, Team from = Team.Authority) => Mark(at, radius, seconds, from);
        void TickMarks(float dt)
        {
            for (int i = _marks.Count - 1; i >= 0; i--)
            {
                var m = _marks[i]; m.Time += dt; float k = m.Time / m.Life; if (k >= 1) { m.Go.SetActive(false); _marks.RemoveAt(i); _freeMarks.Push(m); continue; }
                bool foe = m.Team == Team.Authority; Color c = foe ? new Color(1f, 0.33f, 0.16f) : new Color(1f, 0.82f, 0.42f); float a = Mathf.Clamp01(m.Time * 6), d = m.Radius * 2, pulse = 0.75f + 0.25f * Mathf.Sin(m.Time * Mathf.Lerp(8, 30, k));
                m.Ring.transform.localScale = new Vector3(d, d, 1); m.Ring.transform.localRotation = Quaternion.Euler(0, 0, m.Time * 25); m.Ring.color = new Color(c.r, c.g, c.b, a * (m.Quiet ? 0 : 0.95f) * (m.Outline ? 1 - Mathf.Clamp01(k * 5 - 4) : 1)); m.Inner.transform.localScale = Vector3.one * d * Mathf.Lerp(1, 0.05f, k); m.Inner.color = new Color(c.r, c.g, c.b, a * 0.8f * pulse); m.Fill.transform.localScale = new Vector3(d, d, 1); m.Fill.color = new Color(c.r, c.g, c.b, m.Outline ? a * 0.07f : a * Mathf.Lerp(m.Quiet ? 0.02f : 0.1f, foe ? 0.34f : 0.2f, k));
                if (m.Quiet) m.Inner.transform.localScale = Vector3.one * Mathf.Lerp(d * 0.6f, 0.5f, k); if (m.Outline) m.Inner.color = Color.clear;
            }
        }
        struct Hazard { public Vector2 P; public float R, Until; public Team Team; } readonly List<Hazard> _hazards = new List<Hazard>();
        /// <summary>Tell the AI and the autopilot to keep clear of a place for a moment. Draws nothing.</summary>
        public void AddHazard(Vector2 at, float radius, float seconds, Team from) => _hazards.Add(new Hazard { P = at, R = radius, Until = Time.time + seconds, Team = from });
        /// <summary>Is a point about to be hit by something hostile to this team? `away` points to the quickest way out.</summary>
        public bool InDanger(Vector2 p, float radius, Team team, out Vector2 away)
        {
            away = default; bool any = false; for (int i = 0; i < _marks.Count; i++) { var m = _marks[i]; if (m.Outline || !Unit.Hostile(m.Team, team)) continue; Vector2 d = p - m.P; float r = m.Radius + radius + 0.4f, q = d.sqrMagnitude; if (q > r * r) continue; any = true; away += q > 0.01f ? d / Mathf.Sqrt(q) : Vector2.right; }
            for (int i = _hazards.Count - 1; i >= 0; i--) { var h = _hazards[i]; if (h.Until < Time.time) { _hazards.RemoveAt(i); continue; } if (!Unit.Hostile(h.Team, team)) continue; Vector2 d = p - h.P; float r = h.R + radius; if (d.sqrMagnitude < r * r) { any = true; away += d.normalized; } }
            for (int i = 0; i < Battle.I.Fields.Fires.Count; i++) { var f = Battle.I.Fields.Fires[i]; if (!Unit.Hostile(f.Team, team)) continue; Vector2 d = p - f.P; if (d.sqrMagnitude < (f.R + radius) * (f.R + radius)) { any = true; away += d.normalized; } }
            if (any) away = away.sqrMagnitude > 0.01f ? away.normalized : Vector2.right; return any;
        }

        // ------------------------------------------------------------------ bookkeeping
        internal void BreakLocks(Unit u) { for (int i = 0; i < _live.Count; i++) { var r = _live[i]; if (r.Lock == u && r.W.TurnRate > 0) { r.Lock = null; r.V = Proj.Dir(Proj.Heading(r.V) + Random.Range(-50f, 50f)) * r.V.magnitude; } } u.MissilesInbound = 0; }
        internal void ForgetUnit(Unit u) { for (int i = 0; i < _live.Count; i++) { var r = _live[i]; if (r.Lock == u) r.Lock = null; if (r.Skip == u) r.Skip = null; } }

        void Draw(Round r)
        {
            if (!r.Shown) return; Vector3 p = Proj.Lift(r.P, r.Z), q = Proj.Lift(r.P + r.V * 0.02f, r.Z + (r.Arc ? Slope(r) * 0.02f : 0)); r.T.position = p; Vector2 d = r.Delay > 0 ? new Vector2(0.28f, -1) : (Vector2)(q - p); if (d.sqrMagnitude > 1e-8f) r.T.rotation = Quaternion.Euler(0, 0, Proj.Heading(d));
            if (r.Kind == ProjectileKind.Rocket || r.Kind == ProjectileKind.Missile) { float f = 0.8f + 0.35f * Mathf.PerlinNoise(r.Time * 22, r.Wobble); r.Glow.color = new Color(r.Glow.color.r, r.Glow.color.g, r.Glow.color.b, f); }
            if (r.Shadow.enabled)
            {
                // The shadow slides in from the light direction and sharpens as the round comes down.
                float z = r.Z; r.ShadowT.position = (Vector3)(r.P + new Vector2(0.72f, -0.69f) * 0.9f * Mathf.Min(z, 6)); float near = 1 - Mathf.Clamp01(z / 12); float sz = (r.Arc ? 0.9f : 0.8f) * r.T.localScale.x * Mathf.Lerp(0.5f, 1.15f, near); r.ShadowT.localScale = new Vector3(sz, sz * 0.75f, 1); r.Shadow.color = new Color(0.03f, 0.05f, 0.08f, 0.2f + 0.6f * near);
            }
        }
        static float Slope(Round r) { float t = Mathf.Clamp01(r.Time / r.Life); return r.Kind == ProjectileKind.Bomb ? -2 * r.Z0 * t / r.Life : (-r.Z0 + 4 * (1 - 2 * t) * r.Z1) / r.Life; }
    }

    /// <summary>Rockets, missiles, bombs and mines, drawn once from distance functions. They face +X.</summary>
    static class RoundSprites
    {
        static readonly Color Dark = new Color(0.13f, 0.15f, 0.18f), Steel = new Color(0.5f, 0.54f, 0.57f);
        static Color Shade(Color c, float y, float half) { float k = Mathf.Clamp01(0.5f + y / half * 0.5f); var r = Color.Lerp(c * 0.5f, Color.Lerp(c, Color.white, 0.25f), k); r.a = 1; return r; }
        static float Dart(float x, float y, float back, float front, float half) { float nose = front - half * 2.4f; float b = Proc.Box(x - (back + nose) / 2, y, (nose - back) / 2, half, half * 0.3f); float t = Mathf.Clamp01((x - nose) / (front - nose)); float w = half * Mathf.Sqrt(Mathf.Clamp01(1 - t * t)); float n = x < nose || x > front ? 1 : Mathf.Abs(y) - w; return Mathf.Min(b, n); }
        static float Fins(float x, float y, float back, float half, float span, float len) { float ax = x - back, ay = Mathf.Abs(y); return Mathf.Max(Mathf.Max(-ax, ax - len * (1 - Mathf.Clamp01((ay - half) / Mathf.Max(0.01f, span - half)) * 0.55f)), ay - span); }
        static readonly Sprite[] _rockets = new Sprite[4];
        public static Sprite Rocket(bool foe) { int i = foe ? 1 : 0; if (_rockets[i] == null) _rockets[i] = DrawRocket(foe); return _rockets[i]; }
        public static Sprite Missile(bool foe) { int i = foe ? 3 : 2; if (_rockets[i] == null) _rockets[i] = DrawMissile(foe); return _rockets[i]; }
        static Sprite DrawRocket(bool foe) => Proc.Make(foe ? "rk_f" : "rk_h", 96, 40, 96, (x, y) =>
        {
            Color c = Proc.Over(Color.clear, Dark, Mathf.Min(Dart(x, y, -0.36f, 0.42f, 0.085f), Fins(x, y, -0.38f, 0.07f, 0.17f, 0.17f)) - 0.018f); c = Proc.Over(c, foe ? Proc.WornCobalt : Proc.RedLead, Fins(x, y, -0.37f, 0.07f, 0.16f, 0.16f)); c = Proc.Over(c, Shade(foe ? Proc.Enamel : new Color(0.62f, 0.6f, 0.5f), y, 0.085f), Dart(x, y, -0.36f, 0.42f, 0.08f)); return Proc.Over(c, foe ? Proc.WornCobalt : Proc.RedLead, Mathf.Max(Dart(x, y, -0.36f, 0.42f, 0.075f), 0.2f - x));
        });
        static Sprite DrawMissile(bool foe) => Proc.Make(foe ? "ms_f" : "ms_h", 128, 48, 128, (x, y) =>
        {
            Color body = foe ? Proc.Enamel : Proc.DirtyWhite, mark = foe ? Proc.WornCobalt : Proc.RedLead; float d = Dart(x, y, -0.4f, 0.46f, 0.072f), f = Mathf.Min(Fins(x, y, -0.41f, 0.06f, 0.16f, 0.15f), Fins(x, y, 0.02f, 0.06f, 0.125f, 0.09f)); Color c = Proc.Over(Color.clear, Dark, Mathf.Min(d, f) - 0.014f); c = Proc.Over(c, Steel, f); c = Proc.Over(c, Shade(body, y, 0.072f), d);
            c = Proc.Over(c, Shade(mark, y, 0.072f), Mathf.Max(d, Mathf.Abs(x + 0.12f) - 0.035f)); return Proc.Over(c, Dark, Mathf.Max(d, 0.36f - x));
        });
        public static Sprite Shell => Proc.Make("sh", 64, 40, 64, (x, y) => { float d = Dart(x, y, -0.3f, 0.36f, 0.16f); Color c = Proc.Over(Color.clear, Dark, d - 0.03f); c = Proc.Over(c, Shade(new Color(0.36f, 0.38f, 0.36f), y, 0.16f), d); return Proc.Over(c, Shade(Proc.WornBrass, y, 0.16f), Mathf.Max(d, Mathf.Abs(x + 0.2f) - 0.045f)); });
        public static Sprite Bomb => Proc.Make("bm", 64, 40, 64, (x, y) => { float d = Dart(x, y, -0.2f, 0.38f, 0.18f), f = Fins(x, y, -0.42f, 0.05f, 0.2f, 0.26f); Color c = Proc.Over(Color.clear, Dark, Mathf.Min(d, f) - 0.03f); c = Proc.Over(c, Proc.RedLead, f); c = Proc.Over(c, Shade(new Color(0.75f, 0.71f, 0.62f), y, 0.18f), d); return Proc.Over(c, Proc.RedLead, Mathf.Max(d, Mathf.Abs(x - 0.08f) - 0.035f)); });
        public static Sprite Mine(bool foe) => Proc.Make(foe ? "mn_f" : "mn_h", 72, 72, 72, (x, y) =>
        {
            // Squashed disc with studs, lit from the upper left.
            float yy = (y - 0.04f) / 0.72f, r = Mathf.Sqrt(x * x + yy * yy), a = Mathf.Atan2(yy, x), side = Mathf.Sqrt(x * x + (y + 0.05f) * (y + 0.05f) / 0.52f); Color body = foe ? Proc.Enamel : new Color(0.42f, 0.33f, 0.24f), band = foe ? Proc.WornCobalt : Proc.RedLead;
            Color c = Proc.Over(Color.clear, new Color(0, 0, 0, 0.35f), Mathf.Sqrt((x - 0.05f) * (x - 0.05f) + (y + 0.09f) * (y + 0.09f) / 0.5f) - 0.4f); c = Proc.Over(c, Dark, side - 0.345f); c = Proc.Over(c, Shade(body, y - x, 0.5f), r - 0.31f); c = Proc.Over(c, Shade(band, y - x, 0.5f), Mathf.Abs(r - 0.21f) - 0.03f); float st = Mathf.Repeat(a / (Mathf.PI * 2) * 6, 1) - 0.5f; c = Proc.Over(c, Dark, Mathf.Sqrt((r - 0.27f) * (r - 0.27f) + st * st * 0.06f) - 0.025f); return Proc.Grit(Proc.Over(c, Dark, r - 0.09f), x, y);
        });
    }
}
