using UnityEngine.UIElements;
namespace Ebbfall
{
    public partial class UiRoot
    {
        partial void Build() { var l = new Label("EBBFALL"); l.style.fontSize = 64; l.style.color = Palette.Salt; Document.rootVisualElement.Add(l); }
    }
}
