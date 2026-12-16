using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// Engine note for one unit. Attached automatically to everything that moves; AudioDirector lends its six engine channels to
    /// whichever loops are nearest, so this component only models the engine, it never owns an AudioSource.
    /// </summary>
    public sealed class EngineLoop : MonoBehaviour
    {
        public Unit Unit { get; internal set; }
        /// <summary>Scales this engine's loudness. Scripts can set 0 to hush a parked convoy.</summary>
        public float Volume = 1;
        internal string ClipId; internal int Slot = -1; internal float Audible, Pan, Pitch = 1, Gain;
        float _revs, _detune, _load; int _gears; float _low, _high, _lag;

        internal void Init(Unit u)
        {
            Unit = u; ClipId = u.Def.EngineSfx; _detune = Random.Range(.965f, 1.035f);
            switch (u.Def.Move)
            {
                case MoveKind.Wheeled: _gears = 3; _low = .74f; _high = 1.42f; _lag = .16f; break;
                case MoveKind.Tracked: _gears = u.Def.IsBoss ? 1 : 2; _low = .76f; _high = u.Def.IsBoss ? 1.12f : 1.30f; _lag = .30f; break;
                case MoveKind.Hover: _gears = 1; _low = .86f; _high = 1.24f; _lag = .40f; break;
                default: _gears = 1; _low = .92f; _high = 1.18f; _lag = .30f; break;
            }
        }
        void OnEnable() => AudioDirector.Register(this);
        void OnDisable() => AudioDirector.Unregister(this);

        internal void Tick(float dt)
        {
            var d = Unit.Def; float top = Mathf.Max(.5f, d.Speed * Unit.SpeedMultiplier), v = Mathf.Clamp01(Unit.Velocity.magnitude / top);
            float throttle = Mathf.Clamp01(Unit.Control.Move.magnitude); if (Unit.Frozen) throttle = 0;
            // Each gear climbs through the rev range again, so acceleration is heard as shifts and not as one long glide.
            float g = v * _gears, rung = Mathf.Min(_gears - 1, Mathf.Floor(g)), within = Mathf.Clamp01(g - rung);
            float target = _gears == 1 ? Mathf.Max(v, throttle * .55f) : Mathf.Lerp(rung / _gears * .55f, 1 - (_gears - 1 - rung) * .10f, within);
            if (v < .06f) target = throttle * .5f;
            float k = 1 - Mathf.Exp(-dt / _lag); _revs = Mathf.Lerp(_revs, target, k); _load = Mathf.Lerp(_load, Mathf.Max(throttle, v * .5f), k);
            Pitch = Mathf.Lerp(_low, _high, _revs) * _detune;
            Gain = Volume * Mathf.Lerp(d.Move == MoveKind.Air || d.Move == MoveKind.Hover ? .7f : .42f, 1f, _load);
        }
    }
}
