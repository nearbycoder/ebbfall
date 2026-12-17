using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>
    /// Endless watch. Hold the light against waves bought from a budget of Threat, while the sea moves to another mark of the tide board after every one.
    /// The board always shows the next mark (red pennant) as well as the present one (the ring), and a dashed line on the ground shows how far it will come,
    /// so the question between waves is where to build for the ground there is going to be. Scrap is money here: it buys guns, walls and buoys, and mends the light.
    /// </summary>
    public partial class Tidewatch : MissionScript
    {
        const float LightHp = 1500; const string WatchKey = "ebbfall.tidewatch.longest";
        static bool Hard => Balance.Level == Difficulty.Squall; static bool Easy => Balance.Level == Difficulty.Calm;
        Tide _tide; Unit _light; Beam _beam; Board _board; int _wave, _mark = 2, _next = 3, _held, _last = -1, _hurt; string _tag; bool _break, _out; float _starts, _mendAt; Hook _mendHook, _bell; Prop _tower; readonly List<string> _sides = new List<string>(); static readonly string[] Names = { "north", "east", "south", "west" };

        public override float StartHeading(int stage) => 270;
        public override IEnumerator[] Stages() => new[] { Watch() };
        public override void Prepare(int stage)
        {
            _wave = From() - 1; _mark = 2; _tide = Tide.Here.Set(Mark[_mark]); _tide.Minding = true; _next = Pick(_wave + 1);
            foreach (var p in World.Tagged("floater")) _tide.Float(p, 0.22f, Random.insideUnitCircle * 0.3f); foreach (var p in World.Tagged("floater_big")) _tide.Float(p, 0.55f, Random.insideUnitCircle * 0.2f);
            // The light is a building to look at and a unit to shoot at.
            _tower = World.Tagged("light")[0]; _tower.Hp = 1e6f; var u = Unit.Spawn("marrow_leg", Light + new Vector2(0, 1.5f), 90, Team.Halyard, "light"); if (u.Brain != null) { Object.Destroy(u.Brain); u.Brain = null; } u.Label = "Corrigal's Light"; u.MaxHp = u.Hp = LightHp * (Easy ? 1.4f : Hard ? 0.85f : 1); u.BodyRadius = 2.7f; u.OnDestroyed += (_, d) => Dark(); _light = u;
            _beam = Beam.Make(_tower.Position + new Vector2(0, 7.1f)); _board = Board.Make(Gauge); _board.Flag = _next;
            for (int i = 0; i < 4; i++) { var r = Roads[i]; Vector2 inward = (Relief.At(r, 0.6f) - r[0]).normalized, side = new Vector2(-inward.y, inward.x); var post = Relief.At(r, 0.74f) + side * 5; Waves.Here.AddSide(Names[i], post, Light + (Relief.At(r, 1) - Light).normalized * 8, new[] { Relief.At(r, 0.24f) + side * 4.4f, Relief.At(r, 0.40f) + side * 4.4f, Relief.At(r, 0.56f) + side * 4.4f }, Relief.At(r, 0.05f), Relief.At(r, 0.07f) + side * 3.4f, Relief.At(r, 0.07f) - side * 3.4f); }
            Waves.Here.AddSide("yard", Light + new Vector2(6.2f, -2.7f), Light, new Vector2[0], new Vector2(1, 50)); foreach (var p in Pad) Plinth.Place(p.Item1, p.Item2 == 0 ? PlinthKind.Gun : p.Item2 == 1 ? PlinthKind.Wall : PlinthKind.Buoy, p.Item3, p.Item4);
            Plinth.Raised += p => { Director.AddSalvage(-Price); Stock(); if (p.Kind == PlinthKind.Gun) Nan("One more set of eyes. Good.", "That'll make a noise. Good."); }; Plinth.Lost += p => { if (!_break) Nan(p.Kind == PlinthKind.Wall ? "They're through the wall." : "There goes a gun. I was fond of that one.", p.Kind == PlinthKind.Wall ? "So much for that wall." : "That gun was older than you.", "Leave it. Build another when they've gone."); };
            if (Director.Salvage == 0) Director.AddSalvage(Easy ? 220 : 160); if (_wave > 0) Director.AddSalvage(_wave * 70); World.FadeAmbience(Sky(_wave + 1), 0); var nan = People.Here.Add(Light + new Vector2(2.6f, -3.4f), 3, 250); nan.Speed = 1; _nan = nan;
        }
        People.Person _nan; int _calls; Hook _ship; float _shipAt;
        /// <summary>Iron gets dearer as the night goes on, and the Constancy's powder more so.</summary>
        int Price => 50 + 8 * (Mathf.Max(1, _wave) - 1) + 8 * Mathf.Max(0, _wave - 8); int Mend => 40 + 6 * (Mathf.Max(1, _wave) - 1); int Powder => 90 + 30 * _calls;
        /// <summary>Tests can start further on: -wave N, only in the test harness.</summary>
        static int From() { if (!SaveSystem.ReadOnly) return 1; var a = System.Environment.GetCommandLineArgs(); int i = System.Array.IndexOf(a, "-wave"); return i >= 0 && i + 1 < a.Length && int.TryParse(a[i + 1], out int n) ? Mathf.Max(1, n) : 1; }
        void Stock() { int n = Director.Salvage / Price; if (Plinth.Kits != n) Plinth.Kits = n; }
        /// <summary>Nan talks when nobody else is; one of these at random.</summary>
        void Nan(params string[] lines) { if (Director.LinesWaiting == 0 && Director.CurrentLine == null) Chatter("nan", lines[Random.Range(0, lines.Length)]); }

        // ---- the tide table ----
        static bool Boss(int wave) => wave % 8 == 0; static bool Storm(int wave) => wave % 4 == 0;
        /// <summary>The mark for a wave: never the one before it, never out of reach, and low enough for a landship when there is one.</summary>
        int Pick(int wave)
        {
            if (wave <= 1) return 3; for (int tries = 0; tries < 30; tries++) { int m = _next + (Random.value < 0.5f ? -1 : 1) * (Random.value < 0.35f ? 2 : 1); if (m < 1 || m > 5 || m == _next || Boss(wave) && m > 3 || m == 5 && wave < 4) continue; return m; } return _next > 2 ? 2 : 3;
        }

        // ---- the watch ----
        IEnumerator Watch()
        {
            Goal("light", "Keep the light standing", Threats); yield return Wait(1.4f); if (_wave == 0) { Chatter("nan", "Come on, then. I've buried better weather than you."); Chatter("nan", "Read the board. The ring's where she stands. The red flag's where she'll stand next."); }
            while (!_out) { _wave++; yield return Interval(_wave == 1 || _wave == From() ? 26 : 21); if (!_out) yield return Wave(); }
            // A stage that ends is a mission won, and nobody wins this one.
            while (true) yield return null;
        }
        IEnumerator Interval(float seconds)
        {
            _break = true; Director.Wave = _wave; Stock(); Plinth.Offer(true); var o = Goal("build", "Build before the bells", Pads); _starts = Time.time + seconds; int was = _mark; _mark = _next; World.FadeAmbience(Sky(_wave), 7); AudioDirector.Music(Boss(_wave) ? "finale" : Storm(_wave) ? "storm" : _wave % 8 > 4 ? "flood" : "pilings", 4); AudioDirector.SetIntensity(0);
            if (was != _mark) { _tide.Hurry(Mark[_mark], 9); if (_wave > 1) Nan(_mark > was ? Rising : Falling); } if (_wave > 1) { Washed(); Run(Scrap()); } Bell(); bool told = false;
            while (Time.time < _starts && !_out)
            {
                float left = _starts - Time.time; o.SecondsLeft = left; Repairs(); Signal(); if (!told && left < seconds - 10.5f) { told = true; _next = Pick(_wave + 1); _board.Flag = _next; AudioDirector.Play("impact_metal", Gauge, 0.7f); _tide.MarkAt(_next > _mark ? Mark[_next] : -9); } if (left < 7) Drop(ref _bell); yield return null;
            }
            Drop(ref _bell); Drop(ref _mendHook); Drop(ref _ship); Complete("build"); Plinth.Offer(false); _break = false;
        }
        IEnumerable<Vector2> Pads() { if (_mendHook != null && !_mendHook.Done && _light.Hp01 < 0.6f) { yield return _mendHook.Position; yield break; } foreach (var m in Plinth.Markers()) yield return m; if (_ship != null && !_ship.Done && Director.Salvage > Powder + Price) yield return _ship.Position; }
        static void Words(Hook h, string words, bool above = false) { var t = Painted.Text(h.transform, words, 0.62f, new Color(1, 0.957f, 0.855f, 1), "BigShouldersDisplay-Bold"); t.transform.localPosition = new Vector3(0, above ? h.Radius + 0.7f : -h.Radius - 0.75f, 0); }
        /// <summary>Signal the ship from the flagstaff: what is left over after building buys a shell for the deck gun.</summary>
        void Signal()
        {
            if (_ship != null && _ship.Done) { var old = _ship.transform.Find("Words"); if (old != null) Object.Destroy(old.gameObject); _ship = null; _shipAt = Time.time + 1.3f; } bool want = Time.time > _shipAt && Squad.DeckGunCharges < 3 && Director.Salvage >= Powder && _wave > 1;
            if (want && _ship == null) { _ship = Hook.At(Light + new Vector2(-4.6f, 10.4f), 2.1f, 2.2f, u => { Director.AddSalvage(-Powder); _calls++; Stock(); Squad.SetDeckGunCharges(Squad.DeckGunCharges + 1); Fx.Play("flare", Light + new Vector2(-2.7f, 9)); AudioDirector.Play("horn", Light, 0.7f, 0); Nan("She's heard you. One more in the breech.", "Old Constancy. Still answers the flag."); }); Words(_ship, "Signal the ship, " + Powder); } else if (!want) Drop(ref _ship);
        }
        static void Drop(ref Hook h) { if (h != null) Object.Destroy(h.gameObject); h = null; }
        /// <summary>Ring for them early and Nan pays the difference.</summary>
        void Bell() { _bell = Hook.At(Light + new Vector2(6.2f, -5.4f), 2.1f, 1.4f, u => { int pay = Mathf.RoundToInt(Mathf.Max(0, _starts - Time.time) * 2); Director.AddSalvage(pay); Fx.Text("+" + pay + " for not waiting", u.Position, new Color(1, 0.84f, 0.45f)); Run(Peal()); _starts = Mathf.Min(_starts, Time.time + 1.5f); }); _bell.Slip = 0.6f; Words(_bell, "Ring them in"); }
        IEnumerator Peal() { var s = Waves.Here.Find("yard"); for (int i = 0; i < 4; i++) { Waves.Here.Ring(s); yield return Wait(0.32f); } }
        /// <summary>Every hull on the hill is somebody's roof by morning: what lies in the yard and on the pads is cut up between waves, so there is room to work. A landship takes a while longer.</summary>
        IEnumerator Scrap()
        {
            yield return Wait(2.5f); var l = new List<Transform>(); foreach (Transform t in Battle.Ensure().transform) if (t.gameObject.activeSelf && t.name.StartsWith("wreck_") && (t.name != "wreck_foreclosure" || !Boss(_wave - 1)) && InTheWay(t.position)) l.Add(t);
            foreach (var t in l) { if (t == null) continue; Vector2 at = t.position; if (Waves.Seen(at, 2)) { Fx.Play("weld_spark", at, 0, 1.4f, 0.5f); Fx.Play("track_dust", at, Random.value * 360, 1.6f); AudioDirector.Play("impact_metal", at, 0.35f, 0.25f); } Run(Away(t)); yield return Wait(0.22f); }
        }
        static bool InTheWay(Vector2 p) { if ((p - Light).sqrMagnitude < 13.5f * 13.5f) return true; foreach (var q in Plinth.All) if ((q.At - p).sqrMagnitude < 12) return true; return false; }
        IEnumerator Away(Transform t) { var parts = t.GetComponentsInChildren<SpriteRenderer>(); for (float a = 1; a > 0 && t != null; a -= Time.deltaTime * 0.9f) { foreach (var r in parts) if (r != null) { var c = r.color; c.a = Mathf.Min(c.a, a); r.color = c; } yield return null; } if (t != null) t.gameObject.SetActive(false); }
        void Repairs()
        {
            if (_mendHook != null && _mendHook.Done) _mendHook = null; bool want = _light.Hp01 < 0.96f && Director.Salvage >= Mend; if (want && _mendHook == null && Time.time > _mendAt) _mendHook = Hook.At(Light + new Vector2(-5.2f, -3.6f), 2.3f, 3, u => { _mendAt = Time.time + 1; Director.AddSalvage(-Mend); Stock(); _light.Heal(_light.MaxHp * 0.3f); AudioDirector.Play("repair", Light); Fx.Play("weld_pulse", Light, 0, 2); Burn(); Nan("She'll do. She's done worse on less."); }); else if (!want) Drop(ref _mendHook); if (_mendHook != null && _mendHook.transform.Find("Words") == null) Words(_mendHook, "Mend the light, " + Mend, true);
        }
        /// <summary>The sea leaves things. Further out is worth more, and some of it will be under water soon.</summary>
        void Washed()
        {
            int n = Random.Range(3, 5); for (int i = 0; i < n; i++) for (int tries = 0; tries < 20; tries++) { Vector2 p = new Vector2(Random.Range(10f, 114f), Random.Range(10f, 106f)); float far = (p - Light).magnitude; if (far < 18 || World.Map.HeightAt(p) < Mark[_mark] - 0.3f || !World.Nav.IsWalkable(p, MoveKind.Tracked, 1.3f)) continue; Battle.Ensure().Pickups.Drop(p, Mathf.RoundToInt(Mathf.Lerp(14, 40, Mathf.InverseLerp(18, 46, far)))); Fx.Loop("steam", p, 0.7f, 16); break; }
        }

        // ---- a wave ----
        static int Cost(string id) => Mathf.RoundToInt(UnitCatalog.Get(id).Threat);
        static int Budget(int w) => Mathf.RoundToInt((8 + 4.4f * w + 0.2f * w * w) * (Easy ? 0.72f : Hard ? 1.22f : 1) * (Storm(w) ? 1.2f : 1));
        static readonly string[][] Themes = { new[] { "notary", "notary", "bailiff" }, new[] { "assessor", "assessor", "bailiff" }, new[] { "usher", "usher", "notary" }, new[] { "auditor", "bailiff", "assessor" }, new[] { "summons", "notary", "bailiff" }, new[] { "collector", "assessor", "notary" } };
        static readonly int[] Since = { 1, 2, 3, 4, 6, 5 };
        static bool Can(string id, int mark, int wave) => id == "notary" || (id == "summons" ? wave >= 5 : id == "usher" ? mark >= 2 && wave >= 3 : id == "collector" ? mark <= 3 && wave >= 5 : id == "auditor" ? mark <= 4 && wave >= 4 : mark <= 4);
        /// <summary>Spend the budget on one theme that suits the water, with a little of everything else.</summary>
        List<string> Buy(int wave, int mark)
        {
            int left = Budget(wave), theme = 0; for (int t = 0; t < 20; t++) { theme = Random.Range(0, Themes.Length); if (theme != _last && Since[theme] <= wave && Can(Themes[theme][0], mark, wave)) break; theme = mark >= 4 && wave >= 3 ? 2 : 0; } _last = theme; if (Boss(wave)) left = Mathf.RoundToInt(left * 0.42f);
            var l = new List<string>(); for (int guard = 0; guard < 80 && left > 0 && l.Count < Most(wave); guard++) { var ids = Themes[Random.value < 0.78f ? theme : Random.Range(0, Themes.Length)]; var id = ids[Random.Range(0, ids.Length)]; if (!Can(id, mark, wave) || Cost(id) > left + 1) continue; l.Add(id); left -= Cost(id); }
            // There is a limit to what anybody can keep an eye on. What money is left makes them heavier.
            for (int guard = 0; guard < 60 && left > 3; guard++) { int i = Random.Range(0, l.Count); var up = l[i] == "notary" ? (mark >= 4 ? "usher" : "assessor") : l[i] == "bailiff" ? "assessor" : l[i] == "assessor" && mark <= 3 && wave >= 5 ? "collector" : l[i] == "usher" && wave >= 5 ? "summons" : null; if (up == null || !Can(up, mark, wave) || Cost(up) - Cost(l[i]) > left) continue; left -= Cost(up) - Cost(l[i]); l[i] = up; }
            if (l.Count == 0) l.Add("notary"); return l;
        }
        static int Most(int wave) => Mathf.Min(22, 14 + wave / 4);
        /// <summary>From the ninth wave on they send the newer machines: more plate and more powder, a little more each time, so that every watch ends.</summary>
        static float Plate(int wave) => 1 + 0.08f * Mathf.Max(0, wave - 8); static float Punch(int wave) => 1 + 0.08f * Mathf.Max(0, wave - 8);
        IEnumerator Wave()
        {
            var w = Waves.Here; _tag = "wave" + _wave; _idle.Clear(); _hurt = 0; AudioDirector.SetIntensity(1); int n = Mathf.Clamp(1 + (_wave >= 3 ? Random.Range(0, 2) : 0) + (_wave >= 7 ? Random.Range(0, 2) : 0) + (_wave >= 12 ? 1 : 0), 1, 4); string first = _sides.Count > 0 ? _sides[0] : null; _sides.Clear(); while (_sides.Count < n) { var s = Names[Random.Range(0, 4)]; if (!_sides.Contains(s) && (s != first || _sides.Count > 0)) _sides.Add(s); }
            if (Boss(_wave)) Chatter("nan", "That's no weather. That's a ship with its feet on the ground."); else if (Storm(_wave)) Chatter("nan", "Here's the real thing. Mind the lamps."); else Nan(Coming[Random.Range(0, Coming.Length)], "Bells. " + Where(_sides) + ".", Where(_sides) + ". Off you go.");
            foreach (var s in _sides) w.Warn(s, s == _sides[0] ? 3 : 2); _beam.Toward = w.Find(_sides[0]).Post; yield return Wait(3.2f); if (_out) yield break;
            var buy = Buy(_wave, _mark); var split = new List<string>[n]; for (int i = 0; i < n; i++) split[i] = new List<string>(); for (int i = 0; i < buy.Count; i++) split[i % n].Add(buy[i]); for (int i = 0; i < n; i++) if (split[i].Count > 0) Send(_sides[i], split[i]);
            Unit boss = null; if (Boss(_wave)) { yield return Wait(4); var r = Roads[System.Array.IndexOf(Names, _sides[0])]; boss = Unit.Spawn("foreclosure", Relief.At(r, 0.07f), Proj.Heading(Light - r[0]), Team.Authority, _tag); boss.Hp = boss.MaxHp *= (0.42f + 0.22f * (_wave / 8 - 1)) * (Easy ? 0.8f : Hard ? 1.2f : 1); boss.Brain.SetOrder(Order.AttackMove(Light + new Vector2(0, -9))); AudioDirector.Play("horn", CameraRig.I.Center, 1, 0); Fx.Shake(0.4f, CameraRig.I.Center); GameEvents.RaiseBossChanged(boss.Label, "It has come for the lamp"); boss.OnDestroyed += (_, d) => GameEvents.RaiseBossChanged(null, null); }
            float since = Time.time, hurry = 0; while (!_out && !w.Beaten(_tag)) { if (_wave > 8) foreach (var u in Unit.All) if (u.Tag == _tag && u.DamageMultiplier == 1) { u.DamageMultiplier = Punch(_wave); if (u != boss) u.Hp = u.MaxHp *= Plate(_wave); } if ((hurry -= Time.deltaTime) <= 0) { hurry = 4; Stragglers(Time.time - since); } yield return null; } if (_out) yield break;
            w.QuietAll(); _beam.Toward = null; _held = _wave; int bonus = 20 + _wave * 4 + (Storm(_wave) ? 40 : 0); Director.AddSalvage(bonus); AudioDirector.PlayUi("checkpoint", 0.8f); GameEvents.RaiseToast(Number(_held) + (_held == 1 ? " wave held" : " waves held"), ToastKind.Good); Fx.Text("+" + bonus, Squad.Active != null ? Squad.Active.Position : Light, new Color(1, 0.84f, 0.45f)); PatchUp(Storm(_wave) ? 0.5f : _wave < 9 ? 0.22f : 0.15f); if (Storm(_wave)) Squad.SetDeckGunCharges(Mathf.Min(3, Squad.DeckGunCharges + (Boss(_wave) ? 2 : 1))); yield return Wait(1.6f); if (Storm(_wave)) Nan(Passed); else if (_light.Hp01 < 0.5f) Nan("She's leaning. Somebody see to her before the bells.", "I can see daylight through the stairs."); else if (Random.value < 0.5f) Nan(Held); yield return Wait(1);
        }
        readonly Dictionary<Unit, (Vector2 at, int still)> _idle = new Dictionary<Unit, (Vector2, int)>();
        /// <summary>No wave hangs on one machine that has lost its way: whoever stands about far from the light is told to come on and after the third time goes home, and whoever is still busy out there late in the wave is told what they came for.</summary>
        void Stragglers(float age)
        {
            foreach (var u in Unit.WithTag(_tag))
            {
                if (u.Def.IsBoss || u.Brain == null) continue; float far = (u.Position - Light).magnitude; _idle.TryGetValue(u, out var was); int still = far > 20 && (u.Position - was.at).sqrMagnitude < 9 ? was.still + 1 : 0; _idle[u] = (still > 0 ? was.at : u.Position, still);
                if (still > 0 && still % 3 == 0) u.Brain.SetOrder(Order.AttackMove(World.Nav.NearestWalkable(Light + (u.Position - Light).normalized * (still > 3 ? 2 : 9), u.Def.Move, u.Def.Radius))); if (still >= 9 && !Waves.Seen(u.Position, 2)) { Debug.Log($"tidewatch: {u.Def.Id} never found its way in from {u.Position}"); u.Despawn(); } else if (age > 45 && still == 0 && far > 20 && _light.Alive && u.Brain.Order.Kind != OrderKind.Attack) u.Brain.SetOrder(Order.Attack(_light));
            }
        }
        void Send(string side, List<string> ids) { ids.Sort((a, b) => Cost(a).CompareTo(Cost(b))); var s = Waves.Here.Find(side); Waves.Here.Send(side, _tag, 1.2f, i => (_wave < 12 ? i % 3 == 2 : i % 2 == 1) && _light.Alive ? Order.Attack(_light) : Order.AttackMove(s.Goal + Random.insideUnitCircle * 5.5f), ids.ToArray()); }
        static string Where(List<string> s) { string a = "From the " + s[0]; for (int i = 1; i < s.Count; i++) a += (i == s.Count - 1 ? " and the " : ", the ") + s[i]; return a; }
        static string Number(int n) { string[] w = { "No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve" }; return n < w.Length ? w[n] : n.ToString(); }
        /// <summary>Whatever is closest to the light; before anything has arrived, the post whose bell rang.</summary>
        IEnumerable<Vector2> Threats()
        {
            if (_break || _tag == null) yield break; Unit best = null; float bd = 1e9f; foreach (var u in Unit.All) if (u.Tag == _tag) { float d = (u.Position - Light).sqrMagnitude; if (d < bd) { bd = d; best = u; } }
            if (best != null) yield return bd < 34 * 34 || Waves.Here.Left(_tag) <= 2 ? best.Position : Light + (best.Position - Light).normalized * 15; else if (_sides.Count > 0) yield return Waves.Here.Find(_sides[0]).Goal;
        }

        // ---- what Nan says ----
        static readonly string[] Coming = { "Bells. Off you go.", "Here they are. Wipe your feet.", "More of them. Where do they keep them all?", "Company. Put the kettle on, somebody.", "That's the bell. I'm too old to duck." };
        static readonly string[] Rising = { "She's coming up. Mind your wheels.", "In she comes. Get off the flats.", "That's the flood. Say goodbye to the low road.", "Up she comes. Anything you left out there is hers now." }, Falling = { "She's going out. The flats'll hold a tank.", "Out she goes. There's ground where there wasn't.", "That's the ebb. Good for you. Good for them, too.", "She's leaving things behind. Go and look." };
        static readonly string[] Held = { "Is that all of them? Good. I was getting cold.", "Quiet. I don't trust it, but I'll have it.", "Forty years I've kept this lamp. One more night.", "You drive like my sister. She's still alive, too.", "Somebody sweep up those casings." }, Passed = { "That was a proper one. Sit down a minute.", "I've seen worse. Once." };

        // ---- the light itself ----
        public override void Tick()
        {
            if (_light == null || _out) return; if (_wave > 0 && Squad.Rigs.Count == 0) { _out = true; Run(LastRig()); return; } var o = Director.Find("light"); if (o != null) o.Progress01 = _light.Hp01; Stock(); int k = _light.Hp01 < 0.3f ? 3 : _light.Hp01 < 0.55f ? 2 : _light.Hp01 < 0.8f ? 1 : 0; if (k > _hurt) { _hurt = k; Burn(); Nan(k == 1 ? "They're at the tower. My tower." : k == 2 ? "That's the second landing gone." : "She's going. Get them off her."); } else if (k < _hurt && _break) { _hurt = k; Burn(); } _beam.Health = _light.Hp01;
            if (_nan != null && _light.Hp01 < 0.55f && !_nan.Waving) _nan.Waving = true; else if (_nan != null && _light.Hp01 > 0.8f) _nan.Waving = false; if (_beam != null) _beam.Sweep();
        }
        void Burn() { Fx.StopLoops(Light + new Vector2(0, 2), 4); if (_hurt > 0) Fx.Loop("smolder", Light + new Vector2(-1, 1), 1, 600, null, 2); if (_hurt > 1) Fx.Loop("smoke_column", Light + new Vector2(1.2f, 2), 1, 600, null, 4); if (_hurt > 2) Fx.Loop("fire_loop", Light + new Vector2(3, 1), 1.3f, 600, null, 1.5f); }
        void Dark()
        {
            if (_out) return; _out = true; Director.Wave = _held; _beam.Out = true; _tower.SetState("off"); Fx.Play("explosion_large", Light, 0, 1.6f, 3); Fx.Play("explosion_boss", Light + new Vector2(0, 2), 0, 0.8f, 5); Fx.Shake(1, Light); AudioDirector.Play("explosion_boss", Light); AudioDirector.Music(null, 1); if (_nan != null) People.Here.Walk(_nan, null, new Vector2(66, 54), new Vector2(64, 50)); Director.HushLines(); Run(TheEnd());
        }
        IEnumerator LastRig() { Director.Wave = _held; Director.HushLines(); Finish("The last rig is gone. "); yield break; }
        IEnumerator TheEnd() { Run(LookAt(Light + new Vector2(0, 2), 3.4f, 12)); Chatter("nan", "Well. That's the lamp. I'll find another."); yield return Wait(3.2f); Finish("The light went out. "); }
        /// <summary>Every way out goes through here: count the waves that were held, and remember the longest watch.</summary>
        void Finish(string how)
        {
            Director.Wave = _held; float t = Director.Elapsed, best = PlayerPrefs.GetFloat(WatchKey, 0); string end = Number(_held) + (_held == 1 ? " wave held." : " waves held."); if (t > best) { if (best > 0) end += " Your longest watch yet."; if (!SaveSystem.ReadOnly) { PlayerPrefs.SetFloat(WatchKey, t); PlayerPrefs.Save(); } } else end += $" Longest watch {(int)best / 60}:{(int)best % 60:00}."; Lose(how + end);
        }

        // ---- eight waves make one night ----
        Ambience Sky(int wave)
        {
            var a = Def.Ambience.Clone(); switch ((wave - 1) % 8)
            {
                case 0: a.GlobalLight = new Color(1, 0.80f, 0.60f); a.LightIntensity = 1.02f; a.HeadlightIntensity = 0.3f; a.Saturation = 2; break;                                                   // last sun
                case 1: a.GlobalLight = new Color(0.86f, 0.72f, 0.74f); a.LightIntensity = 0.88f; a.HeadlightIntensity = 0.6f; break;                                                                // dusk
                case 2: a.GlobalLight = new Color(0.52f, 0.60f, 0.80f); a.LightIntensity = 0.66f; a.HeadlightIntensity = 0.95f; break;                                                               // night
                case 3: a.GlobalLight = new Color(0.50f, 0.58f, 0.72f); a.LightIntensity = 0.66f; a.HeadlightIntensity = 1; a.Rain = 0.95f; a.Lightning = 0.65f; a.Wind = new Vector2(6, -2); a.Fog = 0.1f; a.AmbientLoop = "amb_storm"; break;
                case 4: a.GlobalLight = new Color(0.50f, 0.62f, 0.84f); a.LightIntensity = 0.70f; a.HeadlightIntensity = 0.95f; a.Wind = new Vector2(1, 0.2f); break;                                  // the sky cleared
                case 5: a.GlobalLight = new Color(0.62f, 0.66f, 0.78f); a.LightIntensity = 0.74f; a.HeadlightIntensity = 0.85f; a.Fog = 0.3f; break;                                                // sea fog before light
                case 6: a.GlobalLight = new Color(0.94f, 0.78f, 0.72f); a.LightIntensity = 0.94f; a.HeadlightIntensity = 0.4f; break;                                                               // dawn
                default: a.GlobalLight = new Color(0.84f, 0.62f, 0.52f); a.LightIntensity = 0.82f; a.HeadlightIntensity = 0.9f; a.Rain = 0.8f; a.Lightning = 0.5f; a.Wind = new Vector2(7, -2.4f); a.Saturation = 2; a.AmbientLoop = "amb_storm"; break;   // red storm
            }
            a.MusicId = null; return a;
        }

        /// <summary>The lamp: two beams going round, slower when there is something to look at. Whatever they cross is easier to hit for a moment.</summary>
        class Beam : MonoBehaviour
        {
            public Vector2? Toward; public float Health = 1; public bool Out; float _a = 90, _on = 1; readonly SpriteRenderer[] _cone = new SpriteRenderer[2]; readonly Light2D[] _light = new Light2D[2]; SpriteRenderer _glow; const float Long = 34;
            static Sprite Cone => Proc.Make("light_cone", 256, 128, 8, (x, y) => { float t = x + 0.5f, w = Mathf.Lerp(0.02f, 0.46f, t), k = Mathf.Clamp01(1 - Mathf.Abs(y) / w); return new Color(1, 1, 1, k * k * (3 - 2 * k) * Mathf.Pow(1 - t, 1.5f) * Mathf.Clamp01(t * 30)); });
            public static Beam Make(Vector2 at)
            {
                var b = new GameObject("beam").AddComponent<Beam>(); b.transform.SetParent(World.I.transform, false); b.transform.position = at; b._glow = Proc.Renderer("lamp", b.transform, Proc.Glow, Proc.Additive, Layers.Air, 950); b._glow.transform.localScale = Vector3.one * 5;
                for (int i = 0; i < 2; i++)
                {
                    b._cone[i] = Proc.Renderer("cone", b.transform, Cone, Proc.Additive, Layers.Air, 940); var l = b._light[i] = new GameObject("light").AddComponent<Light2D>(); l.transform.SetParent(World.I.transform, false); l.lightType = Light2D.LightType.Point; l.pointLightInnerRadius = 3; l.pointLightOuterRadius = Long; l.pointLightInnerAngle = 9; l.pointLightOuterAngle = 21; l.falloffIntensity = 0.45f; l.color = new Color(1, 0.92f, 0.72f); l.shadowsEnabled = false;
                }
                return b;
            }
            public void Sweep()
            {
                float dt = Time.deltaTime, speed = 34; _on = Mathf.MoveTowards(_on, Out ? 0 : 1, dt * 0.7f); if (Toward.HasValue) { float d = Mathf.DeltaAngle(_a, Proj.Heading(Toward.Value - (Vector2)transform.position)); d = Mathf.Min(Mathf.Abs(d), 180 - Mathf.Abs(d)); speed = Mathf.Lerp(9, 46, d / 90); } _a += speed * dt; float flick = Health < 0.5f ? 0.55f + 0.45f * Mathf.PerlinNoise(Time.time * 7, 3) : 1, k = _on * flick * (0.35f + 0.65f * World.I.Ambience.HeadlightIntensity); Vector2 foot = Light;
                for (int i = 0; i < 2; i++)
                {
                    float a = _a + i * 180; Vector2 d = Proj.Dir(a); _cone[i].transform.localPosition = d * Long * 0.5f * 0.94f; _cone[i].transform.localRotation = Quaternion.Euler(0, 0, a); _cone[i].transform.localScale = new Vector3(Long / 32f, 13f / 16f, 1); _cone[i].color = new Color(1, 0.9f, 0.68f, 0.30f * k); _light[i].transform.position = (Vector2)transform.position; _light[i].transform.rotation = Quaternion.Euler(0, 0, a - 90); _light[i].intensity = 1.5f * k;
                    foreach (var u in Unit.All) { if (u.Team != Team.Authority) continue; Vector2 to = u.Position - (Vector2)transform.position; float m = to.magnitude; if (m > 4 && m < Long && Vector2.Dot(to / m, d) > 0.987f) u.MarkedUntil = Time.time + 1.6f; }
                }
                _glow.color = new Color(1, 0.93f, 0.76f, 0.9f * k);
            }
            void OnDestroy() { foreach (var l in _light) if (l != null) Destroy(l.gameObject); }
        }

        /// <summary>The tide board's moving parts: a brass ring riding at the present level and a red pennant nailed at the next.</summary>
        class Board : MonoBehaviour
        {
            public int Flag = 2; SpriteRenderer _ring, _flag, _arrow; float _at = -1; const float Foot = 0.22f, Step = 0.9425f;
            static Sprite Ring => Proc.Make("tide_ring", 112, 40, 64, (x, y) => { float d = Proc.Box(x, y, 0.5f, 0.1f, 0.09f), hole = Proc.Box(x, y, 0.43f, 0.035f, 0.03f), lug = Proc.Box(Mathf.Abs(x) - 0.47f, y, 0.06f, 0.15f, 0.03f); Color c = Proc.Over(Color.clear, new Color(0.07f, 0.05f, 0.03f), Mathf.Min(Mathf.Max(d, -hole), lug) - 0.012f); var brass = Proc.WornBrass * Mathf.Lerp(1.6f, 0.7f, Mathf.Clamp01(0.5f - y * 4)); brass.a = 1; c = Proc.Over(c, brass, Mathf.Min(Mathf.Max(d, -hole), lug)); return Proc.Grit(c, x, y, 0.6f); });
            static Sprite Pennant => Proc.Make("tide_pennant", 120, 72, 64, (x, y) => { float t = x + 0.5f, h = Mathf.Lerp(0.27f, 0.03f, t) , d = Mathf.Max(Mathf.Abs(y + 0.02f * Mathf.Sin(t * 9)) - h, Mathf.Max(-t + 0.03f, t - 0.98f)); Color c = Proc.Over(Color.clear, new Color(0.10f, 0.03f, 0.02f), d - 0.014f); var r = new Color(0.82f, 0.16f, 0.09f) * (0.82f + 0.3f * Mathf.Sin(t * 13 + 0.6f) * 0.5f + 0.1f); r.a = 1; c = Proc.Over(c, r, d); return Proc.Grit(c, x, y, 0.7f); });
            public static Board Make(Vector2 at)
            {
                var b = new GameObject("tide board").AddComponent<Board>(); b.transform.SetParent(World.I.transform, false); b.transform.position = at; int o = Layers.SortY(at.y, 3); b._ring = Proc.Renderer("ring", b.transform, Ring, Proc.Lit, Layers.World, o); b._flag = Proc.Renderer("pennant", b.transform, Pennant, Proc.Lit, Layers.World, o + 1); b._flag.transform.localScale = Vector3.one * 1.15f; var l = new GameObject("lamp").AddComponent<Light2D>(); l.transform.SetParent(b.transform, false); l.transform.localPosition = new Vector3(0, 2.4f, 0); l.lightType = Light2D.LightType.Point; l.pointLightInnerRadius = 1; l.pointLightOuterRadius = 5.5f; l.intensity = 0.9f; l.color = new Color(1, 0.85f, 0.62f); l.shadowsEnabled = false; return b;
            }
            static float High(float mark) => (Foot + (mark - 0.5f) * Step) * Proj.HeightToY;
            void Update()
            {
                float level = World.I.WaterLevel, mark = 1 + (level - Mark[1]) / 0.45f; _ring.transform.localPosition = new Vector3(0, High(Mathf.Clamp(mark, 0.6f, 5.4f)), 0); if (_at < 0) _at = Flag; _at = Mathf.MoveTowards(_at, Flag, Time.deltaTime * 1.4f); _flag.transform.localPosition = new Vector3(1.22f, High(_at), 0); _flag.transform.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(Time.time * 3.1f) * 4 - 3);
            }
        }
    }
}
