using System;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// People on foot: they come out of doors with what they can carry, walk to a truck, stand and watch, wave from a roof.
    /// They are never in anyone's way and nothing can hurt them. Pictures: art-src/blender/people.py.
    /// <code>
    /// var p = People.Here;
    /// p.Board(() => hauler.Position, doors, 14, 11);                  // fourteen leave these doors over eleven seconds and climb aboard
    /// var crowd = p.Crowd(at, 3, 12, 270);                             // twelve standing about, facing south
    /// var jory = p.Add(at, People.Jory, 90); p.Walk(jory, null, a, b);  // walk a way, then stand; jory.Waving, jory.Height (on a roof)
    /// </code>
    /// </summary>
    public class People : MonoBehaviour
    {
        static People _here;
        public static People Here { get { if (_here == null && World.I != null) { _here = new GameObject("People").AddComponent<People>(); _here.transform.SetParent(World.I.transform, false); } return _here; } }
        void OnDestroy() { if (_here == this) _here = null; }

        /// <summary>Looks 0-5 are townspeople (5 is a child).</summary>
        public const int Townsfolk = 6, Crewman = 6, Jory = 7, Stroud = 8; const int Looks = 9, Frames = 6, Heads = 8; const float Cell = 1.25f, Scale = 1.36f;

        public class Person
        {
            public Vector2 At; public int Look; public float Heading, Speed = 1.35f, Height; public bool Waving, Gone; public Action<Person> Then;
            internal Vector2[] Way; internal int Leg, Shown = -1; internal float Phase, Delay; internal Func<Vector2> To; internal Transform T; internal SpriteRenderer Body, Shadow, Glow; internal bool Wet;
        }
        readonly List<Person> _all = new List<Person>(); public IReadOnlyList<Person> All => _all; readonly Stack<Person> _spare = new Stack<Person>();
        static Sprite[] _body, _wading, _shadow;

        static void Load()
        {
            if (_body != null && _body[0] != null) return; _body = new Sprite[Looks * Frames * Heads]; _wading = new Sprite[_body.Length]; _shadow = new Sprite[_body.Length]; var t = Resources.Load<Texture2D>("Art/FX/people"); var s = Resources.Load<Texture2D>("Art/FX/people_shadow"); if (t == null) { Debug.LogWarning("Art/FX/people is missing"); return; }
            float foot = 0.5f - 0.26f / Cell; for (int h = 0; h < Heads; h++) for (int c = 0; c < Looks * Frames; c++)
            {
                int i = h * Looks * Frames + c; float w = t.width / (float)(Looks * Frames), y = t.height - (h + 1) * (t.height / (float)Heads), cut = foot * w + 5; _body[i] = Sprite.Create(t, new Rect(c * w, y, w, w), new Vector2(0.5f, foot), w / Cell, 0, SpriteMeshType.FullRect); _wading[i] = Sprite.Create(t, new Rect(c * w, y + cut, w, w - cut), new Vector2(0.5f, 0), w / Cell, 0, SpriteMeshType.FullRect);
                if (s != null) { float v = s.width / (float)(Looks * Frames); _shadow[i] = Sprite.Create(s, new Rect(c * v, s.height - (h + 1) * v, v, v), new Vector2(0.5f, foot), v / Cell, 0, SpriteMeshType.FullRect); }
            }
        }
        /// <summary>Put somebody down. look -1: one of the townspeople.</summary>
        public Person Add(Vector2 at, int look = -1, float heading = 270, bool waving = false)
        {
            Load(); Person p; if (_spare.Count > 0) { p = _spare.Pop(); p.T.gameObject.SetActive(true); }
            else { p = new Person(); p.T = new GameObject("person").transform; p.T.SetParent(transform, false); p.Shadow = Proc.Renderer("shadow", p.T, null, Proc.Unlit, Layers.Shadow, 20); p.Shadow.color = new Color(1, 1, 1, 0.5f); p.Body = Proc.Renderer("body", p.T, null, Proc.Lit, Layers.World); p.Glow = Proc.Renderer("lamp", p.T, Proc.Glow, Proc.Additive, Layers.World); p.Glow.transform.localScale = Vector3.one * 0.9f; p.T.localScale = Vector3.one * Scale; }
            p.At = at; p.Look = look < 0 ? Random.Range(0, Townsfolk) : look; p.Heading = heading; p.Waving = waving; p.Gone = false; p.Then = null; p.Way = null; p.To = null; p.Height = 0; p.Delay = 0; p.Shown = -1; p.Phase = Random.value * 4; p.Speed = Random.Range(1.2f, 1.6f) * (p.Look == 5 ? 1.1f : 1); _all.Add(p); Draw(p); return p;
        }
        public void Remove(Person p) { if (p.Gone) return; p.Gone = true; p.T.gameObject.SetActive(false); _all.Remove(p); _spare.Push(p); }
        /// <summary>Walk through some points, then stand there.</summary>
        public Person Walk(Person p, Action<Person> then, params Vector2[] way) { p.Way = way; p.Leg = 0; p.To = null; p.Then = then; return p; }
        public List<Person> Crowd(Vector2 at, float radius, int count, float facing, float waving = 0)
        {
            var l = new List<Person>(); for (int i = 0; i < count; i++) { float a = i * 2.4f, r = radius * Mathf.Sqrt((i + 0.5f) / count); var q = at + new Vector2(Mathf.Cos(a) * r, Mathf.Sin(a) * r * 0.7f); if (World.I.PropAt(q) != null) continue; l.Add(Add(q, -1, facing + Random.Range(-40, 40), Random.value < waving)); } return l;
        }
        /// <summary>People leave the doors one after another and walk to wherever `to` is, then they are inside it.</summary>
        public void Board(Func<Vector2> to, Vector2[] doors, int count, float seconds, Action<Person> aboard = null, int look = -1)
        {
            for (int i = 0; i < count; i++) { var d = doors[i % doors.Length] + Random.insideUnitCircle * 0.5f; var p = Add(d, look < 0 ? i % Townsfolk : look); p.Delay = seconds * 0.7f * i / Mathf.Max(1, count); p.To = to; p.Then = aboard; p.Speed *= 1.35f; p.T.gameObject.SetActive(p.Delay <= 0); }
        }
        public void Clear() { for (int i = _all.Count - 1; i >= 0; i--) Remove(_all[i]); }

        void Update()
        {
            float dt = Time.deltaTime; if (dt <= 0) return; for (int i = _all.Count - 1; i >= 0; i--)
            {
                var p = _all[i]; if (p.Delay > 0) { p.Delay -= dt; if (p.Delay > 0) continue; p.T.gameObject.SetActive(true); } Vector2? goal = p.To != null ? Toward(p) : p.Way != null && p.Leg < p.Way.Length ? p.Way[p.Leg] : (Vector2?)null;
                if (goal.HasValue)
                {
                    Vector2 d = goal.Value - p.At; float m = d.magnitude; if (m < (p.To != null ? 1.5f : 0.15f)) { if (p.To != null) { p.Then?.Invoke(p); Remove(p); continue; } if (++p.Leg >= p.Way.Length) { p.Way = null; var t = p.Then; p.Then = null; t?.Invoke(p); } }
                    else { d /= m; d = Round(p.At, d); p.Heading = Mathf.MoveTowardsAngle(p.Heading, Proj.Heading(d), dt * 300); p.At += d * (p.Speed * dt); p.Phase += p.Speed * dt * 3.4f; }
                }
                else p.Phase += dt * 1.6f;
                Draw(p);
            }
        }
        /// <summary>Where they are walking to. When it has burnt or sunk in the meantime they stop where they are.</summary>
        static Vector2? Toward(Person p) { try { return p.To(); } catch (Exception e) when (e is NullReferenceException || e is MissingReferenceException) { p.To = null; return null; } }
        /// <summary>Sidestep whatever solid thing is in the way.</summary>
        static Vector2 Round(Vector2 at, Vector2 d) { var o = World.I.PropAt(at + d * 0.8f); if (o == null || World.I.PropAt(at) != null) return d; Vector2 side = new Vector2(-d.y, d.x); if (Vector2.Dot(at - o.Position, side) < 0) side = -side; return (d * 0.25f + side).normalized; }
        static void Draw(Person p)
        {
            if (_body == null || _body[0] == null) return; bool walking = p.To != null || p.Way != null; float wet = p.Height > 0 ? 0 : World.I.Map.DepthAt(p.At); int head = Mathf.RoundToInt(Mathf.Repeat(p.Heading, 360) / 45) % Heads, frame = walking ? (int)p.Phase & 3 : p.Waving && Mathf.Repeat(p.Phase, 2.2f) < 1.6f ? 5 : 4, i = head * Looks * Frames + p.Look * Frames + frame; if (wet > 0.03f != p.Wet) { p.Wet = !p.Wet; p.Shown = -1; }
            if (i != p.Shown) { p.Shown = i; p.Body.sprite = p.Wet ? _wading[i] : _body[i]; p.Shadow.sprite = _shadow[i]; p.Shadow.enabled = !p.Wet && p.Height <= 0; }
            p.T.position = new Vector3(p.At.x, p.At.y, 0); p.Body.transform.localPosition = new Vector3(0, p.Height * Proj.HeightToY / Scale - (p.Wet ? Mathf.Min(0.1f, wet * 0.3f) : 0) + (p.Waving && frame == 5 ? 0.02f * Mathf.Sin(p.Phase * 9) : 0), 0); int order = Layers.SortY(p.At.y - (p.Height > 0 ? 3 : 0)); p.Body.sortingOrder = order;
            bool lamp = p.Look == 1 || p.Look == 5; if (p.Glow.enabled != lamp) p.Glow.enabled = lamp; if (lamp) { var f = Proj.Dir(head * 45 - 38) * 0.19f; p.Glow.transform.localPosition = new Vector3(f.x, f.y + (p.Look == 5 ? 0.14f : 0.2f) + p.Height * Proj.HeightToY / Scale, 0); p.Glow.sortingOrder = order + 1; p.Glow.color = new Color(1, 0.62f, 0.26f, 0.5f + 0.12f * Mathf.Sin(p.Phase * 5 + p.Look)); }
        }
    }
}
