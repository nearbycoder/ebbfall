using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Things pinned to the battlefield: crosshair, objective markers, squad numbers, hit feedback, hull warnings.</summary>
    public partial class UiHud
    {
        const int MaxMarks = 16;
        struct Mark { public Vector2 World, Target; public bool Optional, Live, Many, Far; }
        class Pin { public VisualElement El, Body, Arrow; public UiIcon Icon; public Label Dist; public bool Shown, Edge, Flip; public Vector2 At; public int Metres = -1; public bool Optional, Many; }
        class Hurt { public VisualElement El; public float Life, Angle; }
        class Number { public Label El; public float Life; public Vector2 At; public Unit Who; public float Sum; }
        class Tag { public VisualElement El; public bool Shown; }

        readonly Mark[] _marks = new Mark[MaxMarks]; int _markCount; float _markWait, _insetTop = 84, _insetBottom = 100; readonly Pin[] _pins = new Pin[MaxMarks]; readonly Hurt[] _hurts = new Hurt[6]; readonly Number[] _nums = new Number[24]; readonly Tag[] _tags = new Tag[4];
        UiCrosshair _cross; UiHitMark _hit; VisualElement _vig, _target; Label _targetName; Unit _targetUnit; float _hitLife, _targetAlpha, _vigShown = -1, _vigTime; bool _hitKill;

        void BuildWorld()
        {
            _vig = Ui.Picture(Ui.Tex("UI/Tex/vignette"), "vignette"); _world.Add(_vig);
            for (int i = 0; i < _hurts.Length; i++) { var e = new UiHurtArc(); e.style.opacity = 0; _world.Add(e); _hurts[i] = new Hurt { El = e }; }
            for (int i = 0; i < _tags.Length; i++) { var e = Ui.El("squad-tag", Ui.Text(Ui.Num(i + 1), "squad-tag-n")); e.usageHints = UsageHints.DynamicTransform; Ui.Show(e, false); _world.Add(e); _tags[i] = new Tag { El = e }; }
            for (int i = 0; i < _pins.Length; i++)
            {
                var p = new Pin { Icon = Ui.Icon("objective", "pin-icon"), Dist = Ui.Text("", "pin-dist") }; p.Arrow = new UiPinArrow(); p.Body = Ui.El("pin-body", p.Icon); p.El = Ui.El("pin", p.Arrow, p.Body, p.Dist); p.El.usageHints = UsageHints.DynamicTransform; p.Arrow.usageHints = UsageHints.DynamicTransform; Ui.Show(p.El, false); _world.Add(p.El); _pins[i] = p;
            }
            for (int i = 0; i < _nums.Length; i++) { var l = Ui.Text("", "dmg"); l.usageHints = UsageHints.DynamicTransform; l.style.opacity = 0; _world.Add(l); _nums[i] = new Number { El = l }; }
            _targetName = Ui.Text("", "target-name"); _target = Ui.El("target", _targetName); _target.usageHints = UsageHints.DynamicTransform; _target.style.opacity = 0; _world.Add(_target);
            _cross = new UiCrosshair(); _world.Add(_cross); _hit = new UiHitMark(); _hit.style.opacity = 0; _world.Add(_hit);
            GameEvents.UnitDamaged += OnDamaged; GameEvents.UnitDestroyed += OnDestroyed;
        }
        void ResizeWorld() { }
        void ResetWorld()
        {
            _markCount = 0; _markWait = 0; foreach (var p in _pins) { p.Shown = false; Ui.Show(p.El, false); } foreach (var h in _hurts) { h.Life = 0; h.El.style.opacity = 0; } foreach (var n in _nums) { n.Life = 0; n.Who = null; n.El.style.opacity = 0; }
            foreach (var t in _tags) { t.Shown = false; Ui.Show(t.El, false); } _targetUnit = null; _targetAlpha = 0; _target.style.opacity = 0; _hitLife = 0; _hit.style.opacity = 0; _vigShown = -1;
        }

        void OnDamaged(Unit u, DamageInfo d)
        {
            if (!Visible) return; var me = SquadController.I != null ? SquadController.I.Active : null; if (me == null) return;
            if (u == me) { var from = d.Direction.sqrMagnitude > 0.01f ? -d.Direction : d.Source != null ? d.Source.Position - u.Position : Vector2.zero; if (from != Vector2.zero) ShowHurt(Proj.Heading(from), Mathf.Clamp01(d.Amount / 30f)); }
            else if (d.Source == me && Unit.Hostile(u.Team, me.Team)) { _hitLife = 1; if (_hitKill) _hit.Kill = _hitKill = false; }
            if (Settings.DamageNumbers && d.Amount >= 0.5f && (u == me || d.Source != null && d.Source.Team == Team.Halyard)) ShowNumber(u, d.Amount, u == me);
        }
        void OnDestroyed(Unit u, DamageInfo d)
        {
            if (!Visible || SquadController.I == null) return; if (d.Source != null && d.Source == SquadController.I.Active && u.Team == Team.Authority) { _hitLife = 1.6f; _hit.Kill = _hitKill = true; }
            if (_targetUnit == u) _targetUnit = null; foreach (var n in _nums) if (n.Who == u) n.Who = null;
        }
        void ShowHurt(float heading, float power)
        {
            Hurt pick = _hurts[0]; foreach (var h in _hurts) { if (h.Life > 0 && Mathf.Abs(Mathf.DeltaAngle(h.Angle, heading)) < 18) { pick = h; break; } if (h.Life < pick.Life) pick = h; }
            pick.Life = Mathf.Max(pick.Life, 0.75f + 0.5f * power); pick.Angle = heading; pick.El.style.rotate = new Rotate(90 - heading);
        }
        void ShowNumber(Unit u, float amount, bool mine)
        {
            Number pick = _nums[0]; foreach (var n in _nums) { if (n.Who == u && n.Life > 0.72f) { pick = n; break; } if (n.Life < pick.Life) pick = n; }
            bool same = pick.Who == u && pick.Life > 0.72f; pick.Sum = same ? pick.Sum + amount : amount; if (!same) { pick.Who = u; pick.At = u.Position + new Vector2(Random.Range(-0.5f, 0.5f), u.Def.Radius + 0.6f + u.Height * Proj.HeightToY); pick.El.EnableInClassList("mine", mine); } pick.Life = 1; pick.El.text = Ui.Num(Mathf.RoundToInt(pick.Sum));
        }

        Vector2 Screen(Camera cam, Vector2 w, float height = 0) { var v = cam.WorldToViewportPoint(new Vector3(w.x, w.y + height * Proj.HeightToY, 0)); return new Vector2(v.x * _size.x, (1 - v.y) * _size.y); }

        void TickWorld(SquadController sq, Camera cam, float dt, bool cut)
        {
            var me = sq.Active; Vector2 rig = me != null ? Screen(cam, me.Position, me.Height) : _size * 0.5f;
            TickMarks(me, cam, dt, cut); TickTags(sq, cam, cut);

            // Crosshair follows the raw pointer when there is one, so it never trails the camera by a frame.
            bool aim = me != null && !cut; Vector2 at = Screen(cam, sq.AimPoint); if (aim && !UiRoot.UsingPad && sq.ControlOverride == null && Mouse.current != null && UnityEngine.Screen.width > 0) { var mp = Mouse.current.position.ReadValue(); at = new Vector2(mp.x / UnityEngine.Screen.width * _size.x, (1 - mp.y / UnityEngine.Screen.height) * _size.y); }
            _cross.Show(aim); if (aim) { Ui.Move(_cross, at.x, at.y); Ui.Move(_hit, at.x, at.y); float d = Vector2.Distance(me.Position, sq.AimPoint), min = me.Primary != null ? me.Primary.Def.MinRange : 0; _cross.Set(me.PrimaryReady01, me.SecondaryReady01, d > me.PrimaryRange + 0.5f ? 1 : d < min ? 2 : 0); }
            if (_hitLife > 0) { _hitLife = Mathf.Max(0, _hitLife - dt * 5.5f); _hit.style.opacity = Mathf.Clamp01(_hitLife * 1.4f); float k = (_hitKill ? 1.25f : 0.9f) + 0.35f * Mathf.Clamp01(_hitLife); Ui.Scale(_hit, k, k); }
            TickTarget(sq, at, dt, aim);

            foreach (var h in _hurts) { if (h.Life <= 0) continue; h.Life = Mathf.Max(0, h.Life - dt * 1.15f); h.El.style.opacity = Mathf.Clamp01(h.Life * 1.6f); Ui.Move(h.El, rig.x, rig.y); }
            foreach (var n in _nums) { if (n.Life <= 0) continue; n.Life = Mathf.Max(0, n.Life - dt * 1.3f); var p = Screen(cam, n.At); Ui.Move(n.El, p.x, p.y - (1 - n.Life) * 46); n.El.style.opacity = Mathf.Clamp01(n.Life * 2.4f); }

            float low = me == null || cut ? 0 : Mathf.Clamp01((0.34f - me.Hp01) / 0.26f), drown = me != null && !cut ? me.Drown01 : 0; low = Mathf.Max(low, drown); _vigTime += dt * (2.2f + 2.4f * low); float v = low <= 0 ? 0 : low * (Settings.ReduceFlashes ? 0.7f : 0.68f + 0.24f * Mathf.Sin(_vigTime * 2));
            if (Mathf.Abs(v - _vigShown) > 0.006f) { if ((v > 0) != (_vigShown > 0) || _vigShown < 0) Ui.Show(_vig, v > 0); _vigShown = v; _vig.style.opacity = v; }
        }

        void TickMarks(Unit me, Camera cam, float dt, bool cut)
        {
            _markWait -= dt; if (_markWait <= 0) { _markWait = 0.16f; Gather(me); } float k = 1 - Mathf.Exp(-14 * dt); 
            // Arrows run round an ellipse that gives way to the notices above and the radio below, then step off any panel they land on.
            _insetTop = Mathf.MoveTowards(_insetTop, Mathf.Max(84, _keep[0].yMax), dt * 400); _insetBottom = Mathf.MoveTowards(_insetBottom, _radioOn ? 236 : 100, dt * 400); Vector2 half = new Vector2(_size.x * 0.5f - 64, (_size.y - _insetTop - _insetBottom) * 0.5f), mid = new Vector2(_size.x * 0.5f, _insetTop + half.y);
            for (int i = 0; i < MaxMarks; i++)
            {
                var p = _pins[i]; bool on = i < _markCount && !cut; if (on != p.Shown) { p.Shown = on; Ui.Show(p.El, on); } if (!on) continue;
                _marks[i].World = (_marks[i].Target - _marks[i].World).sqrMagnitude > 25 ? _marks[i].Target : Vector2.Lerp(_marks[i].World, _marks[i].Target, k); var w = _marks[i].World; Vector2 s = Screen(cam, w, _marks[i].Many ? 3.1f : 2.4f), r = s - mid;
                float e = Mathf.Max(Mathf.Abs(r.x) / half.x, Mathf.Abs(r.y) / half.y); bool edge = e > 1 || Covered(s) >= 0; Vector2 aimAt = s; if (edge && _marks[i].Far) { Ui.Show(p.El, p.Shown = false); continue; } if (edge) { float q = Mathf.Sqrt(r.x * r.x / (half.x * half.x) + r.y * r.y / (half.y * half.y)); s = mid + r / q; int c = Covered(s); if (c >= 0) s.y = _keep[c].center.y > mid.y ? _keep[c].yMin : _keep[c].yMax; r = aimAt - s; }
                if (edge && _marks[i].Many)
                {
                    bool crowded = false; for (int j = 0; j < i && !crowded; j++) crowded = _pins[j].Shown && _pins[j].Edge && (_pins[j].At - s).sqrMagnitude < 46 * 46; if (crowded) { Ui.Show(p.El, p.Shown = false); continue; }
                }
                p.At = s; Ui.Move(p.El, s.x, s.y); bool flip = edge && r.y > Mathf.Abs(r.x) * 0.3f; if (flip != p.Flip) { p.Flip = flip; p.El.EnableInClassList("flip", flip); }
                if (edge != p.Edge) { p.Edge = edge; p.El.EnableInClassList("edge", edge); } if (edge) p.Arrow.style.rotate = new Rotate(Mathf.Atan2(r.y, r.x) * Mathf.Rad2Deg);
                if (p.Many != _marks[i].Many) { p.Many = _marks[i].Many; p.El.EnableInClassList("many", p.Many); } if (p.Optional != _marks[i].Optional) { p.Optional = _marks[i].Optional; p.El.EnableInClassList("optional", p.Optional); p.Icon.Set(p.Optional ? "optional" : "objective"); }
                int m = me != null ? Mathf.Min(999, Mathf.RoundToInt(Vector2.Distance(me.Position, w))) : 0; if (m != p.Metres) { p.Metres = m; p.Dist.text = Ui.Metres(m); }
            }
        }
        /// <summary>Screen areas taken by panels, padded by half a marker: notices, goals, map, rig, orders. Kept up to date by layout, not per frame.</summary>
        readonly Rect[] _keep = new Rect[5];
        void Keep(int slot, VisualElement panel) => panel.RegisterCallback<GeometryChangedEvent>(_ => { var b = panel.worldBound; _keep[slot] = b.height < 4 ? default : new Rect(b.x - 34, b.y - 52, b.width + 68, b.height + 104); });
        int Covered(Vector2 s) { for (int i = 1; i < _keep.Length; i++) { var k = _keep[i]; if (s.x > k.x && s.x < k.xMax && s.y > k.y && s.y < k.yMax) return i; } return -1; }

        /// <summary>Objective marker callbacks build lists, so they are sampled a few times a second and smoothed in between.</summary>
        void Gather(Unit me)
        {
            int n = 0; var d = MissionDirector.I; if (d == null) return;
            for (int i = 0; i < d.Objectives.Count && n < MaxMarks; i++)
            {
                var o = d.Objectives[i]; if (o.State != ObjectiveState.Active || o.Markers == null) continue; var pts = o.Markers(); if (pts == null) continue; int mine = 0, first = n;
                foreach (var p in pts) { if (n >= MaxMarks || mine >= 8) break; mine++; _marks[n].Target = p; if (!_marks[n].Live || n >= _markCount) _marks[n].World = p; _marks[n].Live = true; _marks[n].Optional = o.Optional; n++; }
                Crowd(first, n, me);
            }
            for (int i = n; i < MaxMarks; i++) _marks[i].Live = false; _markCount = n;
        }
        /// <summary>A job with many targets gets small marks, and only its three nearest earn an arrow at the edge.</summary>
        void Crowd(int from, int to, Unit me)
        {
            bool many = to - from > 2; float a = 1e9f, b = 1e9f, c = 1e9f; Vector2 at = me != null ? me.Position : Vector2.zero;
            for (int i = from; i < to; i++) { float d = (_marks[i].Target - at).sqrMagnitude; if (d < a) { c = b; b = a; a = d; } else if (d < b) { c = b; b = d; } else if (d < c) c = d; }
            for (int i = from; i < to; i++) { _marks[i].Many = many; _marks[i].Far = many && (_marks[i].Target - at).sqrMagnitude > c; }
        }
        void TickTags(SquadController sq, Camera cam, bool cut)
        {
            for (int i = 0; i < 4; i++)
            {
                var s = _slots[i]; var t = _tags[i]; bool on = !cut && s.Used && !s.Lost && s.Unit != null && s.Unit != sq.Active; if (on != t.Shown) { t.Shown = on; Ui.Show(t.El, on); } if (!on) continue; var u = s.Unit; var p = Screen(cam, u.Position + new Vector2(0, u.Def.Radius * 1.05f + 0.95f), u.Height); Ui.Move(t.El, p.x, p.y);
            }
        }
        /// <summary>Name of the machine under the crosshair. Its hull bar is already drawn on the battlefield.</summary>
        void TickTarget(SquadController sq, Vector2 at, float dt, bool aim)
        {
            var best = aim ? sq.AimTarget : null; if (best != null && best != _targetUnit) { _targetUnit = best; _targetName.text = best.Def.Name; }
            float a = Mathf.MoveTowards(_targetAlpha, best != null && !best.Def.IsBoss ? 1 : 0, dt * 7); if (a != _targetAlpha) { _targetAlpha = a; _target.style.opacity = a; } if (a > 0) Ui.Move(_target, at.x, at.y + 46);
        }
    }

    /// <summary>Aiming mark: four ticks, a ring that refills as the gun reloads, and a broken ring when the point is out of reach.</summary>
    public class UiCrosshair : VisualElement
    {
        int _a = -1, _b = -1, _range = -1; bool _on = true; readonly Label _note;
        public UiCrosshair() { Ui.With(this, "cross"); pickingMode = PickingMode.Ignore; usageHints = UsageHints.DynamicTransform; _note = Ui.Text("", "cross-note"); Add(_note); generateVisualContent += Draw; }
        public void Show(bool on) { if (on == _on) return; _on = on; Ui.Show(this, on); }
        /// <param name="range">0 in reach, 1 too far, 2 too close.</param>
        public void Set(float main, float second, int range)
        {
            int a = main >= 1 ? 40 : (int)(main * 39), b = second >= 1 ? 24 : (int)(second * 23); if (a == _a && b == _b && range == _range) return; if (range != _range) _note.text = range == 1 ? "Too far" : range == 2 ? "Too close" : ""; _a = a; _b = b; _range = range; MarkDirtyRepaint();
        }
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; var c = contentRect.center; bool far = _range != 0; Pass(p, c, far, new Color(0.03f, 0.06f, 0.09f, 0.75f), 3.2f); Pass(p, c, far, far ? Palette.Brass : Palette.Salt, 0);
        }
        void Pass(Painter2D p, Vector2 c, bool far, Color col, float fat)
        {
            p.strokeColor = col; p.lineWidth = 3 + fat; p.BeginPath(); for (int i = 0; i < 4; i++) { var d = i == 0 ? Vector2.right : i == 1 ? Vector2.up : i == 2 ? Vector2.left : Vector2.down; p.MoveTo(c + d * (far ? 15 : 11)); p.LineTo(c + d * 21); } p.Stroke(); p.fillColor = col; p.BeginPath(); p.Arc(c, 2.4f + fat * 0.5f, 0, 360); p.ClosePath(); if (!far) p.Fill();
            if (_a < 40) { p.strokeColor = fat > 0 ? col : Palette.Rust; p.lineWidth = 4.5f + fat; p.BeginPath(); p.Arc(c, 28, -90, -90 + 360f * _a / 40); p.Stroke(); } if (_b < 24) { p.strokeColor = fat > 0 ? col : Palette.Brass; p.lineWidth = 3 + fat; p.BeginPath(); p.Arc(c, 35, 45, 45 + 90f * _b / 24); p.Stroke(); }
        }
    }
    public class UiHitMark : VisualElement
    {
        public UiHitMark() { Ui.With(this, "hitmark"); pickingMode = PickingMode.Ignore; usageHints = UsageHints.DynamicTransform; generateVisualContent += m => { var p = m.painter2D; var c = contentRect.center; for (int pass = 0; pass < 2; pass++) { p.strokeColor = pass == 0 ? new Color(0.03f, 0.06f, 0.09f, 0.7f) : _kill ? Palette.Hex(0xF0562A) : Palette.Salt; p.lineWidth = pass == 0 ? 7 : 3.6f; p.BeginPath(); for (int i = 0; i < 4; i++) { var d = new Vector2(i % 2 == 0 ? 1 : -1, i < 2 ? 1 : -1) * 0.7071f; p.MoveTo(c + d * 15); p.LineTo(c + d * 27); } p.Stroke(); } }; }
        bool _kill; public bool Kill { set { if (value == _kill) return; _kill = value; MarkDirtyRepaint(); } }
    }
    /// <summary>Crescent around the rig pointing at whoever just hit it.</summary>
    public class UiHurtArc : VisualElement
    {
        public UiHurtArc() { Ui.With(this, "hurt"); pickingMode = PickingMode.Ignore; usageHints = UsageHints.DynamicTransform; generateVisualContent += Draw; }
        void Draw(MeshGenerationContext m)
        {
            var p = m.painter2D; var c = contentRect.center; Crescent(p, c, 206, 25, new Color(0.03f, 0.06f, 0.09f, 0.55f), 27); Crescent(p, c, 208, 23, Palette.Rust, 19); p.fillColor = Palette.Rust; p.BeginPath(); p.MoveTo(c + new Vector2(0, -250)); p.LineTo(c + new Vector2(15, -232)); p.LineTo(c + new Vector2(-15, -232)); p.ClosePath(); p.Fill();
        }
        static void Crescent(Painter2D p, Vector2 c, float r, float half, Color col, float thick)
        {
            const int n = 18; p.fillColor = col; p.BeginPath(); for (int i = 0; i <= n; i++) { float a = (-90 - half + 2 * half * i / n) * Mathf.Deg2Rad; var v = c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r; if (i == 0) p.MoveTo(v); else p.LineTo(v); }
            for (int i = n; i >= 0; i--) { float t = (float)i / n, a = (-90 - half + 2 * half * t) * Mathf.Deg2Rad; p.LineTo(c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * (r + thick * Mathf.Sin(t * Mathf.PI))); } p.ClosePath(); p.Fill();
        }
    }
    /// <summary>Wedge that swings round an off-screen marker.</summary>
    public class UiPinArrow : VisualElement
    {
        public UiPinArrow() { Ui.With(this, "pin-arrow"); pickingMode = PickingMode.Ignore; generateVisualContent += m => { var p = m.painter2D; var c = contentRect.center; for (int i = 0; i < 2; i++) { p.fillColor = i == 0 ? Palette.Ink : Palette.Brass; float o = i == 0 ? 4 : 0; p.BeginPath(); p.MoveTo(c + new Vector2(49 + o * 1.4f, 0)); p.LineTo(c + new Vector2(30 - o * 0.4f, -15 - o)); p.LineTo(c + new Vector2(30 - o * 0.4f, 15 + o)); p.ClosePath(); p.Fill(); } }; }
    }
}
