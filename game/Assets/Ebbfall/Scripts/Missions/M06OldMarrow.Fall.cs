using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>
    /// The fall. The machine comes apart in the order it was put together: heart, stays, boom, tail, deck. The wheel goes its own way.
    /// Then nothing makes a sound.
    /// </summary>
    public partial class M06OldMarrow
    {
        const float Sheet = 1088, WreckSheet = 1280;
        class Piece { public SpriteRenderer R; public Vector2 Home; public float Turn, Drop; public void Put(Vector2 at, float jig = 0) { R.transform.position = at + Home + new Vector2(Random.Range(-jig, jig), -Drop + Random.Range(-jig, jig)); R.transform.rotation = Quaternion.Euler(0, 0, Turn); } }
        bool _west; float Side => _west ? -1 : 1;
        /// <summary>Cut a part out of the broken hull, hinged somewhere. Pixels of the east-facing picture from its top left corner.</summary>
        Piece Slice(string name, float x, float y, float w, float h, float hx, float hy, int order)
        {
            var f = _boss.Art.HullBroken.Frames[_west ? 1 : 0]; float k = f.rect.width / Sheet; if (_west) { x = Sheet - x - w; hx = Sheet - hx; } var rect = new Rect(f.rect.x + x * k, f.rect.y + (Sheet - y - h) * k, w * k, h * k);
            var s = Sprite.Create(f.texture, rect, new Vector2((hx - x) / w, (y + h - hy) / h), 64 * k, 0, SpriteMeshType.FullRect); var r = Proc.Renderer(name, World.transform, s, Proc.Lit, Layers.World, order); return new Piece { R = r, Home = new Vector2((hx - Sheet / 2) / 64, (Sheet / 2 - hy) / 64 + 0.9f) };
        }
        /// <summary>A piece of the wreck picture cut out along an outline: pixels from its top left corner, fanned from the first point.</summary>
        SpriteRenderer WreckPart(string name, Vector2[] cut, int order, Vector2 origin)
        {
            var a = _boss.Art.Wreck; float k = a.rect.width / WreckSheet; Vector2 lo = cut[0], hi = cut[0]; foreach (var p in cut) { lo = Vector2.Min(lo, p); hi = Vector2.Max(hi, p); } var size = hi - lo;
            var s = Sprite.Create(a.texture, new Rect(a.rect.x + lo.x * k, a.rect.y + (WreckSheet - hi.y) * k, size.x * k, size.y * k), new Vector2((origin.x - lo.x) / size.x, (hi.y - origin.y) / size.y), 64 * k, 0, SpriteMeshType.FullRect);
            var v = new Vector2[cut.Length]; var t = new ushort[(cut.Length - 2) * 3]; for (int i = 0; i < v.Length; i++) v[i] = new Vector2((cut[i].x - lo.x) * k, (hi.y - cut[i].y) * k); for (int i = 0; i < cut.Length - 2; i++) { t[i * 3] = 0; t[i * 3 + 1] = (ushort)(i + 1); t[i * 3 + 2] = (ushort)(i + 2); } s.OverrideGeometry(v, t);
            var r = Proc.Renderer(name, World.transform, s, Proc.Lit, Layers.World, order); r.flipX = _west; return r;
        }
        static Vector2[] Cut(params Vector2[] p) => p;
        static readonly Vector2 WheelHub = V(1003, 690);
        static readonly Vector2[] WheelCut = Cut(WheelHub, V(896, 622), V(930, 609), V(985, 618), V(1022, 624), V(1035, 606), V(1034, 574), V(1050, 563), V(1086, 562), V(1089, 586), V(1114, 585), V(1146, 608), V(1150, 640), V(1155, 690), V(1158, 736), V(1122, 742), V(1118, 780), V(1100, 789), V(1092, 776), V(1056, 776), V(1054, 805), V(1012, 818), V(1006, 790), V(976, 792), V(968, 814), V(922, 815), V(917, 790), V(892, 792), V(870, 772), V(862, 704), V(874, 692), V(890, 688), V(889, 640), V(884, 618), V(896, 622));
        static readonly Vector2[][] HullCuts = { Cut(V(0, 0), V(872, 0), V(872, 590), V(846, 622), V(838, 700), V(836, 760), V(842, 800), V(842, 1280), V(0, 1280)), Cut(V(872, 0), V(1280, 0), V(1280, 556), V(872, 556)), Cut(V(872, 556), V(962, 556), V(994, 568), V(1024, 612), V(1020, 623), V(960, 607), V(872, 590)), Cut(V(842, 800), V(872, 806), V(926, 816), V(930, 905), V(900, 990), V(842, 1010)) };
        static float Ease(float t) { t = Mathf.Clamp01(t); return t * t * t; }

        IEnumerator Fall()
        {
            if (_boss == null || !_boss.Alive) { yield return Wait(5); yield break; }
            _west = _m.West; Vector2 at = _boss.Position, heart = _m.Core; int z = Layers.SortY(at.y); var cam = CameraRig.I; cam.Focus = at + V(Side * 1.5f, 0.4f); cam.FocusSize = 12.5f; GameEvents.RaiseBossChanged(null, null); AudioDirector.Music(null, 3.5f); StandBack(at);
            foreach (var u in new List<Unit>(Unit.All)) { if (u.Tag == "squad") u.Invulnerable = true; else if (u.Team == Team.Authority && u != _boss && u.Parent != _boss) Sites.Here.Dead(u, 0.4f + Random.value * 2.4f); }
            // Whatever is still in the air comes down first; the wheel loses heart while it does.
            AudioDirector.Play("ram", at, 0.9f, 0.3f); for (float hold = 0; hold < 0.7f || hold < 2.6f && Battle.I.Shots.LiveCount > 0; hold += Time.deltaTime) { if (Random.value < Time.deltaTime * 7) { Fx.Play("impact_arc", heart + Random.insideUnitCircle * 1.6f, 0, 1.2f, 2.6f); Fx.Light(heart, new Color(1, 0.62f, 0.26f), 9, 2, 0.12f, 3); } yield return null; }

            // Its own drawing is put away and the pieces stand exactly where it stood.
            var legs = Slice("legs", 190, 622, 660, 300, 520, 780, z - 2); var body = Slice("body", 172, 236, 570, 392, 505, 600, z); var tail = Slice("tail", 0, 336, 172, 340, 172, 480, z - 1); var arms = Slice("arms", 740, 380, 190, 270, 742, 500, z + 1); var foot = Slice("tail foot", 172, 628, 74, 36, 200, 628, z - 3); var parts = new List<Piece> { legs, body, tail, arms, foot };
            var wheel = Proc.Renderer("wheel", World.transform, _boss.Art.Wheel.Frames[_west ? _boss.Art.WheelFrames : 0], Proc.Lit, Layers.World, z + 2); Vector2 hub = new Vector2(Side * _boss.Art.WheelMount.x, _boss.Art.WheelMount.z * Proj.HeightToY); var shade = Proc.Renderer("shade", World.transform, _boss.Art.Shadow.Frames[_west ? 1 : 0], Proc.Lit, Layers.Shadow, 5); shade.transform.position = at + _shadeOffset; _boss.Hidden = true;
            Fx.Play("explosion_small", heart, 0, 3, 2.6f); Fx.Play("explosion_small", heart + V(1.6f, 0.6f), 0, 1.7f, 3); Fx.Play("explosion_small", heart + V(-1.8f, 0.2f), 0, 1.5f, 3); Fx.Play("debris_metal", heart, 0, 2.6f, 3); Fx.Light(heart, new Color(1, 0.62f, 0.26f), 26, 3.4f, 1.6f, 3); Fx.Play("shockwave", heart, 0, 2, 0); AudioDirector.Play("explosion_boss", heart); Fx.Shake(1, heart); var glow = Proc.Renderer("heart", World.transform, Proc.Glow, Proc.Additive, Layers.Air, 40);

            var stays = new List<LineRenderer>(); Vector2 mast = at + V(Side * 0.5f, 5.1f); Vector2[] ends = { at + V(Side * 5.7f, 2.9f), at + V(Side * 5.7f, 1.2f), at + V(Side * -3.6f, 3.4f) }; float[] snap = { 1.0f, 1.8f, 3.5f }; for (int i = 0; i < 3; i++) { var l = new GameObject("stay").AddComponent<LineRenderer>(); l.transform.SetParent(World.transform, false); l.sharedMaterial = Proc.Unlit; l.startColor = l.endColor = new Color(0.1f, 0.09f, 0.08f, 1); l.startWidth = l.endWidth = 0.09f; l.positionCount = 12; l.sortingLayerName = Layers.Air; l.sortingOrder = 30; l.useWorldSpace = true; stays.Add(l); }
            float pop = 0.15f, turn = 0, spin = _boss.Art.WheelFps, rock = 0, t = 0, vz = 0, wz = 0, ground = 0, trail = 0; int pops = 0; bool armsDown = false, tailDown = false, deckDown = false, rolling = false, lying = false; Vector2 w = at + new Vector2(Side * _boss.Art.WheelMount.x, 0), wv = default; SpriteRenderer flat = null, flatShade = null; float lay = 0;
            while (t < 8.4f)
            {
                float dt = Time.deltaTime; t += dt; foreach (var r in Squad.Rigs) { Vector2 o = r.Position - at; if (Mathf.Abs(o.x) < 10 && o.y > -6.6f && o.y < 6) r.Push(V(o.x > 0 ? 8 : -8, o.y > 2 ? 34 : -34) * dt * 3); } float groan = Mathf.Clamp01((t - 4.5f) / 1.1f), fall = Ease((t - 5.6f) / 0.75f), lean = -2.2f * Side * Mathf.SmoothStep(0, 1, t / 2.6f) - 3.4f * Side * Mathf.SmoothStep(0, 1, groan);
                // Heart: burns white, then runs down through the hull.
                if (glow != null) { float g = t < 5.6f ? 1 : Mathf.Max(0, 1 - (t - 5.6f) * 2.5f); glow.transform.position = heart + V(0, 2.7f - body.Drop); glow.transform.localScale = Vector3.one * (5 + Mathf.Sin(t * 23) * 0.5f + 2 * Mathf.Exp(-t * 2)); glow.color = new Color(1, 0.5f, 0.17f, 0.85f * g); }
                pop -= dt; if (pop <= 0 && t < 5.4f) { pop = t < 2.2f ? Random.Range(0.2f, 0.38f) : Random.Range(0.4f, 0.8f); float k = Random.Range(-7.4f, 5.4f); Vector2 q = at + V(Side * k, Random.Range(-0.8f, 1.4f)); bool big = pops++ % 4 == 0; Fx.Play("explosion_small", q, 0, big ? 1.9f : 1.15f, 2.4f); AudioDirector.Play(big ? "explosion_large" : "explosion_medium", q, 0.8f); Fx.Play("debris_metal", q, 0, 1.3f, 2.4f); Fx.Play("sparks", q, 90, 1.6f, 2.4f); Fx.Shake(big ? 0.45f : 0.2f, q); }
                // The stays let go one after another.
                for (int i = 0; i < 3; i++)
                {
                    var l = stays[i]; if (l == null) continue; float a = t - snap[i]; if (a > 0 && a - dt <= 0) { AudioDirector.Play("impact_arc", mast); AudioDirector.Play("ricochet", ends[i]); Fx.Play("impact_arc", ends[i], 0, 1.6f, 0); Fx.Play("sparks", mast, 0, 1.8f, 0); Fx.Shake(0.4f, mast); } if (a > 1) { Object.Destroy(l.gameObject); stays[i] = null; continue; }
                    for (int n = 0; n < 12; n++) { float u = n / 11f; Vector2 p = Vector2.Lerp(mast - V(0, body.Drop), ends[i], u); if (a > 0) { float whip = u * u * Mathf.Sin(a * 9 - u * 5) * 2.6f * (1 - a * 0.6f); p += V(-Side * whip * (i == 2 ? -1 : 1), u * (3.2f * a - 6.5f * a * a) + whip * 0.5f); } else p.y -= 0.25f * 4 * u * (1 - u); l.SetPosition(n, p); } var c = l.startColor; c.a = a > 0.5f ? 1 - (a - 0.5f) * 2 : 1; l.startColor = l.endColor = c;
                }
                // Boom, 2.3 s: it drops and lets the wheel go.
                float arm = Ease((t - 2.3f) / 0.65f); arms.Turn = -Side * (6 * Mathf.Clamp01((t - 1) * 2) + 21 * arm); arms.Drop = 0.5f * arm; if (!armsDown && arm >= 1) { armsDown = rolling = true; wv = V(Side * 7.6f, at.y > 85 ? -1.6f : -0.5f); vz = 3.4f; ground = World.Map.HeightAt(w); Thud(at + V(Side * 5, -0.6f), 0.75f); }
                // Tail, 3.6 s.
                float drop = Ease((t - 3.6f) / 0.6f); tail.Turn = Side * 19 * drop; tail.Drop = 0.35f * drop; if (!tailDown && drop >= 1) { tailDown = true; Thud(at + V(-Side * 7, -1.2f), 0.7f); if (Dig.Here != null) Dig.Here.Heap(at + V(-Side * 8, -1), 2.6f, 0.6f); }
                // The deck stands a moment longer than anyone expects.
                body.Turn = lean * (1 - fall); body.Drop = 0.25f * groan + 1.35f * fall; legs.Drop = 0.15f * fall; arms.Drop += body.Drop * 0.5f; tail.Drop += body.Drop * 0.5f; rock -= dt; if (t > 4.4f && t < 6.2f && rock <= 0) { rock = 0.07f; Vector2 q = at + Random.insideUnitCircle.normalized * Random.Range(7f, 17f); Fx.Play("impact_dirt", q, 0, 1.6f); if (Random.value < 0.5f) Fx.Play("debris_stone", q, 0, 1.3f, 1.5f); Fx.Play("sparks", at + V(Random.Range(-3, 3f), 0), 0, 1.4f, 2); Fx.Shake(0.16f + 0.2f * groan, at); } if (t > 4.6f && t - dt <= 4.6f) { AudioDirector.Play("ram", at, 1, 0.3f); AudioDirector.Play("ram", at, 0.8f, 0.4f); }
                if (!deckDown) { float jig = t < 0.6f ? 0.07f : t > 4.5f ? 0.05f * groan + 0.02f : 0.02f; foreach (var p in parts) p.Put(at, jig); shade.color = new Color(1, 1, 1, 1 - 0.5f * fall); }
                if (!deckDown && fall >= 1) { deckDown = true; foreach (var p in parts) Object.Destroy(p.R.gameObject); parts.Clear(); Object.Destroy(shade.gameObject); if (glow != null) Object.Destroy(glow.gameObject); foreach (var l in stays) if (l != null) Object.Destroy(l.gameObject); Deck(at, z); cam.FocusSize = 14.5f; }
                // The wheel.
                if (!lying)
                {
                    spin = Mathf.MoveTowards(spin, rolling ? wv.magnitude * 5.2f : 2.5f, dt * (rolling ? 40 : 5)); turn += spin * dt; int per = _boss.Art.WheelFrames; wheel.sprite = _boss.Art.Wheel.Frames[((int)Mathf.Repeat(turn, per) + (_west ? per : 0)) % _boss.Art.Wheel.Count];
                    if (rolling)
                    {
                        w += wv * dt; if (w.x < 10 || w.x > World.Map.W - 10) wv.x *= -0.4f; wv = Vector2.MoveTowards(wv, default, dt * (wz > 0.05f ? 0.3f : 1.75f)); float h = World.Map.HeightAt(w); if (h < ground) wz += ground - h; else wz = Mathf.Max(0, wz - (h - ground)); ground = h; vz -= 15 * dt; wz += vz * dt; if (wz <= 0) { if (vz < -3.5f) { Thud(w, Mathf.Clamp01(-vz * 0.07f)); vz *= -0.34f; } else vz = 0; wz = 0; }
                        trail -= dt; if (trail <= 0) { trail = 0.06f; if (wz < 0.2f) { Fx.Play("dust_land", w + V(-Side * 1.6f, -0.2f), 0, 1.5f); Fx.Play("debris_stone", w, 90, 0.7f, 0.3f); if (Dig.Here != null) Dig.Here.Bite(w, 0.7f, 0.35f); } World.SplashProps(w, 1.6f, 400, DamageKind.Ram, null); foreach (var r in Squad.Rigs) if ((r.Position - w).sqrMagnitude < 9) r.Push(V(wv.x * 0.4f, r.Position.y < w.y ? -9 : 9)); }
                        float slow = Mathf.Clamp01(1 - wv.magnitude / 2.4f); wheel.transform.rotation = Quaternion.Euler(0, 0, Mathf.Sin(t * 7) * 9 * slow); wheel.sortingOrder = Layers.SortY(w.y - 0.4f);
                        if (wv.magnitude < 0.5f) { lying = true; lay = t; wheel.enabled = false; flat = WreckPart("wheel flat", WheelCut, Layers.SortY(w.y), WheelHub); flat.transform.position = w + V(0, 0.2f); flatShade = WreckPart("wheel shade", WheelCut, 5, WheelHub); flatShade.sortingLayerName = Layers.Shadow; flatShade.color = new Color(0, 0, 0, 0.55f); flatShade.transform.position = w + V(0.5f, -0.45f); Thud(w, 0.6f); }
                    }
                    wheel.transform.position = w + V(0, hub.y + wz * Proj.HeightToY); if (!rolling) wheel.transform.position += (Vector3)new Vector2(Random.Range(-0.03f, 0.03f), -0.2f * arm);
                }
                else if (flat != null) { float a = t - lay; flat.transform.rotation = Quaternion.Euler(0, 0, Mathf.Sin(a * 13) * 3 * Mathf.Max(0, 1 - a * 1.6f)); }
                yield return null;
            }
            // Nothing at all.
            AudioDirector.Ambient(null); cam.FocusSize = 15.5f;
        }
        /// <summary>The picture is the machine's now: the squad pulls back to the near side and turns to watch.</summary>
        void StandBack(Vector2 at)
        {
            Squad.InputEnabled = false; _bot = Squad.ControlOverride; PlayerInput.Flush(); Squad.SetOrder(SquadOrder.Follow); foreach (var r in Squad.Rigs) r.HoldFire = true; foreach (var s in Battle.I.Fields.Smokes) { s.Age = Mathf.Max(s.Age, s.Life - 1); Fx.StopLoops(s.P, 1); } Vector2 from = Squad.Active != null ? Squad.Active.Position : at + V(0, -9), to = World.Nav.NearestWalkable(at + V(Mathf.Clamp(from.x - at.x, -6, 6), from.y > at.y + 3 ? 9.6f : -9), MoveKind.Tracked, 1.5f);
            Squad.ControlOverride = u => { Vector2 d = to - u.Position, off = u.Position - at; if (Mathf.Abs(off.x) < 10 && Mathf.Abs(off.y) < 5) d = V(0, off.y > 3 ? 1 : -1); return new UnitControl { Move = d.sqrMagnitude > 2 ? d.normalized : Vector2.zero, HasAim = true, AimPoint = at }; };
        }
        System.Func<Unit, UnitControl> _bot; void HandBack() { if (_bot == null && Squad.ControlOverride == null) return; Squad.ControlOverride = _bot; Squad.InputEnabled = true; }
        static readonly Vector2 _shadeOffset = new Vector2(0, -0.4f);
        static void Thud(Vector2 p, float force) { AudioDirector.Play("land_thud", p, 0.6f + force * 0.4f); if (force > 0.5f) AudioDirector.Play("explosion_large", p, 0.6f); Fx.Shake(force, p); for (int i = 0; i < 7; i++) Fx.Play("dust_land", p + Proj.Dir(i * 51) * (1 + force), 0, 1.6f + force * 1.6f); Fx.Play("impact_large", p, 0, 1 + force); Fx.Play("debris_stone", p, 0, 1 + force, 0.4f); }
        /// <summary>Two thousand tons arrive at once. The wreck lies there when the dust has gone.</summary>
        void Deck(Vector2 at, int z)
        {
            Vector2 mid = V(WreckSheet / 2, WreckSheet / 2 + 0.6f * 64); foreach (var cut in HullCuts) WreckPart("wreck", cut, z - 1, mid).transform.position = at;
            GameEvents.RaiseUnitDestroyed(_boss, new DamageInfo { Kind = DamageKind.Script, Point = at }); Director.AddSalvage(_boss.Def.SalvageDrop); _boss.Despawn(); AudioDirector.Play("explosion_boss", at); AudioDirector.Play("explosion_large", at); AudioDirector.Play("land_thud", at); Fx.Shake(1, at); if (CameraRig.I != null) CameraRig.I.AddTrauma(1);
            for (int i = 0; i < 5; i++) Fx.Play("explosion_small", at + V(-5 + i * 2.5f, Random.Range(-0.8f, 1.2f)), 0, i == 2 ? 2.8f : 1.8f, 1); for (int i = 0; i < 16; i++) Fx.Play("dust_land", at + V(Random.Range(-8, 8f), Random.Range(-3.4f, 3.4f)), 0, Random.Range(3.4f, 4.6f)); Fx.Light(at, new Color(1, 0.7f, 0.4f), 34, 3.6f, 0.9f, 3); Fx.Play("shockwave", at, 0, 3.4f, 0); for (int i = 0; i < 10; i++) { Vector2 p = at + V(Random.Range(-7, 7f), Random.Range(-3, 3f)); Fx.Play("debris_metal", p, 0, 1.8f, 1); Fx.Decal("scorch", p, Random.value * 360, 2.2f, 200); } Fx.Loop("fire_loop", at + V(-Side * 0.4f, 0.8f), 0.9f, 60); Fx.Loop("smolder", at + V(Side * 2.6f, 0.2f), 1.2f, 60); World.StartCoroutine(Settle(at));
        }
        /// <summary>A wall of dust runs out over the pit, then the air clears further than it has in years.</summary>
        IEnumerator Settle(Vector2 at)
        {
            var thick = World.Ambience.Clone(); var clear = World.Ambience.Clone(); thick.Dust = 0.75f; thick.Wind = default; clear.Dust = 0.03f; clear.Wind = default; clear.LightIntensity = 1.08f; clear.GlobalLight = new Color(1, 0.83f, 0.66f); clear.Saturation = 4; World.FadeAmbience(thick, 0.9f);
            for (float r = 3; r < 22; r += 1.5f) { int n = 10 + (int)r; for (int i = 0; i < n; i++) if (Random.value < 0.75f) Fx.Play("dust_land", at + Proj.Dir(i * 360f / n + Random.value * 12) * r * V2(1, 0.72f), 0, Random.Range(2.4f, 4.2f)); Fx.Shake(0.3f, at); yield return new WaitForSeconds(0.085f); } yield return new WaitForSeconds(0.7f); World.FadeAmbience(clear, 4);
        }
        static Vector2 V2(float x, float y) => new Vector2(x, y);
    }
}
