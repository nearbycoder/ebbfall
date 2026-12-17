using UnityEngine;

namespace Ebbfall
{
    /// <summary>Turns player input into rig control: aiming, gamepad aim assist, swaps, orders and call-ins.</summary>
    public partial class SquadController
    {
        /// <summary>Hostile machine the crosshair is on, for the HUD. Null when aiming at nothing.</summary>
        public Unit AimTarget { get; private set; }
        /// <summary>Scenery under the crosshair that a few hits will clear away. Null while a machine is being aimed at.</summary>
        public Prop AimProp { get; private set; }
        /// <summary>Where the deck gun would land right now.</summary>
        public Vector2 DeckGunPoint => AimPoint;
        float _stickAngle; float _stickReach = 11; int _pauseFrame = -1; float _deckGunLock;

        void OnEnable() => Game.PauseChanged += OnPause;
        void OnDisable() => Game.PauseChanged -= OnPause;
        void OnPause(bool p) => _pauseFrame = Time.frameCount;

        void Update()
        {
            if (ControlOverride == null) PlayerInput.Poll(); bool playing = Game.I == null || Game.I.State == GameState.Playing;
            // If the pause menu already reacted to this key press, do not flip it back in the same frame.
            if (ControlOverride == null && PlayerInput.PauseDown && playing && Game.I != null && _pauseFrame != Time.frameCount) Game.I.SetPaused(!Game.I.Paused);
            if (Time.timeScale == 0) return; _deckGunLock -= Time.deltaTime; var u = Active; if (u == null) return;
            if (ControlOverride != null) { u.Control = ControlOverride(u); if (u.Control.HasAim) AimPoint = u.Control.AimPoint; AimTarget = UnderCursor(AimPoint); AimProp = AimTarget == null && u.Control.HasAim && World.I != null ? World.I.PropSeen(AimPoint) : null; u.Control.Mark = AimProp; return; }
            if (!InputEnabled || !playing) { u.Control = default; return; }
            if (PlayerInput.Slot >= 0) SwapTo(PlayerInput.Slot); if (PlayerInput.Swap != 0) Cycle(PlayerInput.Swap); if (PlayerInput.OrderDown) { CycleOrder(); AudioDirector.PlayUi("order", 0.7f); } u = Active; if (u == null) return;
            if (PlayerInput.UsingStick) AimWithStick(u); else AimWithMouse();
            if (PlayerInput.DeckGunDown && _deckGunLock <= 0) { if (FireDeckGun(AimPoint)) _deckGunLock = 0.6f; else AudioDirector.PlayUi("denied", 0.7f); }
            u.Control = new UnitControl { Move = PlayerInput.Move, HasAim = true, AimPoint = AimTarget != null ? Vector2.Lerp(AimPoint, AimTarget.Pos, 0.65f) : AimProp != null ? AimProp.Nearest(AimPoint) : AimPoint, Mark = AimProp, Primary = PlayerInput.Primary, Secondary = PlayerInput.Secondary, Ability = PlayerInput.AbilityDown };
        }

        void AimWithMouse()
        {
            if (CameraRig.I == null) return; Vector3 w = CameraRig.I.Cam.ScreenToWorldPoint(new Vector3(PlayerInput.MousePixels.x, PlayerInput.MousePixels.y, 10)); AimPoint = w; AimTarget = UnderCursor(w); AimProp = AimTarget == null && World.I != null ? World.I.PropSeen(w) : null;
        }
        /// <summary>Machines stand up from the ground, so test against the drawn body rather than the footprint.</summary>
        Unit UnderCursor(Vector2 w)
        {
            Unit best = null; float bd = 1; var all = Unit.All; for (int i = 0; i < all.Count; i++) { var u = all[i]; if (!Unit.Hostile(Team.Halyard, u.Team) || !u.IsTargetable || u.Hidden) continue; float r = u.Def.Radius + 0.35f; Vector2 c = Proj.Lift(u.Pos, u.Height + 0.45f); float d = (c - w).sqrMagnitude / (r * r); if (d < bd) { bd = d; best = u; } } return best;
        }
        /// <summary>Right stick points; nearby hostiles close to that line pull the aim onto themselves. Idle stick keeps the last bearing.</summary>
        void AimWithStick(Unit u)
        {
            Vector2 s = PlayerInput.Stick; if (s != Vector2.zero) { _stickAngle = Proj.Heading(s); _stickReach = Mathf.Lerp(6, Mathf.Max(10, u.PrimaryRange * 0.92f), Mathf.Clamp01(s.magnitude)); } else if (PlayerInput.Move != Vector2.zero && !PlayerInput.Primary) _stickAngle = Mathf.MoveTowardsAngle(_stickAngle, Proj.Heading(PlayerInput.Move), 240 * Time.deltaTime);
            // A thumb on glass is blunter than a stick, so it gets a wider cone. Assist at zero leaves the aim exactly where it is pointed.
            float help = Mathf.Clamp01(SaveSystem.Data.Settings.AimAssist); Unit best = null; float bs = 1e9f, cone = (PlayerInput.Primary ? 20 : 14) * (PlayerInput.UsingTouch ? 1.3f : 1) * help; var all = Unit.All; if (help <= 0) { AimPoint = Vector2.Lerp(AimPoint, u.Pos + Proj.Dir(_stickAngle) * _stickReach, 1 - Mathf.Exp(-22 * Time.deltaTime)); AimTarget = UnderCursor(AimPoint); AimProp = AimTarget == null ? Along(u, 0) : null; return; }
            for (int i = 0; i < all.Count; i++) { var e = all[i]; if (!Unit.Hostile(u.Team, e.Team) || !e.IsTargetable || e.Hidden) continue; Vector2 d = e.Pos - u.Pos; float m = d.magnitude; if (m > Mathf.Max(14, u.PrimaryRange * 1.15f)) continue; float off = Mathf.Abs(Mathf.DeltaAngle(_stickAngle, Proj.Heading(d))), size = Mathf.Atan2(e.Def.Radius, m) * Mathf.Rad2Deg; if (off > cone + size) continue; float score = off + m * 0.7f - (e == AimTarget ? 6 : 0); if (score < bs && Perception.LineClear(u.Pos, e.Pos)) { bs = score; best = e; } }
            AimTarget = best; AimProp = best == null ? Along(u, cone * 0.8f) : null; Vector2 free = u.Pos + Proj.Dir(_stickAngle) * _stickReach, want = AimProp != null ? AimProp.Position : best == null && Battle.I != null && Battle.I.Shots.MineAlong(u.Pos, _stickAngle, cone * 0.8f, Mathf.Max(10, u.PrimaryRange), u.Team, out var mine) ? mine : free;
            if (best != null) { float w = u.Primary != null && u.Primary.Def.Speed < 400 ? Vector2.Distance(best.Pos, u.Pos) / u.Primary.Def.Speed : 0; want = best.Pos + best.Velocity * w * 0.8f; } AimPoint = Vector2.Lerp(AimPoint, want, 1 - Mathf.Exp(-22 * Time.deltaTime)); if ((AimPoint - u.Pos).sqrMagnitude > 2500) AimPoint = want;
        }

        /// <summary>For sticks and thumbs, which point in a direction and not at a spot: whatever can be shot away and stands in that line, or close beside it when it is something worth shooting. A mortar goes over plain scenery to where the stick says.</summary>
        Prop Along(Unit u, float cone)
        {
            if (World.I == null) return null; Prop best = null; float bs = 1e9f, reach = Mathf.Max(10, u.PrimaryRange); bool lob = u.Primary != null && u.Primary.Def.Projectile == ProjectileKind.Mortar; foreach (var p in World.I.AllProps)
            {
                if (p.Destroyed || p.Hp <= 0 || p.Crushable) continue; Vector2 d = p.Position - u.Pos; float m = d.magnitude; if (m > reach + p.Reach) continue; bool dear = p.Explosive || p.Beckoning || ShellDoor.Covers(p); if (lob && !dear) continue; float off = Mathf.Abs(Mathf.DeltaAngle(_stickAngle, Proj.Heading(d))), size = Mathf.Atan2(p.Girth, Mathf.Max(0.5f, m)) * Mathf.Rad2Deg; if (off > size + (dear ? cone : 0)) continue;
                float score = off * (dear ? 0.6f : 1) + m * 0.7f + (dear ? 0 : 4) - (p == AimProp ? 5 : 0); if (score < bs && (p.Owed ? Perception.Reaches(u, p, p.Nearest(u.Pos)) : Perception.LineClear(u.Pos, Vector2.MoveTowards(p.Nearest(u.Pos), u.Pos, 1.2f)))) { bs = score; best = p; }      // to its near face: a tall thing hides its own middle
            }
            return best;
        }

        partial void LaunchDeckGun(Vector2 at) { Battle.Barrage(at, Team.Halyard); GameEvents.RaiseToast("Deck gun inbound", ToastKind.Good); }
    }
}
