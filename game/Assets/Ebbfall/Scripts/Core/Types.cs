using UnityEngine;

namespace Ebbfall
{
    public enum Team { Halyard, Authority, Neutral }
    public enum MoveKind { Wheeled, Tracked, Hover, Air, Static }
    public enum Difficulty { Calm, Choppy, Squall }
    public enum SquadOrder { Follow, Hold, FreeFire }
    public enum GameState { Boot, Title, Campaign, Briefing, Garage, Loading, Playing, Debrief, Epilogue, Credits }
    public enum ToastKind { Info, Good, Bad, Salvage, Checkpoint }
    public enum DamageKind { Bullet, Shell, Explosive, Arc, Ram, Water, Script }
    public enum UpgradeTrack { Armour, Engine, Primary, Special }

    /// <summary>Ground surface painted on the map. Order is the splat-map order used by the terrain shader.</summary>
    public enum Surface : byte { Silt = 0, Salt = 1, Cracked = 2, Road = 3, Rock = 4, Deck = 5 }

    public struct DamageInfo
    {
        public float Amount;
        public DamageKind Kind;
        public Unit Source;
        public Vector2 Point;
        /// <summary>Direction the damage travels in (normalised). Used for frontal armour and knockback.</summary>
        public Vector2 Direction;
    }

    /// <summary>One frame of intent for a unit. The player, the AI and the autopilot all drive units by writing this.</summary>
    public struct UnitControl
    {
        /// <summary>Desired travel direction in world space, magnitude 0..1.</summary>
        public Vector2 Move;
        /// <summary>World point to aim the turret at. Ignored unless HasAim.</summary>
        public Vector2 AimPoint;
        public bool HasAim;
        public bool Primary, Secondary, Ability;
        /// <summary>The piece of scenery being aimed at. Rounds stop at it however low it is and however close the gun.</summary>
        public Prop Mark;
    }

    /// <summary>Shared projection constants. The ground plane maps 1:1 to world XY; height is drawn as extra Y.</summary>
    public static class Proj
    {
        /// <summary>Camera elevation used for every Blender render, in degrees.</summary>
        public const float CameraElevation = 55f;
        /// <summary>Screen Y offset per unit of height = cot(55 deg).</summary>
        public const float HeightToY = 0.7002f;
        /// <summary>Sprite pixels per world unit for units and props.</summary>
        public const float PixelsPerUnit = 64f;
        /// <summary>Heading frames per unit sheet. Frame i faces i * 360/32 degrees counter-clockwise from east.</summary>
        public const int HeadingFrames = 32;

        public static Vector3 Lift(Vector2 ground, float height) => new Vector3(ground.x, ground.y + height * HeightToY, 0f);
        public static Vector2 Dir(float headingDeg)
        {
            float r = headingDeg * Mathf.Deg2Rad;
            return new Vector2(Mathf.Cos(r), Mathf.Sin(r));
        }
        public static float Heading(Vector2 dir) => Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg;
    }

    /// <summary>Sorting layers, created by ProjectSetup. Back to front.</summary>
    public static class Layers
    {
        public const string Ground = "Ground";
        public const string Decal = "Decal";
        public const string Shadow = "Shadow";
        /// <summary>Units, props, wrecks. Sorted by Y: use SortY on the renderer.</summary>
        public const string World = "World";
        public const string Air = "Air";
        public const string Fx = "Fx";
        public const string Overlay = "Overlay";

        /// <summary>sortingOrder for things on the World layer: lower on screen draws in front.</summary>
        public static int SortY(float groundY, int bias = 0) => Mathf.Clamp(-Mathf.RoundToInt(groundY * 20f) * 4 + bias, -32000, 32000);
    }

    public static class Palette
    {
        public static readonly Color Ink = Hex(0x14202B), Deep = Hex(0x0D1620), Salt = Hex(0xF1E9DA), Bone = Hex(0xD9CDB6),
            Rust = Hex(0xD9532C), Brass = Hex(0xE0A33A), Tide = Hex(0x1E8C8A), Foam = Hex(0x8FD3C8), Cobalt = Hex(0x3E5BD9), Ceramic = Hex(0xE8EDF2);
        public static Color Hex(int rgb) => new Color(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f, 1f);
        public static Color TeamColor(Team t) => t == Team.Halyard ? Rust : t == Team.Authority ? Cobalt : Brass;
    }
}
