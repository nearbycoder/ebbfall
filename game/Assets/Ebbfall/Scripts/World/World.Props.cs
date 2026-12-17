using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    public partial class World
    {
        static readonly int IdFocus = Shader.PropertyToID("_EbbFocus");
        readonly Dictionary<string, List<Prop>> _tagged = new Dictionary<string, List<Prop>>(); readonly List<Prop> _props = new List<Prop>(); readonly List<Prop> _lamps = new List<Prop>(), _soft = new List<Prop>();
        struct Fuse { public Vector2 At; public float Left; public Unit By; } readonly List<Fuse> _fuses = new List<Fuse>(); bool _navDirty; float _softTick;
        /// <summary>Every standing prop on the map.</summary>
        public IReadOnlyList<Prop> AllProps => _props;

        public Prop SpawnProp(string id, Vector2 pos, float rot = 0, string tag = null, int variant = -1)
        {
            var go = new GameObject("prop_" + id); go.transform.SetParent(PropRoot, false);
            var p = go.AddComponent<Prop>(); p.Init(id, pos, rot, variant); p.Tag = tag; _props.Add(p); if (p.HasLamp) _lamps.Add(p); if (p.Crushable) _soft.Add(p); PropsChanged();
            if (!string.IsNullOrEmpty(tag)) { if (!_tagged.TryGetValue(tag, out var l)) _tagged[tag] = l = new List<Prop>(); l.Add(p); }
            return p;
        }
        static readonly List<Prop> None = new List<Prop>();
        public List<Prop> Tagged(string tag) => _tagged.TryGetValue(tag, out var l) ? l : None;

        /// <summary>The solid prop covering a point, or null.</summary>
        public Prop PropAt(Vector2 p, float margin = 0) { Prop best = null; float bd = margin; foreach (var q in _props) { if (Mathf.Abs(q.Position.x - p.x) > q.Reach + margin || Mathf.Abs(q.Position.y - p.y) > q.Reach + margin) continue; float d = q.DistanceTo(p); if (d <= bd) { bd = d; best = q; if (d <= 0) break; } } return best; }
        /// <summary>The breakable prop a player means when pointing at p: the drawn thing, not only the ground it stands on. The nearest to the pointer wins.</summary>
        public Prop PropSeen(Vector2 p)
        {
            Prop best = null; float bd = 1e9f; foreach (var q in _props) { if (q.Destroyed || q.Hp <= 0 || q.Crushable || Mathf.Abs(q.Position.x - p.x) > q.Reach + 1 || Mathf.Abs(q.Position.y - p.y) > q.Reach + 7) continue; float d = q.DistanceSeen(p); if (d < 0.3f && d + (q.Position - p).magnitude * 0.05f < bd) { bd = d + (q.Position - p).magnitude * 0.05f; best = q; } } return best;
        }
        /// <summary>One hit on whatever scenery stands at d.Point. Returns the prop that took it.</summary>
        public Prop HitProp(DamageInfo d, float margin = 0.6f) { var p = PropAt(d.Point, margin); if (p != null) p.TakeDamage(d); return p; }
        /// <summary>Blast damage to scenery, measured to the edge of each footprint.</summary>
        public void SplashProps(Vector2 at, float radius, float amount, DamageKind kind, Unit source)
        {
            for (int i = _props.Count - 1; i >= 0; i--)
            {
                if (i >= _props.Count) continue; var p = _props[i]; if (Mathf.Abs(p.Position.x - at.x) > radius + p.Reach || Mathf.Abs(p.Position.y - at.y) > radius + p.Reach) continue; float d = p.DistanceTo(at); if (d > radius) continue;
                p.TakeDamage(new DamageInfo { Amount = amount * Mathf.Lerp(1, 0.45f, d / Mathf.Max(0.1f, radius)), Kind = kind, Source = source, Point = at, Direction = (p.Position - at).normalized });
            }
        }
        /// <summary>A smoke screen from the mission script: draws it and blocks sight through it.</summary>
        public void AddSmoke(Vector2 at, float radius, float seconds) { Nav.AddSmoke(at, radius, seconds); Fx.Play("smoke_pop", at, 0, radius / 4); Fx.Loop("smoke_screen", at, radius / 4, Mathf.Max(1, seconds - 1.5f)); }

        internal void PropsChanged() { _navDirty = true; _minimap?.MarkPropsDirty(); }
        internal void Forget(Prop p) { _props.Remove(p); _lamps.Remove(p); _soft.Remove(p); if (p.Tag != null && _tagged.TryGetValue(p.Tag, out var l)) l.Remove(p); }
        /// <summary>Barrels go up one after another, not all in the same frame.</summary>
        internal void LightFuse(Vector2 at, float delay, Unit by) => _fuses.Add(new Fuse { At = at, Left = delay, By = by });

        void TickProps()
        {
            float dt = Time.deltaTime; if (_navDirty) { _navDirty = false; Nav.Rebuild(); }
            var rig = SquadController.I != null ? SquadController.I.Active : null; Shader.SetGlobalVector(IdFocus, rig != null && rig.Alive && !rig.IsAir ? new Vector4(rig.Position.x, rig.Position.y + 0.4f, rig.Position.y, 2.2f + rig.Def.Radius) : Vector4.zero);
            for (int i = _fuses.Count - 1; i >= 0; i--) { var f = _fuses[i]; if ((f.Left -= dt) > 0) { _fuses[i] = f; continue; } _fuses.RemoveAt(i); Detonate(f.At, f.By); }
            if ((_softTick -= dt) <= 0)
            {
                _softTick = 0.08f; for (int i = _soft.Count - 1; i >= 0; i--) { var p = _soft[i]; foreach (var u in Unit.All) { if (u.IsAir || u.Height > 0.5f || u.Velocity.sqrMagnitude < 1) continue; float r = u.Def.Radius * 0.8f; if ((u.Pos - p.Position).sqrMagnitude < r * r) { p.TakeDamage(new DamageInfo { Amount = 999, Kind = DamageKind.Ram, Source = u, Point = u.Pos, Direction = u.Velocity.normalized }); break; } } }
                if (WaterMoving || _surge > 0.02f) for (int i = _props.Count - 1; i >= 0; i--) if (_props[i].Lightness > 0) _props[i].TryFloat(Map);
                float night = _ambience != null ? _ambience.Night01 : 0; for (int i = 0; i < _lamps.Count; i++) _lamps[i].SetLamps(night);
            }
            for (int i = 0; i < _props.Count; i++) _props[i].Tick(dt);
        }

        const float BarrelRadius = 2.7f, BarrelDamage = 60;
        void Detonate(Vector2 at, Unit by)
        {
            Fx.Play("explosion_medium", at, 0, 1.05f, 0.4f); Fx.Loop("fire_loop", at, 0.8f, 5); AudioDirector.Play("explosion_medium", at); SplashProps(at, BarrelRadius, 70, DamageKind.Explosive, by);
            var all = Unit.All; for (int i = all.Count - 1; i >= 0; i--)
            {
                if (i >= all.Count) continue; var u = all[i]; if (u.IsAir && u.Height > 1.5f) continue; float d = Vector2.Distance(u.Pos, at) - u.Def.Radius; if (d > BarrelRadius) continue;
                u.TakeDamage(new DamageInfo { Amount = BarrelDamage * Mathf.Lerp(1, 0.35f, Mathf.Clamp01(d / BarrelRadius)), Kind = DamageKind.Explosive, Source = by, Point = at, Direction = (u.Pos - at).normalized });
            }
        }
    }

    /// <summary>Scenery: wrecks, buildings, rocks. May be solid, may be destructible, may change art state.</summary>
    public class Prop : MonoBehaviour, IFloater
    {
        public string Id, Tag; public Vector2 Position; public float Rotation;
        public float Hp = 0; public bool Destroyed;
        public System.Action<Prop> OnDestroyed;
        /// <summary>Current art state ("ruin", "open", "off", "float") or null for the plain look.</summary>
        public string State { get; private set; }
        /// <summary>How far the footprint reaches from the pivot.</summary>
        public float Reach { get; private set; }
        public bool HasLamp => _lampDef != null; public bool Crushable => _art.Crushable;
        public float Height => _art.Height; public bool Explosive => _art.Explodes;

        PropArt _art; string _variant = ""; MeshRenderer _body, _shadow; MeshFilter _bodyMesh; Rect[] _solid = new Rect[0]; readonly List<int> _cells = new List<int>(); byte _tall;
        float _shake, _hurt; Vector2 _shakeDir; PropLamp[] _lampDef; Light2D[] _lamps; float _lampSeed;

        public void Init(string id, Vector2 pos, float rot, int variant)
        {
            Id = id; Position = pos; Rotation = rot; _art = PropArt.Get(id); Hp = _art.Hp; transform.position = pos;
            int n = _art.Variants, v = variant >= 0 ? variant % n : Mathf.FloorToInt(Mathf.Repeat(rot * 7.31f + pos.x * 3.7f + pos.y * 11.3f, 997)) % n; _variant = v > 0 ? (v + 1).ToString() : "";
            _body = Part("body"); _bodyMesh = _body.GetComponent<MeshFilter>(); _lampDef = PropLamp.For(id); _lampSeed = Mathf.Repeat(pos.x * 1.7f + pos.y, 10);
            if (_art.Flat) { transform.rotation = Quaternion.Euler(0, 0, rot); _body.sortingLayerName = _art.Platform ? Layers.Shadow : Layers.Decal; _body.sortingOrder = _art.Platform ? -20000 : 200; if (_art.Platform) transform.rotation = Quaternion.identity; }
            else { _body.sortingLayerName = Layers.World; _body.sortingOrder = Layers.SortY(pos.y); _shadow = Part("shadow"); _shadow.sortingLayerName = Layers.Shadow; _shadow.sortingOrder = 0; }
            Show(); Stamp(); Lightness = Buoyant.TryGetValue(id, out var lt) && !_art.Flat ? lt : 0; _moored = Lightness > 0 && World.I != null && World.I.Map.DepthAt(pos) > 0.15f;
        }
        MeshRenderer Part(string name) { var go = new GameObject(name); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>(); var r = go.AddComponent<MeshRenderer>(); r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; return r; }
        void Show()
        {
            var look = _art.Picture(State != null ? "_" + State : _variant); _bodyMesh.sharedMesh = look.Mesh; _body.sharedMaterial = _beckons && !Destroyed ? look.Bright() : look.Body;
            if (_shadow != null) { _shadow.enabled = look.HasShadow; if (look.HasShadow) { _shadow.GetComponent<MeshFilter>().sharedMesh = look.Mesh; _shadow.sharedMaterial = look.Shadow; } }
        }

        // ---- footprint: cells covered by about a third or more are closed to ground and hover traffic
        void Stamp()
        {
            Unstamp(); _solid = Destroyed && State == null ? new Rect[0] : _art.SolidFor(State); Reach = 0.4f; foreach (var r in _solid) Reach = Mathf.Max(Reach, Mathf.Max(Mathf.Max(-r.xMin, r.xMax), Mathf.Max(-r.yMin, r.yMax)));
            // A drum stands below the height guns fire at, yet nobody who shoots at one expects to miss: rounds treat it as tall as a rig.
            var w = World.I; if (w == null || _solid.Length == 0) return; var map = _on = w.Map; _tall = (byte)Mathf.Clamp(Mathf.RoundToInt(Mathf.Min(State == "ruin" ? _art.Height * 0.4f : _art.Explodes ? Mathf.Max(1.25f, _art.Height) : _art.Height, 6) * 4), 1, 255);
            foreach (var r in _solid)
            {
                int x0 = Mathf.FloorToInt(Position.x + r.xMin), x1 = Mathf.FloorToInt(Position.x + r.xMax), y0 = Mathf.FloorToInt(Position.y + r.yMin), y1 = Mathf.FloorToInt(Position.y + r.yMax); bool any = false;
                for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { if (Cover(r, x, y) < 0.34f) continue; any = true; Close(map, x, y); }
                if (!any) Close(map, Mathf.FloorToInt(Position.x + r.center.x), Mathf.FloorToInt(Position.y + r.center.y));
            }
        }
        float Cover(Rect r, int cx, int cy)
        {
            const int N = 4; int hit = 0; for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float x = cx + (i + 0.5f) / N - Position.x, y = cy + (j + 0.5f) / N - Position.y; if (_art.Round > 0 && State == null ? x * x + y * y <= _art.Round * _art.Round : x >= r.xMin && x <= r.xMax && y >= r.yMin && y <= r.yMax) hit++; } return hit / (float)(N * N);
        }
        void Close(MapData m, int x, int y) { if (!m.InBounds(x, y)) return; int i = y * m.W + x; if (_cells.Contains(i)) return; _cells.Add(i); if (m.Blocked[i] < 255) m.Blocked[i]++; if (m.Tall[i] < _tall) m.Tall[i] = _tall; }
        /// <summary>Opens the cells again, on the map they were closed on: a prop can outlive its world by a frame.</summary>
        void Unstamp() { var m = _on; if (m == null || _cells.Count == 0) { _cells.Clear(); return; } foreach (int i in _cells) { if (m.Blocked[i] > 0) m.Blocked[i]--; if (m.Blocked[i] == 0) m.Tall[i] = 0; } _cells.Clear(); }
        MapData _on;
        /// <summary>Distance from a point to the footprint, 0 inside.</summary>
        public float DistanceTo(Vector2 p)
        {
            p -= Position; if (_solid.Length == 0) return Mathf.Max(0, p.magnitude - 0.35f); if (_art.Round > 0 && State == null) return Mathf.Max(0, p.magnitude - _art.Round); float best = 1e9f;
            foreach (var r in _solid) { float dx = Mathf.Max(0, Mathf.Max(r.xMin - p.x, p.x - r.xMax)), dy = Mathf.Max(0, Mathf.Max(r.yMin - p.y, p.y - r.yMax)); best = Mathf.Min(best, dx * dx + dy * dy); } return Mathf.Sqrt(best);
        }

        /// <summary>The mission stands still until this falls, so a shell that is aimed at it passes over any wreck that leans across it. Only high ground is in the way.</summary>
        public bool Owed;
        bool _beckons;
        /// <summary>The mission asks for it: the stick and the thumb find it as easily as a fuel drum.</summary>
        public bool Beckoning => _beckons;
        /// <summary>Make it catch the light now and then, so nobody has to guess which heap of iron the mission means.</summary>
        public void Beckon(bool on = true) { if (_beckons == on || Destroyed) return; _beckons = on; Look(); }
        /// <summary>The point of the footprint closest to p.</summary>
        public Vector2 Nearest(Vector2 p)
        {
            if (_solid.Length == 0) return Position; Vector2 q = p - Position; if (_art.Round > 0 && State == null) return Position + Vector2.ClampMagnitude(q, _art.Round * 0.5f); Vector2 best = Vector2.zero; float bd = 1e9f;
            foreach (var r in _solid) { var c = new Vector2(Mathf.Clamp(q.x, r.xMin + r.width * 0.15f, r.xMax - r.width * 0.15f), Mathf.Clamp(q.y, r.yMin + r.height * 0.15f, r.yMax - r.height * 0.15f)); float d = (c - q).sqrMagnitude; if (d < bd) { bd = d; best = c; } } return Position + best;
        }
        /// <summary>Distance from p to the thing as it is drawn: its footprint and everything standing on it.</summary>
        public float DistanceSeen(Vector2 p) { float up = _art.Flat ? 0 : _art.Height * Proj.HeightToY, floor = Nearest(p).y; return DistanceTo(new Vector2(p.x, p.y <= floor ? p.y : Mathf.Max(floor, p.y - up))); }

        /// <summary>Damage from projectiles and splash. Indestructible props ignore it.</summary>
        public void TakeDamage(DamageInfo d)
        {
            if (Destroyed || _art.Hp <= 0 || d.Amount <= 0) return; float k = d.Kind == DamageKind.Arc ? 0.4f : d.Kind == DamageKind.Bullet ? 0.7f : 1; Hp -= d.Amount * k; _shake = Mathf.Min(1, _shake + 0.25f + d.Amount * 0.01f); _shakeDir = d.Direction.sqrMagnitude > 0.01f ? d.Direction : Vector2.right;
            if (d.Source != null && d.Source.IsPlayerControlled && !Crushable) GameEvents.RaisePropDamaged(this, d, Hp <= 0); if (Hp <= 0) { Break(d); return; }
            if (Hp < _art.Hp * 0.35f && _art.Hp >= 150 && _hurt <= 0) { _hurt = 1; Fx.Loop("smolder", Position + new Vector2(0, 0.2f), Mathf.Clamp(Reach * 0.6f, 0.6f, 2), 60, null, _art.Height * 0.6f); }
        }
        void Break(DamageInfo d)
        {
            Destroyed = true; Hp = 0; _shake = 0; transform.position = Position; var w = World.I; float s = Mathf.Clamp(Reach, 0.5f, 4.5f), z = Mathf.Min(1.5f, _art.Height * 0.4f); if (w != null) Fx.StopLoops(Position + new Vector2(0, 0.2f), 0.5f);
            if (_art.Explodes && w != null) w.LightFuse(Position, Random.Range(0.04f, 0.16f), d.Source); else if (!_art.Flat) { BreakFx(d, s, z); if (s > 1.2f) Fx.Shake(0.08f * s, Position); AudioDirector.Play(Id.StartsWith("auth") ? "impact_ceramic" : "impact_dirt", Position); if (s > 1.4f) { AudioDirector.Play("ram", Position); AudioDirector.Play("explosion_small", Position, 0.6f); } }
            bool ruin = _art.States.Contains("ruin"); State = ruin ? "ruin" : null; if (ruin) Show(); Stamp(); if (_lamps != null) foreach (var l in _lamps) l.enabled = false; _lampDef = null;
            if (w != null) { w.PropsChanged(); if (!ruin) w.Forget(this); }
            OnDestroyed?.Invoke(this); if (!ruin) Destroy(gameObject);
        }
        void BreakFx(DamageInfo d, float s, float z)
        {
            string id = Id; bool stone = id.StartsWith("rock") || id.StartsWith("coral") || id.StartsWith("salt") || id.StartsWith("sand") || id.StartsWith("shell"), white = id.StartsWith("auth") || id.StartsWith("control"), small = s < 1.1f;
            Fx.Play("dust_land", Position, 0, Mathf.Clamp(s * 0.8f, 0.5f, 2.4f)); if (Crumble(d, stone ? DebrisKind.Stone : white ? DebrisKind.Enamel : id.StartsWith("wreck") || id == "barrel" || id == "lamp_post" || id == "radio_mast" ? DebrisKind.Steel : DebrisKind.Wood)) { if (!small) Fx.Play(white ? "explosion_medium" : "collapse", Position, 0, Mathf.Min(1.6f, s * 0.8f), z * 0.5f); return; } if (small) { Fx.Play(stone ? "debris_stone" : white ? "debris_ceramic" : "debris_wood", Position, 0, s * 0.7f, z); return; }
            int n = Mathf.CeilToInt(s); for (int i = 0; i < n; i++) { Vector2 p = Position; if (_solid.Length > 0) { var r = _solid[i % _solid.Length]; p += new Vector2(Random.Range(r.xMin, r.xMax), Random.Range(r.yMin, r.yMax)) * 0.7f; } Fx.Play(stone ? "debris_stone" : white ? "debris_ceramic" : "debris_wood", p, 0, 0.9f, z); Fx.Play(white && i == 0 ? "explosion_medium" : "collapse", p, 0, 0.9f, z * 0.5f); }
        }

        /// <summary>Break the picture itself into pieces that fall from where they stood.</summary>
        bool Crumble(DamageInfo d, DebrisKind kind)
        {
            var f = DebrisField.I; var pic = _body.sharedMaterial != null ? _body.sharedMaterial.mainTexture : null; if (f == null || pic == null || _art.Missing) return false; var local = new Rect(-_art.W / 2, _art.Lift - _art.H / 2, _art.W, _art.H); Rect foot = new Rect(-0.4f, -0.2f, 0.8f, 0.4f);
            if (_solid.Length > 0) { foot = _solid[0]; foreach (var r in _solid) foot = Rect.MinMaxRect(Mathf.Min(foot.xMin, r.xMin), Mathf.Min(foot.yMin, r.yMin), Mathf.Max(foot.xMax, r.xMax), Mathf.Max(foot.yMax, r.yMax)); }
            return f.Building(pic, local, foot, _art.Height, Position, kind, d.Direction * Mathf.Clamp(d.Amount * 0.02f, 0.6f, 2.4f));
        }

        // ---- carried by the sea
        static readonly Dictionary<string, float> Buoyant = new Dictionary<string, float> { ["barrel"] = 1, ["boat_small"] = 0.8f, ["wreck_rowboat"] = 0.7f, ["driftwood"] = 0.9f, ["crates"] = 0.8f, ["auth_crate"] = 0.7f, ["tyre_stack"] = 0.6f, ["net_rack"] = 0.5f, ["sandbags"] = 0 };
        bool _adrift, _moored; public Vector2 Place => Position; public float Girth => _art.Round > 0 ? _art.Round : Mathf.Clamp(Reach * 0.85f, 0.35f, 1.6f); public bool Gone => Destroyed || _body == null; public float Lightness { get; private set; }
        /// <summary>Small loose scenery floats off when the water gets deep enough. Anything the mission has tagged stays where the mission put it.</summary>
        internal void TryFloat(MapData map)
        {
            if (_adrift || _moored || Destroyed || Tag != null || Lightness <= 0 || map.DepthAt(Position) < 0.32f || DebrisField.I == null || !DebrisField.I.Adopt(this)) return; _adrift = true; Unstamp(); World.I.PropsChanged(); Look();
        }
        void IFloater.Carry(Vector2 at, float sway, float lift) { Position = at; transform.SetPositionAndRotation(new Vector3(at.x, at.y + lift * Proj.HeightToY, 0), Quaternion.Euler(0, 0, sway)); _body.sortingOrder = Layers.SortY(at.y); }
        void IFloater.PutDown(Vector2 at) { _adrift = false; Position = at; transform.SetPositionAndRotation(at, Quaternion.identity); Look(); Stamp(); World.I.PropsChanged(); }
        void Look() { var look = _art.Picture(State != null ? "_" + State : _variant); _body.sharedMaterial = _adrift ? look.Afloat() : _beckons ? look.Bright() : look.Body; if (_shadow != null) _shadow.enabled = look.HasShadow && !_adrift; }

        /// <summary>Swap to an alternative art state if the prop has one ("off", "open", "ruin", "float").</summary>
        public void SetState(string state)
        {
            if (string.IsNullOrEmpty(state) || state == "default" || state == "on") state = null; if (state != null && !_art.States.Contains(state)) return; if (state == State) return; State = state; Show(); Stamp(); if (World.I != null) World.I.PropsChanged();
            if (_lamps != null && state != null) foreach (var l in _lamps) l.enabled = false;
        }
        /// <summary>Move a prop during the mission: the floating ferry, a swinging gate. Its footprint follows when `settle` is true.</summary>
        public void MoveTo(Vector2 p, bool settle = true) { Position = p; transform.position = p; if (_body.sortingLayerName == Layers.World) _body.sortingOrder = Layers.SortY(p.y); if (settle) { Stamp(); if (World.I != null) World.I.PropsChanged(); } }

        internal void Tick(float dt)
        {
            if (_shake > 0) { _shake = Mathf.Max(0, _shake - dt * 4); float a = Mathf.Sin(Time.time * 70) * _shake * _shake * 0.09f; _body.transform.localPosition = _shakeDir * a; }
            else if (State == "float" || _moored) _body.transform.localPosition = new Vector3(0, Mathf.Sin(Time.time * 0.9f + _lampSeed) * 0.07f, 0);
        }

        // ---- lamps and lit windows after dark
        internal void SetLamps(float night)
        {
            if (_lampDef == null || State == "off" || State == "ruin") return; bool on = night > 0.22f; if (!on && _lamps == null) return;
            if (_lamps == null)
            {
                _lamps = new Light2D[_lampDef.Length]; for (int i = 0; i < _lamps.Length; i++) { var d = _lampDef[i]; var l = new GameObject("lamp").AddComponent<Light2D>(); l.transform.SetParent(transform, false); l.transform.localPosition = d.At; l.lightType = Light2D.LightType.Point; l.pointLightInnerAngle = d.Cone; l.pointLightOuterAngle = d.Cone < 360 ? d.Cone * 1.6f : 360; l.transform.localRotation = Quaternion.Euler(0, 0, d.Aim - 90); l.pointLightInnerRadius = 0.2f; l.pointLightOuterRadius = d.Radius; l.falloffIntensity = 0.7f; l.color = d.Color; l.shadowsEnabled = false; _lamps[i] = l; }
            }
            for (int i = 0; i < _lamps.Length; i++) { var d = _lampDef[i]; _lamps[i].enabled = on; if (on) _lamps[i].intensity = d.Intensity * Mathf.Clamp01(night * 1.4f) * (1 + (d.Flicker > 0 ? (Mathf.PerlinNoise(Time.time * 3.1f, _lampSeed + i * 7) - 0.5f) * d.Flicker : 0)); }
        }
        /// <summary>However it went, the ground is free again. This runs at the end of the frame, so the paths are asked to look once more.</summary>
        void OnDestroy() { if (_cells.Count == 0) return; Unstamp(); if (World.I != null && World.I.Map == _on) World.I.PropsChanged(); }
    }

    /// <summary>Where scenery gives light at night, in prop space (x right, y up the picture).</summary>
    class PropLamp
    {
        public Vector2 At; public Color Color; public float Radius, Intensity, Flicker, Cone = 360, Aim;
        static readonly Color Warm = new Color(1, 0.68f, 0.36f), Cold = new Color(0.72f, 0.86f, 1), Tide = new Color(0.4f, 1, 0.85f);
        static PropLamp L(float x, float y, Color c, float r, float k, float flicker = 0.12f, float cone = 360, float aim = 270) => new PropLamp { At = new Vector2(x, y), Color = c, Radius = r, Intensity = k, Flicker = flicker, Cone = cone, Aim = aim };
        static readonly Dictionary<string, PropLamp[]> All = new Dictionary<string, PropLamp[]>
        {
            ["lamp_post"] = new[] { L(0.72f, 0.1f, Warm, 6.5f, 1.25f, 0.06f) },
            ["shack_a"] = new[] { L(-0.2f, -1.4f, Warm, 4.2f, 0.9f) }, ["shack_b"] = new[] { L(-0.2f, -1.3f, Warm, 4.2f, 0.9f) }, ["shack_c"] = new[] { L(0.2f, -1.3f, Warm, 4.4f, 0.9f) },
            ["stilt_house_a"] = new[] { L(0, -1.6f, Warm, 5, 0.95f) }, ["stilt_house_b"] = new[] { L(0, -1.6f, Warm, 5, 0.95f) }, ["stilt_house_c"] = new[] { L(0, -1.6f, Warm, 5, 0.95f) },
            ["pump_house"] = new[] { L(0.2f, -1.2f, Warm, 5.5f, 0.95f) }, ["market_awning"] = new[] { L(0, -1.1f, Warm, 4.6f, 0.9f) },
            ["auth_office"] = new[] { L(-1.5f, -1.9f, Cold, 5, 0.9f, 0.03f), L(1.8f, -1.9f, Cold, 5, 0.9f, 0.03f) }, ["auth_bunker"] = new[] { L(0, -2, Cold, 5, 0.8f, 0.03f) }, ["auth_toll_booth"] = new[] { L(-2.2f, -1, Cold, 4.5f, 0.9f, 0.03f) },
            ["auth_floodlight"] = new[] { L(0.05f, 3.0f, Cold, 16, 1.7f, 0.02f, 46) }, ["auth_substation"] = new[] { L(0.2f, -2.5f, Cold, 5.5f, 0.8f, 0.03f), L(2.6f, 1.1f, Cold, 4, 0.8f, 0.4f) }, ["control_house"] = new[] { L(-1.6f, -2.3f, Cold, 6, 1, 0.03f), L(1.8f, -2.3f, Cold, 6, 1, 0.03f) },
            ["survey_station"] = new[] { L(-2.1f, -1.7f, Cold, 5.5f, 0.8f, 0.3f), L(2.2f, -1.5f, Cold, 5, 0.7f, 0.1f) }, ["survey_dome"] = new[] { L(0, 0.6f, Tide, 6.5f, 0.75f, 0.1f) }, ["condenser"] = new[] { L(0.7f, -0.4f, Tide, 4.2f, 0.85f, 0.2f) }, ["ferry_constancy"] = new[] { L(-8, -4.5f, Warm, 7, 0.9f), L(0, -4.8f, Warm, 7, 0.9f), L(8, -4.5f, Warm, 7, 0.9f) },
        };
        /// <summary>The bulb itself, for lamps on poles: position in prop space, radius, 1 warm or 2 cold.</summary>
        public static Vector4 Head(string id) => id == "lamp_post" ? new Vector4(0.75f, 1.95f, 0.5f, 1) : id == "auth_floodlight" ? new Vector4(0.05f, 3.1f, 0.8f, 2) : Vector4.zero;
        public static PropLamp[] For(string id) => All.TryGetValue(id, out var l) ? l : null;
    }
}
