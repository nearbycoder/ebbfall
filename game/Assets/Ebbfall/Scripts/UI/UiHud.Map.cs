using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Top right: plotting table and salvage.</summary>
    public partial class UiHud
    {
        const float MapPx = 262, MapSpan = 118, Seen = 34; VisualElement _mapBox, _mapClip, _mapImg, _blips; float _k, _blipWait, _blipTime; Vector2 _mapOff; Texture2D _mapTex, _atlas; Label _salvage, _gain; float _salvageShown, _gainLife; int _salvageNow, _salvageText = -1, _gainSum;

        void BuildMap()
        {
            _atlas = Ui.Tex("UI/Tex/blips"); var col = Ui.El("hud-map"); _frame.Add(col); Keep(2, col); _mapImg = Ui.El("map-img"); _mapImg.usageHints = UsageHints.DynamicTransform; _blips = Ui.Layer(); _blips.generateVisualContent += DrawBlips; _mapClip = Ui.El("map-clip", _mapImg, _blips); var ladder = Ui.Layer("map-ladder");
            ladder.generateVisualContent += m => { var r = ladder.contentRect; if (r.width > 20) UiChartFrame.Ladder(m.painter2D, new Rect(7, 7, r.width - 14, r.height - 14), 12, 7); }; _mapBox = Ui.El("map-box", _mapClip, ladder, Ui.Text("N", "map-north")); col.Add(_mapBox);
            _salvage = Ui.Text("0", "salv-n"); _gain = Ui.Text("", "salv-gain"); col.Add(Ui.El("salv", Ui.Icon("salvage", "salv-icon"), _salvage, _gain)); GameEvents.SalvageChanged += OnSalvage;
        }
        void ResetMap()
        {
            var w = World.I; var d = MissionDirector.I; _salvageNow = d != null ? d.Salvage : 0; _salvageShown = _salvageNow; _salvageText = -1; _gainLife = 0; _gainSum = 0; _gain.style.opacity = 0; _mapTex = null; if (w == null) return; BindMap(w);
        }
        void BindMap(World w)
        {
            _mapTex = w.GetMinimap(); if (_mapTex != null) _mapImg.style.backgroundImage = new StyleBackground(_mapTex); _k = MapPx / Mathf.Min(MapSpan, Mathf.Max(w.Map.W, w.Map.H)); _mapImg.style.width = w.Map.W * _k; _mapImg.style.height = w.Map.H * _k;
        }
        void OnSalvage(int total, int delta) { _salvageNow = total; if (delta <= 0) return; _gainSum = _gainLife > 0 ? _gainSum + delta : delta; _gainLife = 1.6f; _gain.text = "+" + Ui.Num(_gainSum); }

        static float Window(float c, float size, float k) { float px = size * k; return px <= MapPx ? (MapPx - px) * 0.5f : Mathf.Clamp(MapPx * 0.5f - c * k, MapPx - px, 0); }
        void TickMap(SquadController sq, float dt)
        {
            var w = World.I; if (!ReferenceEquals(_mapTex, w.GetMinimap())) BindMap(w); Vector2 c = CameraRig.I.transform.position; var off = new Vector2(Window(c.x, w.Map.W, _k), Window(w.Map.H - c.y, w.Map.H, _k));
            if ((off - _mapOff).sqrMagnitude > 0.04f) { _mapOff = off; Ui.Move(_mapImg, off.x, off.y); } _blipTime += dt; _blipWait -= dt; if (_blipWait <= 0) { _blipWait = 0.07f; _blips.MarkDirtyRepaint(); }
            if (_salvageShown != _salvageNow) _salvageShown = Mathf.MoveTowards(_salvageShown, _salvageNow, Mathf.Max(30, Mathf.Abs(_salvageNow - _salvageShown) * 4) * dt); int s = Mathf.RoundToInt(_salvageShown); if (s != _salvageText) { _salvageText = s; _salvage.text = Ui.Num(s); }
            if (_gainLife > 0) { _gainLife -= dt; _gain.style.opacity = Mathf.Clamp01(_gainLife * 2.5f); }
        }
        Vector2 Plot(Vector2 p) => new Vector2(p.x * _k + _mapOff.x, (World.I.Map.H - p.y) * _k + _mapOff.y);

        // Shapes in the atlas: 0 arrowhead, 1 square, 2 diamond, 3 ring, 4 cross, 5 dot, 6 triangle, 7 chevron.
        void DrawBlips(MeshGenerationContext m)
        {
            var w = World.I; var sq = SquadController.I; if (w == null || sq == null || _atlas == null || !(_blips.contentRect.width > 10)) return; var all = Unit.All; int n = 0;
            for (int i = 0; i < all.Count && n < 120; i++) if (OnTable(all[i], sq)) n++; int marks = Mathf.Min(_markCount, MaxMarks); int quads = n * 2 + marks * 2 + 4; if (quads == 0) return;
            var md = m.Allocate(quads * 4, quads * 6, _atlas); ushort v = 0; float pulse = 1 + 0.22f * Mathf.Sin(_blipTime * 5);
            var view = CameraRig.I.View; Vector2 a = Plot(view.min), b = Plot(view.max); Color32 edge = new Color32(241, 233, 218, 150); Bar(md, ref v, a.x, b.y, b.x, b.y + 1.5f, edge); Bar(md, ref v, a.x, a.y - 1.5f, b.x, a.y, edge); Bar(md, ref v, a.x, b.y, a.x + 1.5f, a.y, edge); Bar(md, ref v, b.x - 1.5f, b.y, b.x, a.y, edge);
            for (int i = 0; i < marks; i++) { var p = Clamp(Plot(_marks[i].World)); Quad(md, ref v, p, 13 * pulse, 0, 2, Palette.Ink); Quad(md, ref v, p, 9 * pulse, 0, 2, _marks[i].Optional ? Palette.Foam : Palette.Brass); }
            for (int i = 0, k = 0; i < all.Count && k < 120; i++)
            {
                var u = all[i]; if (!OnTable(u, sq)) continue; k++; var p = Plot(u.Position); bool me = u == sq.Active, mine = u.Tag == "squad"; float size = me ? 12 : mine ? 9 : u.Def.IsBoss ? 12 : u.Def.Threat >= 4 ? 7.5f : 5.5f; int shape = mine ? 0 : u.Team == Team.Authority ? (u.IsAir ? 6 : 1) : 5; Color32 c = me ? Palette.Salt : mine ? Palette.Rust : u.Team == Team.Authority ? Palette.Hex(0x6F88FF) : Palette.Foam; float rot = mine ? u.Heading : 0;
                Quad(md, ref v, p, size + 4, rot, shape, Palette.Ink); Quad(md, ref v, p, size, rot, shape, c);
            }
            // Fill anything left over with empty quads; the counts above are upper bounds.
            while (v < quads * 4) Bar(md, ref v, 0, 0, 0, 0, default);
        }
        static bool OnTable(Unit u, SquadController sq)
        {
            if (u.Team != Team.Authority || u.Def.IsBoss) return true; if (u.Hidden) return false; for (int i = 0; i < sq.Rigs.Count; i++) if ((sq.Rigs[i].Position - u.Position).sqrMagnitude < Seen * Seen) return true; return false;
        }
        static Vector2 Clamp(Vector2 p) => new Vector2(Mathf.Clamp(p.x, 12, MapPx - 12), Mathf.Clamp(p.y, 12, MapPx - 12));
        static void Quad(MeshWriteData md, ref ushort v, Vector2 c, float r, float headingDeg, int shape, Color32 col)
        {
            float a = -headingDeg * Mathf.Deg2Rad, cs = Mathf.Cos(a) * r, sn = Mathf.Sin(a) * r, u0 = (shape % 4) * 0.25f, v1 = 1 - (shape / 4) * 0.5f, u1 = u0 + 0.25f, v0 = v1 - 0.5f; Vector2 x = new Vector2(cs, sn), y = new Vector2(-sn, cs); Put(md, ref v, c - x - y, c + x - y, c + x + y, c - x + y, u0, v0, u1, v1, col);
        }
        static void Bar(MeshWriteData md, ref ushort v, float x0, float y0, float x1, float y1, Color32 col) => Put(md, ref v, new Vector2(x0, y0), new Vector2(x1, y0), new Vector2(x1, y1), new Vector2(x0, y1), 0.36f, 0.74f, 0.38f, 0.76f, col);
        static void Put(MeshWriteData md, ref ushort v, Vector2 a, Vector2 b, Vector2 c, Vector2 d, float u0, float v0, float u1, float v1, Color32 col)
        {
            var r = md.uvRegion; float U(float x) => r.x + x * r.width; float V(float y) => r.y + y * r.height;
            md.SetNextVertex(new Vertex { position = new Vector3(a.x, a.y, Vertex.nearZ), tint = col, uv = new Vector2(U(u0), V(v1)) }); md.SetNextVertex(new Vertex { position = new Vector3(b.x, b.y, Vertex.nearZ), tint = col, uv = new Vector2(U(u1), V(v1)) });
            md.SetNextVertex(new Vertex { position = new Vector3(c.x, c.y, Vertex.nearZ), tint = col, uv = new Vector2(U(u1), V(v0)) }); md.SetNextVertex(new Vertex { position = new Vector3(d.x, d.y, Vertex.nearZ), tint = col, uv = new Vector2(U(u0), V(v0)) });
            md.SetNextIndex(v); md.SetNextIndex((ushort)(v + 1)); md.SetNextIndex((ushort)(v + 2)); md.SetNextIndex(v); md.SetNextIndex((ushort)(v + 2)); md.SetNextIndex((ushort)(v + 3)); v += 4;
        }
    }
}
