using System.Collections.Generic;

namespace Ebbfall
{
    public static class CharacterCatalog
    {
        public static readonly Dictionary<string, CharacterDef> All = new Dictionary<string, CharacterDef>
        {
            ["marshal"] = new CharacterDef { Id = "marshal", Name = "Marshal", Role = "Halyard Company", Color = Palette.Salt, VoicePitch = 1f },
            ["oda"] = new CharacterDef { Id = "oda", Name = "Oda Fennimore", Role = "Quartermaster", Color = Palette.Brass, VoicePitch = 0.82f },
            ["jory"] = new CharacterDef { Id = "jory", Name = "Jory Tamsett", Role = "Scout driver", Color = Palette.Rust, VoicePitch = 1.25f },
            ["brakka"] = new CharacterDef { Id = "brakka", Name = "Brakka Tull", Role = "Heavy driver", Color = Palette.Tide, VoicePitch = 0.62f },
            ["ilse"] = new CharacterDef { Id = "ilse", Name = "Dr Ilse Quennell", Role = "Hydrologist", Color = Palette.Foam, VoicePitch = 1.08f },
            ["nan"] = new CharacterDef { Id = "nan", Name = "Nan Corrigal", Role = "Warden of Pilings", Color = Palette.Bone, VoicePitch = 0.9f },
            ["lyle"] = new CharacterDef { Id = "lyle", Name = "Comptroller Lyle", Role = "Cordon Authority", Color = Palette.Cobalt, VoicePitch = 0.95f },
            ["stroud"] = new CharacterDef { Id = "stroud", Name = "Captain Stroud", Role = "Cordon Authority", Color = Palette.Cobalt, VoicePitch = 0.7f },
            ["dispatch"] = new CharacterDef { Id = "dispatch", Name = "Cordon Dispatch", Role = "Cordon Authority", Color = Palette.Ceramic, VoicePitch = 1.15f },
        };
        public static CharacterDef Get(string id) => All.TryGetValue(id, out var c) ? c : All["marshal"];
    }
}
