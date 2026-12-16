using System;
using System.Globalization;
using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>
    /// A tourist's camera for judging battlefields: -look "x,y,size;x,y,size;..." [-lookevery S] holds the camera on each place in turn
    /// (size is half the height of the view, 10.5 in play). Use it with -mission, -shotdir and the same -shotevery, usually with -nohud.
    /// -reach ["x,y;..."] logs, once, which points, zones, salvage and extra places each kind of rig can drive to from the start, how far it is,
    /// and the pockets of ground (middle and cells) that are cut off from it.
    /// </summary>
    public class DevLook : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot() { var a = Environment.GetCommandLineArgs(); int rc = Array.IndexOf(a, "-reach"); if (rc >= 0) { var q = new GameObject("DevReach").AddComponent<DevReach>(); DontDestroyOnLoad(q.gameObject); if (rc + 1 < a.Length && a[rc + 1].Contains(",")) q.Extra = a[rc + 1]; } int i = Array.IndexOf(a, "-look"); if (i < 0 || i + 1 >= a.Length) return; var l = new GameObject("DevLook").AddComponent<DevLook>(); DontDestroyOnLoad(l.gameObject); l.Read(a[i + 1]); int e = Array.IndexOf(a, "-lookevery"); if (e >= 0 && e + 1 < a.Length) l._every = float.Parse(a[e + 1], CultureInfo.InvariantCulture); }
        Vector3[] _at; float _every = 1; float _start = -1; int _last = -1;
        void Read(string s) { var p = s.Split(';'); _at = new Vector3[p.Length]; for (int i = 0; i < p.Length; i++) { var q = p[i].Split(','); _at[i] = new Vector3(float.Parse(q[0], CultureInfo.InvariantCulture), float.Parse(q[1], CultureInfo.InvariantCulture), q.Length > 2 ? float.Parse(q[2], CultureInfo.InvariantCulture) : 10.5f); } }
        void LateUpdate()
        {
            var c = CameraRig.I; if (c == null || _at == null) return; if (_start < 0) _start = Time.time; int i = Mathf.Min(_at.Length - 1, (int)((Time.time - _start + _every * 0.4f) / _every)); c.Focus = _at[i]; c.FocusSize = _at[i].z; if (i != _last) { _last = i; c.SnapTo(_at[i]); }
        }
    }
    public class DevReach : MonoBehaviour
    {
        public string Extra; float _t;
        void Update()
        {
            if (World.I == null || SquadController.I == null || SquadController.I.Active == null || (_t += Time.deltaTime) < 1) return; var from = World.I.Map.Points.TryGetValue("start", out var sp) ? sp : SquadController.I.Active.Position; var places = new System.Collections.Generic.List<(string, Vector2)>();
            foreach (var p in World.I.Map.Points) places.Add((p.Key, p.Value)); foreach (var z in World.I.Map.Zones) places.Add((z.Key, z.Value.Center)); if (Extra != null) foreach (var e in Extra.Split(';')) { var q = e.Split(','); places.Add(("extra", new Vector2(float.Parse(q[0], CultureInfo.InvariantCulture), float.Parse(q[1], CultureInfo.InvariantCulture)))); }
            foreach (var r in FindObjectsByType<Transform>(FindObjectsSortMode.None)) if (r.name == "Pickups") foreach (Transform g in r) if (g.gameObject.activeSelf) places.Add(("salvage", g.position));
            var l = new System.Collections.Generic.List<Vector2>(); foreach (var (n, at) in places) { string s = "REACH " + n + at.ToString("0"); foreach (var (k, r, name) in new[] { (MoveKind.Wheeled, 0.9f, "wheels"), (MoveKind.Tracked, 1.35f, "tracks"), (MoveKind.Hover, 1.2f, "hover") }) { bool ok = World.I.Nav.FindPath(World.I.Nav.NearestWalkable(from, k, r), at, k, r, l); float d = 0; for (int i = 1; i < l.Count; i++) d += (l[i] - l[i - 1]).magnitude; s += "  " + name + (ok ? " " + d.ToString("0") : " NO"); } Debug.Log(s); } Pockets(World.I.Nav.NearestWalkable(from, MoveKind.Wheeled, 0.9f)); Destroy(gameObject);
        }
        /// <summary>Ground a rig could be squeezed into and then has no way to drive out of.</summary>
        static void Pockets(Vector2 from)
        {
            var m = World.I.Map; int w = m.W, h = m.H; var id = new int[w * h]; var q = new System.Collections.Generic.Queue<int>(); foreach (var (k, r, name) in new[] { (MoveKind.Wheeled, 0.9f, "wheels"), (MoveKind.Tracked, 1.35f, "tracks"), (MoveKind.Hover, 1.2f, "hover") })
            {
                Array.Clear(id, 0, id.Length); int n = 0, home = -1; bool Open(int i) => id[i] == 0 && World.I.Nav.IsWalkable(new Vector2(i % w + 0.5f, i / w + 0.5f), k, r); var list = new System.Collections.Generic.List<(int, int, Vector2)>(); int at0 = (int)from.y * w + (int)from.x;
                for (int s = 0; s < id.Length; s++) { if (!Open(s)) continue; n++; int c = 0; Vector2 sum = default; q.Enqueue(s); id[s] = n; while (q.Count > 0) { int i = q.Dequeue(), x = i % w, y = i / w; c++; sum += new Vector2(x + 0.5f, y + 0.5f); if (i == at0) home = n; if (x > 0 && Open(i - 1)) { id[i - 1] = n; q.Enqueue(i - 1); } if (x < w - 1 && Open(i + 1)) { id[i + 1] = n; q.Enqueue(i + 1); } if (y > 0 && Open(i - w)) { id[i - w] = n; q.Enqueue(i - w); } if (y < h - 1 && Open(i + w)) { id[i + w] = n; q.Enqueue(i + w); } } list.Add((n, c, sum / c)); }
                string o = "REACH pockets " + name + ":"; foreach (var (a, c, p) in list) if (a != home && c > 2) o += " " + p.ToString("0") + "x" + c; Debug.Log(o);
            }
            // One cell wide: the path finder sends small rigs through, the hull does not fit.
            string tight = "REACH tight:"; bool Shut(int x, int y) => !m.CellPassable(x, y, MoveKind.Wheeled); for (int y = 1; y < h - 1; y++) for (int x = 1; x < w - 1; x++) if (!Shut(x, y) && (Shut(x - 1, y) && Shut(x + 1, y) && !Shut(x, y - 1) && !Shut(x, y + 1) || Shut(x, y - 1) && Shut(x, y + 1) && !Shut(x - 1, y) && !Shut(x + 1, y))) tight += " " + x + "," + y; Debug.Log(tight);
        }
    }
}
