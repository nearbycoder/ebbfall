using UnityEngine;

namespace Ebbfall
{
    /// <summary>Tankers and haulers: follow a path in file, keep their distance, stop when blocked, wait for an escort if told to.</summary>
    public class ConvoyBrain : UnitBrain
    {
        /// <summary>Distance driven along the path so far; larger is further ahead.</summary>
        public float Progress { get; private set; }
        /// <summary>Why the vehicle is standing still, for the HUD and autopilot: null, "enemy", "escort", "blocked" or "spacing".</summary>
        public string Waiting { get; private set; }
        float _blocked, _honk;
        protected override bool NeedsWarning(WeaponDef w) => false;
        public override void Tick(float dt)
        {
            Unit.Control = default; Waiting = null; bool path = Order.Kind == OrderKind.FollowPath || Order.Kind == OrderKind.Patrol; if (!path) { if (Order.Kind == OrderKind.MoveTo || Order.Kind == OrderKind.Retreat || Order.Kind == OrderKind.AttackMove) { if (!Arrived && Go(Order.Point, 2.5f, dt, Pace())) Arrived = true; } else if (Order.Kind == OrderKind.Escort && Order.Target != null && Order.Target.Alive) Station(Order.Target.Pos - Order.Target.Forward * Order.Radius, 2.5f, dt); return; }
            if (Order.Path == null || Order.Path.Length == 0 || Arrived) return; float speed = Pace(); if (speed > 0 && Go(Order.Path[Mathf.Min(_leg, Order.Path.Length - 1)], Reach(), dt, speed, 0.5f)) { _leg++; if (_leg >= Order.Path.Length) { if (Order.Loop) _leg = 0; else Arrived = true; } } Measure();
        }
        public override void SetOrder(Order o) { base.SetOrder(o); Progress = 0; _blocked = 0; if (Unit != null && o.Path != null) { float best = 1e9f; for (int i = 0; i < o.Path.Length; i++) { float d = (o.Path[i] - Unit.Pos).sqrMagnitude; if (d < best - 4) { best = d; _leg = i; } } if (_leg < o.Path.Length - 1 && best < 400) { Vector2 a = o.Path[_leg], b = o.Path[_leg + 1]; if (Vector2.Dot(Unit.Pos - a, b - a) > 0) _leg++; } Measure(); } }
        /// <summary>How close counts as there. At the far end it grows as the file parks up, so the last truck is not left circling the first.</summary>
        float Reach()
        {
            if (_leg < Order.Path.Length - 1 || Order.Loop) return 2.6f; float r = 2.6f; var all = Unit.All; for (int i = 0; i < all.Count; i++) if (all[i] != Unit && all[i].Brain is ConvoyBrain c && c.Arrived && c.Order.Path == Order.Path) r += 1.5f; return Mathf.Min(r, 5.6f);
        }
        void Measure() { if (Order.Path == null) return; float s = 0; int n = Mathf.Min(_leg, Order.Path.Length - 1); for (int i = 1; i <= n; i++) s += (Order.Path[i] - Order.Path[i - 1]).magnitude; Progress = s - (Order.Path[n] - Unit.Pos).magnitude; }

        /// <summary>0..1 throttle after spacing, blockages, threats and escort rules.</summary>
        float Pace()
        {
            float k = 1; var all = Unit.All; Vector2 me = Unit.Pos, f = Unit.Forward; bool near = EscortRange <= 0; bool block = false;
            for (int i = 0; i < all.Count; i++)
            {
                var u = all[i]; if (u == Unit || u.IsAir) { if (u != Unit && u.Tag == "squad" && (u.Pos - me).sqrMagnitude < EscortRange * EscortRange) near = true; else if (u == Unit) continue; }
                Vector2 d = u.Pos - me; float m = d.magnitude; if (u.Tag == "squad" && m < EscortRange) near = true;
                if (StopForEnemies && Unit.Hostile(Unit.Team, u.Team) && m < StopRange && u.Def.Move != MoveKind.Static) { Waiting = "enemy"; return 0; }
                if (u.Brain is ConvoyBrain c && c.Order.Path == Order.Path && Order.Path != null) { float gap = c.Progress - Progress; if (c.Progress > Progress && gap < Spacing * 1.6f && !c.Arrived) { k = Mathf.Min(k, Mathf.Clamp01((gap - Spacing * 0.55f) / (Spacing * 0.6f))); if (k < 0.05f) Waiting = "spacing"; } }
                else if (!u.IsAir && m < Unit.Def.Radius + u.Def.Radius + 1.5f && Vector2.Dot(d / Mathf.Max(0.1f, m), f) > 0.75f) block = true;
            }
            if (!near) { Waiting = "escort"; return 0; }
            _blocked = block ? _blocked + Time.deltaTime : 0; if (block && _blocked < 2.2f) { Waiting = "blocked"; if (_honk < Time.time) { _honk = Time.time + 5; AudioDirector.Play("horn", me); } return 0; } return k;
        }
    }
}
