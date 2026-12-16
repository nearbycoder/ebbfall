using System;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public enum ProjectileKind { Bullet, Shell, Rocket, Missile, Mortar, Bomb, Flak, Arc, Mine, Smoke }

    /// <summary>Static data for one weapon. Plain C# so balance changes are reviewable diffs.</summary>
    public class WeaponDef
    {
        public string Id, Name;
        public ProjectileKind Projectile;
        public DamageKind Damage = DamageKind.Bullet;
        public float DamageAmount = 5;
        public float Range = 12, MinRange = 0;
        public float Speed = 30;              // units/s; mortar uses it as horizontal speed
        public float Cooldown = 0.2f;         // seconds between shots / salvos
        public int Burst = 1; public float BurstInterval = 0.06f;
        public float SpreadDeg = 1.5f;
        public float SplashRadius = 0, SplashFalloff = 0.5f;
        public float TurnRate = 0;            // homing missiles, deg/s
        public bool HitsAir = true, HitsGround = true;
        public float Recoil = 0.1f, Shake = 0.05f;
        public string FireSfx, FlashFx, ImpactFx, TrailFx;
        public int ChainTargets = 0;          // arc welder
        public int MaxAlive = 0;              // mines
    }

    public class UnitDef
    {
        public string Id, Name, Blurb;
        public Team Team;
        public MoveKind Move;
        public float MaxHp = 100;
        /// <summary>Multiplier on damage taken from the front 100-degree arc.</summary>
        public float FrontArmour = 1f;
        public float Speed = 6, Accel = 10, TurnRate = 160, TurretTurnRate = 220;
        public float Radius = 1.0f;           // collision circle
        public float SightRange = 18;
        public float AirHeight = 0;           // draw height for air units
        public bool HasTurret = true;         // false: weapons fire along hull heading
        public string Primary, Secondary;     // WeaponDef ids
        public string Ability; public float AbilityCooldown = 8;
        public int SalvageDrop = 0;
        public int Threat = 1;                // AI target value and skirmish wave cost
        public string EngineSfx = "engine_light";
        public string Brain = "default";      // which AI archetype drives it
        public bool IsBoss;
    }

    /// <summary>Weather, light and sound for a mission. Lerp between two with Ambience.Lerp.</summary>
    [Serializable]
    public class Ambience
    {
        public Color GlobalLight = Color.white; public float LightIntensity = 1f;
        public Color Tint = Color.white;             // colour grade filter
        public float Saturation = 0, Contrast = 8, Bloom = 0.35f, Vignette = 0.22f;
        public Color WaterShallow = new Color32(0x8E, 0x8B, 0x6E, 255), WaterDeep = new Color32(0x3C, 0x57, 0x50, 255);   // cold, silty estuary water: never a lagoon
        public Vector2 Wind = new Vector2(1.5f, -0.4f);
        public float Dust = 0.25f, Rain = 0, Fog = 0, Lightning = 0;   // 0..1
        public float HeadlightIntensity = 0;         // >0 turns unit headlights on
        public string MusicId = "flats"; public string AmbientLoop = "amb_wind";
        public Ambience Clone() => (Ambience)MemberwiseClone();
        public static Ambience Lerp(Ambience a, Ambience b, float t)
        {
            var r = (t < 0.5f ? a : b).Clone();
            r.GlobalLight = Color.Lerp(a.GlobalLight, b.GlobalLight, t); r.LightIntensity = Mathf.Lerp(a.LightIntensity, b.LightIntensity, t);
            r.Tint = Color.Lerp(a.Tint, b.Tint, t); r.Saturation = Mathf.Lerp(a.Saturation, b.Saturation, t); r.Contrast = Mathf.Lerp(a.Contrast, b.Contrast, t);
            r.Bloom = Mathf.Lerp(a.Bloom, b.Bloom, t); r.Vignette = Mathf.Lerp(a.Vignette, b.Vignette, t);
            r.WaterShallow = Color.Lerp(a.WaterShallow, b.WaterShallow, t); r.WaterDeep = Color.Lerp(a.WaterDeep, b.WaterDeep, t);
            r.Wind = Vector2.Lerp(a.Wind, b.Wind, t); r.Dust = Mathf.Lerp(a.Dust, b.Dust, t); r.Rain = Mathf.Lerp(a.Rain, b.Rain, t);
            r.Fog = Mathf.Lerp(a.Fog, b.Fog, t); r.Lightning = Mathf.Lerp(a.Lightning, b.Lightning, t);
            r.HeadlightIntensity = Mathf.Lerp(a.HeadlightIntensity, b.HeadlightIntensity, t);
            return r;
        }
    }

    public class DialogueLine
    {
        public string Speaker;       // character id from CharacterCatalog
        public string Text;
        public float Duration;       // seconds; 0 = computed from length
        public DialogueLine() { }
        public DialogueLine(string speaker, string text, float duration = 0) { Speaker = speaker; Text = text; Duration = duration; }
        public float Seconds => Duration > 0 ? Duration : Mathf.Clamp(1.4f + Text.Length * 0.052f, 2.2f, 7.5f);
    }

    public class StoryPanel
    {
        public string Image;         // Resources/Art/Story/<Image>
        public string Caption;
        public StoryPanel(string image, string caption) { Image = image; Caption = caption; }
    }

    public class CharacterDef { public string Id, Name, Role; public Color Color; public float VoicePitch = 1; }

    /// <summary>Everything the menus need to know about a mission, plus a factory for its script.</summary>
    public class MissionDef
    {
        public string Id; public int Number; public int Act;
        public string Title, Subtitle, Location, Time;
        public Vector2 ChartPos;                      // 0..1 on the campaign chart, origin bottom-left
        public List<StoryPanel> Intro = new List<StoryPanel>();
        public List<DialogueLine> Briefing = new List<DialogueLine>();
        public string[] Goals = Array.Empty<string>();
        public string Optional;                       // optional objective text
        public List<DialogueLine> Debrief = new List<DialogueLine>();
        public List<StoryPanel> Outro = new List<StoryPanel>();
        public string[] Squad = { "kestrel", "bulwark" };   // default squad
        public int SquadSize = 2; public string[] Required = Array.Empty<string>();
        public string[] Unlocks = Array.Empty<string>();     // rigs unlocked on completion
        public int DeckGunCharges = 0;
        public float ParTime = 480;
        public Ambience Ambience = new Ambience();
        public Func<MissionScript> Create;
        public bool IsSkirmish;
    }

    public class MissionResult
    {
        public MissionDef Mission; public bool Won; public string Reason;
        public float Time; public int Kills, RigsLost, Salvage, Bells; public bool OptionalDone; public int Wave;
    }
}
