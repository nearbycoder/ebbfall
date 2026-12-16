using System.Collections.Generic;
using UnityEngine;
using Random = UnityEngine.Random;

namespace Ebbfall
{
    /// <summary>What every effect looks like. Sizes are world units; `s` is the caller's scale, `z` height above the ground.</summary>
    public partial class FxSystem
    {
        delegate void Recipe(Vector2 at, float ang, float s, float z);
        readonly Dictionary<string, Recipe> _recipes = new Dictionary<string, Recipe>(); readonly HashSet<string> _unknown = new HashSet<string>();

        // ---- palette
        static Color32 Hex(int rgb) => new Color32((byte)(rgb >> 16), (byte)(rgb >> 8), (byte)rgb, 255);
        static readonly Color32 Black = Hex(0x1E1B1A), Soot = Hex(0x3B3634), Ash = Hex(0x6E6761), Pale = Hex(0xC9C4BC), Steam = Hex(0xEEF1F0), FoamWhite = Hex(0xF2F8F5), Sea = Hex(0xBFD9D6), Iron = Hex(0x5C5A5A), Bone = Hex(0xF6F8FA), Chalk = Hex(0xCFC8BA), Arc = Hex(0x8CE8FF), Mend = Hex(0x7FF0D8), BrassGlow = Hex(0xFFB24A), Ember = Hex(0xFFA24A), Alarm = Hex(0xFF5A32);
        static readonly Color FireLight = new Color(1, 0.60f, 0.27f), ArcLight = new Color(0.40f, 0.85f, 1), MendLight = new Color(0.35f, 1, 0.82f);
        static readonly Color32[] DustOf = { Hex(0xB39A78), Hex(0xF0E8D8), Hex(0xC2AB89), Hex(0xA39C90), Hex(0xA99983), Hex(0xA5A4A0) };
        static readonly Color32[] SoilOf = { Hex(0x5D4C39), Hex(0xB9AE9B), Hex(0x6D5B45), Hex(0x4C4843), Hex(0x6B5D4D), Hex(0x5A5856) };

        short aFire, aFireS, aSmokeA, aSmokeB, aDust, aFlames, aSplash, aScorch, aCrater, aRing, aFoam, aFlare, aMuzzle, aBolt, aCeramic, aMetal, aGlow, aTracks, aWheels, aOil, aSpark, aEmber, aDrop, aPlus, aGlint, aThin, aPuff;

        static float R(float a, float b) => Random.Range(a, b);
        static Vector2 InDisc(float r) => Random.insideUnitCircle * r;
        static int Scaled(float n) => Mathf.Max(1, Mathf.RoundToInt(n * (Quality == 0 ? 0.5f : Quality == 1 ? 0.8f : 1)));
        static Surface SurfaceAt(Vector2 p) => World.I != null ? World.I.Map.SurfaceAt(p) : Surface.Silt;
        static Color32 DustAt(Vector2 p) => DustOf[(int)SurfaceAt(p)];
        static Color32 SoilAt(Vector2 p) => SoilOf[(int)SurfaceAt(p)];
        static float DepthAt(Vector2 p) => World.I != null ? World.I.Map.DepthAt(p) : 0;

        public void Play(string id, Vector2 pos, float angleDeg, float scale, float height)
        {
            if (!InView(pos, 9)) return;
            if (_recipes.TryGetValue(id, out var r)) { r(pos, angleDeg, scale, height); return; }
            if (_unknown.Add(id)) Debug.LogWarning("Fx: no effect called " + id); Puffs(pos, 2, 0.2f, 0.5f, 1, 0.8f, Pale, 0.4f, height);
        }

        // ---- building blocks
        void Glow(Vector2 at, float z, float size, Color32 tint, float alpha, float life, float gain = 1.5f, float grow = 1.25f)
        {
            if (Calm) { alpha *= 0.35f; gain *= 0.5f; } ref var p = ref Emit(Pool.Fire, aGlow, at.x, at.y, z, life, size, size * grow); p.Tint = tint; p.Alpha = alpha; p.Add = 1; p.Lit = 0; p.Gain = gain; p.Out = 1;
        }
        void Flare(Vector2 at, float z, float size, float life) { ref var p = ref Emit(Pool.Fire, aFlare, at.x, at.y, z, life, size * 0.8f, size * 1.15f); p.Rot = R(0, 360); p.Gain = Calm ? 0.4f : 1.25f; p.Out = 0.8f; p.Lit = 0; }
        void Puffs(Vector2 at, int n, float spread, float s0, float s1, float life, Color32 tint, float alpha, float z = 0, float rise = 0.5f, float push = 0.5f, Pool pool = Pool.Smoke, float wind = 0.7f)
        {
            for (int i = 0; i < n; i++)
            {
                var o = InDisc(spread); ref var p = ref Emit(pool, Random.value < 0.5f ? aSmokeA : aSmokeB, at.x + o.x, at.y + o.y, z + R(0, spread * 0.4f), life * R(0.75f, 1.25f), s0 * R(0.8f, 1.2f), s1 * R(0.8f, 1.2f));
                p.Vx = o.x * push / Mathf.Max(0.1f, spread); p.Vy = o.y * push / Mathf.Max(0.1f, spread); p.Vz = rise * R(0.7f, 1.3f); p.Drag = 1.1f; p.Tint = tint; p.Alpha = alpha; p.In = 0.08f; p.Out = 0.75f; p.F0 = R(0, 4); p.Rot = R(-25, 25); p.Spin = R(-8, 8); p.Wind = wind;
            }
        }
        /// <summary>Cheap soft blob for things that are emitted all the time.</summary>
        ref P Wisp(Pool pool, Vector2 at, float z, float s0, float s1, float life, Color32 tint, float alpha)
        {
            ref var p = ref Emit(pool, aPuff, at.x, at.y, z, life, s0, s1); p.Rot = R(0, 360); p.Spin = R(-30, 30); p.Tint = tint; p.Alpha = alpha; p.In = 0.06f; p.Out = 0.9f; p.Wind = 0.6f; return ref p;
        }
        void Sparks(Vector2 at, float z, int n, float ang, float cone, float vmin, float vmax, float life, float size = 0.16f, float up = 0.5f, float gain = 2, Color32? tint = null, float spread = 0)
        {
            for (int i = 0; i < n; i++)
            {
                var d = Proj.Dir(ang + R(-cone, cone)); float v = R(vmin, vmax), lift = R(-0.1f, 1) * up; float off = spread * R(0.3f, 1); ref var p = ref Emit(Pool.Spark, aSpark, at.x + d.x * off, at.y + d.y * off, Mathf.Max(0.05f, z), life * R(0.5f, 1.2f), size, size * 0.6f);
                p.Vx = d.x * v * (1 - lift * 0.5f); p.Vy = d.y * v * (1 - lift * 0.5f); p.Vz = v * lift; p.Grav = 15; p.Drag = 1.6f; p.Stretch = 0.04f; p.Out = 0.45f; p.Lit = 0;
                if (tint.HasValue) { p.Tint = tint.Value; p.Add = 1; p.Gain = gain; } else p.Gain = gain;
            }
        }
        void Embers(Vector2 at, float z, int n, float spread, float life)
        {
            for (int i = 0; i < n; i++) { var o = InDisc(spread); ref var p = ref Emit(Pool.Spark, aEmber, at.x + o.x, at.y + o.y, z + R(0, 0.6f), life * R(0.6f, 1.3f), R(0.07f, 0.15f), 0.03f); p.Vx = o.x * 0.8f; p.Vy = o.y * 0.8f; p.Vz = R(0.8f, 2.6f); p.Drag = 0.7f; p.Wind = 0.9f; p.Gain = 2.2f; p.Out = 0.3f; p.Lit = 0; }
        }
        void Shards(Vector2 at, float z, int n, short art, Color32 tint, float vmin, float vmax, float size, float rest, float spread = 0.3f)
        {
            for (int i = 0; i < n; i++)
            {
                var d = Proj.Dir(R(0, 360)); float v = R(vmin, vmax); ref var p = ref Emit(Pool.Low, art, at.x + d.x * spread, at.y + d.y * spread, z + 0.15f, rest * R(0.7f, 1.3f), size * R(0.55f, 1.25f), 0); p.S1 = p.S0;
                p.F0 = p.F1 = Random.Range(0, 8); p.Vx = d.x * v; p.Vy = d.y * v; p.Vz = R(2.5f, 7.5f); p.Grav = 15; p.Drag = 0.25f; p.Rot = R(0, 360); p.Spin = R(-720, 720); p.Flags = Bounce; p.Tint = tint; p.Out = 0.25f;
            }
        }
        void Pebbles(Vector2 at, int n, float v, float size, Color32 tint, float z = 0.05f, float ang = 0, float cone = 180)
        {
            for (int i = 0; i < n; i++) { var d = Proj.Dir(ang + R(-cone, cone)); float k = v * R(0.35f, 1); ref var p = ref Emit(Pool.Smoke, aMetal, at.x, at.y, z, R(0.45f, 0.95f), size * R(0.5f, 1.2f), 0); p.S1 = p.S0 * 0.8f; p.F0 = p.F1 = Random.value < 0.5f ? 1 : 3; p.Vx = d.x * k; p.Vy = d.y * k; p.Vz = R(0.5f, 1.15f) * v; p.Grav = 16; p.Rot = R(0, 360); p.Spin = R(-500, 500); p.Tint = tint; p.Out = 0.3f; }
        }
        void Ring(Vector2 at, float r0, float r1, float life, Color32 tint, float alpha, float add, short art = -1, float gain = 1)
        {
            ref var p = ref Emit(Pool.Low, art < 0 ? aRing : art, at.x, at.y, 0, life, r0 * 2, r1 * 2); p.Tint = tint; p.Alpha = alpha; p.Add = add; p.Lit = 1 - add; p.Gain = gain; p.Out = 0.9f; p.Rot = R(0, 360);
        }
        void DustBurst(Vector2 at, float r, Color32 tint, float alpha, float life = 1) { ref var p = ref Emit(Pool.Low, aDust, at.x, at.y, 0, life, r * 1.7f, r * 2.7f); p.Tint = tint; p.Alpha = alpha; p.Out = 0.35f; p.Rot = R(-30, 30); p.Wind = 0.3f; }
        /// <summary>Soft shade on the ground that ties something in the air to the land.</summary>
        void Shade(Vector2 at, float r, float alpha, float life, float z = 0) { ref var p = ref Emit(Pool.Low, aPuff, at.x + 0.65f * z, at.y - 0.62f * z, 0, life, r * 1.6f, r * 2.4f); p.Tint = new Color32(8, 12, 18, 255); p.Alpha = alpha; p.Out = 0.7f; p.Lit = 0; }
        void Fireball(Vector2 at, float z, float r, float life, float delay = 0, bool big = true, float gain = 1.35f)
        {
            ref var p = ref Emit(Pool.Fire, big ? aFire : aFireS, at.x, at.y, z, life * R(0.9f, 1.15f), r * 2.5f, r * 3.35f); p.Age = -delay; p.Tint = Ash; p.Gain = Calm ? gain * 0.6f : gain; p.Out = 0.2f; p.Slow = 0.62f; p.Rot = R(-28, 28); p.Wind = 0.35f; p.Vz = 0.35f;
        }

        /// <summary>One boiling lump. `heat` is how far into its life it starts: the first pictures are a clean ball, so nothing on show begins before the fourth.</summary>
        void Boil(Vector2 at, float z, float r, float life, float delay, int from, float gain)
        {
            ref var p = ref Emit(Pool.Fire, r > 1.1f ? aFire : aFireS, at.x, at.y, z, life * R(0.85f, 1.2f), r * 1.75f, r * 3.2f); p.Age = -delay; bool late = delay > 0.2f; p.F0 = late ? Mathf.Max(from, 9) : from; p.Tint = Color32.Lerp(Soot, Ash, R(0, 0.7f)); if (late) gain *= 0.8f; p.Gain = Calm ? gain * 0.6f : gain; p.Hot = Calm ? 0.6f : late ? 0.9f : 2.6f; p.Out = 0.28f; p.Slow = 0.5f; p.Rot = R(-50, 50); p.Aspect = R(0.84f, 1.2f); p.Wind = 0.4f; p.Vz = R(0.3f, 0.9f); p.In = delay > 0 ? 0.06f : 0;
        }
        /// <summary>Black smoke that keeps coming off the spot for a while. Each lump is born later and lower than the one before, so the wind leans the whole column.</summary>
        void Pall(Vector2 at, float z, float r, int n, float life, float alpha)
        {
            for (int i = 0; i < n; i++)
            {
                var o = InDisc(r * 0.45f); ref var p = ref Emit(Pool.Smoke, i % 2 == 0 ? aSmokeA : aSmokeB, at.x + o.x, at.y + o.y * 0.7f, z + r * 0.3f, life * R(0.75f, 1.2f), r * R(0.95f, 1.35f), r * R(2.3f, 3.4f)); p.Age = -0.14f - i * R(0.12f, 0.2f);
                p.Tint = Color32.Lerp(Black, Soot, R(0, 0.9f)); p.Alpha = alpha * R(0.8f, 1.1f); p.In = 0.1f; p.Out = 0.72f; p.Vz = R(0.55f, 1.0f) + r * 0.16f; p.Vx = o.x * 0.5f; p.Vy = o.y * 0.4f; p.Drag = 0.16f; p.Wind = R(0.8f, 1.15f); p.Rot = R(-30, 30); p.Spin = R(-7, 7); p.F0 = R(0, 3);
            }
        }
        /// <summary>The blast itself: light first, then the shove that lifts the dust, then fire, then smoke that stays.</summary>
        void Explosion(Vector2 at, float z, float r, int tier)
        {
            float depth = DepthAt(at); bool low = z < 1.2f, wet = low && depth > 0.1f; float over = Calm ? 0.45f : 1;
            Light(at, z + 0.4f, FireLight, r * 5f, 2.1f + r * 0.25f, 0.34f + r * 0.12f); Glow(at, z + 0.3f, r * 6f, Ember, 0.42f * over, 0.14f + r * 0.02f, 1.5f); Flare(at, z + 0.35f, r * 3.4f, 0.085f + r * 0.014f); if (tier >= 1) Flare(at + InDisc(r * 0.3f), z + 0.35f, r * 2.2f, 0.12f + r * 0.018f);
            if (low && !wet)
            {
                var dust = DustAt(at); DustBurst(at, r * 1.7f, dust, 0.6f, 1.0f + r * 0.2f); Push(at, r, dust, tier); Pebbles(at, Scaled(5 + r * 6), 5 + r * 1.8f, 0.15f + r * 0.03f, SoilAt(at)); AutoMark(at, r);
                if (tier >= 1) for (int i = 0; i < tier + 1; i++) { var o = InDisc(r * 0.9f); if (DepthAt(at + o) < 0.05f) { Flame(at + o, 0, r * R(0.4f, 0.7f), R(1.0f, 2.4f), 1.25f, Pool.Low); } }
            }
            if (wet) Splash(at, r * 1.5f);
            // Streamers: burning lumps thrown clear. Drawn first so the fire hides where they start.
            if (tier >= 1) for (int i = 0; i < Scaled(tier * 2 + 2); i++) { var d = Proj.Dir(R(0, 360)); float v = R(5, 10) + r * 1.5f; ref var p = ref Emit(Pool.Fire, aFireS, at.x, at.y, z + 0.3f, R(0.5f, 0.9f), r * 0.24f, r * 0.55f); p.Vx = d.x * v; p.Vy = d.y * v; p.Vz = R(3, 8); p.Grav = 10; p.Drag = 1.2f; p.Tint = Soot; p.F0 = 5; p.F1 = 26; p.Slow = 0.6f; p.Out = 0.6f; p.Gain = 1.7f; p.Rot = R(0, 360); }
            float burn = 0.75f + r * 0.16f; Boil(at, z + 0.1f, r * 0.92f, burn * 1.15f, 0, 4, 1.45f);
            int lobes = tier == 0 ? 2 : tier * 2 + 2; float turn = R(0, 360); for (int i = 0; i < lobes; i++) { var o = Proj.Dir(turn + i * 137.5f) * r * R(0.2f, 0.62f); Boil(at + o, z + R(0, r * 0.3f), r * R(0.46f, 0.82f), burn * R(0.7f, 1.1f), i < 2 ? 0 : R(0.02f, 0.14f), Random.Range(4, 9), R(1.2f, 1.6f)); }
            Shade(at, r * 1.15f, 0.34f, 1.5f + r * 0.3f, z + r * 0.5f);
            Pall(at, z, r, Scaled(tier == 0 ? 2 : 2 + tier * 2), (tier == 0 ? 1.7f : 2.6f + tier * 0.9f) + r * 0.2f, tier == 0 ? 0.42f : 0.62f);
            Sparks(at, z + 0.3f, Scaled(5 + r * 6), 0, 180, 4 + r * 2, 11 + r * 4, 0.35f + r * 0.08f, 0.11f + r * 0.025f, 0.65f, 2.2f, null, r * 0.5f); if (r > 1) Embers(at, z + 0.3f, Scaled(r * 7), r * 0.8f, 1.6f + r * 0.3f);
            AutoShake(tier == 0 ? 0.12f : tier == 1 ? 0.24f : tier == 2 ? 0.42f : 0.85f, at); if (low) DebrisField.I?.Blast(at, r * 2.2f);
        }
        /// <summary>The pressure wave as the ground shows it: a low skirt of dust racing out and losing heart, uneven all the way round.</summary>
        void Push(Vector2 at, float r, Color32 dust, int tier)
        {
            int n = Scaled(7 + tier * 4); float turn = R(0, 360), v = 5.5f + r * 4.2f; for (int i = 0; i < n; i++)
            {
                var d = Proj.Dir(turn + i * 360f / n + R(-11, 11)); float k = R(0.75f, 1.2f); ref var p = ref Emit(Pool.Low, i % 2 == 0 ? aSmokeA : aSmokeB, at.x + d.x * r * 0.5f, at.y + d.y * r * 0.5f, 0.03f, (0.55f + r * 0.16f) * k, r * 0.35f, r * R(1.0f, 1.5f));
                p.Vx = d.x * v * k; p.Vy = d.y * v * k; p.Drag = 3.4f; p.Vz = 0.15f; p.Tint = dust; p.Alpha = 0.46f; p.In = 0.1f; p.Out = 0.9f; p.F0 = R(1, 5); p.Rot = R(0, 360); p.Spin = R(-40, 40); p.Wind = 0.35f;
            }
            ref var w = ref Emit(Pool.Low, aThin, at.x, at.y, 0, 0.13f + r * 0.035f, r * 1.1f, r * 5.2f); w.Tint = dust; w.Alpha = 0.22f; w.Out = 1; w.Lit = 1; w.Flags = Linear;
        }
        void AutoMark(Vector2 at, float r) { _autoMark = _markNext; _autoMarkTime = Time.time; _autoMarkPos = at; AddMark((short)(aScorch + Random.Range(0, 3)), at, R(0, 360), r * 2.9f, r * 2.9f, Hex(0x2A2622), 0.82f, 40); }

        void Splash(Vector2 at, float s, float alpha = 0.95f)
        {
            s = Mathf.Clamp(s, 0.35f, 5); ref var p = ref Emit(Pool.Smoke, aSplash, at.x, at.y, 0, 0.62f + s * 0.11f, s * 2.1f, s * 2.7f); p.Tint = FoamWhite; p.Alpha = alpha; p.Out = 0.3f; if (Random.value < 0.5f) p.Rot = R(-9, 9);
            FoamRing(at, s * 0.35f, s * 1.5f, 0.9f + s * 0.18f, 0.75f); FoamRing(at, s * 0.15f, s * 0.85f, 0.6f + s * 0.15f, 0.5f, 0.12f); if (s > 1) Puffs(at, 2, s * 0.4f, s * 0.9f, s * 1.7f, 0.9f, Steam, 0.22f, 0.3f, 0.7f, 0.8f); Droplets(at, Scaled(3 + s * 4), 2 + s * 1.4f, 0.13f + 0.03f * s);
        }
        void FoamRing(Vector2 at, float r0, float r1, float life, float alpha, float delay = 0) { ref var p = ref Emit(Pool.Low, aFoam, at.x, at.y, 0, life, r0 * 2, r1 * 2); p.Tint = FoamWhite; p.Alpha = alpha; p.Out = 0.8f; p.Rot = R(0, 360); p.Spin = R(-14, 14); p.Age = -delay; }
        void Droplets(Vector2 at, int n, float v, float size, float ang = 0, float cone = 180) { for (int i = 0; i < n; i++) { var d = Proj.Dir(ang + R(-cone, cone)); float k = v * R(0.3f, 1); ref var p = ref Emit(Pool.Smoke, aDrop, at.x, at.y, 0.1f, R(0.35f, 0.75f), size * R(0.6f, 1.2f), size * 0.5f); p.Vx = d.x * k; p.Vy = d.y * k; p.Vz = v * R(0.5f, 1.2f); p.Grav = 13; p.Tint = Sea; p.Alpha = 0.9f; p.Out = 0.3f; p.Stretch = 0.02f; } }

        void Muzzle(Vector2 at, float ang, float z, float len, float life, float light, Color lightColor)
        {
            var d = Proj.Dir(ang); ref var p = ref Emit(Pool.Fire, aMuzzle, at.x + d.x * len * 0.46f, at.y + d.y * len * 0.46f, z, life, len * R(0.85f, 1.1f), len * 1.2f); p.Rot = ang; p.F0 = p.F1 = Random.Range(0, 3); p.Gain = Calm ? 0.6f : 1.7f; p.Out = 0.6f; p.Lit = 0;
            Glow(at + d * len * 0.2f, z, len * 1.7f, Ember, 0.45f, life * 1.5f, 1.5f); if (light > 0) Light(at + d * 0.5f, z, lightColor, len * 2.8f, light, life * 2.2f);
        }
        /// <summary>A spent case hops out sideways, rings on the ground and lies there a while.</summary>
        void Casing(Vector2 at, float ang, float z, float size)
        {
            if (!Room(Pool.Low)) return; var d = Proj.Dir(ang + (Random.value < 0.5f ? 90 : -90) + R(-25, 25)); var b = Proj.Dir(ang); float v = R(1.6f, 3.2f); ref var p = ref Emit(Pool.Low, aMetal, at.x - b.x * 1.2f, at.y - b.y * 1.2f, z, R(6f, 10f), size, size); p.F0 = p.F1 = 4; p.Vx = d.x * v; p.Vy = d.y * v; p.Vz = R(2f, 4f); p.Grav = 15; p.Drag = 0.2f; p.Rot = R(0, 360); p.Spin = R(-900, 900); p.Flags = Bounce; p.Tint = Hex(0xE0B45E); p.Out = 0.2f;
        }
        void Flame(Vector2 at, float z, float size, float life, float gain = 1.25f, Pool pool = Pool.Fire) { ref var p = ref Emit(pool, aFlames, at.x, at.y, z, life, size * 0.85f, size * 1.15f); p.F0 = R(0, 23); p.Gain = Calm ? gain * 0.7f : gain; p.In = 0.18f; p.Out = 0.5f; p.Tint = Ash; p.Lit = 0.5f; p.Rot = R(-8, 8); p.Wind = 0.15f; p.Vz = 0.25f; }
        void DarkSmoke(Vector2 at, float z, float s, float life, float alpha, float rise = 1.2f, bool oil = false) { if (!Room(Pool.Smoke)) return; ref var p = ref Emit(Pool.Smoke, Random.value < 0.5f ? aSmokeA : aSmokeB, at.x + R(-0.1f, 0.1f), at.y + R(-0.1f, 0.1f), z, life * R(0.8f, 1.2f), s * R(0.6f, 0.8f), s * R(1.8f, 2.6f)); p.Vz = rise * R(0.8f, 1.2f); p.Drag = 0.25f; p.Wind = 0.95f; p.Tint = oil ? Color32.Lerp(Black, Soot, R(0, 0.7f)) : Color32.Lerp(Soot, Ash, R(0, 0.5f)); p.Alpha = alpha; p.In = 0.12f; p.Out = 0.85f; p.Rot = R(-30, 30); p.Spin = R(-12, 12); }
        void Dust(Vector2 at, float ang, float s, float alpha)
        {
            if (!Room(Pool.Low)) return; var d = Proj.Dir(ang); var tint = DustAt(at); ref var p = ref Emit(Pool.Low, Random.value < 0.5f ? aSmokeA : aSmokeB, at.x, at.y, 0.05f, R(0.8f, 1.35f), s * 0.65f, s * R(1.9f, 2.7f)); p.Vx = d.x * R(0.5f, 1.6f); p.Vy = d.y * R(0.5f, 1.6f); p.Vz = R(0.2f, 0.5f); p.Drag = 1.4f; p.Wind = 0.8f; p.Tint = tint; p.Alpha = alpha; p.In = 0.1f; p.Out = 0.85f; p.F0 = R(1, 5); p.Rot = R(-25, 25);
            if (Random.value < 0.5f && Room(Pool.Smoke)) { ref var q = ref Wisp(Pool.Smoke, at, 0.25f, s * 0.6f, s * 1.9f, R(0.6f, 1.0f), tint, alpha * 0.3f); q.Vx = d.x; q.Vy = d.y; q.Vz = 0.4f; }
        }
        void Radial(Vector2 at, int n, float r, float v, float s, float life, Color32 tint, float alpha) { float a0 = R(0, 360); for (int i = 0; i < n; i++) { var d = Proj.Dir(a0 + i * 360f / n + R(-12, 12)); ref var p = ref Emit(Pool.Low, i % 2 == 0 ? aSmokeA : aSmokeB, at.x + d.x * r, at.y + d.y * r, 0.05f, life * R(0.8f, 1.2f), s * 0.7f, s * R(1.8f, 2.4f)); p.Vx = d.x * v; p.Vy = d.y * v; p.Drag = 2.2f; p.Vz = 0.3f; p.Tint = tint; p.Alpha = alpha; p.In = 0.08f; p.Out = 0.85f; p.F0 = R(0, 4); p.Rot = R(-25, 25); p.Wind = 0.5f; } }
        void Pluses(Vector2 at, float z, int n, float spread, Color32 tint, float size) { for (int i = 0; i < n; i++) { var o = InDisc(spread); ref var p = ref Emit(Pool.Spark, aPlus, at.x + o.x, at.y + o.y, z + R(0, 0.4f), R(0.6f, 0.95f), size * 0.5f, size); p.Vz = R(1.0f, 1.8f); p.Drag = 0.8f; p.Tint = tint; p.Add = 0.7f; p.Gain = 1; p.Lit = 0; p.Alpha = 0.95f; p.In = 0.15f; p.Age = -R(0, 0.15f); } }
        void Glints(Vector2 at, float z, int n, float v, Color32 tint, float life, float size) { for (int i = 0; i < n; i++) { var d = Proj.Dir(R(0, 360)); float k = v * R(0.3f, 1); ref var p = ref Emit(Pool.Spark, aGlint, at.x, at.y, z, life * R(0.6f, 1.2f), size * R(0.6f, 1.3f), size * 0.3f); p.Vx = d.x * k; p.Vy = d.y * k; p.Vz = R(0.5f, 2.2f); p.Drag = 1.6f; p.Grav = 2.4f; p.Spin = R(-260, 260); p.Rot = R(0, 360); p.Tint = tint; p.Add = 1; p.Gain = 2; p.Lit = 0; p.Wind = 0.4f; } }

        // ---- the list
        void BuildRecipes()
        {
            aFire = Art("fireball"); aFireS = Art("fireball_small"); aSmokeA = Art("smoke_a"); aSmokeB = Art("smoke_b"); aDust = Art("dust"); aFlames = Art("flames"); aSplash = Art("splash"); aScorch = Art("scorch0"); aCrater = Art("crater"); aRing = Art("ring"); aFoam = Art("foam_ring"); aFlare = Art("flare"); aMuzzle = Art("muzzle"); aBolt = Art("bolt"); aCeramic = Art("shard_ceramic"); aMetal = Art("shard_metal"); aGlow = Art("glow"); aTracks = Art("tracks"); aWheels = Art("tracks_wheel"); aOil = Art("oil"); aSpark = Art("spark"); aEmber = Art("ember"); aDrop = Art("drop"); aPlus = Art("plus"); aGlint = Art("glint"); aThin = Art("thin_ring"); aPuff = Art("puff");
            var r = _recipes;

            // Guns
            r["flash_small"] = (p, a, s, z) => { Muzzle(p, a, z, 1.25f * s, 0.05f, Random.value < 0.6f ? 0.7f : 0, FireLight); if (Random.value < 0.35f) Casing(p, a, z, 0.17f); };
            r["flash_medium"] = (p, a, s, z) => { Muzzle(p, a, z, 2.2f * s, 0.075f, 1.3f, FireLight); var d = Proj.Dir(a); Puffs(p + d * 0.7f * s, 2, 0.15f, 0.5f * s, 1.3f * s, 0.7f, Pale, 0.4f, z, 0.4f, 0.4f); Sparks(p, z, Scaled(4), a, 18, 6, 13, 0.25f, 0.11f, 0.2f); Casing(p, a, z, 0.24f); };
            r["flash_large"] = (p, a, s, z) =>
            {
                Muzzle(p, a, z, 3.3f * s, 0.095f, 2, FireLight); var d = Proj.Dir(a); Flare(p, z, 1.5f * s, 0.06f); Sparks(p, z, Scaled(9), a, 20, 8, 18, 0.32f, 0.13f, 0.25f); Casing(p, a, z, 0.32f);
                for (int i = 0; i < 4; i++) { ref var q = ref Emit(Pool.Smoke, i % 2 == 0 ? aSmokeA : aSmokeB, p.x + d.x * (0.4f + i * 0.45f) * s, p.y + d.y * (0.4f + i * 0.45f) * s, z, R(0.8f, 1.3f), 0.55f * s, (1.9f - i * 0.2f) * s); q.Vx = d.x * R(1.5f, 3.2f); q.Vy = d.y * R(1.5f, 3.2f); q.Vz = 0.4f; q.Drag = 2.4f; q.Tint = Pale; q.Alpha = 0.5f; q.In = 0.1f; q.Out = 0.8f; q.Wind = 0.8f; q.F0 = R(0, 4); q.Rot = R(-25, 25); }
                if (z < 2.2f) { if (DepthAt(p) > 0.05f) FoamRing(p, 0.5f, 2 * s, 0.7f, 0.5f); else DustBurst(p - d * 0.3f, 1.5f * s, DustAt(p), 0.4f, 0.8f); }
            };
            r["flash_rocket"] = (p, a, s, z) => { Muzzle(p, a + 180, z, 1.7f * s, 0.08f, 1.1f, FireLight); var d = -Proj.Dir(a); for (int i = 0; i < 3; i++) { ref var q = ref Emit(Pool.Smoke, aSmokeB, p.x + d.x * i * 0.3f, p.y + d.y * i * 0.3f, z, R(0.7f, 1.1f), 0.45f * s, 1.5f * s); q.Vx = d.x * R(2, 4); q.Vy = d.y * R(2, 4); q.Vz = 0.4f; q.Drag = 2.6f; q.Tint = Steam; q.Alpha = 0.5f; q.Out = 0.8f; q.Wind = 0.8f; q.F0 = R(0, 4); } };
            r["flash_arc"] = (p, a, s, z) => { Glow(p, z, 1.5f * s, Arc, 0.8f, 0.09f, 2); Light(p, z, ArcLight, 5 * s, 1.2f, 0.12f); Sparks(p, z, 2, a, 60, 3, 8, 0.2f, 0.09f, 0.4f, 1.6f, Arc); };

            r["impact_small"] = (p, a, s, z) => { if (Wet(p, z)) { Splash(p, 0.45f * s); return; } Sparks(p, z, Scaled(4), a, 48, 4, 11, 0.26f, 0.10f, 0.5f); Glow(p, z, 0.9f * s, Ember, 0.6f, 0.07f, 1.8f); ref var w = ref Wisp(Pool.Smoke, p, z, 0.25f * s, 0.8f * s, 0.45f, Pale, 0.45f); w.Vz = 0.5f; };
            r["impact_large"] = (p, a, s, z) => { if (Wet(p, z)) { Splash(p, 1.1f * s); return; } Sparks(p, z + 0.3f, Scaled(16), a, 75, 5, 15, 0.4f, 0.13f, 0.6f); Glow(p, z + 0.3f, 2.4f * s, Ember, 0.7f, 0.1f, 2); Light(p, z + 0.3f, FireLight, 5 * s, 1.1f, 0.18f); Puffs(p, 2, 0.3f, 0.6f * s, 1.6f * s, 0.8f, DustAt(p), 0.45f, z); Shards(p, z + 0.3f, Scaled(4), aMetal, Iron, 2, 5, 0.3f, 2.2f); };
            r["impact_plate"] = (p, a, s, z) => { Sparks(p, z + 0.5f, Scaled(9), a, 38, 7, 17, 0.34f, 0.13f, 0.5f, 2.4f, Hex(0xFFE2A8)); Sparks(p, z + 0.5f, Scaled(5), a, 85, 2, 6, 0.5f, 0.09f, 0.3f, 1.6f, Hex(0xFFB45A)); Glow(p, z + 0.5f, 1.5f * s, BrassGlow, 0.8f, 0.08f, 2.2f); Flare(p, z + 0.5f, 0.85f * s, 0.07f); Light(p, z + 0.5f, new Color(1, 0.8f, 0.45f), 2.6f * s, 0.6f, 0.1f); ref var w = ref Wisp(Pool.Smoke, p, z + 0.4f, 0.25f * s, 0.9f * s, 0.5f, Pale, 0.4f); w.Vz = 0.6f; };
            r["impact_dirt"] = (p, a, s, z) => { if (Wet(p, z)) { Splash(p, 0.5f * s); return; } var t = DustAt(p); var d = Proj.Dir(a); for (int i = 0; i < 2; i++) { ref var w = ref Wisp(Pool.Smoke, p, z, 0.3f * s, (0.9f + i * 0.4f) * s, R(0.45f, 0.7f), t, 0.6f); w.Vx = d.x * (1 + i); w.Vy = d.y * (1 + i); w.Vz = 1.2f + i * 0.8f; w.Drag = 2; } Pebbles(p, Scaled(3), 3.4f * s, 0.11f * s, SoilAt(p), z + 0.05f, a, 70); };
            r["impact_arc"] = (p, a, s, z) => { Glow(p, z, 1.7f * s, Arc, 0.8f, 0.12f, 2); Light(p, z, ArcLight, 4.5f * s, 1.1f, 0.15f); Sparks(p, z, Scaled(5), 0, 180, 3, 9, 0.28f, 0.10f, 0.6f, 1.8f, Arc); ref var b = ref Emit(Pool.Spark, aBolt, p.x, p.y, z, 0.11f, 1.5f * s, 1.9f * s); b.Rot = R(0, 360); b.F0 = b.F1 = Random.Range(0, 3); b.Tint = Arc; b.Add = 1; b.Lit = 0; b.Gain = 2; };
            r["flak_puff"] = (p, a, s, z) => { Glow(p, z, 2.2f * s, Ember, 0.8f, 0.09f, 2); Flare(p, z, 1.3f * s, 0.05f); Light(p, z, FireLight, 4 * s, 0.9f, 0.14f); Puffs(p, 3, 0.28f * s, 0.6f * s, 1.5f * s, 1.5f, Black, 0.8f, z, 0.2f, 0.5f); Puffs(p, 2, 0.35f * s, 0.8f * s, 2 * s, 2, Soot, 0.45f, z, 0.2f, 0.5f); Sparks(p, z, Scaled(6), 0, 180, 5, 12, 0.22f, 0.10f, 0.4f); Shade(p, 0.7f * s, 0.16f, 0.9f, z); };

            // Explosions
            r["explosion_small"] = (p, a, s, z) => Explosion(p, z, 1.0f * s, 0);
            r["explosion_medium"] = (p, a, s, z) => { Explosion(p, z, 1.75f * s, 1); Shards(p, z, Scaled(4), aMetal, Iron, 2, 6, 0.3f, 2.5f); };
            r["explosion_large"] = (p, a, s, z) => { Explosion(p, z, 2.7f * s, 2); Shards(p, z, Scaled(7), aMetal, Iron, 3, 8, 0.36f, 3); };
            r["explosion_boss"] = (p, a, s, z) => { Explosion(p, z, 4.4f * s, 3); for (int i = 0; i < 7; i++) { var o = Proj.Dir(i * 51.4f + R(-15, 15)) * R(2.2f, 4.4f) * s; Boil(p + o, z + R(0, 1.2f), R(1.1f, 1.8f) * s, 1.3f, 0.10f + i * 0.09f, Random.Range(4, 8), 1.5f); } Shards(p, z + 0.5f, Scaled(26), aCeramic, Chalk, 3, 11, 0.55f, 6, 1.2f); Shards(p, z + 0.5f, Scaled(16), aMetal, Iron, 3, 10, 0.5f, 6, 1.2f); Radial(p, 14, 2 * s, 9 * s, 2.2f * s, 1.7f, DustAt(p), 0.6f); };
            r["explosion_dirt"] = (p, a, s, z) => { var t = DustAt(p); var soil = SoilAt(p); if (Wet(p, z)) { Splash(p, 1.8f * s); return; } Glow(p, z, 2.6f * s, Ember, 0.4f, 0.09f); DustBurst(p, 2 * s, t, 0.75f, 1.2f); Puffs(p, 5, 0.5f * s, 1.2f * s, 2.9f * s, 1.4f, t, 0.62f, z, 1.6f, 1.2f); Pebbles(p, Scaled(16), 7.5f * s, 0.26f * s, soil, z + 0.1f); Radial(p, 8, 0.6f * s, 4.5f * s, 1.1f * s, 1.1f, t, 0.45f); Shade(p, 1.5f * s, 0.28f, 1.2f, 1); };
            r["water_burst"] = (p, a, s, z) => { Splash(p, 2.4f * s); Splash(p + InDisc(0.8f * s), 1.5f * s, 0.8f); Puffs(p, 5, 0.9f * s, 1.5f * s, 3.4f * s, 1.5f, Steam, 0.35f, 0.6f, 1.4f, 1.2f); FoamRing(p, 1, 4.6f * s, 1.8f, 0.6f, 0.1f); Droplets(p, Scaled(18), 7.5f, 0.22f * s); AutoShake(0.15f, p); };
            r["shockwave"] = (p, a, s, z) => { float q = s < 1.5f ? s * 6 : s; Ring(p, 0.8f, q * 1.08f, 0.38f, BrassGlow, 0.75f, 0.9f, -1, 1.3f); if (DepthAt(p) > 0.1f) FoamRing(p, 0.8f, q, 0.9f, 0.7f); else Radial(p, 14, 1, q * 2.1f, 1.1f, 0.9f, DustAt(p), 0.5f); Glow(p, 0.5f, 5, BrassGlow, 0.6f, 0.16f); Light(p, 0.5f, new Color(1, 0.78f, 0.4f), q * 1.3f, 1.8f, 0.3f); };

            // Trails: called every half unit by every round in the air, so one or two sprites each
            r["trail_rocket"] = (p, a, s, z) => { if (Room(Pool.Smoke)) { ref var w = ref Wisp(Pool.Smoke, p, z, 0.28f * s, 1.05f * s, R(0.7f, 1.1f), Pale, 0.62f); w.Vz = 0.25f; } ref var e = ref Emit(Pool.Fire, aEmber, p.x, p.y, z, 0.13f, 0.5f * s, 0.2f * s); e.Gain = 2; e.Lit = 0; };
            r["trail_missile"] = (p, a, s, z) => { if (Room(Pool.Smoke)) { ref var w = ref Wisp(Pool.Smoke, p, z, 0.32f * s, 1.25f * s, R(1.2f, 1.7f), Steam, 0.72f); w.Vz = 0.15f; } ref var e = ref Emit(Pool.Fire, aEmber, p.x, p.y, z, 0.1f, 0.6f * s, 0.25f * s); e.Gain = 2.2f; e.Lit = 0; };
            r["trail_shell"] = (p, a, s, z) => { if (!Room(Pool.Smoke)) return; ref var w = ref Wisp(Pool.Smoke, p, z, 0.16f * s, 0.55f * s, 0.42f, Pale, 0.34f); w.Wind = 0.4f; };

            // Ground, water and weather
            r["dust"] = r["track_dust"] = (p, a, s, z) => Dust(p, a, s, 0.42f);
            r["dust_skid"] = (p, a, s, z) => { Dust(p, a, s * 1.35f, 0.62f); Pebbles(p, 2, 3, 0.1f, SoilAt(p), 0.05f, a, 50); };
            r["dust_land"] = (p, a, s, z) => { if (DepthAt(p) > 0.08f) { Splash(p, s); return; } var t = DustAt(p); DustBurst(p, 1.5f * s, t, 0.6f, 0.9f); Radial(p, 9, 0.6f * s, 3.6f, 1.25f * s, 1.0f, t, 0.45f); Pebbles(p, Scaled(4), 3, 0.12f, SoilAt(p)); };
            r["wash_dust"] = (p, a, s, z) => Radial(p, 3, 1.1f * s, 4.2f, 0.9f * s, 0.8f, DustAt(p), 0.34f);
            r["wash_water"] = (p, a, s, z) => { FoamRing(p, 0.7f * s, 2.6f * s, 0.75f, 0.4f); Droplets(p, 3, 2.6f, 0.11f); };
            r["splash"] = (p, a, s, z) => Splash(p, s); r["splash_big"] = (p, a, s, z) => { Splash(p, 1.35f * Mathf.Max(0.7f, s)); Puffs(p, 3, 0.5f * s, s, 2.1f * s, 1.1f, Steam, 0.32f, 0.5f, 1, 0.8f); };
            r["splash_small"] = (p, a, s, z) => { Droplets(p, Scaled(5), 3.4f * s, 0.2f * s, a, 70); var d = Proj.Dir(a); FoamRing(p, 0.15f * s, 0.75f * s, 0.9f, 0.55f); ref var w = ref Wisp(Pool.Low, p, 0, 0.6f * s, 1.7f * s, 0.8f, FoamWhite, 0.65f); w.Vx = d.x; w.Vy = d.y; w.Wind = 0; };
            r["spray"] = (p, a, s, z) => { var d = Proj.Dir(a); for (int i = 0; i < 2; i++) { var o = InDisc(0.4f); ref var w = ref Wisp(Pool.Smoke, p + o, 0.1f, 0.6f * s, 2.0f * s, R(0.5f, 0.9f), Steam, 0.55f); w.Vx = d.x * 2.4f + o.x * 2; w.Vy = d.y * 2.4f + o.y * 2; w.Vz = 0.9f; w.Drag = 1.5f; } Droplets(p, Scaled(4), 3.6f * s, 0.18f, a, 60); };
            r["bubbles"] = (p, a, s, z) => { for (int i = 0; i < 3; i++) { var o = InDisc(0.35f * s); ref var q = ref Emit(Pool.Low, aThin, p.x + o.x, p.y + o.y, 0, R(0.3f, 0.6f), 0.06f, R(0.16f, 0.34f) * s); q.Tint = FoamWhite; q.Alpha = 0.85f; q.Age = -R(0, 0.25f); q.Out = 0.3f; } ref var w = ref Wisp(Pool.Low, p, 0, 0.5f * s, 1.3f * s, 0.9f, FoamWhite, 0.4f); w.Wind = 0; };
            r["wake"] = (p, a, s, z) => Wake(p, a, s); r["updraft"] = (p, a, s, z) =>
            {
                bool wet = DepthAt(p) > 0.1f; var t = wet ? Steam : DustAt(p); for (int i = 0; i < 12; i++) { float an = i * 30 + R(-10, 10); var d = Proj.Dir(an); var tan = new Vector2(-d.y, d.x); ref var q = ref Emit(i % 2 == 0 ? Pool.Low : Pool.Smoke, i % 2 == 0 ? aSmokeA : aPuff, p.x + d.x * 1.9f * s, p.y + d.y * 1.9f * s, 0.1f, R(0.8f, 1.2f), 1.2f * s, 2.9f * s); q.Vx = tan.x * 5 - d.x * 1.5f; q.Vy = tan.y * 5 - d.y * 1.5f; q.Vz = R(1.4f, 3.4f); q.Drag = 1.1f; q.Tint = t; q.Alpha = 0.55f; q.In = 0.1f; q.Out = 0.8f; q.Rot = an; q.Spin = 90; }
                for (int i = 0; i < 12; i++) { var o = InDisc(1.6f * s); ref var q = ref Emit(Pool.Spark, aSpark, p.x + o.x, p.y + o.y, R(0, 0.5f), R(0.35f, 0.6f), 0.10f, 0.05f); q.Vz = R(7, 13); q.Stretch = 0.08f; q.Tint = Steam; q.Add = 0.8f; q.Gain = 0.6f; q.Lit = 0.3f; q.Alpha = 0.55f; q.Age = -R(0, 0.3f); } Ring(p, 0.6f, 3.2f * s, 0.45f, Steam, 0.16f, 0.3f);
            };

            // Fire, smoke, scrap
            r["fire_loop"] = (p, a, s, z) => Loop("fire_loop", p, s, 8, null, z);
            r["fire_patch"] = (p, a, s, z) => { if (DepthAt(p) > 0.15f) return; Flame(p, z, R(1.0f, 1.7f) * s, R(0.5f, 0.8f)); if (Random.value < 0.22f) DarkSmoke(p, z + 0.9f, 0.8f * s, 1.6f, 0.36f); if (Random.value < 0.3f) Embers(p, z + 0.3f, 1, 0.4f, 1.1f); if (Random.value < 0.16f) Light(p, z + 0.5f, FireLight, 5.5f * s, R(0.5f, 0.85f), 0.45f); };
            r["damage_fire"] = r["wreck_fire"] = (p, a, s, z) => { Flame(p, z - 0.2f, 1.25f * s, R(0.45f, 0.7f)); Embers(p, z, 1, 0.3f * s, 0.9f); DarkSmoke(p, z + 0.5f, 0.6f * s, 1.3f, 0.4f); if (Random.value < 0.35f) Light(p, z + 0.3f, FireLight, 4.5f * s, 0.7f, 0.4f); };
            r["damage_smoke"] = (p, a, s, z) => DarkSmoke(p, z, 0.55f * s, 1.2f, 0.45f, 1.1f);
            r["wreck_smoke"] = r["smoke_column"] = (p, a, s, z) => DarkSmoke(p, z, 0.72f * s, 3.4f, 0.5f, 1.7f, true);
            r["smoke_pop"] = (p, a, s, z) => { Glow(p, 0.4f, 2.6f * s, White, 0.35f, 0.12f, 0.8f); Radial(p, 12, 0.5f * s, 7 * s, 1.9f * s, 1.2f, Pale, 0.6f); Puffs(p, 4, 0.8f * s, 1.2f * s, 3 * s, 1.2f, Steam, 0.5f, 0.3f, 0.8f, 1.6f); };
            r["smoke_screen"] = (p, a, s, z) => { r["smoke_pop"](p, a, s, z); Loop("smoke_screen", p, s, 7, null, 0); };
            r["steam"] = (p, a, s, z) => Puffs(p, 2, 0.15f * s, 0.4f * s, 1.5f * s, 1.1f, Steam, 0.42f, z, 1.8f, 0.4f);
            r["sparks"] = (p, a, s, z) => { Sparks(p, z, Scaled(11 * Mathf.Min(1.5f, s)), 0, 180, 3, 10, 0.5f, 0.12f, 0.8f, 2.2f); Glow(p, z, 1.5f * s, Ember, 0.6f, 0.1f, 1.8f); if (Random.value < 0.5f) Light(p, z, FireLight, 4 * s, 0.8f, 0.14f); };
            r["debris"] = r["debris_metal"] = (p, a, s, z) => { Shards(p, z + 0.3f, Scaled(5 + 6 * s), aMetal, Iron, 2, 6 + s, 0.28f + 0.1f * s, 5, 0.3f * s); Shards(p, z + 0.3f, Scaled(2 + 2 * s), aMetal, Hex(0x8C5A3C), 2, 5 + s, 0.3f + 0.08f * s, 5, 0.3f * s); Sparks(p, z + 0.3f, Scaled(4), 0, 180, 4, 9, 0.4f, 0.1f, 0.7f); };
            r["debris_ceramic"] = (p, a, s, z) => { Shards(p, z + 0.4f, Scaled(8 + 8 * s), aCeramic, Chalk, 2, 7.5f + s, 0.24f + 0.08f * s, 6, 0.35f * s); Shards(p, z + 0.4f, Scaled(2 + s), aCeramic, Hex(0x43549C), 2, 6, 0.2f + 0.06f * s, 5, 0.3f * s); Puffs(p, 2, 0.3f * s, 0.6f * s, 1.6f * s, 0.7f, Steam, 0.4f, z + 0.3f, 0.5f, 1.2f); Glints(p, z + 0.4f, Scaled(5), 5, White, 0.4f, 0.4f); };

            r["debris_wood"] = (p, a, s, z) => { Shards(p, z, Scaled(6 + 6 * s), aMetal, Hex(0x9A7B57), 2, 5.5f + s, 0.34f + 0.09f * s, 6, 0.5f * s); Shards(p, z, Scaled(3 + 2 * s), aMetal, Hex(0xC9BFAE), 2, 5, 0.28f + 0.08f * s, 6, 0.5f * s); };
            r["debris_stone"] = (p, a, s, z) => { Shards(p, z, Scaled(6 + 6 * s), aCeramic, Hex(0xB7A58C), 1.5f, 5 + s, 0.34f + 0.12f * s, 6, 0.5f * s); };
            r["collapse"] = (p, a, s, z) => { var t = DustAt(p); Puffs(p, 4, 0.8f * s, 1.5f * s, 3.4f * s, 1.5f, t, 0.5f, z, 0.9f, 1.2f); Radial(p, 8, 0.8f * s, 4 * s, 1.5f * s, 1.2f, t, 0.5f); Pebbles(p, Scaled(5), 4, 0.16f, SoilAt(p), z); };

            // Squad abilities and rewards
            r["weld_pulse"] = (p, a, s, z) => { float q = s <= 1.5f ? 8 * s : s; Ring(p, 0.5f, q, 0.55f, Mend, 0.55f, 0.95f, -1, 1); Ring(p, 0.3f, q * 0.72f, 0.6f, Mend, 0.4f, 0.95f, aThin); Glow(p, 0.4f, Mathf.Min(6, q * 0.9f), Mend, 0.4f, 0.25f, 1.2f); Light(p, 0.5f, MendLight, q * 1.1f, 0.8f, 0.4f); };
            r["weld_spark"] = (p, a, s, z) => { Sparks(p, z, Scaled(6), 90, 120, 1.5f, 5, 0.4f, 0.08f, 0.6f, 2.2f, Hex(0xC9FFF2)); Glow(p, z, 0.9f * s, Mend, 0.7f, 0.1f, 2.2f); Pluses(p, z + 0.2f, 1, 0.3f, Mend, 0.42f * s); };
            r["heal_tick"] = (p, a, s, z) => Pluses(p, z + 0.6f, 2, 0.5f * s, Mend, 0.45f * s); r["repair"] = (p, a, s, z) => { Pluses(p, z + 0.5f, 5, 0.9f * s, Mend, 0.55f * s); Ring(p, 0.4f, 1.9f * s, 0.5f, Mend, 0.7f, 0.95f, aThin); Glow(p, z + 0.5f, 3 * s, Mend, 0.5f, 0.3f); Sparks(p, z + 0.5f, Scaled(8), 0, 180, 2, 6, 0.45f, 0.09f, 0.7f, 2, Hex(0xC9FFF2)); Light(p, 0.5f, MendLight, 5 * s, 0.9f, 0.35f); };
            r["pickup"] = r["pickup_salvage"] = (p, a, s, z) => { Glints(p, z, 5, 3.2f, BrassGlow, 0.5f, 0.42f * s); ref var q = ref Emit(Pool.Spark, aThin, p.x, p.y, z, 0.24f, 0.3f * s, 1.3f * s); q.Tint = BrassGlow; q.Add = 1; q.Lit = 0; q.Alpha = 0.8f; q.Out = 1; Glow(p, z, 1.2f * s, BrassGlow, 0.5f, 0.16f); };
            r["chaff"] = (p, a, s, z) => { Glints(p, z + 0.6f, Scaled(26), 7 * s, Hex(0xDDF4FF), 1.3f, 0.36f); for (int i = 0; i < 4; i++) { var d = Proj.Dir(a + 180 + R(-60, 60)); ref var q = ref Emit(Pool.Fire, aEmber, p.x, p.y, z + 0.5f, R(0.7f, 1.1f), 0.42f, 0.2f); q.Vx = d.x * R(3, 6); q.Vy = d.y * R(3, 6); q.Vz = R(1.5f, 4); q.Grav = 6; q.Gain = 2.4f; q.Lit = 0; q.Drag = 0.8f; } Puffs(p, 3, 0.5f, 0.6f * s, 1.7f * s, 0.8f, Steam, 0.4f, z + 0.4f, 0.4f, 1.4f); Light(p, z, new Color(1, 0.85f, 0.7f), 5, 0.9f, 0.3f); };
            r["brace"] = r["brace_on"] = (p, a, s, z) => { Ring(p, 2.5f * s, 1.25f * s, 0.26f, BrassGlow, 0.55f, 0.95f, aThin, 1.2f); Ring(p, 1 * s, 2.5f * s, 0.4f, BrassGlow, 0.6f, 0.8f); Radial(p, 9, 1.1f * s, 2.6f, 1.15f * s, 0.9f, DustAt(p), 0.5f); Sparks(p, 0.5f, Scaled(8), a, 70, 3, 8, 0.35f, 0.11f, 0.4f, 2, Hex(0xFFE2A8)); Light(p, 0.5f, new Color(1, 0.78f, 0.4f), 5, 0.9f, 0.25f); };
            r["dash"] = r["dash_burst"] = (p, a, s, z) => { var d = -Proj.Dir(a); var b = p + d * 0.9f * s; Muzzle(b, a + 180, 0.5f, 1.9f * s, 0.13f, 1.1f, FireLight); for (int i = 0; i < 6; i++) Dust(b + InDisc(0.5f), a + 180 + R(-28, 28), 1.1f * s, 0.6f); Sparks(b, 0.4f, Scaled(8), a + 180, 26, 5, 12, 0.35f, 0.1f, 0.3f); if (DepthAt(p) > 0.05f) Splash(b, s); };
            r["deck_gun_mark"] = (p, a, s, z) => { for (int i = 0; i < 3; i++) { ref var q = ref Emit(Pool.Low, aThin, p.x, p.y, 0, 0.55f, 7.4f * s, 1.6f * s); q.Age = -i * 0.4f; q.Tint = Alarm; q.Add = 0.8f; q.Lit = 0; q.Gain = 1.2f; q.Alpha = 0.9f; q.In = 0.25f; q.Out = 0.25f; } ref var g = ref Emit(Pool.Low, aGlow, p.x, p.y, 0, 1.6f, 5 * s, 6.5f * s); g.Tint = Alarm; g.Add = 1; g.Lit = 0; g.Alpha = 0.35f; g.In = 0.2f; g.Out = 0.3f; };
            r["bolt"] = (p, a, s, z) => { ref var b = ref Emit(Pool.Spark, aBolt, p.x, p.y, z, 0.12f, s, s); b.Rot = a; b.F0 = b.F1 = Random.Range(0, 3); b.Tint = Arc; b.Add = 1; b.Lit = 0; b.Gain = 2; };
        }
        static bool Wet(Vector2 p, float z) => z < 0.5f && DepthAt(p) > 0.08f;

        void Wake(Vector2 at, float ang, float s)
        {
            if (!Room(Pool.Low)) return; var d = Proj.Dir(ang); var n = new Vector2(-d.y, d.x); ref var c = ref Emit(Pool.Low, aFoam, at.x, at.y, 0, R(1.5f, 2.0f), s * 1.5f, s * 3.3f); c.Tint = FoamWhite; c.Alpha = 0.42f; c.Out = 0.9f; c.Rot = R(0, 360); c.In = 0.1f;
            for (int k = -1; k <= 1; k += 2) { ref var p = ref Emit(Pool.Low, aPuff, at.x + n.x * k * s * 0.7f, at.y + n.y * k * s * 0.7f, 0, 1.3f, s * 0.45f, s * 0.8f); p.Aspect = 2.2f; p.Rot = ang - k * 20; p.Vx = n.x * k * 1.2f; p.Vy = n.y * k * 1.2f; p.Drag = 0.6f; p.Tint = FoamWhite; p.Alpha = 0.55f; p.Out = 0.9f; }
        }

        /// <summary>One bird on the wing, with its shadow on the ground far below.</summary>
        internal void Gull(Vector2 at, float heading, float speed, float life)
        {
            var d = Proj.Dir(heading); float beat = R(0, 8), size = R(0.85f, 1.05f); short art = Art("gull"); const float High = 7;
            ref var g = ref Emit(Pool.Spark, art, at.x, at.y, High, life, size, size); g.Vx = d.x * speed; g.Vy = d.y * speed; g.Rot = heading; g.F0 = beat; g.Out = 0.02f; g.Tint = Hex(0xB4B0A6);
            ref var s = ref Emit(Pool.Low, art, at.x + High * 0.65f, at.y - High * 0.62f, 0, life, size, size); s.Vx = g.Vx; s.Vy = g.Vy; s.Rot = heading; s.F0 = beat; s.Out = 0.02f; s.Tint = new Color32(8, 12, 18, 255); s.Alpha = 0.26f; s.Lit = 0;
        }

        /// <summary>One beat of a looping effect; returns the time until the next.</summary>
        float Pulse(string id, Vector2 p, float z, float s)
        {
            if (!InView(p, 5)) return 0.3f;
            switch (id)
            {
                case "fire_loop": var o = InDisc(0.35f * s); Flame(p + o, z, R(1.1f, 1.8f) * s, R(0.5f, 0.85f)); if (Random.value < 0.3f) DarkSmoke(p, z + 1.0f * s, 0.8f * s, 2.0f, 0.42f, 1.5f); if (Random.value < 0.25f) Embers(p, z + 0.3f, 1, 0.4f * s, 1.3f); if (Random.value < 0.18f) Light(p, z + 0.6f, FireLight, 6 * s, R(0.6f, 0.95f), 0.6f); return 0.12f;
                case "smoke_screen": { var q = InDisc(3.2f * s); ref var w = ref Emit(Pool.Smoke, Random.value < 0.5f ? aSmokeA : aSmokeB, p.x + q.x, p.y + q.y, R(0.1f, 0.6f), R(2.2f, 3.2f), 2.2f * s, 4.4f * s); w.Tint = Pale; w.Alpha = 0.6f; w.In = 0.25f; w.Out = 0.6f; w.Vz = 0.25f; w.Wind = 0.35f; w.Rot = R(-30, 30); w.F1 = 10; return 0.11f; }
                case "smoke_column": DarkSmoke(p + InDisc(0.2f * s), z, 0.95f * s, 3.2f, 0.5f, 1.7f); return 0.2f;
                case "steam": Puffs(p, 1, 0.12f * s, 0.4f * s, 1.7f * s, 1.3f, Steam, 0.42f, z, 2, 0.3f); return 0.1f;
                case "sparks": if (Random.value < 0.5f) Play("sparks", p, 0, s * 0.8f, z); return R(0.15f, 0.8f);
                case "smolder": Wisp(Pool.Smoke, p, z, 0.3f * s, 1.5f * s, 2, Ash, 0.3f).Vz = 0.9f; return 0.25f;
                default: Play(id, p, 0, s, z); return 0.25f;
            }
        }

        public void Decal(string id, Vector2 pos, float ang, float s, float life)
        {
            if (!InView(pos, 12)) return;
            switch (id)
            {
                case "wake": Wake(pos, ang, s); return;
                case "tracks": case "tyres": { bool t = id == "tracks"; var sf = SurfaceAt(pos); float u = Random.value < 0.5f ? 0 : 0.5f; AddMark(t ? aTracks : aWheels, pos, ang, 0.94f, s * 1.75f, sf == Surface.Salt ? Hex(0x8C8069) : Hex(0x3A2F24), sf == Surface.Salt ? 0.55f : t ? 0.40f : 0.55f, life, u, u + 0.5f); return; }
                case "oil": AddMark(aOil, pos, ang, s * 2.3f, s * 2.3f, Hex(0x8A8A92), 0.85f, life); return;
                case "crater": case "scorch":
                {
                    if (DepthAt(pos) > 0.1f) return; short art = id == "crater" ? aCrater : (short)(aScorch + Random.Range(0, 3)); float size = s * (id == "crater" ? 2.5f : 2.7f);
                    // An explosion has just burned this spot by itself: let the caller's own mark replace it.
                    if (_autoMark >= 0 && Time.time - _autoMarkTime < 0.1f && (_autoMarkPos - pos).sqrMagnitude < 2) { if (id == "scorch") { WriteMark(_autoMark, art, pos, ang, size, size, Hex(0x2A2622), 0.85f, life, 0, 1); _autoMark = -1; return; } }
                    AddMark(art, pos, ang, size, size, id == "crater" ? Color32.Lerp(DustAt(pos), SoilAt(pos), 0.35f) : Hex(0x2A2622), id == "crater" ? 0.95f : 0.85f, life); return;
                }
                default: AddMark(aScorch, pos, ang, s * 2, s * 2, Hex(0x2A2622), 0.6f, life); return;
            }
        }

        /// <summary>Authority machines are porcelain over steel: they break white.</summary>
        void OnUnitDestroyed(Unit u, DamageInfo d)
        {
            if (u == null || d.Kind == DamageKind.Water) return; float s = Mathf.Clamp(u.Def.Radius, 0.5f, 3.2f); bool real = DebrisField.I != null && DebrisField.I.Machine(u, d);
            if (u.Team == Team.Authority) Play("debris_ceramic", u.Pos, 0, real ? s * 0.45f : s, u.Height);
        }
        void OnUnitDamaged(Unit u, DamageInfo d) { if (u != null && u.Alive) DebrisField.I?.Chip(u, d); }

        /// <summary>A solid piece hits the ground: a puff of whatever lies there, chalk from enamel.</summary>
        internal void Knock(Vector2 at, float r, DebrisKind kind)
        {
            if (!Room(Pool.Low)) return; var t = kind == DebrisKind.Enamel ? Color32.Lerp(Pale, DustAt(at), 0.5f) : DustAt(at); ref var w = ref Wisp(Pool.Low, at, 0.02f, 0.35f + r * 0.7f, 0.9f + r * 1.8f, R(0.4f, 0.7f), t, 0.42f); w.Vz = 0.2f; if (kind == DebrisKind.Steel && Random.value < 0.35f) Sparks(at, 0.05f, 2, 0, 180, 2, 5, 0.2f, 0.07f, 0.4f);
        }
        internal void Plop(Vector2 at, float s) { if (s > 0.28f) FoamRing(at, s * 0.2f, s * R(0.9f, 1.3f), 0.7f + s * 0.2f, 0.34f); if (s > 0.4f) Droplets(at, 3, 1.5f + s * 1.5f, 0.10f); }
    }
}
