using UnityEngine;

namespace Ebbfall
{
    /// <summary>Per-frame heartbeat for AudioDirector. Created on first use and kept for the life of the app.</summary>
    [DefaultExecutionOrder(500)]
    sealed class AudioRunner : MonoBehaviour
    {
        void Update() => AudioDirector.Tick(Time.captureDeltaTime > 0 ? Time.captureDeltaTime : Mathf.Min(Time.unscaledDeltaTime, .1f));
    }

    public static partial class AudioDirector
    {
        static AudioRunner _runner; static AudioListener _listener; static CameraRig _rigSeen; static bool _quitting;
        /// <summary>Headless test runs stay silent on the machine that runs them unless they are being recorded.</summary>
        internal static bool Muted;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            _quitting = false; Application.quitting += () => _quitting = true; if (!EnsureRunner()) return;
#if !UNITY_WEBGL || UNITY_EDITOR
            AudioSelfTest.TryStart(_listener.gameObject);
#endif
        }

        static bool EnsureRunner()
        {
            if (_runner != null) return true;
            if (_quitting || !Application.isPlaying) return false;
            var go = new GameObject("Audio"); Object.DontDestroyOnLoad(go); _runner = go.AddComponent<AudioRunner>();
            Muted = Application.isBatchMode;
            var ear = new GameObject("Ear"); ear.transform.SetParent(go.transform, false); _listener = ear.AddComponent<AudioListener>(); TakeListener();
            _pool = new Channel[PoolSize]; for (int i = 0; i < PoolSize; i++) _pool[i] = new Channel { Src = Source(go, 128) };
            _slots = new EngineSlot[EngineVoices]; for (int i = 0; i < EngineVoices; i++) _slots[i] = new EngineSlot { Src = Source(go, 140) };
            for (int i = 0; i < 2; i++) _decks[i] = new Deck { Calm = Source(go, 0), Combat = Source(go, 0) };
            for (int i = 0; i < _beds.Length; i++) _beds[i] = new Bed { Src = Source(go, 10) };
            _voice = Source(go, 5); _squelch = Source(go, 5);
            _engines.Clear(); foreach (var u in Unit.All) AttachEngine(u);
            Hook(); _runner.StartCoroutine(Prewarm()); return true;
        }
        static AudioSource Source(GameObject go, int priority)
        {
            var s = go.AddComponent<AudioSource>(); s.playOnAwake = false; s.spatialBlend = 0; s.dopplerLevel = 0; s.priority = priority; s.bypassReverbZones = true; return s;
        }

        /// <summary>Menus have no camera rig, so hearing lives here; the rig's own listener is switched off to avoid having two.</summary>
        static void TakeListener()
        {
            _rigSeen = CameraRig.I; if (_rigSeen == null) return;
            if (_rigSeen.TryGetComponent<AudioListener>(out var l)) l.enabled = false;
        }

        /// <summary>Slider position to gain: halfway should sound like half.</summary>
        static float Curve(float v) => v <= 0 ? 0 : Mathf.Pow(Mathf.Clamp01(v), 1.6f);

        /// <summary>Seconds of audio housekeeping so far. Runs through pauses, steps with the capture rate in recorded runs, and does not jump after a hitch.</summary>
        static float Clock;

        internal static void Tick(float dt)
        {
            Clock += dt;
            if (CameraRig.I != _rigSeen) TakeListener();
            var set = SaveSystem.Data.Settings;
            float master = Muted ? 0 : Curve(set.Master); if (Mathf.Abs(AudioListener.volume - master) > .001f) AudioListener.volume = master;
            TickRadio(dt);
            float sfx = Curve(set.Sfx); _uiBus = sfx; _sfxBus = sfx * Mathf.Lerp(1, .78f, _duck);
            TickPool(); TickEngines(dt); TickMusic(dt); TickAmbience(dt); TickReload();
        }
    }
}
