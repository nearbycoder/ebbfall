using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public class PropPlacement { public string Id; public Vector2 Pos; public float Rot; public string Tag; public int Variant; }
    public class MapZone { public string Name; public Vector2 Center; public float Radius; public bool Contains(Vector2 p) => (p - Center).sqrMagnitude <= Radius * Radius; }

    /// <summary>
    /// Pure data for one battlefield. Cell (x,y) covers world [x,x+1) x [y,y+1). Heights live on vertices.
    /// Water is one global level: anything lower than WaterLevel is under water, which is how the tide missions work.
    /// </summary>
    public class MapData
    {
        public readonly int W, H; public readonly int Seed;
        public readonly float[] Height;      // (W+1)*(H+1) vertices
        public readonly byte[] Surface;      // W*H cells, see Surface enum
        public readonly byte[] Blocked;      // W*H cells: number of solid props covering the cell
        public readonly byte[] Tall;         // W*H cells: height in quarter units of the tallest sight-blocking prop
        public float WaterLevel = -10f;
        public readonly List<PropPlacement> Props = new List<PropPlacement>();
        public readonly Dictionary<string, MapZone> Zones = new Dictionary<string, MapZone>();
        public readonly Dictionary<string, Vector2> Points = new Dictionary<string, Vector2>();
        public readonly Dictionary<string, Vector2[]> Paths = new Dictionary<string, Vector2[]>();

        /// <summary>Ground vehicles wade slowly down to this depth and drown below it.</summary>
        public const float WadeDepth = 0.45f;
        /// <summary>Slope (height change per unit) above which ground and hover units cannot pass; drawn as cliff.</summary>
        public const float CliffSlope = 0.85f;

        public MapData(int w, int h, int seed)
        {
            W = w; H = h; Seed = seed;
            Height = new float[(w + 1) * (h + 1)]; Surface = new byte[w * h]; Blocked = new byte[w * h]; Tall = new byte[w * h];
        }

        public bool InBounds(int x, int y) => x >= 0 && y >= 0 && x < W && y < H;
        public bool InBounds(Vector2 p, float margin = 0) => p.x >= margin && p.y >= margin && p.x <= W - margin && p.y <= H - margin;
        public float VertexHeight(int x, int y) => Height[Mathf.Clamp(y, 0, H) * (W + 1) + Mathf.Clamp(x, 0, W)];

        public float HeightAt(Vector2 p)
        {
            float fx = Mathf.Clamp(p.x, 0, W - 0.001f), fy = Mathf.Clamp(p.y, 0, H - 0.001f);
            int x = (int)fx, y = (int)fy; fx -= x; fy -= y;
            return Mathf.Lerp(Mathf.Lerp(VertexHeight(x, y), VertexHeight(x + 1, y), fx), Mathf.Lerp(VertexHeight(x, y + 1), VertexHeight(x + 1, y + 1), fx), fy);
        }
        public float DepthAt(Vector2 p) => Mathf.Max(0, WaterLevel - HeightAt(p));
        public Surface SurfaceAt(Vector2 p) => (Surface)Surface[Mathf.Clamp((int)p.y, 0, H - 1) * W + Mathf.Clamp((int)p.x, 0, W - 1)];

        public float CellSlope(int x, int y)
        {
            float a = VertexHeight(x, y), b = VertexHeight(x + 1, y), c = VertexHeight(x, y + 1), d = VertexHeight(x + 1, y + 1);
            float gx = ((b - a) + (d - c)) * 0.5f, gy = ((c - a) + (d - b)) * 0.5f;
            return Mathf.Sqrt(gx * gx + gy * gy);
        }
        public float CellHeight(int x, int y) => (VertexHeight(x, y) + VertexHeight(x + 1, y) + VertexHeight(x, y + 1) + VertexHeight(x + 1, y + 1)) * 0.25f;

        /// <summary>Terrain-only + props passability of one cell for a movement kind.</summary>
        public bool CellPassable(int x, int y, MoveKind kind)
        {
            if (!InBounds(x, y)) return false;
            if (kind == MoveKind.Air) return true;
            if (Blocked[y * W + x] > 0) return false;
            float depth = WaterLevel - CellHeight(x, y);
            if (kind == MoveKind.Hover) return depth > 0 || CellSlope(x, y) <= CliffSlope;
            return CellSlope(x, y) <= CliffSlope && depth <= WadeDepth;
        }
    }
}
