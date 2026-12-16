using System.Collections;
using UnityEngine;

namespace Ebbfall
{
    public partial class M03TheLongHaul : MissionScript
    {
        public override void BuildMap(MapBuilder b) => b.Size(96, 96, 43).Base(Surface.Silt).Dunes(0.35f, 14).Rim().Point("start", 48, 16).Zone("goal", 48, 70, 5);
        public override IEnumerator[] Stages() => new[] { Drive() };
        IEnumerator Drive() { Goal("drive", "Drive north", At("goal")); yield return Until(() => SquadIn("goal")); Complete("drive"); }
    }
}
