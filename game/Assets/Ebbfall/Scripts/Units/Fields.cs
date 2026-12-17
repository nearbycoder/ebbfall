using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Lasting areas on the ground: smoke screens, burning oil, repair buoys.</summary>
    public class Fields
    {
        public class Smoke { public Vector2 P; public float R, Age, Life; public Team Team; public bool Marks; internal Puff[] Puffs; }
        internal struct Puff { public SpriteRenderer S; public Transform T; public Vector2 Off; public float Size, Delay, Spin, Z; }
        public class Fire { public Vector2 P; public float R, Age, Life, Dps, Tick, Fx; public Team Team; public Unit Owner; }
        class Buoy { public GameObject Go; public SpriteRenderer Ring, Lamp; public Vector2 P; public float R, Age, Life, Rate, Tick; public Team Team; }

        public readonly List<Smoke> Smokes = new List<Smoke>(); public readonly List<Fire> Fires = new List<Fire>(); readonly List<Buoy> _buoys = new List<Buoy>(); readonly Stack<Puff[]> _pool = new Stack<Puff[]>(); readonly Transform _root; const int PuffCount = 26;
        public Fields(Transform root) { _root = new GameObject("Fields").transform; _root.SetParent(root, false); }

        /// <summary>Put down a smoke screen. Nobody sees through it; with `marks` hostile machines inside take more damage.</summary>
        public void AddSmoke(Vector2 at, float radius, float seconds, Team team, bool marks)
        {
            if (World.I != null) World.I.Nav.AddSmoke(at, radius, seconds); var s = new Smoke { P = at, R = radius, Life = seconds + 1.6f, Team = team, Marks = marks, Puffs = _pool.Count > 0 ? _pool.Pop() : NewPuffs() }; Fx.Play("smoke_pop", at, 0, radius / 4); Fx.Loop("smoke_screen", at, radius / 4.4f, Mathf.Max(1, seconds - 1.2f));
            for (int i = 0; i < PuffCount; i++)
            {
                float a = i * 2.39996f, d = Mathf.Sqrt((i + 0.4f) / PuffCount) * radius * 0.86f; ref var p = ref s.Puffs[i]; p.Off = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * d; p.Size = radius * Random.Range(1.05f, 1.5f); p.Delay = d / radius * 0.5f; p.Spin = Random.Range(-14f, 14f); p.Z = Random.Range(0.3f, 1.5f); p.T.localRotation = Quaternion.Euler(0, 0, Random.value * 360); p.S.gameObject.SetActive(true); p.S.color = Color.clear;
                p.S.sortingOrder = Layers.SortY(at.y + p.Off.y - 0.8f, 3); p.S.sortingLayerName = Layers.Air;
            }
            Smokes.Add(s);
        }
        /// <summary>Build the first clouds while the mission is loading, not in the middle of a fight.</summary>
        public void Prewarm(int clouds = 4) { while (_pool.Count < clouds) { var a = NewPuffs(); foreach (var p in a) p.S.gameObject.SetActive(false); _pool.Push(a); } }
        Puff[] NewPuffs() { var a = new Puff[PuffCount]; for (int i = 0; i < PuffCount; i++) { var r = Proc.Renderer("puff", _root, Resources.Load<Texture2D>("Art/FX/p_smoke") != null ? PuffArt : Proc.Puff, Proc.Lit, Layers.Air); a[i] = new Puff { S = r, T = r.transform }; } return a; }
        static Sprite _puff; static Sprite PuffArt { get { if (_puff == null) { var t = Resources.Load<Texture2D>("Art/FX/p_smoke"); _puff = Sprite.Create(t, new Rect(0, 0, t.width, t.height), new Vector2(0.5f, 0.5f), t.width, 0, SpriteMeshType.FullRect); } return _puff; } }

        /// <summary>Burning ground that hurts machines hostile to `team`.</summary>
        public void AddFire(Vector2 at, float radius, float seconds, Team team, float dps, Unit owner = null) => Fires.Add(new Fire { P = at, R = radius, Life = seconds, Dps = dps, Team = team, Owner = owner });
        /// <summary>Buoy that repairs allies in range by `rate` of their hull per second.</summary>
        public void AddRepair(Vector2 at, float radius, float seconds, Team team, float rate)
        {
            var ring = Proc.Renderer("buoy", _root, Proc.Ring(0.03f, 36, 0.5f), Proc.Unlit, Layers.Decal, World.OverWater + 890); ring.transform.position = at; var body = Proc.Renderer("body", ring.transform, BuoySprite, Proc.Lit, Layers.World, Layers.SortY(at.y)); body.transform.localPosition = Vector3.zero; var lamp = Proc.Renderer("lamp", body.transform, Proc.Glow, Proc.Additive, Layers.World, Layers.SortY(at.y, 1)); lamp.transform.localPosition = new Vector3(0, 0.62f, 0);
            _buoys.Add(new Buoy { Go = ring.gameObject, Ring = ring, Lamp = lamp, P = at, R = radius, Life = seconds, Rate = rate, Team = team });
        }
        static Sprite BuoySprite => Proc.Make("buoy", 64, 96, 96, (x, y) =>
        {
            Color dark = new Color(0.13f, 0.15f, 0.18f); float k = Mathf.Clamp01(0.5f - x * 1.6f + y * 0.2f); Color S(Color c) { var r = Color.Lerp(c * 0.5f, Color.Lerp(c, Color.white, 0.25f), k); r.a = 1; return r; }
            float baseD = Mathf.Sqrt(x * x + (y + 0.38f) * (y + 0.38f) / 0.4f) - 0.3f, w = Mathf.Lerp(0.2f, 0.07f, Mathf.Clamp01((y + 0.4f) / 0.85f)), cone = Mathf.Max(Mathf.Abs(x) - w, Mathf.Max(-0.42f - y, y - 0.42f)), lamp = Mathf.Sqrt(x * x + (y - 0.52f) * (y - 0.52f)) - 0.085f;
            Color c = Proc.Over(Color.clear, dark, Mathf.Min(baseD, Mathf.Min(cone, lamp)) - 0.02f); c = Proc.Over(c, S(Proc.WornGreen), baseD + 0.01f); c = Proc.Over(c, S(Proc.DirtyWhite), cone); c = Proc.Over(c, S(Proc.RedLead), Mathf.Max(cone, Mathf.Abs(y - 0.02f) - 0.11f)); return Proc.Grit(Proc.Over(c, new Color(0.6f, 1, 0.9f), lamp), x, y, 0.9f);
        });

        public void Tick(float dt)
        {
            Vector2 wind = World.I != null ? World.I.Ambience.Wind : Vector2.right;
            for (int i = Smokes.Count - 1; i >= 0; i--)
            {
                var s = Smokes[i]; s.Age += dt; if (s.Age >= s.Life) { foreach (var p in s.Puffs) p.S.gameObject.SetActive(false); _pool.Push(s.Puffs); Smokes.RemoveAt(i); continue; }
                float outK = Mathf.Clamp01((s.Life - s.Age) / 1.8f); Color tint = s.Marks ? new Color(0.95f, 0.78f, 0.5f) : new Color(0.8f, 0.81f, 0.83f);
                for (int n = 0; n < s.Puffs.Length; n++)
                {
                    ref var p = ref s.Puffs[n]; float t = s.Age - p.Delay, grow = t <= 0 ? 0 : 1 - Mathf.Exp(-4.5f * t); Vector2 at = s.P + p.Off * Mathf.Lerp(0.25f, 1, grow) + new Vector2(Mathf.Sin(s.Age * 0.7f + n), Mathf.Cos(s.Age * 0.55f + n * 1.7f)) * 0.22f + wind * 0.05f * s.Age;
                    p.T.position = Proj.Lift(at, p.Z * grow + (1 - outK) * 1.2f); float size = p.Size * Mathf.Lerp(0.3f, 1, grow) * (1 + (1 - outK) * 0.35f); p.T.localScale = new Vector3(size, size, 1); p.T.Rotate(0, 0, p.Spin * dt); var c = tint * Mathf.Lerp(0.78f, 1.08f, (n * 7 % 13) / 12f); c.a = 0.36f * grow * outK; p.S.color = c;
                }
                if (s.Marks) for (int u = 0; u < Unit.All.Count; u++) { var v = Unit.All[u]; if (Unit.Hostile(s.Team, v.Team) && (v.Pos - s.P).sqrMagnitude < s.R * s.R) v.MarkedUntil = Time.time + 0.6f; }
            }
            for (int i = Fires.Count - 1; i >= 0; i--)
            {
                var f = Fires[i]; f.Age += dt; f.Tick -= dt; f.Fx -= dt; if (f.Age > f.Life) { Fires.RemoveAt(i); continue; } if (f.Fx <= 0) { f.Fx = 0.09f; Fx.Play("fire_patch", f.P + Random.insideUnitCircle * f.R * 0.85f, 0, Mathf.Clamp01(f.Life - f.Age) * 0.6f + 0.4f); }
                if (f.Tick > 0) continue; f.Tick = 0.35f; for (int u = Unit.All.Count - 1; u >= 0; u--) { if (u >= Unit.All.Count) continue; var v = Unit.All[u]; if (!Unit.Hostile(f.Team, v.Team) || v.IsAir || !v.IsTargetable) continue; float r = f.R + v.Def.Radius * 0.6f; if ((v.Pos - f.P).sqrMagnitude < r * r) v.TakeDamage(new DamageInfo { Amount = f.Dps * 0.35f, Kind = DamageKind.Explosive, Source = f.Owner, Point = v.Pos }); }
            }
            for (int i = _buoys.Count - 1; i >= 0; i--)
            {
                var b = _buoys[i]; b.Age += dt; b.Tick -= dt; if (b.Age > b.Life) { Object.Destroy(b.Go); _buoys.RemoveAt(i); Fx.Play("weld_pulse", b.P, 0, 2); continue; } float a = Mathf.Clamp01(b.Age * 4) * Mathf.Clamp01((b.Life - b.Age) * 2), pulse = Mathf.Repeat(b.Age, 1);
                b.Ring.transform.localScale = Vector3.one * b.R * 2; foreach (Transform c in b.Ring.transform) c.localScale = Vector3.one / (b.R * 2) * 1.15f; b.Ring.color = new Color(0.56f, 0.95f, 0.86f, 0.55f * a); b.Lamp.color = new Color(0.4f, 1, 0.85f, a * (1 - pulse));
                if (b.Tick > 0) continue; b.Tick = 0.5f; for (int u = 0; u < Unit.All.Count; u++) { var v = Unit.All[u]; if (v.Team == b.Team && v.Hp < v.MaxHp && (v.Pos - b.P).sqrMagnitude < b.R * b.R) { v.Heal(v.MaxHp * b.Rate * 0.5f); Fx.Play("weld_spark", v.Pos + Random.insideUnitCircle * v.Def.Radius * 0.5f, 0, 0.8f, 0.8f); } }
            }
        }
    }

    /// <summary>Scrap left by wrecked machines. Rolls toward squad rigs that come close.</summary>
    public class Pickups
    {
        class Scrap { public GameObject Go; public SpriteRenderer Body, Glow, Shadow; public Vector2 P, V; public float Z, Vz, Age, Leaving; public int Value; public Unit Chase; }
        readonly List<Scrap> _live = new List<Scrap>(); readonly Stack<Scrap> _free = new Stack<Scrap>(); readonly Transform _root; int _streak; float _streakT;
        const float Magnet = 5.5f;
        public Pickups(Transform root) { _root = new GameObject("Pickups").transform; _root.SetParent(root, false); }
        public int Count => _live.Count;

        /// <summary>Scatter salvage worth `amount` around a point.</summary>
        public void Drop(Vector2 at, int amount)
        {
            int n = Mathf.Clamp(Mathf.CeilToInt(amount / 12f), 1, 14); for (int i = 0; i < n; i++)
            {
                int v = amount / n + (i < amount % n ? 1 : 0); if (v <= 0) continue; var s = _free.Count > 0 ? _free.Pop() : Make(); s.P = at; s.Z = 0.5f; s.Vz = Random.Range(3.5f, 6.5f); s.V = Proj.Dir(Random.value * 360) * Random.Range(1.2f, 3.4f + n * 0.15f); s.Age = s.Leaving = 0; s.Go.transform.localScale = Vector3.one; s.Value = v; s.Chase = null; s.Go.SetActive(true); s.Body.sprite = Sprites[Random.Range(0, 3)]; _live.Add(s);
            }
            // Keep the field tidy: fold the oldest piece into a neighbour instead of losing it.
            while (_live.Count > 70 && _live[0].Leaving <= 0) { _live[1].Value += _live[0].Value; Recycle(0); }
        }
        Scrap Make() { var b = Proc.Renderer("scrap", _root, null, Proc.Lit, Layers.World); return new Scrap { Go = b.gameObject, Body = b, Glow = Proc.Renderer("glow", b.transform, Proc.Glow, Proc.Additive, Layers.Decal, World.OverWater + 880), Shadow = Proc.Renderer("shadow", b.transform, Proc.Glow, Proc.Unlit, Layers.Shadow) }; }
        /// <summary>
        /// Everything still lying about goes on the books at once and without a sound: the pieces shrink away where they are. For endings that should stay
        /// quiet, and for anything the player can no longer turn back for.
        /// </summary>
        public int SendHome()
        {
            int sum = 0; for (int i = _live.Count - 1; i >= 0; i--) { if (_live[i].Leaving > 0) continue; sum += _live[i].Value; _live[i].Value = 0; _live[i].Leaving = Random.Range(0.5f, 1.1f); _live[i].Chase = null; } _streak = 0; _streakT = 0;
            if (sum > 0 && MissionDirector.I != null && !MissionDirector.I.Over) MissionDirector.I.AddSalvage(sum); return sum;
        }
        void Recycle(int i) { var s = _live[i]; s.Go.SetActive(false); s.Chase = null; _live.RemoveAt(i); _free.Push(s); }

        public void Tick(float dt)
        {
            if (_streakT > 0) { _streakT -= dt; if (_streakT <= 0) { if (_streak > 0 && SquadController.I != null && SquadController.I.Active != null) Fx.Text("+" + _streak, SquadController.I.Active.Pos + new Vector2(0, 1.6f), Palette.Brass); _streak = 0; } }
            var rigs = SquadController.I != null ? SquadController.I.Rigs : null;
            for (int i = _live.Count - 1; i >= 0; i--)
            {
                var s = _live[i]; s.Age += dt; if (s.Leaving > 0) { s.Leaving -= dt; if (s.Leaving <= 0) { Recycle(i); continue; } s.Go.transform.localScale = Vector3.one * Mathf.Clamp01(s.Leaving * 2.5f); }
                if (s.Z > 0 || s.Vz > 0) { s.Vz -= 15 * dt; s.Z += s.Vz * dt; if (s.Z <= 0) { s.Z = 0; s.Vz = s.Vz < -3 ? -s.Vz * 0.35f : 0; s.V *= 0.5f; } }
                if (s.Chase == null || !s.Chase.Alive) { s.Chase = null; if (s.Leaving <= 0 && s.Age > 0.55f && rigs != null) { float b = Magnet * Magnet; for (int r = 0; r < rigs.Count; r++) { float d = (rigs[r].Pos - s.P).sqrMagnitude; if (d < b && !rigs[r].Sinking) { b = d; s.Chase = rigs[r]; } } } }
                if (s.Chase != null)
                {
                    Vector2 to = s.Chase.Pos - s.P; float d = to.magnitude; s.V = Vector2.MoveTowards(s.V, to / Mathf.Max(0.1f, d) * (16 + s.Chase.Velocity.magnitude), 60 * dt); s.Z = Mathf.MoveTowards(s.Z, 0.6f, 3 * dt); s.Vz = 0;
                    if (d < s.Chase.Def.Radius * 0.7f + 0.3f) { if (MissionDirector.I != null && !MissionDirector.I.Over) MissionDirector.I.AddSalvage(s.Value); _streak += s.Value; _streakT = 0.45f; Fx.Play("pickup", s.P, 0, 1, 0.6f); AudioDirector.Play("salvage", s.P, 0.7f); Recycle(i); continue; }
                }
                else { s.V *= Mathf.Exp(-4 * dt); if (s.V.sqrMagnitude > 0.05f && Battle.I.Ground != null && Battle.I.Ground.Solid((int)(s.P.x + s.V.x * 0.1f), (int)(s.P.y + s.V.y * 0.1f), true)) s.V = -s.V * 0.4f; }
                s.P += s.V * dt; float wob = Mathf.Sin(s.Age * 3 + i) * 0.05f; var t = s.Go.transform; t.position = Proj.Lift(s.P, s.Z + 0.12f + wob); s.Body.sortingOrder = Layers.SortY(s.P.y); s.Glow.color = new Color(1, 0.72f, 0.28f, 0.2f + 0.1f * Mathf.Sin(s.Age * 5)); s.Glow.transform.localScale = Vector3.one * 1.3f; s.Shadow.color = new Color(0, 0, 0, 0.4f); s.Shadow.transform.position = s.P + new Vector2(0.06f, -0.12f); s.Shadow.transform.localScale = new Vector3(0.75f, 0.4f, 1);
            }
        }
        static Sprite[] _sprites; static Sprite[] Sprites
        {
            get
            {
                if (_sprites != null && _sprites[0] != null) return _sprites; Color dark = new Color(0.14f, 0.12f, 0.12f), brass = Proc.WornBrass, steel = new Color(0.5f, 0.52f, 0.52f), cu = new Color(0.55f, 0.32f, 0.2f); Color S(Color c, float x, float y) { var r = Color.Lerp(c * 0.55f, Color.Lerp(c, Color.white, 0.4f), Mathf.Clamp01(0.5f + (y - x) * 1.4f)); r.a = 1; return r; }
                Sprite gear = Proc.Make("sc_gear", 48, 48, 72, (x, y) => { float a = Mathf.Atan2(y, x), r = Mathf.Sqrt(x * x + y * y), w = 0.36f + 0.055f * Mathf.Clamp(Mathf.Sin(a * 8) * 3, -1, 1), d = Mathf.Max(r - w, 0.14f - r); Color c = Proc.Over(Color.clear, dark, d - 0.018f); return Proc.Grit(Proc.Over(c, S(brass, x, y), d), x, y, 0.8f); });
                Sprite pipe = Proc.Make("sc_pipe", 56, 40, 72, (x, y) => { float c0 = Mathf.Cos(0.5f), s0 = Mathf.Sin(0.5f), u = x * c0 + y * s0, v = -x * s0 + y * c0, d = Mathf.Min(Proc.Box(u, v, 0.4f, 0.1f, 0.03f), Mathf.Min(Proc.Box(u - 0.3f, v, 0.06f, 0.16f, 0.02f), Proc.Box(u + 0.3f, v, 0.06f, 0.16f, 0.02f))); Color c = Proc.Over(Color.clear, dark, d - 0.018f); return Proc.Grit(Proc.Over(c, S(cu, u * 0.2f, v * 2.4f), d), x, y, 0.8f); });
                Sprite plate = Proc.Make("sc_plate", 48, 48, 72, (x, y) => { float u = x * 0.94f + y * 0.34f, v = -x * 0.34f + y * 0.94f, d = Mathf.Max(Proc.Box(u, v, 0.33f, 0.25f, 0.04f), (u + v - 0.4f) * 0.7f); Color c = Proc.Over(Color.clear, dark, d - 0.018f); c = Proc.Over(c, S(steel, x, y), d); for (int i = -1; i <= 1; i += 2) c = Proc.Over(c, dark, Mathf.Sqrt((u - i * 0.2f) * (u - i * 0.2f) + (v + 0.13f) * (v + 0.13f)) - 0.035f); return Proc.Grit(c, x, y); });
                return _sprites = new[] { gear, pipe, plate };
            }
        }
    }

    /// <summary>Passes hits on to scenery.</summary>
    static class PropDamage
    {
        public static void Splash(Vector2 at, float radius, float damage, DamageKind kind, Unit source) { if (World.I != null && damage > 0) World.I.SplashProps(at, radius, damage, kind, source); }
        public static void Hit(Vector2 at, DamageInfo d) { if (World.I == null) return; d.Point = at; World.I.HitProp(d); }
    }
}
