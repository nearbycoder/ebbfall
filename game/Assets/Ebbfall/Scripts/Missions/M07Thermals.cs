using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>Thermals: learn to fly, stop the pumps, lose sight of Jory for four seconds, win the sky, and see what is holding the sea back.</summary>
    public partial class M07Thermals : MissionScript
    {
        const int Needed = 4; static readonly Vector3[] Rising = { new Vector3(22, 45, 5.5f), new Vector3(58, 38, 5.5f), new Vector3(86, 49, 5.5f), new Vector3(121, 45, 5.5f), new Vector3(110, 68, 5), new Vector3(70, 99, 5), new Vector3(63, 125, 5), new Vector3(83, 147, 5), new Vector3(68, 174, 5.5f), new Vector3(36, 118, 5) };
        static readonly Vector3[] Roosts = { new Vector3(83, 40, 3), new Vector3(99, 70, 2.5f), new Vector3(50, 110, 3), new Vector3(93, 140, 2.5f), new Vector3(52, 186, 3) };
        /// <summary>Batteries stand back from the rim: they cover the sky above the canyon but cannot look down into it.</summary>
        static readonly Vector2[] Battery = { V(112, 88), V(52, 90), V(80, 116), V(42, 122), V(96, 144), V(46, 168) };
        Site[] _masts; GatesView _gates; Unit _jory; int _down; bool _crewOut;

        public override float StartHeading(int stage) => stage == 0 ? 26 : stage == 4 ? 75 : 110;
        public override void Prepare(int stage)
        {
            CanyonSky.Create(Deep); foreach (var t in Rising) CanyonSky.I.AddThermal(V(t.x, t.y), t.z); foreach (var r in Roosts) CanyonSky.I.AddRoost(V(r.x, r.y), r.z, 12);
            _gates = GatesView.Create(); _masts = new Site[6]; var s = Sites.Here;
            for (int i = 0; i < 6; i++)
            {
                int k = i; _masts[i] = s.Add("mast" + i, "mast" + i).Lamps("lamps" + i).Powers("battery" + i).Toughness(430).Spread(14).Then(_ => MastDown(k)); s.Wires(new[] { Mast(i) + V(0, 0.4f), Battery[i] }, 4.6f, "mast" + i, 0.28f, 1.9f);
            }
            if (stage > 1) for (int i = 0; i < Needed; i++) { s.Fall(_masts[i], true); _down++; }
            if (stage > 1) World.SetWater(Slurry - 0.22f * _down);
            foreach (var c in Caches) if (stage <= 1) Battle.Ensure().Pickups.Drop(V(c.x, c.y), (int)c.z); Narrows.Close();
        }
        /// <summary>Things left lying about for anyone who goes and looks: on the far mesas, under the arch, in the bones.</summary>
        static readonly Vector3[] Caches = { new Vector3(17, 110, 20), new Vector3(121, 66, 12), new Vector3(47, 75, 12), new Vector3(123, 121, 24), new Vector3(14, 156, 12), new Vector3(12, 186, 20), new Vector3(98, 27, 12) };
        /// <summary>Nothing flies into the haze behind the ridge: the air there turns you round.</summary>
        public override void Tick() { if (Squad == null) return; foreach (var m in _masts) if (!m.Down) SquadmateBrain.HelpWith(m.Parts[0]); foreach (var r in Squad.Rigs) if (r.IsAir && r.Position.y > 191) { var p = r.Position; p.y = Mathf.MoveTowards(p.y, 191, (p.y - 191) * 3 * Time.deltaTime); r.Position = p; if (r.Velocity.y > 0) r.Velocity = new Vector2(r.Velocity.x, r.Velocity.y * Mathf.Exp(-6 * Time.deltaTime)); } }
        public override IEnumerator[] Stages() => new[] { Fly(), Pumps(), Crew(), Sky(), Ridge() };

        // ------------------------------------------------------------------ 1. the joy of it
        IEnumerator Fly()
        {
            // Five columns of warm air lead round the south rim to the mouth of the canyon. Nothing here shoots.
            var sky = CanyonSky.I; const int Rides = 5; IEnumerable<Vector2> next() { for (int i = 0; i < Rides; i++) if (!sky.Columns[i].Felt) return new[] { sky.Columns[i].At }; return World.Zone("mouth") is var z ? new[] { z.Center } : null; }
            Goal("fly", "Ride the warm air north", next, Rides); foreach (var c in Rising) if (System.Array.IndexOf(Rising, c) < Rides) Battle.Ensure().Pickups.Drop(V(c.x, c.y), 8); yield return Wait(1.2f);
            Chatter("oda", "Strip's clear. It stops before the ground does.");
            int ridden = 0; bool gulls = false; while (!SquadIn("mouth"))
            {
                var a = Squad.Active; int n = 0; for (int i = 0; i < Rides; i++) if (sky.Columns[i].Felt) n++; if (n != ridden) { ridden = n; Progress("fly", Mathf.Min(n, Rides - 1)); if (n == 1) Cue("ilse", "That's a thermal. Warm rock, rising air. Let it carry you."); if (n == 2) Aside("jory", "We'll take the road. You look very small from here."); if (n == 4) Aside("oda", "Forty metres of nothing under you. Measured."); }
                if (a != null && !gulls && (a.Position - V(83, 40)).sqrMagnitude < 81) { gulls = true; Aside("nan", "Mind the gulls. They were here first."); } yield return null;
            }
            Complete("fly"); Checkpoint(1, "The canyon mouth");
        }

        // ------------------------------------------------------------------ 2. six masts, any order
        IEnumerator Pumps()
        {
            Goal("masts", "Bring down the pumping masts", StandingMasts, Needed); Extra(); for (int i = 0; i < 6; i++) Lay.Beckon("mast" + i); Run(Sites.Teach(PlayerAction.Secondary, "bombs, right over the mast", u => u.Def.Id == "petrel", _masts));
            Unit Gun(string id, Vector2 p, string tag, float h = 270) => Enemy(id, World.Nav.NearestWalkable(p, MoveKind.Tracked, 1.4f), h, tag);
            for (int i = 0; i < 6; i++) Gun("tariff", Battery[i], "battery" + i);
            Guard(0, null, "bailiff", "bailiff"); Guard(1, null, "assessor", "bailiff"); Guard(2, null, "notary", "notary", "notary"); Guard(3, null, "assessor", "bailiff", "bailiff"); Guard(4, "bailiff", "notary", "notary", "notary", "assessor"); Guard(5, "assessor", "collector", "bailiff", "bailiff");
            Gun("tollgun", Spot(100, -3.5f), "guard3"); Gun("tollgun", Spot(136, -4), "guard5");
            for (int i = 0; i < 3; i++) { var u = Enemy("usher", Spot(62 + i * 34, 3.6f), 90, "usher"); u.Brain.SetOrder(Order.Patrol(Spot(50 + i * 34, 3.6f), Spot(72 + i * 34, 3.6f))); }
            SpawnJory(V(27, 66)); Run(FollowAlong());
            Cue("ilse", "Each mast feeds the battery above it. Drop the mast and the battery goes quiet.", "oda", "Six masts. Four stops the slurry. Six makes a point.");
            bool rim = false, rack = false; while (_down < Needed)
            {
                if (!rack && _down < 2 && Squad.Active != null && Squad.Active.Def.Id == "petrel" && Director.LinesWaiting == 0) foreach (var m in _masts) if (!m.Down && m.Hp01 < 0.92f) { rack = true; Chatter("jory", "Fly right over it and let the bombs go. That's what the rack's for."); break; }
                if (!rim && Squad.Active != null && Squad.Active.MissilesInbound > 0) { rim = true; Chatter("brakka", "Stay below the rim."); } yield return null;
            }
            float calm = 0; while (calm < 2.2f) { calm = Squad.Active != null && Time.time - Squad.Active.LastHitAt > 3 && Squad.Active.MissilesInbound == 0 && Unit.Nearest(Squad.Active.Position, 15, u => u.Team == Team.Authority && !u.Def.Id.StartsWith("tariff")) == null ? calm + Time.deltaTime : 0; if ((_wait += Time.deltaTime) > 14) break; yield return null; }
            Checkpoint(2, "Slurry's stopped"); Mend(0.35f);
        }
        float _wait; static bool Hard => Balance.Level == Difficulty.Squall;
        /// <summary>The breather after a checkpoint. On Squall there is less time to weld.</summary>
        void Mend(float share) => PatchUp(Hard ? share * 0.5f : share);
        /// <summary>The favour: all six. It is put up again after a retry, and keeps quiet while somebody is down or the gunships are in.</summary>
        void Extra() { if (Director.Find("all") != null) return; Goal("all", "Bring down all six masts", () => Director.Stage == 2 || Director.Stage == 3 ? System.Array.Empty<Vector2>() : StandingMasts(), 6, true); Progress("all", _down); }
        IEnumerable<Vector2> StandingMasts() { var l = new List<Vector2>(); foreach (var m in _masts) if (!m.Down) l.Add(m.At); return l; }
        /// <summary>Who stands by a mast; `more` only turns out on Squall.</summary>
        void Guard(int mast, string more, params string[] ids) { if (Hard && more != null) { System.Array.Resize(ref ids, ids.Length + 1); ids[ids.Length - 1] = more; } var l = Group("guard" + mast, null, Mast(mast) + V(MastAt[mast].y > 0 ? 5 : -5, -4), 4, ids); foreach (var u in l) u.Brain.SetOrder(Order.Guard(u.Position, 12)); }
        void MastDown(int i)
        {
            _down++; Progress("masts", _down); Progress("all", _down); Tide.Here.Rise(Slurry - 0.22f * _down, 9); Fx.Play("splash_big", Mast(i) + V(MastAt[i].y > 0 ? -4 : 4, 0), 0, 2); if (Director.Stage != 1) return;
            switch (_down)
            {
                case 1: Chatter("dispatch", "A mast has reported a shortfall. Please remain where you are and be recovered."); break;
                case 2: Chatter("ilse", "Pressure's falling. Somebody at the wall is tapping a dial."); PatchUp(0.2f); Run(Answer(3, Hard ? new[] { "notary", "notary", "notary" } : new[] { "notary", "notary" })); break;
                case 3: Chatter("jory", "I can see bones in the river. Big ones. Can we keep one?"); Run(Answer(5, Hard ? new[] { "notary", "notary", "bailiff", "bailiff" } : new[] { "notary", "notary", "bailiff" })); break;
            }
        }
        /// <summary>The garrison sends something down the canyon from the far end.</summary>
        IEnumerator Answer(float delay, params string[] ids)
        {
            yield return Wait(delay); Vector2 me = Squad.Active != null ? Squad.Active.Position : Mast(2); float s = 148; foreach (var id in ids) { Vector2 at = Spot(s, Random.Range(-3f, 3f)); if ((at - me).sqrMagnitude < 26 * 26) at = Spot(Mathf.Max(40, s - 70), 0); var u = Enemy(id, World.Nav.NearestWalkable(at, UnitCatalog.Get(id).Move, 1), 250, "answer"); u.Brain.SetOrder(Order.AttackMove(me)); yield return Wait(0.5f); }
        }

        // ---- Jory keeps level with the squad along the west rim
        void SpawnJory(Vector2 at) { _jory = Unit.Spawn("kestrel", World.Nav.NearestWalkable(at, MoveKind.Wheeled, 1), 90, Team.Halyard, "jory"); _jory.Label = "Jory"; _jory.Invulnerable = true; }
        IEnumerator FollowAlong()
        {
            var w = new WaitForSeconds(1); while (Director.Stage == 1 && _jory != null && _jory.Alive) { if (Squad.Active != null) { float y = Mathf.Clamp(Squad.Active.Position.y - 4, 62, 138); Vector2 best = WestRoad[0]; foreach (var p in WestRoad) if (p.y > 60 && Mathf.Abs(p.y - y) < Mathf.Abs(best.y - y)) best = p; if ((best - _jory.Position).sqrMagnitude > 25) _jory.Brain.SetOrder(Order.MoveTo(best)); } yield return w; }
        }

        // ------------------------------------------------------------------ 3. four seconds
        IEnumerator Crew()
        {
            Extra();             if (_jory == null || !_jory.Alive) SpawnJory(Mesa + V(-5, -5)); else if ((_jory.Position - Mesa).sqrMagnitude > 900) _jory.Position = World.Nav.NearestWalkable(V(29, 138), MoveKind.Wheeled, 1);
            _jory.Brain.SetOrder(Order.MoveTo(Mesa)); float t = 0; while ((_jory.Position - Mesa).sqrMagnitude > 5 && (t += Time.deltaTime) < 9) yield return null;
            yield return Say("jory", "I can see the whole canyon from up here. There's one battery we never counted. It's"); foreach (var r in Squad.Rigs) r.Invulnerable = true;
            CameraRig.I.Focus = Mesa; CameraRig.I.FocusSize = 10; Squad.InputEnabled = false; yield return Wait(0.5f); AudioDirector.SetIntensity(0); AudioDirector.Music(null, 1.2f);
            var w = WeaponCatalog.Copy("homing_missile"); for (int i = 0; i < 2; i++) { Vector2 from = Mesa + V(19 - i * 3, 11 + i * 3); AudioDirector.Play("fire_missile", from); Battle.Ensure().Shots.Fire(new Shot { W = w, Lock = _jory, Team = Team.Authority, From = from, Aim = Mesa, Dir = (Mesa - from).normalized, FromZ = 5, AimZ = 0.5f, Power = 1, Range = 40 }); yield return Wait(0.28f); }
            yield return Wait(1.5f); Vector2 at = Mesa + V(0.4f, -0.2f); float h = 205; _jory.Frozen = _jory.HoldFire = true; _jory.Hidden = true; _jory.Position = at; _jory.Velocity = Vector2.zero; Battle.PlaceWreck("kestrel", at, h); Fx.Play("explosion_large", at, 0, 1.2f); Fx.Play("debris_metal", at, 0, 1.6f, 1); Fx.Decal("scorch", at, 30, 4, 400); Fx.Shake(0.6f, at); AudioDirector.Play("explosion_large", at); Fx.Loop("smoke_column", at, 1.1f, 90); Fx.Loop("fire_loop", at + V(0.8f, 0.4f), 0.8f, 30);
            _jory.MaxHp = _jory.Hp = Balance.Level == Difficulty.Squall ? 2900 : 1800; yield return Wait(1.6f); CameraRig.I.Focus = null; CameraRig.I.FocusSize = 0; Squad.InputEnabled = true; foreach (var r in Squad.Rigs) r.Invulnerable = false;
            yield return Say("oda", "Jory."); yield return Wait(4);                          // nothing on the radio at all
            yield return Say("jory", "I'm all right. The buggy's a bit... shorter."); AudioDirector.Music(Def.Ambience.MusicId, 2);
            Goal("crew", "Cover the downed crew", () => _crewOut ? new Vector2[0] : new[] { Mesa }); var goal = Director.Find("crew"); _jory.OnDestroyed += (u, d) => { if (!_crewOut) Lose("Jory's crew did not get out."); };
            var hook = Hook.At(Mesa, 5.5f, 12).Cable(at, 0.5f); hook.Slip = 0.12f; hook.StillSpeed = 2.4f; hook.Quick = u => u.Def.Id == "lamprey" ? 2 : 1; Chatter("oda", "Hold still over them and drop the winch. Somebody keep the road.");
            // Whoever is still down in the canyon gets time to come up before anything reaches the wreck.
            bool here() => Squad.Active != null && (Squad.Active.Position - Mesa).sqrMagnitude < 18 * 18; float late = 0; bool raid = false;
            while (!hook.Done) { goal.Progress01 = hook.Progress01; if (!raid && ((late += Time.deltaTime) > 50 || late > 3 && here())) { raid = true; _jory.Invulnerable = false; Run(Raid()); } yield return null; }
            _crewOut = true; goal.Progress01 = -1; Director.HushLines(); Vector2 to = _jory.Position; _jory.Despawn(); _jory = null; Complete("crew"); yield return Say("jory", "I've got the wheel. Only the wheel. I'm keeping it."); Chatter("oda", "Count's right. Everybody's here.");
            // With nobody left to fetch, those still on the road turn round. The ones already here are seen to first.
            float late2 = 0; while ((late2 += Time.deltaTime) < 10 && Squad.Active != null && Unit.Nearest(Squad.Active.Position, 17, u => u.Tag == "raid") != null) yield return null; foreach (var u in new List<Unit>(Unit.All)) if (u.Tag == "raid" && !Waves.Seen(u.Position, 4)) u.Despawn(); Checkpoint(3, "Everybody's here"); Mend(0.25f);
        }
        IEnumerator Raid()
        {
            void Send(Vector2 from, params string[] ids) { if (_crewOut || Director.Over) return; foreach (var u in Group("raid", null, from, 3.5f, ids)) u.Brain.SetOrder(Order.AttackMove(Mesa + Random.insideUnitCircle * 4)); }
            Send(V(29, 182), "bailiff", "bailiff", Hard ? "assessor" : "bailiff"); Send(V(80, 164), "notary", "notary", "notary"); yield return Wait(13); if (_crewOut || Director.Over) yield break; Chatter("brakka", "Road. South. Two more."); Send(V(26, 118), "assessor", "bailiff"); yield return Wait(16); Send(V(27, 184), "assessor", "bailiff"); Send(V(88, 150), "notary", "notary", "notary");
            while (!_crewOut && !Director.Over) { yield return Wait(Balance.Level == Difficulty.Squall ? 27 : 22); Send(Random.value < 0.5f ? V(29, 182) : V(26, 118), "bailiff", "bailiff"); }
        }

        // ------------------------------------------------------------------ 4. out of the sun
        IEnumerator Sky()
        {
            Extra(); yield return Wait(1.5f); yield return Say("dispatch", "An air recovery unit has been assigned to you. Please hover."); Run(Glare()); Chatter("brakka", "Out of the sun.");
            Goal("sky", "Win the sky", TagMarkers("pair"), 2); Vector2 c = CameraRig.I.Center; for (int i = 0; i < 2; i++) { Vector2 at = c + V(-30 - i * 3, 19 + i * 9); at = V(Mathf.Clamp(at.x, 3, W - 3), Mathf.Clamp(at.y, 3, 192)); var u = Enemy("summons", at, 320, "pair"); u.MaxHp *= Hard ? 1.9f : 1.4f; u.Hp = u.MaxHp; u.Brain.SetOrder(Order.AttackMove(c)); }
            foreach (var u in Group("escort", null, c + V(-26, 24), 4, Swarm)) u.Brain.SetOrder(Order.AttackMove(c));
            int left = 2; bool half = false; while ((left = Unit.CountTag("pair")) > 0) { Progress("sky", 2 - left); if (left == 1 && !half) { half = true; Chatter("jory", "One down. The other one's thinking about it."); foreach (var u in Group("escort", null, Spot(150, 0), 3, Swarm)) u.Brain.SetOrder(Order.AttackMove(Squad.Active != null ? Squad.Active.Position : Mesa)); } yield return null; }
            Complete("sky"); yield return Wait(1.2f); yield return Say("oda", "Sky's ours. I've not been able to say that before."); Checkpoint(4, "Sky's ours");
        }
        static string[] Swarm => Hard ? new[] { "notary", "notary", "notary", "notary", "notary" } : new[] { "notary", "notary", "notary" };
        /// <summary>The low sun flares in the corner of the picture while they come in.</summary>
        IEnumerator Glare()
        {
            var g = Proc.Renderer("glare", World.transform, Proc.Glow, Proc.Additive, Layers.Overlay, -90); AudioDirector.Play("gunship_dive", CameraRig.I.Center, 0.8f); float peak = SaveSystem.Data.Settings.ReduceFlashes ? 0.16f : 0.42f;
            for (float t = 0; t < 5.5f; t += Time.deltaTime) { var v = CameraRig.I.View; float k = Mathf.Sin(Mathf.Clamp01(t / 5.5f) * Mathf.PI); g.transform.position = new Vector3(v.xMin + 2, v.yMax - 1, 0); g.transform.localScale = Vector3.one * Mathf.Lerp(16, 40, k); g.color = new Color(1, 0.60f, 0.30f, peak * k); yield return null; } Object.Destroy(g.gameObject);
        }

        // ------------------------------------------------------------------ 5. the last ridge
        IEnumerator Ridge()
        {
            foreach (var u in new List<Unit>(Unit.All)) if (u.Team == Team.Authority && u.Position.y > 168) u.Despawn();
            Extra(); Goal("ridge", "Climb the last ridge", At("ridge")); yield return Wait(2); Chatter("ilse", "Every chart I ever drew for them stops at that ridge."); bool quiet = false;
            while (!SquadIn("ridge") && !(Squad.Active != null && Squad.Active.Position.y > 189.5f)) { if (!quiet && Squad.Active != null && Squad.Active.Position.y > 174) { quiet = true; AudioDirector.Music(null, 4); AudioDirector.SetIntensity(0); } yield return null; }
            Complete("ridge"); yield return _gates.Reveal(this);
            yield return Say("ilse", "There. That's all of it. That's what's holding."); yield return Wait(4.5f);
        }
        internal IEnumerator Still(float seconds) { yield return Wait(seconds); }
    }
}
