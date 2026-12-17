using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>
    /// Keeps the battlefield smooth by itself. The quality setting is the ceiling; while frames come late the picture steps down one rung at a time,
    /// cheapest-looking losses first, and climbs back only after a long steady stretch. Read Grade instead of the setting anywhere in world or effects code.
    /// </summary>
    public static class Fidelity
    {
        struct Rung { public int Grade; public float Scale, Grain; public bool FineBloom; }
        static readonly Rung[] Rungs =
        {
            new Rung { Grade = 2, Scale = 1, Grain = 1, FineBloom = true }, new Rung { Grade = 2, Scale = 1, Grain = 0, FineBloom = false }, new Rung { Grade = 2, Scale = 0.88f, Grain = 0 }, new Rung { Grade = 1, Scale = 0.88f, Grain = 0 },
            new Rung { Grade = 1, Scale = 0.76f, Grain = 0 }, new Rung { Grade = 0, Scale = 0.76f, Grain = 0 }, new Rung { Grade = 0, Scale = 0.62f, Grain = 0 }, new Rung { Grade = 0, Scale = 0.5f, Grain = 0 },
        };
        static int _rung = -1, _setting = -1, _late, _barred = -1; static float _sum, _steady, _hold, _was; static int _n, _vain; static bool _cpu;
        /// <summary>0 spare .. 2 full: how rich effects and surfaces should be right now.</summary>
        public static int Grade { get { Sync(); return Rungs[_rung].Grade; } }
        public static float Grain { get { Sync(); return Rungs[_rung].Grain; } }
        public static bool FineBloom { get { Sync(); return Rungs[_rung].FineBloom; } }
        /// <summary>How many rungs below the chosen setting we are, for tests and the settings screen.</summary>
        public static int SteppedDown { get { Sync(); return _rung - Top; } }
        public static string Describe { get { Sync(); return $"rung {_rung} grade {Rungs[_rung].Grade} scale {Scale:0.00}{(_cpu ? " (processor bound)" : "")}, screen {Screen.currentResolution.refreshRateRatio.value:0} Hz"; } }
        static float Scale => _cpu ? Mathf.Max(0.88f, Rungs[_rung].Scale) : Rungs[_rung].Scale;
        static int Top => _setting >= 2 ? 0 : _setting == 1 ? 1 : 5;
        public static event System.Action Changed;

        static void Sync() { int q = SaveSystem.Data.Settings.Quality; if (q == _setting) return; _setting = q; _barred = -1; _cpu = false; _vain = 0; _was = 0; Set(Top); }
        static void Set(int rung) { _rung = Mathf.Clamp(rung, 0, Rungs.Length - 1); _sum = _n = _late = 0; _steady = 0; _hold = 1.5f; var urp = UniversalRenderPipeline.asset; if (urp != null) { urp.renderScale = Scale; } Changed?.Invoke(); }

        /// <summary>Called by the battlefield once a frame with the real time it took.</summary>
        internal static void Tick(float dt)
        {
            Sync(); if (Time.captureFramerate > 0 || Application.isBatchMode || dt <= 0 || dt > 0.3f) return; if (_hold > 0) { _hold -= dt; return; }     // a tab in the background or a loading hitch says nothing about the machine
            _sum += dt; _n++; if (_sum < 1) return; float ms = _sum / _n * 1000; _sum = _n = 0; double hz = Screen.currentResolution.refreshRateRatio.value; float want = 1000f / Mathf.Min(60, hz > 20 ? (float)hz : 60);
            if (ms > want * 1.16f)
            {
                _steady = 0; if (++_late < (ms > want * 1.6f ? 1 : 2)) return; _late = 0;
                // Twice fewer pixels and no quicker: the processor is the slow part. Give the sharpness back and save on numbers only.
                if (_was > 0 && _rung > 0 && Rungs[_rung].Scale < Rungs[_rung - 1].Scale) { _vain = ms > _was * 0.93f ? _vain + 1 : 0; _was = 0; if (_vain >= 2 && !_cpu) { _cpu = true; _barred = _rung; Set(5); return; } }
                if (_rung >= (_cpu ? 5 : Rungs.Length - 1)) return; _was = ms; _barred = _rung; Set(_rung + 1); return;
            }
            _late = 0; _steady += 1; if (_steady > 25 && _rung > Top && _rung - 1 > _barred) { _was = 0; if (_rung - 1 == Top) { _cpu = false; _vain = 0; } Set(_rung - 1); } else if (_steady > 240 && _barred >= 0) { _barred = -1; _steady = 0; }       // try again now and then: the slow spell may have been another program
        }
    }
}
