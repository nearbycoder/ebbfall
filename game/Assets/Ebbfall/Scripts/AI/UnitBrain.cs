using UnityEngine;

namespace Ebbfall
{
    /// <summary>What a unit has been told to do. Brains interpret orders according to their archetype.</summary>
    public enum OrderKind { Idle, Guard, MoveTo, AttackMove, FollowPath, Escort, Attack, Retreat, Patrol }

    public class Order
    {
        public OrderKind Kind; public Vector2 Point; public Vector2[] Path; public Unit Target; public float Radius = 4; public bool Loop;
        public static Order Guard(Vector2 p, float radius = 14) => new Order { Kind = OrderKind.Guard, Point = p, Radius = radius };
        public static Order MoveTo(Vector2 p) => new Order { Kind = OrderKind.MoveTo, Point = p };
        public static Order AttackMove(Vector2 p) => new Order { Kind = OrderKind.AttackMove, Point = p };
        public static Order FollowPath(Vector2[] path, bool loop = false) => new Order { Kind = OrderKind.FollowPath, Path = path, Loop = loop };
        public static Order Patrol(params Vector2[] path) => new Order { Kind = OrderKind.Patrol, Path = path, Loop = true };
        public static Order Escort(Unit u, float radius = 6) => new Order { Kind = OrderKind.Escort, Target = u, Radius = radius };
        public static Order Attack(Unit u) => new Order { Kind = OrderKind.Attack, Target = u };
        public static Order Retreat(Vector2 p) => new Order { Kind = OrderKind.Retreat, Point = p };
    }

    /// <summary>Drives one unit by writing Unit.Control. Subclassed per archetype.</summary>
    public class UnitBrain : MonoBehaviour
    {
        public Unit Unit; public Order Order = new Order { Kind = OrderKind.Idle };
        /// <summary>Current hostile this brain is fighting, if any.</summary>
        public Unit Target;
        /// <summary>0..1. Stealth: how close this unit is to noticing the player. 1 = alerted.</summary>
        public float Suspicion;
        public bool Alerted;
        public bool Arrived;                 // reached the end of MoveTo / FollowPath
        public virtual void SetOrder(Order o) { Order = o; Arrived = false; }
    }
}
