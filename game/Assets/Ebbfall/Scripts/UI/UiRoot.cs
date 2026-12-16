using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Owns the UI Toolkit document. Screens are shown according to Game.State.</summary>
    [DefaultExecutionOrder(500)]   // after the camera has moved, so world markers do not lag a frame
    public partial class UiRoot : MonoBehaviour
    {
        public static UiRoot I { get; private set; }
        public UIDocument Document { get; private set; }
        public PanelSettings Panel { get; private set; }
        public static UiRoot Create()
        {
            var go = new GameObject("UI"); DontDestroyOnLoad(go); var r = go.AddComponent<UiRoot>(); I = r;
            r.Panel = Instantiate(Resources.Load<PanelSettings>("UI/EbbfallPanel")); r.Panel.extraVertexChannels = ExtraVertexChannels.TexCoord1 | ExtraVertexChannels.TexCoord2;
            r.Document = go.AddComponent<UIDocument>(); r.Document.panelSettings = r.Panel;
            r.Build(); return r;
        }
        partial void Build();
    }
}
