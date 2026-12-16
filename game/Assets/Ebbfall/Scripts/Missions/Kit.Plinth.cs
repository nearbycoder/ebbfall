using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Timber pads with a stencilled picture of what can stand on them. Stop a rig on one for a few seconds and the crew raise it:
    /// a gun that fights for you, a wall of sandbags, or a repair buoy. Kits are shared, so there are never enough for every pad.
    /// <code>
    /// Plinth.Place("gate", PlinthKind.Gun, at, 90);             // faces north
    /// Plinth.Kits = 3; Plinth.Offer(true);                      // between attacks: lanterns lit, rings shown on the empty pads
    /// Goal("raise", "Raise defences", Plinth.Markers, 3);        // markers on the pads still open while there are kits
    /// Plinth.Raised += p =&gt; Progress("raise", ++n);
    /// Plinth.Offer(false);                                      // the attack is here: rings gone, what stands stays
    /// string save = Plinth.Save();  Plinth.Load(save);           // checkpoints: names of what stands, "gate,well"
    /// </code>
    /// </summary>
    public enum PlinthKind { Gun, Wall, Buoy }

    public class Plinth : MonoBehaviour
    {
        static readonly List<Plinth> _all = new List<Plinth>(); public static IReadOnlyList<Plinth> All => _all;
        /// <summary>Kits left to spend. At zero the open pads go dark.</summary>
        public static int Kits { get => _kits; set { _kits = value; foreach (var p in _all) p.Refresh(); } } static int _kits;
        public static bool Offered { get; private set; }
        /// <summary>Something has been raised by a rig (not by Load).</summary>
        public static Action<Plinth> Raised;
        /// <summary>Something raised has been destroyed; its pad is open again at the next Offer.</summary>
        public static Action<Plinth> Lost;

        public string Name; public PlinthKind Kind; public float Heading, Seconds = 3; public bool Standing { get; private set; }
        public Vector2 At => transform.position;
        /// <summary>The friendly gun on this pad, if any.</summary>
        public Unit Gun { get; private set; } readonly List<Prop> _wall = new List<Prop>(); public const float BuoyRadius = 6;
        Hook _hook; SpriteRenderer[] _lanterns; Light2D _light; float _work;

        public static Plinth Place(string name, PlinthKind kind, Vector2 at, float heading = 90, float seconds = 3)
        {
            if (_all.Count > 0 && _all[0] == null) Reset(); var go = new GameObject("Plinth " + name); go.transform.SetParent(World.I.transform, false); go.transform.position = at; var p = go.AddComponent<Plinth>(); p.Name = name; p.Kind = kind; p.Heading = heading; p.Seconds = seconds; p.Build(); _all.Add(p); return p;
        }
        static void Reset() { _all.Clear(); _kits = 0; Offered = false; Raised = null; Lost = null; }
        void OnDestroy() { _all.Remove(this); if (_all.Count == 0) Reset(); }

        /// <summary>Open or close the pads for building.</summary>
        public static void Offer(bool on) { Offered = on; foreach (var p in _all) p.Refresh(); }
        public static IEnumerable<Vector2> Markers() { if (Offered && _kits > 0) foreach (var p in _all) if (!p.Standing) yield return p.At; }
        public static string Save() { var b = new StringBuilder(); foreach (var p in _all) if (p.Standing) { if (b.Length > 0) b.Append(','); b.Append(p.Name); } return b.ToString(); }
        public static void Load(string names) { if (string.IsNullOrEmpty(names)) return; foreach (var n in names.Split(',')) { var p = _all.Find(x => x.Name == n); if (p != null) p.Raise(true); } }

        void Build()
        {
            var pad = Proc.Renderer("pad", transform, Pad(Kind), Proc.Lit, Layers.Decal, 300); pad.transform.localRotation = Quaternion.Euler(0, 0, Kind == PlinthKind.Wall ? Heading - 90 : 0); _lanterns = new SpriteRenderer[4];
            for (int i = 0; i < 4; i++) { Vector2 c = new Vector2(i % 2 == 0 ? -1.62f : 1.62f, i < 2 ? -1.62f : 1.62f); var post = Proc.Renderer("stake", transform, Stake, Proc.Lit, Layers.World, Layers.SortY(At.y + c.y)); post.transform.localPosition = c + new Vector2(0, 0.28f); var g = Proc.Renderer("flame", transform, Proc.Glow, Proc.Additive, Layers.World, Layers.SortY(At.y + c.y, 1)); g.transform.localPosition = c + new Vector2(0, 0.52f); g.transform.localScale = Vector3.one * 0.9f; _lanterns[i] = g; }
            _light = new GameObject("light").AddComponent<Light2D>(); _light.transform.SetParent(transform, false); _light.lightType = Light2D.LightType.Point; _light.pointLightInnerRadius = 0.5f; _light.pointLightOuterRadius = 4.6f; _light.falloffIntensity = 0.7f; _light.color = new Color(1, 0.7f, 0.36f); _light.shadowsEnabled = false; Refresh();
        }
        void Refresh()
        {
            bool open = Offered && !Standing && _kits > 0; foreach (var l in _lanterns) l.enabled = open; _light.enabled = open;
            if (open && _hook == null) { _hook = Hook.At(At, 2.3f, Seconds, u => Raise(false)); _hook.Who = u => u.IsPlayerControlled || SquadController.I.Active == u || u.Brain is SquadmateBrain && u.Control.Move.sqrMagnitude < 0.01f && SquadController.I.Order == SquadOrder.Hold; _hook.Quick = u => u.Def.Id == "lamprey" ? 1.8f : 1; }
            else if (!open && _hook != null && !_hook.Done) { Destroy(_hook.gameObject); _hook = null; } else if (_hook != null && _hook.Done) _hook = null;
        }
        void Update()
        {
            if (_hook == null) return; float now = Time.time; for (int i = 0; i < 4; i++) _lanterns[i].color = new Color(1, 0.72f, 0.34f, 0.7f + 0.3f * Mathf.PerlinNoise(now * 4, i * 5 + At.x)); _light.intensity = 0.75f + 0.2f * Mathf.PerlinNoise(now * 3, At.y);
            // The crew are at it: sparks, dust and hammering.
            if (_hook.By == null || (_work -= Time.deltaTime) > 0) return; _work = Random.Range(0.14f, 0.3f); Vector2 p = At + Random.insideUnitCircle * 1.2f; if (Kind == PlinthKind.Wall) Fx.Play("track_dust", p, Random.value * 360, 1.1f); else Fx.Play("weld_spark", p, 0, 1.1f, 0.5f); AudioDirector.Play(Kind == PlinthKind.Wall ? "impact_dirt" : "impact_metal", p, 0.4f, 0.2f);
        }

        /// <summary>Put it up. `quiet`: it has been there for hours (checkpoints), nothing is spent and nothing is announced.</summary>
        public void Raise(bool quiet)
        {
            if (Standing) return; Standing = true; Vector2 at = At; if (!quiet) _kits--;
            switch (Kind)
            {
                case PlinthKind.Gun: Gun = Unit.Spawn("tollgun", at, Heading, Team.Halyard, "plinth"); Gun.Label = "Town gun"; Gun.Secondary = new WeaponSlot(WeaponCatalog.Copy("skiff_flak"), true); Gun.MaxHp = Gun.Hp = 420; Gun.OnDestroyed += (u, d) => Gone(); Gun.Brain?.SetOrder(Order.Guard(at, 18)); break;
                case PlinthKind.Buoy: Battle.Ensure().Fields.AddRepair(at, BuoyRadius, 1e6f, Team.Halyard, 0.03f); break;
                default:
                    // Sandbags only come lying down, so a wall facing east or west is built of stacked tyres.
                    bool flat = Mathf.Abs(Proj.Dir(Heading).y) > 0.7f; int n = flat ? 3 : 4; for (int i = 0; i < n; i++) { float k = i - (n - 1) * 0.5f; var w = World.I.SpawnProp(flat ? "sandbags" : "tyre_stack", at + (flat ? new Vector2(k * 2.75f, -Mathf.Abs(k) * 0.35f) : new Vector2(Mathf.Abs(k) * 0.2f, k * 1.5f)), 0); w.Hp = 420; _wall.Add(w); w.OnDestroyed += x => { _wall.Remove(x); if (_wall.Count == 0) Gone(); }; } break;
            }
            if (quiet) { Refresh(); return; }
            Fx.Play("dust_land", at, 0, 1.6f); if (Kind != PlinthKind.Wall) Fx.Play("weld_pulse", at, 0, 2); Fx.Shake(0.12f, at); AudioDirector.Play("ram", at, 0.7f); AudioDirector.Play("repair", at); Kits = _kits; Raised?.Invoke(this);
        }
        void Gone() { Standing = false; Gun = null; Refresh(); Lost?.Invoke(this); }

        // ---- planks, straps and a worn stencil ----
        static Sprite Stake => Proc.Make("pad_stake", 16, 40, 64, (x, y) => { float d = Proc.Box(x, y + 0.25f, 0.14f, 0.9f, 0.05f), cap = Proc.Box(x, y - 0.82f, 0.36f, 0.3f, 0.08f); Color c = Proc.Over(Color.clear, new Color(0.08f, 0.07f, 0.07f), Mathf.Min(d, cap) - 0.06f); c = Proc.Over(c, new Color(0.26f, 0.2f, 0.15f), d); return Proc.Over(c, new Color(0.5f, 0.33f, 0.14f), cap); });
        static Sprite Pad(PlinthKind kind) => Proc.Make("pad_" + kind, 240, 240, 64, (x, y) =>
        {
            const float H = 0.455f; float edge = Proc.Box(x, y, H, H, 0.012f) + (Mathf.PerlinNoise(x * 30 + 9, y * 30 + 4) - 0.5f) * 0.012f; float shade = Mathf.Clamp01(1 - Mathf.Max(0, Proc.Box(x - 0.015f, y + 0.02f, H, H, 0.03f)) * 45) * 0.45f; Color c = new Color(0, 0, 0, edge > 0 ? shade : 0);
            float row = (y + 0.5f) * 9, n = Mathf.Floor(row), f = row - n, joint = Mathf.Abs(Mathf.Repeat(x * 2.2f + n * 0.37f, 1) - 0.5f), tone = 0.72f + 0.5f * Mathf.PerlinNoise(n * 3.7f + 1, Mathf.Floor(x * 2.2f + n * 0.37f) * 5 + 2), grain = Mathf.PerlinNoise(x * 9 + n * 13, y * 90) * 0.35f + 0.8f;
            var wood = new Color(0.37f, 0.3f, 0.235f) * tone * grain; if (f < 0.07f || joint > 0.492f) wood *= 0.35f; else if (f > 0.9f) wood *= 1.18f; wood.a = 1; float strap = Mathf.Abs(Mathf.Abs(x) - 0.4f) - 0.024f; if (strap < 0) { wood = new Color(0.22f, 0.21f, 0.21f) * grain; if (Mathf.Abs(f - 0.5f) < 0.16f && Mathf.Abs(strap + 0.024f) < 0.009f) wood *= 1.9f; } wood.a = 1; c = Proc.Over(c, wood, edge * 0.5f);
            float wear = Mathf.Clamp01((Mathf.PerlinNoise(x * 26 + 5, y * 26 + 8) * 0.6f + Mathf.PerlinNoise(x * 70, y * 70 + 3) * 0.4f) * 3.4f - 0.95f), ink = Stencil(kind, x * 1.28f, y * 1.28f); float a = Mathf.Clamp01(0.5f - ink * 130) * wear * (f < 0.07f ? 0.3f : 1) * 0.92f; var paint = kind == PlinthKind.Gun ? new Color(0.86f, 0.42f, 0.24f) : kind == PlinthKind.Wall ? new Color(0.88f, 0.82f, 0.68f) : new Color(0.46f, 0.8f, 0.72f); var r = Color.Lerp(c, paint, a * Mathf.Clamp01(-edge * 60)); r.a = c.a; return r;
        });
        static float Stencil(PlinthKind k, float x, float y)
        {
            float R(float px, float py) => Mathf.Sqrt((x - px) * (x - px) + (y - py) * (y - py)); switch (k)
            {
                case PlinthKind.Gun: { float barrel = Mathf.Min(Proc.Box(x - 0.07f, y - 0.2f, 0.032f, 0.17f, 0.006f), Proc.Box(x + 0.07f, y - 0.2f, 0.032f, 0.17f, 0.006f)), brake = Mathf.Min(Proc.Box(x - 0.07f, y - 0.35f, 0.05f, 0.035f, 0.006f), Proc.Box(x + 0.07f, y - 0.35f, 0.05f, 0.035f, 0.006f)), body = Mathf.Max(R(0, -0.1f) - 0.2f, 0.045f - R(0, -0.1f)); return Mathf.Min(Mathf.Min(barrel, brake), body); }
                case PlinthKind.Wall: { float best = 9; for (int row = 0; row < 3; row++) for (int i = -1; i <= 1; i++) { float cx = i * 0.25f + (row == 1 ? 0.125f : 0), cy = (row - 1) * 0.15f; if (Mathf.Abs(cx) > 0.3f) continue; best = Mathf.Min(best, Proc.Box(x - cx, y - cy, 0.112f, 0.06f, 0.045f)); } return best; }
                default: { float a = Proc.Box(x, y, 0.07f, 0.22f, 0.012f), b = Proc.Box(x, y, 0.22f, 0.07f, 0.012f), ring = Mathf.Abs(R(0, 0) - 0.31f) - 0.026f; return Mathf.Min(Mathf.Min(a, b), ring); }
            }
        }
    }
}
