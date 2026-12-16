using UnityEngine;

namespace Ebbfall
{
    /// <summary>Every minute or so a few gulls cross the picture, high up, with their shadows below. Only in weather a gull would fly in.</summary>
    public class GullFlock : MonoBehaviour
    {
        MapData _map; float _next;
        public static GullFlock Create(Transform parent, MapData map) { var f = new GameObject("Gulls").AddComponent<GullFlock>(); f.transform.SetParent(parent, false); f._map = map; f._next = Random.Range(9f, 30f); return f; }
        void Update()
        {
            if ((_next -= Time.deltaTime) > 0) return; _next = Random.Range(40f, 95f); var cam = CameraRig.I; var w = World.I; if (cam == null || w == null) return;
            var a = w.Ambience; if (a.Rain > 0.45f || a.Dust > 0.7f || w.Weather.Night01 > 0.6f) return; Release(cam.View, a.Wind);
        }
        /// <summary>Send a flock across the given view now.</summary>
        public void Release(Rect view, Vector2 wind)
        {
            float heading = Random.value < 0.5f ? Random.Range(-25f, 25f) : Random.Range(155f, 205f); var d = Proj.Dir(heading); Vector2 from = view.center - d * (view.width * 0.5f + 5) + new Vector2(-d.y, d.x) * Random.Range(-0.35f, 0.35f) * view.height;
            int n = Random.Range(3, 7); for (int i = 0; i < n; i++) { int side = i % 2 == 0 ? 1 : -1, rank = (i + 1) / 2; FxSystem.I?.Gull(from - d * (rank * 1.5f + Random.Range(0, 0.7f)) + new Vector2(-d.y, d.x) * (side * rank * 1.25f + Random.Range(-0.4f, 0.4f)), heading + Random.Range(-3f, 3f), Random.Range(5.2f, 6.2f), (view.width + 14) / 5.2f); }
        }
    }
}
