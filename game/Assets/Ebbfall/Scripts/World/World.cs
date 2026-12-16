using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Ebbfall
{
    /// <summary>The live battlefield. Owns the map, terrain and water rendering, props, nav and weather. One per mission.</summary>
    public partial class World : MonoBehaviour
    {
        public static World I { get; private set; }
        public MapData Map { get; private set; }
        public NavGrid Nav { get; private set; }
        public Ambience Ambience { get; private set; }
        public Transform PropRoot { get; private set; }
        public float WaterLevel => Map.WaterLevel;
        public bool WaterMoving { get; private set; }

        public static World Create(MapData map, Ambience ambience)
        {
            var go = new GameObject("World"); var w = go.AddComponent<World>(); I = w;
            w.Map = map; w.Ambience = ambience.Clone();
            w.PropRoot = new GameObject("Props").transform; w.PropRoot.SetParent(go.transform, false);
            w.Nav = new NavGrid(map);
            w.BuildVisuals();
            foreach (var p in map.Props) w.SpawnProp(p.Id, p.Pos, p.Rot, p.Tag, p.Variant);
            w.Nav.Rebuild();
            w.ApplyAmbience(w.Ambience);
            return w;
        }
        void OnDestroy() { DisposeVisuals(); if (I == this) I = null; }

        public MapZone Zone(string name) => Map.Zones[name];
        public Vector2 Point(string name) => Map.Points[name];
        public Vector2[] Path(string name) => Map.Paths[name];
        public bool IsPassable(Vector2 p, MoveKind kind) => Map.CellPassable(Mathf.FloorToInt(p.x), Mathf.FloorToInt(p.y), kind);

        /// <summary>Move the sea to a new level over time. Nav, shorelines and drowning all follow it.</summary>
        public Coroutine RaiseWater(float to, float seconds) => StartCoroutine(RaiseRoutine(to, seconds));
        IEnumerator RaiseRoutine(float to, float seconds)
        {
            float from = Map.WaterLevel, t = 0, nextNav = 0; WaterMoving = true;
            while (t < seconds)
            {
                t += Time.deltaTime; SetWater(Mathf.Lerp(from, to, t / seconds));
                if (t > nextNav) { Nav.Rebuild(); nextNav = t + 1.0f; }
                yield return null;
            }
            SetWater(to); Nav.Rebuild(); WaterMoving = false;
        }
        public void SetWater(float level) { Map.WaterLevel = level; OnWaterChanged(); }

        public Coroutine FadeAmbience(Ambience to, float seconds) => StartCoroutine(FadeRoutine(to, seconds));
        IEnumerator FadeRoutine(Ambience to, float seconds)
        {
            var from = Ambience.Clone();
            for (float t = 0; t < seconds; t += Time.deltaTime) { Ambience = Ebbfall.Ambience.Lerp(from, to, t / seconds); ApplyAmbience(Ambience); yield return null; }
            Ambience = to.Clone(); ApplyAmbience(Ambience);
        }

        // Implemented by the world-rendering module (World.Visuals.cs) and prop module (World.Props.cs).
        partial void BuildVisuals();
        partial void OnWaterChanged();
        partial void ApplyAmbience(Ambience a);
    }
}
