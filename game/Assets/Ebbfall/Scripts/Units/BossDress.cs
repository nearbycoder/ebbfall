using UnityEngine;

namespace Ebbfall
{
    /// <summary>Extra moving parts a boss is drawn with: Old Marrow's bucket wheel and broken crawlers, Foreclosure's burning damage state.</summary>
    class BossDress
    {
        readonly Unit _u; readonly UnitArt _art; readonly SpriteRenderer _wheel; readonly SpriteRenderer[] _legs; float _turn, _fire; int _broken;
        /// <summary>Speed of the bucket wheel, 1 = working.</summary>
        public float WheelSpeed = 1;
        /// <summary>Shut the machine's plating (false) or show it torn open (true).</summary>
        public bool Open;

        public BossDress(Unit u, UnitArt art, Transform root)
        {
            _u = u; _art = art; if (art.Wheel != null) _wheel = Proc.Renderer("wheel", root, art.Wheel.Frames[0], Proc.Lit, Layers.World);
            if (art.LegsBroken != null && art.Legs != null) { _legs = new SpriteRenderer[art.Legs.Length]; for (int i = 0; i < _legs.Length; i++) { _legs[i] = Proc.Renderer("leg" + i, root, null, Proc.Lit, Layers.World); _legs[i].enabled = false; } }
        }
        /// <summary>Swap one crawler for its wreck.</summary>
        public void BreakLeg(int i) { if (_legs != null && i < _legs.Length) { _broken |= 1 << i; } }
        public UnitSheet Hull => Open && _art.HullBroken != null ? _art.HullBroken : _art.Hull;

        public void Tick(float dt, Vector3 at, int order, float flash, MaterialPropertyBlock block)
        {
            bool west = Mathf.Abs(Mathf.DeltaAngle(_u.Heading, 180)) < 90; float face = west ? 180 : 0;
            if (_wheel != null)
            {
                int per = _art.WheelFrames; _turn += dt * _art.WheelFps * WheelSpeed; int f = (int)Mathf.Repeat(_turn, per) + (west ? per : 0); _wheel.sprite = _art.Wheel.Frames[f % _art.Wheel.Count]; _wheel.transform.localPosition = at + At(_art.WheelMount, face); _wheel.sortingOrder = order + 2; _wheel.SetPropertyBlock(block);
            }
            if (_legs != null) for (int i = 0; i < _legs.Length; i++)
            {
                bool on = (_broken >> i & 1) != 0 && !Open; if (_legs[i].enabled != on) _legs[i].enabled = on; if (!on) continue; int n = _legs.Length; _legs[i].sprite = _art.LegsBroken.Frames[i + (west ? n : 0)]; _legs[i].transform.localPosition = at + At(_art.Legs[i], face); _legs[i].sortingOrder = order + 1;
            }
            // Torn plating burns until the end. Old Marrow lies in one place for minutes with its heart to be shot at: flames, and only a thread of smoke.
            if (!Open) return; _fire -= dt; if (_fire > 0) return; bool marrow = _legs != null; _fire = marrow ? 0.24f : 0.11f; Vector3 p = _art.Fires != null && _art.Fires.Length > 0 ? _art.Fires[Random.Range(0, _art.Fires.Length)] : new Vector3(Random.Range(-2f, 2f), Random.Range(-1f, 1f), 3); Fx.Play(Random.value < (marrow ? 0.85f : 0.5f) ? "damage_fire" : "damage_smoke", _u.Pos + Unit.Rot(p, _art.Hull.Count <= 2 ? face : _u.Heading), 0, marrow ? 0.85f : 1.3f, p.z);
        }
        static Vector3 At(Vector3 p, float face) { var r = Unit.Rot(p, face); return new Vector3(r.x, r.y + p.z * Proj.HeightToY, 0); }
    }
}
