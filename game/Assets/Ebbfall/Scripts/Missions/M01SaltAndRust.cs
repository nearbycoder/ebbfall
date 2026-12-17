using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using static Ebbfall.Lay;

namespace Ebbfall
{
    public partial class M01SaltAndRust : MissionScript
    {
        Convoy _haul; int _aboard;
        /// <summary>The morning once the mist has gone.</summary>
        static Ambience Clear(float fog, float light) { var a = Definition.Ambience.Clone(); a.Fog = fog; a.LightIntensity = light; a.GlobalLight = Color.Lerp(a.GlobalLight, new Color(1, 0.93f, 0.82f), 1 - fog * 2); return a; }

        public override bool HoldBack(int stage, string rig) => stage == 0 && rig == "bulwark";
        public override IEnumerator[] Stages() => new[] { First(), Seals(), Camp(), Friendly(), Salt(), HomeRun() };
        public override void Prepare(int stage)
        {
            if (stage >= 1) { Gone("plug"); Gone("drum"); Gone("junk"); Gone("junkpile"); }
            if (stage >= 2) { Gone("seal1"); Gone("cond1"); }
            if (stage >= 3) Gone("campfuel"); if (stage >= 4) { Gone("seal"); Gone("cond2"); }
            _aboard = stage < 2 ? 0 : stage < 4 ? 1 : 2; if (stage >= 5) Gone("cond3"); if (stage >= 2) World.FadeAmbience(Clear(0.16f, 1.16f), 0.1f); Caches();
        }

        /// <summary>The hauler, made where this stage expects it when starting cold.</summary>
        void Hauler(Vector2[] path, float at)
        {
            if (_haul != null) { if (_haul.Path != path) _haul.Take(path); return; }
            _haul = Convoy.Spawn("hauler", path, at, 6, "Agnes"); _haul.Armour = 0.45f; _haul.Mends = 13; _haul.Speed = 0.95f; _haul.EscortRange = 0; _haul.StopRange = 8; _haul.Lost += t => { if (!Director.Over) Lose("The hauler is gone, and the water with it."); };
        }
        Vector2 Bed() => _haul.Trucks[0].Alive ? _haul.Trucks[0].Unit.Position : Vector2.zero;
        bool Cannon() { foreach (var r in Squad.Rigs) if (r.Def.Id == "bulwark") return true; return false; }
        bool Driving(string id) => Squad.Active != null && Squad.Active.Def.Id == id;
        int Foes(string tag) => Unit.CountTag(tag);
        static List<Vector2> One(Vector2 p) => new List<Vector2> { p };

        // ---------------------------------------------------------------- 0: alone, at first light
        IEnumerator First()
        {
            Squad.SetDeckGunCharges(0); var rig = Squad.Active; rig.Position = new Vector2(2.6f, 9.6f);
            yield return Look.DriveIn(rig, new[] { new Vector2(9, 12.6f), new Vector2(15, 15.6f), new Vector2(20, 17) }, new Vector2(22, 19), 13.5f);
            Goal("open", "Open the wreck of the Ada Merrow", WayIn); Run(Hint.Show(PlayerAction.Move, "drive", () => rig == null || (rig.Position - new Vector2(20, 17)).sqrMagnitude > 30, 9999, 0.4f)); Run(Talk());
            // A heap of somebody's belongings on the road, with fuel in it.
            yield return Until(() => Boom("junk", Junk) || Waves.Seen(Junk[0], -1.2f) || Past());
            if (!Boom("junk", Junk)) { Cue("jory", "Track's blocked. Old fuel drums."); Run(Shoot()); }
            yield return Until(() => Boom("junk", Junk) || Past()); if (Boom("junk", Junk)) { Blast("junkpile", new Vector2(31, 49)); yield return Wait(0.7f); if (!Past()) Cue("jory", "Not that old, then."); }
            // The first Authority machine anyone meets: small, busy, and not looking for a fight.
            var counter = Enemy("notary", new Vector2(38, 66.5f), 250, "counter"); counter.HoldFire = true; counter.Brain.SetOrder(Order.Patrol(new Vector2(33, 61), new Vector2(43, 69), new Vector2(51, 62))); yield return Until(() => Near(new Vector2(40, 63), 15) || counter == null || !counter.Alive);
            if (counter != null && counter.Alive) { Cue("jory", "Something small's flying about up there.", "oda", "A Notary. It counts things. Stop it counting."); yield return Until(() => counter == null || !counter.Alive || Past()); }
            if (counter == null || !counter.Alive) Aside("jory", "It had a little rubber stamp on it."); else counter.Brain.SetOrder(Order.Retreat(new Vector2(96, 120)));
            // It had already told somebody. Two cars come down off the rise, and there is nobody out here yet but the Kestrel: this is where it learns to jink.
            bool Early() => Squad.Active != null && Squad.Active.Position.x < 64; if (Early()) yield return Wait(1.4f);
            if (Early())
            {
                Group("call", Order.AttackMove(Squad.Active.Position), new Vector2(Mathf.Max(72, Squad.Active.Position.x + 17), 67), 2.4f, "bailiff", "bailiff"); AudioDirector.Play("horn", new Vector2(62, 66)); Cue("jory", "Cars. Two, coming off the rise!", "oda", "Keep moving. They aim where you were."); bool fresh = true;
                Run(Hint.Show(PlayerAction.Ability, "dash", () => { var a = Squad.Active; fresh &= a == null || a.AbilityReady01 > 0.9f; return !fresh || Foes("call") == 0; }, 20, 2.2f)); yield return Until(() => Foes("call") == 0 || Near(new Vector2(76, 73), 8)); if (Foes("call") == 0) { Cue("jory", "Nobody's ever shot at me before.", "oda", "You'll get used to it. I'm sorry."); yield return Wait(4.5f); }
            }
            // Over the rise: the ship.
            yield return Until(Past); World.FadeAmbience(Clear(0.26f, 1.16f), 14); Run(Look.Toward(new Vector2(98, 87), 0.8f, 17.5f, 6.5f)); Cue("jory", "Oh. Oh, she's enormous.", "oda", "The Ada Merrow. Eleven thousand tonnes. Mostly kettles.");
            Beckon("drum"); yield return Until(() => Boom("drum", Drums) || Near(new Vector2(74, 72), 11) || Near(new Vector2(86, 84), 12)); if (!Boom("drum", Drums)) { yield return Wait(1.5f); if (!Boom("drum", Drums)) { Chatter("oda", "One gap in her side, full of rubbish. And your fuel, in a nice straight line."); Run(Hint.Show(PlayerAction.Primary, "shoot the fuel drums", () => Boom("drum", Drums) || World.Tagged("plug").Count < 5, 9999, 1)); } }
            yield return Until(() => Boom("drum", Drums) || World.Tagged("plug").Count < 5); yield return Domino(); Checkpoint(1, "The Ada Merrow"); yield return Wait(1.5f);
        }
        /// <summary>First point, then pull the trigger. The advice stays up until the drums are gone or the player has found another way round them.</summary>
        IEnumerator Shoot()
        {
            Beckon("junk"); bool Over() => Boom("junk", Junk) || Past(); yield return Hint.Show(PlayerAction.Aim, "aim at the drums", () => Over() || OnDrums(), 9999); if (!Over()) yield return Hint.Show(PlayerAction.Primary, "hold to fire", Over, 9999);
        }
        bool OnDrums() { var a = Squad.Active; if (a == null) return false; Vector2 d = a.Control.AimPoint - a.Position; if (d.sqrMagnitude < 0.5f) return false; foreach (var p in World.Tagged("junk")) if (Vector2.Angle(d, p.Position - a.Position) < 7) return true; return false; }
        bool Boom(string tag, Vector2[] all) => World.Tagged(tag).Count < all.Length;
        bool Past() => Squad.Active != null && Squad.Active.Position.x > 57;
        bool Near(Vector2 p, float r) => Squad.Active != null && (Squad.Active.Position - p).sqrMagnitude < r * r;
        IEnumerable<Vector2> WayIn()
        {
            foreach (var u in Unit.WithTag("call")) return One(u.Position);
            if (World.Tagged("junk").Count == Junk.Length && Squad.Active != null && Squad.Active.Position.x < 55 && Squad.Active.Position.y < 58) return One(Near(Junk[0], 24) || Squad.Active.Position.y > 34 ? World.Tagged("junk")[0].Position : new Vector2(42, 36));
            if (Squad.Active != null && Squad.Active.Position.x < 54) return One(World.Zone("crest").Center); var d = World.Tagged("drum"); return d.Count > 0 ? One(d[0].Position) : One(new Vector2(86, 84));
        }
        IEnumerator Talk()
        {
            yield return Wait(1.6f); Aside("jory", "So this was the bottom. Of all of it.", "oda", "Where you are now, forty metres down. With fish."); yield return Until(() => Near(new Vector2(42, 34), 9) || Past()); if (!Past()) Aside("jory", "I keep looking up. Is that strange?");
        }
        /// <summary>Her own fuel goes up drum by drum, all the way to the rubbish in the hole.</summary>
        IEnumerator Domino()
        {
            var order = new List<Prop>(World.Tagged("drum")); order.Sort((a, b) => a.Position.x.CompareTo(b.Position.x)); Run(Look.Toward(new Vector2(85, 84), 0.55f, 12.5f, 4.2f));
            foreach (var p in order) { yield return Wait(0.24f); if (p != null && !p.Destroyed) p.TakeDamage(new DamageInfo { Amount = 99, Kind = DamageKind.Explosive, Point = p.Position, Direction = Vector2.right }); }
            yield return Wait(0.34f); Vector2 at = new Vector2(87, 87); Fx.Play("explosion_large", at, 0, 1.25f, 0.6f); Fx.Shake(0.75f, at); AudioDirector.Play("explosion_large", at); Blast("plug", at);
            yield return Wait(0.25f); Fx.Play("explosion_medium", at + new Vector2(-1.4f, 1), 0, 1, 1.5f); Fx.Play("collapse", at + Vector2.up, 0, 1); Fx.Loop("smoke_column", at + Vector2.up, 0.8f, 18); yield return Wait(1.1f); Cue("jory", "I'd like it noted that worked.", "oda", "Noted.");
        }
        /// <summary>Off the road, where curiosity goes: the trawler, a drowned submersible in a pond nobody can see, the yard behind her, the barge. The first number is the last stage a cold retry still finds it.</summary>
        static void Caches()
        {
            foreach (var c in new[] { (0, 14.5f, 47.2f, 40), (0, 49.5f, 25f, 25), (0, 64, 69.8f, 25), (4, 98.2f, 112.6f, 50), (4, 110.5f, 109.4f, 40), (4, 82.5f, 110.6f, 30), (4, 161.5f, 88, 30), (5, 86.5f, 46.6f, 60), (5, 94.5f, 44.2f, 45), (5, 90, 38.4f, 30), (5, 143.5f, 46.6f, 40), (5, 149.6f, 50.2f, 25), (5, 121.4f, 53, 25) }) Salvage(c.Item1, new Vector2(c.Item2, c.Item3), c.Item4);
        }

        // ---------------------------------------------------------------- 1: the crawler, the cannon, the first condenser
        IEnumerator Seals()
        {
            Squad.SetDeckGunCharges(0); Hauler(ToFirst, Squad.Rigs.Count > 1 ? 40 : 4); var door = ShellDoor.Make(World.Tagged("seal1"), 2); door.Threshold = 45; Goal("open", "Open the wreck of the Ada Merrow", door.Markers);
            if (Squad.Rigs.Count == 1) { var crawler = Arrive("bulwark", new Vector2(58, 65), 10); Cue("brakka", "Bulwark. Behind you. Don't shoot."); yield return Wait(0.5f); AudioDirector.Play("horn", crawler.Position); yield return Until(() => !crawler.Alive || (crawler.Position - Squad.Active.Position).sqrMagnitude < 110 || Squad.Active == crawler); }
            if (!door.Open) { Cue("brakka", "Authority barrier in that gap. Your guns will be at it all morning. Mine won't."); Run(Breach(door)); } yield return Until(() => door.Open); Complete("open"); yield return Wait(0.6f);
            var c = Pull("cond1", "ring1", 9); Goal("winch", "Winch the condensers onto the hauler", c.Markers, 2); Progress("winch", 0); Cue("oda", "There she is. Stop in the ring and let the winch do it."); yield return c.Wait(); _aboard = 1; Progress("winch", 1); Horn(); Cue("jory", "It's humming. Why is it humming?", "oda", "Because it works."); Checkpoint(2, "One aboard");
        }
        /// <summary>The advice for a plate stays up until the plate is down, and follows whichever rig is being driven. Either will do it; the Bulwark does it in two.</summary>
        IEnumerator Breach(ShellDoor d)
        {
            yield return Wait(1.2f); while (!d.Open)
            {
                bool big = Driving("bulwark"), both = Cannon(); if (!big && both) yield return Hint.Take("bulwark", () => d.Open || d.Left01 < 0.7f);
                big = Driving("bulwark"); if (!d.Open) yield return Hint.Show(PlayerAction.Primary, big ? "put a shell in the barrier" : "keep firing at the barrier", () => d.Open || Driving("bulwark") != big, 9999); yield return null;
            }
        }
        Hook Pull(string cond, string ring, float seconds) { var p = World.Tagged(cond)[0]; var h = Hook.At(P(ring), 4.2f, seconds); h.Slip = 0.15f; h.Tow(p, Bed); return h; }
        void Horn() { if (_haul.Trucks[0].Alive) AudioDirector.Play("horn", Bed()); }

        // ---------------------------------------------------------------- 2: the people who count rivets
        IEnumerator Camp()
        {
            Squad.SetDeckGunCharges(0); Hauler(ToFirst, 60); World.FadeAmbience(Clear(0.16f, 1.16f), 12); var men = Group("camp", Order.Guard(V(101, 105.5f), 6), V(99, 105.5f), 3, Balance.Level == Difficulty.Calm ? new[] { "bailiff", "bailiff" } : Balance.Level == Difficulty.Squall ? new[] { "bailiff", "bailiff", "assessor" } : new[] { "bailiff", "bailiff", "bailiff" }); foreach (var u in Group("camp", null, V(106, 108), 2, "notary", "notary")) u.Brain.SetOrder(Order.Patrol(V(104, 111), V(95, 104), V(111, 104)));
            Goal("camp", "Clear the survey camp behind her", () => { var l = new List<Vector2>(); foreach (var u in Unit.All) if (u.Tag == "camp") l.Add(u.Position); return l; }); yield return Wait(1.6f);
            Cue("oda", "Somebody's camped behind her. They've been numbering her rivets for a month."); bool gun = Cannon(); if (gun && Foes("camp") > 2) Chatter("brakka", "Through the gap you just opened. Or leave me in it, and go round her bow. They'll all be looking at me."); if (gun) Run(Hint.Show(PlayerAction.Order, "tell the squad to hold", () => Squad.Order != SquadOrder.Follow || Foes("camp") < 3, 11, 6));
            yield return Until(() => Foes("camp") < 5 || Near(V(100, 106), 11)); if (World.Tagged("campfuel").Count > 2) Aside("jory", "They've stacked their fuel in the middle of the camp.", "oda", "They're very tidy."); yield return Until(() => Foes("camp") <= 2); if (Foes("camp") > 0) foreach (var u in Unit.WithTag("camp").ToArray()) if (Squad.Active != null) u.Brain.SetOrder(Order.AttackMove(Squad.Active.Position));
            yield return Until(() => Foes("camp") == 0); Complete("camp"); Director.HushLines(); if (Squad.Order != SquadOrder.Follow) Run(Hint.Show(PlayerAction.Order, "call them back", () => Squad.Order == SquadOrder.Follow, 12)); Cue("jory", "This plate says rivet nine thousand and four.", "oda", "Nine thousand and five. They missed one."); Checkpoint(3, "The survey camp"); PatchUp(0.35f); yield return Wait(1);
        }

        // ---------------------------------------------------------------- 3: is it always this friendly
        IEnumerator Friendly()
        {
            Squad.SetDeckGunCharges(0); Hauler(ToSecond, 17); var door = ShellDoor.Make(World.Tagged("seal"), 2); door.Threshold = 45; Goal("winch", "Winch the condensers onto the hauler", door.Markers, 2); Progress("winch", 1); Run(Breach(door)); yield return Until(() => door.Open);
            var c = Pull("cond2", "ring2", 20); bool started = false; c.OnStart = u => started = true; Goal("winch", "Winch the condensers onto the hauler", c.Markers, 2); Progress("winch", 1); yield return Until(() => started || c.Done); yield return Wait(1);
            Cue("dispatch", "Good morning! You are removing registered salvage. Please remain still for collection."); yield return Wait(2.4f);
            Wave("first", East, "bailiff", "bailiff"); yield return Until(() => Foes("first") <= 1 || Seen("first")); Aside("jory", "Is it always this friendly?", "brakka", "Wait.");
            yield return Until(() => Foes("first") == 0); yield return Wait(1.5f); Wave("swarm", North, "notary", "notary", "notary", "notary", "notary"); yield return Until(() => Foes("swarm") == 0 || Seen("swarm")); if (Foes("swarm") > 0 && Squad.Rigs.Count > 1) Run(Hint.Take("kestrel", () => Foes("swarm") == 0, 9, 0, "take the Kestrel, it hits drones"));
            yield return Until(() => Foes("swarm") <= 1); yield return Wait(1); Wave("last", East, "bailiff", "bailiff"); yield return Wait(2.5f); Wave("last", West, Balance.Level == Difficulty.Calm ? new[] { "bailiff" } : new[] { "bailiff", "bailiff", "notary", "notary" }); yield return Until(() => Seen("last") || Foes("last") == 0); if (Foes("last") > 0) Aside("brakka", "Both sides. Somebody trained them.");
            yield return Until(() => Foes("last") + Foes("swarm") == 0); yield return c.Wait(); _aboard = 2; Progress("winch", 2); Horn(); Checkpoint(4, "Two aboard"); PatchUp(0.25f); bool leaking = false; foreach (var u in Squad.Rigs) leaking |= u.Hp01 < 0.75f; if (leaking) Aside("oda", "You're leaking. Park beside Agnes, she carries a welder.");
        }
        static readonly Vector2 East = new Vector2(129, 59), North = new Vector2(104, 116), West = new Vector2(56, 65);
        void Wave(string tag, Vector2 from, params string[] ids) => Group(tag, Order.AttackMove(Squad.Active != null ? Squad.Active.Position : P("ring2")), from, 3, ids);
        bool Seen(string tag) { foreach (var u in Unit.All) if (u.Tag == tag && Waves.Seen(u.Position, -1)) return true; return false; }

        // ---------------------------------------------------------------- 4: the third one, in the open
        IEnumerator Salt()
        {
            Squad.SetDeckGunCharges(0); Hauler(ToFork, 2); yield return Wait(Director.LinesWaiting > 0 || Director.CurrentLine != null ? 4 : 0.8f); Cue("oda", "There's a third, out on the salt. In the open. I'm not asking.", "jory", "She's asking.");
            var ring = Pull("cond3", "ring3", 14); bool sent = false, done = false; float heard = Time.time + 9; ring.OnDone = u => done = true; Goal("third", "Bring all three condensers", ring.Markers, 0, true); Goal("home", "Bring the hauler home to the Constancy", At("mouth"));
            // Nobody loses the third by driving faster than Oda talks.
            while (!done && (Time.time < heard || !SquadIn("mouth") || Foes("salt") > 0)) { if (!sent && SquadIn("pan")) { sent = true; _haul.Take(ToPan); Run(Collection()); } yield return null; }
            if (done) { _aboard = 3; Complete("third"); Horn(); Cue("jory", "Three! That's all three!"); yield return Until(() => Foes("salt") == 0); } else { FailGoal("third"); ring.Open = false; Cue("oda", "Leave it, then. Two is two."); yield return Wait(2.4f); }
            Checkpoint(5, "The old channel"); PatchUp(0.25f);
        }
        IEnumerator Collection()
        {
            yield return Wait(1.5f); Vector2 over = new Vector2(127, 107); Wave("salt", over, "assessor", "bailiff"); if (Balance.Level != Difficulty.Calm) Wave("salt", East, "bailiff"); yield return Until(() => Seen("salt") || Foes("salt") == 0); if (Foes("salt") == 0) yield break;
            yield return Nose("salt");
        }
        bool _nose;
        /// <summary>The first Assessor anyone meets, on the salt or at the ford: what the Bulwark is for.</summary>
        IEnumerator Nose(string tag)
        {
            if (_nose || !Cannon()) yield break; _nose = true; Cue("brakka", "Assessor. Thick plate in front. So is mine."); Run(Hint.Take("bulwark", () => Foes(tag) == 0, 10)); yield return Until(() => Driving("bulwark") || Foes(tag) == 0); if (Foes(tag) == 0) yield break; yield return Wait(0.8f); Run(Hint.Show(PlayerAction.Ability, "brace, nose to the gun", () => Squad.Active == null || Squad.Active.Braced || Foes(tag) == 0, 12));
        }

        // ---------------------------------------------------------------- 5: home along the channel
        IEnumerator HomeRun()
        {
            Squad.SetDeckGunCharges(0); Hauler(_haul != null && Bed().x > 137 ? PanHome : Home, 2); _haul.EscortRange = 20; _haul.StopRange = 0; _haul.Speed = 0.8f; Goal("home", "Bring the hauler home to the Constancy", _haul.Markers); World.FadeAmbience(Clear(0.22f, 1.14f), 10);
            Cue("oda", "Down the old channel. It was a river, under a sea, once. Keep the hauler in sight.");
            // A road block on the ford, with a form to fill in.
            Group("ford", Order.Guard(new Vector2(130, 44), 8), new Vector2(130, 44.5f), 2, Balance.Level == Difficulty.Calm ? new[] { "assessor" } : Balance.Level == Difficulty.Squall ? new[] { "assessor", "bailiff", "bailiff" } : new[] { "assessor", "bailiff" }); yield return Until(() => Bed().y < 63.5f || Foes("ford") == 0); if (Foes("ford") > 0 || World.Tagged("ford").Count > 4) { _haul.Halt = true; Cue("dispatch", "This road is closed for your convenience. Please queue."); Run(Queue()); Goal("home", "Break the road block", () => Foes("ford") > 0 ? One(Unit.WithTag("ford")[0].Position) : World.Tagged("ford").Count > 0 ? One(World.Tagged("ford")[0].Position) : One(Bed())); }
            yield return Until(() => Foes("ford") == 0); if (World.Tagged("ford").Count > 4) { Beckon("ford"); Beckon("fordfuel"); yield return Wait(0.5f); Aside("brakka", "Now the barriers."); Run(Hint.Show(PlayerAction.Primary, "shoot the barriers", () => World.Tagged("ford").Count < 5 || World.Tagged("fordfuel").Count < 3, 9999, 1)); } yield return Until(() => World.Tagged("ford").Count < 5 || World.Tagged("fordfuel").Count < 3); yield return Wait(0.35f); Blast("fordfuel", new Vector2(131, 46)); Blast("ford", new Vector2(131, 46)); _haul.Halt = false; Goal("home", "Bring the hauler home to the Constancy", _haul.Markers);
            yield return Until(() => Bed().y < 50); Wave("run", new Vector2(106, 45.5f), "notary", "notary", "notary"); Wave("run", new Vector2(151, 43), "bailiff");
            yield return Until(() => Bed().y < 40); World.FadeAmbience(Clear(0.12f, 1.2f), 9); Run(Look.Toward(new Vector2(167, 25), 0.6f, 15.5f, 6)); Cue("jory", "Lamps. I can see the lamps."); yield return Wait(2.5f);
            // What Dispatch sends when the forms run out: too thick to argue with, too slow to dodge what the Constancy has been saving.
            var column = Group("column", Order.FollowPath(Pursuit), new Vector2(128.5f, 62), 1, "collector"); foreach (var u in Group("column", null, new Vector2(128, 66), 2.2f, Balance.Level == Difficulty.Calm ? new[] { "bailiff", "bailiff" } : Balance.Level == Difficulty.Squall ? new[] { "bailiff", "bailiff", "assessor", "bailiff" } : new[] { "bailiff", "bailiff", "bailiff" })) { u.Brain.SetOrder(Order.Escort(column[0], 4)); column.Add(u); }
            yield return Until(() => Seen("column") || Foes("column") == 0 || _haul.AllArrived); Run(Look.Toward(new Vector2(140, 39), 0.4f, 13, 4));
            Squad.SetDeckGunCharges(1); Goal("home", "Bring the hauler home to the Constancy", () => Foes("column") > 0 && _haul.AllArrived ? One(Mid(column)) : _haul.Markers());
            Director.HushLines(); yield return Say("oda", "Marshal. Put a mark on them. I've been saving this one."); Run(Hint.Show(PlayerAction.DeckGun, "call the deck gun", () => Squad.DeckGunCharges == 0 || Foes("column") == 0, 25));
            yield return Until(() => Squad.DeckGunCharges == 0 || Foes("column") == 0); if (Squad.DeckGunCharges == 0) { yield return Wait(3.4f); Aside("jory", "That came from the house."); }
            yield return Until(() => _haul.AllArrived && Foes("column") + Foes("run") == 0); Complete("home"); foreach (var r in Squad.Rigs) r.Invulnerable = true; Horn(); Run(Look.Toward(new Vector2(166, 25), 0.7f, 15, 12)); yield return Wait(0.8f); Director.HushLines(); yield return Say("dispatch", "Your fine has been calculated. Have a lovely day."); yield return Wait(0.8f);
        }
        IEnumerator Queue() { yield return Wait(5); if (Unit.CountTag("ford") > 0) yield return Nose("ford"); }
        static readonly Vector2[] Pursuit = Lay.Curve(3, new Vector2(128.5f, 60), new Vector2(127.5f, 55), new Vector2(131, 44), new Vector2(141, 38), new Vector2(145, 31), new Vector2(148, 27));
        static Vector2 Mid(List<Unit> l) { Vector2 s = Vector2.zero; int n = 0; foreach (var u in l) if (u != null && u.Alive) { s += u.Position; n++; } return n > 0 ? s / n : Vector2.zero; }
    }
}
