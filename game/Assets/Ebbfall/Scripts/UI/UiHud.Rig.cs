using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Ebbfall
{
    /// <summary>Bottom edge: the rig being driven, the rest of the squad, standing orders and the deck gun.</summary>
    public partial class UiHud
    {
        class Slot { public VisualElement El; public UiIcon Icon; public UiGauge Hp; public Unit Unit; public bool Lost, Used, Active; public Label Num; }
        readonly Slot[] _slots = new Slot[4]; VisualElement _card, _tile, _slotsRow; UiIcon _rigIcon, _abilityGlyph; Label _rigName, _rigHp, _rigMax, _state, _slotNum; UiGauge _hp; UiDial _d1, _d2, _d3; VisualElement _d3box;
        VisualElement _order; UiIcon _orderIcon; Label _orderName; VisualElement _gun, _gunPips; Label _gunCount; Unit _shown; int _hpShown = -1, _stateShown = -1; int _rosterSeen; float _statePulse;
        static readonly string[] States = { "", "Dug in", "Braced", "At speed", "In the air", "Out of reach", "Stunned", "Taking on water", "Missile lock" };
        static readonly string[] OrderNames = { "Follow me", "Hold here", "Free fire" }; static readonly string[] OrderIcons = { "order_follow", "order_hold", "order_free" };

        void BuildRig()
        {
            var left = Ui.El("hud-left"); _frame.Add(left); Keep(3, left); _state = Ui.Text("", "rig-state"); left.Add(_state); _slotsRow = Ui.El("slots"); left.Add(_slotsRow);
            for (int i = 0; i < 4; i++)
            {
                var s = new Slot { Icon = Ui.Icon("rig_kestrel", "slot-icon"), Hp = new UiGauge("slot-hp", 1), Num = Ui.Text(Ui.Num(i + 1), "slot-num") }; s.El = Ui.El("slot", s.Num, s.Icon, s.Hp, Ui.Icon("cross", "slot-cross")); _slotsRow.Add(s.El); _slots[i] = s;
            }
            _card = Ui.El("rig-card"); left.Add(_card); _rigIcon = Ui.Icon("rig_kestrel", "rig-icon"); _slotNum = Ui.Text("1", "rig-num"); _tile = Ui.El("rig-tile", Ui.Layer("tone"), _rigIcon, _slotNum); _card.Add(_tile);
            _rigName = Ui.Text("", "rig-name"); _rigHp = Ui.Text("", "rig-hp"); _rigMax = Ui.Text("", "rig-max"); _hp = new UiGauge("rig-gauge", 10);
            _card.Add(Ui.El("rig-mid", _rigName, Ui.El("rig-nums", _rigHp, _rigMax, Ui.Grow(), Ui.Text("hull", "rig-k")), _hp));
            _d1 = new UiDial("up_primary") { Fill = Palette.Rust }; _d2 = new UiDial("up_special") { Fill = Palette.Brass }; _d3 = new UiDial("dash", "big") { Fill = Palette.Foam };
            _card.Add(Ui.El("dials", Ui.El("dial-cell", _d1, Key(PlayerAction.Primary)), Ui.El("dial-cell", _d2, Key(PlayerAction.Secondary)), _d3box = Ui.El("dial-cell", _d3, Key(PlayerAction.Ability))));

            var right = Ui.El("hud-right"); _frame.Add(right); Keep(4, right); _gunCount = Ui.Text("0", "gun-n"); _gunPips = Ui.El("gun-pips"); _gun = Ui.El("chip gun", Ui.Icon("deck_gun", "chip-icon"), Ui.El("chip-body", Ui.Text("Deck gun", "chip-k"), _gunPips), _gunCount, Key(PlayerAction.DeckGun)); right.Add(_gun);
            _orderIcon = Ui.Icon("order_follow", "chip-icon"); _orderName = Ui.Text("", "chip-v"); _order = Ui.El("chip order", _orderIcon, Ui.El("chip-body", Ui.Text("Squad order", "chip-k"), _orderName), Key(PlayerAction.Order)); right.Add(_order);
            GameEvents.SupportChargesChanged += SetGun; GameEvents.SquadOrderChanged += o => { SetOrder(o); Pop(_orderIcon); };
        }
        static UiKey Key(PlayerAction a) => new UiKey(PlayerInput.Glyph(a, InputDeviceKind.Keyboard), PlayerInput.Glyph(a, InputDeviceKind.Gamepad), "hud-key");
        static void Pop(VisualElement e) { UiMotion.Stop(e); UiMotion.Play(e, 0, 0.28f, t => { float k = 1 + 0.45f * (1 - UiMotion.Out(t)); Ui.Scale(e, k, k); }); }

        void ResetRig()
        {
            _rosterSeen = 0; foreach (var s in _slots) { s.Unit = null; s.Lost = s.Used = false; s.El.RemoveFromClassList("lost"); Ui.Show(s.El, false); } _shown = null; _hpShown = _stateShown = -1;
            var sq = SquadController.I; if (sq == null) return; Enrol(sq); SetOrder(sq.Order); SetGun(sq.DeckGunCharges); for (int i = 0; i < _gunPips.childCount; i++) Ui.Scale(_gunPips[i], 1, 1);
        }
        /// <summary>Give every rig a fixed slot so losing one does not shuffle the others.</summary>
        void Enrol(SquadController sq)
        {
            for (int i = 0; i < sq.Rigs.Count; i++)
            {
                var u = sq.Rigs[i]; bool known = false; foreach (var s in _slots) if (s.Unit == u) known = true; if (known) continue;
                foreach (var s in _slots) { if (s.Used && !s.Lost) continue; s.Unit = u; s.Used = true; s.Lost = false; s.El.RemoveFromClassList("lost"); Ui.Show(s.El, true); s.Icon.Set(Ui.RigIcon(u.Def.Id)); s.Hp.Set(u.Hp01, 0, true); break; }
            }
            _rosterSeen = sq.Rigs.Count; int used = 0; foreach (var s in _slots) if (s.Used) used++; Ui.Show(_slotsRow, used > 1); Ui.Show(_order, used > 1);
        }
        void SetOrder(SquadOrder o) { _orderIcon.Set(OrderIcons[(int)o]); _orderName.text = OrderNames[(int)o]; }
        void SetGun(int n)
        {
            Ui.Show(_gun, n > 0 || MissionDirector.I != null && MissionDirector.I.Def.DeckGunCharges > 0); _gunCount.text = Ui.Num(n); _gun.EnableInClassList("empty", n <= 0); int want = Mathf.Max(n, MissionDirector.I != null ? MissionDirector.I.Def.DeckGunCharges : n); want = Mathf.Min(want, 6);
            while (_gunPips.childCount < want) { var p = Ui.El("gun-pip"); p.pickingMode = PickingMode.Ignore; _gunPips.Add(p); } while (_gunPips.childCount > want) _gunPips.RemoveAt(_gunPips.childCount - 1); for (int i = 0; i < _gunPips.childCount; i++) _gunPips[i].EnableInClassList("spent", i >= n);
        }

        void TickRig(SquadController sq, float dt)
        {
            if (sq.Rigs.Count != _rosterSeen) { if (sq.Rigs.Count > _rosterSeen) Enrol(sq); else _rosterSeen = sq.Rigs.Count; }
            var u = sq.Active;
            for (int i = 0; i < 4; i++)
            {
                var s = _slots[i]; if (!s.Used) continue; bool dead = s.Unit == null || !s.Unit.Alive; if (dead != s.Lost) { s.Lost = dead; s.El.EnableInClassList("lost", dead); if (dead) s.Hp.Set(0, dt, true); }
                bool act = !dead && s.Unit == u; if (act != s.Active) { s.Active = act; s.El.EnableInClassList("active", act); } if (!dead) s.Hp.Set(s.Unit.Hp01, dt);
            }
            if (u == null) return;
            if (u != _shown)
            {
                _shown = u; _hpShown = -1; _rigIcon.Set(Ui.RigIcon(u.Def.Id)); _rigName.text = u.Def.Name; _rigMax.text = "/ " + Mathf.CeilToInt(u.MaxHp); _hp.Set(u.Hp01, 0, true); _d3.Icon.Set(Ui.AbilityIcon(u.Def.Ability)); _d1.Icon.Set(WeaponIcon(u.Def.Primary, "up_primary")); _d2.Icon.Set(WeaponIcon(u.Def.Secondary, "up_special")); Ui.Show(_d3box, !string.IsNullOrEmpty(u.Def.Ability));
                for (int i = 0; i < 4; i++) if (_slots[i].Unit == u) _slotNum.text = Ui.Num(i + 1); Pop(_rigIcon);
            }
            int hp = Mathf.CeilToInt(u.Hp); if (hp != _hpShown) { _hpShown = hp; _rigHp.text = Ui.Num(Mathf.Max(0, hp)); } _hp.Set(u.Hp01, dt);
            _d1.Set(u.PrimaryReady01, dt); _d2.Set(u.SecondaryReady01, dt); _d3.Set(u.AbilityActive01 > 0 && !u.DugIn ? u.AbilityActive01 * 0.98f : u.AbilityReady01, dt);
            int st = u.Drown01 > 0.02f ? 7 : u.MissilesInbound > 0 ? 8 : u.Stunned ? 6 : u.Climbing ? 5 : u.DugIn ? 1 : u.Braced ? 2 : u.Hopping ? 4 : u.Dashing ? 3 : 0;
            if (st != _stateShown) { _stateShown = st; _state.text = States[st]; Ui.Show(_state, st != 0); _state.EnableInClassList("bad", st >= 6); }
            if (st >= 6) { _statePulse += dt * 9; _state.style.opacity = Settings.ReduceFlashes ? 1 : 0.65f + 0.35f * Mathf.Sin(_statePulse); } else if (_statePulse != 0) { _statePulse = 0; _state.style.opacity = 1; }
        }
        static string WeaponIcon(string weapon, string fallback) { if (!string.IsNullOrEmpty(weapon) && Ui.Tex("Art/Icons/" + weapon) != null) return weapon; return fallback; }
    }
}
