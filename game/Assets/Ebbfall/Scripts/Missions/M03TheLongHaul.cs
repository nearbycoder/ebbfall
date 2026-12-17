using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using static Ebbfall.Lay;

namespace Ebbfall
{
    public partial class M03TheLongHaul : MissionScript
    {
        static readonly string[] Names = { "Patience", "Second Patience", "Mabel", "The Dog" };
        /// <summary>Kept across a retry: the road taken (0 gorge, 1 salt) and which trucks were gone at the last checkpoint.</summary>
        static int _road = -1, _gone;
        public override string Pack(int stage) => _road + "," + _gone; public override void Unpack(int stage, string notes) { var n = notes.Split(','); _road = int.Parse(n[0]); _gone = int.Parse(n[1]); }
        Convoy _haul; Vector2[] _way; float _join; bool _in;

        public override IEnumerator[] Stages() => new[] { FormUp(), Ribs(), Road(), Weather(), Pump(), Lamplight() };
        public override void Prepare(int stage)
        {
            if (stage == 0) { _road = -1; _gone = 0; } else if (stage >= 2 && _road < 0) _road = Dev.Autopilot.Pick >= 0 ? Dev.Autopilot.Pick : 1; if (stage >= 2) Choose(_road);
            var s = Storm.Here; s.Normal = V(0.78f, -0.62f); if (stage >= 4) { s.Sweep(9999); s.Sight = 11; World.FadeAmbience(Murk(), 0.05f); } else s.Loom(new[] { 13, 17, 16, 14 }[stage], true); if (stage >= 2) foreach (var p in World.Tagged("fallen")) p.MoveTo(Aside0);
            Stencil("SHORT", V(84.6f, 87.2f), 1.5f, 0, 0.5f); Stencil("LONG", V(99.8f, 87.2f), 1.5f, 0, 0.5f); HangLamps();
            foreach (var c in new[] { (0, 46, 41.6f, 45), (0, 25, 23.6f, 25), (0, 69.4f, 43.4f, 40), (1, 48, 57.6f, 50), (1, 70, 56.4f, 30), (1, 33, 55.4f, 40), (1, 98.8f, 82.8f, 25), (1, 58, 73.6f, 35), (2, 54.6f, 118.9f, 60), (2, 57.4f, 123.6f, 30), (2, 65.4f, 107.6f, 25), (2, 126.5f, 108.5f, 55), (2, 137.5f, 118.5f, 55), (2, 117.5f, 124.5f, 55), (2, 146.6f, 115.4f, 30), (3, 85, 154.2f, 30), (3, 111.5f, 157, 30) }) Salvage(c.Item1, V(c.Item2, c.Item3), c.Item4);
        }
        void Choose(int road) { _road = road; _way = Relief.Join(Trail, road == 0 ? Gorge : Salt, Last); _join = Convoy.Length(Relief.Join(Trail, road == 0 ? Gorge : Salt)); }
        static Ambience Murk() { var a = Definition.Ambience.Clone(); a.GlobalLight = new Color(0.86f, 0.66f, 0.46f); a.LightIntensity = 0.7f; a.Contrast = 18; a.HeadlightIntensity = 1; a.Dust = 0.5f; a.Saturation = -2; a.Vignette = 0.3f; a.Lightning = 0.3f; a.Wind = new Vector2(5.5f, -3.6f); return a; }
        static Ambience After() { var a = Definition.Ambience.Clone(); a.GlobalLight = new Color(1, 0.80f, 0.58f); a.LightIntensity = 0.82f; a.HeadlightIntensity = 0.7f; a.Dust = 0.22f; a.Saturation = 0; a.Wind = new Vector2(1.6f, -0.6f); return a; }

        // ---- small things every stage needs
        const string Drive = "Escort the tankers to Pilings";
        /// <summary>The one job on the rope, in the words of what has to be done now.</summary>
        Objective Job(string text, System.Func<IEnumerable<Vector2>> markers = null) { var o = Goal("haul", text, markers); o.Progress01 = -1; return o; }
        bool Near(Vector2 p, float r) => Squad.Active != null && (Squad.Active.Position - p).sqrMagnitude < r * r;
        bool Driving(string id) => Squad.Active != null && Squad.Active.Def.Id == id; bool Have(string id) => Squad.Rigs.Exists(r => r.Def.Id == id);
        int Foes(string tag) => Unit.CountTag(tag);
        bool Seen(string tag) { foreach (var u in Unit.All) if (u.Tag == tag && Waves.Seen(u.Position, -1)) return true; return false; }
        static string[] L(params string[] s) => s;
        static string[] Pick(string[] calm, string[] choppy, string[] squall) => Balance.Level == Difficulty.Calm ? calm : Balance.Level == Difficulty.Squall ? squall : choppy;
        void Send(string tag, Vector2 from, float spread, string[] ids) => Group(tag, Order.AttackMove(_haul.Head), from, spread, ids);
        void Haul(Vector2[] path, float at)
        {
            if (_haul != null) { if (_haul.Path != path) _haul.Take(path); return; }
            var l = new List<string>(); for (int i = 0; i < 4; i++) if ((_gone & 1 << i) == 0) l.Add(Names[i]); _haul = Convoy.Spawn(path, at, l.ToArray()); _haul.Speed = 0.68f; _haul.Armour = 0.5f; _haul.EscortRange = 23; _haul.StopRange = 10; _haul.Mends = 4;
            Goal("all", "Bring all four tankers through", null, 0, true); if (_gone != 0) FailGoal("all"); _haul.Lost += t => { FailGoal("all"); if (_haul.Alive == 0) { if (!Director.Over) Lose("Every tanker is gone."); } else Cue("oda", t.Name == "The Dog" ? "The Dog's gone. No. The truck. The dog's with me." : t.Name + " is gone. Keep the rest moving."); };
        }
        void Mark(int next, string label, float patch = 0.35f) { _gone = 0; for (int i = 0; i < 4; i++) { bool here = false; foreach (var t in _haul.Trucks) here |= t.Alive && t.Name == Names[i]; if (!here) _gone |= 1 << i; } Checkpoint(next, label); PatchUp(patch); }

        // ---------------------------------------------------------------- 0: four names
        IEnumerator FormUp()
        {
            Haul(Trail, 33); _haul.Halt = true; _haul.RollCall = true; Group("barge", Order.Guard(V(66, 43.4f), 5), V(66, 43.6f), 2.4f, Pick(L("bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff", "assessor", "bailiff"))); Group("barge", Order.Guard(V(84, 26.5f), 4), V(84, 25), 1, "assessor");
            var rig = Squad.Active; rig.Position = V(-2, 19.4f); Run(Pan(V(9, 18), V(25, 20.5f), 5.2f)); yield return Look.DriveIn(rig, new[] { V(8, 19.6f), V(20, 20.6f), V(31, 22.4f) }, V(9, 18), 12.5f, 0.62f); _haul.RollCall = false; Storm.Here.Loom(19.5f);
            Job(Drive, _haul.Markers); Cue("jory", "Patience. Second Patience. Mabel. And, The Dog?", "oda", "It's his truck. He sits in the front."); _haul.Halt = false; AudioDirector.Play("horn", _haul.Head);
            yield return Wait(6); Aside("oda", "They keep to the road and they wait for you. So don't wander off and admire things."); yield return Until(() => _haul.Head.x > 37 || Near(V(62, 32), 14)); Aside("jory", "That cloud's touching the ground.", "oda", "That isn't a cloud.");
            yield return Until(() => _haul.Head.x > 44 || Near(V(66, 36), 13)); if (Foes("barge") > 2) Cue("brakka", "Barge, on the left. That's where I'd sit."); yield return Until(() => _haul.Head.x > 52 || Near(V(66, 38), 11) || Foes("barge") < 3); foreach (var u in Unit.WithTag("barge").ToArray()) u.Brain.SetOrder(Order.AttackMove(_haul.Head));
            Job("Beat off the ambush", Chase(false, "barge", "after")); yield return Until(() => Past(86) && Foes("barge") <= 1); Send("after", V(80, 16), 2, Pick(L("notary"), L("notary", "notary", "notary", "bailiff"), L("notary", "notary", "notary", "bailiff", "bailiff", "assessor"))); yield return Until(() => Past(86) && Foes("barge") + Foes("after") == 0); _haul.Halt = false; Job(Drive, _haul.Markers); yield return Wait(1);
            bool hurt = false; foreach (var t in _haul.Trucks) hurt |= t.Alive && t.Unit.Hp01 < 0.97f; Cue("oda", hurt ? "Dented, not leaking. The Lamprey can see to that." : "Not a scratch. Don't get used to it."); if (hurt && Squad.Rigs.Count > 1) Run(Teach()); Mark(1, "The barge");
        }
        IEnumerator Pan(Vector2 from, Vector2 to, float seconds) { for (float t = 0; t < seconds && !Squad.InputEnabled || t < 0.2f; t += Time.deltaTime) { float k = Mathf.SmoothStep(0, 1, t / seconds); if (CameraRig.I != null && !Squad.InputEnabled) CameraRig.I.Focus = Vector2.Lerp(from, to, k); yield return null; } }
        IEnumerator Teach()
        {
            yield return Hint.Take("lamprey", null, 10); if (!Driving("lamprey")) yield break;
            float before = 0; foreach (var t in _haul.Trucks) if (t.Alive) before += t.Unit.Hp; yield return Hint.Show(PlayerAction.Ability, "weld, beside a tanker", () => { float now = 0; foreach (var t in _haul.Trucks) if (t.Alive) now += t.Unit.Hp; return now > before + 12; }, 14);
        }

        static readonly Vector2 Aside0 = V(103, 61.6f);

        // ---------------------------------------------------------------- 1: her
        IEnumerator Ribs()
        {
            Haul(Trail, 88); Job(Drive, _haul.Markers); Storm.Here.Loom(17.5f); float end = Convoy.Length(Trail);
            yield return Until(() => Near(V(92, 50), 12)); Run(Look.Toward(V(92, 64), 0.7f, 16, 7)); Aside("jory", "Is that one animal?", "oda", "Was. The sea didn't go gently for everybody.");
            // One of hers has come down across the road. Nobody shoots here; it is the only place on the way where nothing happens.
            var rib = World.Tagged("fallen")[0]; float hold = Convoy.Measure(Trail, rib.Position) - 7; yield return Until(() => _haul.Distance > hold - 5); var pull = Hook.At(P("pull"), 3.8f, 12); pull.Keep = true; pull.Slip = 0.1f; pull.Quick = u => u.Def.Id == "lamprey" ? 2 : u.Def.Id == "bulwark" ? 1.5f : 1; pull.Tow(rib, () => Aside0); Cue("oda", "One of her ribs is down. Winch it clear. Gently, she's older than the sea was.");
            Job("Winch the rib off the road", pull.Markers); while (!pull.Done) { bool near = _haul.Distance > hold; if (_haul.Halt != near) _haul.Halt = near; yield return null; } _haul.Halt = false; Job(Drive, _haul.Markers); Aside("jory", "I can hear the wind in her.", "brakka", "Eyes up. Not that far up."); yield return Until(() => _haul.Head.y > 66);
            yield return Until(() => _haul.Distance > end - 16); var a = Hook.At(P("short"), 3.7f, 1.8f); var z = Hook.At(P("long"), 3.7f, 1.8f); Job("Choose a road at the Ribs", () => { var l = new List<Vector2>(); if (!a.Done && !z.Done) { l.Add(a.Position); l.Add(z.Position); } return l; });
            Run(Look.Toward(V(92, 95), 0.75f, 14.5f, 8)); Cue("brakka", "Left is the gorge. Short. Mines, and a gun at the bend."); Chatter("oda", "Right is the open salt. Twice as far, and they hunt there. Stop on the one you want.");
            yield return Until(() => a.Done || z.Done); (a.Done ? z : a).Open = false; Job(Drive, _haul.Markers); Choose(a.Done ? 0 : 1); yield return Until(() => _haul.Distance > end - 7 || _haul.Lead != null && _haul.Lead.Arrived); _haul.Take(_way); AudioDirector.Play("horn", _haul.Head); Mark(2, a.Done ? "Into the gorge" : "Onto the salt", 0.2f);
        }
        IEnumerator Road() { yield return _road == 0 ? Narrow() : Open(); }

        // ---------------------------------------------------------------- 2: the short road
        bool Mined(int field) { Vector2 c = Vector2.zero; foreach (var m in Mines[field]) c += m; return Battle.I != null && Battle.I.Shots.NearestMine(c / Mines[field].Length, Team.Halyard, 4.6f, out _mine); } Vector2 _mine;
        IEnumerator Narrow()
        {
            Haul(_way, Convoy.Length(Trail) - 2); Storm.Here.Loom(15); foreach (var f in Mines) foreach (var m in f) Battle.PlaceMine(m, Team.Authority); var gun = Toll.Gun(P("gun"), 272, 50, "gun");
            Group("bend", Order.Guard(V(78, 132), 6), V(78, 132), 2, Pick(L("bailiff"), L("bailiff", "bailiff"), L("bailiff", "bailiff", "assessor", "assessor"))); int field = 0; bool Gun() => gun != null && gun.Alive;
            var stop = new float[3]; for (int i = 0; i < 3; i++) stop[i] = Convoy.Measure(_way, Mines[i][0]) - 11.5f; bool cork = false, round = false;
            System.Func<IEnumerable<Vector2>> next = () => { var l = new List<Vector2>(); if (field < 3 && _haul.Distance > stop[field] - 6) { if (field == 1 && Gun()) { round |= Near(V(60, 121), 5) || Near(gun.Position, 12); l.Add(round ? gun.Position : V(60, 121)); } else if (Mined(field)) l.Add(_mine); } if (l.Count == 0) l.AddRange(_haul.Markers()); return l; }; string said = null;
            Cue("brakka", "Lights in the gravel. Shoot one and it takes the rest with it."); Run(Banter()); while (_haul.Distance < _join - 2)
            {
                while (field < 3 && !Mined(field) && !(field == 1 && Gun())) { field++; if (field == 1) Cue("brakka", "Next five are under the gun. There's a crack in the left wall. Comes out behind it."); if (field == 2) Aside("jory", "How do you know how many?", "brakka", "I laid them."); }
                bool hold = field < 3 && _haul.Distance > stop[field]; if (_haul.Halt != hold) _haul.Halt = hold; string job = field == 3 || _haul.Distance <= stop[field] - 6 ? Drive : field == 1 && Gun() ? "Take the gun from behind" : "Shoot the mines off the road"; if (job != said) Job(said = job, next);
                if (field == 2 && !cork && _haul.Distance > stop[2] - 9) { cork = true; Send("cork", V(92, 148), 2.4f, Pick(L("bailiff", "assessor"), L("assessor", "bailiff", "bailiff"), L("assessor", "assessor", "bailiff", "bailiff", "bailiff"))); } yield return null;
            }
            yield return Gather("cork", "bend", "drop"); Mark(3, "Out of the gorge");
        }
        IEnumerator Banter() { yield return Until(() => Near(V(73, 110), 8) || Near(V(62, 112), 8)); Send("drop", V(86, 120), 2, Pick(L("notary", "notary"), L("notary", "notary", "notary"), L("notary", "notary", "notary", "notary"))); }

        /// <summary>Markers on whatever is left with these tags, then on the file.</summary>
        System.Func<IEnumerable<Vector2>> Chase(bool wait, params string[] tags) => () => { var l = new List<Vector2>(); foreach (var u in Unit.All) if (System.Array.IndexOf(tags, u.Tag) >= 0) l.Add(u.Position); if (l.Count == 0) { if (wait) l.Add(_haul.Head); else l.AddRange(_haul.Markers()); } return l; };
        /// <summary>Keeps the head of the file from rolling on past this point while there is still something to settle. Always true.</summary>
        bool Past(float distance) { if (!_haul.Halt && _haul.Distance > distance) _haul.Halt = true; return true; }
        /// <summary>The head waits where the two roads meet until the file has closed up and nothing is left chasing it, so the storm finds them together.</summary>
        IEnumerator Gather(params string[] tags)
        {
            int Left() { int n = 0; foreach (var t in tags) n += Foes(t); return n; }
            _haul.Halt = true; Job(Left() > 0 ? "Beat off the last of them" : Drive, Chase(true, tags)); yield return Until(() => Left() == 0);
        }

        // ---------------------------------------------------------------- 2: the long road
        IEnumerator Open()
        {
            Haul(_way, Convoy.Length(Trail) - 2); _haul.StopRange = 0; Storm.Here.Loom(16); var a = Definition.Ambience.Clone(); a.Dust = 0.46f; a.Wind = new Vector2(4.6f, -2.4f); World.FadeAmbience(a, 10); Job(Drive, _haul.Markers); float t0 = Convoy.Length(Trail); _in = false;
            Aside("oda", "There's three old wells out there. Dry as I am. People drop things down wells."); yield return Until(() => _haul.Distance > t0 + 17); var first = Run(Pack("wolves", V(139, 112), Pick(L("bailiff", "bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff", "bailiff", "bailiff", "bailiff"))));
            yield return Until(() => Seen("wolves")); Cue("jory", "There's something out there. It's going round us.", "brakka", "Bailiffs. They're waiting for one to fall behind."); yield return Until(() => _haul.Distance > t0 + 66 && Foes("wolves") <= 1 || _haul.Distance > t0 + 78);
            Send("wall", V(152, 127), 2, Pick(L("assessor"), L("assessor", "bailiff"), L("assessor", "assessor"))); _haul.StopRange = 9; yield return Until(() => Seen("wall") || Foes("wall") == 0); Aside("brakka", "One in front. That's so you stop for the ones behind.");
            yield return Wait(4); Run(Pack("wolves", V(131, 108), Pick(L("bailiff"), L("bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff")))); yield return Until(() => Foes("wall") == 0); _haul.StopRange = 0; yield return Until(() => _haul.Distance > t0 + 101);
            Convoy.Truck stuck = _haul.Last; if (stuck != null && _haul.Alive > 1) { var dig = _haul.Bog(stuck, 18); _prey = stuck; Cue("jory", stuck.Name + "'s gone through the crust!", "oda", "Up to the axles. Winch " + (stuck.Name == "The Dog" ? "him" : "her") + " out. The Bulwark pulls hardest."); Job("Winch " + stuck.Name + " out of the crust", dig.Markers); yield return Wait(3); Run(Pack("wolves", V(150, 118), Pick(L("bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff", "bailiff")))); Aside("brakka", "There. That's what they were waiting for."); yield return Until(() => dig == null || dig.Done || !stuck.Alive); if (!stuck.Alive) _haul.Halt = false; _prey = null; Job(Drive, _haul.Markers); }
            yield return Until(() => _haul.Distance > _join - 24); Send("tail", V(140, 128), 2, Pick(L("notary", "notary"), L("notary", "notary", "notary"), L("notary", "notary", "notary", "bailiff")));
            yield return Until(() => _haul.Distance > _join - 2); _in = true; yield return Gather("wolves", "tail", "wall"); Mark(3, "Off the salt");
        }
        Convoy.Truck _prey;
        /// <summary>Bailiffs that will not come to a fight. They drive round the file in the dust, and one after another turns in.</summary>
        IEnumerator Pack(string tag, Vector2 from, string[] ids)
        {
            var pack = Group(tag, null, from, 5, ids); var until = new float[pack.Count]; var hp = new float[pack.Count]; for (int i = 0; i < pack.Count; i++) { pack[i].HoldFire = true; hp[i] = pack[i].Hp; } float turn = Proj.Heading(from - _haul.Head), next = Time.time + 9, tick = 0; int who = 0;
            while (true)
            {
                int alive = 0; foreach (var u in pack) if (u != null && u.Alive) alive++; if (alive == 0) yield break; turn += Time.deltaTime * 17; tick -= Time.deltaTime; Vector2 mid = _haul.Alive > 0 ? (_haul.Lead.Unit.Position + _haul.Last.Unit.Position) * 0.5f : _haul.Head;
                if (Time.time > next) { next = Time.time + (Balance.Level == Difficulty.Squall ? 4 : 5.5f); for (int k = 0; k < pack.Count; k++) { who = (who + 1) % pack.Count; if (pack[who] != null && pack[who].Alive && until[who] < Time.time) { until[who] = Time.time + 9; pack[who].HoldFire = false; pack[who].Brain.SetOrder(Order.AttackMove(_prey != null && _prey.Alive ? _prey.Unit.Position : _haul.Last != null ? _haul.Last.Unit.Position : mid)); AudioDirector.Play("horn", pack[who].Position, 0.5f); break; } } }
                for (int i = 0; i < pack.Count; i++)
                {
                    var u = pack[i]; if (u == null || !u.Alive) continue; if (u.Hp < hp[i] - 1 || alive == 1 || _in) { if (until[i] < Time.time) { u.HoldFire = false; u.Brain.SetOrder(Order.AttackMove(mid)); } until[i] = Time.time + 8; } hp[i] = u.Hp; if (until[i] > Time.time || tick > 0) continue;
                    u.HoldFire = true; u.Brain.SetOrder(Order.MoveTo(World.Nav.NearestWalkable(mid + Proj.Dir(turn + i * 360f / pack.Count) * 15.5f, u.Def.Move, u.Def.Radius)));
                }
                if (tick <= 0) tick = 0.45f; yield return null;
            }
        }

        // ---------------------------------------------------------------- 3: the weather
        IEnumerator Weather()
        {
            Haul(_way, _join - 3); _haul.Halt = false; _haul.StopRange = 8; Job(Drive, _haul.Markers); Cue("oda", "Here it comes. Lamps on. Close up."); Storm.Here.Loom(11); World.FadeAmbience(Murk(), 8); yield return Wait(1.6f); Storm.Here.Sight = 10.5f; Storm.Here.Sweep(8); Fx.Shake(0.3f, _haul.Head);
            while (Storm.Here.Over01 < 0.7f) { if (!_haul.Halt && _haul.Distance > _join + 7) _haul.Halt = true; yield return null; } _haul.Halt = true; Director.HushLines(); yield return Say("jory", "I can't see the ground."); Convoy.Truck lost = null; if (_haul.Alive > 1) { lost = _haul.Last; _haul.Stray(lost, Astray); }
            yield return Say("oda", "Follow the one in front. That's all anyone does."); if (lost != null) yield return Count(lost); Mark(4, "All counted");
        }
        /// <summary>One of them did not see the one in front.</summary>
        IEnumerator Count(Convoy.Truck lost)
        {
            yield return Wait(1.2f); string here = ""; foreach (var t in _haul.Trucks) if (t.Alive && t != lost) here += t.Name + ". "; yield return Say("oda", "Count off. " + here.TrimEnd()); yield return Wait(1.4f); if (!lost.Alive) yield break;
            float since = Time.time, honk = 0; bool dog = lost.Name == "The Dog"; Cue("jory", dog ? "Where's The Dog?" : "Where's " + lost.Name + "?", "oda", dog ? "Listen for the horn. Go and get him." : "Listen for the horn. Go and get her."); Job("Find " + lost.Name, () => Time.time - since > 9 ? new List<Vector2> { lost.Unit.Position } : new List<Vector2>());
            Group("ears", Order.Guard(V(126, 146), 7), V(126, 146), 2.5f, Pick(L("bailiff"), L("bailiff", "bailiff", "bailiff"), L("bailiff", "bailiff", "bailiff", "assessor", "assessor")));
            while (lost.Alive && !Near(lost.Unit.Position, 6.5f)) { if (Time.time > honk) { honk = Time.time + 3.6f; AudioDirector.Play("horn", lost.Unit.Position, 1.5f); } yield return null; }
            if (!lost.Alive) { Job(Drive, _haul.Markers); _haul.Halt = false; yield break; } AudioDirector.Play("horn", lost.Unit.Position, 1.5f); Cue("jory", dog ? "Found him! He's barking at me. Both of them are." : "Found you! Stay behind me.", "brakka", "They heard that horn too."); _haul.Recall(lost, Relief.Reverse(Astray)); foreach (var u in Unit.WithTag("ears").ToArray()) u.Brain.SetOrder(Order.AttackMove(lost.Unit.Position)); if (Balance.Level != Difficulty.Calm) Send("ears", V(110, 139), 2, L("notary", "notary", "notary"));
            Job(Drive, () => lost.Alive ? new List<Vector2> { lost.Astray ? Convoy.PointAt(lost.Unit.Brain.Order.Path, lost.Brain.Progress + 7, out _) : lost.Unit.Position } : new List<Vector2> { _haul.Head }); yield return Until(() => !lost.Alive || !lost.Astray); yield return Until(() => Foes("ears") == 0); _haul.Halt = false;
        }

        // ---------------------------------------------------------------- 4: hold round the one that stopped
        IEnumerator Pump()
        {
            Haul(_way, _join + 9); _haul.Halt = false; _haul.StopRange = 8; Storm.Here.Sight = 10.5f; Job(Drive, _haul.Markers); yield return Until(() => _haul.Distance > _join + 12.5f);
            Convoy.Truck down = null; foreach (var t in _haul.Trucks) if (t.Alive && (down == null || t != _haul.Lead && down == _haul.Lead)) down = t; var hook = _haul.BreakDown(down, 60); bool he = down.Name == "The Dog"; Cue("oda", down.Name + "'s pump has gone. " + (Have("lamprey") ? "Put the Lamprey beside " + (he ? "him" : "her") + " and weld." : "No welder, so it's a spanner and a minute. Stop beside " + (he ? "him." : "her.")) + " Nobody rolls until " + (he ? "he" : "she") + " does.");
            Run(Mending(down, hook)); yield return Wait(4.5f); if (!hook.Done) Cue("brakka", "Lamps in the dust. Not ours.");
            var sides = new[] { V(117, 159), V(66, 156.5f), V(112, 143), V(117, 161) }; var waves = Pick(new[] { "bailiff bailiff", "notary notary", "bailiff bailiff" }, new[] { "bailiff bailiff bailiff", "notary notary notary notary bailiff", "assessor assessor bailiff" }, new[] { "bailiff bailiff bailiff bailiff", "notary notary notary notary bailiff bailiff", "assessor assessor bailiff bailiff", "collector bailiff bailiff" });
            for (int i = 0; i < waves.Length; i++) { Send("dust", sides[i], 2.4f, waves[i].Split(' ')); float t = 0; while (t < 12 && Foes("dust") > 1) { t += Time.deltaTime; yield return null; } if (i == 1) Aside("jory", "How do they see us?", "brakka", "Same way. Lamps."); if (!down.Alive) break; }
            yield return Until(() => hook.Done || hook == null || !down.Alive); if (down.Alive) Cue("oda", (he ? "That's him. Go on, " : "That's her. Go on, ") + down.Name + "."); else _haul.Halt = false; yield return null; if (Foes("dust") > 1) Job("Beat off the last of them", Chase(false, "dust")); else Job(Drive, _haul.Markers); yield return Until(() => Foes("dust") <= 1); Mark(5, "Rolling again");
        }

        /// <summary>The job in the words of what is left to do it with. Anyone who stops there can mend a pump; the Lamprey is three times as quick.</summary>
        IEnumerator Mending(Convoy.Truck down, Hook hook)
        {
            bool Over() => hook == null || hook.Done || !down.Alive; bool had = Have("lamprey"); Job(had ? "Stop the Lamprey beside " + down.Name : "Stop beside " + down.Name + " and mend the pump", () => Over() ? _haul.Markers() : hook.Markers()); if (had) Run(Hint.Take("lamprey", () => Over() || hook.By != null, 9999, 2.5f));
            while (!Over()) { if (had && !Have("lamprey")) { had = false; Cue("oda", "That was the welder. Anyone can hold a spanner. Stop beside " + down.Name + "."); Job("Stop beside " + down.Name + " and mend the pump", () => Over() ? _haul.Markers() : hook.Markers()); } yield return null; } Job(Drive, _haul.Markers);
        }

        // ---------------------------------------------------------------- 5: somebody has put the kettle on
        IEnumerator Lamplight()
        {
            Haul(_way, _join + 15); _haul.Halt = false; _haul.StopRange = 0; Storm.Here.Sight = 12; Job(Drive, _haul.Markers); yield return Until(() => _haul.Head.y > 166); Lamps.Here.Light(null, V(104, 190), 5.5f); Storm.Here.Sight = 14; Storm.Here.Density = 0.72f; yield return Wait(1.6f); Run(Look.Toward(V(104, 179), 0.65f, 14, 6)); Cue("jory", "Lamps. There's lamps!", "oda", "That's Pilings. They've been burning since noon for us.");
            yield return Until(() => _haul.Head.y > 171.2f); _haul.Halt = true; var gate = Job("Hold until the boom is up", () => Foes("rush") > 0 ? TagMarkers("rush")() : new List<Vector2> { V(101, 170) }); gate.Progress01 = 0; Cue("oda", "Boom's down. It's older than me and slower. Hold them here.", "brakka", "Behind us. All of them."); int charges = Squad.DeckGunCharges; if (charges > 0) Run(Hint.Show(PlayerAction.DeckGun, "call the deck gun", () => Squad.DeckGunCharges < charges || Foes("rush") == 0 && gate.Progress01 > 0.5f, 14, 5));
            var from = new[] { V(113, 157), V(91, 149), V(114, 163) }; var waves = Pick(new[] { "bailiff bailiff assessor", "bailiff notary notary", "assessor" }, new[] { "bailiff bailiff assessor", "bailiff bailiff bailiff notary notary notary", "collector bailiff" }, new[] { "assessor bailiff assessor bailiff bailiff", "bailiff bailiff assessor assessor notary notary notary", "collector assessor assessor bailiff" }); int sent = 0; float T = 38, t = 0;
            while (t < T) { if (sent < waves.Length && (t > sent * 11 || sent > 0 && Foes("rush") == 0 && t > sent * 7)) { Send("rush", from[sent], 2.5f, waves[sent].Split(' ')); if (sent == 2) Cue("brakka", "One more set of lamps. Higher up than the rest."); sent++; } t += Time.deltaTime; gate.Progress01 = t / T; yield return null; }
            foreach (var p in World.Tagged("boom").ToArray()) Fx.Play("splash", p.Position, 0, 0.5f); Gone("boom"); AudioDirector.Play("ram", V(104, 176), 0.7f); Cue("oda", "It's up. Go, go."); _haul.Halt = false; Job(Drive, () => Foes("rush") > 0 ? TagMarkers("rush")() : _haul.Markers());
            bool In() { foreach (var t in _haul.Trucks) if (t.Alive && t.Unit.Position.y < 177.5f) return false; return true; } yield return Until(() => Foes("rush") == 0 && (_haul.AllArrived || In())); foreach (var r in Squad.Rigs) r.Invulnerable = true; Complete("haul"); if (_haul.Alive == 4) Complete("all"); Storm.Here.Pass(7); World.FadeAmbience(After(), 7); foreach (var p in People.Here.All) p.Waving = true; for (int i = 0; i < _haul.Trucks.Count; i++) if (_haul.Trucks[i].Alive) { AudioDirector.Play("horn", _haul.Trucks[i].Unit.Position); yield return Wait(0.7f); } Run(Look.Toward(V(104, 182), 0.8f, 12.5f, 9)); yield return Wait(4);
        }
        void HangLamps()
        {
            var l = Lamps.Here; for (int i = 0; i + 1 < Posts.Length; i += 2) l.String(Posts[i], Posts[i + 1], 3.1f, 3.1f, i < 4 ? "road" : "pilings", 0.8f); l.String(V(96.5f, 184.5f), V(112, 184.8f), 4, 4, "pilings", 1); l.String(V(98, 189), V(110.5f, 189), 4.4f, 4.4f, "pilings", 1); l.String(V(88, 182), V(96.4f, 182.6f), 3.4f, 3.4f, "pilings"); l.String(V(111.6f, 181.6f), V(121, 183.6f), 3.6f, 3.6f, "pilings");
            foreach (var p in World.Tagged("pilings")) { l.Adopt(p, "pilings"); for (int k = -1; k <= 1; k++) l.Bulb(p.Position + V(k * 1.5f, -2.1f), 2.1f, "pilings"); } foreach (var p in World.Tagged("lamp")) l.Adopt(p, p.Position.y < 172 ? "road" : "pilings"); l.Douse(null, V(104, 180), 9999); People.Here.Crowd(V(98.6f, 187.6f), 2, 7, 270); People.Here.Crowd(V(109.8f, 185.8f), 2, 6, 250);
        }
    }
}
