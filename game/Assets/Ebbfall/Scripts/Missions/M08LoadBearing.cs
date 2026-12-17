using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>
    /// Load-Bearing. Three substations in any order, and the map is a different place after each: the east is dark, nothing flies, the canal is a
    /// river. The hub is one stage that runs until all three are down; a checkpoint after each remembers which, as bits, in the stage number.
    /// </summary>
    public partial class M08LoadBearing : MissionScript
    {
        const int East = 1, West = 2, North = 4, All = 7, YardStage = 8;
        Site _east, _west, _north; int _mask, _last, _helped; bool _hubDone, _yardUp, _calling, _lost; static bool _called; float _wide = 10.5f;
        public override string Pack(int stage) => _called ? "called" : "silent"; public override void Unpack(int stage, string notes) => _called = notes == "called";
        static int Count(int mask) => (mask & 1) + (mask >> 1 & 1) + (mask >> 2 & 1);
        static int MaskOf(int stage) => stage <= 0 ? 0 : stage >= YardStage ? All : stage - 1;

        public override IEnumerator[] Stages() { var l = new IEnumerator[YardStage + 1]; l[0] = Approach(); for (int i = 1; i < YardStage; i++) l[i] = Hub(i - 1); l[YardStage] = Yard(); return l; }
        public override float StartHeading(int stage) => stage == 2 ? 100 : stage == 3 ? 80 : stage == 5 ? 0 : stage == 6 ? 250 : stage == 7 ? 290 : 90;

        // ------------------------------------------------------------------ what the works look like with this much of it cut
        Light2D[] _sky; static readonly Vector3[] SkyAt = { new Vector3(126, 78, 46), new Vector3(24, 80, 46), new Vector3(75, 128, 50), new Vector3(75, 80, 34) };
        public override void Prepare(int stage)
        {
            _mask = MaskOf(stage); var s = Sites.Here; Battle.Ensure();
            _east = s.Add("east", "sub_east").Toughness(1700).Lamps("lamps_east").Powers("guns_east").Spread(15).Then(_ => Cut(East));
            _west = s.Add("west", "sub_west").Toughness(1700).Lamps("lamps_west", "mast_west").Powers("guns_west").Spread(15).Then(_ => Cut(West));
            _north = s.Add("north", "sub_north").Toughness(1700).Lamps("lamps_north").Powers("guns_north").Spread(15).Then(_ => Cut(North));
            const float T = 9.4f; s.Wires(new[] { EastSub + V(-1, 1), Pylons[2], Pylons[3], House + V(2, 1) }, new[] { 3.6f, T, T, 4.6f }, "east", 0.9f, 1.5f); s.Wires(new[] { WestSub + V(1, 1), Pylons[0], Pylons[1], House + V(-2, 1) }, new[] { 3.6f, T, T, 4.6f }, "west", 0.9f, 1.5f);
            s.Wires(new[] { NorthSub + V(1, 1), Pylons[4], Pylons[5], House + V(0, 2) }, new[] { 3.6f, T, T, 4.6f }, "north", 0.9f, 1.5f); s.Wires(new[] { V(-6, 111), Pylons[6], Pylons[7], Pylons[4], Pylons[8], Pylons[9], Pylons[10], V(156, 111) }, T, "north", 1.2f, 2.2f);
            _sky = new Light2D[4]; for (int i = 0; i < 4; i++) { var l = new GameObject("works light").AddComponent<Light2D>(); l.transform.SetParent(World.transform, false); l.transform.position = V(SkyAt[i].x, SkyAt[i].y); l.lightType = Light2D.LightType.Point; l.pointLightInnerRadius = SkyAt[i].z * 0.35f; l.pointLightOuterRadius = SkyAt[i].z; l.falloffIntensity = 0.55f; l.color = new Color(0.82f, 0.90f, 1); l.intensity = i == 3 ? 0.26f : (_mask & 1 << i) != 0 ? 0 : 0.40f; _sky[i] = l; }
            // Lamps along the wall: the last thing in the valley to go out.
            for (float x = 3; x < W; x += 4.5f) Lamps.Here.Bulb(V(x, WallY), 6.1f, "wall", Lamps.Cold, 1.05f); for (float x = 11; x < W; x += 16) Lamps.Here.Bulb(V(x, WallY), 2.6f, "wall", Lamps.Oil, 0.9f); Lamps.Here.Light("wall", LockGate, 0);
            foreach (var p in World.Tagged("gates")) _numbers.Add(GatesView.Number(World.transform, p.Position + V(4.75f, 3.22f), 10 + Mathf.RoundToInt((p.Position.x - 3) / 16), 1, Layers.SortY(WallY, 2), Proc.Lit)); Numbers(Count(_mask));
            foreach (var p in World.Tagged("afloat").ToArray()) Tide.Here.Float(p, 0.7f, new Vector2(0.05f, -0.18f)); Tide.Here.Minding = true;
            if ((_mask & East) != 0) s.Fall(_east, true); if ((_mask & West) != 0) s.Fall(_west, true); if ((_mask & North) != 0) { s.Fall(_north, true); Tide.Here.Set(Flood); foreach (var p in World.Tagged("lock")) p.SetState("open"); Gush(true); }
            World.FadeAmbience(Level(Count(_mask)), 0); if (Count(_mask) == 0) foreach (var c in Caches) Battle.I.Pickups.Drop(V(c.x, c.y), (int)c.z); Narrows.Close();
        }
        /// <summary>In the lock chamber, down the dead ends of the canal, behind the freight, up on the ridge, in the dry ponds.</summary>
        static readonly Vector3[] Caches = { new Vector3(75, 130, 24), new Vector3(88, 106.5f, 12), new Vector3(139.8f, 70, 10), new Vector3(9.5f, 70, 10), new Vector3(66.5f, 52, 8), new Vector3(118, 11, 10), new Vector3(24.5f, 10.5f, 10) };
        Ambience Level(int cut)
        {
            var a = Def.Ambience.Clone(); if (cut == 0) return a; a.LightIntensity = new[] { 0, 0.57f, 0.45f, 0.36f, 0.31f }[cut]; a.HeadlightIntensity = new[] { 0, 0.6f, 0.85f, 1, 1 }[cut]; a.GlobalLight = Color.Lerp(a.GlobalLight, new Color(0.55f, 0.68f, 0.95f), cut / 3f); a.Saturation = -10; a.Rain = cut >= 2 ? 0.30f : 0; a.Bloom = 0.5f; return a;
        }
        /// <summary>Letters do not take light, so the paint is mixed darker as the place goes dark.</summary>
        void Numbers(int cut) { float k = 0.72f - cut * 0.13f; foreach (var t in _numbers) if (t != null) t.color = new Color(0.72f * k, 0.64f * k, 0.50f * k, 0.9f); } readonly List<TextMesh> _numbers = new List<TextMesh>();
        /// <summary>What comes under the lock gate once it is up, for the rest of the day.</summary>
        void Gush(bool old) { var w = Weep.At(LockGate + V(0, 1.75f), 1.3f, 3.9f, new Color(0.58f, 0.68f, 0.75f, 0.8f)).Race(13, 14); if (old) w.Long(); }

        public override void Tick()
        {
            if (!_lost && Director.RigsLost > 0) { _lost = true; FailGoal("intact"); }
            if (CameraRig.I != null) { _wide = Mathf.MoveTowards(_wide, _calling ? 14.5f : 10.5f, Time.deltaTime * (_calling ? 0.5f : 1.2f)); CameraRig.I.BaseSize = _wide; }
            Point();
        }
        /// <summary>Three jobs are open at once, so the one whose name and gauge show is the substation the player is nearest to, not the first on the list.</summary>
        void Point()
        {
            if (Director.Stage < 1 || Director.Stage >= YardStage || Squad.Active == null) return; Vector2 me = Squad.Active.Position; Site best = null; float bd = 1e9f; foreach (var s in new[] { _east, _west, _north }) { if (s.Down) continue; float d = (s.At - me).magnitude - (s == _near ? 8 : 0); if (d < bd) { bd = d; best = s; } } _near = best; if (best != null) SquadmateBrain.HelpWith(best.Parts[0]);
            foreach (var s in new[] { _east, _west, _north }) { var o = Director.Find(s.Id); if (o != null && o.State == ObjectiveState.Active) o.Progress01 = s == best ? 1 - s.Hp01 : -1; }
        }
        Site _near;

        // ------------------------------------------------------------------ 1. the road in
        IEnumerator Approach()
        {
            _called = false; Goal("in", "Drive in to the crossroads", At("crossroads")); Garrison(); yield return Wait(1);
            Chatter("oda", "Sill Works. One road in. It seemed enough to them."); Chatter("jory", "It's bigger from underneath.");
            float t0 = Time.time; yield return Until(() => SquadIn("crossroads") && (Director.CurrentLine == null && Director.LinesWaiting == 0 || Time.time > t0 + 12)); Complete("in"); Director.HushLines();
            // Ilse reads the place out, and the camera goes where she points.
            foreach (var r in Squad.Rigs) r.Invulnerable = true; Squad.InputEnabled = false; Pan(75, 92, 30); yield return Wait(2.6f); Pan(120, 78, 15.5f); yield return Wait(1.1f); yield return Say("ilse", "Three feeds. East keeps the lamps lit."); yield return Wait(0.3f);
            Pan(29, 79, 15.5f); yield return Wait(1.3f); yield return Say("ilse", "West keeps the drones up."); yield return Wait(0.3f); Pan(62, 128, 16.5f); yield return Wait(1.1f); yield return Say("ilse", "North holds a valve shut. Be out of the canal when it isn't."); yield return Wait(0.3f);
            CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; Squad.InputEnabled = true; foreach (var r in Squad.Rigs) r.Invulnerable = false; Chatter("oda", "Any order. They'll send more after each."); Checkpoint(1, "The crossroads");
        }
        static void Pan(float x, float y, float size) { CameraRig.I.Focus = V(x, y); CameraRig.I.FocusSize = size; }
        static bool Hard => Balance.Level == Difficulty.Squall;
        /// <summary>The breather between fights. On Squall there is less time to weld.</summary>
        void Mend(float share) => PatchUp(Hard ? share * 0.5f : share);
        void Keep() => Goal("intact", "Finish without losing a rig", () => System.Array.Empty<Vector2>(), 0, true);

        // ------------------------------------------------------------------ 2. three substations, any order
        IEnumerator Hub(int start)
        {
            if (_hubDone) yield break; if (!_garrisoned) Garrison(); Run(Pads_()); int handled = Count(_mask);
            if ((_mask & East) == 0) { Goal("east", "Cut the east substation", _east.Markers); _east.ShowOn(Director.Find("east")); } if ((_mask & West) == 0) { Goal("west", "Cut the west substation", _west.Markers); _west.ShowOn(Director.Find("west")); } if ((_mask & North) == 0) { Goal("north", "Cut the north substation", _north.Markers); _north.ShowOn(Director.Find("north")); }
            foreach (var s in new[] { "sub_east", "sub_west", "sub_north" }) Lay.Beckon(s); if (handled == 0) Run(Sites.Teach(PlayerAction.Primary, "shoot the substation", null, _east, _west, _north));
            if (Director.Find("intact") == null) Keep(); Dark(); if (handled > 0) { yield return Wait(6); if (handled == 2 && !_called) yield return Call(); Run(Answer(handled)); }
            while (_mask != All)
            {
                if ((_helped & North) == 0 && _north.Hp01 < 0.75f && (_mask & North) == 0) { _helped |= North; Column(); }
                if ((_helped & East) == 0 && _east.Hp01 < 0.7f && (_mask & East) == 0) { _helped |= East; Freight(); }
                if ((_helped & West) == 0 && _west.Hp01 < 0.7f && (_mask & West) == 0) { _helped |= West; Run(Scramble()); }
                if (Count(_mask) > handled) { handled = Count(_mask); yield return Consequence(_last, handled); } yield return null;
            }
            _hubDone = true;
        }
        /// <summary>Lit, the whole works can see you coming. Dark, nobody sees far until something wakes them.</summary>
        void Dark() => Perception.ForceStealth = (_mask & East) != 0;

        void Cut(int bit)
        {
            _mask |= bit; _last = bit; Complete(bit == East ? "east" : bit == West ? "west" : "north"); World.FadeAmbience(Level(Count(_mask)), 5); Numbers(Count(_mask)); Run(Fail(bit == East ? 0 : bit == West ? 1 : 2)); if (Director.Stage > YardStage) return;
            if (bit == East) Run(Blind()); else if (bit == West) Grounded(); else Run(OpenLock());
        }
        /// <summary>The grey light over one side of the works stutters and goes.</summary>
        IEnumerator Fail(int i)
        {
            var l = _sky[i]; float full = l.intensity; for (float t = 0; t < 2.8f; t += Time.deltaTime) { float k = t / 2.8f, n = Mathf.PerlinNoise(t * 13, i * 7.3f); l.intensity = full * (n > 0.28f + k * 0.5f ? 1 - k * 0.5f : 0.12f); yield return null; } l.intensity = 0; l.enabled = false; AudioDirector.Play("bump", CameraRig.I.Center, 0.8f);
        }
        IEnumerator Blind() { yield return Wait(1.6f); Dark(); Perception.StandDown(); foreach (var u in new List<Unit>(Unit.All)) if (u.Team == Team.Authority && u.Brain != null && (u.Position - EastSub).sqrMagnitude < 1700) { u.Brain.Alerted = false; u.Brain.Suspicion = 0; u.Brain.Target = null; } }
        /// <summary>Everything that flies on their side stops flying, nearest first.</summary>
        void Grounded() { foreach (var u in new List<Unit>(Unit.All)) if (u.Team == Team.Authority && u.IsAir) Sites.Here.Dead(u, 0.4f + Vector2.Distance(u.Position, WestSub) / 22 + Random.Range(0, 0.5f)); }
        IEnumerator OpenLock()
        {
            yield return Wait(1.4f); AudioDirector.Play("horn", LockGate, 1); bool near = Squad.Active != null; foreach (var r in Squad.Rigs) r.Invulnerable = true; if (near) { CameraRig.I.Focus = V(75, 124); CameraRig.I.FocusSize = 17.5f; Squad.InputEnabled = false; } yield return Wait(1.7f);
            foreach (var p in World.Tagged("lock")) p.SetState("open"); AudioDirector.Play("explosion_large", LockGate, 0.7f); AudioDirector.Play("splash_large", LockGate); Fx.Shake(0.5f, CameraRig.I.Center); Gush(false); Fx.Play("splash_big", LockGate + V(0, -4), 0, 3.4f); Fx.Play("splash_big", LockGate + V(-2, -7), 0, 2.6f); Tide.Here.Rise(-2.35f, 3.4f).Rise(Flood, 24);
            for (float t = 0; t < 2.6f; t += 0.12f) { Vector2 p = V(75 + Random.Range(-3.6f, 3.6f), LockGate.y - 4 - t * 11); Fx.Play("splash_big", p, 0, Random.Range(1.2f, 2.4f)); if (Random.value < 0.4f) AudioDirector.Play("splash_large", p); yield return Wait(0.12f); }
            CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; Squad.InputEnabled = true; foreach (var r in Squad.Rigs) r.Invulnerable = false; AudioDirector.Play("horn", LockGate, 0.6f);
        }
        /// <summary>Help for the north substation takes the short way, along the bottom of the canal.</summary>
        void Column()
        {
            Chatter("dispatch", "Relief column, please use the canal. It has been dry for nineteen years."); string[] ids = { "bailiff", "assessor", "bailiff", "bailiff" };
            for (int i = 0; i < ids.Length; i++) { Vector2 at = Carve.Spot(EastArm, 22 + (ids.Length - i) * 5.5f, 0, out float h); var u = Enemy(ids[i], World.Nav.NearestWalkable(at, UnitCatalog.Get(ids[i]).Move, 1.2f), h + 180, "column"); u.Brain.SetOrder(Order.FollowPath(new[] { V(100, 97), V(88, 104.5f), V(76, 107 - i), V(64 + i * 3, 105) })); }
        }

        /// <summary>East: the escort comes back round the park to see what the noise is.</summary>
        void Freight()
        {
            Chatter("dispatch", "Freight staff, please leave by the marked exits. Escorts, please do not."); Vector2 from = Waves.Seen(V(131, 108), 3) ? V(131, 47) : V(131, 108);
            for (int i = 0; i < 3; i++) { var d = UnitCatalog.Get("bailiff"); var u = Enemy("bailiff", World.Nav.NearestWalkable(from + V(i * 2.6f - 2.6f, 0), d.Move, d.Radius), from.y > 80 ? 270 : 90, "escort"); u.Brain.SetOrder(Order.AttackMove(EastSub + V(7, 4 - i * 4))); }
        }
        /// <summary>West: every pad at once.</summary>
        IEnumerator Scramble()
        {
            Chatter("jory", "All four pads at once. That's everything they've got."); foreach (var p in Pads) { if ((_mask & West) != 0) yield break; Fx.Play("updraft", p); AudioDirector.Play("bump", p, 0.5f); for (int i = 0; i < 2; i++) Enemy("notary", p + V(i - 0.5f, 0), 90, "drones").Brain.SetOrder(Order.AttackMove(Me)); yield return Wait(0.5f); }
        }

        IEnumerator Consequence(int bit, int n)
        {
            yield return Wait(bit == North ? 6.5f : 2.8f); if (_mask == All) yield break;
            Checkpoint(1 + _mask, bit == East ? "The east is dark" : bit == West ? "Nothing flies" : "The canal is wet"); if (n == 1) Mend(0.2f);
            switch (bit)
            {
                case East: Cue("ilse", "That's the lamps. They can't see you. You can't see much either.", "dispatch", "We are experiencing darkness. Please remain visible."); break;
                case West: Cue("jory", "They just stopped. Like somebody said so.", "dispatch", "Air services are suspended. Ground services will attend you shortly."); break;
                default: Cue("ilse", "Eleven thousand tonnes a minute. Stay out of the canal.", "brakka", "That's a hover road."); break;
            }
            if (n == 2 && !_called) { yield return Until(() => Director.CurrentLine == null && Director.LinesWaiting == 0 || _mask == All); if (_mask != All) yield return Call(); }
            if (_mask != All) Run(Answer(n));
        }
        /// <summary>The garrison answers with more each time, and with whatever it has left to send it with.</summary>
        IEnumerator Answer(int n)
        {
            yield return Wait(4); if (_mask == All) yield break; if (n == 1) Chatter("oda", "One. Company on the road."); else Chatter("oda", "Two. That's most of what they have.");
            var ids = new List<string>(n == 1 ? new[] { "bailiff", "assessor", "bailiff" } : new[] { "bailiff", "assessor", "bailiff", "assessor", "bailiff" }); if ((_mask & West) == 0) ids.AddRange(n == 1 ? new[] { "notary", "notary", "notary" } : new[] { "notary", "summons" }); if (Hard && n == 2) ids.Add("collector");
            int k = 0; foreach (var id in ids) { if (_mask == All) yield break; var u = Enter(id, k / 4); if (u != null) u.Brain.SetOrder(Order.AttackMove(Me)); k++; yield return Wait(0.9f); }
        }
        Vector2 Me => Squad.Active != null ? Squad.Active.Position : V(75, 60);
        static readonly Vector2[] Ways = { V(75, 3), V(22, 40), V(128, 40), V(16, 106), V(134, 106), V(34, 119), V(116, 119), V(75, 93) };
        /// <summary>From the nearest way in that nobody is looking at.</summary>
        Unit Enter(string id, int skip)
        {
            Vector2 me = Me, best = Ways[0]; float bd = 1e9f; for (int pass = 0; pass <= skip; pass++) { Vector2 had = best; float floor = pass == 0 ? 0 : bd; bd = 1e9f; foreach (var w in Ways) { float d = (w - me).magnitude; if (d < 27 || d <= floor + 0.01f || Waves.Seen(w, 2)) continue; if (d < bd) { bd = d; best = w; } } if (bd > 1e8f) { best = had; break; } }
            var def = UnitCatalog.Get(id); return Enemy(id, World.Nav.NearestWalkable(best + Random.insideUnitCircle * 2, def.Move, def.Radius), Proj.Heading(me - best), "answer");
        }

        // ---- the call
        IEnumerator Call()
        {
            _called = true; _calling = true; var hushed = new List<Unit>(); Director.HushLines(); AudioDirector.SetIntensity(0); AudioDirector.Music(null, 3); Perception.StandDown();
            foreach (var u in new List<Unit>(Unit.All)) { if (u.HoldFire) continue; u.HoldFire = true; hushed.Add(u); if (u.Team == Team.Authority && u.Brain != null && u.Def.Move != MoveKind.Static && (u.Position - Me).sqrMagnitude < 900) u.Brain.SetOrder(Order.Retreat(World.Nav.NearestWalkable(u.Position + (u.Position - Me).normalized * 26, u.Def.Move, u.Def.Radius))); }
            yield return Wait(1.5f); yield return Say("dispatch", "All units, please hold. A call is being placed on your behalf."); yield return Wait(0.8f); yield return Say("oda", "Guns down. Let her talk."); Mend(0.35f); yield return Wait(2.2f);
            yield return Say("lyle", "Marshal. Hesper Lyle. I thought one of us should be polite enough to ring."); yield return Wait(1.8f);
            yield return Say("lyle", "There are two hundred and six thousand people in the Basin. I can move nineteen thousand.", 7); yield return Wait(2.8f);
            yield return Say("lyle", "I have done the sum every morning for six years. So I bought them mornings. What are you going to buy them?", 8); yield return Wait(4.5f);
            yield return Say("ilse", "The number's right. I checked it for her."); yield return Wait(1.4f); yield return Say("brakka", "She always sounds kind."); yield return Wait(1.6f);
            yield return Say("dispatch", "Thank you for holding. Recovery will now resume."); _calling = false; foreach (var u in hushed) if (u != null && u.Alive) u.HoldFire = false; AudioDirector.Music(Def.Ambience.MusicId, 2);
        }

        // ---- who is where
        bool _garrisoned; Unit Put(string id, float x, float y, float heading, string tag, float guard = 12) { var d = UnitCatalog.Get(id); var u = Enemy(id, d.Move == MoveKind.Static ? V(x, y) : World.Nav.NearestWalkable(V(x, y), d.Move, d.Radius), heading, tag); if (d.Move != MoveKind.Static) u.Brain.SetOrder(Order.Guard(u.Position, guard)); return u; }
        void Garrison()
        {
            _garrisoned = true; bool e = (_mask & East) == 0, w = (_mask & West) == 0, n = (_mask & North) == 0;
            if (e) { Put("ledger", 112, 64.6f, 240, "guns_east"); Put("ledger", 136.6f, 72, 220, "guns_east"); Put("ledger", 126.5f, 92, 200, "guns_east"); Put("tollgun", 126.4f, 59.6f, 270, "guns_east"); Put("assessor", 118, 93, 250, "east"); Put("assessor", 133.6f, 76, 260, "east"); Put("assessor", 117, 80.4f, 190, "east"); var p = Put("bailiff", 131, 64, 90, "east"); p.Brain.SetOrder(Order.Patrol(V(131, 60), V(131, 99))); Put("bailiff", 124, 70.4f, 270, "east"); }
            if (w) { Put("tollgun", 23.6f, 59.6f, 270, "guns_west"); Put("tariff", 33, 79, 0, "guns_west"); Put("assessor", 21, 71, 280, "west"); Put("bailiff", 28, 89, 300, "west"); Put("bailiff", 14, 90, 300, "west"); for (int i = 0; i < 6; i++) Put("notary", 18 + i % 3 * 7, 68 + i / 3 * 20, 270, "drones", 16); var s = Put("summons", 40, 70, 60, "drones"); s.Brain.SetOrder(Order.Patrol(V(46, 62), V(75, 56), V(104, 62), V(104, 100), V(75, 112), V(46, 100))); }
            if (n) { Put("tollgun", 66.4f, 123.4f, 180, "guns_north"); Put("tollgun", 84, 123.4f, 0, "guns_north"); Put("assessor", 54, 121, 200, "north"); Put("assessor", 96, 121, 340, "north"); Put("auditor", 43.4f, 130, 270, "north"); Put("auditor", 96, 127, 270, "north"); Put("bailiff", 60, 124, 180, "north"); Put("bailiff", 33, 121, 190, "north"); }
            if (_mask == 0) { Put("tollgun", 72, 47.4f, 270, "front"); Put("bailiff", 76, 46, 270, "front", 9); Put("bailiff", 79, 50, 270, "front", 9); }
            Put("tollgun", 71.4f, 66.8f, 270, "yard"); Put("tollgun", 78.6f, 66.8f, 270, "yard"); Put("assessor", 66, 81.5f, 180, "yard", 9); Put("assessor", 84, 81.5f, 0, "yard", 9); _yardUp = true;
        }
        /// <summary>While the west has power the field keeps putting drones up, two at a time.</summary>
        IEnumerator Pads_()
        {
            int k = 0; while ((_mask & West) == 0)
            {
                yield return Wait(24); if ((_mask & West) != 0 || _calling) continue; int up = 0; foreach (var u in Unit.All) if (u.Def.Id == "notary") up++; if (up > 4) continue; Vector2 p = Pads[k++ % Pads.Length]; Fx.Play("updraft", p); for (int i = 0; i < 2; i++) { var u = Enemy("notary", p + V(i - 0.5f, 0), 90, "drones"); u.Brain.SetOrder((Me - WestSub).sqrMagnitude < 1600 ? Order.AttackMove(Me) : Order.Guard(p + V(6, 4), 14)); }
            }
        }

        // ------------------------------------------------------------------ 3. what is left of them
        IEnumerator Yard()
        {
            if (Director.Find("intact") == null) Keep(); Dark(); Checkpoint(YardStage, "All three are down"); PatchUp(0.25f); if (!_yardUp) { _garrisoned = true; Garrison(); } yield return Wait(_last == North ? 7 : 3);
            int k = 0; foreach (var r in new (string, float, float, float)[] { ("collector", 75, 91, 270), ("assessor", 70, 89, 270), ("assessor", 80, 89, 270), ("bailiff", 66, 70, 270), ("bailiff", 85, 73, 270), ("bailiff", 63, 95, 270), ("assessor", 82, 73, 270) }) { if (!Hard && k++ > 5) break; var at = V(r.Item2, r.Item3); if (Waves.Seen(at, 0)) at = V(75, 95); Put(r.Item1, at.x, at.y, r.Item4, "yard", 11); }
            Goal("yard", "Take the switchyard", YardMarks); var goal = Director.Find("yard"); Cue("ilse", "All three. The yard is on its own batteries now.", "oda", "One breaker, in the control house. Then it's quiet.");
            int full = Mathf.Max(1, Unit.CountTag("yard")); bool inside = false, half = false; while (Unit.CountTag("yard") > 0)
            {
                int left = Unit.CountTag("yard"); goal.Progress01 = (1 - left / (float)full) * 0.75f; if (!inside && SquadIn("yard")) { inside = true; Perception.ForceStealth = false; Perception.RaiseAlarm(House, 40); Chatter("dispatch", "You are entering a restricted yard. Please wipe your tracks."); }
                if (!half && left <= full / 2) { half = true; Chatter("brakka", "They're staying. Brave idiots."); } yield return null;
            }
            foreach (var u in new List<Unit>(Unit.All)) if (u.Team == Team.Authority && (u.Position - House).sqrMagnitude < 2500) u.Brain?.SetOrder(Order.Retreat(V(75, 3)));
            var hook = Hook.At(House + V(0, -5.2f), 4.2f, 6).Cable(House + V(0, -2.2f), 1.6f); hook.StillSpeed = 2.2f; _hook = hook; goal = Goal("yard", "Pull the breaker at the control house", hook.Markers); Director.HushLines(); Chatter("oda", "That's the last of them. Somebody pull the breaker."); while (!hook.Done) { goal.Progress01 = 0.75f + 0.25f * hook.Progress01; yield return null; }
            _hook = null; goal.Progress01 = -1; Complete("yard"); Run(Whole()); yield return Out();
        }
        /// <summary>A moment after the main job, so the two flags do not come down on top of each other.</summary>
        IEnumerator Whole() { yield return Wait(1.6f); if (Director.RigsLost == 0) Complete("intact"); }
        Hook _hook; IEnumerable<Vector2> YardMarks() { if (_hook != null) return _hook.Markers(); var l = new List<Vector2>(); foreach (var u in Unit.All) if (u.Tag == "yard") l.Add(u.Position); return l; }
        /// <summary>The breaker goes over, the yard goes dark, and then the lamps along the top of the wall, one after another, all the way across.</summary>
        IEnumerator Out()
        {
            foreach (var r in Squad.Rigs) r.Invulnerable = true; foreach (var u in new List<Unit>(Unit.All)) if (u.Team == Team.Authority) u.HoldFire = true; AudioDirector.Play("bump", House); AudioDirector.Play("impact_arc", House); Fx.Shake(0.35f, House); Sites.Here.Blackout(House, 44, 18, false, House); Run(Fail(3)); World.FadeAmbience(Level(4), 4); Numbers(4); AudioDirector.Music(null, 3); AudioDirector.Ambient("amb_water"); yield return Wait(3.4f);
            Squad.InputEnabled = false; Pan(75, 134, 17); yield return Wait(3); Lamps.Here.Douse("wall", V(40, WallY), 17); foreach (var p in World.Tagged("gates")) Sites.Here.Douse(p, Mathf.Abs(p.Position.x - 40) / 17); foreach (var p in World.Tagged("lock")) Sites.Here.Douse(p, 2);
            for (int i = 0; i < 9; i++) { Vector2 at = V(42 + i * 8, WallY); AudioDirector.Play("bump", at, 0.85f); if (i != 4) { bool big = i % 3 == 0; Weep.At(at + V(Random.Range(-2.5f, 2.5f), Random.Range(-0.4f, 1.6f)), Random.Range(2.6f, 4), big ? 1.3f : 0.6f, new Color(0.50f, 0.60f, 0.68f, 0.85f), 1.2f + i * 0.2f); if (big) AudioDirector.Play("splash_large", at, 0.35f); } yield return Wait(0.44f); }
            yield return Wait(1.6f); AudioDirector.Play("thunder", LockGate, 0.5f); Fx.Shake(0.25f, CameraRig.I.Center); yield return Say("ilse", "Nothing's holding the sluices shut now. Only rust, and us."); yield return Wait(2.4f);
        }
    }
}
