using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Hold Tab and everything is told at once: the sea chart comes up on a sheet of paper with the jobs' own flags pinned to it, the salvage taken so far, and what
    /// every control does for the rig being driven. The halyard, the floats and the machines add their names by themselves.
    /// </summary>
    public class HudPeek : SeaThing
    {
        struct Mark { public Vector2 P; public float Rot, Size; public Color C; public bool Hull; }
        sealed class Row { public PlayerAction A; public string Said; public readonly SeaText T = new SeaText(); public bool On; }
        const float Seen = 34; static readonly Color Dark = new Color(0.02f, 0.02f, 0.022f); static readonly Color Foe = new Color(0.10f, 0.16f, 0.52f), Mine = new Color(0.86f, 0.24f, 0.08f), Ally = new Color(0.16f, 0.32f, 0.22f);
        readonly SeaPiece _paper = SeaArt.Get("paper"); readonly HudPiece _hull = HudArt.Get("hull"), _blot = HudArt.Get("blot"), _gear = HudArt.Get("bit2"), _nut = HudArt.Get("bit1"); readonly Mark[] _m = new Mark[90]; int _n; readonly (Vector2 p, SeaPiece f, bool small)[] _flags = new (Vector2, SeaPiece, bool)[16]; int _fn;
        readonly Row[] _rows = { new Row { A = PlayerAction.Move }, new Row { A = PlayerAction.Primary }, new Row { A = PlayerAction.Secondary }, new Row { A = PlayerAction.Ability }, new Row { A = PlayerAction.SwapNext }, new Row { A = PlayerAction.Order }, new Row { A = PlayerAction.DeckGun }, new Row { A = PlayerAction.Pause } };
        readonly SeaText _you = new SeaText(), _salv = new SeaText(), _salvK = new SeaText(); readonly SeaPen.Brush _cream = new SeaPen.Brush(), _amber = new SeaPen.Brush { Colour = SeaPaint.Amber }; float _in, _wait, _rowSize; int _money = -1; Vector2 _size = new Vector2(1920, 1080), _me; Texture2D _map;
        public bool On; public float Up => _in; /// <summary>Right edge of the porthole and its floats.</summary>
        public float Left = 800;
        public HudPeek() { At(0, 0); }
        public void Layout(Vector2 size) { _size = size; foreach (var r in _rows) r.Said = null; _money = -1; Touch(); }
        public void Strike() { _in = 0; On = false; _money = -1; Touch(); }
        protected override void Shown() { foreach (var r in _rows) r.Said = null; _money = -1; if (_you.Count > 0) _you.Set("You", 46); }

        protected override bool Step(float dt)
        {
            float was = _in; _in = Sea.Ease(_in, On ? 1 : 0, On ? 0.16f : 0.2f, dt); if (_in < 0.004f && !On) { _in = 0; _wait = 0; return was > 0; } _wait -= dt; if (_wait <= 0) { _wait = 0.12f; Gather(); } return true;
        }
        void Gather()
        {
            var w = World.I; var sq = SquadController.I; var d = MissionDirector.I; if (w == null || sq == null || d == null) return; _map = w.GetMinimap(); _n = _fn = 0; var all = Unit.All; if (sq.Active != null) _me = sq.Active.Position;
            for (int i = 0; i < all.Count && _n < _m.Length; i++)
            {
                var u = all[i]; if (u == sq.Active || u.Parent != null || !Charted(u, sq)) continue; bool mine = u.Tag == "squad", foe = u.Team == Team.Authority; _m[_n++] = new Mark { P = u.Position, Rot = -u.Heading * Mathf.Deg2Rad, Hull = mine || u.Tag == "convoy", Size = u.Def.IsBoss ? 40 : mine || u.Tag == "convoy" ? 26 : u.Def.Threat >= 4 ? 20 : 14, C = u.Def.IsBoss ? new Color(0.45f, 0.05f, 0.03f) : mine ? Mine : foe ? Foe : Ally };
            }
            foreach (var o in d.Objectives) { if (o.State != ObjectiveState.Active || o.Markers == null) continue; var pts = o.Markers(); if (pts == null) continue; SeaPiece f = null; foreach (var p in pts) { if (_fn >= _flags.Length) break; f ??= SeaArt.Get(HudJobs.Flag(o)); _flags[_fn++] = (p, f, o.Optional); } }
            if (d.Salvage != _money) { _money = d.Salvage; _salv.Set(Ui.Num(_money), 76); _salvK.Set("salvage", 44); } if (_you.Count == 0) _you.Set("You", 46);
            var u0 = sq.Active; if (u0 == null) return; _rowSize = _size.y < 900 ? 40 : 44; Say(0, true, "Drive"); Say(1, u0.Primary != null, u0.Primary?.Def.Name); Say(2, u0.Secondary != null, u0.Secondary?.Def.Name); Say(3, !string.IsNullOrEmpty(u0.Def.Ability), AbilityName(u0.Def.Ability)); Say(4, sq.Rigs.Count > 1, "Swap rig"); Say(5, sq.Rigs.Count > 1, sq.Order == SquadOrder.Follow ? "Orders: follow" : sq.Order == SquadOrder.Hold ? "Orders: hold" : "Orders: free fire"); Say(6, sq.DeckGunCharges > 0, "Deck gun"); Say(7, true, "Pause");
        }
        void Say(int i, bool on, string words) { var r = _rows[i]; r.On = on && !string.IsNullOrEmpty(words); if (!r.On || r.Said == words) return; r.Said = words; r.T.Set(words, _rowSize); }
        public static string AbilityName(string id) => id switch { "dash" => "Dash", "brace" => "Brace", "skip" => "Skip", "dig_in" => "Dig in", "weld" => "Weld", "updraft" => "Updraft", _ => Ui.Pretty(id ?? "") };
        /// <summary>Anything of theirs is only on the chart while one of the rigs is near enough to see it.</summary>
        static bool Charted(Unit u, SquadController sq) { if (u.Team != Team.Authority || u.Def.IsBoss) return true; if (u.Hidden) return false; for (int i = 0; i < sq.Rigs.Count; i++) if ((sq.Rigs[i].Position - u.Position).sqrMagnitude < Seen * Seen) return true; return false; }

        protected override void Paint(SeaPen pen)
        {
            if (_in < 0.01f || _map == null || World.I == null) return; var map = World.I.Map; bool touch = PlayerInput.UsingTouch; float W = _size.x, H = _size.y, k = Sea.Smooth(0, 1, _in); 
            // The chart slides up from under the edge of the screen and settles at a slight angle, like a sheet put down in a hurry.
            float room = Mathf.Min(W * 0.36f, 620), under = HudView.Keep[HudView.Corner].yMax + 20, tallest = touch ? H - under - 190 : H - 400, cw = room, ch = cw * map.H / map.W; if (ch > tallest) { ch = tallest; cw = ch * map.W / map.H; } float cx = touch ? W * 0.5f + Mathf.Min(120, W * 0.06f) : W - 56 - cw * 0.5f, cy = (touch ? under + 26 : 52) + ch * 0.5f, end = touch ? cx + cw * 0.5f + 30 : W; float tilt = 0.022f + (1 - k) * 0.35f; Vector2 c = new Vector2(cx + (1 - k) * 260, cy - (1 - k) * (cy + ch)); float pw = cw + 62, ph = ch + 62;
            pen.Around(c.x, c.y, tilt); pen.Shadow(_paper, 14, 24, pw, 0, 0.5f, 0.5f, 0.7f, 26, ph / (pw * _paper.Aspect)); pen.Expose = 0.10f; pen.Pic(_paper, 0, 0, pw, 0, 0.5f, 0.5f, ph / (pw * _paper.Aspect)); pen.Expose = 0.22f; pen.Image(_map, new Rect(0, 0, 1, 1), 0, 0, cw, ch); pen.Expose = 0; float s = cw / map.W;
            Vector2 P(Vector2 v) => new Vector2((v.x - map.W * 0.5f) * s, (map.H * 0.5f - v.y) * s);
            for (int i = 0; i < _n; i++) { var m = _m[i]; var p = P(m.P); pen.Tint = new Color(1, 0.96f, 0.86f, 0.85f); Put(pen, m, p, m.Size * 1.35f); pen.Tint = m.C; Put(pen, m, p, m.Size); } pen.Tint = Color.white;
            for (int i = 0; i < _fn; i++) { var p = P(_flags[i].p); float h = _flags[i].small ? 24 : 32, fw = h / _flags[i].f.Aspect; pen.Stroke(p.x - 1.5f, p.y - 26, 3, 54, Dark, 0.9f); pen.Shadow(_flags[i].f, p.x + 5, p.y - 44, fw, 0, 0, 0.5f, 0.5f, 4); pen.Expose = 0.12f; pen.Pic(_flags[i].f, p.x, p.y - 50 + h * 0.4f, fw, Mathf.Sin(Sea.T * 2 + i) * 0.05f * Sea.Motion, 0, 0.5f); pen.Expose = 0; }
            { var p = P(_me); float beat = Mathf.Repeat(Sea.T, 1.4f) / 1.4f; if (!Sea.Calm) { pen.Tint = new Color(Mine.r, Mine.g, Mine.b, 1 - beat); pen.Hud(HudArt.Get("ringmark"), p.x, p.y, 34 + beat * 50); } var me = SquadController.I != null ? SquadController.I.Active : null; var m = new Mark { Hull = true, Rot = me != null ? -me.Heading * Mathf.Deg2Rad : 0 }; pen.Tint = new Color(1, 0.97f, 0.88f); Put(pen, m, p, 46); pen.Tint = Mine; Put(pen, m, p, 34); pen.Tint = Color.white; bool left = p.x > cw * 0.5f - 90; pen.Text(_you, left ? p.x - 28 - _you.Width : p.x + 28, p.y - _you.Height * 0.5f, _cream); }
            pen.Home(); pen.Alpha = k;

            float by = cy + ch * 0.5f + 62, sx = end - 70 - _salvK.Width - _salv.Width - 18; pen.HudShadow(_gear, sx - 62 + 5, by + 42 + 9, 74, 0); pen.Expose = 0.35f; pen.Pool(sx - 56, by + 46, 62, 56, Dark, 0.7f); pen.Hud(_gear, sx - 62, by + 42, 74, Sea.T * 0.15f * Sea.Motion); pen.Hud(_nut, sx - 30, by + 66, 44, 0.4f); pen.Expose = 0; pen.Text(_salv, sx, by, _amber); pen.Text(_salvK, end - 64 - _salvK.Width, by + 28, _cream);
            if (touch) { pen.Alpha = 1; return; }
            // Controls in two columns between the porthole and the right edge, the picture first and then what it does.
            int count = 0; foreach (var r in _rows) if (r.On) count++; int per = (count + 1) / 2, at = 0; float gh = 60, line = Mathf.Min(74, (H - by - 130) / Mathf.Max(1, per)), x0 = Mathf.Max(Left + 60, W * 0.46f), colW = (W - 40 - x0) * 0.5f, y0 = H - 24 - line * per + (1 - k) * 60; if (y0 < by + 96) x0 = Mathf.Max(Left + 60, W * 0.40f);
            foreach (var r in _rows)
            {
                if (!r.On) continue; int col = at / per, row = at % per; at++; float x = x0 + col * colW, y = y0 + (row + 0.5f) * line; var g = ControlArt.Get(r.A); if (g == null) continue; float gk = gh / (g.rect.height / g.pixelsPerUnit); if (r.A == PlayerAction.Move && !PlayerInput.UsingStick) gk *= 1.18f; float gw = g.rect.width / g.pixelsPerUnit * gk; if (gw > 112) { gk *= 112 / gw; gw = 112; } pen.Pool(x + 46, y + 6, 66, 44, Dark, 0.6f); pen.Image(g, x + 50, y, gk); pen.Text(r.T, x + 118, y - r.T.Height * 0.5f, _cream);
            }
            pen.Alpha = 1;
        }
        void Put(SeaPen pen, Mark m, Vector2 p, float size) { if (m.Hull) pen.Hud(_hull, p.x, p.y, size, m.Rot); else pen.Hud(_blot, p.x, p.y, size, 0); }
    }
}
