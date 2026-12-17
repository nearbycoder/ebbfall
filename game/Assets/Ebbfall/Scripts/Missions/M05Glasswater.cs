using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// A night infiltration. Light is danger and dark is safe: beams show exactly what they can see, reeds and wrecks break them,
    /// and being caught turns into a chase that the dark ends again. One rig crosses the water, the other goes round.
    /// </summary>
    public partial class M05Glasswater : MissionScript
    {
        public override IEnumerator[] Stages() => new[] { Shore(), Water(), Gate(), Charts(), Run() };
        public override float StartHeading(int stage) => stage == 0 ? 180 : stage == 4 ? 300 : 90;
        int _stage; bool _cut, _aboard; Lamps _l; Night _night; readonly List<SearchlightBrain> _south = new List<SearchlightBrain>(), _round = new List<SearchlightBrain>(); static bool _wasCut, _wasQuiet;
        public override string Pack(int stage) => (_wasCut ? "cut" : "lit") + (_wasQuiet ? " quiet" : " heard"); public override void Unpack(int stage, string notes) { _wasCut = notes.Contains("cut"); _wasQuiet = notes.Contains("quiet"); }
        Unit Rig(string id) { foreach (var r in Squad.Rigs) if (r.Def.Id == id) return r; return null; }
        /// <summary>The boat: the rig that floats, or whatever is left.</summary>
        Unit Boat { get { foreach (var r in Squad.Rigs) if (r.Def.Move == MoveKind.Hover || r.IsAir) return r; return Squad.Active; } }
        bool Afloat { get { foreach (var r in Squad.Rigs) if (r.Def.Move == MoveKind.Hover || r.IsAir) return true; return false; } }
        Unit Car { get { foreach (var r in Squad.Rigs) if (r.Def.Move != MoveKind.Hover && !r.IsAir) return r; return Squad.Active; } }

        public override void Prepare(int stage)
        {
            World.Nav.NodeBudget = 40000; _stage = stage; if (stage == 0) { _wasCut = false; _wasQuiet = true; } if (stage > 0 && MissionDirector.I.Elapsed < 1) { _wasQuiet = true; _wasCut = false; }
            _night = World.gameObject.AddComponent<Night>(); _night.M = this; Perception.ForceStealth = true; Perception.AlarmCalmTime = Balance.Level == Difficulty.Calm ? 8 : Balance.Level == Difficulty.Squall ? 14 : 11; Light();
            // South shore: three towers fed by one substation.
            _south.Add(Tower("south", V(89.5f, 26.5f), 268, 46, 17, 1, 16)); _south.Add(Tower("south", V(70, 26.4f), 60, 360, 27, -1, 17)); _south.Add(Tower("south", V(52, 25.6f), 262, 46, 17, 1, 16));
            Sites.Here.Wires(new[] { Substation + V(1.5f, 1), V(89.5f, 26.5f) }, 4.2f, null, 0.35f); Sites.Here.Wires(new[] { Substation + V(-1.5f, 1), V(70, 26.4f), V(52, 25.6f) }, 4.2f, null, 0.35f);
            foreach (var s in World.Tagged("sub")) s.OnDestroyed += _ => { if (!_cut) { Cut(false); Perception.RaiseAlarm(Substation); } };
            if (_wasCut) Cut(true); else if (stage < 4) { var h = Hook.At(Substation + V(0, -4.4f), 2.8f, 3.2f, _ => Cut(false)); h.Cable(Substation + V(-0.6f, -1.6f), 1); }
            // West shore and the yard.
            Tower("west", V(25.4f, 63), 205, 50, 18, 1, 15); Tower("west", V(8.8f, 54), 5, 46, 17, -1, 15); Tower("west", V(35.4f, 79.4f), 155, 44, 17, 1, 14); Tower("yard", V(71, 92), 218, 40, 15, 1, 16);
            // Round the lake.
            _round.Add(Tower("lake", V(107.4f, 49), 180, 42, 13, 1, 14)); _round.Add(Tower("lake", V(106.6f, 75), 214, 34, 13, -1, 15)); _round.Add(Tower("lake", V(49.5f, 81.4f), 262, 44, 13, 1, 13)); _round.Add(Tower("lake", V(81, 81.4f), 278, 44, 13, -1, 13));
            if (stage < 2) Patrol("bailiff", "sub", V(73, 17), V(86, 17)); if (stage < 4) { Patrol("bailiff", "west", V(19.5f, 42), V(19, 53), V(20.5f, 61.5f), V(19, 53)); Patrol("bailiff", "yard", V(49, 91), V(62.5f, 92), V(66, 87.5f), V(50, 85.8f)); Patrol("usher", "lake", V(50, 72), V(37.5f, 69), V(36, 54), V(48, 47), V(57, 47), V(48, 52)); Patrol("usher", "lake", V(88, 74), V(103, 70), V(102, 54), V(88, 48), V(82, 52)); }
            if (stage > 2) Slide(1); Lay.Salvage(stage, V(110, 30), 45); Lay.Salvage(stage, V(8.6f, 73.4f), 50); Lay.Salvage(stage, V(79.4f, 91.4f), 60); Lay.Salvage(stage, V(36.4f, 36), 35); Lay.Salvage(stage, V(99.6f, 62), 45); Lay.Salvage(stage, V(95.4f, 24), 35);
            if (stage < 3 || _wasQuiet) { Goal("quiet", "Raise no alarm before the dome", () => new Vector2[0], 0, true); if (stage > 2) Complete("quiet"); else if (!_wasQuiet) FailGoal("quiet"); }
            else { Goal("quiet", "Raise no alarm before the dome", () => new Vector2[0], 0, true); FailGoal("quiet"); }
        }
        SearchlightBrain Tower(string tag, Vector2 at, float heading, float arc, float speed, int dir, float reach) { var u = Enemy("ledger", at, heading, tag); var b = (SearchlightBrain)u.Brain; b.Sweep(heading, arc, speed, -dir * 0.6f, dir).Reach = reach; return b; }
        void Patrol(string id, string tag, params Vector2[] way) { var u = Enemy(id, World.Nav.NearestWalkable(way[0], UnitCatalog.Get(id).Move, UnitCatalog.Get(id).Radius), 90, tag); u.Brain.SetOrder(Order.Patrol(way)); }

        /// <summary>The station at night: teal gauge lights, the glow of the dome on the water, and stars lying on the lake.</summary>
        void Light()
        {
            _l = Lamps.Here; for (int i = 0; i < 22; i++) { float a = i * 360f / 22; Vector2 p = V(67, 58.6f) + new Vector2(Mathf.Cos(a * Mathf.Deg2Rad) * 14.6f, Mathf.Sin(a * Mathf.Deg2Rad) * 8.8f); if (World.Map.DepthAt(p) > 0.05f) _l.Bulb(p, 0.5f, "isle", Lamps.Tide, 0.9f); }
            _l.Bulb(V(55.6f, 53.8f), 1, "isle", Lamps.Oil); _l.Bulb(V(81, 89), 8.6f, "isle", Lamps.Red, 1.2f, true).Bulb(V(78.2f, 57.2f), 3.4f, "isle", Lamps.Red, 0.9f, true);
            _l.Glow(Dome + V(0, 1), 15, 0.95f, "isle", new Color(0.32f, 1, 0.82f)).Glow(V(72, 56), 9, 0.4f, "isle", new Color(0.6f, 0.8f, 1)); var rng = new System.Random(5); float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            for (int i = 0; i < 130; i++) { var p = V(R(26, 104), R(34, 80)); if (World.Map.DepthAt(p) > 0.3f) _l.Bulb(p, 0, "stars", i % 5 == 0 ? Lamps.Paraffin : Lamps.Cold, R(0.14f, 0.3f)); }
            _l.Light(null, Dome, 0); var sheen = Proc.Renderer("sheen", World.transform, Proc.Glow, Proc.Additive, Layers.Decal, 40); sheen.transform.position = Dome + V(0.5f, -9.5f); sheen.transform.localScale = new Vector3(17, 15, 1); sheen.color = new Color(0.2f, 0.9f, 0.72f, 0.11f); _night.Sheen = sheen;
        }

        /// <summary>The substation goes quiet and the dark runs down the cables, tower by tower.</summary>
        void Cut(bool quiet)
        {
            _cut = _wasCut = true; foreach (var s in World.Tagged("sub")) if (!s.Destroyed) s.SetState("off"); if (quiet) { foreach (var b in _south) b.Dark = true; return; }
            AudioDirector.Play("impact_arc", Substation); AudioDirector.Play("ability_dig_in", Substation, 0.8f); Fx.Play("impact_arc", Substation, 0, 2, 1.4f); Fx.Light(Substation, new Color(0.55f, 0.85f, 1), 14, 2, 0.3f, 2); Run(Failing()); Chatter("jory", "Lights out. Somebody's having a worse night than us.");
        }
        IEnumerator Failing() { for (int i = 0; i < _south.Count; i++) { yield return Wait(0.5f); var b = _south[i == 0 ? 1 : i == 1 ? 0 : 2]; if (b == null) continue; b.Dark = true; Fx.Play("sparks", b.Unit.Position, 0, 0.8f, 3); AudioDirector.Play("impact_arc", b.Unit.Position, 0.7f); } }

        void Slide(float k) { var g = World.Tagged("gate"); if (g.Count < 2) return; g[0].MoveTo(V(62 - 4 * k, 84), k >= 1); g[1].MoveTo(V(66 + 4 * k, 84), k >= 1); }
        IEnumerator OpenGate()
        {
            AudioDirector.Play("horn", V(64, 84), 0.5f); for (float t = 0; t < 2.6f; t += Time.deltaTime) { float k = Mathf.SmoothStep(0, 1, t / 2.6f); Slide(k * 0.999f); if (Random.value < 0.15f) Fx.Play("sparks", V(Random.value < 0.5f ? 64 - 4 * k : 64 + 4 * k, 84), 0, 0.6f, 0.3f); yield return null; }
            Slide(1); AudioDirector.Play("ram", V(64, 84), 0.6f); Fx.Shake(0.15f, V(64, 84)); _night.DomeOpen = true;
        }

        // ---- being seen ----
        static readonly Vector2[] LandPosts = { V(112, 12), V(112, 31), V(38, 90), V(17, 33), V(63, 92), V(16, 70), V(30, 22) }, LakePosts = { V(31, 62), V(102, 58), V(80, 77), V(52, 76), V(86, 40), V(58, 38), V(44, 44) }; readonly List<Unit> _hunters = new List<Unit>(); int _alarms;
        internal void Alarm(bool on)
        {
            if (_stage == 4 || Director.Over) return; if (on)
            {
                _alarms++; if (!_aboard) { _wasQuiet = false; FailGoal("quiet"); } if (_alarms == 1) Cue("jory", "They've seen us! Get out of the light!", "oda", "Break away and go dark. They've never had any patience."); else if (_alarms == 3) Aside("dispatch", "Attention. Somebody is out there again. Please stop."); Run(Hunt());
            }
            else { foreach (var u in _hunters) if (u != null && u.Alive) { Waves.Here.AddSide("home" + _hunters.IndexOf(u), V(-9, -9), V(0, 0), new Vector2[0], u.Brain.Home); u.Brain.SetOrder(Order.Retreat(Post(u.Position, u.Def.Move == MoveKind.Hover))); } if (_alarms == 1) Aside("jory", "They've lost us. I think they've actually lost us."); }
        }
        internal IEnumerator Flare(Unit by)
        {
            Vector2 at = by.Position; var dot = Proc.Renderer("flare", World.transform, Proc.Glow, Proc.Additive, Layers.Overlay, 50); dot.color = new Color(1, 0.3f, 0.16f, 0.9f); AudioDirector.Play("fire_rocket", at, 0.8f); Fx.Play("flash_medium", at, 90); Fx.Light(at, new Color(1, 0.3f, 0.15f), 7, 1.4f, 0.2f, 1); var glow = new GameObject("flare light").AddComponent<UnityEngine.Rendering.Universal.Light2D>(); glow.transform.SetParent(World.transform, false); glow.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point; glow.color = new Color(1, 0.32f, 0.2f); glow.pointLightOuterRadius = 20; glow.pointLightInnerRadius = 2; glow.falloffIntensity = 0.6f; glow.shadowsEnabled = false; glow.transform.position = at; glow.intensity = 0;
            for (float t = 0; t < 11; t += Time.deltaTime) { float up = Mathf.Min(t, 1.1f) / 1.1f, h = 13 * (1 - (1 - up) * (1 - up)) - Mathf.Max(0, t - 1.1f) * 0.9f, k = Mathf.Clamp01((11 - t) / 3); Vector2 p = at + new Vector2(Mathf.Sin(t * 0.7f) * 0.8f, 0); dot.transform.position = Proj.Lift(p, Mathf.Max(0, h)); dot.transform.localScale = Vector3.one * (up < 1 ? 1.2f : 3.4f) * (0.9f + 0.2f * Random.value) * Mathf.Max(0.3f, k); glow.intensity = (up < 1 ? 0.25f : 1.25f) * k * (0.9f + 0.1f * Random.value); glow.transform.position = p; yield return null; }
            Object.Destroy(dot.gameObject); Object.Destroy(glow.gameObject);
        }
        IEnumerator Hunt()
        {
            yield return Wait(1.6f); var a = Squad.Active; if (a == null || !Perception.AlarmOn) yield break; _hunters.RemoveAll(u => u == null || !u.Alive); int most = Balance.Level == Difficulty.Calm ? 1 : Balance.Level == Difficulty.Squall ? 4 : 2; bool wet = World.Map.DepthAt(a.Position) > 0.35f; int n = Mathf.Min(wet ? 1 : 2, most - _hunters.Count);
            for (int i = 0; i < n; i++) { var u = Enemy(wet ? "usher" : "bailiff", Post(a.Position, wet) + Random.insideUnitCircle * 2, 0, "hunter"); u.Brain.SetOrder(Order.AttackMove(Perception.AlarmPoint)); _hunters.Add(u); yield return Wait(0.8f); }
            yield return Wait(Balance.Level == Difficulty.Squall ? 13 : 20); if (Perception.AlarmOn && _stage < 4) { foreach (var u in _hunters) if (u != null && u.Alive) u.Brain.SetOrder(Order.AttackMove(Perception.AlarmPoint)); Run(Hunt()); }
        }
        /// <summary>The closest place out of sight that machines of this kind can come from.</summary>
        static Vector2 Post(Vector2 near, bool wet) { var l = wet ? LakePosts : LandPosts; Vector2 best = l[0]; float bd = 1e9f; foreach (var p in l) { float d = (p - near).magnitude; if (d < 20 || Waves.Seen(p, 3)) continue; if (d < bd) { bd = d; best = p; } } return best; }

        public override void Tick() {  if (Perception.ForceStealth != true && _stage < 4) Perception.ForceStealth = true; }
        /// <summary>Rigs nobody drives stay where they were left, lights down.</summary>
        void Park(Unit u, Vector2 at) { if (u != null && u.Brain != null) u.Brain.SetOrder(Order.MoveTo(at)); }
        internal void Switched(Unit now) { if (_stage == 0) return; foreach (var r in Squad.Rigs) if (r != now) Park(r, r.Position); }
        void Put(Unit u, Vector2 at, float heading) { if (u == null) return; u.Position = at; u.Heading = u.TurretHeading = heading; u.Velocity = default; }

        // ---- the stages ----
        IEnumerator Shore()
        {
            if (Car != null && Squad.Active != Car) Squad.SetActive(Car); Goal("shore", "Slip past the searchlights", At("landing")); Chatter("oda", "No shooting if you can help it. Light is trouble. Dark is yours."); yield return Wait(5);
            float t = 0; bool bed = false, hum = false; while (!SquadIn("landing"))
            {
                t += Time.deltaTime; if (!bed && _night.InBed(Squad.Active)) { bed = true; if (!Perception.AlarmOn) Chatter("jory", "They can't see us in the reeds. I can't see us in the reeds."); }
                if (!hum && !_cut && Squad.Active != null && (Squad.Active.Position - Substation).sqrMagnitude < 15 * 15) { hum = true; if (Director.CurrentLine == null) Chatter("oda", "That hum is their generator. Follow the cables. Three towers, one switch."); } yield return null;
            }
            Complete("shore"); if (Perception.AlarmOn) { Goal("dark", "Lie in the reeds until they lose you", Reeds); while (Perception.AlarmOn && t < 400) { t += Time.deltaTime; yield return null; } Complete("dark"); } Checkpoint(1, "The landing");
        }
        IEnumerable<Vector2> Reeds()
        {
            var a = Squad.Active; if (a == null) yield break; Vector3 best = Beds[0]; float bd = 1e9f; foreach (var b in Beds) { float d = ((Vector2)b - a.Position).sqrMagnitude; if (d < bd) { bd = d; best = b; } } yield return best;
        }
        IEnumerator Water()
        {
            _stage = 1; var car = Car; if (!Afloat) yield break; var boat = Boat; if (Squad.Active != boat) Squad.SetActive(boat); if (car != boat) Park(car, V(33.4f, 28.4f)); Goal("cross", "Take the " + boat.Def.Name + " across the water", At("isle"));
            Run(Look.Toward(Dome, 0.45f, 15, 6)); yield return Wait(0.5f); if (!Perception.AlarmOn) Aside("jory", "It's so still. You could walk on it.", "oda", "Don't.");   // the crossing takes seven seconds: room for one joke
            yield return Until(() => !Afloat || SquadIn("isle")); Complete("cross"); Checkpoint(2, "The islet");
        }
        IEnumerator Gate()
        {
            _stage = 2; var h = Hook.At(Winch, 2.8f, 3.4f); h.Cable(V(57.6f, 88.6f), 1.2f); var boat = Boat; var car = Car; if (boat != null && car != null && boat != car && (boat.Position - V(61.4f, 53.6f)).magnitude > 12) Put(boat, V(61.4f, 53.8f), 80); foreach (var r in Squad.Rigs) if (r != Squad.Active) Park(r, r.Position);
            // She explains through the door first; then the picture goes to the rig that has to do it, and the job with it.
            yield return Say("ilse", "Don't knock, there's a guard. My door is on the same circuit as the causeway gate. The winch is in the yard."); Goal("gate", "Open the causeway gate from the yard", At("winch")); if (car != boat && car != null && car.Alive) { Squad.SetActive(car); Chatter("jory", "Going round. Nobody look at me."); } yield return h.Wait();
            Complete("gate"); Cue("jory", "That's the front door open. All of it."); yield return OpenGate(); Goal("dome", "Meet Dr Quennell at the dome", At("isle")); var who = People.Here.Add(V(63.4f, 56.4f), People.Crewman, 270); who.Waving = true;
            yield return Until(() => SquadIn("isle")); Complete("dome"); Vector2 seat = Squad.Active.Position; People.Here.Walk(who, p => People.Here.Remove(p), Vector2.MoveTowards(seat, who.At, 1.4f)); _aboard = true; if (_wasQuiet) Complete("quiet"); yield return Say("ilse", "You're Halyard? You're smaller than your fines suggest."); Checkpoint(3, "The tide charts");
        }
        IEnumerator Charts()
        {
            _stage = 3; _aboard = true; _night.DomeOpen = true; var boat = Boat; var car = Car; if (boat != car && Squad.Active != null && (boat.Position - car.Position).magnitude > 20) Put(boat == Squad.Active ? car : boat, V(59.6f, 55), 90); foreach (var r in Squad.Rigs) if (r != Squad.Active) Park(r, r.Position);
            Chatter("ilse", "I'm not leaving without the tide charts. Two huts. Twice a day for forty-one years, I won't have them get damp."); int n = 0;
            var a = Hook.At(World.Zone("tidehut").Center, 2.8f, 3); var b = Hook.At(World.Zone("gauge").Center, 2.8f, 3); a.Cable(TideHut + V(-0.4f, 1.6f), 0.8f); b.Cable(Gauge + V(0, 1.8f), 0.8f); Goal("charts", "Recover the tide charts", () => Hooks(a, b), 2);   // east hut first, so the second one is as far from the way out as it can be
            while (n < 2)
            {
                int d = (a.Done ? 1 : 0) + (b.Done ? 1 : 0); if (d != n) { n = d; Progress("charts", n); if (n == 1) { Chatter("ilse", "Careful. That one's the winter of the long surge."); Run(Quietly()); } } yield return null;
            }
            yield return Say("ilse", "That's all of them. Now I'd like to leave very quickly."); Checkpoint(4, "Out");
        }
        static IEnumerable<Vector2> Hooks(Hook a, Hook b) { if (!a.Done) yield return a.Position; else if (!b.Done) yield return b.Position; }
        /// <summary>She waits until the rig is under way again and nobody is shooting.</summary>
        IEnumerator Quietly()
        {
            yield return Wait(4); float t = 0; while (t < 1.5f) { t = Perception.AlarmOn || Director.CurrentLine != null ? 0 : t + Time.deltaTime; yield return null; } if (_stage != 3) yield break;
            yield return Say("ilse", "It didn't drain. They closed the Gates. Forty-one years ago, on a Tuesday, with a vote."); yield return Wait(0.7f); yield return Say("jory", "Who voted?"); yield return Wait(0.5f); yield return Say("ilse", "It was minuted.");
        }

        IEnumerator Run()
        {
            _stage = 4; _aboard = _night.DomeOpen = true; _hunters.RemoveAll(u => u == null || !u.Alive); Perception.AlarmCalmTime = 1e5f; float whole = Balance.Level == Difficulty.Squall ? 0.88f : 1;
            foreach (var r in Squad.Rigs) if (r.Hp01 < whole - 0.05f) { r.Heal(r.MaxHp * whole - r.Hp); if (r == Squad.Active) Fx.Play("sparks", r.Position, 90, 1.2f, 0.8f); } yield return Wait(0.4f); if (Squad.Active == null) yield break; if (Boat != Squad.Active && World.Nav != null && (Boat.Position - Squad.Active.Position).magnitude < 16) Squad.SetActive(Boat);
            Chatter("dispatch", "Good evening! A registered hydrologist has left her post. All lamps, please."); yield return Wait(1.2f); if (Squad.Active == null) yield break; AudioDirector.PlayUi("alarm"); Perception.ForceStealth = false; Perception.RaiseAlarm(Squad.Active.Position, 300); Goal("out", "Get Dr Quennell out", At("out")); if (!Afloat) Chatter("oda", "No boat, so it's the long way. Over the causeway and round the west shore.");
            System.Func<Vector2?> us = () => Squad != null && Squad.Active != null ? Squad.Active.Position : (Vector2?)null; foreach (var u in Unit.All) if (u.Brain is SearchlightBrain s && !s.Dark) { s.Track = us; s.Reach = 38; }
            foreach (var r in Squad.Rigs) if (r != Squad.Active) Park(r, Out); int wave = 0, more = Balance.Level == Difficulty.Calm ? 0 : Balance.Level == Difficulty.Squall ? 2 : 1; float shells = 3.5f, next = 2; bool cover = false, thanked = false; float t = 0;
            while (!SquadIn("out"))
            {
                float dt = Time.deltaTime; t += dt; var a = Squad.Active; if (a == null) { yield return null; continue; } bool wet = World.Map.DepthAt(a.Position) > 0.35f; float left = (a.Position - Out).magnitude;
                if ((shells -= dt) <= 0) { shells = Balance.Level == Difficulty.Calm ? 6 : Balance.Level == Difficulty.Squall ? 3.6f : 5.4f; Vector2 at = a.Position + a.Velocity * 1.9f + Random.insideUnitCircle * 3.5f; Battle.Barrage(at, Team.Authority, 2 + more, 3.6f, 1.5f); }
                if ((next -= dt) <= 0 && wave < 5 && left > 24) { next = 7; Chase(wave++, wet, more); } if (!thanked && t > 9) { thanked = true; Chatter("ilse", "Is it always like this?"); Chatter("jory", "No. Usually there's a boat in the way."); }
                if (!cover && left < 27) { cover = true; Chatter("oda", "I see you. Heads down."); Vector2 back = (a.Position - Out).normalized; Battle.Barrage(a.Position + back * 9, Team.Halyard, 5, 5, 1.1f, 0); Run(Cover(back)); }
                yield return null;
            }
            Complete("out"); foreach (var u in Unit.All) { if (u.Team == Team.Authority) { u.HoldFire = true; if (u.Brain is SearchlightBrain s) { s.Track = null; s.Reach = 15; } else u.Brain?.SetOrder(Order.Retreat(u.Brain.Home)); } if (u.Tag == "squad") u.Invulnerable = true; } Perception.StandDown();
            // The rigs roll to a stop side by side in the middle of the picture, and the lamps lose them.
            var cam = CameraRig.I; var bot = Squad.ControlOverride; Squad.InputEnabled = false; PlayerInput.Flush(); if (cam != null) { cam.Focus = Out + V(-2, 0.5f); cam.FocusSize = 9.5f; } foreach (var r in Squad.Rigs) if (r != Squad.Active) Park(r, Out + V(1.8f, 4.4f));
            Squad.ControlOverride = u => { Vector2 d = Out + V(-1.4f, 1.6f) - u.Position; return new UnitControl { Move = d.sqrMagnitude > 1.4f ? d.normalized * Mathf.Min(0.7f, d.magnitude * 0.3f) : Vector2.zero, HasAim = true, AimPoint = u.Position + u.Forward * 10 }; };
            yield return Wait(0.6f); yield return Say("oda", "Welcome aboard, Doctor. There's soup."); yield return Wait(0.8f); Squad.ControlOverride = bot; Squad.InputEnabled = true;
        }
        IEnumerator Cover(Vector2 back) { for (int i = 0; i < 3; i++) { yield return Wait(1.7f); if (Squad.Active == null) yield break; var foe = Unit.Nearest(Squad.Active.Position, 24, u => u.Team == Team.Authority && !u.IsAir && u.Def.Move != MoveKind.Static); Battle.Barrage(foe != null ? foe.Position + foe.Velocity : Squad.Active.Position + back * 11, Team.Halyard, 4, 4, 0.9f, 0); } }
        void Chase(int wave, bool wet, int more)
        {
            var a = Squad.Active; if (wave == 2) { for (int i = 0; i < 2 + more; i++) { var d = Enemy("notary", Post(a.Position, true) + Random.insideUnitCircle * 3, 0, "hunter"); d.Brain.SetOrder(Order.Attack(a)); } return; }
            int n = wave == 0 ? 2 : 1 + (more > 1 ? 1 : 0); for (int i = 0; i < n; i++) { var u = Enemy(wet ? "usher" : "bailiff", World.Nav.NearestWalkable(Post(a.Position, wet) + Random.insideUnitCircle * 2.5f, wet ? MoveKind.Hover : MoveKind.Wheeled, 1.2f), 0, "hunter"); u.Brain.SetOrder(Order.Attack(a)); }
        }

        /// <summary>Who can be seen, hour by hour: reeds, lamps, hooded headlights. Also the only listener, so nothing outlives the mission.</summary>
        [DefaultExecutionOrder(600)]
        class Night : MonoBehaviour
        {
            public M05Glasswater M; public SpriteRenderer Sheen; public bool DomeOpen; readonly Dictionary<Unit, float> _in = new Dictionary<Unit, float>(); readonly Dictionary<Unit, UnityEngine.Rendering.Universal.Light2D> _head = new Dictionary<Unit, UnityEngine.Rendering.Universal.Light2D>(); readonly Dictionary<Unit, SpriteRenderer> _shade = new Dictionary<Unit, SpriteRenderer>(); List<Prop> _posts; float _glow; float _told; Unit _teller; UnityEngine.Rendering.Universal.Light2D _moon;
            void Awake() { GameEvents.AlarmChanged += Changed; GameEvents.ActiveRigChanged += Swapped; }
            void OnDestroy() { GameEvents.AlarmChanged -= Changed; GameEvents.ActiveRigChanged -= Swapped; }
            void Changed(bool on) => M.Alarm(on); void Swapped(Unit u) => M.Switched(u);
            public bool InBed(Unit u) { if (u == null) return false; Vector2 p = u.Position; foreach (var b in Beds) if ((p - (Vector2)b).sqrMagnitude < b.z * b.z) return true; return false; }
            void Update()
            {
                var s = SquadController.I; if (s == null || World.I == null) return; float dt = Time.deltaTime, now = Time.time; bool alarm = Perception.AlarmOn; if (_posts == null) { _posts = new List<Prop>(); _posts.AddRange(World.I.Tagged("cause")); _posts.AddRange(World.I.Tagged("isle")); _posts.AddRange(World.I.Tagged("yardlamp")); }
                for (int i = 0; i < s.Rigs.Count; i++)
                {
                    var r = s.Rigs[i]; bool mine = r == s.Active, bed = InBed(r); _in.TryGetValue(r, out float t); bool was = t > 0; t = bed && now - r.LastFiredAt > 2 && now - r.LastHitAt > 1 ? t + dt : 0; _in[r] = t; bool hid = t > (alarm ? 1.3f : 0.12f); if (mine && bed && !was && t > 0) { Fx.Play("track_dust", r.Position, r.Heading, 1.2f); AudioDirector.Play("bump", r.Position, 0.35f); }
                    r.Untargetable = hid || !mine && (!alarm || s.Active == null || (r.Position - s.Active.Position).sqrMagnitude > 196);
                    // Standing lamps give you away too.
                    if (mine && !hid) foreach (var p in _posts) { if (p == null || p.State == "off") continue; bool flood = p.Id == "auth_floodlight"; Vector2 d = r.Position - p.Position; float m = d.sqrMagnitude; if (flood ? m < 121 && Vector2.Angle(d, Vector2.down) < 26 : m < 14) { r.LitUntil = Mathf.Max(r.LitUntil, now + 0.3f); break; } }
                }
                Tell(dt, alarm, s); if (_moon == null) { _moon = new GameObject("moon").AddComponent<UnityEngine.Rendering.Universal.Light2D>(); _moon.transform.SetParent(transform, false); _moon.lightType = UnityEngine.Rendering.Universal.Light2D.LightType.Point; _moon.pointLightOuterRadius = 5.5f; _moon.pointLightInnerRadius = 0.5f; _moon.falloffIntensity = 0.7f; _moon.color = new Color(0.62f, 0.78f, 1); _moon.shadowsEnabled = false; }
                if (s.Active != null) { _moon.transform.position = s.Active.Position + new Vector2(0, 0.6f); _moon.intensity = Mathf.MoveTowards(_moon.intensity, s.Active.Untargetable ? 0.3f : 0.75f, dt * 1.5f); }
                if (Sheen != null) { _glow = Mathf.MoveTowards(_glow, DomeOpen ? 1 : 0, dt * 0.4f); Sheen.color = new Color(0.2f, 0.9f, 0.72f, (0.1f + 0.06f * _glow) * (0.9f + 0.1f * Mathf.Sin(now * 0.8f))); }
            }
            /// <summary>A guard who is sure of what he sees fires a red flare. Until it bursts he can still be talked out of it.</summary>
            void Tell(float dt, bool alarm, SquadController s)
            {
                if (alarm || M._stage == 4) { _teller = null; _told = 0; return; } if (_teller != null && (!_teller.Alive || _teller.Brain == null || !_teller.Brain.Alerted)) { _teller = null; _told = 0; }
                if (_teller == null) { foreach (var u in Unit.All) if (u.Team == Team.Authority && u.Brain != null && u.Brain.Alerted && u.Brain.Target != null && !(u.Brain is SearchlightBrain)) { _teller = u; _told = 0; AudioDirector.Play("gun_ready", u.Position); break; } if (_teller == null) return; }
                _told += dt; if (_told > 1.9f && _told - dt <= 1.9f) M.Run(M.Flare(_teller)); if (_told > 3) { _told = 0; Perception.RaiseAlarm(s.Active != null ? s.Active.Position : _teller.Position); }
            }
            /// <summary>After the machines have drawn themselves: lamps hooded while sneaking, out altogether in the reeds.</summary>
            void LateUpdate()
            {
                var s = SquadController.I; if (s == null) return; for (int i = 0; i < s.Rigs.Count; i++)
                {
                    var r = s.Rigs[i]; if (!_head.TryGetValue(r, out var l) || l == null) { l = null; foreach (Transform c in r.transform) if (c.name == "headlight") l = c.GetComponent<UnityEngine.Rendering.Universal.Light2D>(); if (l == null) continue; _head[r] = l; } _in.TryGetValue(r, out float t); bool hid = t > 0.12f; if (!Perception.AlarmOn) l.intensity *= hid ? 0.05f : r == s.Active ? 0.42f : 0.12f; else if (hid) l.intensity *= 0.1f;
                    if (!_shade.TryGetValue(r, out var d) || d == null) { d = Proc.Renderer("shade", r.transform, Proc.Glow, Proc.Unlit, Layers.Air, -20); d.transform.localScale = new Vector3(6.5f, 5.5f, 1); d.color = Color.clear; _shade[r] = d; } var k = d.color; k = new Color(0.01f, 0.03f, 0.05f, Mathf.MoveTowards(k.a, hid ? 0.72f : 0, Time.deltaTime * 2.5f)); d.color = k;
                }
            }
        }
    }
}
