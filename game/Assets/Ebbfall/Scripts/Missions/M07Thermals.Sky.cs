using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// What makes the canyons deep and the air worth flying in: evening shade and blue distance below the rim, cloud wisps under the aircraft,
    /// shadows that fall away when the ground does, rising air, gulls, and rock that hides a low aircraft from the batteries on the rim.
    /// </summary>
    public class CanyonSky : MonoBehaviour
    {
        public static CanyonSky I { get; private set; }
        MapData _map; Texture2D _shadeTex; Sprite _shadeSprite; float _floor;
        public static CanyonSky Create(float floor) { var s = World.I.gameObject.AddComponent<CanyonSky>(); I = s; s._map = World.I.Map; s._floor = floor; s.BuildShade(); s.BuildWisps(); return s; }
        void OnDestroy() { if (I == this) I = null; Destroy(_shadeTex); Destroy(_shadeSprite); }

        // ---- shade and distance, worked out once from the relief
        void BuildShade()
        {
            const int K = 2; int w = _map.W * K, h = _map.H * K; var px = new Color32[w * h]; Vector2 sun = new Vector2(-0.722f, 0.692f); const float Low = 2.1f;   // how long evening shadows are for each unit of height
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++)
            {
                Vector2 p = new Vector2((x + 0.5f) / K, (y + 0.5f) / K); float z = _map.HeightAt(p), shade = 0; for (float d = 0.9f; d < 19; d *= 1.32f) { float over = _map.HeightAt(p + sun * d) - z - d / Low; if (over > 0) { shade = Mathf.Max(shade, Mathf.Clamp01(over / (0.5f + d * 0.07f))); if (shade >= 1) break; } }
                float low = Mathf.Clamp01(-z / -_floor), n = Mathf.PerlinNoise(p.x * 0.09f, p.y * 0.09f); float dark = Mathf.Clamp01(shade * Mathf.Lerp(0.28f, 0.42f, low) + low * low * 0.24f), veil = low * low * Mathf.Lerp(0.18f, 0.32f, n) * Mathf.Lerp(0.55f, 1, shade), a = 1 - (1 - dark) * (1 - veil);
                if (a < 0.004f || p.y > 198) { px[y * w + x] = new Color32(20, 34, 66, 0); continue; } float q = veil / a; px[y * w + x] = new Color32((byte)Mathf.Lerp(12, 104, q), (byte)Mathf.Lerp(22, 132, q), (byte)Mathf.Lerp(52, 176, q), (byte)(a * 255));
            }
            _shadeTex = new Texture2D(w, h, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, name = "canyon shade" }; _shadeTex.SetPixels32(px); _shadeTex.Apply(false, true); _shadeSprite = Sprite.Create(_shadeTex, new Rect(0, 0, w, h), Vector2.zero, K, 0, SpriteMeshType.FullRect);
            Proc.Renderer("canyon shade", transform, _shadeSprite, Proc.Unlit, Layers.Air, -31990);
        }

        // ---- thin cloud lying in the canyon, between the aircraft and the floor
        struct Wisp { public SpriteRenderer S; public Vector2 P; public float A, W; } readonly List<Wisp> _wisps = new List<Wisp>();
        void BuildWisps()
        {
            for (int i = 0; i < 30; i++)
            {
                float s = 34 + i * 4.1f; Vector2 p = M07Thermals.Spot(s, Random.Range(-9f, 9f)); var r = Proc.Renderer("wisp", transform, Proc.Puff, Proc.Unlit, Layers.Air, -31980 + i); float size = Random.Range(8f, 17f); r.transform.localScale = new Vector3(size, size * Random.Range(0.38f, 0.6f), 1); r.transform.localRotation = Quaternion.Euler(0, 0, Random.Range(-28f, 28f)); r.flipX = i % 2 == 0; r.color = Color.clear;
                _wisps.Add(new Wisp { S = r, P = p, A = Random.Range(0.10f, 0.22f), W = Random.value * 6.28f });
            }
        }

        // ---- rising air
        internal class Puff { public SpriteRenderer S; public float T, Turn, R, Life, Size; public bool Mote; } internal class Bird { public SpriteRenderer S; public float Turn, R, H, Beat; }
        public class Column { public Vector2 At; public float R; internal List<Puff> Dust = new List<Puff>(); internal List<Bird> Birds = new List<Bird>(); public bool Felt; }
        readonly List<Column> _cols = new List<Column>(); public IReadOnlyList<Column> Columns => _cols;
        public Column AddThermal(Vector2 at, float radius, int gulls = 3)
        {
            var c = new Column { At = at, R = radius }; int n = 44; for (int i = 0; i < n; i++) { bool mote = i % 3 != 0; var r = Proc.Renderer("rising dust", transform, mote ? Proc.Glow : Proc.Puff, mote ? Proc.Hot : Proc.Unlit, Layers.Air, i % 4 == 0 ? 30000 + i : -31900 + i); c.Dust.Add(new Puff { S = r, Mote = mote, T = i / (float)n, Turn = Random.value * 360, R = Random.Range(0.25f, 0.95f), Life = Random.Range(2.6f, 4.4f), Size = mote ? Random.Range(0.10f, 0.2f) : Random.Range(2.6f, 4.6f) }); }
            for (int i = 0; i < gulls; i++) { var r = Proc.Renderer("gull", transform, GullSprite, Proc.Lit, Layers.Air, 30500 + i); c.Birds.Add(new Bird { S = r, Turn = i * 360f / Mathf.Max(1, gulls) + Random.Range(-25f, 25f), R = Random.Range(0.55f, 1.05f), H = Random.Range(4.5f, 8f), Beat = Random.value * 9 }); }
            _cols.Add(c); return c;
        }
        /// <summary>A gull from above, wings out: pale body, grey mantle, dark tips. Faces +X.</summary>
        internal static Sprite GullSprite => Proc.Make("gull_top", 96, 96, 72, (x, y) =>
        {
            float ay = Mathf.Abs(y), sweep = 0.05f - ay * 0.25f + Mathf.Max(0, 0.18f - Mathf.Abs(ay - 0.14f)) * 0.22f, chord = Mathf.Lerp(0.075f, 0.018f, ay / 0.46f), wing = ay > 0.46f ? 1 : Mathf.Abs(x - sweep) - chord, body = Mathf.Sqrt(Sq(x / 0.17f) + Sq(y / 0.042f)) * 0.04f - 0.04f, tail = Mathf.Max(Mathf.Abs(x + 0.18f) - 0.045f, ay - 0.018f - (-0.14f - x) * 0.35f);
            Color c = Color.clear; float tip = Mathf.Clamp01((ay - 0.35f) * 14); c = Proc.Over(c, Color.Lerp(new Color(0.60f, 0.62f, 0.64f), new Color(0.12f, 0.12f, 0.13f), tip), wing); c = Proc.Over(c, new Color(0.86f, 0.85f, 0.82f), Mathf.Min(body, tail)); return Proc.Over(c, new Color(0.72f, 0.5f, 0.2f), Mathf.Max(Mathf.Abs(x - 0.175f) - 0.014f, ay - 0.008f));
        });
        static float Sq(float v) => v * v;

        // ---- gulls that sit about and leave when something loud comes
        class Roost { public Vector2 At; public float R; public List<Bird> Sit = new List<Bird>(); public Vector2[] Where; public bool Gone; public float T; public Vector2 Away; } readonly List<Roost> _roosts = new List<Roost>();
        public void AddRoost(Vector2 at, float radius, int n)
        {
            var r = new Roost { At = at, R = radius, Where = new Vector2[n] }; for (int i = 0; i < n; i++) { r.Where[i] = at + Random.insideUnitCircle * radius; var s = Proc.Renderer("gull", transform, GullSprite, Proc.Lit, Layers.World, Layers.SortY(r.Where[i].y, 2)); float h = Random.value * 360; s.transform.SetPositionAndRotation(r.Where[i], Quaternion.Euler(0, 0, h)); s.transform.localScale = new Vector3(0.55f, 0.2f, 1); r.Sit.Add(new Bird { S = s, Turn = h, Beat = Random.value * 9, R = Random.Range(0.75f, 1.3f) }); } _roosts.Add(r);
        }

        // ---- aircraft over deep ground
        class Flyer { public Unit U; public float Alt, Low; public Transform Visual, Shadow; public SpriteRenderer ShadowR, Hull, Light; public float Big; public Transform[] Spin; public TrailRenderer[] Tips; }
        readonly List<Flyer> _air = new List<Flyer>(); float _scan, _watch, _hidden; static readonly Vector2 SunDown = new Vector2(0.72f, -0.69f) * 0.9f;
        /// <summary>Seconds the active aircraft has been out of sight of every battery.</summary>
        public float Hidden => _hidden;
        /// <summary>How far below the rim an aircraft is flying, 0..1.</summary>
        public float LowOf(Unit u) { foreach (var f in _air) if (f.U == u) return f.Low; return 0; }
        float Ground(Vector2 p) => Mathf.Max(_map.HeightAt(p), _map.WaterLevel);
        void Scan()
        {
            for (int i = _air.Count - 1; i >= 0; i--) if (_air[i].U == null || !_air[i].U.Alive) _air.RemoveAt(i);
            foreach (var u in Unit.All)
            {
                if (!u.IsAir) continue; bool known = false; foreach (var f in _air) if (f.U == u) { known = true; break; } if (known) continue; var v = u.transform.Find("visual"); if (v == null) continue; var sh = v.Find("shadow"); var hu = v.Find("hull"); if (sh == null || hu == null) continue;
                var n = new Flyer { U = u, Alt = Ground(u.Position), Visual = v, Shadow = sh, ShadowR = sh.GetComponent<SpriteRenderer>(), Hull = hu.GetComponent<SpriteRenderer>(), Big = u.Team == Team.Authority ? 1 : 1.26f }; n.Light = Proc.Renderer("evening light", hu, n.Hull.sprite, Proc.Additive, Layers.Air); var spin = new List<Transform>(); foreach (Transform c in v) if (c.name == "rotorshadow") spin.Add(c); n.Spin = spin.ToArray(); if (u.Tag == "squad") n.Tips = new[] { Tip(u.transform), Tip(u.transform) }; _air.Add(n);
            }
        }
        static TrailRenderer Tip(Transform t) { var r = new GameObject("wingtip").AddComponent<TrailRenderer>(); r.transform.SetParent(t, false); r.sharedMaterial = Proc.Unlit; r.time = 0.5f; r.startWidth = 0.09f; r.endWidth = 0.01f; r.minVertexDistance = 0.25f; r.sortingLayerName = Layers.Air; r.sortingOrder = -30000; r.startColor = new Color(1, 0.98f, 0.94f, 0.5f); r.endColor = new Color(1, 0.98f, 0.94f, 0); r.emitting = false; return r; }

        void LateUpdate()
        {
            float dt = Time.deltaTime; if (dt <= 0 || World.I == null) return; if ((_scan -= dt) <= 0) { _scan = 0.4f; Scan(); }
            foreach (var f in _air)
            {
                var u = f.U; if (u == null || !u.Alive) continue; Vector2 p = u.Position; float g = Ground(p), ahead = Mathf.Max(g, Ground(p + u.Velocity * 0.3f)); f.Alt = ahead > f.Alt ? Mathf.MoveTowards(f.Alt, ahead, 22 * dt) : Mathf.MoveTowards(f.Alt, ahead, 3.4f * dt); if (f.Alt < g) f.Alt = g;
                float drop = f.Alt - g; f.Low = Mathf.MoveTowards(f.Low, Mathf.Clamp01(f.Alt / _floor), dt * 1.2f); Vector3 at = SunDown * (u.Height + drop); f.Shadow.localPosition = at; var c = f.ShadowR.color; float k = Mathf.Lerp(f.Big, f.Big > 1 ? 1.13f : 0.92f, f.Low); c.a = 0.95f - Mathf.Min(0.3f, drop * 0.035f); f.ShadowR.color = c; float s = (1 - Mathf.Min(0.2f, drop * 0.022f)) / k; f.Shadow.localScale = new Vector3(s, s, 1); at /= k; f.Shadow.localPosition = at; foreach (var r in f.Spin) { r.localPosition = (r.localPosition + (Vector3)(SunDown * drop)) / k; r.localScale = f.Shadow.localScale; }
                // High up it is nearest the eye, so it is drawn larger; down in the cut it shrinks a little. The low sun reaches our own at either height. Without
                // the second layer of light the old paint is the colour of the ground and the machine is lost over it.
                f.Visual.localScale = new Vector3(k, k, 1); bool ours = u.Team != Team.Authority; f.Hull.color = Color.Lerp(Color.white, new Color(0.80f, 0.88f, 1), f.Low * (ours ? 0.2f : 0.75f));
                f.Light.sprite = f.Hull.sprite; f.Light.sortingOrder = f.Hull.sortingOrder + 1; f.Light.color = ours ? Color.Lerp(new Color(1, 0.82f, 0.56f) * 0.95f, new Color(1, 0.84f, 0.66f) * 1.35f, f.Low) : Color.Lerp(new Color(1, 0.82f, 0.56f), new Color(0.66f, 0.80f, 1), f.Low) * 0.40f;
                if (ours) { float lift = 0; foreach (var t in _cols) { float d = (p - t.At).magnitude / t.R; if (d < 1) { lift = Mathf.Max(lift, 1 - d * d); if (!t.Felt && u.IsPlayerControlled) { t.Felt = true; AudioDirector.Play("ability_updraft", p, 0.6f); Fx.Play("updraft", p); } } } u.Thermal = Mathf.MoveTowards(u.Thermal, lift, dt * 2.5f); }
                if (f.Tips != null) for (int i = 0; i < 2; i++) { var t = f.Tips[i]; Vector2 side = Proj.Dir(u.Heading + (i == 0 ? 90 : -90)) * (1.15f * k); t.transform.position = Proj.Lift(p + side - u.Forward * 0.2f, u.Height + 0.2f); bool on = u.Cruise01 > 0.75f || u.Thermal > 0.5f; if (t.emitting != on) t.emitting = on; }
            }
            var rig = SquadController.I != null ? SquadController.I.Active : null; if (CameraRig.I != null && !CameraRig.I.Focus.HasValue) CameraRig.I.BaseSize = Mathf.MoveTowards(CameraRig.I.BaseSize, rig != null && rig.IsAir ? 11.6f + rig.Thermal * 2.2f + rig.Cruise01 * 0.8f : 10.5f, dt * 2);
            if ((_watch -= dt) <= 0) { _watch = 0.2f; Watch(rig); } TickAir(dt);
        }

        // ---- who can see whom: a straight line in three dimensions against the rock
        bool Over(Vector2 a, float za, Vector2 b, float zb) { float d = (b - a).magnitude; for (float s = 1.5f; s < d - 0.8f; s += 0.8f) { float t = s / d; if (_map.HeightAt(Vector2.Lerp(a, b, t)) > Mathf.Lerp(za, zb, t) + 0.25f) return false; } return true; }
        void Watch(Unit rig)
        {
            bool seen = false; foreach (var b in Unit.All)
            {
                if (b.Def.Id != "tariff" || b.Frozen) continue; float zb = _map.HeightAt(b.Position) + 1.6f; bool any = false;
                foreach (var f in _air) { if (f.U == null || f.U.Team == Team.Authority || !f.U.Alive) continue; if ((f.U.Position - b.Position).sqrMagnitude > 27 * 27) continue; if (!Over(b.Position, zb, f.U.Position, f.Alt + f.U.Height)) continue; any = true; if (f.U == rig) seen = true; }
                // Ground machines are handled by the ordinary sight rules; only aircraft need the third dimension.
                if (!any && SquadController.I != null) foreach (var r in SquadController.I.Rigs) if (!r.IsAir && (r.Position - b.Position).sqrMagnitude < 24 * 24 && Perception.LineClear(b.Position, r.Position)) { any = true; break; } b.HoldFire = !any;
            }
            if (rig == null || !rig.IsAir) { _hidden = 0; return; } _hidden = seen ? 0 : _hidden + 0.2f; if (_hidden > 0.7f && rig.MissilesInbound > 0 && LowOf(rig) > 0.35f) rig.BreakLocks();
        }

        void TickAir(float dt)
        {
            Rect view = CameraRig.I != null ? CameraRig.I.View : new Rect(0, 0, 999, 999); view.xMin -= 12; view.xMax += 12; view.yMin -= 12; view.yMax += 12; Vector2 wind = World.I.Ambience.Wind; float now = Time.time;
            for (int i = 0; i < _wisps.Count; i++) { var w = _wisps[i]; w.W += dt; if (!view.Contains(w.P)) { if (w.S.enabled) w.S.enabled = false; continue; } if (!w.S.enabled) w.S.enabled = true; Vector2 p = w.P + new Vector2(Mathf.Sin(w.W * 0.11f), Mathf.Cos(w.W * 0.083f)) * 5; w.S.transform.position = p; float deep = Mathf.Clamp01(_map.HeightAt(p) / _floor); w.S.color = new Color(0.80f, 0.86f, 0.96f, w.A * deep * deep * (0.75f + 0.25f * Mathf.Sin(w.W * 0.4f))); _wisps[i] = w; }
            foreach (var c in _cols)
            {
                bool near = view.Contains(c.At); foreach (var d in c.Dust)
                {
                    if (d.S.enabled != near) d.S.enabled = near; if (!near) continue; d.T += dt / d.Life; if (d.T >= 1) { d.T -= 1; d.Turn = Random.value * 360; d.R = Random.Range(0.2f, 0.95f); } d.Turn += dt * 95; float h = d.T * d.T * 11 + d.T * 2; Vector2 p = c.At + Proj.Dir(d.Turn) * (c.R * d.R * (0.55f + 0.45f * d.T));
                    d.S.transform.position = Proj.Lift(p, h); float fade = Mathf.Sin(d.T * Mathf.PI); if (d.Mote) { Vector2 v = Proj.Dir(d.Turn + 90) * 3 + new Vector2(0, 3.4f + d.T * 6); d.S.transform.localScale = new Vector3(d.Size * (2.2f + d.T * 2.4f), d.Size, 1); d.S.transform.localRotation = Quaternion.Euler(0, 0, Proj.Heading(v)); d.S.color = new Color(1, 0.84f, 0.55f, 0.85f * fade); continue; }
                    float s = d.Size * (0.7f + d.T * 0.9f); d.S.transform.localScale = new Vector3(s * 0.8f, s, 1); d.S.transform.localRotation = Quaternion.Euler(0, 0, d.Turn * 0.5f); d.S.color = new Color(0.98f, 0.86f, 0.66f, 0.13f * fade);
                }
                foreach (var b in c.Birds) { if (b.S.enabled != near) b.S.enabled = near; if (!near) continue; b.Turn += dt * 34 / b.R; Fly(b, c.At + Proj.Dir(b.Turn) * (c.R * b.R + 1.5f), b.Turn + 96, b.H + Mathf.Sin(now * 0.5f + b.Beat) * 0.6f, 1, now, 0.25f); }
            }
            foreach (var r in _roosts)
            {
                if (!r.Gone) { if (!view.Contains(r.At)) continue; var q = SquadController.I != null ? SquadController.I.Active : null; if (q != null && (q.Position - r.At).sqrMagnitude < Sq(r.R + 7)) { r.Gone = true; r.Away = (r.At - q.Position).normalized; foreach (var b in r.Sit) { b.S.sortingLayerName = Layers.Air; b.S.sortingOrder = 30400; b.Turn = Proj.Heading(r.Away) + Random.Range(-60f, 60f); } } continue; }
                if (r.T > 9) continue; r.T += dt; for (int i = 0; i < r.Sit.Count; i++) { var b = r.Sit[i]; float go = Mathf.Max(0, r.T - b.Beat * 0.05f); if (go <= 0) continue; b.Turn += Mathf.Sin(r.T * 1.3f + b.Beat) * 26 * dt; r.Where[i] += Proj.Dir(b.Turn) * (Mathf.Min(1, go * 2) * 7.5f * b.R * dt); Fly(b, r.Where[i], b.Turn, Mathf.Min(7, go * 3.2f), Mathf.Min(1, 0.55f + go), now, 1); if (r.T > 9) b.S.enabled = false; }
            }
        }
        static void Fly(Bird b, Vector2 p, float heading, float h, float size, float now, float flap)
        {
            float beat = Mathf.Sin(now * 15 + b.Beat * 3), glide = Mathf.PerlinNoise(now * 0.35f, b.Beat) > 0.62f - flap * 0.5f ? 1 : 0.12f; b.S.transform.SetPositionAndRotation(Proj.Lift(p, h), Quaternion.Euler(0, 0, heading)); b.S.transform.localScale = new Vector3(size, size * (1 - 0.42f * glide * (beat * 0.5f + 0.5f)), 1);
        }
    }
}
