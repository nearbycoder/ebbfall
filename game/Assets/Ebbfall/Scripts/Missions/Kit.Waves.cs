using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Attacks from named sides, announced in the world and not on the screen: a bell on a post tolls, and a line of red signal lamps
    /// runs inward from where they will come. Enemies enter out of sight of the camera, one after another, and drive in.
    /// <code>
    /// var w = Waves.Here;                                                              // one per battlefield, made on first use
    /// w.AddSide("north", post, goal, new[] { lamp0, lamp1, lamp2 }, spawnA, spawnB);      // lamps listed from far to near
    /// yield return w.Warn("north");                                                    // bell and lamps, about 4 seconds
    /// w.Send("north", "w1", 1.1f, "bailiff", "bailiff", "assessor");                   // default order: attack-move to the side's goal
    /// yield return Until(() => w.Beaten("w1"));                                        // true when all have entered and none is left
    /// w.Quiet("north");                                                                // lamps out
    /// </code>
    /// </summary>
    public class Waves : MonoBehaviour
    {
        static Waves _here;
        public static Waves Here { get { if (_here == null && World.I != null) _here = World.I.gameObject.AddComponent<Waves>(); return _here; } }
        void OnDestroy() { if (_here == this) _here = null; }

        public class Side
        {
            public string Name; public Vector2 Post, Goal; public Vector2[] Entries; public bool Warning; public int Bell;
            internal Transform Clapper; internal Lamp[] Chain; internal float Swing, Lit; internal SpriteRenderer PostGlow; internal Light2D PostLight; internal int Next;
        }
        internal struct Lamp { public SpriteRenderer Glow, Pool; public Light2D Light; }
        readonly List<Side> _sides = new List<Side>(); readonly Dictionary<string, int> _due = new Dictionary<string, int>();
        static readonly Color Red = new Color(1, 0.2f, 0.1f);
        public Side Find(string name) => _sides.Find(s => s.Name == name);

        /// <summary>`post`: where the bell stands. `goal`: what this side attacks. `lamps`: signal lamps from far to near. `entries`: where enemies come in, kept out of view.</summary>
        public Side AddSide(string name, Vector2 post, Vector2 goal, Vector2[] lamps, params Vector2[] entries)
        {
            var s = new Side { Name = name, Post = post, Goal = goal, Entries = entries, Bell = _sides.Count % 3 + 1, Chain = new Lamp[lamps.Length] }; _sides.Add(s);
            var frame = Stand("bell post", post, BellFrame, 1.72f); var bell = Proc.Renderer("bell", frame, BellSprite, Proc.Lit, Layers.World, Layers.SortY(post.y, 1)); bell.transform.localPosition = new Vector3(0, 1.06f, 0); s.Clapper = bell.transform;
            s.PostGlow = Glow(frame, new Vector2(0.62f, 1.2f), 1.5f, Layers.SortY(post.y, 2)); s.PostLight = Light(frame, new Vector2(0.62f, 0.5f), 6);
            for (int i = 0; i < lamps.Length; i++) { var t = Stand("signal lamp", lamps[i], LampPole, 0.94f); s.Chain[i] = new Lamp { Glow = Glow(t, new Vector2(0, 1.56f), 1.7f, Layers.SortY(lamps[i].y, 2)), Pool = null, Light = Light(t, new Vector2(0, 0.7f), 4.5f) }; }
            return s;
        }

        /// <summary>Toll the bell and run the lamps. Finishes when the last stroke has rung; the lamps stay on until Quiet.</summary>
        public Coroutine Warn(string side, int strokes = 3, string toast = null) => StartCoroutine(WarnRoutine(Find(side), strokes, toast));
        IEnumerator WarnRoutine(Side s, int strokes, string toast)
        {
            s.Warning = true; if (toast != null) GameEvents.RaiseToast(toast, ToastKind.Bad);
            for (int i = 0; i < strokes; i++) { Ring(s); yield return new WaitForSeconds(1.15f); }
        }
        /// <summary>Squadmates keep their smoke shells to themselves, so a big fight stays visible; the player can still fire them. Call every frame from Tick.</summary>
        public static void SaveSmoke() { var s = SquadController.I; if (s == null) return; foreach (var r in s.Rigs) if (r != s.Active && r.Secondary != null && r.Secondary.Def.Projectile == ProjectileKind.Smoke && r.Secondary.Cool < 0.4f) r.Secondary.Cool = 0.4f; }
        /// <summary>One stroke. Heard from the bell's direction however far off it is.</summary>
        public void Ring(Side s)
        {
            s.Swing = 1; Vector2 ear = CameraRig.I != null ? CameraRig.I.Center : s.Post, to = s.Post - ear; AudioDirector.Play("bell_" + s.Bell, ear + Vector2.ClampMagnitude(to, 7), 0.9f, 0);
        }
        public void Quiet(string side) { var s = Find(side); if (s != null) s.Warning = false; }
        public void QuietAll() { foreach (var s in _sides) s.Warning = false; }

        /// <summary>Send machines in from a side, `gap` seconds apart. Without an order they attack-move to the side's goal.</summary>
        public void Send(string side, string tag, float gap, params string[] ids) => Send(side, tag, gap, null, ids);
        /// <summary>Same, with an order for each machine by its place in the column.</summary>
        public void Send(string side, string tag, float gap, Func<int, Order> order, string[] ids) { _due[tag] = Due(tag) + ids.Length; StartCoroutine(Enter(Find(side), tag, gap, order, ids)); }
        int Due(string tag) => _due.TryGetValue(tag, out int n) ? n : 0;
        /// <summary>Machines of this wave still standing or still on their way in.</summary>
        public int Left(string tag) => Due(tag) + Unit.CountTag(tag);
        public bool Beaten(string tag) => Left(tag) == 0;
        /// <summary>Those that have not entered yet stay home.</summary>
        public void Cancel(string tag) => _due[tag] = 0;
        /// <summary>The survivors give up and drive home; they are gone once out of sight.</summary>
        public void Withdraw(string tag, string side) { Cancel(tag); var s = Find(side); foreach (var u in Unit.WithTag(tag)) { u.Brain?.SetOrder(Order.Retreat(s.Entries[0])); StartCoroutine(Leave(u)); } }
        IEnumerator Leave(Unit u) { float t = 0; while (u != null && u.Alive && (t < 4 || Seen(u.Position, 3)) && t < 40) { t += 0.5f; yield return new WaitForSeconds(0.5f); } if (u != null && u.Alive) u.Despawn(); }

        static readonly Dictionary<Unit, float> _bored = new Dictionary<Unit, float>(); static MissionDirector _toldIn;
        /// <summary>
        /// An Anvil on its own cannot shoot upwards, and a mission that waits for the last drone would wait for ever. Aircraft that nobody left in the squad can touch lose interest
        /// after half a minute and go home. The director calls this every frame.
        /// </summary>
        internal static void Boredom(MissionDirector d, float dt)
        {
            var s = SquadController.I; if (s == null || s.Rigs.Count == 0 || World.I == null) return; foreach (var r in s.Rigs) if (r.Primary != null && r.Primary.Def.HitsAir || r.Secondary != null && r.Secondary.Def.HitsAir) { if (_bored.Count > 0) _bored.Clear(); return; }
            var all = Unit.All; for (int i = 0; i < all.Count; i++)
            {
                var u = all[i]; if (!u.IsAir || u.Team != Team.Authority || u.Def.IsBoss || u.Parent != null || u.Brain == null) continue; _bored.TryGetValue(u, out float t); if (t > 30) continue; bool first = t < 5; _bored[u] = t += dt;
                if (first && t >= 5 && _toldIn != d && Seen(u.Position, 0)) { _toldIn = d; d.QueueLine(new DialogueLine("brakka", "The Anvil can't look up. Keep moving. They get bored.")); }
                if (t > 30) { Vector2 p = u.Position; float w = World.I.Map.W, h = World.I.Map.H, side = p.x < w - p.x ? p.x : w - p.x, end = p.y < h - p.y ? p.y : h - p.y; u.Brain.SetOrder(Order.Retreat(side < end ? new Vector2(p.x < w - p.x ? 2 : w - 2, p.y) : new Vector2(p.x, p.y < h - p.y ? 2 : h - 2))); Here.StartCoroutine(Here.Leave(u)); }
            }
        }

        IEnumerator Enter(Side s, string tag, float gap, Func<int, Order> order, string[] ids)
        {
            for (int i = 0; i < ids.Length; i++)
            {
                if (Due(tag) <= 0) yield break; var def = UnitCatalog.Get(ids[i]); Vector2 at = default; float wait = 0; while (!Gate(s, def, out at) && wait < 6) { wait += 0.4f; yield return new WaitForSeconds(0.4f); } if (Due(tag) <= 0) yield break;
                var u = Unit.Spawn(ids[i], at, Proj.Heading(s.Goal - at), Team.Authority, tag); _due[tag]--; u.Brain?.SetOrder(order != null ? order(i) : Order.AttackMove(s.Goal)); if (gap > 0) yield return new WaitForSeconds(gap);
            }
        }
        /// <summary>An entry nobody is looking at, taking turns. False while all of them are in view; `at` is then the one furthest off.</summary>
        bool Gate(Side s, UnitDef def, out Vector2 at)
        {
            at = s.Entries[0]; float far = -1; for (int k = 0; k < s.Entries.Length; k++)
            {
                var e = s.Entries[(s.Next + k) % s.Entries.Length]; var p = World.I.Nav.NearestWalkable(e + Random.insideUnitCircle * 0.8f, def.Move, def.Radius); bool free = true; foreach (var u in Unit.All) if ((u.Position - p).sqrMagnitude < Sq(def.Radius + u.Def.Radius)) { free = false; break; }
                if (free && !Seen(p, def.Radius + 1.5f)) { s.Next += k + 1; at = p; return true; } float d = CameraRig.I != null ? (CameraRig.I.Center - p).magnitude : 0; if (d > far) { far = d; at = p; }
            }
            return false;
        }
        static float Sq(float v) => v * v;
        public static bool Seen(Vector2 p, float margin) { if (CameraRig.I == null) return false; var v = CameraRig.I.View; return p.x > v.xMin - margin && p.x < v.xMax + margin && p.y > v.yMin - margin - 2 && p.y < v.yMax + margin; }

        void Update()
        {
            float dt = Time.deltaTime, now = Time.time; foreach (var s in _sides)
            {
                s.Swing = Mathf.MoveTowards(s.Swing, 0, dt * 0.42f); s.Lit = Mathf.MoveTowards(s.Lit, s.Warning ? 1 : 0, dt * 1.5f); if (s.Swing > 0) s.Clapper.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(now * 6.2f) * 26 * s.Swing);
                float hit = s.Lit * (0.55f + 0.45f * s.Swing); Set(s.PostGlow, s.PostLight, hit, 1.5f); int n = s.Chain.Length;
                // The light travels from the far lamp to the near one, so the line points at the town.
                for (int i = 0; i < n; i++) { float k = Mathf.Repeat(now * 1.15f - i * 0.16f, 1), a = s.Lit * (0.3f + 0.9f * Mathf.Exp(-k * 4.5f)); Set(s.Chain[i].Glow, s.Chain[i].Light, a, 1.2f); }
            }
        }
        static void Set(SpriteRenderer glow, Light2D light, float a, float k) { bool on = a > 0.01f; if (glow.enabled != on) glow.enabled = on; if (light.enabled != on) light.enabled = on; if (!on) return; glow.color = new Color(Red.r, Red.g, Red.b, Mathf.Min(1, a)); light.intensity = a * k; }

        // ---- the furniture: an iron bell frame and lamp poles, drawn once ----
        Transform Stand(string name, Vector2 at, Sprite s, float lift) { var t = new GameObject(name).transform; t.SetParent(transform, false); t.position = at; var sh = Proc.Renderer("shadow", t, Proc.Disc, Proc.Unlit, Layers.Shadow, 10); sh.color = new Color(0, 0, 0, 0.3f); sh.transform.localPosition = new Vector3(0.35f, -0.1f, 0); sh.transform.localScale = new Vector3(1.3f, 0.35f, 1); var r = Proc.Renderer("body", t, s, Proc.Lit, Layers.World, Layers.SortY(at.y)); r.transform.localPosition = new Vector3(0, lift * 0.5f + 0.3f, 0); return t; }
        static SpriteRenderer Glow(Transform t, Vector2 at, float size, int order) { var g = Proc.Renderer("glow", t, Proc.Glow, Proc.Additive, Layers.World, order); g.transform.localPosition = at; g.transform.localScale = Vector3.one * size; g.enabled = false; return g; }
        static Light2D Light(Transform t, Vector2 at, float radius) { var l = new GameObject("light").AddComponent<Light2D>(); l.transform.SetParent(t, false); l.transform.localPosition = at; l.lightType = Light2D.LightType.Point; l.pointLightInnerRadius = 0.2f; l.pointLightOuterRadius = radius; l.falloffIntensity = 0.7f; l.color = Red; l.shadowsEnabled = false; l.enabled = false; return l; }
        static Color Timber(float x, float y, float tone) { float n = Mathf.PerlinNoise(x * 60 + 3, y * 7 + 5); var c = new Color(0.3f, 0.23f, 0.17f) * Mathf.Lerp(0.6f, 1.25f, n) * tone; c.a = 1; return c; }
        static Sprite BellFrame => Proc.Make("bell_frame", 128, 150, 64, (x, y) =>
        {
            Color c = Color.clear; float lx = 0.3f + (0.5f - y) * 0.05f; Color ink = new Color(0.07f, 0.06f, 0.06f);
            float post = Mathf.Min(Proc.Box(x - lx, y + 0.02f, 0.036f, 0.5f, 0.01f), Proc.Box(x + lx, y + 0.02f, 0.036f, 0.5f, 0.01f)), beam = Proc.Box(x, y - 0.42f, 0.44f, 0.04f, 0.01f), brace = Mathf.Max(Mathf.Abs(Mathf.Abs(x) + y * 0.9f - 0.5f) - 0.02f, Mathf.Max(0.22f - y, y - 0.4f)), foot = Mathf.Min(Proc.Box(x - lx, y + 0.54f, 0.1f, 0.035f, 0.01f), Proc.Box(x + lx, y + 0.54f, 0.1f, 0.035f, 0.01f));
            float all = Mathf.Min(Mathf.Min(post, beam), Mathf.Min(brace, foot)); c = Proc.Over(c, ink, all - 0.012f); c = Proc.Over(c, Timber(x, y, 0.8f), Mathf.Min(brace, foot)); c = Proc.Over(c, Timber(x, y, x < 0 ? 1.15f : 0.85f), post); c = Proc.Over(c, Timber(y, x, 1.25f), beam); c = Proc.Over(c, Proc.WornBrass * 0.5f + new Color(0, 0, 0, 0.5f), Proc.Box(x - lx, y - 0.42f, 0.045f, 0.05f, 0.01f)); return c;
        });
        static Sprite BellSprite => Proc.Make("bell", 80, 80, 80, (x, y) =>
        {
            // Hung from its top edge: the pivot of the swing is the centre of the sprite.
            float t = Mathf.InverseLerp(-0.02f, -0.44f, y), w = Mathf.Lerp(0.1f, 0.2f, Mathf.SmoothStep(0, 1, t)) + Mathf.Pow(t, 6) * 0.07f, d = Mathf.Max(Mathf.Abs(x) - w, Mathf.Max(y + 0.02f, -0.44f - y)), yoke = Proc.Box(x, y + 0.01f, 0.05f, 0.04f, 0.01f), tongue = Mathf.Sqrt(x * x + (y + 0.46f) * (y + 0.46f)) - 0.04f;
            Color c = Proc.Over(Color.clear, new Color(0.06f, 0.05f, 0.05f), Mathf.Min(d, Mathf.Min(yoke, tongue)) - 0.018f); float k = Mathf.Clamp01(0.62f - x * 2.4f); var brass = Color.Lerp(Proc.WornBrass * 0.35f, Proc.WornBrass * 1.35f, k); brass.a = 1; c = Proc.Over(c, new Color(0.18f, 0.16f, 0.15f), Mathf.Min(yoke, tongue)); c = Proc.Over(c, brass, d); if (Mathf.Abs(y + 0.36f) < 0.012f && d < 0) c *= new Color(0.6f, 0.6f, 0.6f, 1); return Proc.Grit(c, x, y, 0.6f);
        });
        static Sprite LampPole => Proc.Make("signal_pole", 40, 112, 64, (x, y) =>
        {
            float pole = Proc.Box(x, y + 0.28f, 0.05f, 1.1f, 0.01f), foot = Proc.Box(x, y + 1.3f, 0.2f, 0.07f, 0.03f), cage = Proc.Box(x, y - 0.98f, 0.17f, 0.24f, 0.05f), lens = Proc.Box(x, y - 0.97f, 0.11f, 0.15f, 0.05f), cap = Proc.Box(x, y - 1.24f, 0.22f, 0.05f, 0.02f);
            Color c = Proc.Over(Color.clear, new Color(0.06f, 0.06f, 0.07f), Mathf.Min(Mathf.Min(pole, foot), Mathf.Min(cage, cap)) - 0.03f); c = Proc.Over(c, new Color(0.25f, 0.24f, 0.24f) * (x < 0 ? 1.3f : 0.8f) + new Color(0, 0, 0, 1), Mathf.Min(pole, foot)); c = Proc.Over(c, new Color(0.2f, 0.2f, 0.21f), Mathf.Min(cage, cap)); c = Proc.Over(c, new Color(0.42f, 0.09f, 0.06f), lens); return Proc.Grit(c, x, y, 0.7f);
        });
    }
}
