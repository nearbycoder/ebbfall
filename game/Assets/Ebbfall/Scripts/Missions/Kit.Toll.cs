using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A Toll gun bolted to face one way. It cannot turn past its stops, and the Authority has painted the lane it covers on the ground:
    /// two worn lines and a far edge that light up red while it has somebody. Come from the side and it can do nothing.
    /// <code>var g = Toll.Gun(new Vector2(64, 44), 270, 60, "toll1");</code>
    /// </summary>
    public class TollBrain : TurretBrain
    {
        public float Facing, HalfArc = 60; LineRenderer[] _paint; float _red; static Material _worn;
        public bool Covers(Vector2 p) => Mathf.Abs(Mathf.DeltaAngle(Facing, Proj.Heading(p - Unit.Pos))) <= HalfArc;
        protected override float Score(Unit o, float dist) => Covers(o.Pos) ? base.Score(o, dist) : float.MaxValue;
        protected override void Act(float dt)
        {
            if (Target != null && !Covers(Target.Pos)) Target = null; base.Act(dt);
            if (Target == null) { Unit.Control.HasAim = true; Unit.Control.AimPoint = Unit.Pos + Proj.Dir(Facing + Mathf.Sin(Time.time * 0.5f + Seed * 20) * HalfArc * 0.7f) * 8; Unit.Control.Primary = false; }
            _red = Mathf.MoveTowards(_red, Target != null && Sees ? 1 : 0, dt * 4); var c = Color.Lerp(new Color(0.93f, 0.94f, 0.96f, 0.55f), new Color(1, 0.20f, 0.10f, 0.95f), _red); if (_paint != null) foreach (var l in _paint) l.startColor = l.endColor = c;
        }
        internal void Paint()
        {
            float r = Unit.PrimaryRange, near = 2.4f; _paint = new LineRenderer[3]; var root = new GameObject("fire lane"); root.transform.SetParent(World.I.transform, false); _paint[0] = Line(root.transform, 2); _paint[1] = Line(root.transform, 2); _paint[2] = Line(root.transform, 33);
            for (int k = 0; k < 2; k++) { Vector2 d = Proj.Dir(Facing + (k == 0 ? -HalfArc : HalfArc)); _paint[k].SetPosition(0, Unit.Pos + d * near); _paint[k].SetPosition(1, Unit.Pos + d * r); } for (int i = 0; i < 33; i++) _paint[2].SetPosition(i, Unit.Pos + Proj.Dir(Facing - HalfArc + 2 * HalfArc * i / 32f) * r);
            Unit.OnDestroyed += (u, d) => { if (root != null) Destroy(root, 0.1f); };
        }
        static LineRenderer Line(Transform root, int n)
        {
            if (_worn == null) _worn = new Material(Proc.Unlit) { mainTexture = Stroke() }; var l = new GameObject("paint").AddComponent<LineRenderer>(); l.transform.SetParent(root, false); l.sharedMaterial = _worn; l.textureMode = LineTextureMode.Tile; l.textureScale = new Vector2(0.25f, 1); l.startWidth = l.endWidth = 0.26f; l.positionCount = n; l.useWorldSpace = true; l.sortingLayerName = Layers.Decal; l.sortingOrder = 300; l.numCornerVertices = 2; return l;
        }
        /// <summary>Road paint that has been driven over for years: dashes with bitten edges.</summary>
        static Texture2D Stroke()
        {
            const int W = 256, H = 32; var t = new Texture2D(W, H, TextureFormat.RGBA32, true) { wrapModeU = TextureWrapMode.Repeat, wrapModeV = TextureWrapMode.Clamp }; var px = new Color[W * H];
            for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float dash = Mathf.Clamp01((Mathf.Abs(x - 100) < 92 ? 92 - Mathf.Abs(x - 100) : 0) / 3f), side = Mathf.Clamp01((15 - Mathf.Abs(y - 15.5f)) / 3f), n = Mathf.PerlinNoise(x * 0.11f + 5, y * 0.16f + 9) * 0.65f + Mathf.PerlinNoise(x * 0.5f, y * 0.6f + 30) * 0.35f; px[y * W + x] = new Color(1, 1, 1, dash * side * Mathf.Clamp01(n * 3.6f - 0.95f)); } t.SetPixels(px); t.Apply(); return t;
        }
    }
    public static class Toll
    {
        public static Unit Gun(Vector2 at, float facing, float halfArc = 60, string tag = "toll")
        {
            var u = Unit.Spawn("tollgun", at, facing, Team.Authority, tag); if (u.Brain != null) Object.Destroy(u.Brain); var b = u.gameObject.AddComponent<TollBrain>(); b.Facing = facing; b.HalfArc = halfArc; u.Brain = b; b.Attach(u); b.SetOrder(Order.Guard(at, 1)); b.Paint(); return u;
        }
    }
}
