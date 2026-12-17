using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Everything known about one kind of prop: its json, pictures and footprint. Shared by all copies on the map.</summary>
    class PropArt
    {
        public class Look
        {
            public Mesh Mesh; public Material Body, Shadow; public bool HasShadow; Material _afloat; internal List<Object> Owner;
            /// <summary>The same picture riding on the water with a hand's breadth of it under.</summary>
            public Material Afloat() { if (_afloat != null) return _afloat; _afloat = new Material(Body); _afloat.SetFloat("_Float", 0.2f); Owner?.Add(_afloat); return _afloat; }
            /// <summary>The same picture catching the light every second or so: this is the thing to shoot.</summary>
            public Material Bright() { if (_bright != null) return _bright; _bright = new Material(Body); _bright.SetFloat("_Glint", 1); Owner?.Add(_bright); return _bright; } Material _bright;
        }
        public string Id; public float W = 2, H = 2, Lift, Hp, Height = 1; public bool Flat, Platform, Explodes, Missing; public int Variants = 1;
        public List<string> States = new List<string>(); public Rect[] Solid = new Rect[0]; public float Round;      // Round > 0: a single circle of that radius
        public readonly Dictionary<string, Rect[]> StateSolid = new Dictionary<string, Rect[]>();
        readonly Dictionary<string, Look> _looks = new Dictionary<string, Look>(); readonly List<Object> _owned = new List<Object>();
        static readonly Dictionary<string, PropArt> All = new Dictionary<string, PropArt>();
        public bool IsSolid => Solid.Length > 0 && (Round <= 0 || Round > 0.25f);
        /// <summary>Thin things a machine simply drives over: posts, rope fences, flags.</summary>
        public bool Crushable => Hp > 0 && Hp <= 30 && !Explodes && !IsSolid && !Flat;

        public static PropArt Get(string id) { if (!All.TryGetValue(id, out var a)) All[id] = a = new PropArt(id); return a; }
        /// <summary>Drop every picture. Called when a battlefield closes.</summary>
        public static void Clear() { foreach (var a in All.Values) foreach (var o in a._owned) if (o != null) Object.Destroy(o); All.Clear(); }

        PropArt(string id)
        {
            Id = id; var text = Resources.Load<TextAsset>("Art/Props/" + id); if (text == null) { Missing = true; Debug.LogWarning("No art for prop " + id + ", using a box"); Solid = new[] { new Rect(-0.8f, -0.6f, 1.6f, 1.2f) }; W = 2; H = 2.2f; Lift = 0.35f; Hp = 60; Height = 1; Explodes = id == "barrel"; return; }
            var j = Json.Parse(text.text) as Dictionary<string, object>; if (j == null) { Debug.LogWarning("Broken json for prop " + id); Missing = true; return; }
            W = Json.F(j, "w", 2); H = Json.F(j, "h", 2); Lift = Json.F(j, "lift", 0); Hp = Json.F(j, "hp", 0); Flat = Json.B(j, "flat"); Platform = Json.B(j, "bakedShadow"); Explodes = Json.B(j, "explodes"); Variants = Mathf.Max(1, (int)Json.F(j, "variants", 1));
            if (j.TryGetValue("states", out var st) && st is List<object> sl) foreach (var s in sl) States.Add(s as string);
            j.TryGetValue("solid", out var so); Solid = Footprint(so, out Round); if (j.TryGetValue("stateSolid", out var ss) && ss is Dictionary<string, object> sd) foreach (var kv in sd) StateSolid[kv.Key] = Footprint(kv.Value, out _);
            float back = 0; foreach (var r in Solid) back = Mathf.Max(back, r.yMax); Height = Mathf.Clamp((H * 0.5f + Lift - 0.12f - back) / Proj.HeightToY, 0.2f, 9);
        }
        static Rect[] Footprint(object o, out float round)
        {
            round = 0; if (!(o is Dictionary<string, object> d)) return new Rect[0]; Vector2 c = Vector2.zero; if (d.TryGetValue("center", out var cv) && cv is List<object> cl && cl.Count > 1) c = new Vector2(Json.N(cl[0]), Json.N(cl[1]));
            if (d.TryGetValue("circle", out var r)) { round = Json.N(r); return new[] { new Rect(c.x - round, c.y - round, round * 2, round * 2) }; }
            if (d.TryGetValue("box", out var b) && b is List<object> bl) { float w = Json.N(bl[0]), h = Json.N(bl[1]); return new[] { new Rect(c.x - w / 2, c.y - h / 2, w, h) }; }
            if (d.TryGetValue("boxes", out var m) && m is List<object> ml) { var a = new Rect[ml.Count]; for (int i = 0; i < a.Length; i++) { var q = (List<object>)ml[i]; float w = Json.N(q[2]), h = Json.N(q[3]); a[i] = new Rect(c.x + Json.N(q[0]) - w / 2, c.y + Json.N(q[1]) - h / 2, w, h); } return a; }
            return new Rect[0];
        }
        public Rect[] SolidFor(string state) => state != null && StateSolid.TryGetValue(state, out var s) ? s : IsSolid ? Solid : new Rect[0];

        /// <summary>Picture for "" (first variant), "2", "3" or "_state". Falls back to the plain one.</summary>
        public Look Picture(string suffix)
        {
            if (_looks.TryGetValue(suffix, out var l)) return l; var tex = Missing ? Box() : Resources.Load<Texture2D>("Art/Props/" + Id + suffix);
            if (tex == null) { if (suffix != "") return _looks[suffix] = Picture(""); tex = Box(); }
            l = new Look { Owner = _owned }; var shader = Shader.Find("Ebbfall/PropSprite"); l.Body = new Material(shader) { mainTexture = tex, name = Id + suffix }; l.Body.SetFloat("_Mode", Flat ? 2 : 0); if (Id.StartsWith("rock") || Id == "wreck_crane") l.Body.SetFloat("_Sand", Id == "wreck_crane" ? 2 : 1); else if (Id == "wreck_submersible" || Id == "wreck_rowboat") l.Body.SetFloat("_Sand", 4); else if (Id.StartsWith("wreck_")) { l.Body.SetFloat("_Sand", 3); l.Body.SetFloat("_Keel", Id == "wreck_barge" ? 0.55f : 0.95f); } if ((PropLamp.For(Id) != null || Id.StartsWith("auth_")) && suffix != "_off" && suffix != "_ruin") { l.Body.SetFloat("_Lamp", 1); l.Body.SetVector("_LampAt", PropLamp.Head(Id)); } if (suffix == "_float") l.Body.SetFloat("_Float", 1); _owned.Add(l.Body);
            var sh = Missing || Flat ? null : Resources.Load<Texture2D>("Art/Props/" + Id + suffix + "_shadow"); if (sh != null) { l.Shadow = new Material(shader) { mainTexture = sh, name = Id + suffix + " shadow" }; l.Shadow.SetFloat("_Mode", 1); if (suffix == "_float") l.Shadow.SetFloat("_Float", 1); l.HasShadow = true; _owned.Add(l.Shadow); }
            l.Mesh = Quad(); return _looks[suffix] = l;
        }
        Mesh _quad;
        Mesh Quad()
        {
            if (_quad != null) return _quad; float fx = 0.4f, fy = 0.3f; foreach (var r in Solid) { fx = Mathf.Max(fx, Mathf.Max(-r.xMin, r.xMax)); fy = Mathf.Max(fy, -r.yMin); } var foot = new Vector4(fx, fy, Round > 0 ? 1 : 0.35f, Height);
            float x0 = -W / 2, x1 = W / 2, y0 = Lift - H / 2, y1 = Lift + H / 2; _quad = new Mesh { name = Id }; _quad.SetVertices(new List<Vector3> { new Vector3(x0, y0), new Vector3(x0, y1), new Vector3(x1, y1), new Vector3(x1, y0) }); _quad.SetUVs(0, new List<Vector2> { Vector2.zero, Vector2.up, Vector2.one, Vector2.right }); _quad.SetUVs(1, new List<Vector4> { foot, foot, foot, foot }); _quad.SetTriangles(new[] { 0, 1, 2, 0, 2, 3 }, 0); _owned.Add(_quad); return _quad;
        }
        /// <summary>Stand-in for missing art: a plain crate seen from the game's camera.</summary>
        Texture2D Box()
        {
            const int n = 64; var t = new Texture2D(n, n, TextureFormat.RGBA32, false) { name = "prop box" }; var px = new Color[n * n];
            for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { float u = (x + 0.5f) / n, v = (y + 0.5f) / n; bool inside = u > 0.1f && u < 0.9f && v > 0.08f && v < 0.94f, top = v > 0.42f, edge = u < 0.15f || u > 0.85f || v < 0.12f || v > 0.89f || Mathf.Abs(v - 0.42f) < 0.025f; var c = top ? new Color(0.78f, 0.68f, 0.53f) : new Color(0.50f, 0.41f, 0.31f); if (edge) c *= 0.72f; c.a = inside ? 1 : 0; px[y * n + x] = c; }
            t.SetPixels(px); t.Apply(); _owned.Add(t); return t;
        }
    }

    /// <summary>Just enough JSON to read art descriptions whose fields change type.</summary>
    static class Json
    {
        public static object Parse(string s) { int i = 0; try { return Value(s, ref i); } catch (System.Exception) { return null; } }
        public static float N(object o) => o is double d ? (float)d : 0;
        public static float F(Dictionary<string, object> d, string k, float def) => d.TryGetValue(k, out var v) && v is double n ? (float)n : def;
        public static bool B(Dictionary<string, object> d, string k) => d.TryGetValue(k, out var v) && v is bool b && b;
        static void Skip(string s, ref int i) { while (i < s.Length && (char.IsWhiteSpace(s[i]) || s[i] == ',' || s[i] == ':')) i++; }
        static object Value(string s, ref int i)
        {
            Skip(s, ref i); char c = s[i];
            if (c == '{') { i++; var d = new Dictionary<string, object>(); while (true) { Skip(s, ref i); if (s[i] == '}') { i++; return d; } var k = (string)Value(s, ref i); d[k] = Value(s, ref i); } }
            if (c == '[') { i++; var l = new List<object>(); while (true) { Skip(s, ref i); if (s[i] == ']') { i++; return l; } l.Add(Value(s, ref i)); } }
            if (c == '"') { var b = new StringBuilder(); i++; while (s[i] != '"') { if (s[i] == '\\') i++; b.Append(s[i++]); } i++; return b.ToString(); }
            int a = i; while (i < s.Length && "{}[],: \n\r\t".IndexOf(s[i]) < 0) i++; string w = s.Substring(a, i - a); if (w == "true") return true; if (w == "false") return false; if (w == "null") return null; return double.Parse(w, CultureInfo.InvariantCulture);
        }
    }
}
