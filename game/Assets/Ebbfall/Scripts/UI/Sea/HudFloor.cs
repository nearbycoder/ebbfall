using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>What wants to be read, least urgent first.</summary>
    public enum HudVoice { Name, Extra, Notice, Job, Alert, Bell, Boss, Title }

    /// <summary>
    /// Only one thing on screen speaks at a time. Everything with words asks for the floor; the most urgent goes first, the rest wait, and what has waited too
    /// long to matter is dropped. The radio is one of the speakers: MissionDirector holds its next line for a moment while Waits is true.
    /// </summary>
    public sealed class HudFloor
    {
        sealed class Say { public HudVoice Kind; public object Key; public float Hold, Age, Life; public Action Start, End; }
        const float Breath = 0.28f; readonly List<Say> _wait = new List<Say>(); Say _now; float _left, _gap;
        /// <summary>Somebody is being read right now.</summary>
        public bool Busy => _now != null;
        public HudVoice? Now => _now?.Kind;
        /// <summary>The radio should let this one finish first.</summary>
        public bool Waits { get { if (_now != null && _now.Kind > HudVoice.Name) return true; for (int i = 0; i < _wait.Count; i++) if (_wait[i].Kind >= HudVoice.Job) return true; return false; } }

        /// <param name="hold">Seconds it needs to be read.</param>
        /// <param name="life">Seconds it is worth waiting for, or it is dropped unsaid.</param>
        public void Ask(HudVoice kind, object key, float hold, Action start, Action end, float life = 8)
        {
            for (int i = _wait.Count - 1; i >= 0; i--) if (Equals(_wait[i].Key, key)) _wait.RemoveAt(i); if (_now != null && Equals(_now.Key, key)) { start(); _left = Mathf.Max(_left, hold); return; }
            _wait.Add(new Say { Kind = kind, Key = key, Hold = hold, Life = life, Start = start, End = end }); if (_now != null && kind >= HudVoice.Bell && _now.Kind < HudVoice.Alert) Stop();
        }
        public void Drop(object key) { for (int i = _wait.Count - 1; i >= 0; i--) if (Equals(_wait[i].Key, key)) _wait.RemoveAt(i); if (_now != null && Equals(_now.Key, key)) Stop(); }
        public void Clear() { _wait.Clear(); if (_now != null) Stop(); _gap = 0; }
        void Stop() { var s = _now; _now = null; _gap = Breath; s.End?.Invoke(); }

        /// <param name="radio">A voice is on the air: nobody else starts.</param>
        public void Tick(float dt, bool radio)
        {
            if (_now != null) { _left -= dt; if (_left <= 0 || radio && _now.Kind == HudVoice.Name) Stop(); return; }
            for (int i = _wait.Count - 1; i >= 0; i--) if ((_wait[i].Age += dt) > _wait[i].Life) _wait.RemoveAt(i);
            _gap -= dt; if (radio || _gap > 0 || _wait.Count == 0) return; int best = 0; for (int i = 1; i < _wait.Count; i++) if (_wait[i].Kind > _wait[best].Kind) best = i;
            _now = _wait[best]; _wait.RemoveAt(best); _left = _now.Hold; _now.Start?.Invoke();
        }
    }
}
