using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Grid pathfinding over MapData. Call Rebuild after water or props change; it diffs the grid and only refreshes
    /// what moved, so it is cheap to call every second while the sea is rising.
    /// </summary>
    public class NavGrid
    {
        readonly MapData _map; public int Version { get; private set; }
        readonly int _w, _h, _n;

        /// <summary>Passability, clearance and reachability for one way of getting about. Wheels and tracks share one.</summary>
        class Layer
        {
            public MoveKind Kind; public byte[] Pass; public byte[] Clear;        // Clear: distance to the nearest obstacle, 1/16 units
            public readonly int[][] Region = new int[Classes][]; public bool Ready;
        }
        const int Classes = 5; const int ClearScale = 16; const float MaxClear = 8;
        /// <summary>
        /// Clearance a path needs per size class. Slightly under the true radius: hulls are not circles. The smallest class is the one
        /// the half-unit steps of the grid cannot measure: 0.5 is a cell beside a wall, which is fine, and also a slot one cell wide,
        /// which the hull (0.56 each side) does not fit. Slots are therefore shut separately, see Slot and Wide.
        /// </summary>
        static readonly float[] Need = { 0.5f, 1.1f, 1.5f, 3.0f, 4.6f };
        static int ClassOf(float r) => r <= 0.92f ? 0 : r <= 1.52f ? 1 : r <= 2.1f ? 2 : r <= 3.6f ? 3 : 4;

        readonly Layer _ground = new Layer { Kind = MoveKind.Tracked }, _hover = new Layer { Kind = MoveKind.Hover };
        struct Smoke { public Vector2 Pos; public float Radius, Until; }
        readonly List<Smoke> _smoke = new List<Smoke>();

        // Search scratch, sized once per map. Stamps avoid clearing arrays between searches.
        readonly float[] _g, _f, _cost; readonly int[] _parent, _stamp, _closed, _heap, _queue; readonly float[] _key; int _run, _heapCount;
        readonly short[] _dx, _dy;
        readonly List<int> _cells = new List<int>(512); readonly List<Vector2> _pts = new List<Vector2>(512); readonly List<float> _sum = new List<float>(512);
        /// <summary>Most cells one search may expand. Beyond it the best partial route is returned.</summary>
        public int NodeBudget = 14000;

        public NavGrid(MapData map)
        {
            _map = map; _w = map.W; _h = map.H; _n = _w * _h;
            _g = new float[_n]; _f = new float[_n]; _cost = new float[_n]; _parent = new int[_n]; _stamp = new int[_n]; _closed = new int[_n]; _heap = new int[_n * 2 + 8]; _key = new float[_n * 2 + 8]; _queue = new int[_n];
            _dx = new short[_n]; _dy = new short[_n];
            foreach (var l in new[] { _ground, _hover }) { l.Pass = new byte[_n]; l.Clear = new byte[_n]; }
        }

        // ------------------------------------------------------------------ building
        public void Rebuild() { Version++; Refresh(_ground); Refresh(_hover); }

        Layer For(MoveKind k) { var l = k == MoveKind.Hover ? _hover : _ground; if (!l.Ready) Refresh(l); return l; }

        void Refresh(Layer l)
        {
            int x0 = _w, y0 = _h, x1 = -1, y1 = -1;
            for (int y = 0, i = 0; y < _h; y++)
                for (int x = 0; x < _w; x++, i++)
                {
                    byte p = _map.CellPassable(x, y, l.Kind) ? (byte)1 : (byte)0; if (l.Ready && p == l.Pass[i]) continue;
                    l.Pass[i] = p; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
                }
            if (l.Ready && x1 < 0) return;
            l.Ready = true; int m = (int)MaxClear + 1;
            Distance(l, Mathf.Max(0, x0 - m), Mathf.Max(0, y0 - m), Mathf.Min(_w - 1, x1 + m), Mathf.Min(_h - 1, y1 + m));
            for (int c = 0; c < Classes; c++) l.Region[c] = null;
        }

        /// <summary>Two-pass vector distance transform over a window. Offsets point at the nearest blocked cell.</summary>
        void Distance(Layer l, int x0, int y0, int x1, int y1)
        {
            // The window is padded by the clearance cap, so anything outside it cannot change; obstacles there are still read in.
            int px0 = Mathf.Max(0, x0 - (int)MaxClear), py0 = Mathf.Max(0, y0 - (int)MaxClear), px1 = Mathf.Min(_w - 1, x1 + (int)MaxClear), py1 = Mathf.Min(_h - 1, y1 + (int)MaxClear);
            const short Far = 99;
            for (int y = py0; y <= py1; y++) for (int x = px0, i = y * _w + px0; x <= px1; x++, i++)
            {
                if (l.Pass[i] == 0) { _dx[i] = _dy[i] = 0; continue; }
                // The map edge counts as an obstacle one cell outside.
                int ex = Mathf.Min(x + 1, _w - x), ey = Mathf.Min(y + 1, _h - y);
                if (ex <= ey) { _dx[i] = (short)ex; _dy[i] = 0; } else { _dx[i] = 0; _dy[i] = (short)ey; }
                if (ex > MaxClear && ey > MaxClear) { _dx[i] = Far; _dy[i] = Far; }
            }
            for (int y = py0; y <= py1; y++)
            {
                for (int x = px0; x <= px1; x++) { int i = y * _w + x; if (x > px0) Relax(i, i - 1, 1, 0); if (y > py0) { Relax(i, i - _w, 0, 1); if (x > px0) Relax(i, i - _w - 1, 1, 1); if (x < px1) Relax(i, i - _w + 1, 1, 1); } }
                for (int x = px1 - 1; x >= px0; x--) { int i = y * _w + x; Relax(i, i + 1, 1, 0); }
            }
            for (int y = py1; y >= py0; y--)
            {
                for (int x = px1; x >= px0; x--) { int i = y * _w + x; if (x < px1) Relax(i, i + 1, 1, 0); if (y < py1) { Relax(i, i + _w, 0, 1); if (x < px1) Relax(i, i + _w + 1, 1, 1); if (x > px0) Relax(i, i + _w - 1, 1, 1); } }
                for (int x = px0 + 1; x <= px1; x++) { int i = y * _w + x; Relax(i, i - 1, 1, 0); }
            }
            for (int y = y0; y <= y1; y++) for (int x = x0, i = y * _w + x0; x <= x1; x++, i++)
            {
                if (l.Pass[i] == 0) { l.Clear[i] = 0; continue; }
                float ax = Mathf.Max(0, _dx[i] - 0.5f), ay = Mathf.Max(0, _dy[i] - 0.5f);
                l.Clear[i] = (byte)Mathf.Min(255, Mathf.Min(MaxClear, Mathf.Sqrt(ax * ax + ay * ay)) * ClearScale);
                if (l.Clear[i] < ClearScale && Slot(l, x, y)) l.Clear[i] = ClearScale / 2 - 1;
            }
        }
        bool Open(Layer l, int x, int y) => x >= 0 && y >= 0 && x < _w && y < _h && l.Pass[y * _w + x] != 0;
        bool Square(Layer l, int x, int y) => Open(l, x, y) && Open(l, x + 1, y) && Open(l, x, y + 1) && Open(l, x + 1, y + 1);
        /// <summary>Not part of any open two by two square: too tight for every hull there is.</summary>
        bool Slot(Layer l, int x, int y) => !Square(l, x, y) && !Square(l, x - 1, y) && !Square(l, x, y - 1) && !Square(l, x - 1, y - 1);
        /// <summary>Room for the smallest hull on the step from a cell to the next one right (or up): two open cells abreast on the same side.</summary>
        bool Wide(Layer l, int x, int y, bool up) => up ? Square(l, x, y) || Square(l, x - 1, y) : Square(l, x, y) || Square(l, x, y - 1);
        void Relax(int i, int from, int ox, int oy)
        {
            int nx = _dx[from] + ox, ny = _dy[from] + oy, cx = _dx[i], cy = _dy[i];
            if (nx * nx + ny * ny < cx * cx + cy * cy) { _dx[i] = (short)nx; _dy[i] = (short)ny; }
        }

        /// <summary>Connected areas for a size class, so unreachable goals are known at once instead of flooding the map.</summary>
        int[] Regions(Layer l, int cls)
        {
            var r = l.Region[cls]; if (r != null) return r;
            r = new int[_n]; int need = (int)(Need[cls] * ClearScale), id = 0;
            for (int s = 0; s < _n; s++)
            {
                if (r[s] != 0 || l.Clear[s] < need) continue;
                id++; int head = 0, tail = 0; _queue[tail++] = s; r[s] = id;
                while (head < tail)
                {
                    int i = _queue[head++], x = i % _w, y = i / _w;
                    if (x > 0 && r[i - 1] == 0 && l.Clear[i - 1] >= need && (cls > 0 || Wide(l, x - 1, y, false))) { r[i - 1] = id; _queue[tail++] = i - 1; }
                    if (x < _w - 1 && r[i + 1] == 0 && l.Clear[i + 1] >= need && (cls > 0 || Wide(l, x, y, false))) { r[i + 1] = id; _queue[tail++] = i + 1; }
                    if (y > 0 && r[i - _w] == 0 && l.Clear[i - _w] >= need && (cls > 0 || Wide(l, x, y - 1, true))) { r[i - _w] = id; _queue[tail++] = i - _w; }
                    if (y < _h - 1 && r[i + _w] == 0 && l.Clear[i + _w] >= need && (cls > 0 || Wide(l, x, y, true))) { r[i + _w] = id; _queue[tail++] = i + _w; }
                }
            }
            return l.Region[cls] = r;
        }

        // ------------------------------------------------------------------ queries
        int Cell(Vector2 p) => Mathf.Clamp((int)p.y, 0, _h - 1) * _w + Mathf.Clamp((int)p.x, 0, _w - 1);
        Vector2 Centre(int i) => new Vector2(i % _w + 0.5f, i / _w + 0.5f);

        public bool IsWalkable(Vector2 p, MoveKind kind, float radius)
        {
            if (!_map.InBounds(p)) return false; if (kind == MoveKind.Air) return true;
            return For(kind).Clear[Cell(p)] >= (int)(Need[ClassOf(radius)] * ClearScale);
        }
        /// <summary>Distance to the nearest obstacle for this movement kind, capped at 8.</summary>
        public float ClearanceAt(Vector2 p, MoveKind kind) => kind == MoveKind.Air ? MaxClear : For(kind).Clear[Cell(p)] / (float)ClearScale;

        /// <summary>Closest standable point to p, for spawning and orders.</summary>
        public Vector2 NearestWalkable(Vector2 p, MoveKind kind, float radius, float maxSearch = 20)
        {
            if (kind == MoveKind.Air) return new Vector2(Mathf.Clamp(p.x, 1, _w - 1), Mathf.Clamp(p.y, 1, _h - 1));
            var l = For(kind); int need = (int)(Need[ClassOf(radius)] * ClearScale);
            if (_map.InBounds(p) && l.Clear[Cell(p)] >= need) return p;
            int c = NearestCell(l, p, need, maxSearch, null, 0); if (c >= 0) return Centre(c);
            c = NearestCell(l, p, 1, maxSearch, null, 0);      // nothing roomy: anywhere passable will do
            return c >= 0 ? Centre(c) : p;
        }

        int NearestCell(Layer l, Vector2 p, int need, float max, int[] region, int want)
        {
            int cx = Mathf.Clamp((int)p.x, 0, _w - 1), cy = Mathf.Clamp((int)p.y, 0, _h - 1), best = -1; float bd = float.MaxValue; int rm = Mathf.CeilToInt(max);
            for (int r = 0; r <= rm; r++)
            {
                if (best >= 0 && (r - 1) * (r - 1) > bd) break;
                for (int y = cy - r; y <= cy + r; y++)
                {
                    if (y < 0 || y >= _h) continue; bool edge = y == cy - r || y == cy + r;
                    for (int x = cx - r; x <= cx + r; x += edge || r == 0 ? 1 : 2 * r)
                    {
                        if (x < 0 || x >= _w) continue; int i = y * _w + x; if (l.Clear[i] < need || (region != null && region[i] != want)) continue;
                        float d = (Centre(i) - p).sqrMagnitude; if (d < bd) { bd = d; best = i; }
                    }
                }
            }
            return best;
        }

        // ------------------------------------------------------------------ search
        /// <summary>Travel cost per unit of distance: roads pull wheels, shallows slow everything but hovercraft.</summary>
        float CellCost(int i, MoveKind kind, Layer l, int need)
        {
            float c = 1; var s = (Surface)_map.Surface[i]; float depth = _map.WaterLevel - _map.CellHeight(i % _w, i / _w);
            switch (kind)
            {
                case MoveKind.Wheeled: c = s == Surface.Road || s == Surface.Deck ? 0.75f : s == Surface.Salt ? 0.95f : s == Surface.Cracked ? 1.1f : s == Surface.Rock ? 1.25f : 1.05f; if (depth > 0) c += 1.2f + depth * 4; break;
                case MoveKind.Hover: c = depth > 0 ? 0.9f : s == Surface.Rock ? 1.3f : 1; break;
                default: c = s == Surface.Road || s == Surface.Deck ? 0.88f : 1; if (depth > 0) c += 0.8f + depth * 3; break;
            }
            int slack = l.Clear[i] - need; if (slack < ClearScale * 2) c += 0.55f * (1 - slack / (ClearScale * 2f));   // keep off walls where there is room
            return c;
        }

        /// <summary>Find a smoothed path. Returns false and a best-effort partial path when the goal is unreachable.</summary>
        public bool FindPath(Vector2 from, Vector2 to, MoveKind kind, float radius, List<Vector2> result)
        {
            result.Clear();
            if (kind == MoveKind.Air || kind == MoveKind.Static) { result.Add(to); return true; }
            var l = For(kind); int cls = ClassOf(radius), need = (int)(Need[cls] * ClearScale); var region = Regions(l, cls);
            int start = Cell(from); bool detour = l.Clear[start] < need;
            if (detour) { start = NearestCell(l, from, need, 12, null, 0); if (start < 0) { result.Add(to); return false; } }
            int goal = _map.InBounds(to) ? Cell(to) : -1; bool exact = goal >= 0 && l.Clear[goal] >= need && region[goal] == region[start], reach = exact;
            if (!exact)
            {
                goal = NearestCell(l, to, need, Mathf.Max(_w, _h), region, region[start]); if (goal < 0) { result.Add(to); return false; }
                reach = (Centre(goal) - to).magnitude <= radius + 1.6f;      // a spot beside a wall still counts as arriving
            }
            if (start == goal) { if (detour) result.Add(Centre(start)); result.Add(exact ? to : Centre(goal)); return reach; }

            // Open ground is the common case: skip the search when a straight drive is fine and nothing cheaper beckons.
            Vector2 a = detour ? Centre(start) : from, b = exact ? to : Centre(goal);
            if ((b - a).sqrMagnitude < 144 && LineCost(l, a, b, kind, need, out float lc) && lc <= (b - a).magnitude * 1.3f) { if (detour) result.Add(a); result.Add(b); return reach; }

            int end = Search(l, start, goal, kind, need); if (end != goal) reach = false;
            _cells.Clear(); for (int i = end; i != start; i = _parent[i]) _cells.Add(i);
            _pts.Clear(); _pts.Add(a); for (int i = _cells.Count - 1; i >= 0; i--) _pts.Add(Centre(_cells[i]));
            if (end == goal && exact) _pts[_pts.Count - 1] = to;
            Smooth(l, kind, need); if (detour) result.Add(a); result.AddRange(_pts); return reach;
        }

        int Search(Layer l, int start, int goal, MoveKind kind, int need)
        {
            _run++; _heapCount = 0; int gx = goal % _w, gy = goal / _w; float min = kind == MoveKind.Wheeled ? 0.75f : 0.88f;
            float H(int i) { int dx = Mathf.Abs(i % _w - gx), dy = Mathf.Abs(i / _w - gy); return (Mathf.Max(dx, dy) + 0.4142f * Mathf.Min(dx, dy)) * min * 1.08f; }
            _g[start] = 0; _f[start] = H(start); _stamp[start] = _run; _parent[start] = start; _cost[start] = 1; Push(start);
            int best = start; float bestH = _f[start]; int budget = NodeBudget; bool small = need <= ClearScale / 2;
            while (_heapCount > 0 && budget-- > 0)
            {
                int i = Pop(); if (_closed[i] == _run) continue; _closed[i] = _run; if (i == goal) return goal;
                float h = H(i); if (h < bestH) { bestH = h; best = i; }
                int x = i % _w, y = i / _w;
                for (int d = 0; d < 8; d++)
                {
                    int ox = Dx[d], oy = Dy[d], nx = x + ox, ny = y + oy; if (nx < 0 || ny < 0 || nx >= _w || ny >= _h) continue;
                    int j = ny * _w + nx; if (_closed[j] == _run || l.Clear[j] < need) continue;
                    if (d >= 4 ? l.Clear[y * _w + nx] < need || l.Clear[ny * _w + x] < need : small && !Wide(l, Mathf.Min(x, nx), Mathf.Min(y, ny), ox == 0)) continue;   // no cutting corners, no squeezing through slots
                    if (_stamp[j] != _run) { _stamp[j] = _run; _g[j] = float.MaxValue; _cost[j] = CellCost(j, kind, l, need); }
                    float g = _g[i] + (d >= 4 ? 1.4142f : 1f) * 0.5f * (_cost[i] + _cost[j]); if (g >= _g[j]) continue;
                    _g[j] = g; _f[j] = g + H(j); _parent[j] = i; Push(j);
                }
            }
            return best;
        }
        static readonly int[] Dx = { 1, -1, 0, 0, 1, 1, -1, -1 }, Dy = { 0, 0, 1, -1, 1, -1, 1, -1 };

        // Lazy-deletion binary heap: a cell may be queued twice, the stale copy is skipped when popped.
        void Push(int c)
        {
            if (_heapCount >= _heap.Length) return;
            int i = _heapCount++; float f = _f[c];
            while (i > 0) { int p = (i - 1) >> 1; if (_key[p] <= f) break; _heap[i] = _heap[p]; _key[i] = _key[p]; i = p; }
            _heap[i] = c; _key[i] = f;
        }
        int Pop()
        {
            int top = _heap[0], last = _heap[--_heapCount]; float f = _key[_heapCount]; int i = 0;
            while (true) { int c = i * 2 + 1; if (c >= _heapCount) break; if (c + 1 < _heapCount && _key[c + 1] < _key[c]) c++; if (_key[c] >= f) break; _heap[i] = _heap[c]; _key[i] = _key[c]; i = c; }
            _heap[i] = last; _key[i] = f; return top;
        }

        /// <summary>String pulling: drop waypoints whenever the straight line is clear and no dearer than the route it replaces.</summary>
        void Smooth(Layer l, MoveKind kind, int need)
        {
            if (_pts.Count <= 2) { if (_pts.Count == 2) _pts.RemoveAt(0); return; }
            _sum.Clear(); _sum.Add(0);
            for (int i = 1; i < _pts.Count; i++) _sum.Add(_sum[i - 1] + (_pts[i] - _pts[i - 1]).magnitude * 0.5f * (CellCost(Cell(_pts[i - 1]), kind, l, need) + CellCost(Cell(_pts[i]), kind, l, need)));
            int write = 0, at = 0;
            while (at < _pts.Count - 1)
            {
                int next = at + 1;
                // Try far jumps first, then halve: most maps are open, so the first try usually lands.
                for (int step = Mathf.Min(48, _pts.Count - 1 - at); step > 1; step = step * 2 / 3)
                    if (LineCost(l, _pts[at], _pts[at + step], kind, need, out float c) && c <= (_sum[at + step] - _sum[at]) * 1.04f + 0.2f) { next = at + step; break; }
                _pts[write++] = _pts[next]; at = next;
            }
            _pts.RemoveRange(write, _pts.Count - write);
        }

        /// <summary>Walk a line through every cell it touches. False if any is too tight; otherwise its travel cost.</summary>
        bool LineCost(Layer l, Vector2 a, Vector2 b, MoveKind kind, int need, out float cost)
        {
            cost = 0; Vector2 d = b - a; float len = d.magnitude; if (len < 1e-3f) return true;
            if (need <= ClearScale / 2) { var side = new Vector2(-d.y, d.x) / len * 0.46f; if (!LinePass(l, a + side, b + side) || !LinePass(l, a - side, b - side)) return false; }   // small hulls: leave room at corners
            int x = Mathf.Clamp((int)a.x, 0, _w - 1), y = Mathf.Clamp((int)a.y, 0, _h - 1), sx = d.x > 0 ? 1 : -1, sy = d.y > 0 ? 1 : -1, guard = _w + _h; float t = 0;
            float tx = d.x == 0 ? float.MaxValue : ((sx > 0 ? x + 1 : x) - a.x) / d.x, ty = d.y == 0 ? float.MaxValue : ((sy > 0 ? y + 1 : y) - a.y) / d.y, ax = d.x == 0 ? float.MaxValue : Mathf.Abs(1 / d.x), ay = d.y == 0 ? float.MaxValue : Mathf.Abs(1 / d.y);
            while (guard-- > 0)
            {
                int c = y * _w + x; if (l.Clear[c] < need && t > 0) return false; float n = Mathf.Min(1, Mathf.Min(tx, ty)); cost += (n - t) * len * CellCost(c, kind, l, need); t = n; if (t >= 1) return true;
                if (tx < ty) { x += sx; tx += ax; } else { y += sy; ty += ay; } if (x < 0 || y < 0 || x >= _w || y >= _h) return false;
            }
            return true;
        }
        bool LinePass(Layer l, Vector2 a, Vector2 b)
        {
            float len = (b - a).magnitude; int n = Mathf.CeilToInt(len / 0.35f); for (int i = 1; i < n; i++) if (l.Pass[Cell(Vector2.Lerp(a, b, i / (float)n))] == 0) return false; return true;
        }

        // ------------------------------------------------------------------ collision helpers
        /// <summary>
        /// Move a hull of `radius` from one point to another against the grid, sliding along whatever it touches.
        /// A hull that is already inside something (a building fell on it, the sea rose) is always allowed to leave.
        /// </summary>
        public Vector2 Resolve(Vector2 from, Vector2 to, MoveKind kind, float radius)
        {
            to.x = Mathf.Clamp(to.x, radius * 0.5f, _w - radius * 0.5f); to.y = Mathf.Clamp(to.y, radius * 0.5f, _h - radius * 0.5f);
            if (kind == MoveKind.Air) return to;
            var l = For(kind); float r = Mathf.Min(radius, 2.5f) * 0.82f;
            if (l.Pass[Cell(from)] == 0)
            {
                int out_ = NearestCell(l, from, 1, 12, null, 0); if (out_ < 0) return to;
                return Vector2.MoveTowards(to, Centre(out_), Mathf.Max(0.02f, (to - from).magnitude * 0.8f));
            }
            for (int pass = 0; pass < 3; pass++)
            {
                bool hit = false; int x0 = Mathf.FloorToInt(to.x - r), x1 = Mathf.FloorToInt(to.x + r), y0 = Mathf.FloorToInt(to.y - r), y1 = Mathf.FloorToInt(to.y + r);
                float worst = 0; Vector2 push = default;
                for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++)
                {
                    if (x >= 0 && y >= 0 && x < _w && y < _h && l.Pass[y * _w + x] != 0) continue;
                    var near = new Vector2(Mathf.Clamp(to.x, x, x + 1), Mathf.Clamp(to.y, y, y + 1)); var d = to - near; float m = d.magnitude;
                    if (m >= r) continue;
                    float depth = r - m; Vector2 dir = m > 1e-3f ? d / m : (from - new Vector2(x + 0.5f, y + 0.5f)).normalized;
                    if (m <= 1e-3f) depth = r * 0.5f;
                    if (depth > worst) { worst = depth; push = dir * depth; hit = true; }
                }
                if (!hit) break; to += push;
            }
            return l.Pass[Cell(to)] != 0 ? to : from;
        }

        // ------------------------------------------------------------------ sight
        const float Eye = 1.5f;
        /// <summary>True when nothing solid (cliffs, big props, smoke) blocks a straight line of sight.</summary>
        public bool LineOfSight(Vector2 a, Vector2 b)
        {
            if (_smoke.Count > 0 && InSmoke(a, b)) return false;
            return !Raycast(a, b, out _);
        }

        /// <summary>First point where terrain or a tall solid prop interrupts a straight shot. Heights are above the local ground.</summary>
        public bool Raycast(Vector2 a, Vector2 b, out Vector2 hit, float heightA = Eye, float heightB = Eye)
        {
            hit = b; float len = (b - a).magnitude; if (len < 0.6f) return false;
            float ha = _map.HeightAt(a) + heightA, hb = _map.HeightAt(b) + heightB; int n = Mathf.CeilToInt(len / 0.5f), ca = Cell(a), cb = Cell(b);
            for (int i = 1; i < n; i++)
            {
                float t = i / (float)n; var p = Vector2.Lerp(a, b, t); if (!_map.InBounds(p)) continue; int c = Cell(p);
                if (_map.Tall[c] > 0 && c != ca && c != cb && _map.HeightAt(p) + _map.Tall[c] * 0.25f > Mathf.Lerp(ha, hb, t)) { hit = p; return true; }
                if (_map.HeightAt(p) > Mathf.Lerp(ha, hb, t) + 0.45f) { hit = p; return true; }
            }
            return false;
        }

        /// <summary>A smoke volume blocks sight for `seconds`. World.AddSmoke also draws it.</summary>
        public void AddSmoke(Vector2 pos, float radius, float seconds) => _smoke.Add(new Smoke { Pos = pos, Radius = radius, Until = Time.time + seconds });
        public bool IsInSmoke(Vector2 p) { float now = Time.time; for (int i = 0; i < _smoke.Count; i++) if (_smoke[i].Until > now && (p - _smoke[i].Pos).sqrMagnitude < _smoke[i].Radius * _smoke[i].Radius) return true; return false; }
        bool InSmoke(Vector2 a, Vector2 b)
        {
            float now = Time.time; Vector2 ab = b - a; float len2 = Mathf.Max(0.01f, ab.sqrMagnitude);
            for (int i = _smoke.Count - 1; i >= 0; i--)
            {
                var s = _smoke[i]; if (s.Until <= now) { _smoke.RemoveAt(i); continue; }
                float t = Mathf.Clamp01(Vector2.Dot(s.Pos - a, ab) / len2), r = s.Radius * 0.88f;
                if ((a + ab * t - s.Pos).sqrMagnitude < r * r) return true;
            }
            return false;
        }
    }
}
