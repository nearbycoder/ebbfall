using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Title page: key art, logo, the main menu as a departures board, and a tide that creeps up as the campaign advances.</summary>
    public class TitleScreen : UiScreen
    {
        VisualElement _art, _mark; UiTide _tide; float _t; Label _note; int _tip;
        protected override void Build()
        {
            _t = 0; int done = 0, bells = 0; foreach (var m in UiData.Campaign) { var r = Save.Record(m.Id); if (r != null) { done++; bells += r.Bells; } }
            bool started = done > 0; var next = UiData.NextMission();
            Root.Add(SeaBed(0.22f)); var key = Ui.Story("title_key"); _art = Ui.Picture(key, "key-art"); _art.usageHints = UsageHints.DynamicTransform; Root.Add(_art);
            Root.Add(Ui.Picture(Ui.Tex("UI/Tex/scrim"), "title-scrim"));
            _tide = new UiTide("title-tide") { Level = 0.22f + 0.5f * done / Mathf.Max(1, UiData.Campaign.Count) }; Root.Add(_tide);

            var col = Ui.El("title-col"); Root.Add(col); var logo = Ui.Tex("UI/logo");
            _mark = logo != null ? Ui.Picture(logo, "logo") : Ui.Text("EBBFALL", "logo-text"); _mark.RemoveFromClassList("layer"); col.Add(_mark);
            var strap = Ui.Text("Forty-one years ago the sea left. Now it is coming back.", "strapline"); col.Add(strap);
            var menu = Ui.El("board"); col.Add(menu);
            if (started) FirstFocus = Item(menu, "Continue", next != null ? $"Chart {next.Number:00}  {next.Title}" : "The campaign is finished", () => Game.I.SetState(GameState.Campaign));
            var fresh = Item(menu, "New campaign", started ? "Start the log again" : "The Long Tide, ten missions", () => { if (started) Host.Push(new ConfirmOverlay("Start the log again?", "This clears every mission, bell, rig upgrade and all salvage. Your settings stay as they are.", "Start again", () => Host.Push(new DifficultyOverlay()))); else Host.Push(new DifficultyOverlay()); });
            FirstFocus ??= fresh;
            Item(menu, "Tidewatch", Save.SkirmishBest > 0 ? $"Endless waves, best {Save.SkirmishBest}" : "Endless waves on a moving tide", () => Game.I.OpenBriefing(MissionCatalog.Skirmish));
            Item(menu, "Settings", "Sound, picture, controls", () => Host.Push(new SettingsOverlay()));
            Item(menu, "Credits", "Who to thank", () => Game.I.SetState(GameState.Credits));
            if (Application.platform != RuntimePlatform.WebGLPlayer) Item(menu, "Quit", "Go ashore", Application.Quit);

            var slip = UiSheet.Paper("tide-slip", SheetEdge.Top); slip.style.rotate = new Rotate(1.2f); slip.Add(Ui.Text("Tide table", "slip-title")); slip.Add(Ui.Text("Constancy, the flats", "slip-sub"));
            Row(slip, "High water", started ? (done >= UiData.Campaign.Count ? "TODAY" : "EXPECTED") : "NONE"); Row(slip, "Last high water", "41 YEARS AGO"); Row(slip, "Charts closed", $"{done} / {UiData.Campaign.Count}"); Row(slip, "Bells rung", $"{bells} / {UiData.Campaign.Count * 3}"); Root.Add(slip);
            Root.Add(Prompts(("Arrows", "D-pad", "Choose"), ("Enter", "A", "Open"))); Root.Add(Ui.Text("Version " + Application.version, "version"));

            UiMotion.In(_mark, 0, -30, 0.1f, 0.7f); UiMotion.In(strap, 0, -12, 0.35f, 0.6f); for (int i = 0; i < menu.childCount; i++) UiMotion.In(menu[i], -50, 0, 0.4f + i * 0.06f); UiMotion.In(slip, 60, 0, 0.8f, 0.6f);
        }
        static void Row(VisualElement slip, string a, string b) => slip.Add(Ui.El("slip-row", Ui.Text(a, "slip-k"), Ui.Text(b, "slip-v")));
        static UiButton Item(VisualElement menu, string text, string note, System.Action act) { var b = new UiButton(text, act, "board-item"); b.Face.Add(Ui.Text(note, "board-note")); menu.Add(b); return b; }
        public override void Tick(float dt)
        {
            DriftSeaBed(dt); _t += dt; _tide.Tick(dt); float z = 1.05f + 0.025f * Mathf.Sin(_t * 0.07f); Ui.Scale(_art, z, z); Ui.Move(_art, Mathf.Sin(_t * 0.05f) * 18, Mathf.Cos(_t * 0.063f) * 8);
        }
    }

    /// <summary>What the menus treat as the campaign. A seam so the demo harness can substitute its own list.</summary>
    public static class UiData
    {
        public static System.Collections.Generic.IReadOnlyList<MissionDef> Override;
        public static System.Collections.Generic.IReadOnlyList<MissionDef> Campaign => Override ?? MissionCatalog.Campaign;
        /// <summary>First mission that is open but not finished, or null when all are done.</summary>
        public static MissionDef NextMission() { foreach (var m in Campaign) if (!SaveSystem.Data.IsComplete(m.Id) && IsOpen(m)) return m; return null; }
        public static bool IsOpen(MissionDef m)
        {
            if (Override == null) return MissionCatalog.IsUnlocked(m); if (m.Number <= 1) return true;
            foreach (var p in Override) if (p.Number == m.Number - 1) return SaveSystem.Data.IsComplete(p.Id); return false;
        }
        public static MissionDef After(MissionDef m) { foreach (var p in Campaign) if (p.Number == m.Number + 1) return p; return null; }
        public static bool IsLast(MissionDef m) => !m.IsSkirmish && Campaign.Count > 0 && Campaign[Campaign.Count - 1].Id == m.Id;
        public static string DifficultyNote(Difficulty d) => d == Difficulty.Calm ? "Rigs take less damage and the Authority is slower on the trigger." : d == Difficulty.Choppy ? "The way the crew would tell it. Expect to lose a rig now and then." : "They hit hard, they flank, and nobody is coming to tow you home.";
        public static readonly string[] DifficultyNames = { "Calm", "Choppy", "Squall" };
    }
}
