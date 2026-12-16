using Unity.U2D.Physics;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Something big that the sea can pick up: a barrel, a boat, driftwood, a dead machine.</summary>
    public interface IFloater
    {
        Vector2 Place { get; } float Girth { get; } bool Gone { get; }
        /// <summary>1 bobs like a cork, 0.2 wallows.</summary>
        float Lightness { get; }
        void Carry(Vector2 at, float sway, float lift);
        /// <summary>The sea has put it down here.</summary>
        void PutDown(Vector2 at);
    }

    public partial class DebrisField
    {
        const int Rafts = 28; struct Raft { public IFloater Who; public PhysicsBody Body; public Vector2 P; public float Phase, Aground, Up; } readonly Raft[] _raft = new Raft[Rafts]; struct Tally { public int Count; } Tally _afloat;

        /// <summary>Let the sea carry something from now on. It drifts with wind and swell, bumps into things, and is put down when it runs aground.</summary>
        public bool Adopt(IFloater who)
        {
            int at = -1; for (int i = 0; i < Rafts; i++) { if (_raft[i].Who == who) return true; if (_raft[i].Who == null && at < 0) at = i; } if (at < 0) return false;
            var d = _bodyDef; d.position = who.Place; d.linearVelocity = Vector2.zero; d.angularVelocity = 0; d.linearDamping = 0.6f; d.sleepingAllowed = false; var b = _world.CreateBody(d); if (!b.isValid) return false;
            var s = _shapeDef; s.density = 2.5f; s.contactFilter = new PhysicsShape.ContactFilter { categories = Big, contacts = AllHits }; b.CreateShape(new CircleGeometry { radius = Mathf.Max(0.2f, who.Girth) }, s); var ud = b.userData; ud.intValue = Cap + at; b.userData = ud;
            _raft[at] = new Raft { Who = who, Body = b, P = who.Place, Phase = Random.value * 10 }; _afloat.Count++; return true;
        }
        void Drop(int i) { if (_raft[i].Body.isValid) _raft[i].Body.Destroy(); _raft[i] = default; _afloat.Count--; }

        void MovedAfloat(int i, PhysicsTransform t)
        {
            ref Raft r = ref _raft[i]; if (r.Who == null) return; Vector2 to = t.position, d = to - r.P; var map = World.I.Map; float reach = r.Who.Girth * 0.8f;
            if (Solid(map, to + d.normalized * reach) && !Solid(map, r.P + d.normalized * reach)) { r.Body.position = r.P; r.Body.linearVelocity *= -0.35f; } else r.P = to;
        }
        void TickAfloat(float dt)
        {
            if (_afloat.Count == 0) return; var w = World.I; for (int i = 0; i < Rafts; i++)
            {
                ref Raft r = ref _raft[i]; if (r.Who == null) continue; if (r.Who.Gone || r.Who is Object o && o == null) { Drop(i); continue; }
                float depth = w.Map.DepthAt(r.P), light = r.Who.Lightness; r.Up = Mathf.MoveTowards(r.Up, depth > 0.2f ? 1 : 0, dt * 0.8f);
                if (depth < 0.18f) { r.Aground += dt; r.Body.linearDamping = 6; if (r.Aground > 1.5f) { var who = r.Who; var at = r.P; Drop(i); who.PutDown(at); continue; } } else { r.Aground = 0; r.Body.linearDamping = 0.6f; }
                float t = w.Clock * 0.13f; Vector2 swell = new Vector2(Mathf.PerlinNoise(r.P.x * 0.07f + t, r.P.y * 0.07f) - 0.46f, Mathf.PerlinNoise(r.P.x * 0.07f + 31, r.P.y * 0.07f - t) - 0.46f) * (0.9f + 2.2f * Mathf.Clamp01(Mathf.Abs(w.WaterRate) * 8)), drift = (w.Ambience.Wind * 0.10f + swell) * light;
                var v = r.Body.linearVelocity; r.Body.linearVelocity = v + (drift - v) * Mathf.Min(1, dt * 0.7f); float ph = w.Clock * (1.1f + light * 0.5f) + r.Phase; r.Who.Carry(r.P, Mathf.Sin(ph) * (2.2f + 3.5f * light) * r.Up, Mathf.Sin(ph * 1.31f) * 0.05f * r.Up);
            }
        }
    }
}
