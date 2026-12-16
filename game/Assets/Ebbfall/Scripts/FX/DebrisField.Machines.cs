using UnityEngine;

namespace Ebbfall
{
    /// <summary>What comes off which machine or building.</summary>
    public partial class DebrisField
    {
        /// <summary>Where a sprite sits in its sheet, and the rectangle it covers round its pivot in world units.</summary>
        static void Cut(Sprite s, out Rect uv, out Rect local)
        {
            var r = s.rect; float w = s.texture.width, h = s.texture.height, u = s.pixelsPerUnit; uv = new Rect(r.x / w, r.y / h, r.width / w, r.height / h); local = new Rect(-s.pivot.x / u, -s.pivot.y / u, r.width / u, r.height / u);
        }
        static DebrisKind Skin(Unit u) => u.Team == Team.Authority ? DebrisKind.Enamel : DebrisKind.Steel;

        /// <summary>A machine goes to pieces: hull plates, turret, whatever rolls.</summary>
        public bool Machine(Unit u, DamageInfo d)
        {
            var hull = u.HullSprite; if (hull == null || FxSystem.OutOfSight(u.Pos, 8)) return false; float r = u.Def.Radius; Cut(hull, out var uv, out var local); Vector2 push = d.Direction * Mathf.Clamp(d.Amount * 0.03f, 0.4f, 3) + u.Velocity * 0.45f;
            var way = Proj.Dir(u.Heading); float angle = Mathf.Atan2(way.y, way.x); int n = Mathf.Clamp(Mathf.RoundToInt(5 + r * 7), 6, u.Def.IsBoss ? 44 : 18); var oval = new Rect(-r * 0.95f, -r * 0.62f + 0.2f, r * 1.9f, r * 1.5f); bool made = Shatter(hull.texture, uv, local, oval, u.Pos, u.Height, n, Skin(u), push, 0.9f + r * 0.22f, false, 0.72f, angle) > 0;
            var gun = u.TurretSprite; if (gun != null) { Cut(gun, out uv, out local); float q = r * 0.55f; Shatter(gun.texture, uv, local, new Rect(-q, -q * 0.8f, q * 2, q * 1.6f), u.Pos + new Vector2(0, 0.2f), u.Height + 0.8f, Mathf.Clamp(Mathf.RoundToInt(2 + r * 2), 3, 8), Skin(u), push, 1.1f + r * 0.2f, false, 0.6f); }
            Loose(u, push); return made;
        }
        /// <summary>A hard hit knocks a plate or two off the side it landed on.</summary>
        public void Chip(Unit u, DamageInfo d)
        {
            var hull = u.HullSprite; if (hull == null || d.Amount <= 0 || d.Kind == DamageKind.Water || d.Kind == DamageKind.Arc || FxSystem.OutOfSight(u.Pos, 2)) return; float share = d.Amount / Mathf.Max(1, u.MaxHp); if (Random.value > (u.Def.IsBoss ? share * 22 : share * 2.4f)) return;
            float r = u.Def.Radius, q = Mathf.Clamp(r * Random.Range(0.22f, 0.36f), 0.2f, u.Def.IsBoss ? 0.9f : 0.5f); Cut(hull, out var uv, out var local); Vector2 side = d.Direction.sqrMagnitude > 0.01f ? -d.Direction : Random.insideUnitCircle.normalized, c = new Vector2(side.x * r * 0.55f, side.y * r * 0.42f + 0.25f) + Random.insideUnitCircle * r * 0.15f;
            Shatter(hull.texture, uv, local, new Rect(c.x - q, c.y - q * 0.8f, q * 2, q * 1.6f), u.Pos, u.Height + 0.3f, u.Def.IsBoss ? 5 : 3, Skin(u), side * 2.2f, 0.75f, false, 0.82f);
        }
        /// <summary>What was not bolted on: road wheels, and the drums off anything that carries cargo.</summary>
        void Loose(Unit u, Vector2 push)
        {
            float r = u.Def.Radius; if (u.Def.Move == MoveKind.Wheeled) { int n = r < 0.8f ? 1 : Random.Range(2, 4); for (int i = 0; i < n; i++) { var d = Proj.Dir(u.Heading + (i % 2 == 0 ? 90 : -90) + Random.Range(-50f, 50f)); RollAway(1, u.Pos + d * r * 0.5f, u.Height + 0.3f, d * Random.Range(3f, 6.5f) + push * 0.6f, Random.Range(0.6f, 0.95f)); } }
            if (u.Def.Id == "hauler" || u.Def.Id == "tanker" || u.Def.Id == "collector") for (int i = 0; i < 2; i++) { var d = Random.insideUnitCircle.normalized; RollAway(2, u.Pos + d * r * 0.5f, 0.8f, d * Random.Range(2f, 5f) + push * 0.5f, Random.Range(0.6f, 0.9f)); }
        }

        /// <summary>Walls come down from the height they stood at.</summary>
        public bool Building(Texture pic, Rect local, Rect foot, float tall, Vector2 at, DebrisKind kind, Vector2 push)
        {
            float top = Mathf.Min(local.yMax - 0.15f, foot.yMax + tall * Proj.HeightToY * 0.92f); var cut = Rect.MinMaxRect(Mathf.Max(local.xMin + 0.05f, foot.xMin), Mathf.Max(local.yMin + 0.05f, foot.yMin), Mathf.Min(local.xMax - 0.05f, foot.xMax), top); if (cut.width < 0.2f || cut.height < 0.2f) return false;
            int n = Mathf.Clamp(Mathf.RoundToInt(3 + cut.width * cut.height * 2.2f), 4, 30); return Shatter(pic, new Rect(0, 0, 1, 1), local, cut, at, 0, n, kind, push * 1.6f, 0.8f, true, 0.86f) > 0;
        }
    }
}
