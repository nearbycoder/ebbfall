using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Can a person clear what the mission puts in the way? Stands a rig round every piece of scenery with a tag and holds down one button through the real mouse, pad or touch input,
    /// pointed at the thing as it is drawn. Nothing is scripted or aimed by the computer, so it finds what the autopilot cannot: guns that shoot over a drum, barrels that reach past a plate.
    ///   -mission m01 -stage 0 -probe junk,drum [-proberig kestrel,bulwark] [-probeslot 1|2] [-probehand mouse|pad|touch] [-probefor SECONDS]
    /// Logs one PROBE line for each try and an error for every thing that would not go.
    ///   -probeoff 6              a stick or a thumb that points that many degrees beside the thing, as they do
    ///   -probeglint 1            lit up as the mission lights what it asks for, which a stick and a thumb find more easily
    ///   -probefoe gun1,mines     the same for machines bolted to the ground, by tag, and for mines lying on the road. The stage has to put them there as it starts.
    ///   -probereach 1            instead of shooting: can each rig drive from where the squad starts to what the goals mark? [-probeto x,y;x,y] adds places,
    ///                            [-probegone tag,tag] takes that scenery away first, [-probemap FILE] draws it: white reached, red cut off, black too tight.
    /// </summary>
    public class Probe : MonoBehaviour
    {
        public static bool Wanted => UiArgs.Get("probe") != null || UiArgs.Get("probefoe") != null || UiArgs.Get("probereach") != null;
        public static void Begin() { var p = new GameObject("Probe").AddComponent<Probe>(); DontDestroyOnLoad(p.gameObject); p.StartCoroutine(p.Run()); if (UiArgs.Get("pick") == null) return; Autopilot.Enable(false); FindAnyObjectByType<Autopilot>().enabled = false; }      // the bot only lends its -pick, which road to take
        Mouse _ms; Keyboard _kb; Gamepad _gp; Touchscreen _ts; bool _touching; float _off;

        IEnumerator Run()
        {
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus; _kb = Keyboard.current ?? InputSystem.AddDevice<Keyboard>(); _ms = Mouse.current ?? InputSystem.AddDevice<Mouse>(); while (SquadController.I == null || SquadController.I.Active == null) yield return null; yield return null; yield return null;
            string hand = UiArgs.Get("probehand") ?? "mouse"; if (hand == "pad") _gp = InputSystem.AddDevice<Gamepad>(); if (hand == "touch") _ts = InputSystem.AddDevice<Touchscreen>(); _off = UiArgs.Get("probeoff") != null ? float.Parse(UiArgs.Get("probeoff"), CultureInfo.InvariantCulture) : 0; float patience = UiArgs.Get("probefor") != null ? float.Parse(UiArgs.Get("probefor"), CultureInfo.InvariantCulture) : 6; int slot = UiArgs.Get("probeslot") == "2" ? 2 : 1;
            if (UiArgs.Get("probereach") != null) { yield return Reach(); yield break; }
            // The mission would move things about: only its map is wanted.
            var foes = new List<(string Tag, string Id, Vector2 At, float Turn)>(); foreach (var tag in (UiArgs.Get("probefoe") ?? "").Split(',')) { foreach (var f in Unit.All) if (f.Tag == tag) foes.Add((tag, f.Def.Id, f.Pos, f.Heading)); if (tag == "mines") while (Battle.I.Shots.NearestMine(SquadController.I.Active.Pos, Team.Halyard, 999, out var m) && foes.Count < 40) { foes.Add((tag, null, m, 0)); Battle.I.Shots.ClearMine(m); } }
            MissionDirector.I.StopAllCoroutines(); foreach (var u in Unit.All.ToArray()) if (u.Tag != "squad") Destroy(u.gameObject); yield return null; var squad = SquadController.I; squad.InputEnabled = true; squad.ControlOverride = null; squad.SetOrder(SquadOrder.Hold); int bad = 0, all = 0; var sum = new StringBuilder(); var first = new Dictionary<string, (bool, (string Id, Vector2 Position, float Rotation)[])>();
            foreach (var rig in (UiArgs.Get("proberig") ?? "kestrel").Split(',')) foreach (var tag in (UiArgs.Get("probe") ?? "").Split(',', System.StringSplitOptions.RemoveEmptyEntries))
            {
                // As the map had them: the last rig has shot them all away.
                if (!first.TryGetValue(tag, out var was)) first[tag] = was = (World.I.Tagged(tag).Any(ShellDoor.Covers), World.I.Tagged(tag).Where(p => p.Hp > 0 && !p.Destroyed).Select(p => (p.Id, p.Position, p.Rotation)).ToArray()); var (door, things) = was; int ok = 0, n = 0; float worst = 0, best = 99; if (things.Length == 0) Debug.LogError("PROBE nothing that can be shot has the tag " + tag);
                foreach (var t in things) foreach (float dist in new[] { 0f, 3f, 6.5f, 11f }) foreach (int angle in new[] { 270, 215, 325, 180, 0, 90 })
                {
                    var target = Stand(things, tag, t.Position, door); var def = UnitCatalog.Get(rig); Vector2 d = Proj.Dir(angle), at = t.Position; float gap = def.Radius + dist + 0.05f; for (float k = 0; k < 8 && target.DistanceTo(at) < gap; k += 0.05f) at = t.Position + d * k * 2;
                    yield return null; yield return null; if (!World.I.Nav.IsWalkable(at, def.Move, def.Radius * 0.6f) || dist > 2 && !Perception.LineClear(at, Vector2.MoveTowards(target.Nearest(at), at, 1.2f))) continue;
                    foreach (var old in squad.Rigs.ToArray()) { old.Invulnerable = true; if (old.Def.Id != rig) old.Position = new Vector2(3, 3); } var u = squad.Rigs.FirstOrDefault(r => r.Def.Id == rig) ?? squad.AddRig(rig, at, 0); u.Invulnerable = true; squad.SetActive(u); u.Position = at; u.Velocity = Vector2.zero; u.Heading = u.TurretHeading = Proj.Heading(-d); CameraRig.I.SnapTo(at); yield return Frames(30); CameraRig.I.SnapTo(at); n++; all++;
                    float took = -1; for (float s = 0; s < patience; s += Time.deltaTime) { if (target == null || target.Destroyed) { took = s; break; } Hold(hand, slot, u, target.Position, target.Height * 0.5f); yield return null; } Let(hand); if (took < 0) { bad++; Debug.Log($"PROBE STUCK {rig} {hand} {tag} {t.Id} {t.Position} from {u.Position} gap {dist} angle {angle}: {target.Hp:0} left, turret {Mathf.DeltaAngle(u.GunHeading, Proj.Heading(target.Position - u.Position)):0} off, device {PlayerInput.Device}"); } else { ok++; worst = Mathf.Max(worst, took); best = Mathf.Min(best, took); if (took > patience * 0.5f) Debug.Log($"PROBE slow {rig} {hand} {tag} {t.Position} from {u.Position} gap {dist} angle {angle}: {took:0.0} s"); } yield return Frames(40);
                }
                string line = $"PROBE {rig} {hand} slot {slot} {tag}: {ok} of {n} cleared, slowest {worst:0.0} s, fastest {best:0.0} s"; Debug.Log(line); sum.Append(line.Substring(6)).Append(" | ");
            }
            foreach (var rig in (UiArgs.Get("proberig") ?? "kestrel").Split(',')) foreach (var lot in foes.GroupBy(f => f.Tag))
            {
                int ok = 0, n = 0; float worst = 0; foreach (var f in lot) foreach (float dist in new[] { 0.5f, 3f, 6.5f, 11f }) foreach (int angle in new[] { 270, 225, 315, 180, 0, 135, 45, 90 })
                {
                    var def = UnitCatalog.Get(rig); Vector2 d = Proj.Dir(angle), at = f.At + d * (def.Radius + 1.2f + dist); if (!World.I.Nav.IsWalkable(at, def.Move, def.Radius * 0.6f) || !Perception.LineClear(at, f.At)) continue;
                    foreach (var old in squad.Rigs.ToArray()) { old.Invulnerable = true; if (old.Def.Id != rig) old.Position = new Vector2(3, 3); } var u = squad.Rigs.FirstOrDefault(r => r.Def.Id == rig) ?? squad.AddRig(rig, at, 0); u.Invulnerable = true; squad.SetActive(u); u.Position = at; u.Velocity = Vector2.zero; u.Heading = u.TurretHeading = Proj.Heading(-d); CameraRig.I.SnapTo(at);
                    Unit foe = null; if (f.Id == null) Battle.PlaceMine(f.At, Team.Authority); else { foe = Unit.Spawn(f.Id, f.At, f.Turn, Team.Authority, "probed"); if (foe.Brain != null) { Destroy(foe.Brain); foe.Brain = null; } } bool Gone() => f.Id == null ? !Battle.I.Shots.NearestMine(f.At, Team.Halyard, 0.3f, out _) : foe == null || !foe.Alive; yield return Frames(60); CameraRig.I.SnapTo(u.Position); n++; all++;
                    float took = -1; for (float s = 0; s < patience; s += Time.deltaTime) { if (Gone()) { took = s; break; } Hold(hand, slot, u, f.At, f.Id == null ? 0.1f : 0.6f); yield return null; } Let(hand); if (took < 0) { bad++; float wall = -1; float len = (f.At - u.Pos).magnitude; for (float k = 1.4f; k < len - 1; k += 0.3f) { Vector2 q = Vector2.MoveTowards(u.Pos, f.At, k); if (Battle.I.Ground.Stops(q, Mathf.Lerp(World.I.Map.HeightAt(u.Pos), World.I.Map.HeightAt(f.At), k / len) + 0.65f)) { wall = k; break; } } Debug.Log($"PROBE STUCK {rig} {hand} {f.Tag} {f.Id ?? "mine"} {f.At} from {u.Position} gap {dist} angle {angle}: {(foe != null ? foe.Hp : 0):0} left, something in the way at {wall:0.0} of {len:0.0}"); if (foe != null) Destroy(foe.gameObject); else Battle.I.Shots.ClearMine(f.At); } else { ok++; worst = Mathf.Max(worst, took); } yield return Frames(40);
                }
                string line = $"PROBE {rig} {hand} slot {slot} {lot.Key}: {ok} of {n} cleared, slowest {worst:0.0} s"; Debug.Log(line); sum.Append(line.Substring(6)).Append(" | ");
            }
            if (bad > 0) Debug.LogError($"PROBE {bad} of {all} tries did nothing. {sum}"); else Debug.Log("PROBE all clear. " + sum); System.Console.WriteLine("DEVRESULT probe " + sum); Application.Quit(bad > 0 ? 2 : 0);
        }
        IEnumerator Reach()
        {
            Vector2 from = SquadController.I.Active.Pos; var to = new List<Vector2>(); foreach (var o in MissionDirector.I.Objectives) if (o.State == ObjectiveState.Active && o.Markers != null) to.AddRange(o.Markers()); foreach (var p in (UiArgs.Get("probeto") ?? "").Split(';', System.StringSplitOptions.RemoveEmptyEntries)) { var n = p.Split(','); to.Add(new Vector2(float.Parse(n[0], CultureInfo.InvariantCulture), float.Parse(n[1], CultureInfo.InvariantCulture))); }
            Lay.Gone((UiArgs.Get("probegone") ?? "").Split(',', System.StringSplitOptions.RemoveEmptyEntries)); yield return Frames(30); int bad = 0; var path = new List<Vector2>(); var nav = World.I.Nav; nav.NodeBudget = 1 << 20;
            foreach (var rig in (UiArgs.Get("proberig") ?? "kestrel,sandpiper,petrel,lamprey,bulwark,anvil").Split(',')) foreach (var at in to) { var d = UnitCatalog.Get(rig); bool ok = nav.FindPath(from, at, d.Move, d.Radius, path); if (!ok) bad++; float far = 0; for (int i = 0; i < path.Count; i++) far += Vector2.Distance(i == 0 ? from : path[i - 1], path[i]); Debug.Log($"PROBE reach {rig} ({d.Move}, {d.Radius:0.00}) {from:0.0} to {at:0.0}: " + (ok ? $"yes, {far:0} on the road, {Vector2.Distance(from, at):0} as the gull flies" : "NO, only to " + (path.Count > 0 ? path[path.Count - 1] : from).ToString("0.0"))); }
            // A picture of it: light where that rig can drive, dark where it fits but cannot get to, black where it does not fit.
            if (UiArgs.Get("probemap") != null) foreach (var rig in (UiArgs.Get("proberig") ?? "kestrel,bulwark").Split(',')) { var d = UnitCatalog.Get(rig); int w = World.I.Map.W, h = World.I.Map.H; var t = new Texture2D(w, h); for (int y = 0; y < h; y++) { for (int x = 0; x < w; x++) { var c = new Vector2(x + 0.5f, y + 0.5f); t.SetPixel(x, y, !nav.IsWalkable(c, d.Move, d.Radius) ? Color.black : nav.FindPath(from, c, d.Move, d.Radius, path) ? Color.white : Color.red); } if (y % 8 == 0) yield return null; } System.IO.File.WriteAllBytes(UiArgs.Get("probemap") + "_" + rig + ".png", t.EncodeToPNG()); }
            System.Console.WriteLine("DEVRESULT reach: " + bad + " places out of reach"); Application.Quit(bad > 0 ? 2 : 0);
        }

        /// <summary>Put back whatever the last try knocked down.</summary>
        static Prop Stand((string Id, Vector2 At, float Turn)[] things, string tag, Vector2 want, bool door)
        {
            foreach (var p in World.I.Tagged(tag).ToArray()) if (p.Destroyed) { World.I.Forget(p); Destroy(p.gameObject); } bool gone = false; foreach (var t in things) if (!World.I.Tagged(tag).Any(p => !p.Destroyed && (p.Position - t.At).sqrMagnitude < 0.01f)) { gone = true; World.I.SpawnProp(t.Id, t.At, t.Turn, tag); } if (gone && door) ShellDoor.Make(World.I.Tagged(tag), 2).Threshold = 45;
            if (!door) foreach (var p in World.I.Tagged(tag)) p.Hp = PropArt.Get(p.Id).Hp; if (UiArgs.Get("probeglint") != null) foreach (var p in World.I.Tagged(tag)) p.Beckon(); return World.I.Tagged(tag).First(p => (p.Position - want).sqrMagnitude < 0.01f);
        }
        static IEnumerator Frames(int n) { while (n-- > 0) yield return null; }

        /// <summary>Point at the middle of the thing as drawn, the way a person would, and press.</summary>
        void Hold(string hand, int slot, Unit u, Vector2 at, float high)
        {
            Vector2 seen = Proj.Lift(at, high), way = Proj.Dir(Proj.Heading(at - u.Position) + _off);
            if (hand == "mouse") { Vector2 px = CameraRig.I.Cam.WorldToScreenPoint(seen); var s = new MouseState { position = px, delta = px - _ms.position.ReadValue() }; InputSystem.QueueStateEvent(_ms, s.WithButton(slot == 2 ? MouseButton.Right : MouseButton.Left)); }
            else if (hand == "pad") InputSystem.QueueStateEvent(_gp, new GamepadState { rightStick = way, rightTrigger = slot == 1 ? 1 : 0, leftTrigger = slot == 2 ? 1 : 0 });
            else { Vector2 home = new Vector2(TouchInput.View.x * 0.82f, TouchInput.View.y * 0.45f), thumb = home + way * TouchInput.Ring * 1.1f; InputSystem.QueueStateEvent(_ts, new TouchState { touchId = 1, position = _touching ? thumb : home, startPosition = home, phase = _touching ? UnityEngine.InputSystem.TouchPhase.Moved : UnityEngine.InputSystem.TouchPhase.Began }); _touching = true; }
        }
        void Let(string hand)
        {
            if (hand == "mouse") InputSystem.QueueStateEvent(_ms, new MouseState { position = _ms.position.ReadValue() }); else if (hand == "pad") InputSystem.QueueStateEvent(_gp, new GamepadState()); else { InputSystem.QueueStateEvent(_ts, new TouchState { touchId = 1, position = new Vector2(TouchInput.View.x * 0.82f, TouchInput.View.y * 0.45f), phase = UnityEngine.InputSystem.TouchPhase.Ended }); _touching = false; }
        }
    }
}
