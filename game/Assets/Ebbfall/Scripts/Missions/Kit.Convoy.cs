using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// A file of trucks with names, driven by ConvoyBrain along a path. Keeps the count, paints the names, halts them when trouble shows,
    /// lets one break down and be mended, and hands out markers.
    /// <code>
    /// var c = Convoy.Spawn(World.Path("road"), 12, "Patience", "Second Patience", "Mabel", "The Dog");      // head of the file 12 units along the path
    /// c.EscortRange = 22; c.StopRange = 11;                  // wait for the squad; stop while hostiles are this close
    /// c.Lost += t => Chatter("oda", "That was " + t.Name + ".");
    /// Goal("haul", "Escort the tankers", c.Markers, 4); while (c.Arrived &lt; c.Alive) { Progress("haul", c.Arrived); yield return null; }
    /// c.Halt = true; c.Take(World.Path("gorge")); c.Halt = false;         // switch roads: the new path should start where they stand
    /// var h = c.BreakDown(c.Trucks[2], 9); yield return h.Wait();         // it stops and smokes until somebody has stood by it; the Lamprey is three times as quick
    /// </code>
    /// </summary>
    public class Convoy : MonoBehaviour
    {
        public class Truck
        {
            public Unit Unit; public string Name; public int Index; internal TextMesh Sign; internal float SignA, HurtAt = -99;
            /// <summary>Broken down and waiting for a hook to be finished.</summary>
            public Hook Mending;
            /// <summary>Off on its own, see Stray. It is not waited for, halted or counted as the head of the file.</summary>
            public bool Astray; internal Vector2[] Back; internal bool Still, Short, Parked; internal float Again, Idle, Held; internal int Tries; internal Vector2 TriedAt;
            public bool Alive => Unit != null && Unit.Alive;
            public bool Arrived => Alive && !Astray && !Short && Unit.Brain != null && (Parked || Unit.Brain.Arrived);
            public ConvoyBrain Brain => Unit != null ? Unit.Brain as ConvoyBrain : null;
        }
        public readonly List<Truck> Trucks = new List<Truck>(); public Vector2[] Path { get; private set; }
        /// <summary>A truck was destroyed.</summary>
        public event Action<Truck> Lost;
        public int Alive { get { int n = 0; foreach (var t in Trucks) if (t.Alive) n++; return n; } }
        public int Arrived { get { int n = 0; foreach (var t in Trucks) if (t.Arrived) n++; return n; } }
        public bool AllArrived => Alive > 0 && Arrived == Alive;
        /// <summary>The living truck furthest along the road, or null.</summary>
        public Truck Lead { get { Truck best = null; foreach (var t in Trucks) if (t.Alive && !t.Astray && (best == null || t.Brain.Progress > best.Brain.Progress)) best = t; return best; } }
        public Truck Last { get { Truck best = null; foreach (var t in Trucks) if (t.Alive && !t.Astray && (best == null || t.Brain.Progress < best.Brain.Progress)) best = t; return best; } }
        /// <summary>How far along the path the head of the file is, in units.</summary>
        public float Distance => Lead?.Brain.Progress ?? 0;
        public Vector2 Head => Lead != null ? Lead.Unit.Position : Vector2.zero;
        /// <summary>Why the lead is standing: null, "enemy", "escort", "blocked", "halt" or "mending".</summary>
        public string Waiting { get { var l = Lead; return l == null ? null : _halt ? "halt" : l.Unit.Frozen ? "mending" : l.Brain.Waiting; } }
        /// <summary>Stop the head of the file; the rest close up behind it.</summary>
        public bool Halt { get => _halt; set { _halt = value; Apply(); } } bool _halt;
        /// <summary>The head waits until a squad rig is this near. 0: never waits.</summary>
        public float EscortRange { get => _escort; set { _escort = value; Apply(); } } float _escort = 22;
        /// <summary>Everyone stops while a hostile vehicle is this near to them. 0: never stops.</summary>
        public float StopRange { get => _stop; set { _stop = value; Apply(); } } float _stop = 11;
        /// <summary>1 is the truck's own top speed.</summary>
        public float Speed { get => _speed; set { _speed = value; Apply(); } } float _speed = 0.8f;
        /// <summary>Scales damage taken, so a mission can be kind to its passengers.</summary>
        public float Armour { get => _armour; set { _armour = value; Apply(); } } float _armour = 1;

        // The brain skips legs it cannot reach, so a truck held in front of a road block ends up calling the far end reached. Send it on again from where it stands,
        // a limited number of times, in case the road really does end short. Trucks that a mission has sent down roads of their own are left alone.
        void Resume(Truck t)
        {
            if (!t.Alive || t.Parked) return; if (t.Astray || t.Back != null || t.Brain == null || Path == null || Path.Length == 0 || t.Brain.Order.Path != Path) { t.Short = false; t.Idle = 0; return; }
            // Nose to tail behind the others at the end of the road is as good as there.
            if (!t.Brain.Arrived && Arrived > 0 && !t.Unit.Frozen && t.Unit.Velocity.sqrMagnitude < 1.5f && (t.Unit.Position - Path[^1]).sqrMagnitude < 110) { t.Idle += Time.deltaTime; if (t.Idle > 2.5f) { t.Parked = true; t.Unit.Brain.SetOrder(Order.MoveTo(t.Unit.Position)); return; } } else t.Idle = 0;
            if ((t.Unit.Position - t.TriedAt).sqrMagnitude > 9) { t.TriedAt = t.Unit.Position; t.Tries = 0; } bool far = t.Brain.Arrived && (t.Unit.Position - Path[^1]).sqrMagnitude > 200; if (!far)
            {
                // Legs it skipped can also send it round the houses, with its head further along the road than its wheels. Put it back on the nearest bit of road.
                t.Short = false; if (t.Brain.Arrived || t.Unit.Frozen || Time.time < t.Again) return; if ((PointAt(Path, t.Brain.Progress, out _) - t.Unit.Position).sqrMagnitude <= 150) { t.Again = Time.time + 0.5f; return; }
                t.Again = Time.time + (t.Tries++ < 3 ? 1 : 6); t.Unit.Brain.SetOrder(Order.FollowPath(Path)); return;
            }
            t.Short = t.Tries < 15; if (!t.Short || t.Unit.Frozen || Time.time < t.Again) return; t.Again = Time.time + 1; t.Tries++; t.Unit.Brain.SetOrder(Order.FollowPath(Path)); t.Short = t.Unit.Brain.Arrived;
        }

        public static Convoy Spawn(Vector2[] path, float headAt, params string[] names) => Spawn("tanker", path, headAt, 6, names);
        public static Convoy Spawn(string unit, Vector2[] path, float headAt, float gap, params string[] names)
        {
            var c = new GameObject("Convoy").AddComponent<Convoy>(); if (World.I != null) c.transform.SetParent(World.I.transform, false); c.Path = path;
            for (int i = 0; i < names.Length; i++)
            {
                float d = Mathf.Max(0.5f, headAt - i * gap); Vector2 p = PointAt(path, d, out float h); c.Add(Unit.Spawn(unit, p, h, Team.Halyard, "convoy"), names[i]);
            }
            c.Apply(); return c;
        }
        /// <summary>Take on a truck that already exists, e.g. one just set free.</summary>
        public Truck Add(Unit u, string name)
        {
            var t = new Truck { Unit = u, Name = name, Index = Trucks.Count }; u.Label = name; u.Tag = "convoy"; Trucks.Add(t); u.OnDestroyed += (x, d) => { if (t.Mending != null) Destroy(t.Mending.gameObject); Lost?.Invoke(t); }; t.Sign = Painted.Text(transform, name, 0.46f, new Color(1, 0.93f, 0.8f), "BarlowCondensed-SemiBold"); Painted.Fade(t.Sign, 0); u.Brain.SetOrder(Order.FollowPath(Path)); Set(t, t == Lead, true); return t;
        }
        /// <summary>Send everyone down another road. The path should start near where they stand.</summary>
        public void Take(Vector2[] path) { Path = path; foreach (var t in Trucks) t.Parked = false; foreach (var t in Trucks) if (t.Alive) t.Unit.Brain.SetOrder(Order.FollowPath(path)); Apply(); }
        // Only the head of the file waits for the squad or is halted; the others close up behind it. `force` writes everything; otherwise only what changed
        // since last time, so a mission may freeze a truck of its own accord.
        void Apply(bool force = true) { var l = Lead; foreach (var t in Trucks) Set(t, t == l, force); }
        void Set(Truck t, bool head, bool force)
        {
            if (!t.Alive || t.Brain == null) return; var b = t.Brain; b.EscortRange = head ? _escort : 0; bool still = _halt && head || t.Mending != null && !t.Mending.Done; if (force || still != t.Still) { t.Still = still; t.Unit.Frozen = still; }
            if (!force) return; b.Spacing = 6.5f; b.StopForEnemies = _stop > 0 && !t.Astray; b.StopRange = _stop; t.Unit.SpeedMultiplier = _speed; t.Unit.DamageTakenMultiplier = _armour;
        }
        /// <summary>Hull points a second that a truck's crew patches onto any squad rig parked beside it, once nobody has hit that rig for four seconds. 0: none.</summary>
        public float Mends; float _spark;
        void Mend()
        {
            if (Mends <= 0 || SquadController.I == null) return; _spark -= Time.deltaTime; bool any = false;
            foreach (var r in SquadController.I.Rigs) { if (r.Hp >= r.MaxHp || Time.time - r.LastHitAt < 4) continue; foreach (var t in Trucks) if (t.Alive && (t.Unit.Position - r.Position).sqrMagnitude < 36) { r.Heal(Mends * Time.deltaTime); if (_spark <= 0) { any = true; Fx.Play("sparks", r.Position + UnityEngine.Random.insideUnitCircle * r.Def.Radius * 0.7f, 90, 0.5f, 0.7f); } break; } }
            if (any) { _spark = Random.Range(0.25f, 0.8f); AudioDirector.Play("repair", Head, 0.35f); }
        }
        /// <summary>One truck loses the file and drives off along another path. Bring it back with Recall.</summary>
        public void Stray(Truck t, Vector2[] path) { t.Astray = true; t.Unit.Brain.SetOrder(Order.FollowPath(path)); Set(t, t == Lead, true); }
        /// <summary>A strayed truck drives back along a path that ends on the road behind the others, and is one of the file again when it gets there.</summary>
        public void Recall(Truck t, Vector2[] back) { if (!t.Alive) return; t.Back = back; t.Unit.Brain.SetOrder(Order.FollowPath(back)); Set(t, t == Lead, true); }
        /// <summary>One truck goes through the crust to its axles. Like BreakDown, but any rig can winch it out and the Bulwark is twice as quick.</summary>
        public Hook Bog(Truck t, float seconds)
        {
            Vector2 at = t.Unit.Position; Fx.Play("dust_land", at, 0, 1.6f); Fx.Play("collapse", at, 0, 0.7f); Fx.Decal("crater", at, 40, 1.8f, 600); AudioDirector.Play("land_thud", at); var h = Hook.At(at, 4.4f, seconds); h.Follow = t.Unit.transform; h.Slip = 0.15f; h.Quick = u => u.Def.Id == "bulwark" ? 2 : 1; h.Cable(at, 0.9f); t.Mending = h; _halt = true; Apply();
            h.OnDone = u => { if (!t.Alive) return; AudioDirector.Play("horn", t.Unit.Position); t.Mending = null; _halt = false; Apply(); }; return h;
        }
        /// <summary>One truck gives out where it stands. Finish the returned hook to get it going. The rest wait for it.</summary>
        public Hook BreakDown(Truck t, float seconds)
        {
            Fx.Play("explosion_small", t.Unit.Position, 0, 0.6f, 0.8f); Fx.Loop("steam", t.Unit.Position, 1.2f, 600, t.Unit.transform, 0.9f); AudioDirector.Play("bump", t.Unit.Position); var h = Hook.At(t.Unit.Position, 4.2f, seconds); h.Follow = t.Unit.transform; h.Slip = 0; h.Quick = u => u.Def.Id == "lamprey" ? 3 : 1; h.Cable(t.Unit.Position, 0.9f); t.Mending = h; _halt = true; Apply();
            h.OnDone = u => { if (!t.Alive) return; Fx.StopLoops(t.Unit.Position, 1.5f); Fx.Play("weld_pulse", t.Unit.Position, 0, 3); t.Unit.Heal(t.Unit.MaxHp * 0.35f); AudioDirector.Play("horn", t.Unit.Position); t.Mending = null; _halt = false; Apply(); }; return h;
        }
        /// <summary>Ahead of the lead truck while they roll; on it when it waits for the squad; on any truck an enemy has held up for three seconds; on a truck that needs mending when one does.</summary>
        public IEnumerable<Vector2> Markers()
        {
            foreach (var t in Trucks) if (t.Alive && t.Mending != null && !t.Mending.Done) { yield return t.Unit.Position; yield break; }
            foreach (var t in Trucks) if (t.Alive && t.Held > 3) { yield return t.Unit.Position; yield break; }
            var l = Lead; if (l != null && !l.Arrived) yield return l.Brain.Waiting == "escort" ? l.Unit.Position : PointAt(Path, l.Brain.Progress + 9, out _);
        }
        /// <summary>A point this many units along a path, and the heading there.</summary>
        public static Vector2 PointAt(Vector2[] path, float d, out float heading)
        {
            for (int i = 0; i < path.Length - 1; i++) { Vector2 ab = path[i + 1] - path[i]; float l = ab.magnitude; if (d <= l || i == path.Length - 2) { heading = Proj.Heading(ab); return path[i] + ab * Mathf.Clamp01(d / Mathf.Max(0.01f, l)); } d -= l; } heading = 0; return path[0];
        }
        /// <summary>How far along a path the point nearest to p is.</summary>
        public static float Measure(Vector2[] path, Vector2 p) { MapBuilder.DistanceToLine(path, p, out float t); int n = (int)t; float s = 0; for (int i = 1; i <= n && i < path.Length; i++) s += (path[i] - path[i - 1]).magnitude; return n < path.Length - 1 ? s + (path[n + 1] - path[n]).magnitude * (t - n) : s; }
        /// <summary>Show every name whatever the player is doing, for a roll call.</summary>
        public bool RollCall;
        public static float Length(Vector2[] path) { float s = 0; for (int i = 1; i < path.Length; i++) s += (path[i] - path[i - 1]).magnitude; return s; }

        void OnEnable() => GameEvents.UnitDamaged += Hurt; void OnDisable() => GameEvents.UnitDamaged -= Hurt;
        void Hurt(Unit u, DamageInfo d) { foreach (var t in Trucks) if (t.Unit == u) t.HurtAt = Time.time; }
        /// <summary>Last time any truck was hit.</summary>
        public float LastHurt { get { float m = -99; foreach (var t in Trucks) m = Mathf.Max(m, t.HurtAt); return m; } }
        void LateUpdate()
        {
            foreach (var t in Trucks) if (t.Back != null && (!t.Alive || t.Brain.Arrived)) { t.Back = null; if (!t.Alive) continue; t.Astray = false; t.Unit.Brain.SetOrder(Order.FollowPath(Path)); }
            foreach (var t in Trucks) { Resume(t); t.Held = t.Alive && !t.Astray && t.Brain != null && t.Brain.Waiting == "enemy" ? t.Held + Time.deltaTime : 0; } Apply(false); Mend(); var me = SquadController.I != null ? SquadController.I.Active : null; bool cut = SquadController.I == null || !SquadController.I.InputEnabled, over = MissionDirector.I == null || MissionDirector.I.Over;
            foreach (var t in Trucks)
            {
                if (!t.Alive) { if (t.Sign != null) { Destroy(t.Sign.gameObject); t.Sign = null; } continue; } float near = me != null ? (me.Position - t.Unit.Position).magnitude : 99, want = cut ? 0 : Mathf.Clamp01((11 - near) / 3) * 0.95f; if (Time.time - t.HurtAt < 2.5f && !cut) want = 1; if (me != null && near < 2.4f) want = 0; if (RollCall) want = 1;
                // The report follows the last shot at once, and the names would stand behind it.
                if (over) { t.SignA = 0; Painted.Fade(t.Sign, 0); HudNear.Sign(t.Unit, t.Name, 0); continue; } t.SignA = Mathf.MoveTowards(t.SignA, want, Time.deltaTime * 2.5f); if (t.SignA > 0.01f) t.Sign.transform.position = new Vector3(t.Unit.Position.x, t.Unit.Position.y - 2.0f, 0); Painted.Fade(t.Sign, HudNear.Sign(t.Unit, t.Name, t.SignA) ? 0 : t.SignA);
            }
        }
    }
}
