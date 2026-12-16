using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    public partial class World
    {
        /// <summary>Redraw the ground after Map.Height or Map.Surface changed under a running battle. A few milliseconds: at most once or twice a second.</summary>
        internal void RefreshGround()
        {
            // TerrainView rebuilds itself when its textures are gone, so take them away.
            var field = Shader.GetGlobalTexture(TerrainView.IdField) as RenderTexture; var shade = Shader.GetGlobalTexture(TerrainView.IdShade) as RenderTexture; if (field == null) return; field.Release(); _terrain.Validate(); Destroy(field); if (shade != null) Destroy(shade);
        }
    }

    /// <summary>
    /// Ground that can be dug while the battle is on. Cuts are always shallow enough to drive through, and never touch a cliff, so paths and collision stay true.
    /// <code>
    /// var d = Dig.Here;
    /// d.Bite(wheelOnTheGround, 2.4f, 0.8f);        // a bowl of that radius and depth, bare rock at the bottom; call it along a path for a trench
    /// d.Heap(tail, 2.2f, 0.5f);                    // spoil
    /// </code>
    /// </summary>
    public class Dig : MonoBehaviour
    {
        static Dig _here;
        public static Dig Here { get { if (_here == null && World.I != null) _here = World.I.gameObject.AddComponent<Dig>(); return _here; } }
        void OnDestroy() { if (_here == this) _here = null; }
        MapData _m; float[] _base, _room; bool _dirty; float _wait; const float Edge = 1.5f, Steep = 0.72f;
        /// <summary>Cells turned to bare rock so far.</summary>
        public int Cut { get; private set; }

        void Awake()
        {
            _m = World.I.Map; int vw = _m.W + 1, vh = _m.H + 1; _base = (float[])_m.Height.Clone(); _room = new float[vw * vh]; for (int i = 0; i < _room.Length; i++) _room[i] = 9;
            for (int y = 0; y < _m.H; y++) for (int x = 0; x < _m.W; x++) if (_m.CellSlope(x, y) > 0.55f) { int i = y * vw + x; _room[i] = _room[i + 1] = _room[i + vw] = _room[i + vw + 1] = 0; }
            for (int y = 0; y < vh; y++) for (int x = 0; x < vw; x++) { int i = y * vw + x; if (x > 0) _room[i] = Mathf.Min(_room[i], _room[i - 1] + 1); if (y > 0) _room[i] = Mathf.Min(_room[i], _room[i - vw] + 1); }
            for (int y = vh - 1; y >= 0; y--) for (int x = vw - 1; x >= 0; x--) { int i = y * vw + x; if (x < vw - 1) _room[i] = Mathf.Min(_room[i], _room[i + 1] + 1); if (y < vh - 1) _room[i] = Mathf.Min(_room[i], _room[i + vw] + 1); }
        }
        static float Smooth(float t) { t = Mathf.Clamp01(t); return t * t * (3 - 2 * t); }
        public void Bite(Vector2 at, float radius, float depth) => Shape(at, radius, -Mathf.Min(depth, Steep * Edge / 1.5f * 1.15f), true);
        public void Heap(Vector2 at, float radius, float height) => Shape(at, radius * 0.4f, height, false);
        void Shape(Vector2 at, float radius, float by, bool cut)
        {
            float edge = cut ? Edge : radius * 1.6f + 0.6f, r = radius + edge; int vw = _m.W + 1; int x0 = Mathf.Max(1, (int)(at.x - r)), x1 = Mathf.Min(_m.W - 1, (int)(at.x + r) + 1), y0 = Mathf.Max(1, (int)(at.y - r)), y1 = Mathf.Min(_m.H - 1, (int)(at.y + r) + 1);
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++)
            {
                int i = y * vw + x; float n = Mathf.PerlinNoise(x * 0.63f + 5, y * 0.63f + 9) - 0.5f, d = (new Vector2(x, y) - at).magnitude + n * 0.9f, k = Smooth((r - d) / edge) * Smooth(_room[i] / 3.2f); if (k <= 0.01f) continue; float h = _base[i] + by * k * (1 + n * 0.25f);
                if (cut ? h < _m.Height[i] - 0.015f : h > _m.Height[i] + 0.015f && _m.Height[i] >= _base[i] - 0.05f) { _m.Height[i] = h; _dirty = true; }
            }
            for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++)
            {
                float d = (new Vector2(x + 0.5f, y + 0.5f) - at).magnitude + (Mathf.PerlinNoise(x * 0.9f, y * 0.9f) - 0.5f) * 1.4f; int i = y * _m.W + x; if (d > radius + (cut ? 0.35f : 0.8f) || _m.Surface[i] == (byte)Surface.Deck) continue; byte s = (byte)(cut ? Surface.Rock : Surface.Cracked); if (_m.Surface[i] != s && (cut || _m.Surface[i] != (byte)Surface.Rock)) { _m.Surface[i] = s; _dirty = true; if (cut) Cut++; }
            }
        }
        void Update() { _wait -= Time.deltaTime; if (!_dirty || _wait > 0) return; _wait = 0.55f; _dirty = false; World.I.RefreshGround(); }
    }

    /// <summary>
    /// Something tall that goes over like a tree: `Topple.Over(prop, 0, 1.3f, at =&gt; ...)` lays it down toward heading 0 and calls back with both ends once it lands.
    /// The stump stays as the prop's ruin; the fallen length is only a picture on the ground until Clear().
    /// </summary>
    public class Topple : MonoBehaviour
    {
        public Vector2 Foot, Tip; public bool Down { get; private set; } Transform _t, _s; float _age, _time, _turn, _long; Action<Topple> _landed; MeshRenderer _r;
        public static Topple Over(Prop p, float heading, float seconds, Action<Topple> landed)
        {
            var body = p.transform.Find("body"); var t = new GameObject("topple").AddComponent<Topple>(); t.transform.SetParent(World.I.transform, false); t.transform.position = p.Position; t.Foot = p.Position; t._time = seconds; t._landed = landed; t._turn = Mathf.DeltaAngle(90, heading); t._long = p.Height; t.Tip = p.Position + Proj.Dir(heading) * p.Height;
            if (body != null) { var b = new GameObject("mast"); t._t = b.transform; t._t.SetParent(t.transform, false); b.AddComponent<MeshFilter>().sharedMesh = body.GetComponent<MeshFilter>().sharedMesh; t._r = b.AddComponent<MeshRenderer>(); t._r.sharedMaterial = body.GetComponent<MeshRenderer>().sharedMaterial; t._r.sortingLayerName = Layers.World; t._r.sortingOrder = Layers.SortY(p.Position.y - 3); }
            Fx.Play("explosion_medium", p.Position, 0, 1.1f, 0.6f); Fx.Play("sparks", p.Position, 90, 2, 1.5f); AudioDirector.Play("explosion_medium", p.Position); Sites.Ruin(p); return t;
        }
        void Update()
        {
            if (Down) return; _age += Time.deltaTime; float k = Mathf.Clamp01(_age / _time), a = k * k * k; if (_t != null) { _t.localRotation = Quaternion.Euler(0, 0, _turn * a + Mathf.Sin(_age * 31) * 0.6f * (1 - k)); _t.localScale = new Vector3(1, Mathf.Lerp(1, 1.3f, a), 1); } if (Random.value < Time.deltaTime * 14) Fx.Play("sparks", Foot + Random.insideUnitCircle, 90, 0.8f, 0.8f + Random.value * 4);
            if (k < 1) return; Down = true; _r.sortingOrder = Layers.SortY(Foot.y + 1.5f); for (int i = 0; i < 9; i++) { Vector2 p = Vector2.Lerp(Foot, Tip, i / 8f); Fx.Play("dust_land", p, 0, 1.6f); if (i % 2 == 0) { Fx.Play("debris_metal", p, 0, 1.4f, 0.5f); Fx.Decal("scorch", p, Random.value * 360, 1.2f, 90); } } AudioDirector.Play("ram", Vector2.Lerp(Foot, Tip, 0.6f)); AudioDirector.Play("land_thud", Tip); AudioDirector.Play("explosion_large", Tip, 0.7f); Fx.Shake(0.85f, Tip); _landed?.Invoke(this);
        }
        /// <summary>Ground to scrap.</summary>
        public void Clear() { for (int i = 1; i < 8; i++) { Vector2 p = Vector2.Lerp(Foot, Tip, i / 8f); Fx.Play("debris_metal", p, 0, 1.6f, 0.6f); Fx.Play("impact_large", p, 0, 1); } AudioDirector.Play("ram", Vector2.Lerp(Foot, Tip, 0.5f)); Destroy(gameObject); }
    }
}
