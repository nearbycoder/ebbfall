using UnityEngine;

namespace Ebbfall
{
    public partial class Unit
    {
        float ModifyIncoming(DamageInfo d) => d.Amount;
        partial void OnSpawned() { }
        partial void OnKilled(DamageInfo d) { Destroy(gameObject); }
    }
}
