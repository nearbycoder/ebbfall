using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Gulls that know the way, one for each job, never more than three and fewer where the picture is small. Off screen: the bird flies ahead of a tin arrow that points straight at the job, with the
    /// distance painted under it. On screen: the arrow hangs over the very spot and the bird wheels round it. Other spots of the same job get a chalked ring.
    /// </summary>
    public class HudGulls : SeaThing
    {
        public const int Most = 3, Rings = 8;
        sealed class Bird { public Objective O; public bool On, Off, Placed; public Vector2 Spot, Goal, P, V, Arrow; public float Show, A, Tack, Beat, Effort, Point, Pop, Seed, There, Side = 1, SideIn = 1; public Rect Says; public int Metres = -1; public readonly SeaText T = new SeaText(); public SeaPiece Flag; }
        readonly Bird[] _b = new Bird[Most]; readonly SeaPiece[] _f = new SeaPiece[8]; readonly HudPiece _arrow = HudArt.Get("arrow"), _ring = HudArt.Get("ringmark"); readonly SeaPen.Brush _ink = new SeaPen.Brush(); readonly Vector2[] _rings = new Vector2[Rings]; int _ringCount; float _wait, _all; Vector2 _size = new Vector2(1920, 1080); readonly List<Vector2> _pts = new List<Vector2>(64);
        public bool Away = true; /// <summary>Bands at the head and foot of the screen the arrows stay out of, in units. What else is in the way is read from HudView.Keep.</summary>
        public float Head = 170, Foot = 170; /// <summary>How many birds may fly at once.</summary>
        public int Limit = Most;
        public HudGulls() { At(0, 0); for (int i = 0; i < 8; i++) _f[i] = SeaArt.Get("gull" + i); for (int i = 0; i < Most; i++) _b[i] = new Bird { Seed = i * 2.1f }; }
        public void Strike() { foreach (var b in _b) { b.O = null; b.On = false; b.Show = 0; b.Placed = false; } _ringCount = 0; _wait = 0; }
        protected override void Shown() { foreach (var b in _b) b.Metres = -1; }

        /// <summary>Marker lists are built by the missions, so they are read six times a second and the birds glide in between.</summary>
        public void Gather(List<Objective> jobs, Unit me, float dt)
        {
            _wait -= dt; if (_wait > 0 || me == null) return; _wait = 0.16f; _ringCount = 0; foreach (var b in _b) b.On = false; int n = 0;
            for (int pass = 0; pass < 2; pass++) for (int i = 0; i < jobs.Count; i++)      // what must be done before what may be done
            {
                var o = jobs[i]; if (o.State != ObjectiveState.Active || o.Markers == null || o.Optional != (pass == 1)) continue; var all = o.Markers(); if (all == null) continue; _pts.Clear(); foreach (var p in all) { _pts.Add(p); if (_pts.Count == 64) break; } if (_pts.Count == 0) continue;
                Bird mine = null; foreach (var b in _b) if (b.O == o) mine = b; if (mine == null) { if (n >= Limit) continue; foreach (var b in _b) if (b.O == null || !Wanted(b.O, jobs)) { mine = b; break; } if (mine == null) continue; mine.O = o; mine.Metres = -1; mine.Pop = 1; mine.Flag = SeaArt.Get(HudJobs.Flag(o)); mine.Spot = Near(me.Position, null); mine.Goal = mine.Spot; }
                // Stay with one target until another is clearly nearer, or the bird would dither between two.
                Vector2 to = Near(me.Position, mine.Goal); if ((to - mine.Goal).sqrMagnitude > 30) mine.Pop = 0.7f; mine.Goal = to; bool told = false; foreach (var b in _b) if (b != mine && b.On && (b.Goal - to).sqrMagnitude < 9) told = true; if (told) continue; mine.On = true; n++;      // two jobs at one spot need one bird
                if (_pts.Count > 1) foreach (var p in _pts) if (_ringCount < Rings && (p - to).sqrMagnitude > 1) _rings[_ringCount++] = p;
            }
        }
        static bool Wanted(Objective o, List<Objective> jobs) => o.State == ObjectiveState.Active && jobs.Contains(o);
        Vector2 Near(Vector2 me, Vector2? keep)
        {
            float best = 1e9f, kept = 1e9f; Vector2 at = _pts[0], old = at; foreach (var p in _pts) { float d = (p - me).sqrMagnitude; if (d < best) { best = d; at = p; } if (keep.HasValue) { float q = (p - keep.Value).sqrMagnitude; if (q < kept) { kept = q; old = p; } } }
            return keep.HasValue && kept < 25 && (old - me).magnitude < Mathf.Sqrt(best) * 1.25f + 2 ? old : at;
        }
        Vector2 _rig; Camera _cam;
        public void Look(Camera cam, Vector2 size, Vector2 rig) { _cam = cam; _size = size; _rig = rig; }
        Vector2 Screen(Vector2 w, float up = 0) { var v = _cam.WorldToViewportPoint(new Vector3(w.x, w.y + up, 0)); return new Vector2(v.x * _size.x, (1 - v.y) * _size.y); }

        /// <summary>From the ring inwards along the same line until nothing is in the way, so the arrow never points anywhere but at the job. Failing that, out along the nearer side.</summary>
        Vector2 Stand(Vector2 mid, Vector2 u, Vector2 half, Vector2 last)
        {
            float k = Ring(u, half); for (float t = 1; t > 0.34f; t -= 0.07f) { Vector2 p = mid + u * (k * t); if (t < 0.45f && (p - _rig).sqrMagnitude < 190 * 190) break; if (HudView.Clear(p, 58)) return p; }
            Vector2 was = last - mid; float side = u.x * was.y - u.y * was.x < 0 ? -1 : 1; for (int i = 2; i < 20; i++) { float a = (i >> 1) * 8 * Mathf.Deg2Rad * ((i & 1) == 0 ? side : -side), c = Mathf.Cos(a), n = Mathf.Sin(a); var v = new Vector2(u.x * c - u.y * n, u.x * n + u.y * c); float r = Ring(v, half); for (float t = 1; t > 0.7f; t -= 0.1f) { Vector2 p = mid + v * (r * t); if (HudView.Clear(p, 58)) return p; } }      // something wide hangs there: a little way along the ring, on the side it is already on
            Vector2 q = mid + u * k; for (int i = 0; i < HudView.Keep.Length; i++) { var r = HudView.Keep[i]; if (r.width <= 0 || !r.Contains(q)) continue; bool low = r.center.y > _size.y * 0.5f; if (Mathf.Abs(u.x) * 0.8f > Mathf.Abs(u.y) || i == HudView.Radio) q.y = low ? r.yMin - 50 : r.yMax + 50; else q.x = r.center.x < _size.x * 0.5f ? r.xMax + 50 : r.xMin - 50; } return q;
        }
        /// <summary>The bird keeps behind its arrow, or comes up beside it when words stand there.</summary>
        static Vector2 Behind(Vector2 arrow, float point, float tack) => arrow - new Vector2(Mathf.Cos(point + tack), Mathf.Sin(point + tack)) * 98; static readonly float[] Tacks = { 0, 0.9f, -0.9f, 1.4f, -1.4f };
        static float Ring(Vector2 u, Vector2 half) => 1 / Mathf.Sqrt(u.x * u.x / (half.x * half.x) + u.y * u.y / (half.y * half.y));
        /// <summary>A winch is already turning there: the ring on the ground says the rest.</summary>
        static bool Worked(Vector2 p) { var all = Hook.All; for (int i = 0; i < all.Count; i++) if (all[i].By != null && (all[i].Position - p).sqrMagnitude < 9) return true; return false; }
        protected override bool Step(float dt)
        {
            if (_cam == null) return false; float was = _all; _all = Sea.Ease(_all, Away ? 0 : 1, 0.08f, dt); if (Away && _all < 0.004f) { _all = 0; return was > 0; } var me = SquadController.I != null ? SquadController.I.Active : null; float t = Sea.T; Vector2 mid = new Vector2(_size.x * 0.5f, (Head + _size.y - Foot) * 0.5f), half = new Vector2(Mathf.Min(_size.x * 0.5f - 190, _size.y * 0.68f), (_size.y - Head - Foot) * 0.5f - 56);
            for (int i = 0; i < Most; i++)
            {
                var b = _b[i]; bool on = b.On && b.O != null && b.O.State == ObjectiveState.Active && me != null; b.Show = Sea.Ease(b.Show, on ? 1 : 0, on ? 0.09f : 0.12f, dt); if (!on && b.Show < 0.01f) { b.O = null; b.Placed = false; continue; } b.Pop *= Mathf.Pow(0.95f, dt * 60); if (me != null) b.There = Sea.Ease(b.There, !b.Off && (Vector2.Distance(me.Position, b.Spot) < me.Def.Radius + 1.4f || Worked(b.Spot)) || HudView.Keep[HudView.Words].Contains(b.Arrow) ? 1 : 0, 0.12f, dt);
                b.Spot = (b.Goal - b.Spot).sqrMagnitude > 36 ? b.Goal : Vector2.Lerp(b.Spot, b.Goal, 1 - Mathf.Exp(-12 * dt)); Vector2 s = Screen(b.Spot, 1.1f), d = s - mid; float grow = b.Off ? 0.86f : 1; bool off = Mathf.Abs(d.x) > (_size.x * 0.5f - 90) * grow || s.y < (Head - 30) / grow || s.y > _size.y - (Foot - 40) / Mathf.Sqrt(grow) || !HudView.Clear(s - new Vector2(0, 50), b.Off ? 70 : 24, HudView.Names); if (off != b.Off || !b.Placed) { b.Off = off; b.Pop = Mathf.Max(b.Pop, 0.8f); }
                Vector2 want, arrow; float point, far = me == null ? 0 : Vector2.Distance(me.Position, b.Spot);
                if (off)
                {
                    float a = Mathf.Atan2(d.y, d.x);
                    Vector2 u = new Vector2(Mathf.Cos(a), Mathf.Sin(a)); arrow = Stand(mid, u, half, b.Placed ? b.Arrow : mid);
                    for (int j = 0; j < i; j++) if (_b[j].Show > 0.1f && _b[j].Placed) { Vector2 gap = arrow - _b[j].Arrow; const float Room = 215; if (Mathf.Abs(gap.y) > 120 || Mathf.Abs(gap.x) > Room) continue; float left = _b[j].Arrow.x - Room, right = _b[j].Arrow.x + Room; bool first = (gap.x < 0 || right > _size.x - 130) && left > 130; float x = first ? left : right, z = first ? right : left; arrow.x = !HudView.Clear(new Vector2(x, arrow.y), 58) && z > 130 && z < _size.x - 130 && HudView.Clear(new Vector2(z, arrow.y), 58) ? z : x; }      // two jobs in one direction stand side by side instead of hiding each other
                    point = Mathf.Atan2(s.y - arrow.y, s.x - arrow.x); if (Mathf.Abs(Mathf.DeltaAngle(point * Mathf.Rad2Deg, a * Mathf.Rad2Deg)) > 40) point = a; want = Behind(arrow, point, b.Tack); for (int j = 0; j < Tacks.Length && !HudView.Clear(want, 42); j++) { var w = Behind(arrow, point, Tacks[j]); if (HudView.Clear(w, 42)) { want = w; b.Tack = Tacks[j]; } } if (b.Tack != 0 && HudView.Clear(Behind(arrow, point, 0), 56)) b.Tack = 0;
                }
                else { point = Mathf.PI * 0.5f; arrow = s + new Vector2(0, -84 - Mathf.Abs(Mathf.Sin(t * 2.6f + b.Seed)) * 16 * Sea.Motion); float a = t * 1.15f + b.Seed; var mine = new Vector2(Mathf.Clamp(s.x, 180, _size.x - 180), s.y - 40); var say = HudView.Keep[HudView.Prompt]; if (say.width > 0 && say.Overlaps(new Rect(mine.x - 158, mine.y - 125, 316, 250))) mine.y = Mathf.Min(say.yMax + 128, _size.y - 130); want = mine + new Vector2(Mathf.Cos(a), Mathf.Sin(a) * 0.72f) * 118; }      // it circles under the words rather than behind them
                if (!b.Placed) { b.Placed = true; b.P = _rig + new Vector2(0, -40); b.Arrow = arrow; b.Point = point; b.V = Vector2.zero; }
                b.Arrow = Sea.Ease(b.Arrow, arrow, off ? 0.16f : 0.30f, dt); b.Point += Mathf.DeltaAngle(b.Point * Mathf.Rad2Deg, point * Mathf.Rad2Deg) * Mathf.Deg2Rad * (1 - Mathf.Exp(-dt * 12));
                Vector2 to = want - b.P; b.V = Vector2.Lerp(b.V, to * 5.5f, 1 - Mathf.Exp(-dt * 8)); b.P += b.V * dt; float speed = b.V.magnitude, look = off && to.magnitude < 170 ? b.Point : speed > 30 ? Mathf.Atan2(b.V.y, b.V.x) : b.A; b.A += Mathf.DeltaAngle(b.A * Mathf.Rad2Deg, look * Mathf.Rad2Deg) * Mathf.Deg2Rad * (1 - Mathf.Exp(-dt * 7)); b.Effort = Mathf.Lerp(b.Effort, speed > 110 || Mathf.Sin(t * 0.9f + b.Seed) < 0.1f ? 1 : 0, 1 - Mathf.Exp(-dt * 3)); b.Beat += dt * (b.Effort > 0.4f ? (Sea.Calm ? 6 : 11) : 0);
                bool crowd = false; if (off && b.T.Count > 0) { Vector2 tip = b.Arrow; float lw = b.T.Width * 0.5f + 8; bool Free(float side) { Vector2 l = Label(b, tip, 108, side); var r = new Rect(l.x - lw, l.y - 24, lw * 2, 48); if (!HudView.Inside(r, 10) || !HudView.Clear(r)) return false; for (int j = 0; j < i; j++) if (_b[j].Show > 0.2f && _b[j].Placed && _b[j].Off && _b[j].SideIn > 0 && _b[j].Says.Overlaps(r)) return false; for (int j = 0; j < Most; j++) if (_b[j].Show > 0.2f && _b[j].Placed && (Mathf.Abs(_b[j].P.x - l.x) < (j == i ? 34 : 60) + lw && Mathf.Abs(_b[j].P.y - l.y) < (j == i ? 54 : 64) || j != i && Mathf.Abs(_b[j].Arrow.x - l.x) < 50 + lw && Mathf.Abs(_b[j].Arrow.y - l.y) < 70)) return false; return true; } if (!Free(b.Side)) { if (Free(-b.Side)) { b.Side = -b.Side; b.SideIn = 0; } else crowd = true; } } b.SideIn = Mathf.MoveTowards(b.SideIn, crowd ? 0 : 1, dt * 5); { Vector2 l = Label(b, b.Arrow, 108, b.Side); float lw = b.T.Width * 0.5f + 8; b.Says = new Rect(l.x - lw, l.y - 24, lw * 2, 48); }      // no free side: the arrow is enough for now
                int m = far < 10 ? -2 : far < 60 ? Mathf.RoundToInt(far / 2) * 2 : Mathf.RoundToInt(far / 5) * 5; if (m != b.Metres) { b.Metres = m; b.T.Set(m < 0 ? "" : Ui.Metres(m), 46); }
            }
            var one = _b[0]; HudView.Bird = one.Show > 0.2f && one.Placed ? Rect.MinMaxRect(Mathf.Min(one.P.x, one.Arrow.x) - 60, Mathf.Min(one.P.y, one.Arrow.y) - 60, Mathf.Max(one.P.x, one.Arrow.x) + 60, Mathf.Max(one.P.y, one.Arrow.y) + 60) : default; HudView.Arrow = one.Show > 0.2f && one.Placed && one.There < 0.5f ? new Rect(one.Arrow.x - 48, one.Arrow.y - 48, 96, 96) : default; return true;
        }
        /// <summary>The distance goes beside the arrow and a little ahead of it, on the lower side while that is free, so the bird behind never flies through the number.</summary>
        static Vector2 Label(Bird b, Vector2 at, float size, float side)
        {
            Vector2 u = new Vector2(Mathf.Cos(b.Point), Mathf.Sin(b.Point)), n = new Vector2(-u.y, u.x); if (n.y < 0) n = -n; n *= side; return at + u * 14 + n * (size * 0.40f + 12 + Mathf.Abs(n.x) * b.T.Width * 0.5f + Mathf.Abs(n.y) * 22);
        }
        protected override void Paint(SeaPen pen)
        {
            if (_all < 0.01f || _cam == null) return;
            for (int i = 0; i < _ringCount; i++) { Vector2 s = Screen(_rings[i]); if (s.x < 60 || s.x > _size.x - 60 || s.y < 120 || s.y > _size.y - 60) continue; float k = 92 + 5 * Mathf.Sin(Sea.T * 3 + i) * Sea.Motion; pen.Alpha = 0.85f * _all; pen.Tint = new Color(0.02f, 0.02f, 0.02f, 0.7f); pen.Hud(_ring, s.x + 2, s.y + 4, k * 1.03f, i, 0.5f, 0.5f, 0.8f); pen.Tint = SeaPaint.Amber; pen.Hud(_ring, s.x, s.y, k, i, 0.5f, 0.5f, 0.8f); pen.Reset(); }
            for (int i = Most - 1; i >= 0; i--)
            {
                var b = _b[i]; if (b.Show < 0.01f || !b.Placed) continue; float a = b.Show * _all, size = (b.Off ? 108 : 94) * (1 + b.Pop * 0.35f * Sea.Motion) * (b.O != null && b.O.Optional ? 0.82f : 1), w = 80, nudge = b.Off ? Mathf.Sin(Sea.T * 4.2f + b.Seed) * 6 * Sea.Motion : 0; Vector2 u = new Vector2(Mathf.Cos(b.Point), Mathf.Sin(b.Point)), at = b.Arrow + u * nudge; int f = b.Effort > 0.4f ? (int)Mathf.Repeat(b.Beat, 8) : Mathf.RoundToInt(1 + Mathf.Sin(Sea.T * 1.4f + b.Seed)) & 7; pen.Alpha = a;
                float say = a * (1 - b.There); pen.Shadow(_f[f], b.P.x + 30, b.P.y + 54, w * 0.94f, b.A, 0.5f, 0.5f, 0.42f, 7); pen.Alpha = say; if (say > 0.01f) { pen.Pool(at.x, at.y, size * 0.85f, size * 0.75f, new Color(0.02f, 0.02f, 0.022f), 0.42f); pen.HudShadow(_arrow, at.x + 8, at.y + 13, size, b.Point, 0.5f, 0.5f, 0.62f); } pen.Alpha = a;
                pen.Expose = 0.15f; pen.Pic(_f[f], b.P.x, b.P.y, w, b.A); if (say > 0.01f) { pen.Alpha = say; pen.Expose = 0.26f + b.Pop * 0.5f; pen.Hud(_arrow, at.x, at.y, size, b.Point); } pen.Expose = 0;
                if (b.T.Count > 0 && say > 0.01f)
                {
                    Vector2 l = b.Off ? Label(b, at, size, b.Side) : at + new Vector2(0, -size * 0.5f - 34); pen.Alpha = say * b.SideIn; pen.Text(b.T, Mathf.Clamp(l.x, 20 + b.T.Width * 0.5f, _size.x - 20 - b.T.Width * 0.5f) - b.T.Width * 0.5f, l.y - b.T.Height * 0.5f, _ink);
                }
                pen.Reset();
            }
            pen.Alpha = 1;
        }
    }
}
