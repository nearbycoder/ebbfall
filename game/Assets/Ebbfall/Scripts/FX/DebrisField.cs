using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using Unity.Collections;
using Unity.U2D.Physics;
using UnityEngine;
using UnityEngine.Rendering;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    public enum DebrisKind : byte { Steel, Enamel, Wood, Stone }

    /// <summary>
    /// Machines and buildings breaking into real pieces. The picture of whatever died is cut up by PhysicsDestructor, every cut becomes a rigid body in a
    /// private PhysicsCore2D world seen from above, and height, tumbling and floating are added on top. Pieces that come to rest stop costing anything:
    /// their bodies sleep and their mesh is left alone until something drives over them, the sea lifts them or they fade.
    /// The shapes of the effects around them are in FxSystem; this file only knows about solid things.
    /// </summary>
    [DefaultExecutionOrder(900)]
    public partial class DebrisField : MonoBehaviour
    {
        public static DebrisField I { get; private set; }
        /// <summary>False where the physics module cannot run. Everything then falls back to the plain shards of FxSystem.</summary>
        public static bool Works { get; private set; } = Array.IndexOf(Environment.GetCommandLineArgs(), "-nodebris") < 0;

        const int Cap = 300, V = 8, MaxBatches = 14; const float Gravity = 15;
        enum Step : byte { Free, Air, Ground, Rest, Float, Sink }
        struct Piece
        {
            public PhysicsBody Body; public PhysicsShape Shape; public Vector2 P; public float Rot, Z, Vz, Tilt, TiltV, Axis, Age, Life, Fade, R, Bend; public byte N, Batch, Roll; public float Head, Lean, Dist; public DebrisKind Kind; public Step S; public Color32 Tint;
        }
        readonly Piece[] _p = new Piece[Cap]; readonly Vector2[] _shape = new Vector2[Cap * V], _uv = new Vector2[Cap * V]; int _live, _next;
        class Sheet { public Mesh M; public MeshRenderer R; public int V, I; } class Batch { public Texture Tex; public Material Mat; public Sheet Low, Air; public int Live; public bool Dirty; }
        readonly List<Batch> _batches = new List<Batch>(); [StructLayout(LayoutKind.Sequential)] struct Vert { public Vector3 Pos; public Color32 Tint; public Vector4 Uv; }
        readonly Vert[] _v = new Vert[Cap * (V + 1) * 3]; readonly ushort[] _ix = new ushort[Cap * V * 3 * 3];
        PhysicsWorld _world; PhysicsBodyDefinition _bodyDef; PhysicsShapeDefinition _shapeDef; float _scan; int _clinks; float _clinkTime;
        static readonly PhysicsMask Scrap = new PhysicsMask(0), Machines = new PhysicsMask(1), Big = new PhysicsMask(2), Nothing = PhysicsMask.None, LooseHits = new PhysicsMask(1, 2), AllHits = new PhysicsMask(0, 1, 2);
        static readonly Vector2 SunGround = new Vector2(0.72f, -0.69f) * 0.9f; static readonly Vector3 SunDir = new Vector3(-0.65f, 0.62f, 1).normalized;

        public static void Create(Transform parent)
        {
            if (!Works) return;
            try { var f = new GameObject("Debris").AddComponent<DebrisField>(); f.transform.SetParent(parent, false); f.Open(); I = f; }
            catch (Exception e) { Works = false; Debug.LogWarning("Debris physics is not available here, using plain shards: " + e.Message); }
        }
        void Open()
        {
            var d = PhysicsWorldDefinition.defaultDefinition; d.gravity = Vector2.zero; d.simulationType = PhysicsWorld.SimulationType.Script; d.simulationWorkers = 1; d.simulationSubSteps = 3; d.autoBodyUpdateCallbacks = false; _world = PhysicsWorld.Create(d);
            if (!_world.isValid) throw new InvalidOperationException("no world");
            _bodyDef = PhysicsBodyDefinition.defaultDefinition; _bodyDef.type = PhysicsBody.BodyType.Dynamic; _bodyDef.gravityScale = 0; _bodyDef.linearDamping = 0.25f; _bodyDef.angularDamping = 0.2f; _bodyDef.sleepThreshold = 0.12f; _bodyDef.fastCollisionsAllowed = false;
            _shapeDef = PhysicsShapeDefinition.defaultDefinition; _shapeDef.contactFilter = new PhysicsShape.ContactFilter { categories = Scrap, contacts = Nothing }; var m = _shapeDef.surfaceMaterial; m.friction = 0.5f; m.bounciness = 0.25f; _shapeDef.surfaceMaterial = m;
        }
        void OnDestroy() { if (_world.isValid) _world.Destroy(); foreach (var b in _batches) { Destroy(b.Low.M); Destroy(b.Air.M); Destroy(b.Mat); } if (I == this) I = null; }

        /// <summary>Pieces on the field and how many of them are moving, for tests.</summary>
        public static string Stats { get { if (I == null) return "off"; int a = 0; foreach (var p in I._p) if (p.S == Step.Air || p.S == Step.Ground || p.S == Step.Float) a++; return I._live + " pieces, " + a + " moving, " + I._afloat.Count + " afloat"; } }
        static int Budget => FxSystem.Grade >= 2 ? Cap : FxSystem.Grade == 1 ? 170 : 80;

        // ---- breaking things
        static readonly Vector2[] _ring = new Vector2[V];
        /// <summary>
        /// Cut part of a picture into pieces and throw them. `local` is the picture's rectangle round `at`, `cut` the part of it that breaks (an oval, or the whole box when `standing`:
        /// a wall whose upper half is really higher up and has to fall).
        /// </summary>
        public int Shatter(Texture tex, Rect uv, Rect local, Rect cut, Vector2 at, float height, int count, DebrisKind kind, Vector2 push, float power, bool standing, float soot = 0.8f, float angle = 0)
        {
            if (tex == null || count < 1 || FxSystem.OutOfSight(at, 10)) return 0; int b = BatchFor(tex, kind, new Vector2(local.width / uv.width, local.height / uv.height)); if (b < 0) return 0; count = Mathf.Max(2, Mathf.RoundToInt(count * (FxSystem.Grade >= 2 ? 1 : FxSystem.Grade == 1 ? 0.7f : 0.4f)));
            Vector2 c = cut.center, h = cut.size * 0.5f; int corners = standing ? 4 : V;
            if (standing) { _ring[0] = cut.min; _ring[1] = new Vector2(cut.xMax, cut.yMin); _ring[2] = cut.max; _ring[3] = new Vector2(cut.xMin, cut.yMax); } else for (int i = 0; i < V; i++) { float a = (i + 0.5f) / V * Mathf.PI * 2; _ring[i] = c + new Vector2(Mathf.Cos(a) * h.x, Mathf.Sin(a) * h.y) * 1.06f; }
            var whole = PolygonGeometry.Create(new ReadOnlySpan<Vector2>(_ring, 0, corners), 0); if (!whole.isValid) return 0;
            Span<Vector2> seeds = stackalloc Vector2[count]; float planks = standing && kind == DebrisKind.Wood ? 3.4f : standing && kind == DebrisKind.Steel ? 2 : 1; int cols = Mathf.Clamp(Mathf.RoundToInt(Mathf.Sqrt(count * planks * h.x / Mathf.Max(0.01f, h.y))), 1, count), rows = (count + cols - 1) / cols;      // walls come apart as boards and sheets
            // Plates part along their seams, so the cuts follow the machine's own axes and only then go astray.
            float loose = kind == DebrisKind.Stone ? 0.42f : 0.26f, ca = Mathf.Cos(angle), sa = Mathf.Sin(angle); for (int i = 0; i < count; i++) { float x = ((i % cols + 0.5f + Random.Range(-loose, loose)) / cols - 0.5f) * cut.width, y = ((i / cols + 0.5f + Random.Range(-loose, loose)) / rows - 0.5f) * cut.height; seeds[i] = c + new Vector2(x * ca - y * sa, x * sa + y * ca); }
            Span<PolygonGeometry> one = stackalloc PolygonGeometry[1]; one[0] = whole; int made = 0;
            using (var r = PhysicsDestructor.Fragment(new PhysicsDestructor.FragmentGeometry(new PhysicsTransform(Vector2.zero), one), seeds, Allocator.Temp))
            {
                var parts = r.brokenGeometry; for (int i = 0; i < parts.Length; i++)
                {
                    // A few big plates and many small ones: some of the first cuts break once more.
                    var part = parts[i]; if (Random.value < (planks > 1 ? 0.2f : 0.45f) && _live < Budget * 3 / 4) { one[0] = part; for (int k = 0; k < 3; k++) seeds[k % count] = Vector2.Lerp(part.centroid, part.vertices[Random.Range(0, part.count)], Random.Range(0.3f, 0.8f)); using var again = PhysicsDestructor.Fragment(new PhysicsDestructor.FragmentGeometry(new PhysicsTransform(Vector2.zero), one), seeds.Slice(0, Mathf.Min(3, count)), Allocator.Temp); var bits = again.brokenGeometry; if (bits.Length > 0) { for (int k = 0; k < bits.Length; k++) if (Throw(bits[k], b, uv, local, c, cut, at, height, kind, push, power, standing, soot)) made++; continue; } }
                    if (Throw(part, b, uv, local, c, cut, at, height, kind, push, power, standing, soot)) made++;
                }
            }
            return made;
        }

        bool Throw(PolygonGeometry g, int batch, Rect uv, Rect local, Vector2 middle, Rect cut, Vector2 at, float height, DebrisKind kind, Vector2 push, float power, bool standing, float soot)
        {
            int n = g.count; if (n < 3) return false; Vector2 c = g.centroid; float r = 0; for (int k = 0; k < n; k++) r = Mathf.Max(r, (g.vertices[k] - c).sqrMagnitude); r = Mathf.Sqrt(r); if (r < 0.07f) return false;
            int i = Slot(); if (i < 0) return false; ref Piece p = ref _p[i]; p = default; float z = standing ? Mathf.Max(0, c.y - cut.yMin) / Proj.HeightToY + height : height + Random.Range(0.15f, 0.8f);
            p.P = at + new Vector2(c.x, standing ? cut.yMin + 0.1f : c.y - z * Proj.HeightToY); p.Z = z; p.N = (byte)n; p.Batch = (byte)batch; p.Kind = kind; p.S = Step.Air; p.R = r; p.Bend = (kind == DebrisKind.Stone ? 0.14f : 0.30f) * Random.Range(-1f, 1f); p.Life = Random.Range(24f, 42f); p.Fade = 1; byte q = (byte)Mathf.Clamp(Random.Range(0.85f, Random.value < 0.3f ? 1.7f : 1.25f) * soot * 127, 0, 255); float warm = kind == DebrisKind.Enamel ? 0 : Random.Range(-0.10f, 0.10f); p.Tint = new Color32((byte)Mathf.Min(255, q * (1 + warm)), q, (byte)(q * (1 - warm)), 255);
            var body = g; for (int k = 0; k < n; k++)
            {
                Vector2 v = g.vertices[k], l = v - c; _shape[i * V + k] = l; body.vertices[k] = l; _uv[i * V + k] = new Vector2(uv.x + (v.x - local.x) / local.width * uv.width, uv.y + (v.y - local.y) / local.height * uv.height);
            }
            Vector2 outward = c - middle; float far = Mathf.Max(0.2f, Mathf.Max(cut.width, cut.height) * 0.5f); Vector2 vel = outward / far * power * Random.Range(1.6f, 3.4f) + push * Random.Range(0.5f, 1.3f) + Random.insideUnitCircle * power * 0.9f; float light = Mathf.Clamp(1.25f - r * 0.35f, 0.5f, 1.2f); vel *= light;
            p.Vz = (standing ? Random.Range(-0.2f, 1.4f) : Random.Range(2.2f, 6.5f)) * power * light; p.Axis = Random.Range(0, Mathf.PI * 2); p.TiltV = Random.Range(200f, 760f) * (Random.value < 0.5f ? -1 : 1) * light * (standing ? 0.4f : 1);
            _bodyDef.position = p.P; _bodyDef.linearVelocity = vel; _bodyDef.angularVelocity = Random.Range(-320f, 320f) * power * light; _bodyDef.linearDamping = 0.25f; p.Body = _world.CreateBody(_bodyDef); if (!p.Body.isValid) { p.S = Step.Free; return false; }
            var s = PolygonGeometry.Create(body.vertices.AsReadOnlySpan(n), 0); _shapeDef.density = kind == DebrisKind.Wood ? 0.5f : kind == DebrisKind.Enamel ? 0.8f : 1.4f; p.Shape = s.isValid ? p.Body.CreateShape(s, _shapeDef) : p.Body.CreateShape(new CircleGeometry { radius = r * 0.7f }, _shapeDef); var ud = p.Body.userData; ud.intValue = i; p.Body.userData = ud;
            _live++; var bt = _batches[batch]; bt.Live++; bt.Dirty = true; return true;
        }

        static Texture2D _kit;
        /// <summary>Send a wheel (1) or an oil drum (2) rolling.</summary>
        public void RollAway(int what, Vector2 at, float height, Vector2 vel, float soot = 0.9f)
        {
            if (FxSystem.OutOfSight(at, 8)) return; if (_kit == null) _kit = Resources.Load<Texture2D>("Art/FX/debris_kit"); if (_kit == null) return; int b = BatchFor(_kit, DebrisKind.Steel, new Vector2(KitCols * KitCell, KitRows * KitCell)), i = b < 0 ? -1 : Slot(); if (i < 0) return; _batches[b].Mat.SetVector(IdGrain, new Vector4(KitCols * KitCell, KitRows * KitCell, 0, 0)); ref Piece p = ref _p[i]; p = default; p.P = at; p.Z = height; p.N = 4; p.Batch = (byte)b; p.Roll = (byte)what; p.Kind = what == 1 ? DebrisKind.Wood : DebrisKind.Enamel; p.S = Step.Air; p.R = 0.36f; p.Life = Random.Range(28f, 45f); p.Fade = 1; p.Vz = Random.Range(3f, 6f); p.Head = Proj.Heading(vel); p.TiltV = Random.Range(-200f, 200f); byte q = (byte)(soot * 127); p.Tint = new Color32(q, q, q, 255);
            _bodyDef.position = at; _bodyDef.linearVelocity = vel; _bodyDef.angularVelocity = 0; _bodyDef.linearDamping = 0.2f; p.Body = _world.CreateBody(_bodyDef); if (!p.Body.isValid) { p.S = Step.Free; return; } _shapeDef.density = 1; p.Shape = p.Body.CreateShape(new CircleGeometry { radius = 0.33f }, _shapeDef); var ud = p.Body.userData; ud.intValue = i; p.Body.userData = ud; _live++; _batches[b].Live++; _batches[b].Dirty = true;
        }
        void Roll(ref Piece p, float dt, MapData map)
        {
            var v = p.Body.linearVelocity; float sp = v.magnitude; if (map.DepthAt(p.P) > 0.12f) { Wet(ref p, map, true); return; } if (p.Lean >= 1) return; _batches[p.Batch].Dirty = true; p.Dist += sp * dt / 0.39f;
            if (sp > 0.25f) { float to = Proj.Heading(v); p.Head = Mathf.MoveTowardsAngle(p.Head, p.Roll == 2 && Mathf.Abs(Mathf.DeltaAngle(p.Head, to)) > 90 ? to + 180 : to, dt * 400); }
            if (p.Roll == 1 && sp > 0.2f) { float turn = (Mathf.Sin(p.Age * 1.7f + p.TiltV) * 26 + p.Lean * 160 * Mathf.Sign(p.TiltV)) * dt * Mathf.Deg2Rad, c = Mathf.Cos(turn), s = Mathf.Sin(turn); p.Body.linearVelocity = new Vector2(v.x * c - v.y * s, v.x * s + v.y * c); }      // a lone wheel wanders, then spirals in as it falls
            if (sp < (p.Roll == 1 ? 1.5f : 0.35f)) { p.Lean += dt * (p.Roll == 1 ? 1.5f : 3); if (p.Lean >= 1) { p.Lean = 1; p.Body.linearDamping = 5; } }
        }

        /// <summary>A free place, taking the oldest piece at rest when the field is full.</summary>
        int Slot()
        {
            if (_live < Budget) for (int k = 0; k < Cap; k++) { int i = (_next + k) % Cap; if (_p[i].S == Step.Free) { _next = (i + 1) % Cap; return i; } }
            int best = -1; float age = 2.5f; for (int i = 0; i < Cap; i++) if ((_p[i].S == Step.Rest || _p[i].S == Step.Float) && _p[i].Age > age) { age = _p[i].Age; best = i; } if (best >= 0) Free(best); return best;
        }
        void Free(int i) { ref Piece p = ref _p[i]; if (p.S == Step.Free) return; if (p.Body.isValid) p.Body.Destroy(); p.S = Step.Free; _live--; var b = _batches[p.Batch]; b.Live--; b.Dirty = true; }

        static readonly int IdGrain = Shader.PropertyToID("_Grain"), IdBase = Shader.PropertyToID("_Base"), IdBack = Shader.PropertyToID("_Back");
        static readonly Color[] Plain = { new Color(0.36f, 0.21f, 0.14f), new Color(0.60f, 0.57f, 0.50f), new Color(0.42f, 0.32f, 0.22f), new Color(0.52f, 0.46f, 0.38f) }, Back = { new Color(0.27f, 0.17f, 0.12f), new Color(0.31f, 0.24f, 0.20f), new Color(0.36f, 0.27f, 0.18f), new Color(0.46f, 0.40f, 0.33f) };
        int BatchFor(Texture tex, DebrisKind kind, Vector2 size)
        {
            int free = -1; for (int i = 0; i < _batches.Count; i++) { if (_batches[i].Tex == tex) return i; if (_batches[i].Live == 0) free = i; }
            if (free >= 0) { var f = _batches[free]; f.Tex = tex; f.Mat.mainTexture = tex; Skin(f.Mat, kind, size); return free; } if (_batches.Count >= MaxBatches) return -1;
            var b = new Batch { Tex = tex, Mat = new Material(Shader.Find("Ebbfall/Debris")) { mainTexture = tex } }; b.Low = NewSheet("Debris on the ground", b.Mat, Layers.Shadow, 30500); b.Air = NewSheet("Debris in the air", b.Mat, Layers.Fx, -20); Skin(b.Mat, kind, size); _batches.Add(b); return _batches.Count - 1;
        }
        static void Skin(Material m, DebrisKind kind, Vector2 size) { m.SetVector(IdGrain, new Vector4(size.x, size.y, 1, 0)); m.SetColor(IdBase, Plain[(int)kind]); m.SetColor(IdBack, Back[(int)kind]); }
        Sheet NewSheet(string name, Material mat, string layer, int order)
        {
            var m = new Mesh { name = name, bounds = new Bounds(Vector3.zero, Vector3.one * 20000) }; m.MarkDynamic(); var go = new GameObject(name); go.transform.SetParent(transform, false); go.AddComponent<MeshFilter>().sharedMesh = m;
            var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; r.sortingLayerName = layer; r.sortingOrder = order; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; r.enabled = false; return new Sheet { M = m, R = r };
        }

        // ---- each frame
        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 1 / 25f); if (dt <= 0 || World.I == null) return; var map = World.I.Map; TickAfloat(dt); if (_live == 0 && _afloat.Count == 0) return; PushWithMachines(dt);
            _world.Simulate(dt); foreach (var e in _world.bodyUpdateEvents)
            {
                if (!e.body.isValid) continue; int i = e.body.userData.intValue; if (i < 0 || i >= Cap) { if (i >= Cap) MovedAfloat(i - Cap, e.transform); continue; } ref Piece p = ref _p[i]; if (p.S == Step.Free) continue;
                Vector2 to = e.transform.position; if (p.Z < 1.4f && Solid(map, to) && !Solid(map, p.P)) { var v = p.Body.linearVelocity; p.Body.position = p.P; p.Body.linearVelocity = -v * 0.3f; } else p.P = to;
                if (p.Roll == 0) p.Rot = e.transform.rotation.radians; if (p.S == Step.Rest) p.S = Step.Ground; if (e.fellAsleep && p.S == Step.Ground) p.S = Step.Rest; _batches[p.Batch].Dirty = true;
            }
            bool scan = (_scan -= dt) <= 0; if (scan) _scan = 0.3f; if ((_clinkTime -= dt) <= 0) { _clinkTime = 0.12f; _clinks = 0; }
            for (int i = 0; i < Cap; i++)
            {
                ref Piece p = ref _p[i]; if (p.S == Step.Free) continue; p.Age += dt;
                switch (p.S)
                {
                    case Step.Air: if (p.Roll > 0) { p.Head += p.TiltV * dt * 0.4f; p.Dist += dt * 3; } p.Vz -= Gravity * dt; p.Z += p.Vz * dt; p.Tilt += p.TiltV * dt; _batches[p.Batch].Dirty = true; if (p.Z <= 0) Land(ref p, map); break;
                    case Step.Ground: if (p.Roll > 0) Roll(ref p, dt, map); else Flatten(ref p, dt); break;
                    case Step.Rest: Flatten(ref p, dt); if (scan && map.DepthAt(p.P) > 0.10f) Wet(ref p, map, false); break;
                    case Step.Float:
                        Flatten(ref p, dt); if (scan) { if (map.DepthAt(p.P) < 0.05f) { p.S = Step.Ground; p.Body.linearDamping = 5; } else { Vector2 drift = World.I.Ambience.Wind * 0.10f + new Vector2(Mathf.PerlinNoise(p.P.x * 0.2f, World.I.Clock * 0.1f) - 0.5f, Mathf.PerlinNoise(p.P.y * 0.2f + 7, World.I.Clock * 0.1f) - 0.5f) * 0.9f; p.Body.linearVelocity = Vector2.Lerp(p.Body.linearVelocity, drift, 0.25f); p.Body.angularVelocity += Random.Range(-6f, 6f); } }
                        if (p.Age > p.Life * 0.7f) { p.S = Step.Sink; p.Body.linearDamping = 2; } break;
                    case Step.Sink: p.Fade -= dt * 0.55f; p.Z -= dt * 0.25f; _batches[p.Batch].Dirty = true; if (p.Fade <= 0) { Free(i); continue; } break;
                }
                if (p.Age > p.Life && p.S != Step.Air) { p.Fade -= dt * 0.5f; _batches[p.Batch].Dirty = true; if (p.Fade <= 0) Free(i); }
            }
        }
        static bool Solid(MapData m, Vector2 p) { int x = (int)p.x, y = (int)p.y; return !m.InBounds(x, y) || m.Blocked[y * m.W + x] > 0; }
        void Flatten(ref Piece p, float dt) { float flat = Mathf.Round(p.Tilt / 180) * 180; if (p.Tilt == flat) return; p.Tilt = Mathf.MoveTowards(p.Tilt, flat, dt * 420); _batches[p.Batch].Dirty = true; }

        void Land(ref Piece p, MapData map)
        {
            p.Z = 0; if (map.DepthAt(p.P) > 0.10f) { Wet(ref p, map, true); return; } bool near = !FxSystem.OutOfSight(p.P, 1);
            if (p.Vz < -2.4f)
            {
                if (near && p.R > 0.22f) { FxSystem.I?.Knock(p.P, p.R, p.Kind); if (_clinks++ < 2) AudioDirector.Play(p.Kind == DebrisKind.Enamel ? "impact_ceramic" : "impact_dirt", p.P, Mathf.Clamp(p.R * 0.4f, 0.08f, 0.35f), 0.2f); }
                p.Vz *= p.Kind == DebrisKind.Stone || p.Kind == DebrisKind.Wood ? -0.24f : -0.34f; p.TiltV *= -0.55f; p.Body.linearVelocity *= 0.6f; return;
            }
            p.Vz = 0; p.S = Step.Ground; p.Body.linearDamping = p.Roll > 0 ? 0.25f : 4.5f; p.Body.angularDamping = 5; p.Shape.contactFilter = new PhysicsShape.ContactFilter { categories = Scrap, contacts = LooseHits };      // scrap lies on top of scrap: only machines and floating things push it
        }
        /// <summary>A piece meets the sea: timber and thin enamel ride on it for a while, steel and stone go down.</summary>
        void Wet(ref Piece p, MapData map, bool fell)
        {
            bool near = !FxSystem.OutOfSight(p.P, 1), floats = p.Kind == DebrisKind.Wood || p.Kind == DebrisKind.Enamel && p.R < 0.5f && Random.value < 0.6f; if (near && (fell || floats)) FxSystem.I?.Plop(p.P, fell ? Mathf.Clamp(p.R * 1.5f, 0.35f, 1.4f) : 0.3f);
            p.Vz = 0; if (floats) { p.S = Step.Float; p.Life = Mathf.Max(p.Life, p.Age + 18); p.Body.linearDamping = 0.8f; p.Body.angularDamping = 0.8f; p.Shape.contactFilter = new PhysicsShape.ContactFilter { categories = Scrap, contacts = LooseHits }; p.Body.awake = true; _batches[p.Batch].Dirty = true; return; }
            if (!fell) { if (map.DepthAt(p.P) > 0.9f) { p.S = Step.Sink; p.Body.awake = true; } return; } p.S = Step.Sink; p.Body.linearDamping = 4; p.Body.angularDamping = 3;
        }

        /// <summary>Blast wave: what already lies there jumps.</summary>
        public void Blast(Vector2 at, float radius)
        {
            if (_live == 0) return; float r2 = radius * radius; for (int i = 0; i < Cap; i++)
            {
                ref Piece p = ref _p[i]; if (p.S != Step.Rest && p.S != Step.Ground && p.S != Step.Float) continue; Vector2 d = p.P - at; float m = d.sqrMagnitude; if (m > r2 || p.Age < 0.4f) continue; float k = 1 - Mathf.Sqrt(m) / radius, light = Mathf.Clamp(1.2f - p.R * 0.5f, 0.35f, 1);
                p.S = Step.Air; p.Z = 0.02f; p.Vz = (2 + 6 * k) * light; p.TiltV = Random.Range(-600f, 600f) * k; p.Body.awake = true; p.Body.linearDamping = 0.25f; p.Body.angularDamping = 0.3f; p.Shape.contactFilter = new PhysicsShape.ContactFilter { categories = Scrap, contacts = Nothing }; p.Body.linearVelocity += d.normalized * (2 + 7 * k) * light; p.Body.angularVelocity = Random.Range(-400f, 400f) * k; _batches[p.Batch].Dirty = true;
            }
        }

        // ---- machines shoulder the rubble aside: a round kinematic body under each one that is moving near the camera
        const int Pushers = 20; readonly PhysicsBody[] _push = new PhysicsBody[Pushers]; readonly PhysicsShape[] _pushShape = new PhysicsShape[Pushers]; readonly Unit[] _pushBy = new Unit[Pushers]; readonly float[] _pushR = new float[Pushers];
        void PushWithMachines(float dt)
        {
            for (int i = 0; i < Pushers; i++) if (_pushBy[i] != null && !Pushes(_pushBy[i]) || (object)_pushBy[i] != null && _pushBy[i] == null) { _pushBy[i] = null; if (_push[i].isValid) _push[i].enabled = false; }
            var all = Unit.All; for (int k = 0; k < all.Count; k++)
            {
                var u = all[k]; if (!Pushes(u)) continue; int at = -1, free = -1; for (int i = 0; i < Pushers; i++) { if (_pushBy[i] == u) { at = i; break; } if (_pushBy[i] == null && free < 0) free = i; }
                if (at < 0) { if (free < 0) continue; at = free; _pushBy[at] = u; float r = u.Def.Radius * 0.85f; if (_push[at].isValid && Mathf.Abs(_pushR[at] - r) > 0.05f) _push[at].Destroy(); if (!_push[at].isValid) { var d = _bodyDef; d.type = PhysicsBody.BodyType.Kinematic; d.position = u.Pos; d.linearVelocity = Vector2.zero; d.angularVelocity = 0; _push[at] = _world.CreateBody(d); var s = _shapeDef; s.contactFilter = new PhysicsShape.ContactFilter { categories = Machines, contacts = AllHits }; _pushShape[at] = _push[at].CreateShape(new CircleGeometry { radius = r }, s); var ud = _push[at].userData; ud.intValue = -1; _push[at].userData = ud; _pushR[at] = r; } _push[at].enabled = true; _push[at].position = u.Pos; }
                Vector2 v = (u.Pos - _push[at].position) / dt; if (v.sqrMagnitude > 900) { _push[at].position = u.Pos; v = Vector2.zero; } _push[at].linearVelocity = v;
            }
        }
        static bool Pushes(Unit u) => u != null && u.Alive && !u.IsAir && u.Height < 0.6f && u.Velocity.sqrMagnitude > 0.2f && !FxSystem.OutOfSight(u.Pos, 3);

        // ---- drawing
        void LateUpdate() { foreach (var b in _batches) if (b.Dirty) { b.Dirty = false; Draw(b); } }
        const MeshUpdateFlags Quiet = MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontNotifyMeshUsers | MeshUpdateFlags.DontResetBoneBounds;
        static readonly Color32[] EdgeOf = { new Color32(58, 41, 32, 255), new Color32(104, 97, 86, 255), new Color32(112, 86, 58, 255), new Color32(104, 92, 78, 255) };
        static readonly VertexAttributeDescriptor[] Layout = { new VertexAttributeDescriptor(VertexAttribute.Position), new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4), new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 4) };
        void Draw(Batch b)
        {
            int at = _batches.IndexOf(b), nv = 0, ni = 0; for (int i = 0; i < Cap; i++) if (_p[i].S != Step.Free && _p[i].Batch == at) Write(i, 0, ref nv, ref ni); Faces(at, false, ref nv, ref ni); Upload(b.Low, nv, ni); nv = ni = 0; Faces(at, true, ref nv, ref ni); Upload(b.Air, nv, ni);
        }
        void Faces(int batch, bool high, ref int nv, ref int ni) { for (int i = 0; i < Cap; i++) if (_p[i].S != Step.Free && _p[i].Batch == batch && _p[i].Z >= 0.35f == high) { Write(i, 2, ref nv, ref ni); Write(i, 1, ref nv, ref ni); } }
        void Upload(Sheet s, int nv, int ni)
        {
            s.R.enabled = ni > 0; if (ni == 0) return; if (s.V < nv) s.M.SetVertexBufferParams(s.V = Mathf.Min(_v.Length, nv * 3 / 2), Layout); if (s.I < ni) s.M.SetIndexBufferParams(s.I = Mathf.Min(_ix.Length, ni * 3 / 2), IndexFormat.UInt16);
            s.M.SetVertexBufferData(_v, 0, 0, nv, 0, Quiet); s.M.SetIndexBufferData(_ix, 0, 0, ni, Quiet); s.M.subMeshCount = 1; s.M.SetSubMesh(0, new SubMeshDescriptor(0, ni) { bounds = new Bounds(Vector3.zero, Vector3.one * 20000), vertexCount = nv }, Quiet);
        }
        const int KitCols = 16, KitRows = 6; const float KitCell = 1.25f, KitLift = 0.20f;
        /// <summary>Wheels and drums are pictures for sixteen headings rather than cut polygons.</summary>
        void WriteKit(int i, int mode, ref int nv, ref int ni)
        {
            if (mode == 2) return; ref Piece p = ref _p[i]; int h = Mathf.RoundToInt(Mathf.Repeat(p.Head, 360) / 22.5f) % 16, row, col; if (p.Roll == 1) { row = Mathf.Clamp(Mathf.RoundToInt(p.Lean * 3), 0, 3); col = h; } else { int cell = ((int)p.Dist & 3) * 8 + h % 8; row = 4 + cell / 16; col = cell % 16; }
            float u0 = (col + 0.01f) / KitCols, u1 = (col + 0.99f) / KitCols, v1 = 1 - (row + 0.01f) / KitRows, v0 = 1 - (row + 0.99f) / KitRows, x = p.P.x, y = p.P.y + KitLift, half = KitCell * 0.5f, under = p.S == Step.Float ? -1 : p.S == Step.Sink ? 0.1f : p.Z + 0.2f, bob = p.S == Step.Float ? Mathf.Sin(Time.time * 1.9f + i) * 0.04f : 0; byte a = (byte)(Mathf.Clamp01(p.Fade) * 255), q = p.Tint.r; var tint = mode == 0 ? new Color32(0, 0, 0, a) : new Color32(q, q, q, a);
            if (mode == 0) { x += SunGround.x * (p.Z + 0.22f); y += SunGround.y * (p.Z + 0.22f) - 0.05f; } else y += p.Z * Proj.HeightToY + bob; int at = nv; _v[nv++] = new Vert { Pos = new Vector3(x - half, y - half), Tint = tint, Uv = new Vector4(u0, v0, mode, under) }; _v[nv++] = new Vert { Pos = new Vector3(x - half, y + half), Tint = tint, Uv = new Vector4(u0, v1, mode, under) }; _v[nv++] = new Vert { Pos = new Vector3(x + half, y + half), Tint = tint, Uv = new Vector4(u1, v1, mode, under) }; _v[nv++] = new Vert { Pos = new Vector3(x + half, y - half), Tint = tint, Uv = new Vector4(u1, v0, mode, under) };
            for (int k = 2; k < 4; k++) { _ix[ni++] = (ushort)at; _ix[ni++] = (ushort)(at + k - 1); _ix[ni++] = (ushort)(at + k); }
        }
        /// <summary>mode 0 shadow, 1 face, 2 cut edge. The plate turns about an axis lying in it, so it narrows, shows its back and its rim rises and falls.</summary>
        void Write(int i, int mode, ref int nv, ref int ni)
        {
            if (_p[i].Roll > 0) { WriteKit(i, mode, ref nv, ref ni); return; } ref Piece p = ref _p[i]; int n = p.N; float c = Mathf.Cos(p.Rot), s = Mathf.Sin(p.Rot), tilt = p.Tilt * Mathf.Deg2Rad, ct = Mathf.Cos(tilt), st = Mathf.Sin(tilt), ax = Mathf.Cos(p.Axis), ay = Mathf.Sin(p.Axis); bool back = ct < 0; Color32 tint; float kind = mode;
            float bob = p.S == Step.Float ? Mathf.Sin(Time.time * 2.1f + i) * 0.03f : 0, alpha = p.Fade * (mode == 0 ? Mathf.Clamp01(1 - p.Z * 0.12f) : 1);
            if (mode == 1)
            {
                // Facing the sun lights a plate up for a moment; that flicker is most of what makes it read as tumbling metal.
                float px = -ay * c - ax * s, py = -ay * s + ax * c, d = Mathf.Abs(ct * SunDir.z + st * (px * SunDir.x + py * SunDir.y)), k = Mathf.Lerp(0.62f, 1.18f, d) + (p.Kind <= DebrisKind.Enamel ? Mathf.Max(0, d - 0.94f) * 7 : 0); if (p.S != Step.Air) k = 1;
                var q = p.Tint; tint = new Color32((byte)Mathf.Min(255, q.r * k), (byte)Mathf.Min(255, q.g * k), (byte)Mathf.Min(255, q.b * k), 255); if (back) kind = 3;
            }
            else tint = mode == 0 ? new Color32(0, 0, 0, 255) : EdgeOf[(int)p.Kind]; tint.a = (byte)(Mathf.Clamp01(alpha) * 255);
            float lift = p.Z * Proj.HeightToY + bob, ox = p.P.x, oy = p.P.y + lift, under = p.S == Step.Float ? -1 : Mathf.Max(0, p.Z); if (p.S == Step.Sink) under = 0; if (mode == 0) { ox = p.P.x + SunGround.x * p.Z + 0.035f; oy = p.P.y + SunGround.y * p.Z - 0.045f; } else if (mode == 2) oy -= p.Kind >= DebrisKind.Wood ? 0.075f : 0.038f;
            // A fan round the middle: the rim carries 0.4 more than the middle so the shader can tear the outline, and the plate is warped, one side catching the sun.
            int v0 = nv; Vector2 mid = Vector2.zero; for (int k = 0; k < n; k++) mid += _uv[i * V + k]; mid /= n; float sx = 0, sy = 0, bend = 0; if (mode == 1) { sx = -0.72f * c + 0.69f * s; sy = 0.72f * s + 0.69f * c; bend = p.Bend * 1.5f / Mathf.Max(0.1f, p.R); }
            _v[nv++] = new Vert { Pos = new Vector3(ox, oy, 0), Tint = tint, Uv = new Vector4(mid.x, mid.y, kind, under) };
            for (int k = 0; k < n; k++)
            {
                Vector2 l = _shape[i * V + k]; var lit = tint; if (mode == 1) { float w = 1 + (l.x * sx + l.y * sy) * bend; lit.r = (byte)Mathf.Clamp(lit.r * w, 0, 255); lit.g = (byte)Mathf.Clamp(lit.g * w, 0, 255); lit.b = (byte)Mathf.Clamp(lit.b * w, 0, 255); } float al = l.x * ax + l.y * ay, pe = -l.x * ay + l.y * ax, h = pe * st; pe *= ct; float x = al * ax - pe * ay, y = al * ay + pe * ax; ref Vert v = ref _v[nv++]; var t = _uv[i * V + k];
                v.Pos = new Vector3(ox + x * c - y * s, oy + x * s + y * c + (mode == 0 ? 0 : h * Proj.HeightToY), 0); v.Tint = lit; v.Uv = new Vector4(t.x, t.y, kind + 0.4f, under);
            }
            for (int k = 0; k < n; k++) { _ix[ni++] = (ushort)v0; _ix[ni++] = (ushort)(v0 + 1 + k); _ix[ni++] = (ushort)(v0 + 1 + (k + 1) % n); }
        }
    }
}
