using Unity.Collections;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>
    /// Draws pieces, words, rope, cloth and water into one mesh. There is a single shared pen with buffers that only ever grow, so painting costs no
    /// garbage. Coordinates are interface units inside the element, y down, angles in radians, clockwise.
    ///
    /// Vertex layout, read by SeaInk.shader: uv1 = (mode, parameter, x, y), uv2 = four parameters of the mode.
    ///   0 atlas / 1 texture: (mip bias, cut x, cut y), (shade -1..1, exposure, heat, 1 cut / 2 seen through the tide)      2 shadow: (mip, cut x, cut y), (x, y in the picture -1..1, -, cut on)
    ///   3 letter / 4 huge letter: (uv per unit, x, y in the word), (wear, lit, waterline, size)   5 stain behind letters: same
    ///   6 falloff: (power, x, y), (light, ring from, cut x, cut y)   7 water: (radius, x, y), (height, tilt, bow, phase)   8 face behind glass: (-, x, y), (lamp, fog)   9 plain
    /// </summary>
    public sealed class SeaPen
    {
        static readonly SeaPen One = new SeaPen();
        NativeArray<Vertex> _v = new NativeArray<Vertex>(4096, Allocator.Persistent); NativeArray<Vector4> _a = new NativeArray<Vector4>(4096, Allocator.Persistent), _b = new NativeArray<Vector4>(4096, Allocator.Persistent); NativeArray<ushort> _i = new NativeArray<ushort>(8192, Allocator.Persistent);
        int _nv, _ni; struct Part { public int V, I; public Texture T; } readonly Part[] _parts = new Part[24]; int _np;
        float _ox, _oy, _cos = 1, _sin, _k = 1, _rot;

        /// <summary>Opacity of everything drawn next.</summary>
        public float Alpha = 1;
        /// <summary>Colour the picture is multiplied by.</summary>
        public Color Tint = Color.white;
        /// <summary>-1 black .. 0 as photographed .. 1 bleached.</summary>
        public float Shade;
        /// <summary>Extra exposure, 0 = none.</summary>
        public float Expose;
        /// <summary>Lamp light added to the picture.</summary>
        public float Heat;
        /// <summary>Sharper (negative) or softer (positive) sampling.</summary>
        public float Bias;
        /// <summary>The part below the screen's waterline is seen through the water: buoys, ropes that go down, anything standing in the tide.</summary>
        public bool Wet;
        float _cx, _cy, _cr;

        internal static SeaPen Begin() { var p = One; p._nv = p._ni = 0; p._np = 1; p._parts[0] = default; p.Reset(); p.Uncut(); p.Home(); return p; }
        /// <summary>Back to full opacity, natural colour, no effects.</summary>
        public void Reset() { Alpha = 1; Tint = Color.white; Shade = Expose = Heat = Bias = 0; Wet = false; }

        // ---- placing ----
        /// <summary>Draw everything that follows around a point, turned and scaled. Not cumulative; Home() undoes it.</summary>
        public void Around(float x, float y, float rad = 0, float scale = 1) { _ox = x; _oy = y; _rot = rad; _k = scale; _cos = Mathf.Cos(rad) * scale; _sin = Mathf.Sin(rad) * scale; }
        public void Home() { _ox = _oy = _rot = _sin = 0; _k = _cos = 1; }
        /// <summary>Show only what falls inside a circle, with a soft one-pixel edge: things behind round glass.</summary>
        public void Cut(float x, float y, float r) { _cx = x; _cy = y; _cr = r; }
        public void Uncut() => _cr = 0;
        Vector3 P(float x, float y) => new Vector3(_ox + x * _cos - y * _sin, _oy + x * _sin + y * _cos, Vertex.nearZ);

        // ---- buffers ----
        void Room(int v, int i)
        {
            if (_nv + v > _v.Length) { int n = Mathf.Max(_v.Length * 2, _nv + v); _v = Grow(_v, n, _nv); _a = Grow(_a, n, _nv); _b = Grow(_b, n, _nv); }
            if (_ni + i > _i.Length) _i = Grow(_i, Mathf.Max(_i.Length * 2, _ni + i), _ni);
        }
        static NativeArray<T> Grow<T>(NativeArray<T> a, int n, int used) where T : struct { var b = new NativeArray<T>(n, Allocator.Persistent, NativeArrayOptions.UninitializedMemory); NativeArray<T>.Copy(a, b, used); a.Dispose(); return b; }
        int Base => _nv - _parts[_np - 1].V;
        Color32 Ink() { var c = Tint; c.a *= Alpha; return c; }
        void V(Vector3 p, float u, float v, Color32 c, Vector4 a, Vector4 b) { _v[_nv] = new Vertex { position = p, tint = c, uv = new Vector2(u, v) }; _a[_nv] = a; _b[_nv] = b; _nv++; }
        void Two(int b) { _i[_ni++] = (ushort)b; _i[_ni++] = (ushort)(b + 1); _i[_ni++] = (ushort)(b + 2); _i[_ni++] = (ushort)b; _i[_ni++] = (ushort)(b + 2); _i[_ni++] = (ushort)(b + 3); }
        /// <summary>Things drawn next sample this texture. Each change is one more draw, so group them.</summary>
        void Use(Texture t) { var p = _parts[_np - 1]; if (p.T == t) return; if (p.T == null || _nv == p.V) { _parts[_np - 1].T = t; return; } if (_np == _parts.Length) return; _parts[_np++] = new Part { V = _nv, I = _ni, T = t }; }

        internal void Submit(MeshGenerationContext c)
        {
            SeaPerf.Verts += _nv; SeaPerf.Draws += _np;
            for (int k = 0; k < _np; k++)
            {
                int v0 = _parts[k].V, i0 = _parts[k].I, v1 = k + 1 < _np ? _parts[k + 1].V : _nv, i1 = k + 1 < _np ? _parts[k + 1].I : _ni, nv = v1 - v0, ni = i1 - i0; if (nv == 0) continue;
                c.AllocateTempMesh(ExtraVertexChannels.TexCoord1 | ExtraVertexChannels.TexCoord2, nv, ni, out UIMesh m);
                m.vertices.CopyFrom(_v.Slice(v0, nv)); m.uv1.CopyFrom(_a.Slice(v0, nv)); m.uv2.CopyFrom(_b.Slice(v0, nv)); m.indices.CopyFrom(_i.Slice(i0, ni)); c.DrawMesh(ref m, _parts[k].T, TextureOptions.SkipDynamicAtlas); _parts[k].T = null;
            }
        }

        // ---- pictures ----
        /// <summary>A piece, w units wide, with its pivot (0..1 from the top left) at x, y. Negative w mirrors it.</summary>
        public void Pic(SeaPiece p, float x, float y, float w, float rad = 0, float px = 0.5f, float py = 0.5f, float tall = 1) => Quad(0, p.U0, p.V0, p.U1, p.V1, x, y, w, Mathf.Abs(w) * p.Aspect * tall, rad, px, py, Bias);
        /// <summary>The same piece as a soft shadow. blur is the width of the softness in units.</summary>
        public void Shadow(SeaPiece p, float x, float y, float w, float rad = 0, float px = 0.5f, float py = 0.5f, float dark = 0.6f, float blur = 10, float tall = 1)
        {
            float mip = Mathf.Clamp(Mathf.Log(Mathf.Max(1, blur * p.W / Mathf.Abs(w) * 0.5f), 2), 0, 4.2f); var t = Tint; Tint = new Color(0.02f, 0.02f, 0.022f, dark); Quad(2, p.U0, p.V0, p.U1, p.V1, x, y, w, Mathf.Abs(w) * p.Aspect * tall, rad, px, py, mip); Tint = t;
        }
        /// <summary>Part of an ordinary texture: portraits, story art. uv in texture space, y up.</summary>
        public void Image(Texture t, Rect uv, float x, float y, float w, float h, float rad = 0, float px = 0.5f, float py = 0.5f) { if (t == null) return; Use(t); Quad(1, uv.xMin, uv.yMax, uv.xMax, uv.yMin, x, y, w, h, rad, px, py, 0); }
        /// <summary>A game sprite at so many interface units per world unit, pivot at x, y.</summary>
        public void Image(Sprite s, float x, float y, float unitsPerWorld)
        {
            if (s == null) return; var t = s.texture; var r = s.textureRect; float k = unitsPerWorld / s.pixelsPerUnit; Image(t, new Rect(r.x / t.width, r.y / t.height, r.width / t.width, r.height / t.height), x, y, r.width * k, r.height * k, 0, s.pivot.x / r.width, 1 - s.pivot.y / r.height);
        }
        /// <summary>One of the game's machines, seen from above. heading in degrees, 90 is up.</summary>
        public void Rig(UnitArt a, float heading, float x, float y, float unitsPerWorld)
        {
            if (a == null || a.Hull == null) return; int n = a.Hull.Frames.Length, f = Mathf.RoundToInt(Mathf.Repeat(heading, 360) / 360 * n) % n; Image(a.Hull.Frames[f], x, y, unitsPerWorld);
            if (a.Turret == null) return; float c = Mathf.Cos(heading * Mathf.Deg2Rad), s = Mathf.Sin(heading * Mathf.Deg2Rad), mx = a.Mount.x * c - a.Mount.y * s, my = a.Mount.x * s + a.Mount.y * c; n = a.Turret.Frames.Length; f = Mathf.RoundToInt(Mathf.Repeat(heading, 360) / 360 * n) % n; Image(a.Turret.Frames[f], x + mx * unitsPerWorld, y - (my + a.Mount.z * Proj.HeightToY) * unitsPerWorld, unitsPerWorld);
        }
        void Quad(float mode, float u0, float v0, float u1, float v1, float x, float y, float w, float h, float rad, float px, float py, float par)
        {
            Room(4, 6); int b = Base; if (w < 0) { w = -w; (u0, u1) = (u1, u0); px = 1 - px; } float c = Mathf.Cos(rad), s = Mathf.Sin(rad), l = -px * w, r = (1 - px) * w, t = -py * h, d = (1 - py) * h; var ink = Ink(); var e = new Vector4(Shade, Expose, Heat, _cr > 0 ? 1 : Wet ? 2 : 0);
            void Corner(SeaPen q, float lx, float ly, float u, float v) { if (mode == 2) { e.x = lx == l ? -1 : 1; e.y = ly == t ? -1 : 1; } float gx = x + lx * c - ly * s, gy = y + lx * s + ly * c; q.V(q.P(gx, gy), u, v, ink, q._cr > 0 ? new Vector4(mode, par, (gx - q._cx) / q._cr, (gy - q._cy) / q._cr) : new Vector4(mode, par, 0, 0), e); }
            Corner(this, l, t, u0, v0); Corner(this, r, t, u1, v0); Corner(this, r, d, u1, v1); Corner(this, l, d, u0, v1); Two(b);
        }
        /// <summary>Stretch a piece over a rectangle without stretching its edges. edge: width of the kept border in units.</summary>
        public void Nine(SeaPiece p, Rect r, float edge, bool shadow = false, float dark = 0.5f, float blur = 16)
        {
            Room(16, 54); int b = Base; float ex = Mathf.Min(edge, r.width * 0.5f), ey = Mathf.Min(edge, r.height * 0.5f), src = Mathf.Min(0.24f, edge / Mathf.Max(r.width, 1) * 0.9f), sv = src / p.Aspect; sv = Mathf.Min(sv, 0.3f); float mode = shadow ? 2 : 0, par = shadow ? Mathf.Clamp(Mathf.Log(Mathf.Max(1, blur * p.W / r.width * 0.5f), 2), 0, 4.2f) : Bias;
            var t = Tint; if (shadow) Tint = new Color(0.02f, 0.02f, 0.022f, dark); var ink = Ink(); Tint = t; var e = new Vector4(Shade, Expose, Heat, 0); var a = new Vector4(mode, par, 0, 0);
            for (int j = 0; j < 4; j++) { float y = j == 0 ? r.yMin : j == 1 ? r.yMin + ey : j == 2 ? r.yMax - ey : r.yMax, v = Mathf.Lerp(p.V0, p.V1, j == 0 ? 0 : j == 1 ? sv : j == 2 ? 1 - sv : 1); for (int i = 0; i < 4; i++) { float x = i == 0 ? r.xMin : i == 1 ? r.xMin + ex : i == 2 ? r.xMax - ex : r.xMax, u = Mathf.Lerp(p.U0, p.U1, i == 0 ? 0 : i == 1 ? src : i == 2 ? 1 - src : 1); V(P(x, y), u, v, ink, a, e); } }
            for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++) { int q = b + j * 4 + i; _i[_ni++] = (ushort)q; _i[_ni++] = (ushort)(q + 1); _i[_ni++] = (ushort)(q + 5); _i[_ni++] = (ushort)q; _i[_ni++] = (ushort)(q + 5); _i[_ni++] = (ushort)(q + 4); }
        }
        /// <summary>Part of a piece, given in fractions of it, laid into a rectangle: paper that is still rolling out, tape that is still feeding.</summary>
        public void Slice(SeaPiece p, float u0, float v0, float u1, float v1, Rect r) { float U(float u) => Mathf.LerpUnclamped(p.U0, p.U1, u); float W(float v) => Mathf.LerpUnclamped(p.V0, p.V1, v); Quad(0, U(u0), W(v0), U(u1), W(v1), r.x, r.y, r.width, r.height, 0, 0, 0, Bias); }

        /// <summary>One stretch of a strip that repeats sideways (tape), from x0,y0 to x1,y1 at its top edge. u counts repeats of the strip. dark above 0 draws its shadow instead.</summary>
        public void Band(SeaPiece p, float x0, float y0, float x1, float y1, float h, float u0, float u1, float dark, float shade)
        {
            Room(4, 6); int b = Base; bool s = dark > 0; float dx = s ? 8 : 0, dy = s ? 14 : 0; Color32 ink = s ? new Color(0.02f, 0.02f, 0.022f, dark * Alpha) : Ink(); var a = new Vector4(s ? 2 : 0, s ? 3 : Bias, 0, 0); var e = new Vector4(s ? 0 : shade, Expose, Heat, 0);
            V(P(x0 + dx, y0 + dy), u0, p.V0, ink, a, e); V(P(x1 + dx, y1 + dy), u1, p.V0, ink, a, e); V(P(x1 + dx, y1 + h + dy), u1, p.V1, ink, a, e); V(P(x0 + dx, y0 + h + dy), u0, p.V1, ink, a, e); Two(b);
        }

        // ---- light, shade and water ----
        /// <summary>Soft pool of colour: shade behind a cluster, or light when light is 1 (then it only ever brightens).</summary>
        public void Pool(float x, float y, float rx, float ry, Color c, float a, float light = 0, float power = 0) => Soft(x, y, rx, ry, c, a, new Vector4(light, 0, 0, 0), power > 0 ? power : light > 0 ? 2 : 1.35f);
        /// <summary>Darkness gathering at the rim of a round glass, from a fraction of the radius outwards.</summary>
        public void Rim(float x, float y, float r, Color c, float a, float from = 0.55f) => Soft(x, y, r, r, c, a, new Vector4(0, from, 0, 0), 1);
        void Soft(float x, float y, float rx, float ry, Color c, float a, Vector4 e, float power)
        {
            Room(4, 6); int b = Base; c.a = a * Alpha; Color32 ink = c; for (int i = 0; i < 4; i++) { float sx = i == 1 || i == 2 ? 1 : -1, sy = i > 1 ? 1 : -1, gx = x + sx * rx, gy = y + sy * ry; if (_cr > 0) { e.z = (gx - _cx) / _cr; e.w = (gy - _cy) / _cr; } V(P(gx, gy), 0, 0, ink, new Vector4(6, power, sx, sy), e); } Two(b);
        }
        /// <summary>Plain coloured disc with a clean edge.</summary>
        public void Disc(float x, float y, float r, Color c, float a = 1) => Round(9, x, y, r, c, a, Vector4.zero, new Vector4(0, 0, 0, 1));
        /// <summary>Silty water standing in a round glass. height: where the surface is, 1 = bottom, -1 = top.</summary>
        public void Water(float x, float y, float r, float height, float tilt, float bow, float phase) => Round(7, x, y, r, Color.white, 1, new Vector4(0, r, 0, 0), new Vector4(height, tilt, bow, phase));
        /// <summary>A portrait lit by a lamp behind glass. frame: middle of the head and half the width to show, all in widths of the picture, and how much light this face needs.</summary>
        public void Face(Texture t, float x, float y, float r, Vector4 frame, float jog, float lamp, float mist)
        {
            Use(t == null ? Texture2D.blackTexture : t); Room(4, 6); int b = Base; float asp = t == null ? 1 : t.width / (float)t.height; var e = new Vector4(lamp, mist, frame.w, 0); Color32 ink = new Color(1, 1, 1, Alpha);
            for (int i = 0; i < 4; i++) { float sx = i == 1 || i == 2 ? 1 : -1, sy = i > 1 ? 1 : -1; V(P(x + sx * r, y + sy * r), frame.x + sx * frame.z, 1 - (frame.y + jog + sy * frame.z) * asp, ink, new Vector4(8, 0, sx, sy), e); } Two(b);
        }
        void Round(float mode, float x, float y, float r, Color c, float a, Vector4 q, Vector4 e) { Room(4, 6); int b = Base; c.a = a * Alpha; Color32 ink = c; r *= 1.02f; const float o = 1.02f; q.x = mode; V(P(x - r, y - r), 0, 0, ink, Q(q, -o, -o), e); V(P(x + r, y - r), 0, 0, ink, Q(q, o, -o), e); V(P(x + r, y + r), 0, 0, ink, Q(q, o, o), e); V(P(x - r, y + r), 0, 0, ink, Q(q, -o, o), e); Two(b); }
        static Vector4 Q(Vector4 q, float x, float y) { q.z = x; q.w = y; return q; }
        /// <summary>Plain filled rectangle, for strokes of a brush and rules on paper only. Never a panel.</summary>
        public void Stroke(float x, float y, float w, float h, Color c, float a = 1, float rad = 0) { var t = Tint; Tint = new Color(c.r, c.g, c.b, a); Quad(9, 0, 0, 0, 0, x, y, w, h, rad, 0, 0.5f, 0); Tint = t; }

        // ---- rope and cloth ----
        /// <summary>Rope along points. width is the strand's width in units; slide moves the lay along the line, for hauling.</summary>
        public void Rope(SeaPiece p, Vector2[] pts, int n, float width, float slide = 0, bool shadow = true)
        {
            if (n < 2) return; if (shadow) { var t = Tint; Tint = new Color(0.02f, 0.02f, 0.022f, 0.55f); Strip(p, pts, n, width * 1.25f, slide, 2, 1.6f, width * 0.28f, width * 0.5f); Tint = t; } Strip(p, pts, n, width, slide, 0, Bias, 0, 0);
        }
        /// <summary>The bound, frayed end of a cut rope, pointing along dir. Draw it over the last point of a Rope of the same width.</summary>
        public void RopeEnd(Vector2 at, Vector2 dir, float width) { _end ??= SeaArt.Get("rope_end"); float w = width / 0.80f / _end.Aspect, r = Mathf.Atan2(dir.y, dir.x); Shadow(_end, at.x + width * 0.28f, at.y + width * 0.5f, w, r, 0.30f, 0.5f, 0.5f, width * 0.2f); Pic(_end, at.x, at.y, w, r, 0.30f); }
        SeaPiece _end;
        void Strip(SeaPiece p, Vector2[] pts, int n, float width, float slide, float mode, float par, float dx, float dy)
        {
            Room(n * 2, (n - 1) * 6); int b = Base; float full = width / 0.80f, half = full * 0.5f, perUnit = p.H / full / SeaArt.Width, u = slide * perUnit; Color32 full0 = Ink(), ink = full0; var a = new Vector4(mode, par, 0, 0); var e = mode == 2 ? Vector4.zero : new Vector4(Shade, Expose, Heat, Wet ? 2 : 0); Vector2 was = pts[0];
            for (int i = 0; i < n; i++)
            {
                Vector2 q = pts[i], d = pts[Mathf.Min(n - 1, i + 1)] - pts[Mathf.Max(0, i - 1)]; float l = d.magnitude; if (l < 1e-4f) { d = Vector2.right; l = 1; } d /= l; u += (q - was).magnitude * perUnit; was = q; if (mode == 2) { ink = full0; if (i == 0 || i == n - 1) ink.a = 0; }
                V(P(q.x + d.y * half + dx, q.y - d.x * half + dy), u, p.V0, ink, a, e); V(P(q.x - d.y * half + dx, q.y + d.x * half + dy), u, p.V1, ink, a, e);
                if (i == 0) continue; int k = b + i * 2; _i[_ni++] = (ushort)(k - 2); _i[_ni++] = (ushort)k; _i[_ni++] = (ushort)(k + 1); _i[_ni++] = (ushort)(k - 2); _i[_ni++] = (ushort)(k + 1); _i[_ni++] = (ushort)(k - 1);
            }
        }
        /// <summary>A flag streaming to the right from its hoist at x, y. phase runs with the wind, fly is 0 (furled) to 1 (streaming), blow is how hard it blows.</summary>
        public void Cloth(SeaPiece p, float x, float y, float w, float h, float phase, float fly, float blow, float lean = 0)
        {
            const int N = 22; float width = w * (0.30f + 0.70f * fly), amp = h * (0.10f + 0.035f * blow), droop = h * Mathf.Lerp(0.42f, 0.14f, Mathf.Clamp01(blow / 3));
            for (int pass = 0; pass < 2; pass++)
            {
                Room((N + 1) * 2, N * 6); int b = Base; float px = x, ox = pass == 0 ? h * 0.20f : 0, oy = pass == 0 ? h * 0.30f : 0; Color32 ink = pass == 0 ? new Color(0.02f, 0.02f, 0.022f, 0.42f * Alpha) : Ink();
                for (int i = 0; i <= N; i++)
                {
                    float u = i / (float)N, ph = phase - u * 7.2f, dy = Mathf.Sin(ph) * amp * u + u * u * droop + (1 - fly) * u * h * 0.55f + lean * (px - x), slope = Mathf.Cos(ph), sq = 1 - 0.07f * u * Mathf.Abs(slope), fold = slope * Mathf.Min(1, u * 2.4f), y0 = y + dy + h * (1 - sq) * 0.5f, tx = Mathf.Lerp(p.U0, p.U1, u);
                    var a = new Vector4(pass == 0 ? 2 : 0, pass == 0 ? 2.6f : Bias, 0, 0); var e = new Vector4(pass == 0 ? 0 : fold > 0 ? -0.56f * fold + Shade : -0.26f * fold + Shade, Expose, Heat, 0);
                    V(P(px + ox, y0 + oy), tx, p.V0, ink, a, e); V(P(px + ox - slope * u * 2, y0 + h * sq + oy), tx, p.V1, ink, a, e); px += width / N * (1 - 0.16f * Mathf.Abs(slope) * u);
                    if (i == 0) continue; int k = b + i * 2; _i[_ni++] = (ushort)(k - 2); _i[_ni++] = (ushort)k; _i[_ni++] = (ushort)(k + 1); _i[_ni++] = (ushort)(k - 2); _i[_ni++] = (ushort)(k + 1); _i[_ni++] = (ushort)(k - 1);
                }
            }
        }

        // ---- words ----
        float _ra, _rk, _rp, _rw, _rc, _rx;
        /// <summary>Let the letters ride a moving strip: sine of height amp, k waves over width, plus a curl at the left end. The strip begins at from; letters right of till are still inside the machine and hidden. Ripple() switches it off.</summary>
        public void Ripple(float amp = 0, float k = 0, float phase = 0, float width = 0, float curl = 0, float from = 0, float till = 1e6f) { _ra = amp; _rk = k; _rp = phase; _rw = width; _rc = curl; _rx = from; _rt = till; } float _rt;
        /// <summary>How a word is painted. Make one per word and keep it; it is a class so it can be eased and shared without copying.</summary>
        public sealed class Brush
        {
            /// <summary>Soft dark stain behind the paint. 0 on paper.</summary>
            public float Stain = 1;
            /// <summary>How much of the paint has flaked, 0..1.</summary>
            public float Wear = 0.85f;
            /// <summary>0..1, glows like the buoy's lamp.</summary>
            public float Lit;
            /// <summary>0 ignores the tide, 1 is wetted by the waterline of the screen, 2 is always under water.</summary>
            public float Tide;
            /// <summary>Printed on paper: no dark offset behind the letters.</summary>
            public bool Print;
            public Color Colour = SeaPaint.Cream;
        }
        /// <summary>Paint a laid-out text with its top left corner at x, y. shown: how many letters, for typing.</summary>
        public void Text(SeaText t, float x, float y, Brush k, float shown = 1e6f)
        {
            if (t.Count == 0 || Alpha <= 0.004f) return; var f = t.Font; float s = t.Size, px = f.Px, perUnit = px / s / SeaText.SheetWidth; int n = Mathf.Min(t.Count, Mathf.CeilToInt(Mathf.Min(shown, 1e6f))); if (n <= 0) return;
            bool stain = k.Stain > 0.01f || k.Lit > 0.01f || k.Tide > 0.5f; Room(n * 8, n * 12); Color32 Fade(Color c, int i, float more = 1) { float q = Mathf.Clamp01(shown - i) * Alpha * more; c.a *= q; return c; }
            if (stain) { var l = k.Colour; float dark = 1 - Mathf.Clamp01(l.linear.r * 0.21f + l.linear.g * 0.72f + l.linear.b * 0.07f); var e = new Vector4(k.Stain * (1 + 1.6f * dark), k.Lit, k.Tide, s);      // duller paint asks for a deeper bed
                for (int i = 0; i < n; i++) Glyph(t.Halo[i], t.X[i] + x, t.Y[i] + y, s, f.Soft.Px, f.Soft.Px / s / SeaText.SheetWidth, 5, Fade(Color.white, i, Mathf.Min(1, Alpha * 1.15f)), e, x, y); }      // the bed goes before the paint, or a fading word ends as a dark smudge
            { var e = new Vector4(k.Print ? -k.Wear - 0.001f : k.Wear, k.Lit, k.Tide, s); for (int i = 0; i < n; i++) Glyph(t.Glyphs[i], t.X[i] + x, t.Y[i] + y, s, px, perUnit, f.Huge ? 4 : 3, Fade(k.Colour, i), e, x, y); }
        }
        void Glyph(SeaGlyph g, float x, float y, float s, float px, float perUnit, float mode, Color32 c, Vector4 e, float ox, float oy)
        {
            if (g.W <= 0) return; if (_rw > 0) { if (x + g.Adv * s > _rt) return; float q = (x - _rx) / _rw; y += Mathf.Sin(q * _rk - _rp) * _ra + (1 - q) * (1 - q) * (1 - q) * _rc; } int b = Base; float l = x + g.Ox * s, t = y + g.Oy * s, r = l + g.W / px * s, d = t + g.H / px * s;
            V(P(l, t), g.U0, g.V0, c, new Vector4(mode, perUnit, l - ox, t - oy), e); V(P(r, t), g.U1, g.V0, c, new Vector4(mode, perUnit, r - ox, t - oy), e); V(P(r, d), g.U1, g.V1, c, new Vector4(mode, perUnit, r - ox, d - oy), e); V(P(l, d), g.U0, g.V1, c, new Vector4(mode, perUnit, l - ox, d - oy), e); Two(b);
        }
    }
}
