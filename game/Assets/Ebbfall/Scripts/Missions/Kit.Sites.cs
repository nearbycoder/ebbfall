using System;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// A building the mission wants brought down. Wraps one prop, or several with the same tag, shows the damage as it takes it,
    /// and when it goes takes its lamps and its machines with it. Make one with Sites.Here.Add.
    /// </summary>
    public class Site
    {
        public string Id; public readonly List<Prop> Parts = new List<Prop>();
        /// <summary>Middle of the standing parts; the last known place once everything is down.</summary>
        public Vector2 At { get; internal set; }
        public bool Down { get; internal set; }
        /// <summary>Whether the autopilot should shoot at it (and the marker shows). Turn off for a site that is not wanted yet.</summary>
        public bool Wanted = true;
        /// <summary>Raised once, as the last part breaks. The machines and lamps follow over the next second or two.</summary>
        public event Action<Site> Fell;
        internal float Full, Seen = 1; internal int Stage; internal readonly List<string> LampTags = new List<string>(), UnitTags = new List<string>(); internal readonly List<Vector3> Circles = new List<Vector3>(); internal Objective Bar; internal float Speed = 26;

        public float Hp01 { get { if (Down) return 0; float hp = 0; foreach (var p in Parts) if (p != null && !p.Destroyed) hp += p.Hp; return Full <= 0 ? 1 : Mathf.Clamp01(hp / Full); } }
        /// <summary>Marker source for Goal: the standing parts, nothing once it is down.</summary>
        public Func<IEnumerable<Vector2>> Markers => () => { var l = new List<Vector2>(); if (!Down && Wanted) foreach (var p in Parts) if (p != null && !p.Destroyed) l.Add(p.Position); return l; };
        /// <summary>Props with this tag go dark when the site falls, nearest first.</summary>
        public Site Lamps(params string[] tags) { LampTags.AddRange(tags); return this; }
        /// <summary>Every lit prop in a circle goes dark when the site falls.</summary>
        public Site Lamps(Vector2 centre, float radius) { Circles.Add(new Vector3(centre.x, centre.y, radius)); return this; }
        /// <summary>Units with this tag go dead when the site falls: aircraft drop, emplacements slump.</summary>
        public Site Powers(params string[] tags) { UnitTags.AddRange(tags); return this; }
        /// <summary>Show the damage as the bar of an objective.</summary>
        public Site ShowOn(Objective o) { Bar = o; return this; }
        public Site Toughness(float hp) { foreach (var p in Parts) p.Hp = hp / Parts.Count; Full = hp; return this; }
        public Site Then(Action<Site> act) { Fell += act; return this; }
        /// <summary>How fast the dark runs outward, in units a second.</summary>
        public Site Spread(float unitsPerSecond) { Speed = unitsPerSecond; return this; }
        internal void Raise() => Fell?.Invoke(this);
    }

    /// <summary>
    /// Buildings as objectives, and power cuts.
    /// <code>
    /// var east = Sites.Here.Add("east", "sub_east")                  // every prop tagged sub_east; all of them have to go
    ///     .Toughness(900).Lamps(centre, 40).Powers("ledgers_east")   // lamps in the circle fail outward, tagged units go dead
    ///     .Then(s =&gt; Progress("subs", ++_cut));
    /// Goal("east", "Cut the east substation", east.Markers); east.ShowOn(Director.Find("east"));
    /// yield return Until(() =&gt; east.Down);
    /// Sites.Here.Fall(east, quiet: true);                            // Prepare(): already down, no noise, nothing raised
    /// Sites.Here.Blackout(centre, 50, 26);                           // only the lamps
    /// Sites.Here.Dead(unit, 0.8f);                                   // one machine loses power after 0.8 s
    /// var wire = Sites.Here.Wires(points, 4.6f, "east");             // sagging cables; a surge runs along them when "east" falls
    /// </code>
    /// The autopilot shoots at any wanted site near the objective it is driving to.
    /// </summary>
    public class Sites : MonoBehaviour
    {
        static Sites _here;
        public static Sites Here { get { if (_here == null && World.I != null) _here = World.I.gameObject.AddComponent<Sites>(); return _here; } }
        void OnDestroy() { if (_here == this) _here = null; foreach (var w in _wires) Destroy(w.Mat); }
        readonly List<Site> _all = new List<Site>(); public IReadOnlyList<Site> All => _all;
        public Site Find(string id) => _all.Find(s => s.Id == id);

        public Site Add(string id, string propTag) => Add(id, World.I.Tagged(propTag).ToArray());
        public Site Add(string id, params Prop[] parts)
        {
            var s = new Site { Id = id }; foreach (var p in parts) { s.Parts.Add(p); s.Full += p.Hp; p.OnDestroyed += _ => Broke(s); } if (parts.Length == 0) Debug.LogWarning("Site " + id + " has no props"); Centre(s); _all.Add(s); return s;
        }
        /// <summary>The wanted site closest to a point, or null.</summary>
        public static Site Nearest(Vector2 p, float range) { if (_here == null) return null; Site best = null; float bd = range; foreach (var s in _here._all) { if (s.Down || !s.Wanted) continue; foreach (var q in s.Parts) if (q != null && !q.Destroyed) { float d = q.DistanceTo(p); if (d < bd) { bd = d; best = s; } } } return best; }
        static void Centre(Site s) { Vector2 sum = default; int n = 0; foreach (var p in s.Parts) if (p != null && !p.Destroyed) { sum += p.Position; n++; } if (n > 0) s.At = sum / n; }

        void Broke(Site s)
        {
            foreach (var p in s.Parts) if (p != null && !p.Destroyed) { Vector2 last = s.At; Centre(s); StartCoroutine(Chain(s, last, 3)); return; }
            if (s.Down) return; s.Down = true; if (s.Bar != null) s.Bar.Progress01 = -1; StartCoroutine(Chain(s, s.At, 9)); Cut(s, false); s.Raise();
        }
        /// <summary>Bring a site down from the script. Quiet leaves the ruin, the dark and the dead machines without any show.</summary>
        public void Fall(Site s, bool quiet)
        {
            if (s.Down) return; if (!quiet) { foreach (var p in s.Parts.ToArray()) if (p != null && !p.Destroyed) p.TakeDamage(new DamageInfo { Amount = 1e6f, Kind = DamageKind.Script, Point = p.Position }); return; }
            s.Down = true; if (s.Bar != null) s.Bar.Progress01 = -1; foreach (var p in s.Parts) if (p != null && !p.Destroyed) Ruin(p); Cut(s, true);
        }
        /// <summary>Leave a prop as it looks once broken, without any noise.</summary>
        public static void Ruin(Prop p) { p.Destroyed = true; p.Hp = 0; p.SetState("ruin"); if (p.State != "ruin") { World.I.Forget(p); World.I.PropsChanged(); Destroy(p.gameObject); } }

        void Cut(Site s, bool quiet)
        {
            foreach (var t in s.LampTags) foreach (var p in World.I.Tagged(t)) Douse(p, quiet ? -1 : Vector2.Distance(p.Position, s.At) / s.Speed);
            foreach (var c in s.Circles) Blackout(c, c.z, s.Speed, quiet, s.At);
            foreach (var t in s.UnitTags) foreach (var u in Unit.WithTag(t)) if (quiet) u.Despawn(); else Dead(u, Mathf.Min(2.6f, Vector2.Distance(u.Position, s.At) / s.Speed) + Random.Range(0.1f, 0.6f));
            foreach (var w in _wires) if (w.Site == s.Id) { w.Live = false; w.Drop = quiet ? 1 : 0; if (!quiet) StartCoroutine(Surge(w)); else { w.Glow = 0; Hang(w); } }
        }

        // ---- the look of it: sparks and smoke as it weakens, transformers going up one after another at the end
        void Update()
        {
            float dt = Time.deltaTime; for (int i = 0; i < _all.Count; i++)
            {
                var s = _all[i]; if (s.Down) continue; float k = s.Hp01; if (k < s.Seen - 0.001f) { if (s.Bar != null && s.Bar.State == ObjectiveState.Active) s.Bar.Progress01 = 1 - k; s.Seen = k; }
                int stage = k < 0.3f ? 3 : k < 0.55f ? 2 : k < 0.8f ? 1 : 0; if (stage <= s.Stage) continue; s.Stage = stage; var p = Standing(s); if (p == null) continue; Vector2 at = p.Position + Random.insideUnitCircle * p.Reach * 0.5f;
                Fx.Play("impact_arc", at, 0, 2, 1.2f); Fx.Loop("sparks", at, 0.8f, 90, p.transform, 1.4f); Fx.Light(at, Spark, 9, 1.8f, 0.3f, 1.2f); AudioDirector.Play("impact_arc", at); if (stage == 2) Fx.Loop("smolder", at, 1.2f, 90, p.transform, 1.6f); if (stage == 3) Fx.Loop("fire_loop", at, 0.8f, 90, p.transform, 0.6f);
            }
            TickDark(dt); TickDead(dt); TickWires(dt); TickWelder();
        }
        Unit _welder; int _welds;
        /// <summary>An arc welder only looks for machines. Pointed at a site it shorts the thing out, which is what an engineer would do.</summary>
        void TickWelder()
        {
            var rigs = SquadController.I != null ? SquadController.I.Rigs : null; if (rigs == null || Battle.I == null) return; for (int r = 0; r < rigs.Count; r++)
            {
                var u = rigs[r]; var w = u.Primary; if (w == null || w.Def.Projectile != ProjectileKind.Arc) continue; if (u != _welder) { _welder = u; _welds = w.Shots; return; } int n = w.Shots - _welds; _welds = w.Shots; if (n <= 0 || !u.Control.HasAim) return;
                for (int i = 0; i < _all.Count; i++)
                {
                    var s = _all[i]; if (s.Down) continue; for (int k = 0; k < s.Parts.Count; k++)
                    {
                        var p = s.Parts[k]; if (p == null || p.Destroyed || p.DistanceTo(u.Control.AimPoint) > 1.6f || p.DistanceTo(u.Pos) > u.PrimaryRange) continue; var mz = u.Muzzle(false, w.Shots); Vector2 from = mz, dir = (p.Position - from).normalized, at = from + dir * Mathf.Max(0.5f, p.DistanceTo(from) + 0.5f);
                        Battle.I.Shots.BoltLine(from, mz.z, at, 1.4f, 1); Fx.Play("impact_arc", at + Random.insideUnitCircle * 0.5f, 0, 1.1f, 1.4f); p.TakeDamage(new DamageInfo { Amount = w.Def.DamageAmount * u.DamageMultiplier * 4 * n, Kind = DamageKind.Arc, Source = u, Point = at, Direction = dir }); return;
                    }
                }
                return;
            }
        }
        static readonly Color Spark = new Color(0.55f, 0.85f, 1);
        static Prop Standing(Site s) { foreach (var p in s.Parts) if (p != null && !p.Destroyed) return p; return null; }
        System.Collections.IEnumerator Chain(Site s, Vector2 at, int n)
        {
            float r = 3.2f; Fx.StopLoops(at, r + 2); Fx.Light(at, Spark, 22, 3.2f, 0.55f, 2); Fx.Play("explosion_large", at, 0, 1.1f, 0.6f); Fx.Shake(0.5f, at); AudioDirector.Play("explosion_large", at); AudioDirector.Play("impact_arc", at);
            for (int i = 0; i < n; i++)
            {
                yield return new WaitForSeconds(Random.Range(0.09f, 0.26f)); if (World.I == null) yield break; Vector2 p = at + Random.insideUnitCircle * r, q = at + Random.insideUnitCircle * r * 1.6f;
                if (Battle.I != null) Battle.I.Shots.BoltLine(p, 2.2f, q, 0.2f, 1); Fx.Play(i % 3 == 1 ? "explosion_medium" : i % 3 == 2 ? "explosion_small" : "sparks", p, 0, 1, 0.8f); Fx.Light(p, i % 3 == 0 ? Spark : new Color(1, 0.6f, 0.25f), 11, 1.6f, 0.22f, 1); AudioDirector.Play(i % 3 == 0 ? "impact_arc" : "explosion_small", p); Fx.Shake(0.12f, p);
            }
            if (n < 5) yield break; Fx.Loop("smoke_column", at, 1.25f, 150, null, 1); Fx.Loop("fire_loop", at + new Vector2(1.1f, -0.3f), 1, 70); Fx.Loop("fire_loop", at + new Vector2(-1.4f, 0.5f), 0.8f, 45);
        }

        // ---- lamps
        class Dark { public Prop P; public float T; public bool Done, Found; public int Tries; } readonly List<Dark> _dark = new List<Dark>(); float _darkTick;
        static MaterialPropertyBlock _mpb; static readonly int IdLamp = Shader.PropertyToID("_Lamp");
        /// <summary>Every lit prop in the circle fails, spreading outward from `from` (the centre when omitted).</summary>
        public void Blackout(Vector2 centre, float radius, float unitsPerSecond = 26, bool quiet = false, Vector2? from = null)
        {
            var o = from ?? centre; foreach (var p in World.I.AllProps) if (p.HasLamp && (p.Position - centre).sqrMagnitude < radius * radius) Douse(p, quiet ? -1 : Vector2.Distance(p.Position, o) / unitsPerSecond + Random.Range(0, 0.25f));
        }
        /// <summary>One lamp goes out after `delay` seconds, stuttering first. A negative delay means it has been out for a long time.</summary>
        public void Douse(Prop p, float delay = 0) { if (p.Destroyed || !p.HasLamp) return; foreach (var d in _dark) if (d.P == p) return; var n = new Dark { P = p, T = delay < 0 ? 0 : delay + 0.45f }; _dark.Add(n); if (delay < 0) Out(n); }
        void Out(Dark d)
        {
            d.Done = true; d.P.SetState("off"); if (d.P.State == "off") { d.Found = true; return; }
            // No unlit picture: cover the bulb and the windows instead.
            var body = d.P.transform.Find("body"); if (body != null) { if (_mpb == null) _mpb = new MaterialPropertyBlock(); _mpb.SetFloat(IdLamp, 0); body.GetComponent<MeshRenderer>().SetPropertyBlock(_mpb); } d.Found = Bulbs(d.P, false);
        }
        static bool Bulbs(Prop p, bool on) { bool any = false; foreach (Transform c in p.transform) if (c.name == "lamp") { c.gameObject.SetActive(on); any = true; } return any; }
        void TickDark(float dt)
        {
            if (_dark.Count == 0) return; bool slow = (_darkTick -= dt) <= 0; if (slow) _darkTick = 0.15f;
            for (int i = 0; i < _dark.Count; i++)
            {
                var d = _dark[i]; if (d.P == null || d.Done && (d.Found || !slow)) continue; if (d.Done) { d.Found = Bulbs(d.P, false); continue; }   // lamps are only built after dusk
                d.T -= dt; if (d.T > 0.45f) continue; if (d.T > 0) { int phase = (int)(d.T * 14); Bulbs(d.P, phase % 3 == 0); continue; }
                Out(d); Vector2 at = d.P.Position; float h = Mathf.Min(3, d.P.Height); Fx.Play("impact_arc", at, 0, 0.9f, h); Fx.Light(at, Spark, 5, 1.1f, 0.16f, h); AudioDirector.Play("impact_arc", at, 0.5f);
            }
        }

        // ---- machines
        class Dying { public Unit U; public float T; public bool Sick; } readonly List<Dying> _dying = new List<Dying>();
        /// <summary>A machine loses power: it stops shooting, stutters for a moment, then drops out of the sky or slumps.</summary>
        public void Dead(Unit u, float delay = 0) { foreach (var d in _dying) if (d.U == u) return; _dying.Add(new Dying { U = u, T = delay + 0.8f }); }
        void TickDead(float dt)
        {
            for (int i = _dying.Count - 1; i >= 0; i--)
            {
                var d = _dying[i]; var u = d.U; if (u == null || !u.Alive) { _dying.RemoveAt(i); continue; } d.T -= dt;
                if (d.T < 0.8f && !d.Sick) { d.Sick = true; u.HoldFire = true; u.SpeedMultiplier *= 0.35f; Fx.Play("impact_arc", u.Position, 0, 1.2f, u.Height + 0.6f); Fx.Light(u.Position, Spark, 6, 1.2f, 0.2f, u.Height + 0.6f); Fx.Loop("sparks", u.Position, 0.6f, 0.8f, u.transform, u.Height + 0.5f); AudioDirector.Play("impact_arc", u.Position); }
                if (d.T <= 0) { _dying.RemoveAt(i); u.Invulnerable = false; u.Kill(new DamageInfo { Amount = 1, Kind = DamageKind.Script, Point = u.Position }); }
            }
        }

        // ---- cables
        /// <summary>Cables slung between pylons. Live ones shimmer faintly after dark; a surge runs down them when their site falls.</summary>
        public class Wire { public string Site; public bool Live = true; internal float Glow = 1; internal Vector2[] Towers; internal float H; internal LineRenderer[] L; internal Material Mat; internal float[] Heights; internal float Spread, Sag, Drop = -1; }
        readonly List<Wire> _wires = new List<Wire>();
        public Wire Wires(Vector2[] towers, float height, string site = null, float spread = 0.62f, float sag = 0.9f) { var h = new float[towers.Length]; Array.Fill(h, height); return Wires(towers, h, site, spread, sag); }
        /// <summary>Same, each tower with its own height, e.g. low at the substation and high on the pylons.</summary>
        public Wire Wires(Vector2[] towers, float[] heights, string site = null, float spread = 0.62f, float sag = 0.9f)
        {
            float height = 0; foreach (float q in heights) height = Mathf.Max(height, q); var w = new Wire { Site = site, Towers = towers, H = height, L = new LineRenderer[6] }; w.Mat = new Material(Proc.Unlit); w.Heights = heights; w.Spread = spread; w.Sag = sag; int n = (towers.Length - 1) * Seg + 1;
            for (int k = 0; k < 6; k++)
            {
                bool shade = k >= 3; var l = new GameObject(shade ? "cable shadow" : "cable").AddComponent<LineRenderer>(); l.transform.SetParent(transform, false); l.sharedMaterial = shade ? Proc.Unlit : w.Mat; l.positionCount = n; l.widthMultiplier = shade ? 0.1f : 0.055f; l.textureMode = LineTextureMode.Stretch; l.startColor = l.endColor = shade ? new Color(0.02f, 0.03f, 0.05f, 0.2f) : new Color(0.07f, 0.08f, 0.1f, 0.9f);
                l.sortingLayerName = shade ? Layers.Shadow : Layers.Air; l.sortingOrder = shade ? 5 : -31500;
                w.L[k] = l;
            }
            Hang(w); _wires.Add(w); return w;
        }
        const int Seg = 9;
        /// <summary>Put the cables where the towers hold them. Once a site is down the end it held lies on the ground.</summary>
        void Hang(Wire w)
        {
            var site = w.Drop > 0 ? Find(w.Site) : null; int n = w.L[0].positionCount; float High(int t) => site != null && (w.Towers[t] - site.At).sqrMagnitude < 30 ? Mathf.Lerp(w.Heights[t], 0.1f, w.Drop * w.Drop) : w.Heights[t];
            for (int k = 0; k < 6; k++)
            {
                bool shade = k >= 3; float side = (k % 3 - 1) * w.Spread; for (int i = 0; i < n; i++)
                {
                    int s = Mathf.Min(i / Seg, w.Towers.Length - 2); float t = (i - s * Seg) / (float)Seg; Vector2 a = w.Towers[s], b = w.Towers[s + 1], p = Vector2.Lerp(a, b, t), d = (b - a).normalized, across = new Vector2(-d.y, d.x) * side; float h = Mathf.Max(0.08f, Mathf.Lerp(High(s), High(s + 1), t) - 4 * w.Sag * t * (1 - t) + (k % 3 == 1 ? 0.35f : 0));
                    w.L[k].SetPosition(i, shade ? (Vector3)(p + across + new Vector2(0.72f, -0.69f) * 0.9f * h) : Proj.Lift(p + across, h));
                }
            }
        }
        System.Collections.IEnumerator Surge(Wire w)
        {
            // Sparks run along the line, away from whichever end is nearer the failure.
            var s = Find(w.Site); Vector2[] t = w.Towers; bool back = s != null && (t[t.Length - 1] - s.At).sqrMagnitude < (t[0] - s.At).sqrMagnitude; float spark = 0;
            for (int i = 0; i < t.Length - 1; i++)
            {
                Vector2 a = back ? t[t.Length - 1 - i] : t[i], b = back ? t[t.Length - 2 - i] : t[i + 1]; float len = Vector2.Distance(a, b);
                for (float d = 0; d < len; d += Time.deltaTime * 34) { spark -= Time.deltaTime; if (spark <= 0) { spark = 0.04f; Vector2 p = Vector2.Lerp(a, b, d / len); float h = w.H - 3.6f * (d / len) * (1 - d / len); Fx.Play("impact_arc", p, 0, 0.8f, h); Fx.Light(p, Spark, 7, 1.3f, 0.12f, h); } yield return null; }
                Fx.Play("explosion_small", b, 0, 0.9f, w.H); Fx.Light(b, Spark, 12, 2.2f, 0.25f, w.H); AudioDirector.Play("impact_arc", b); if (Battle.I != null) Battle.I.Shots.BoltLine(b, w.H, b + Random.insideUnitCircle * 2, 0, 1);
            }
            w.Glow = 0;
        }
        float _wireTick; void TickWires(float dt)
        {
            foreach (var w in _wires) if (w.Drop >= 0 && w.Drop < 1) { w.Drop = Mathf.Min(1, w.Drop + dt * 1.5f); Hang(w); }
            if (_wires.Count == 0 || (_wireTick -= dt) > 0) return; _wireTick = 0.1f; float night = World.I.Weather != null ? World.I.Weather.Night01 : 0;
            foreach (var w in _wires) { if (!w.Live) w.Glow = Mathf.MoveTowards(w.Glow, 0, 0.05f); float g = w.Glow * night * (0.5f + 0.2f * Mathf.PerlinNoise(Time.time * 4, w.H)); var c = Color.Lerp(new Color(0.07f, 0.08f, 0.1f, 0.9f), new Color(0.45f, 0.62f, 0.85f, 0.95f), g); for (int k = 0; k < 3; k++) w.L[k].startColor = w.L[k].endColor = c; }
        }
    }
}
