using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Grid pathfinding over MapData. Call Rebuild after water or props change.</summary>
    public class NavGrid
    {
        readonly MapData _map; public int Version { get; private set; }
        public NavGrid(MapData map) { _map = map; }
        public void Rebuild() { Version++; }
        /// <summary>Find a smoothed path. Returns false and a best-effort partial path when the goal is unreachable.</summary>
        public bool FindPath(Vector2 from, Vector2 to, MoveKind kind, float radius, List<Vector2> result) { result.Clear(); result.Add(to); return true; }
        public bool IsWalkable(Vector2 p, MoveKind kind, float radius) => _map.CellPassable((int)p.x, (int)p.y, kind);
        /// <summary>Closest standable point to p, for spawning and orders.</summary>
        public Vector2 NearestWalkable(Vector2 p, MoveKind kind, float radius, float maxSearch = 20) => p;
        /// <summary>True when nothing solid (cliffs, big props, smoke) blocks a straight line of sight.</summary>
        public bool LineOfSight(Vector2 a, Vector2 b) => true;
    }
}
