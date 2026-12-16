using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Ebbfall
{
    /// <summary>Drawing. Picks the nearest pre-rendered heading, rotates by the few degrees left over, and layers the small motion that sells weight.</summary>
    public partial class Unit
    {
        SpriteRenderer _hull, _turret, _shadow, _ring, _barBack, _barFill, _aimLine, _mark; Transform _hullT, _turretT, _shadowT; SpriteRenderer[] _lampGlow, _rotors, _rotorShadows; internal BossDress Dress; Light2D _head; Transform _visual;
        int _hullFrame = -1, _turretFrame = -1, _shadowFrame = -1, _rotorFrame = -1; bool _visible = true, _hasBlock, _blockTurret; float _rock, _rockV, _bobT, _smokeT, _dustT, _deploy, _barShow, _wakeT, _alertShow; bool _wasAlert; Vector2 _lastTrack; static MaterialPropertyBlock _mpb;
        static readonly int FxId = Shader.PropertyToID("_Fx"), FlashId = Shader.PropertyToID("_FlashColor"), TintId = Shader.PropertyToID("_TintColor"), WaterId = Shader.PropertyToID("_WaterColor");
        static readonly Vector2 Sun = new Vector2(0.72f, -0.69f) * 0.9f;
        /// <summary>Scripts can hide a unit (cargo, ambush) without removing it.</summary>
        public bool Hidden;
        internal Sprite HullSprite => _hull != null ? _hull.sprite : null; internal Sprite TurretSprite => _turret != null ? _turret.sprite : null;
        /// <summary>Screen-space position for labels and bars, above the hull.</summary>
        public Vector3 LabelPosition => Proj.Lift(Pos, Height + Def.Radius * 0.9f + 0.9f);

        void BuildVisual()
        {
            _visual = new GameObject("visual").transform; _visual.SetParent(transform, false); string layer = IsAir ? Layers.Air : Layers.World;
            // Bosses are big enough to read without an edge light, and their lattice would turn into a drawing.
            var skin = Def.IsBoss ? Proc.Lit : Proc.TeamLit(Team); _shadow = Proc.Renderer("shadow", _visual, null, Proc.Lit, Layers.Shadow); _hull = Proc.Renderer("hull", _visual, null, skin, layer); _shadowT = _shadow.transform; _hullT = _hull.transform;
            if (Art.Turret != null && Def.HasTurret) { _turret = Proc.Renderer("turret", _visual, null, skin, layer); _turretT = _turret.transform; }
            if (Art.Rotor != null)
            {
                int n = Art.RotorMounts.Length; _rotors = new SpriteRenderer[n]; if (Art.RotorShadow != null) _rotorShadows = new SpriteRenderer[n];
                for (int i = 0; i < n; i++) { _rotors[i] = Proc.Renderer("rotor", _visual, Art.Rotor.Frames[0], Proc.Lit, layer); if (_rotorShadows != null) _rotorShadows[i] = Proc.Renderer("rotorshadow", _visual, Art.RotorShadow.Frames[0], Proc.Lit, Layers.Shadow); }
            }
            if (Art.Wheel != null || Art.HullBroken != null) Dress = new BossDress(this, Art, _visual);
            _lastTrack = Pos; _barShow = 0; TickVisual(0, new Rect(-1e4f, -1e4f, 2e4f, 2e4f));
        }

        static bool SetFrame(SpriteRenderer r, Transform t, UnitSheet s, float heading, ref int cur)
        {
            if (s.Free) { if (cur != 0) { cur = 0; r.sprite = s.Frames[0]; } t.localRotation = Quaternion.Euler(0, 0, heading); return true; }
            if (s.Rigid) { int k = s.Count == 2 && Mathf.Abs(Mathf.DeltaAngle(heading, 180)) < 90 ? 1 : 0; if (k != cur) { cur = k; r.sprite = s.Frames[k]; } return false; }
            float step = 360f / s.Count, f = Mathf.Repeat(heading, 360) / step; int i = Mathf.RoundToInt(f) % s.Count; if (i != cur) { cur = i; r.sprite = s.Frames[i]; }
            t.localRotation = Quaternion.Euler(0, 0, Mathf.DeltaAngle(i * step, heading)); return false;
        }

        internal void TickVisual(float dt, Rect view)
        {
            if (_hull == null) return; bool vis = !Hidden && (Def.IsBoss || view.Contains(Pos)); if (vis != _visible) { _visible = vis; _visual.gameObject.SetActive(vis); } if (!vis) { TickTracks(false); return; }
            float now = Time.time; bool deployed = DugIn || Braced; _deploy = Mathf.MoveTowards(_deploy, deployed ? 1 : 0, dt * 4.5f);
            // ---- hull ----
            var hullSheet = _deploy > 0.5f && Art.Deployed != null ? Art.Deployed : Dress != null ? Dress.Hull : Art.Hull; if (hullSheet != _hullSheet) { _hullSheet = hullSheet; _hullSheetDeployed = hullSheet == Art.Deployed; _hullFrame = _shadowFrame = -1; }
            SetFrame(_hull, _hullT, hullSheet, Heading, ref _hullFrame); float speed = Velocity.magnitude; _bobT += dt * (3 + speed * 2.4f);
            _rockV += (-_rock * 130 - _rockV * 13) * dt; _rock += _rockV * dt; float bob = IsAir ? 0 : Def.Move == MoveKind.Hover ? Mathf.Sin(now * 5 + _phase % 5) * 0.035f : Mathf.Clamp01(speed / 6) * (Mathf.PerlinNoise(_bobT, 3.3f) - 0.5f) * (Def.Move == MoveKind.Wheeled ? 0.11f : 0.06f);
            float squash = _deploy > 0 && _deploy < 1 ? Mathf.Sin(_deploy * Mathf.PI) * 0.05f : 0; Vector3 at = new Vector3(0, Height * Proj.HeightToY + bob - squash, 0); at += (Vector3)(RecoilDir * (Recoil * 0.06f + _rock));
            _hullT.localPosition = at; if (IsAir || Def.Move == MoveKind.Hover) { _hullT.localRotation *= Quaternion.Euler(0, 0, -Bank * 5); _hullT.localScale = new Vector3(1 + Mathf.Abs(Bank) * 0.01f, 1 - Mathf.Abs(Bank) * 0.05f, 1) * (1 + _extraHeight * 0.02f); } else if (squash != 0 || _hullT.localScale.y != 1) _hullT.localScale = new Vector3(1 + squash, 1 - squash, 1);
            int order = Layers.SortY(Pos.y); _hull.sortingOrder = order; if (Def.Move != MoveKind.Air) { string l = Height > 0.4f ? Layers.Air : Layers.World; if (_hull.sortingLayerName != l) { _hull.sortingLayerName = l; if (_turret != null) _turret.sortingLayerName = l; } }
            // ---- turret ----
            if (_turret != null) { var ts = _deploy > 0.5f && Art.DeployedTurret != null ? Art.DeployedTurret : Art.Turret; SetFrame(_turret, _turretT, ts, TurretHeading, ref _turretFrame); _turretT.localPosition = at + (Vector3)(Rot(Art.Mount, Heading) + Proj.Dir(TurretHeading) * (-Recoil * 0.24f)) + new Vector3(0, Art.Mount.z * Proj.HeightToY, 0); _turret.sortingOrder = order + 1; }
            if (_rotors != null)
            {
                int f = Art.RotorByHeading ? 0 : (int)(now * Art.RotorFps) % Art.Rotor.Count; bool next = f != _rotorFrame; if (!Art.RotorByHeading) _rotorFrame = f;
                for (int i = 0; i < _rotors.Length; i++)
                {
                    var rt = _rotors[i]; var m = Art.RotorMounts[i]; if (Art.RotorByHeading) { int own = -1; SetFrame(rt, rt.transform, Art.Rotor, now * 1500, ref own); } else if (next) rt.sprite = Art.Rotor.Frames[(f + i * 3) % Art.Rotor.Count];
                    Vector2 q = Rot(m, Heading); rt.transform.localPosition = at + new Vector3(q.x, q.y + m.z * Proj.HeightToY, 0); rt.sortingOrder = order + 2; if (_rotorShadows != null) { _rotorShadows[i].sprite = Art.RotorShadow.Frames[f % Art.RotorShadow.Count]; _rotorShadows[i].transform.localPosition = q + Sun * (Height + m.z); _rotorShadows[i].color = new Color(1, 1, 1, 0.6f); }
                }
            }
            // ---- shadow ----
            var shSheet = _hullSheetDeployed && Art.DeployedShadow != null ? Art.DeployedShadow : Art.Shadow;
            if (shSheet != null) { SetFrame(_shadow, _shadowT, shSheet, Heading, ref _shadowFrame); _shadowT.localPosition = Sun * Height; float a = Sinking ? 0 : IsAir ? 0.72f : Mathf.Lerp(1, 0.6f, Height / 2.5f); if (_shadow.color.a != a) _shadow.color = new Color(1, 1, 1, a); float ss = 1 + Height * 0.015f; _shadowT.localScale = new Vector3(ss, ss, 1); } else _shadow.enabled = false;
            TickBlock(); Dress?.Tick(dt, at, order, HitFlash, _hasBlock ? _mpb : null); TickRing(now); TickBar(dt); TickLights(now, order); TickAimLine(); TickTracks(true); TickSmoke(dt, speed);
        }
        bool _hullSheetDeployed; UnitSheet _hullSheet;

        /// <summary>Flash, tint and waterline go through a property block, removed again when idle so the sprite batches.</summary>
        void TickBlock()
        {
            bool ground = !IsAir && Height < 0.3f; float depth = ground && World.I != null ? _wade : 0; bool wet = Def.Move != MoveKind.Hover && (depth > 0.04f || Sinking), marked = MarkedUntil > Time.time, climb = Climbing, stun = Stunned; bool need = HitFlash > 0.01f || wet || marked || climb || stun;
            if (!need) { if (_hasBlock) { _hull.SetPropertyBlock(null); if (_turret != null) _turret.SetPropertyBlock(null); _hasBlock = false; } return; }
            _mpb ??= new MaterialPropertyBlock(); float flash = HitFlash * (SaveSystem.Data.Settings.ReduceFlashes ? 0.25f : 0.62f);
            // Sinking lowers the hull past a fixed waterline rather than fading it out.
            float sink = Sinking ? _sinkT * 0.62f : 0; float line = Pos.y - Def.Radius * 0.74f + depth * Proj.HeightToY * 1.1f; if (Sinking) { line = Pos.y - Def.Radius * 0.55f + Mathf.Min(0.6f, depth) * 0.7f; _hullT.localPosition += new Vector3(0, -sink, 0); if (_turretT != null) _turretT.localPosition += new Vector3(0, -sink, 0); }
            Color flashC = Braced ? new Color(1, 0.85f, 0.55f) : new Color(1, 0.94f, 0.84f), water = World.I != null ? World.I.Ambience.WaterDeep * 0.7f : Palette.Tide;
            Color tint = marked ? new Color(1, 0.66f, 0.16f, 0.42f + 0.2f * Mathf.Sin(Time.time * 9)) : climb ? new Color(0.8f, 0.97f, 1, 0.35f) : stun ? new Color(0.5f, 0.75f, 1, 0.5f + 0.3f * Mathf.Sin(Time.time * 40)) : Color.clear;
            Block(_hull, flash, line, wet ? 1 : 0, Def.Radius, flashC, tint, water); if (_turret != null) Block(_turret, flash, line, Sinking ? 1 : 0, Def.Radius, flashC, tint, water); _hasBlock = true;
        }

        static void Block(SpriteRenderer r, float flash, float line, float wet, float half, Color flashC, Color tint, Color water)
        {
            r.GetPropertyBlock(_mpb); _mpb.SetVector(FxId, new Vector4(flash, line, wet, half)); _mpb.SetColor(FlashId, flashC); _mpb.SetColor(TintId, tint); _mpb.SetColor(WaterId, water); r.SetPropertyBlock(_mpb);
        }

        void TickRing(float now)
        {
            bool on = IsPlayerControlled && SquadController.I != null && SquadController.I.Active == this && !Sinking; if (!on) { if (_ring != null && _ring.enabled) _ring.enabled = false; return; }
            if (_ring == null) { _ring = Proc.Renderer("ring", transform, Proc.Marker, Proc.Unlit, Layers.Decal, 950); }
            _ring.enabled = true; float s = (Def.Radius * 2.75f + 0.5f) * (1 + 0.1f * Mathf.Exp(-6 * Mathf.Max(0, now - _ringSince))); _ring.transform.localScale = new Vector3(s, s, 1); _ring.transform.localRotation = Quaternion.Euler(0, 0, 45 + now * 14); Color c = SaveSystem.Data.Settings.HighContrastMarkers ? new Color(1, 0.95f, 0.2f) : Color.Lerp(Palette.TeamColor(Team), Palette.Salt, 0.18f); c.a = 0.85f; _ring.color = c;
        }
        float _ringSince; internal void PulseRing() => _ringSince = Time.time;

        void TickBar(float dt)
        {
            if (Time.time - LastHitAt < 3.5f || Parent != null) _barShow = 1; else _barShow = Mathf.MoveTowards(_barShow, Team == Team.Halyard && Hp01 < 0.999f && !IsPlayerControlled ? 0.75f : 0, dt * 1.5f); bool on = _barShow > 0.01f && !Def.IsBoss && !Sinking && (Hp01 < 0.999f || Parent != null); if (!on) { if (_barBack != null && _barBack.enabled) _barBack.enabled = _barFill.enabled = false; TickAlert(); return; }
            if (_barBack == null) { _barBack = Proc.Renderer("bar", transform, Proc.Bar, Proc.Unlit, Layers.Overlay, 10); _barFill = Proc.Renderer("fill", transform, Proc.Bar, Proc.Unlit, Layers.Overlay, 11); }
            _barBack.enabled = _barFill.enabled = true; float w = Mathf.Clamp(Def.Radius * 1.5f, 0.9f, 2.6f), h = 1.15f, y = (Height + 0.7f) * Proj.HeightToY + Def.Radius * 1.05f + 0.28f; _barBack.transform.localPosition = new Vector3(0, y, 0); _barBack.transform.localScale = new Vector3(w + 0.09f, h * 1.6f, 1); _barFill.transform.localPosition = new Vector3(-w * 0.5f * (1 - Hp01), y, 0); _barFill.transform.localScale = new Vector3(w * Hp01, h * 0.78f, 1);
            Color f = Team == Team.Authority ? new Color(0.55f, 0.66f, 1) : Hp01 < 0.35f ? new Color(1, 0.36f, 0.2f) : Palette.Foam; f.a = _barShow; _barFill.color = f; _barBack.color = new Color(0.05f, 0.08f, 0.11f, 0.78f * _barShow); TickAlert();
        }
        /// <summary>Stealth read-out over a machine's head: an eye that fills while it is unsure, a bang when it has you.</summary>
        void TickAlert()
        {
            if (Brain == null || Team != Team.Authority) return; bool alert = Brain.Alerted, stealth = Perception.Stealth; if (alert && !_wasAlert && stealth) _alertShow = 1.1f; _wasAlert = alert; if (_alertShow > 0) _alertShow -= Time.deltaTime; bool eye = stealth && !alert && Brain.Suspicion > 0.04f, on = eye || _alertShow > 0; if (!on) { if (_mark != null && _mark.enabled) _mark.enabled = false; return; }
            if (_mark == null) _mark = Proc.Renderer("alert", transform, Proc.Eye, Proc.Unlit, Layers.Overlay, 14); _mark.enabled = true; _mark.sprite = eye ? Proc.Eye : Proc.Bang; float y = (Height + 0.8f) * Proj.HeightToY + Def.Radius + 0.95f; _mark.transform.localPosition = new Vector3(0, y, 0); float k = eye ? 0.65f + 0.25f * Brain.Suspicion : 0.9f + Mathf.Max(0, _alertShow - 0.8f) * 1.8f; _mark.transform.localScale = new Vector3(k, k, 1); _mark.color = eye ? Color.Lerp(new Color(0.95f, 0.9f, 0.8f, 0.8f), new Color(1, 0.7f, 0.2f), Brain.Suspicion) : new Color(1, 0.4f, 0.22f);
        }

        void TickLights(float now, int order)
        {
            float k = World.I != null ? World.I.Ambience.HeadlightIntensity : 0; int hl = Art.Lamps?.Length ?? 0, tl = Art.TurretLamps?.Length ?? 0, n = hl + tl; bool on = k > 0.02f && !Sinking && n > 0;
            if (!on) { if (_lampGlow != null) foreach (var g in _lampGlow) if (g.enabled) g.enabled = false; if (_head != null && _head.enabled) _head.enabled = false; return; }
            if (_lampGlow == null) { _lampGlow = new SpriteRenderer[Mathf.Min(n, 6)]; for (int i = 0; i < _lampGlow.Length; i++) _lampGlow[i] = Proc.Renderer("lamp", _visual, Proc.Glow, Proc.Additive, Layers.Air); }
            Color c = Team == Team.Authority ? new Color(0.78f, 0.88f, 1) : new Color(1, 0.86f, 0.62f);
            for (int i = 0; i < _lampGlow.Length; i++)
            {
                var g = _lampGlow[i]; bool onGun = i >= hl; var l = onGun ? Art.TurretLamps[i - hl] : Art.Lamps[i]; g.enabled = true; Vector2 p = onGun ? Rot(Art.Mount, Heading) + Rot(l, TurretHeading) : Rot(l, Art.Hull.Rigid ? (Mathf.Abs(Mathf.DeltaAngle(Heading, 180)) < 90 ? 180 : 0) : Heading); g.transform.localPosition = new Vector3(p.x, p.y + (l.z + Height + (onGun ? Art.Mount.z : 0)) * Proj.HeightToY, 0); float facing = 0.55f + 0.45f * Mathf.Clamp01(-Forward.y * 0.7f + 0.5f); var gc = Art.LampColors != null && i < Art.LampColors.Length && Art.LampColors[i].a > 0 ? Art.LampColors[i] : c; gc.a = Mathf.Clamp01(k) * 0.85f * facing; g.color = gc; float s = 0.75f + 0.05f * Mathf.Sin(now * 31 + i); g.transform.localScale = new Vector3(s, s, 1);
            }
            if (Def.Move == MoveKind.Static || Def.Id == "notary" && Battle.I != null && Unit.All.Count > 24) return;
            if (_head == null) { var go = new GameObject("headlight"); go.transform.SetParent(transform, false); _head = go.AddComponent<Light2D>(); _head.lightType = Light2D.LightType.Point; _head.pointLightInnerAngle = 26; _head.pointLightOuterAngle = 62; _head.pointLightInnerRadius = 0.6f; _head.falloffIntensity = 0.62f; _head.shadowsEnabled = false; }
            _head.enabled = true; _head.pointLightOuterRadius = IsPlayerControlled ? 13 : IsAir ? 8 : 9.5f; _head.color = c; _head.intensity = k * (IsPlayerControlled ? 1.25f : 0.85f); _head.transform.localPosition = (Vector3)(Forward * Def.Radius * 0.75f); _head.transform.localRotation = Quaternion.Euler(0, 0, Heading - 90);
        }

        void TickAimLine()
        {
            bool on = AimLine > 0 && Primary != null; if (!on) { if (_aimLine != null && _aimLine.enabled) _aimLine.enabled = false; return; }
            if (_aimLine == null) _aimLine = Proc.Renderer("aim", transform, Proc.Make("aimline", 128, 4, 128, (x, y) => new Color(1, 1, 1, Mathf.Clamp01((x + 0.5f) * 14) * Mathf.Clamp01((0.5f - x) * 3))), Proc.Additive, Layers.Fx, 0);
            float k = 1 - AimLine / AimLineTime; var m = Muzzle(false, 0); Vector2 dir = Proj.Dir(GunHeading); float len = Mathf.Min(PrimaryRange, Control.HasAim ? Vector2.Distance(Control.AimPoint, m) + 1.5f : 8); _aimLine.enabled = true; Vector2 mid = (Vector2)m + dir * len * 0.5f; _aimLine.transform.position = Proj.Lift(mid, m.z * 0.6f); _aimLine.transform.rotation = Quaternion.Euler(0, 0, GunHeading); _aimLine.transform.localScale = new Vector3(len, Mathf.Lerp(3.2f, 1.1f, k), 1); _aimLine.color = new Color(1, 0.32f, 0.2f, Mathf.Lerp(0.12f, 0.75f, k * k));
        }

        void TickTracks(bool visible)
        {
            if (IsAir || Def.Move == MoveKind.Static || Sinking || Height > 0.3f) return; float gap = Def.Move == MoveKind.Hover ? 1.1f : 0.8f; Vector2 d = Pos - _lastTrack; if (d.sqrMagnitude < gap * gap) return; if (d.sqrMagnitude > 16 || !visible) { _lastTrack = Pos; return; }
            float h = Proj.Heading(d); Vector2 mid = _lastTrack + d * 0.5f; _lastTrack = Pos; if (_wade > 0.04f) { Fx.Decal("wake", Pos - Forward * Def.Radius * 0.6f, h, Def.Radius, 1.6f); return; }
            if (Def.Move == MoveKind.Hover) return; var s = World.I != null ? World.I.Map.SurfaceAt(Pos) : Surface.Silt; float life = s == Surface.Road || s == Surface.Deck || s == Surface.Rock ? 0 : s == Surface.Salt ? 14 : 22; if (life > 0) Fx.Decal(Def.Move == MoveKind.Tracked ? "tracks" : "tyres", mid, h, Def.Radius, life);
        }
        void TickSmoke(float dt, float speed)
        {
            if (Hp01 < 0.4f && !Def.IsBoss && !Sinking) { _smokeT -= dt; if (_smokeT <= 0) { _smokeT = Mathf.Lerp(0.07f, 0.24f, Hp01 / 0.4f); Fx.Play(Hp01 < 0.2f && Random.value < 0.3f ? "damage_fire" : "damage_smoke", Pos - Forward * Def.Radius * 0.35f, 0, Mathf.Clamp(Def.Radius, 0.6f, 1.6f), Height + 0.9f); } }
            if (IsAir || Sinking) { if (IsAir && World.I != null && Height < 5) { _dustT -= dt; if (_dustT <= 0 && Def.Radius > 0.8f) { _dustT = 0.22f; Fx.Play(World.I.Map.DepthAt(Pos) > 0.1f ? "wash_water" : "wash_dust", Pos + Random.insideUnitCircle, Random.value * 360, 1); } } return; }
            _dustT -= dt; float slip = Mathf.Abs(SideSlip); bool hover = Def.Move == MoveKind.Hover; if (_dustT > 0 || speed < 2.2f && slip < 1.2f && !(hover && _wade > 0)) return; var s = World.I != null ? World.I.Map.SurfaceAt(Pos) : Surface.Silt; float k = Mathf.Clamp01(speed / Mathf.Max(1, Def.Speed)); _dustT = Mathf.Lerp(0.2f, 0.07f, k);
            if (_wade > 0.04f) { Fx.Play(hover ? "spray" : "splash_small", Pos - Velocity.normalized * Def.Radius * 0.8f + Random.insideUnitCircle * 0.5f, Heading + 180, 0.6f + 0.5f * k); return; }
            if (s == Surface.Rock || s == Surface.Deck) return; Vector2 side = new Vector2(-Forward.y, Forward.x) * Def.Radius * 0.6f * (Random.value < 0.5f ? -1 : 1); Fx.Play(slip > 2.4f ? "dust_skid" : "dust", Pos - Forward * (Def.Radius + 0.1f) * Mathf.Sign(Vector2.Dot(Velocity, Forward) + 0.01f) + side, Proj.Heading(-Velocity), (s == Surface.Road ? 0.5f : 1) * (0.5f + 0.5f * k) * Mathf.Clamp(Def.Radius, 0.7f, 1.3f));
        }
    }
}
