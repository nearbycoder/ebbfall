using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall.Dev
{
    /// <summary>
    /// Measured checks of the combat rules on a live battlefield (sandbox -stage 10): damage per second against the catalog, drowning,
    /// armour, smoke, locks, mines, low cover, abilities, cliffs, upgrades. Each prints "CHECK ok" or "CHECK FAIL" with what it measured.
    /// </summary>
    public class CombatChecks
    {
        public int Failed, Passed; public string FirstFailure; readonly List<Unit> _mine = new List<Unit>(); Vector2 _a, _dir;
        World W => World.I; static MapData Map => World.I.Map;

        internal void Check(string name, bool ok, string detail) { if (ok) Passed++; else { Failed++; FirstFailure ??= name + ": " + detail; } Debug.Log("CHECK " + (ok ? "ok   " : "FAIL ") + name + "  " + detail); }
        Unit Make(string id, Vector2 at, float heading, Team team, int[] levels = null) { var u = Unit.SpawnWithUpgrades(id, at, heading, team, "check", levels); if (u.Brain != null) { Object.Destroy(u.Brain); u.Brain = null; } _mine.Add(u); return u; }
        internal Unit Dummy(Vector2 at, float heading = 0, string id = "tanker", Team team = Team.Authority) { var u = Make(id, at, heading, team); u.Hp = u.MaxHp = 1e6f; return u; }
        internal IEnumerator Clean() { foreach (var u in _mine) if (u != null && u.Alive) u.Despawn(); _mine.Clear(); yield return new WaitForSeconds(0.1f); }
        static IEnumerator Sec(float s) { yield return new WaitForSeconds(s); }

        /// <summary>Find open, dry, level ground: `len` units along a line with room either side.</summary>
        bool Lane(float len)
        {
            var r = new System.Random(5); for (int tries = 0; tries < 6000; tries++)
            {
                var a = new Vector2(10 + (float)r.NextDouble() * (Map.W - 20), 10 + (float)r.NextDouble() * (Map.H - 20)); var d = Proj.Dir((float)r.NextDouble() * 360); bool ok = true;
                for (float q = -3; q <= len + 3 && ok; q += 0.5f) { var p = a + d * q; ok = Map.InBounds(p, 6) && W.Nav.ClearanceAt(p, MoveKind.Wheeled) >= 2.2f && Map.DepthAt(p) <= 0 && Mathf.Abs(Map.HeightAt(p) - Map.HeightAt(a)) < 0.45f; }
                if (ok) { _a = a; _dir = d; return true; }
            }
            return false;
        }
        static float Nominal(WeaponDef w) => w.DamageAmount * w.Burst / (w.Cooldown + (w.Burst - 1) * w.BurstInterval);

        public IEnumerator Run()
        {
            if (!Lane(17)) { Check("lane", false, "no open ground for the checks"); yield break; } float h = Proj.Heading(_dir);
            // ---- scenery that goes leaves the ground open, with or without a picture of its ruin, and the paths know about it
            foreach (var (how, go) in new (string, System.Action<Prop>)[] { ("ruined", Sites.Ruin), ("shot", p => p.TakeDamage(new DamageInfo { Amount = 1e6f, Kind = DamageKind.Shell, Direction = _dir, Point = p.Position })), ("removed", p => Lay.Gone(p.Tag)) })
            {
                Vector2 at = _a + _dir * 8; int cell = Mathf.FloorToInt(at.y) * Map.W + Mathf.FloorToInt(at.x); var p = W.SpawnProp("auth_crate", at, 0, "check_prop"); W.PropsChanged(); yield return null; yield return null; bool shut = Map.Blocked[cell] > 0 && !W.Nav.IsWalkable(at, MoveKind.Wheeled, 0.5f);
                go(p); for (int i = 0; i < 3; i++) yield return null; bool open = Map.Blocked[cell] == 0 && W.Nav.IsWalkable(at, MoveKind.Wheeled, 0.5f); Check("ground under scenery " + how, shut && open, $"closed while it stood {shut}, open after {open}");
            }
            {
                var rigs = SquadController.I.Rigs; var home = rigs.ConvertAll(r => r.Position); yield return new InputChecks(this).Run(_a, _dir);
                for (int i = 0; i < rigs.Count && i < home.Count; i++) { rigs[i].HoldFire = rigs[i].Frozen = true; rigs[i].Position = home[i]; rigs[i].Velocity = Vector2.zero; } SquadController.I.SetOrder(SquadOrder.Hold);
            }
            // ---- damage per second of every weapon against an unarmoured hull, 8 units away
            foreach (var id in new[] { "kestrel", "bulwark", "sandpiper", "anvil", "lamprey", "petrel", "notary", "bailiff", "assessor", "collector", "auditor", "usher", "summons" })
            {
                var def = UnitCatalog.Get(id); foreach (bool second in new[] { false, true })
                {
                    var w = WeaponCatalog.Get(second ? def.Secondary : def.Primary); if (w == null || w.Projectile == ProjectileKind.Mine || w.Projectile == ProjectileKind.Smoke || w.Projectile == ProjectileKind.Bomb) continue; float dist = Mathf.Clamp(w.Range * 0.6f, w.MinRange + 1.5f, 14), got = 0, secs = Mathf.Max(5, w.Cooldown * 3.2f);
                    var u = Make(id, _a, h, def.Team); var t = Dummy(_a + _dir * dist, h + 90, "tanker", def.Team == Team.Halyard ? Team.Authority : Team.Halyard); u.Invulnerable = true; t.Tag = "check";
                    System.Action<Unit, DamageInfo> count = (x, d) => { if (x == t) got += d.Amount; }; GameEvents.UnitDamaged += count; float left = secs; bool first = true; float lead = 0;
                    while (left > 0) { var c = new UnitControl { HasAim = true, AimPoint = t.Position, Primary = !second, Secondary = second }; u.Control = c; if (u.IsAir) { u.Velocity = Vector2.zero; u.Position = _a; } t.Position = _a + _dir * dist; if (first && got > 0) { first = false; left = secs; got = 0; } lead += first ? Time.deltaTime : 0; if (lead > 6) break; left -= Time.deltaTime; yield return null; }
                    GameEvents.UnitDamaged -= count; float dps = got / secs, want = Nominal(w) * (def.Team == Team.Authority ? Balance.EnemyDamage : 1); float k = dps / Mathf.Max(0.01f, want);
                    Check("dps " + id + (second ? " 2" : ""), k > 0.6f && k < 1.4f, $"{w.Id}: {dps:0.0}/s measured, {want:0.0}/s on paper ({k:0.00}); Assessor in {UnitCatalog.Get("assessor").MaxHp / Mathf.Max(0.01f, dps):0.0}s, Bailiff in {UnitCatalog.Get("bailiff").MaxHp / Mathf.Max(0.01f, dps):0.0}s"); yield return Clean();
                }
            }
            // ---- armour
            {
                var t = Make("assessor", _a, h, Team.Authority); t.Hp = t.MaxHp = 10000; DamageInfo D(Vector2 dir) => new DamageInfo { Amount = 100, Kind = DamageKind.Shell, Direction = dir, Point = _a }; float a = t.Hp; t.TakeDamage(D(-_dir)); float front = a - t.Hp; a = t.Hp; t.TakeDamage(D(_dir)); float rear = a - t.Hp; a = t.Hp; t.TakeDamage(D(new Vector2(-_dir.y, _dir.x))); float side = a - t.Hp;
                Check("armour", front < side && side < rear, $"100 damage to an Assessor: front {front:0}, side {side:0}, rear {rear:0}"); yield return Clean();
                var b = Make("bulwark", _a, h, Team.Halyard); b.TryAbility(); yield return null; a = b.Hp; b.TakeDamage(D(-_dir)); Check("brace", b.Braced && a - b.Hp < 25, $"braced Bulwark took {a - b.Hp:0} of 100 from the front"); yield return Clean();
            }
            // ---- water
            {
                var deep = new Vector2(66, 34); for (int y = 0; y < Map.H; y += 2) for (int x = 0; x < Map.W; x += 2) if (Map.DepthAt(new Vector2(x, y)) > Map.DepthAt(deep)) deep = new Vector2(x, y); var car = Make("bailiff", deep, 0, Team.Authority); var skiff = Make("usher", deep + Vector2.up * 4, 0, Team.Authority); DamageKind how = DamageKind.Script; bool died = false; car.OnDestroyed += (u, d) => { died = true; how = d.Kind; }; float t = 0; while (!died && t < 8) { t += Time.deltaTime; yield return null; }
                Check("drowning", died && how == DamageKind.Water && skiff.Alive, $"depth {Map.DepthAt(deep):0.0}: armoured car gone after {t:0.0}s ({how}), hover skiff {(skiff.Alive ? "afloat" : "lost")}"); yield return Clean();
            }
            // ---- dash, dig in, weld
            {
                var k = Make("kestrel", _a, h, Team.Halyard); float top = 0; k.Control = new UnitControl { Move = _dir, Ability = true }; yield return null; for (float t = 0; t < 0.7f; t += Time.deltaTime) { k.Control = new UnitControl { Move = _dir }; top = Mathf.Max(top, k.Velocity.magnitude); yield return null; } float far = Vector2.Distance(k.Position, _a);
                Check("dash", top > k.Def.Speed * 1.8f && far > 7, $"top speed {top:0.0} (normal {k.Def.Speed:0.0}), {far:0.0} units in 0.7s, ready again in {k.AbilityReadyIn:0.0}s"); yield return Clean();
                var a = Make("anvil", _a, h, Team.Halyard); a.IsPlayerControlled = true; float r0 = a.PrimaryRange; a.TryAbility(); yield return null; float r1 = a.PrimaryRange; for (float t = 0; t < 0.3f; t += Time.deltaTime) { a.Control = new UnitControl { Move = _dir }; yield return null; } bool held = a.DugIn && Vector2.Distance(a.Position, _a) < 0.3f; for (float t = 0; t < 0.5f; t += Time.deltaTime) { a.Control = new UnitControl { Move = _dir }; yield return null; }
                Check("dig in", held && !a.DugIn && r1 > r0 * 1.3f, $"range {r0:0.0} -> {r1:0.0}, held {held}, dug in after holding the stick {a.DugIn}, moved {Vector2.Distance(a.Position, _a):0.00}"); yield return Clean();
                var l = Make("lamprey", _a, h, Team.Halyard); var m = Make("bulwark", _a + _dir * 4, h, Team.Halyard); m.Hp = 100; l.TryAbility(); yield return Sec(1.8f); Check("weld", m.Hp > 200, $"hurt Bulwark went from 100 to {m.Hp:0}"); yield return Clean();
                var p = Make("petrel", _a, h, Team.Halyard); p.TryAbility(); yield return Sec(0.8f); Check("updraft", p.Height > p.Def.AirHeight + 2 && !p.IsTargetable, $"height {p.Height:0.0}, targetable {p.IsTargetable}"); yield return Clean();
            }
            // ---- missiles, chaff, smoke
            {
                var s = Make("sandpiper", _a, h, Team.Halyard); var m = Make("auditor", _a + _dir * 16, h + 180, Team.Authority); float t = 0; while (s.MissilesInbound == 0 && t < 7) { m.Control = new UnitControl { HasAim = true, AimPoint = s.Position, Primary = true }; t += Time.deltaTime; yield return null; } int n = s.MissilesInbound; m.Control = default; yield return Sec(0.25f); s.Control = new UnitControl { Move = new Vector2(-_dir.y, _dir.x), Ability = true }; yield return null; yield return null; int after = s.MissilesInbound; float hp = s.Hp; s.Control = default; yield return Sec(2.5f);
                Check("skip breaks locks", n > 0 && after == 0 && s.Hp >= hp, $"{n} missile on the way, {after} after the skip, hull lost {hp - s.Hp:0}"); yield return Clean();
                Vector2 a = _a, b = _a + _dir * 14; bool before = W.Nav.LineOfSight(a, b); Battle.I.Fields.AddSmoke((a + b) / 2, 4, 2, Team.Halyard, false); bool during = W.Nav.LineOfSight(a, b); yield return Sec(2.3f); Check("smoke", before && !during && W.Nav.LineOfSight(a, b), $"sight {before} -> {during} -> {W.Nav.LineOfSight(a, b)} over 2s");
            }
            // ---- mines, deck gun, pickups
            {
                var c = Make("bailiff", _a, h, Team.Authority); Battle.PlaceMine(_a + _dir * 8, Team.Halyard); yield return Sec(0.9f); float t = 0; while (c.Alive && c.Hp >= c.MaxHp && t < 4) { c.Control = new UnitControl { Move = _dir }; t += Time.deltaTime; yield return null; } Check("mine", !c.Alive || c.Hp < c.MaxHp * 0.6f, c.Alive ? $"armoured car at {c.Hp:0}/{c.MaxHp:0}" : "armoured car destroyed"); yield return Clean();
                var foes = new[] { Make("assessor", _a + _dir * 8, h, Team.Authority), Make("bailiff", _a + _dir * 11, h, Team.Authority), Make("assessor", _a + _dir * 5, h, Team.Authority) }; Battle.Barrage(_a + _dir * 8, Team.Halyard); yield return Sec(4.8f); int dead = 0; float left = 0; foreach (var f in foes) if (!f.Alive) dead++; else left += f.Hp01; Check("deck gun", dead >= 2, $"{dead} of 3 destroyed, the rest at {left * 100:0}%"); yield return Clean();
                var rig = SquadController.I.Active; int s0 = MissionDirector.I.Salvage; if (rig != null) { Battle.I.Pickups.Drop(rig.Position + new Vector2(3, 0), 40); yield return Sec(2.5f); Check("pickups", MissionDirector.I.Salvage - s0 >= 40, $"salvage +{MissionDirector.I.Salvage - s0}"); }
            }
            // ---- low cover: seen over, not shot over. Whoever has it in front of them walks round it.
            {
                Vector2 mid = _a + _dir * 8, side = new Vector2(-_dir.y, _dir.x); for (int i = -2; i <= 2; i++) W.SpawnProp(Mathf.Abs(_dir.x) > Mathf.Abs(_dir.y) ? "auth_pipe_v" : "auth_pipe_h", mid + side * i * 1.5f, 0, "check_pipe"); W.PropsChanged(); yield return null; yield return null;
                var t = Make("kestrel", _a + _dir * 10.5f, h + 90, Team.Halyard); t.Hp = t.MaxHp = 1e6f; t.Invulnerable = false; var b = Unit.Spawn("bailiff", _a + _dir * 1.5f, h, Team.Authority, "check"); _mine.Add(b); bool sees = Perception.LineClear(b.Pos, t.Pos), shut = Perception.Short(b, t); b.Brain.Alert(t.Pos); b.Brain.SetOrder(Order.AttackMove(t.Pos)); float s = 0, hp = t.Hp; while (t.Hp >= hp && s < 14) { t.Velocity = Vector2.zero; s += Time.deltaTime; yield return null; }
                Check("low cover", sees && shut && t.Hp < hp, $"seen over the pipe {sees}, shots stopped {shut}, first hit after {s:0.0}s from {Vector2.Distance(b.Position, t.Position):0.0} units"); Lay.Gone("check_pipe"); yield return null; yield return Clean();
            }
            // ---- the welder cuts buildings, and what is lying about can be sent home without a fuss
            {
                var p = W.SpawnProp("auth_crate", _a + _dir * 4, 0, "check_prop"); p.Hp = 200; W.PropsChanged(); yield return null; var l = Make("lamprey", _a, h, Team.Halyard); l.IsPlayerControlled = true; float t = 0; while (!p.Destroyed && t < 8) { l.Control = new UnitControl { HasAim = true, AimPoint = _a + _dir * 4, Primary = true }; t += Time.deltaTime; yield return null; }
                Check("welder on scenery", p.Destroyed, $"200 points of crate cut through in {t:0.0}s"); l.IsPlayerControlled = false; Lay.Gone("check_prop"); yield return Clean();
                int s0 = MissionDirector.I.Salvage; Battle.I.Pickups.Drop(_a + _dir * 12, 70); yield return Sec(0.2f); int sum = Battle.I.Pickups.SendHome(), again = Battle.I.Pickups.SendHome(); yield return Sec(1.5f); Check("salvage sent home", sum >= 70 && again == 0 && MissionDirector.I.Salvage - s0 == sum, $"{sum} booked, {again} the second time, salvage +{MissionDirector.I.Salvage - s0}");
            }
            // ---- cliffs and solid props hold, whoever is pushing
            {
                int bad = 0, runs = 0; foreach (var id in new[] { "kestrel", "bulwark", "notary", "sandpiper" })
                {
                    var def = UnitCatalog.Get(id); if (def.Move == MoveKind.Air) continue; var r = new System.Random(9); for (int n = 0; n < 14; n++)
                    {
                        Vector2 p = default; bool found = false; for (int q = 0; q < 400 && !found; q++) { int x = r.Next(8, Map.W - 8), y = r.Next(8, Map.H - 8); if (!Battle.I.Ground.Solid(x, y, def.Move == MoveKind.Hover)) continue; p = W.Nav.NearestWalkable(new Vector2(x + 0.5f, y + 0.5f), def.Move, def.Radius, 6); found = Vector2.Distance(p, new Vector2(x, y)) < 6 && W.Nav.IsWalkable(p, def.Move, def.Radius) && Map.DepthAt(p) < 0.1f; if (found) _dirs.Add((new Vector2(x + 0.5f, y + 0.5f) - p).normalized); }
                        if (found) { var u = Make(id, p, 0, Team.Halyard); u.Invulnerable = true; runs++; }
                    }
                }
                for (float t = 0; t < 2.5f; t += Time.deltaTime) { for (int i = 0; i < _mine.Count; i++) { _mine[i].Control = new UnitControl { Move = _dirs[i] }; if (t > 1 && t < 1.1f) _mine[i].Push(_dirs[i] * 14); } yield return null; }
                foreach (var u in _mine) { var c = u.Position; if (Battle.I.Ground.Solid((int)c.x, (int)c.y, u.Def.Move == MoveKind.Hover)) bad++; } Check("walls", bad == 0 && runs > 20, $"{runs} machines driven into cliffs and rocks, {bad} ended up inside one"); _dirs.Clear(); yield return Clean();
            }
            // ---- upgrades
            {
                int wrong = 0, behaviour = 0, total = 0; foreach (var id in UnitCatalog.PlayerRigs) for (int tr = 0; tr < 4; tr++) for (int l = 1; l <= 3; l++) { var d = UpgradeCatalog.Get(id, (UpgradeTrack)tr, l); total++; if (d == null || d.Cost < 60 || d.Cost > 400 || string.IsNullOrEmpty(d.Name) || string.IsNullOrEmpty(d.Effect)) wrong++; else if (l == 3 && d.ChangesBehaviour) behaviour++; }
                Check("upgrade table", wrong == 0 && behaviour >= 12, $"{total} upgrades, {wrong} incomplete, {behaviour} top levels change behaviour");
                int dead = 0; foreach (var id in UnitCatalog.PlayerRigs)
                {
                    var u = Make(id, _a, h, Team.Halyard, new[] { 3, 3, 3, 3 }); var t = Dummy(_a + _dir * (id == "lamprey" ? 5 : 9), h + 90); var t2 = Dummy(_a + _dir * 12, h + 90); float hp = t.Hp + t2.Hp; u.Control = new UnitControl { Ability = true, HasAim = true, AimPoint = t.Position }; yield return null;
                    for (float s = 0; s < 4; s += Time.deltaTime) { u.Control = new UnitControl { HasAim = true, AimPoint = t.Position, Primary = true, Secondary = true }; yield return null; } if (!(t.Hp + t2.Hp < hp)) dead++; yield return Clean();
                }
                Check("fully upgraded rigs", dead == 0, $"all six fire primary, secondary and ability at level 3, {dead} did no damage");
            }
        }
        readonly List<Vector2> _dirs = new List<Vector2>();
    }
}
