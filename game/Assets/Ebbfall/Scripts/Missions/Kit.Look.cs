using System.Collections;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>Gentle camera work that never takes the wheel away. Both give the camera back by themselves.</summary>
    public static class Look
    {
        static int _ticket;
        /// <summary>For a few seconds frame the rig and something worth seeing together. `mix` 0 is the rig, 1 the sight. The player keeps driving.</summary>
        public static IEnumerator Toward(Vector2 sight, float mix, float size, float seconds)
        {
            int mine = ++_ticket; var cam = CameraRig.I; for (float t = 0; t < seconds && cam != null; t += Time.deltaTime)
            {
                var u = SquadController.I != null ? SquadController.I.Active : null; if (u == null) break; if (mine != _ticket) yield break; float ease = Mathf.SmoothStep(0, 1, Mathf.Min(t / 1.2f, (seconds - t) / 1.2f)); cam.Focus = Vector2.Lerp(u.Position, sight, mix * ease); cam.FocusSize = Mathf.Lerp(cam.BaseSize, size, ease); yield return null;
            }
            if (cam != null) { cam.Focus = null; cam.FocusSize = 0; }
        }
        /// <summary>Opening shot: the camera waits at `frame` while the rig drives itself along `line`, then hands over. Skipped on a retry.</summary>
        public static IEnumerator DriveIn(Unit u, Vector2[] line, Vector2 frame, float size, float throttle = 0.8f)
        {
            var s = SquadController.I; var cam = CameraRig.I; if (s == null || u == null || cam == null) yield break; _ticket++; s.InputEnabled = false; cam.Focus = frame; cam.FocusSize = size; cam.SnapTo(frame); int i = 0; var bot = s.ControlOverride;
            s.ControlOverride = x => { Vector2 to = i < line.Length ? line[i] - x.Position : Vector2.zero; return new UnitControl { Move = to.normalized * throttle, HasAim = true, AimPoint = x.Position + x.Forward * 10 }; };
            for (float t = 0; i < line.Length && t < 9; t += Time.deltaTime) { if (u == null || !u.Alive) break; if ((line[i] - u.Position).sqrMagnitude < 2.5f) i++; yield return null; }
            if (s == null) yield break; s.ControlOverride = bot; PlayerInput.Flush(); s.InputEnabled = true; if (cam != null) { cam.Focus = null; cam.FocusSize = 0; }
        }
    }
}
