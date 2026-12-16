using System.Collections.Generic;

namespace Ebbfall
{
    /// <summary>The campaign in order. Each mission file exposes a static MissionDef and is listed here.</summary>
    public static class MissionCatalog
    {
        static List<MissionDef> _all;
        public static IReadOnlyList<MissionDef> Campaign => _all ??= new List<MissionDef> { SandboxMission.Definition };
        public static MissionDef Skirmish => SandboxMission.Definition;
        public static MissionDef Get(string id) { foreach (var m in Campaign) if (m.Id == id) return m; return Skirmish.Id == id ? Skirmish : null; }
        public static bool IsUnlocked(MissionDef m) { if (m.Number <= 1 || m.IsSkirmish) return true; foreach (var p in Campaign) if (p.Number == m.Number - 1) return SaveSystem.Data.IsComplete(p.Id); return false; }
    }
}
