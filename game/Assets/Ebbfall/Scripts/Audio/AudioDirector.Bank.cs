using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    public static partial class AudioDirector
    {
        /// <summary>How one sound id behaves in the mix.</summary>
        sealed class SfxDef
        {
            public float Volume = 0.6f;
            /// <summary>Full volume inside Near units of the camera centre, silent at Range.</summary>
            public float Near = 11, Range = 40;
            /// <summary>Higher survives longer when the voice pool is full.</summary>
            public int Priority = 2;
            public int MaxVoices = 4;
            /// <summary>Seconds that must pass before the same id may start again.</summary>
            public float Gap = 0.04f;
            /// <summary>How much this sound tells the music that a fight is on.</summary>
            public float Heat;
        }

        sealed class Sound
        {
            public string Id; public SfxDef Def; public AudioClip[] Clips; public int Last = -1; public float NextAt;
            /// <summary>Random variant, never the same twice running.</summary>
            public AudioClip Pick()
            {
                if (Clips.Length == 1) return Clips[0];
                int i = Random.Range(0, Clips.Length - 1); if (i >= Last && Last >= 0) i++; Last = i; return Clips[i];
            }
        }

        static readonly Dictionary<string, Sound> _bank = new Dictionary<string, Sound>(96);
        static readonly SfxDef DefaultDef = new SfxDef();
        static readonly Dictionary<string, SfxDef> Defs = new Dictionary<string, SfxDef>
        {
            // weapons
            ["fire_autocannon"] = new SfxDef { Volume = .50f, MaxVoices = 4, Gap = .045f, Heat = .035f },
            ["fire_mg"] = new SfxDef { Volume = .46f, MaxVoices = 4, Gap = .05f, Heat = .03f },
            ["fire_cannon"] = new SfxDef { Volume = .95f, Range = 52, Priority = 4, MaxVoices = 4, Gap = .06f, Heat = .10f },
            ["fire_cannon_light"] = new SfxDef { Volume = .72f, Range = 46, Priority = 3, MaxVoices = 4, Gap = .06f, Heat = .08f },
            ["fire_rocket"] = new SfxDef { Volume = .58f, Range = 44, Priority = 3, MaxVoices = 5, Gap = .05f, Heat = .06f },
            ["fire_missile"] = new SfxDef { Volume = .50f, Range = 48, Priority = 3, MaxVoices = 3, Gap = .08f, Heat = .10f },
            ["fire_flak"] = new SfxDef { Volume = .58f, Range = 44, Priority = 3, MaxVoices = 4, Gap = .06f, Heat = .06f },
            ["fire_mortar"] = new SfxDef { Volume = .92f, Range = 50, Priority = 4, MaxVoices = 3, Gap = .1f, Heat = .10f },
            ["fire_arc"] = new SfxDef { Volume = .56f, MaxVoices = 3, Gap = .07f, Heat = .03f },
            ["mine_drop"] = new SfxDef { Volume = .55f },
            ["bomb_drop"] = new SfxDef { Volume = .45f, MaxVoices = 3 },
            ["deck_gun_far"] = new SfxDef { Volume = .95f, Near = 400, Range = 900, Priority = 5, MaxVoices = 4, Gap = .12f, Heat = .12f },
            ["deck_gun_whistle"] = new SfxDef { Volume = .34f, Range = 60, Priority = 4, MaxVoices = 4, Gap = .12f },
            // blasts and hits
            ["explosion_small"] = new SfxDef { Volume = .72f, Range = 50, Priority = 4, MaxVoices = 5, Gap = .05f, Heat = .06f },
            ["explosion_medium"] = new SfxDef { Volume = .92f, Range = 60, Priority = 5, MaxVoices = 4, Gap = .06f, Heat = .12f },
            ["explosion_large"] = new SfxDef { Volume = 1f, Range = 75, Priority = 6, MaxVoices = 3, Gap = .08f, Heat = .2f },
            ["explosion_boss"] = new SfxDef { Volume = 1f, Near = 40, Range = 160, Priority = 9, MaxVoices = 2, Gap = .5f, Heat = .5f },
            ["flak_puff"] = new SfxDef { Volume = .55f, Range = 46, Priority = 3, MaxVoices = 4, Gap = .05f, Heat = .04f },
            ["impact_metal"] = new SfxDef { Volume = .34f, Range = 30, Priority = 1, MaxVoices = 3, Gap = .06f },
            ["impact_dirt"] = new SfxDef { Volume = .30f, Range = 28, Priority = 0, MaxVoices = 3, Gap = .07f },
            ["impact_ceramic"] = new SfxDef { Volume = .36f, Range = 32, Priority = 1, MaxVoices = 3, Gap = .06f },
            ["impact_arc"] = new SfxDef { Volume = .34f, Range = 30, Priority = 1, MaxVoices = 2, Gap = .09f },
            ["ricochet"] = new SfxDef { Volume = .26f, Range = 32, Priority = 1, MaxVoices = 2, Gap = .18f },
            ["splash_small"] = new SfxDef { Volume = .50f, Range = 34, Priority = 1, MaxVoices = 3, Gap = .07f },
            ["splash_large"] = new SfxDef { Volume = .60f, Range = 46, Priority = 3, MaxVoices = 3, Gap = .08f },
            ["drown"] = new SfxDef { Volume = .62f, Range = 55, Priority = 6, MaxVoices = 2, Gap = .2f },
            ["thunder"] = new SfxDef { Volume = .62f, Near = 400, Range = 900, Priority = 4, MaxVoices = 2, Gap = 1.2f },
            ["land_thud"] = new SfxDef { Volume = .62f, Range = 38, Priority = 3, MaxVoices = 3, Gap = .06f },
            ["bump"] = new SfxDef { Volume = .55f, Range = 32, Priority = 2, MaxVoices = 2, Gap = .15f },
            ["ram"] = new SfxDef { Volume = .85f, Range = 42, Priority = 5, MaxVoices = 2, Gap = .12f, Heat = .1f },
            ["smoke_pop"] = new SfxDef { Volume = .50f, Range = 44, Priority = 3, MaxVoices = 2, Gap = .1f },
            ["shockwave"] = new SfxDef { Volume = .85f, Range = 48, Priority = 5, MaxVoices = 1, Gap = .2f, Heat = .1f },
            ["horn"] = new SfxDef { Volume = .26f, Range = 55, Priority = 3, MaxVoices = 1, Gap = 1.5f },
            ["gun_ready"] = new SfxDef { Volume = .46f, Range = 34, Priority = 4, MaxVoices = 3, Gap = .08f },
            ["gunship_dive"] = new SfxDef { Volume = .40f, Range = 50, Priority = 5, MaxVoices = 2, Gap = .4f, Heat = .08f },
            ["marrow_throw"] = new SfxDef { Volume = .85f, Near = 20, Range = 90, Priority = 6, MaxVoices = 2, Gap = .3f, Heat = .15f },
            // abilities and rigs
            ["ability_dash"] = new SfxDef { Volume = .55f, Priority = 5, MaxVoices = 2 },
            ["ability_brace"] = new SfxDef { Volume = .75f, Priority = 5, MaxVoices = 2 },
            ["ability_skip"] = new SfxDef { Volume = .52f, Priority = 5, MaxVoices = 2 },
            ["ability_dig_in"] = new SfxDef { Volume = .72f, Priority = 5, MaxVoices = 2 },
            ["ability_weld"] = new SfxDef { Volume = .48f, Priority = 5, MaxVoices = 2 },
            ["ability_updraft"] = new SfxDef { Volume = .60f, Priority = 5, MaxVoices = 2 },
            ["repair"] = new SfxDef { Volume = .45f, Priority = 3, MaxVoices = 2, Gap = .25f },
            ["mine_arm"] = new SfxDef { Volume = .26f, Range = 28, Priority = 3, MaxVoices = 2, Gap = .2f },
            ["pickup_salvage"] = new SfxDef { Volume = .42f, Priority = 4, MaxVoices = 3, Gap = .07f },
            // cues, always heard
            ["swap_rig"] = new SfxDef { Volume = .50f, Priority = 7, MaxVoices = 1, Gap = .12f },
            ["order"] = new SfxDef { Volume = .28f, Priority = 7, MaxVoices = 1, Gap = .1f },
            ["checkpoint"] = new SfxDef { Volume = .62f, Priority = 8, MaxVoices = 1, Gap = 1f },
            ["objective_new"] = new SfxDef { Volume = .50f, Priority = 8, MaxVoices = 1, Gap = .5f },
            ["objective_done"] = new SfxDef { Volume = .62f, Priority = 8, MaxVoices = 1, Gap = .4f },
            ["objective_fail"] = new SfxDef { Volume = .55f, Priority = 8, MaxVoices = 1, Gap = .6f },
            ["mission_win"] = new SfxDef { Volume = .85f, Priority = 10, MaxVoices = 1, Gap = 2f },
            ["mission_lose"] = new SfxDef { Volume = .70f, Priority = 10, MaxVoices = 1, Gap = 2f },
            ["alarm"] = new SfxDef { Volume = .40f, Near = 60, Range = 200, Priority = 8, MaxVoices = 1, Gap = 2.5f, Heat = .4f },
            ["missile_lock"] = new SfxDef { Volume = .24f, Near = 60, Range = 120, Priority = 8, MaxVoices = 1, Gap = .45f, Heat = .1f },
            ["reload_ready"] = new SfxDef { Volume = .34f, Priority = 5, MaxVoices = 1, Gap = .3f },
            ["empty_click"] = new SfxDef { Volume = .46f, Priority = 5, MaxVoices = 1, Gap = .15f },
            // interface
            ["ui_hover"] = new SfxDef { Volume = .17f, Priority = 7, MaxVoices = 2, Gap = .03f },
            ["ui_click"] = new SfxDef { Volume = .50f, Priority = 8, MaxVoices = 2, Gap = .03f },
            ["ui_back"] = new SfxDef { Volume = .42f, Priority = 8, MaxVoices = 2, Gap = .03f },
            ["ui_open"] = new SfxDef { Volume = .22f, Priority = 7, MaxVoices = 1, Gap = .1f },
            ["ui_buy"] = new SfxDef { Volume = .55f, Priority = 8, MaxVoices = 2, Gap = .05f },
            ["ui_deny"] = new SfxDef { Volume = .62f, Priority = 8, MaxVoices = 1, Gap = .1f },
            ["ui_tick"] = new SfxDef { Volume = .27f, Priority = 7, MaxVoices = 2, Gap = .03f },
            ["ui_count"] = new SfxDef { Volume = .16f, Priority = 6, MaxVoices = 2, Gap = .045f },
            ["ui_page"] = new SfxDef { Volume = .30f, Priority = 7, MaxVoices = 1, Gap = .1f },
            ["ui_stamp"] = new SfxDef { Volume = .62f, Priority = 8, MaxVoices = 2, Gap = .05f },
            ["ui_launch"] = new SfxDef { Volume = .75f, Priority = 8, MaxVoices = 1, Gap = .3f },
            ["ui_note"] = new SfxDef { Volume = .16f, Priority = 6, MaxVoices = 1, Gap = .25f },
            ["ui_good"] = new SfxDef { Volume = .22f, Priority = 6, MaxVoices = 1, Gap = .25f },
            ["ui_bad"] = new SfxDef { Volume = .26f, Priority = 7, MaxVoices = 1, Gap = .25f },
            ["bell_1"] = new SfxDef { Volume = .55f, Priority = 9, MaxVoices = 1, Gap = .1f },
            ["bell_2"] = new SfxDef { Volume = .55f, Priority = 9, MaxVoices = 1, Gap = .1f },
            ["bell_3"] = new SfxDef { Volume = .60f, Priority = 9, MaxVoices = 1, Gap = .1f },
        };

        /// <summary>
        /// Other names for the same sound. Because they resolve to one Sound, two modules announcing the same moment under
        /// different names are heard once, not twice.
        /// </summary>
        static readonly Dictionary<string, string> Aliases = new Dictionary<string, string>
        {
            ["hit_metal"] = "impact_metal", ["hit_dirt"] = "impact_dirt", ["hit_ceramic"] = "impact_ceramic", ["hit_armour"] = "impact_ceramic", ["flak_pop"] = "flak_puff",
            ["splash"] = "splash_small", ["splash_big"] = "splash_large", ["sink"] = "drown", ["shell_incoming"] = "deck_gun_whistle",
            ["salvage"] = "pickup_salvage", ["pickup"] = "pickup_salvage", ["mine_click"] = "mine_arm", ["swap"] = "swap_rig", ["denied"] = "ui_deny", ["ability_dig"] = "ability_dig_in",
            ["weld"] = "ability_weld", ["ui_won"] = "mission_win", ["ui_lost"] = "mission_lose", ["ui_goal"] = "objective_new", ["ui_goal_done"] = "objective_done", ["ui_goal_fail"] = "objective_fail",
            ["ui_checkpoint"] = "checkpoint", ["amb_sea"] = "amb_water", ["amb_harbour"] = "amb_town", ["amb_canyon"] = "amb_wind",
        };

        static Sound Find(string id)
        {
            if (_bank.TryGetValue(id, out var s)) return s;
            if (Aliases.TryGetValue(id, out var real)) { s = Find(real); _bank[id] = s; return s; }
            s = new Sound { Id = id, Def = Defs.TryGetValue(id, out var d) ? d : DefaultDef };
            var one = Resources.Load<AudioClip>("Audio/Sfx/" + id);
            if (one != null) s.Clips = new[] { one };
            else
            {
                var l = new List<AudioClip>(6);
                for (int i = 1; i <= 8; i++) { var c = Resources.Load<AudioClip>("Audio/Sfx/" + id + "_" + i); if (c == null) break; l.Add(c); }
                if (l.Count > 0) s.Clips = l.ToArray(); else Debug.LogWarning("Audio: no sound called '" + id + "'");
            }
            _bank[id] = s; return s;
        }

        /// <summary>Web browsers decode in the background; a clip is only playable once that is done.</summary>
        static bool Ready(AudioClip c)
        {
            if (c == null) return false;
            if (c.loadState == AudioDataLoadState.Loaded) return true;
            if (c.loadState == AudioDataLoadState.Unloaded) c.LoadAudioData();
            return c.loadState == AudioDataLoadState.Loaded;
        }

        /// <summary>Loads every known effect a few per frame after boot so the first shot of a fight never hitches.</summary>
        static System.Collections.IEnumerator Prewarm()
        {
            int n = 0;
            foreach (var kv in Defs) { var s = Find(kv.Key); if (s.Clips != null) foreach (var c in s.Clips) Ready(c); if (++n % 2 == 0) yield return null; }
            foreach (var kv in CharacterCatalog.All) { VoiceClips(kv.Key); yield return null; }
        }
    }
}
