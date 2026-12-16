using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>The people of Pilings. They line the road when we drive in, go indoors at the first bell, and come out in the morning to count.</summary>
    public partial class M04Pilings
    {
        const int Child = 5, NanLook = 4; Vector2[] _doors;
        Vector2[] Doors { get { if (_doors == null) { var l = new List<Vector2>(); foreach (var h in World.Tagged("house")) l.Add(h.Position + V(0.2f, -2.5f)); _doors = l.ToArray(); } return _doors; } }
        Vector2 Door(Vector2 from) { Vector2 best = from; float bd = 1e9f; foreach (var d in Doors) { float k = (d - from).sqrMagnitude; if (k < bd) { bd = k; best = d; } } return best; }

        void Welcome()
        {
            var p = People.Here; p.Crowd(V(60.4f, 17.6f), 1.8f, 4, 180, 0.7f); p.Crowd(V(49.8f, 26), 1.6f, 4, 0, 0.6f); p.Crowd(V(57.4f, 34), 1.5f, 4, 190, 0.7f); p.Crowd(V(48.8f, 49.4f), 2.2f, 8, 300, 0.3f); p.Crowd(V(57.6f, 49.6f), 2, 7, 240, 0.3f); p.Crowd(V(66, 56), 1.6f, 4, 220, 0.3f); p.Crowd(V(80, 46.4f), 2.6f, 6, 200); p.Crowd(V(46, 66.4f), 2, 4, 270); p.Crowd(V(37.6f, 33.4f), 1.8f, 4, 320, 0.3f);
            p.Add(V(53, 53.4f), NanLook, 262, true);
            // Somebody small runs ahead of us all the way to the square.
            var c = p.Add(V(56.2f, 13), Child, 100); c.Speed = 4.4f; p.Walk(c, x => x.Waving = true, V(53.2f, 20), V(52, 29), V(51, 38), V(51.2f, 45.6f), V(52, 52.6f));
        }
        void Indoors()
        {
            foreach (var q in new List<People.Person>(People.Here.All)) { q.Waving = false; q.Speed = Random.Range(2.4f, 3.2f); q.Delay = Random.Range(0.1f, 1.8f); People.Here.Walk(q, x => People.Here.Remove(x), Door(q.At)); }
        }
        void Outdoors()
        {
            var p = People.Here; int n = 0; foreach (var d in Doors)
            {
                if ((d - Square).sqrMagnitude > 21 * 21) { for (int i = 0; i < 2; i++) p.Walk(p.Add(d + V(i * 0.7f - 0.3f, 0)), null, d + V(i * 1.6f - 0.8f, -0.6f)); continue; }
                for (int i = 0; i < 3; i++) { float a = n++ * 2.4f; var q = p.Add(d + Random.insideUnitCircle * 0.3f, i == 0 ? 1 : -1); q.Delay = Random.Range(0, 5f); q.Speed *= 1.3f; Vector2 to = Square + V(Mathf.Cos(a) * 6.4f, Mathf.Sin(a) * 4.2f); p.Walk(q, x => { x.Heading = Proj.Heading(Square - x.At); x.Waving = Random.value < 0.3f; }, d + V(0, -0.5f), to); }
            }
            p.Add(V(53, 53.4f), NanLook, 262, true);
        }
        /// <summary>Somebody is always cooking.</summary>
        void Chimneys() { int i = 0; foreach (var h in World.Tagged("house")) if (i++ % 2 == 0) Fx.Loop("smolder", h.Position + V(1.1f, 0.2f), 0.9f, 3600, null, 5.6f); }
    }
}
