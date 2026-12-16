using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>What the chosen difficulty means in a fight. Hull points never change; damage, aim and nerve do.</summary>
    public static class Balance
    {
        public static Difficulty Level => SaveSystem.Data.Difficulty;
        static float Pick(float calm, float choppy, float squall) => Level == Difficulty.Calm ? calm : Level == Difficulty.Squall ? squall : choppy;
        /// <summary>Authority damage multiplier.</summary>
        public static float EnemyDamage => Pick(0.62f, 1f, 1.3f);
        /// <summary>Degrees of aim error added to Authority gunners.</summary>
        public static float AimError => Pick(4.6f, 2.7f, 1.5f);
        /// <summary>How well gunners lead a moving target, 0..1.</summary>
        public static float Lead => Pick(0.35f, 0.62f, 0.85f);
        /// <summary>Seconds between seeing someone and shooting at them.</summary>
        public static float Reaction => Pick(1.1f, 0.65f, 0.35f);
        /// <summary>Attack tokens a single target can draw at once. A light gun costs one, a cannon two.</summary>
        public static float Tokens => Pick(3f, 4.5f, 7f);
        /// <summary>Pause multiplier between enemy salvos.</summary>
        public static float Pace => Pick(1.3f, 1f, 0.82f);
        /// <summary>0..1: how readily they push, flank and chase.</summary>
        public static float Nerve => Pick(0.3f, 0.6f, 0.95f);
        /// <summary>Length of the aiming line before a heavy shot.</summary>
        public static float Telegraph => Pick(0.75f, 0.55f, 0.42f);

        /// <summary>Outgoing multiplier by who is driving. AI squadmates help; they do not win the fight for you.</summary>
        internal static float DamageDealt(Unit u) => u.Team == Team.Authority ? EnemyDamage : u.IsSquadmate ? 0.6f : 1;
        internal static float DamageTaken(Unit u) => u.IsSquadmate ? Pick(0.4f, 0.55f, 0.7f) : 1;
    }

    /// <summary>Cached collision view of the map: cliffs never move, props can fall, water is ignored (hulls drown instead of bumping).</summary>
    public class Ground
    {
        public readonly MapData Map; readonly byte[] _cliff;
        public Ground(MapData m)
        {
            Map = m; _cliff = new byte[m.W * m.H]; for (int y = 0; y < m.H; y++) for (int x = 0; x < m.W; x++) _cliff[y * m.W + x] = m.CellSlope(x, y) > MapData.CliffSlope ? (byte)1 : (byte)0;
        }
        public bool Solid(int x, int y, bool hover)
        {
            if (x < 0 || y < 0 || x >= Map.W || y >= Map.H) return true; int i = y * Map.W + x; if (Map.Blocked[i] > 0) return true;
            return _cliff[i] != 0 && !(hover && Map.WaterLevel > Map.CellHeight(x, y));
        }
        public Vector2 DownSlope(Vector2 p)
        {
            var g = new Vector2(Map.HeightAt(p - Vector2.right) - Map.HeightAt(p + Vector2.right), Map.HeightAt(p - Vector2.up) - Map.HeightAt(p + Vector2.up)); return g.sqrMagnitude > 1e-4f ? g.normalized : Vector2.up;
        }
        /// <summary>Does terrain or a solid prop stop something at this absolute height?</summary>
        public bool Stops(Vector2 p, float z)
        {
            int x = (int)p.x, y = (int)p.y; if (p.x < 0 || p.y < 0 || x >= Map.W || y >= Map.H) return true; float h = Map.HeightAt(p); if (h > z + 0.12f) return true;
            int i = y * Map.W + x; return Map.Blocked[i] > 0 && h + Mathf.Max(0.5f, Map.Tall[i] * 0.25f) > z;
        }
    }

    /// <summary>
    /// The fight itself. One object per mission, created on demand, that steps every unit, shot, field and pickup in a fixed order.
    /// Stepping centrally keeps results repeatable and costs far less than forty separate Update calls.
    /// </summary>
    [DefaultExecutionOrder(-20)]
    public class Battle : MonoBehaviour
    {
        public static Battle I { get; private set; }
        public Shots Shots { get; private set; }
        public Fields Fields { get; private set; }
        public Pickups Pickups { get; private set; }
        public Ground Ground { get; private set; }
        /// <summary>Script time of the last frame in milliseconds, and where it went. Used by the profiler readout in Autopilot.</summary>
        public static readonly double[] Cost = new double[5];
        readonly List<Unit> _units = new List<Unit>(64); readonly List<Wreck> _wrecks = new List<Wreck>(); readonly System.Diagnostics.Stopwatch _sw = new System.Diagnostics.Stopwatch();

        public static Battle Ensure()
        {
            if (I != null) return I; var go = new GameObject("Battle"); if (World.I != null) go.transform.SetParent(World.I.transform, false); I = go.AddComponent<Battle>(); I.Init(); return I;
        }
        void Init() { Shots = new Shots(transform); Fields = new Fields(transform); Pickups = new Pickups(transform); Perception.Reset(); if (World.I != null) Ground = new Ground(World.I.Map); Proc.Prewarm(); Fields.Prewarm(); _ = FxSystem.I; Fx.Text("+0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz%", new Vector2(-900, -900), Color.clear); StartCoroutine(UnitArt.Warm()); }
        void OnDestroy() { if (I == this) I = null; }

        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.05f); if (dt <= 0) return; if (Ground == null && World.I != null) Ground = new Ground(World.I.Map);
            var all = Unit.All; _units.Clear(); for (int i = 0; i < all.Count; i++) { all[i].Pos = all[i].transform.position; _units.Add(all[i]); }
            _sw.Restart(); Perception.Tick(dt);
            for (int i = 0; i < _units.Count; i++) { var u = _units[i]; if (u.Alive && !u.IsPlayerControlled && u.Brain != null && u.Brain.enabled) { if (u.Sinking || u.Stunned) u.Control = default; else { u.Brain.Tick(dt); u.Control.Move = Avoidance.KeepDry(u, u.Control.Move); } } }
            Cost[0] = _sw.Elapsed.TotalMilliseconds; _sw.Restart();
            MapData map = Ground?.Map; for (int i = 0; i < _units.Count; i++) if (_units[i].Alive) _units[i].TickMotion(dt, map);
            for (int i = 0; i < _units.Count; i++) { var a = _units[i]; if (!a.Alive) continue; for (int j = i + 1; j < _units.Count; j++) if (_units[j].Alive) Unit.CollidePair(a, _units[j]); }
            for (int i = 0; i < _units.Count; i++) { var u = _units[i]; if (!u.Alive) continue; if (Ground != null && !u.Sinking) u.CollideTerrain(Ground); u.transform.position = u.Pos; }
            Cost[1] = _sw.Elapsed.TotalMilliseconds; _sw.Restart();
            for (int i = 0; i < _units.Count; i++) if (_units[i].Alive) _units[i].TickCombat(dt);
            Cost[2] = _sw.Elapsed.TotalMilliseconds; _sw.Restart();
            Shots.Tick(dt, Ground); Fields.Tick(dt); Pickups.Tick(dt); for (int i = _wrecks.Count - 1; i >= 0; i--) if (!_wrecks[i].Tick(dt)) { Destroy(_wrecks[i].Root); _wrecks.RemoveAt(i); }
            Cost[3] = _sw.Elapsed.TotalMilliseconds;
        }
        void LateUpdate()
        {
            _sw.Restart(); float dt = Mathf.Min(Time.deltaTime, 0.05f); var view = CameraRig.I != null ? CameraRig.I.View : new Rect(-1e4f, -1e4f, 2e4f, 2e4f); view.xMin -= 5; view.xMax += 5; view.yMin -= 6; view.yMax += 4;
            var all = Unit.All; for (int i = 0; i < all.Count; i++) all[i].TickVisual(dt, view); Cost[4] = _sw.Elapsed.TotalMilliseconds;
        }

        // ------------------------------------------------------------------ shared effects
        /// <summary>
        /// Blast with falloff. `direct` takes the full amount; everyone else is scaled by distance from the edge of their hull.
        /// Blasts pass over their own side unless friendlyFactor says otherwise.
        /// </summary>
        public static void Explode(Vector2 at, float radius, float damage, DamageKind kind, Team team, Unit source, Unit direct = null, float falloff = 0.5f, bool hitsAir = true, bool hitsGround = true, float friendlyFactor = 0, Vector2 travel = default)
        {
            var all = Unit.All;
            for (int i = all.Count - 1; i >= 0; i--)
            {
                if (i >= all.Count) continue; var u = all[i]; bool foe = Unit.Hostile(team, u.Team); if (!foe && friendlyFactor <= 0 && u != direct) continue; if (u != direct && (!u.IsTargetable || (u.IsAir ? !hitsAir : !hitsGround))) continue;
                Vector2 to = u.Pos - at; float d = Mathf.Max(0, to.magnitude - u.BodyRadius * 0.75f); if (u != direct && d > radius) continue;
                float amount = u == direct ? damage : damage * Mathf.Lerp(0.9f, falloff, d / Mathf.Max(0.1f, radius)) * (foe ? 1 : friendlyFactor); Vector2 dir = u == direct && travel != default ? travel : to.sqrMagnitude > 0.04f ? to.normalized : travel;
                u.TakeDamage(new DamageInfo { Amount = amount, Kind = kind, Source = source, Point = u == direct ? at : at + to.normalized * Mathf.Min(radius, to.magnitude), Direction = dir });
            }
            PropDamage.Splash(at, radius, damage, kind, source);
        }
        /// <summary>Lay an armed mine. Missions use this for minefields.</summary>
        public static void PlaceMine(Vector2 at, Team team) => Ensure().Shots.PlaceMine(at, team, null, WeaponCatalog.Get("mine_layer"), 1);
        /// <summary>Ship's-gun barrage with warning rings. Shells land around the point over a couple of seconds.</summary>
        public static void Barrage(Vector2 at, Team team, int shells = 6, float spread = 4.2f, float delay = 1.5f, float friendlyFactor = 0.25f)
        {
            var b = Ensure(); var w = WeaponCatalog.Get("deck_gun"); AudioDirector.Play("deck_gun_far", at); float start = Random.value * 360; if (team != Team.Authority) b.Shots.Mark(at, spread + w.SplashRadius * 0.6f, delay + shells * w.BurstInterval, team, false, true);
            for (int i = 0; i < shells; i++)
            {
                // First shell on the mark, the rest walk round it so nothing in the circle is safe but a quick driver can get out.
                Vector2 p = i == 0 ? at : at + Proj.Dir(start + i * 360f / Mathf.Max(1, shells - 1) + Random.Range(-14f, 14f)) * spread * Random.Range(0.62f, 1f);
                b.Shots.Incoming(p, w, team, delay + i * w.BurstInterval, friendlyFactor);
            }
        }

        // ------------------------------------------------------------------ deaths
        internal void OnUnitKilled(Unit u, DamageInfo d)
        {
            float r = u.Def.Radius; Vector2 at = u.Pos; Shots.ForgetUnit(u);
            if (u.Def.SalvageDrop > 0 && u.Team == Team.Authority) Pickups.Drop(at, u.Def.SalvageDrop);
            if (u.Parent != null) { Fx.Play("explosion_large", at, 0, Mathf.Clamp(r, 1, 2), 0.8f); Fx.Play("debris", at, 0, r); Fx.Shake(0.5f, at); AudioDirector.Play("explosion_large", at); return; }
            if (d.Kind == DamageKind.Water) { Fx.Play("splash_big", at, 0, r); Fx.Decal("oil", at, Random.value * 360, r, 25); return; }
            var w = new Wreck(u, d, transform); _wrecks.Add(w); if (_wrecks.Count > 26) { for (int i = 0; i < _wrecks.Count; i++) if (_wrecks[i].CanFade) { _wrecks[i].Fade(); break; } }
        }
        /// <summary>Show a burnt-out machine without a fight, e.g. set dressing for a mission.</summary>
        public static void PlaceWreck(string unitId, Vector2 at, float heading, bool smoking = true) { var b = Ensure(); b._wrecks.Add(new Wreck(UnitCatalog.Get(unitId), at, heading, smoking, b.transform)); }
    }

    /// <summary>What a destroyed machine leaves behind. Aircraft fall first; bosses come apart in stages.</summary>
    class Wreck : IFloater
    {
        public GameObject Root; readonly SpriteRenderer _body, _shadow; readonly Transform _b; Vector2 _pos, _vel; float _z, _vz, _spin, _life, _smoke, _smokeLeft, _fade = -1, _r, _boss, _bossNext, _rot; bool _air; readonly UnitArt _art; readonly float _heading; SpriteRenderer _turret; Vector2 _tv, _tg; float _tz, _tvz, _tspin; bool _hasTurret;
        static MaterialPropertyBlock _mpb; static readonly int FxId = Shader.PropertyToID("_Fx"), WaterId = Shader.PropertyToID("_WaterColor"); bool _adrift, _wet; float _line = 1e9f;
        public Vector2 Place => _pos; public float Girth => _r * 0.8f; public bool Gone => Root == null; public float Lightness => Mathf.Clamp(0.55f - _r * 0.16f, 0.12f, 0.45f);
        void IFloater.Carry(Vector2 at, float sway, float lift) { _pos = at; Root.transform.position = at; _b.localPosition = new Vector3(0, lift * Proj.HeightToY, 0); _b.localRotation = Quaternion.Euler(0, 0, _rot + sway * 0.7f); _body.sortingOrder = Layers.SortY(at.y, -2); }
        void IFloater.PutDown(Vector2 at) { _adrift = false; _pos = at; Put(); }
        /// <summary>A dead machine stands in the water it died in; when the sea rises far enough it lifts, lists and goes wandering.</summary>
        void Sea()
        {
            var w = World.I; if (w == null) return; float depth = w.Map.DepthAt(_pos); if (!_adrift && w.WaterMoving && depth > 0.5f && _life > 1.5f && _r < 2.4f && DebrisField.I != null && DebrisField.I.Adopt(this)) _adrift = true;
            bool wet = depth > 0.04f; if (!wet && !_wet) return; _wet = wet; float line = _pos.y - _r * 0.74f + (_adrift ? 0.34f + 0.1f * _r : Mathf.Min(depth, 2.2f)) * Proj.HeightToY * 1.1f; if (Mathf.Abs(line - _line) < 0.004f) return; _line = line;
            _mpb ??= new MaterialPropertyBlock(); _body.GetPropertyBlock(_mpb); _mpb.SetVector(FxId, new Vector4(0, line, wet ? 1 : 0, _r * 1.15f)); _mpb.SetColor(WaterId, w.Ambience.WaterDeep * 0.7f); _body.SetPropertyBlock(_mpb);
        }
        public bool CanFade => _fade < 0 && _boss <= 0 && !_air;
        public void Fade() => _fade = 1;

        public Wreck(UnitDef def, Vector2 at, float heading, bool smoking, Transform parent)
        {
            _art = UnitArt.Get(def); _heading = heading; _pos = at; _r = def.Radius; Root = new GameObject("wreck_" + def.Id); Root.transform.SetParent(parent, false);
            _body = Proc.Renderer("body", Root.transform, null, Proc.Lit, Layers.World); _shadow = Proc.Renderer("shadow", Root.transform, null, Proc.Lit, Layers.Shadow); _b = _body.transform; Put(); Settle(); _smokeLeft = smoking ? 1e6f : 0;
        }
        public Wreck(Unit u, DamageInfo d, Transform parent)
        {
            _art = u.Art; _heading = u.Heading; _pos = u.Pos; _r = u.Def.Radius; _vel = u.Velocity * 0.6f; _z = u.Height; _air = u.IsAir; Root = new GameObject("wreck_" + u.Def.Id); Root.transform.SetParent(parent, false);
            _body = Proc.Renderer("body", Root.transform, null, Proc.Lit, _air ? Layers.Air : Layers.World); _shadow = Proc.Renderer("shadow", Root.transform, null, Proc.Lit, Layers.Shadow); _b = _body.transform; Frame(); _smokeLeft = Random.Range(14f, 24f);
            if (_air) { _spin = Random.Range(160f, 320f) * (Random.value < 0.5f ? -1 : 1); _vz = 1.5f; Fx.Play("explosion_small", _pos, 0, _r, _z); AudioDirector.Play("explosion_small", _pos); }
            else if (u.Def.IsBoss) { _boss = 4.2f; AudioDirector.Play("explosion_large", _pos); }
            else
            {
                Blow(_r); Settle();
                // The turret goes its own way often enough to be a treat. Painted wrecks already show theirs.
                if (_art.Turret != null && _art.Wreck == null && _r > 1 && Random.value < 0.55f && !_art.IsFallback) { _hasTurret = true; _turret = Proc.Renderer("turret", Root.transform, _art.Turret.Frames[Random.Range(0, _art.Turret.Count)], Proc.Lit, Layers.Air); _turret.color = new Color(0.3f, 0.28f, 0.27f); _tv = Random.insideUnitCircle * 2.5f + d.Direction * 2; _tvz = Random.Range(6f, 9f); _tz = 1; _tspin = Random.Range(-260f, 260f); }
            }
            Put();
        }
        void Frame()
        {
            var s = _art.Hull; int i = s.Free ? 0 : s.Rigid ? (s.Count == 2 && Mathf.Abs(Mathf.DeltaAngle(_heading, 180)) < 90 ? 1 : 0) : Mathf.RoundToInt(Mathf.Repeat(_heading, 360) / 360 * s.Count) % s.Count; _body.sprite = s.Frames[i]; if (s.Free) _rot = _heading; if (_art.Shadow != null) { _shadow.sprite = _art.Shadow.Frames[_art.Shadow.Free ? 0 : i % _art.Shadow.Count]; if (_art.Shadow.Free) _shadow.transform.localRotation = Quaternion.Euler(0, 0, _heading); }
        }
        void Settle()
        {
            if (_art.Wreck != null) { _body.sprite = _art.Wreck; _rot = 0; _body.flipX = _art.Hull.Rigid ? _art.Hull.Count == 2 && Mathf.Abs(Mathf.DeltaAngle(_heading, 180)) < 90 : false; _body.color = Color.white; _shadow.enabled = false; } else { Frame(); _body.color = new Color(0.26f, 0.24f, 0.23f); }
            _body.sortingLayerName = Layers.World; _body.sortingOrder = Layers.SortY(_pos.y, -2);
        }
        void Blow(float r)
        {
            string id = r < 0.7f ? "explosion_small" : r < 1.15f ? "explosion_medium" : "explosion_large"; Fx.Play(id, _pos, Random.value * 360, r < 1.15f ? 1 : Mathf.Clamp(r / 1.4f, 1, 2.2f), 0.3f); Fx.Play("debris", _pos, 0, r); Fx.Decal("scorch", _pos, Random.value * 360, r * 1.5f, 60); Fx.Shake(Mathf.Clamp(r * 0.28f, 0.1f, 0.8f), _pos); AudioDirector.Play(id, _pos);
        }
        void Put() { Root.transform.position = _pos; _b.localPosition = new Vector3(0, _z * Proj.HeightToY, 0); _b.localRotation = Quaternion.Euler(0, 0, _rot); if (_shadow.enabled) _shadow.transform.localPosition = new Vector3(0.72f, -0.69f, 0) * 0.9f * _z; }

        public bool Tick(float dt)
        {
            _life += dt;
            if (_boss > 0)
            {
                _boss -= dt; _bossNext -= dt; if (_bossNext <= 0) { _bossNext = Mathf.Lerp(0.12f, 0.42f, _boss / 4.2f); var p = _pos + Random.insideUnitCircle * _r * 0.9f; Fx.Play(Random.value < 0.4f ? "explosion_medium" : "explosion_small", p, 0, 1.2f, Random.Range(0.4f, 2)); Fx.Shake(0.25f, p); AudioDirector.Play("explosion_small", p); }
                _b.localPosition = Random.insideUnitCircle * 0.07f; if (_boss <= 0) { for (int i = 0; i < 5; i++) Fx.Play("explosion_large", _pos + Proj.Dir(i * 72) * _r * 0.6f, 0, 1.5f, 0.5f); Blow(_r); Fx.Shake(1, _pos); Settle(); Put(); } return true;
            }
            if (_air)
            {
                _vz -= 9 * dt; _z += _vz * dt; _pos += _vel * dt; _rot += _spin * dt; _smoke -= dt; if (_smoke <= 0) { _smoke = 0.06f; Fx.Play("damage_smoke", _pos, 0, _r, _z); }
                if (_z <= 0) { _z = 0; _air = false; _rot = 0; bool wet = World.I != null && World.I.Map.DepthAt(_pos) > 0.4f; if (wet) { Fx.Play("splash_big", _pos, 0, _r * 1.3f); AudioDirector.Play("splash_big", _pos); Put(); return false; } Blow(_r); Settle(); }
                Put(); return true;
            }
            Sea(); if (_hasTurret && _tz > -0.5f)
            {
                _tvz -= 13 * dt; _tz += _tvz * dt; _tg += _tv * dt; var t = _turret.transform; if (_tz <= 0) { _tz = -1; _turret.sortingLayerName = Layers.World; _turret.sortingOrder = Layers.SortY(_pos.y + _tg.y, -1); Fx.Play("dust_land", _pos + _tg, 0, 0.8f); AudioDirector.Play("land_thud", _pos + _tg, 0.6f); }
                t.localPosition = new Vector3(_tg.x, _tg.y + Mathf.Max(0, _tz) * Proj.HeightToY, 0); t.localRotation = Quaternion.Euler(0, 0, t.localEulerAngles.z + (_tz > 0 ? _tspin * dt : 0));
            }
            if (_smokeLeft > 0) { _smokeLeft -= dt; _smoke -= dt; if (_smoke <= 0 && InView()) { _smoke = 0.28f; Fx.Play(_life < 7 && Random.value < 0.4f ? "wreck_fire" : "wreck_smoke", _pos + Random.insideUnitCircle * _r * 0.35f, 0, Mathf.Clamp(_r, 0.6f, 2.2f), 0.5f); } }
            if (_fade >= 0) { _fade -= dt * 0.4f; var c = _body.color; c.a = Mathf.Clamp01(_fade); _body.color = c; if (_turret != null) { var tc = _turret.color; tc.a = c.a; _turret.color = tc; } if (_shadow.enabled) _shadow.color = new Color(1, 1, 1, c.a); if (_fade <= 0) return false; }
            return true;
        }
        bool InView() { if (CameraRig.I == null) return true; var v = CameraRig.I.View; return _pos.x > v.xMin - 3 && _pos.x < v.xMax + 3 && _pos.y > v.yMin - 4 && _pos.y < v.yMax + 2; }
    }
}
