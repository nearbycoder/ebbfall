using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Radio, notices, boss bar, alarm, checkpoint stamp, opening and closing cards.</summary>
    public partial class UiHud
    {
        class Note { public VisualElement El, Flag; public Label Text; public float Life; }
        VisualElement _radio, _voice, _boss, _alarm, _noteBox, _card0, _endBand; UiPortrait _face; Label _who, _bossName, _bossTitle, _cardOver, _cardTitle, _cardPlace, _endTitle, _endNote, _alarmText; UiTyped _said; readonly VisualElement[] _bars = new VisualElement[7];
        readonly Note[] _notes = new Note[4]; readonly Queue<(string, ToastKind)> _noteQueue = new Queue<(string, ToastKind)>(); UiGauge _bossHp; Unit _bossUnit; UiStamp _stamp; float _radioAlpha, _radioT, _bossAlpha, _alarmT, _noteWait; bool _radioOn, _alarmOn; string _bossWanted;

        void BuildNotices()
        {
            _face = new UiPortrait("radio-face"); _who = Ui.Text("", "radio-who"); _said = new UiTyped("radio-said"); _voice = Ui.El("voice"); for (int i = 0; i < _bars.Length; i++) { _bars[i] = Ui.El("voice-bar"); _bars[i].usageHints = UsageHints.DynamicTransform; _voice.Add(_bars[i]); }
            _radio = Ui.El("radio", _face, Ui.El("radio-body", Ui.El("radio-head", _who, _voice), _said)); _radio.style.opacity = 0; Root.Add(Ui.El("radio-dock", _radio));

            var top = Ui.El("hud-top"); _frame.Add(top); Keep(0, top); _bossName = Ui.Text("", "boss-name"); _bossTitle = Ui.Text("", "boss-title"); _bossHp = new UiGauge("boss-hp", 20); _boss = Ui.El("boss", Ui.El("boss-head", _bossName, _bossTitle), _bossHp); Ui.Show(_boss, false); top.Add(_boss);
            _alarmText = Ui.Text("Alarm raised", "alarm-text"); _alarm = Ui.El("alarm", Ui.Icon("alarm", "alarm-icon"), _alarmText, Ui.Icon("alarm", "alarm-icon")); Ui.Show(_alarm, false); top.Add(_alarm);
            _noteBox = Ui.El("notes"); top.Add(_noteBox); for (int i = 0; i < _notes.Length; i++) { var n = new Note { Flag = Ui.El("note-flag"), Text = Ui.Text("", "note-text") }; n.El = Ui.El("note", n.Flag, n.Text); Ui.Show(n.El, false); _noteBox.Add(n.El); _notes[i] = n; }

            _cardOver = Ui.Text("", "card-over"); _cardTitle = Ui.Text("", "card-title"); _cardPlace = Ui.Text("", "card-place"); _card0 = Ui.El("opening", _cardOver, _cardTitle, _cardPlace); _card0.style.opacity = 0; Root.Add(_card0);
            _stamp = new UiStamp("Checkpoint", "", Palette.Salt, Ui.Alpha(Palette.Ink, 0), -6, "hud-stamp"); _stamp.style.opacity = 0; _frame.Add(_stamp);
            _endTitle = Ui.Text("", "end-title"); _endNote = Ui.Text("", "end-note"); _endBand = Ui.El("end-band", _endTitle, _endNote); Ui.Show(_endBand, false); Root.Add(_endBand);

            GameEvents.DialogueStarted += OnLine; GameEvents.DialogueEnded += () => _radioOn = false; GameEvents.Toast += (t, k) => { if (_noteQueue.Count < 8) _noteQueue.Enqueue((t, k)); };
            GameEvents.CheckpointReached += OnCheckpoint; GameEvents.AlarmChanged += on => { _alarmOn = on; _alarmT = 0; Ui.Show(_alarm, on); if (on) UiMotion.In(_alarm, 0, -40, 0, 0.25f); }; GameEvents.BossChanged += OnBoss;
        }
        void ResetNotices()
        {
            _radioOn = _alarmOn = false; _radioAlpha = 0; _radio.style.opacity = 0; _noteQueue.Clear(); foreach (var n in _notes) { n.Life = 0; Ui.Show(n.El, false); } _bossUnit = null; _bossWanted = null; _bossAlpha = 0; Ui.Show(_boss, false); Ui.Show(_alarm, false); Ui.Show(_endBand, false); _stamp.style.opacity = 0;
            var m = Game.I.Mission; var d = MissionDirector.I; _card0.style.opacity = 0; if (m == null || d == null) return; _cardOver.text = m.IsSkirmish ? "Tidewatch" : $"Chart {m.Number:00}"; _cardTitle.text = m.Title; _cardPlace.text = m.Location + "   " + m.Time; _opening = d.Stage > 0 ? -1 : 0;
        }
        float _opening = -1;

        void OnLine(DialogueLine l)
        {
            if (Log.Count > 240) Log.RemoveAt(0); Log.Add(l); var c = CharacterCatalog.Get(l.Speaker); bool other = !_radioOn && _radioAlpha < 0.1f || _who.text != c.Name; _radioOn = true; _radioT = 0; _face.Set(l.Speaker); _who.text = c.Name; _who.style.backgroundColor = c.Color; _who.style.color = c.Color.grayscale > 0.5f ? Palette.Ink : Palette.Salt;
            for (int i = 0; i < _bars.Length; i++) _bars[i].style.backgroundColor = c.Color == Palette.Cobalt ? Palette.Hex(0x7D93FF) : c.Color; bool subs = Settings.Subtitles; _radio.EnableInClassList("mute", !subs); _said.Type(subs ? l.Text : "", Mathf.Max(40, l.Text.Length / Mathf.Max(0.8f, l.Seconds * 0.6f))); if (other) UiMotion.Play(_face, 0, 0.25f, t => Ui.Move(_face, -30 * (1 - UiMotion.Out(t)), 0));
        }
        void OnCheckpoint(string label) { _stamp.Set("Checkpoint", label ?? ""); UiMotion.Stop(_stamp); UiMotion.Thump(_stamp, 0.1f, Ui.Stamp); UiMotion.Play(_stamp, 3.1f, 0.5f, t => { if (t > 0) _stamp.style.opacity = 1 - t; }); }
        void OnBoss(string unit, string title)
        {
            _bossWanted = unit; _bossUnit = null; if (string.IsNullOrEmpty(unit)) return; _bossName.text = unit; _bossTitle.text = title == unit ? "" : title ?? ""; FindBoss(); if (_bossUnit != null) _bossHp.Set(_bossUnit.Hp01, 0, true); Ui.Show(_boss, true); UiMotion.In(_boss, 0, -50, 0, 0.4f);
        }
        void FindBoss() { var all = Unit.All; for (int i = 0; i < all.Count; i++) if (all[i].Label == _bossWanted || all[i].Def.Name == _bossWanted) { _bossUnit = all[i]; return; } }
        void OnEnded(MissionResult r)
        {
            if (!Visible) return; _ended = true; _endTitle.text = r.Won ? "Job done" : r.Mission.IsSkirmish ? "Watch over" : "Rigs forfeit"; _endNote.text = r.Won ? r.Mission.Title : r.Reason ?? ""; _endBand.EnableInClassList("lost", !r.Won); Ui.Show(_endBand, true);
            UiMotion.Play(_endBand, 0.15f, 0.4f, t => { float k = UiMotion.Out(t); _endBand.style.opacity = Mathf.Clamp01(t * 3); Ui.Scale(_endBand, 1, Mathf.Lerp(0.1f, 1, k)); }); UiMotion.In(_endTitle, -160, 0, 0.3f, 0.5f); UiMotion.In(_endNote, 160, 0, 0.4f, 0.5f);
        }

        void TickNotices(float dt)
        {
            float want = _radioOn && !_ended ? 1 : 0; if (_radioAlpha != want) { _radioAlpha = Mathf.MoveTowards(_radioAlpha, want, dt * 6); _radio.style.opacity = _radioAlpha; Ui.Move(_radio, 0, 26 * (1 - _radioAlpha)); }
            if (_radioOn) { _said.Tick(dt); _radioT += dt; bool talking = !_said.Done || _radio.ClassListContains("mute"); for (int i = 0; i < _bars.Length; i++) Ui.Scale(_bars[i], 1, talking ? 0.2f + 0.8f * Mathf.Abs(Mathf.Sin(_radioT * (7 + i * 1.7f) + i * 1.3f) * Mathf.Sin(_radioT * 3.1f + i)) : 0.12f); }

            _noteWait -= dt; if (_noteQueue.Count > 0 && _noteWait <= 0) for (int i = 0; i < _notes.Length; i++)
            {
                var n = _notes[i]; if (n.Life > 0) continue; var (text, kind) = _noteQueue.Dequeue(); n.Text.text = text; n.Life = 3.4f; _noteWait = 0.3f; n.El.EnableInClassList("good", kind == ToastKind.Good); n.El.EnableInClassList("bad", kind == ToastKind.Bad); n.El.EnableInClassList("salvage", kind == ToastKind.Salvage); n.El.EnableInClassList("checkpoint", kind == ToastKind.Checkpoint);
                n.El.BringToFront(); Ui.Show(n.El, true); UiMotion.In(n.El, 0, -24, 0, 0.25f); if (kind == ToastKind.Bad) AudioDirector.PlayUi("ui_deny", 0.5f); break;
            }
            for (int i = 0; i < _notes.Length; i++) { var n = _notes[i]; if (n.Life <= 0) continue; n.Life -= dt; if (n.Life < 0.35f) n.El.style.opacity = Mathf.Max(0, n.Life / 0.35f); if (n.Life <= 0) Ui.Show(n.El, false); }

            if (_alarmOn) { _alarmT += dt; _alarm.style.opacity = Settings.ReduceFlashes ? 1 : 0.9f + 0.1f * Mathf.Sin(_alarmT * 7); }
            bool boss = !string.IsNullOrEmpty(_bossWanted); if (boss && _bossUnit == null) FindBoss(); float ba = Mathf.MoveTowards(_bossAlpha, boss ? 1 : 0, dt * 2); if (ba != _bossAlpha) { _bossAlpha = ba; if (!boss) _boss.style.opacity = ba; if (ba <= 0) Ui.Show(_boss, false); }
            if (boss && !(_bossUnit is null)) { if (_bossUnit == null || !_bossUnit.Alive) { _bossHp.Set(0, dt); _bossWanted = null; } else _bossHp.Set(_bossUnit.Hp01, dt); }

            if (_opening >= 0) { _opening += dt; float t = _opening, a = t < 0.5f ? 0 : t < 1 ? (t - 0.5f) * 2 : t < 4.4f ? 1 : Mathf.Max(0, 1 - (t - 4.4f) / 0.7f); _card0.style.opacity = a; Ui.Move(_card0, t < 1 ? -40 * (1 - UiMotion.Out(Mathf.Clamp01((t - 0.5f) * 2))) : (t - 1) * 3, 0); if (t > 5.2f) { _opening = -1; _card0.style.opacity = 0; } }
        }
    }
}
