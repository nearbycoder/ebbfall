using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Harness extras: `-overview` holds the camera over the whole map (use a -res with the map's proportions),
    /// `-lookat x,y[,size]` holds it on one spot. For judging a battlefield as a picture.
    /// </summary>
    class Overview : MonoBehaviour
    {
        Vector2? _at; float _size = 999;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-lookat"); bool all = System.Array.IndexOf(a, "-overview") >= 0; if (i < 0 && !all) return; var o = new GameObject("Overview").AddComponent<Overview>(); DontDestroyOnLoad(o.gameObject); if (all || i + 1 >= a.Length) return;
            var p = a[i + 1].Split(','); float F(string s) => float.Parse(s, System.Globalization.CultureInfo.InvariantCulture); o._at = new Vector2(F(p[0]), F(p[1])); o._size = p.Length > 2 ? F(p[2]) : 10.5f;
        }
        void Update() { var c = CameraRig.I; var w = World.I; if (c == null || w == null) return; c.Focus = _at ?? new Vector2(w.Map.W, w.Map.H) * 0.5f; c.FocusSize = _size; }
    }
}
