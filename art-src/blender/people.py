"""People on foot, at the same scale as the crews in the rigs: evacuees, the stranded garrison, Jory, Stroud.

One sheet, Resources/Art/FX/people.png (+ people_shadow.png at half size). 80 px cells. Rows: 8 headings, 45 degrees apart, counter-clockwise from east, top row first.
Columns: 6 frames for each look: walk 0-3, stand, wave. Order of the looks is LOOKS below; Kit.People.cs reads the same order.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gritkit import *

CELL, FRAMES, HEADS = 1.25, 6, 8; HIP = 0.40
def leg(g, sd, ph, m, boot='leather', stand=False):
    """One leg in stride. ph: phase of the cycle in degrees."""
    a = D(ph); fx = 0.0 if stand else 0.135 * math.cos(a); up = 0.0 if stand else 0.075 * max(0.0, -math.sin(a)); y = sd * 0.050; kx = fx * 0.5 + 0.035 + up * 0.5; kz = -HIP * 0.48 + up * 0.5
    limb([(0, y * 0.9, 0.02), (kx * 0.6, y, kz * 0.5), (kx, y, kz), ((kx + fx) / 2 - 0.004, y, (kz - HIP + up) / 2), (fx, y, -HIP + 0.045 + up)], 0.050, 0.030, m, g, 4)
    tag(box((0.098, 0.046, 0.040), (fx + 0.022, y, -HIP + 0.020 + up), cloth(boot), g, rot=(0, 0 if stand else (14 if up > 0.02 else -8 * math.cos(a)), 0), bevel=0.011), True); limb([(fx, y, -HIP + 0.03 + up), (fx + 0.004, y, -HIP + 0.14 + up)], 0.036, 0.040, cloth(boot), g, 2)
def hem(g, coat, n, seed, flare=1.0): shell([(-0.20 - 0.02 * n, 0.0, 0.098 * flare, 0.112 * flare), (-0.11, 0.0, 0.088, 0.104), (-0.02, 0, 0.074, 0.092), (0.03, 0, 0.071, 0.089)], cloth(coat), g, wr=0.014, seed=seed)

def bundle(g): sack((0.140, 0.0, 0.100), (0.17, 0.22, 0.15), g, cloth('bone'), (0, 0, 20), 1, seed=3)
def baby(g): tag(ball(0.060, (0.115, 0.01, 0.125), cloth('canvas'), g, scale=(0.78, 1.6, 0.74), n=16), True); tag(ball(0.028, (0.115, 0.090, 0.145), skin(0), g, n=12), True)
def lamp(g): rod([(0.135, -0.105, 0.085), (0.137, -0.108, -0.02)], 0.004, M.steel, g); lantern((0.137, -0.108, -0.135), g, r=0.036)
def pack(g): roll((-0.115, -0.11, 0.185), (-0.115, 0.11, 0.185), 0.036, g, cloth('green')); sack((-0.125, 0, 0.085), (0.12, 0.17, 0.19), g, cloth('canvas'), (0, 84, 0), 1, seed=8)
def suit(g): case((0.20, 0.065, 0.15), (0.02, 0.175, -0.22), g, M.leather, (0, 0, 2)); rod([(0.02, 0.175, -0.07), (0.05, 0.15, 0.02)], 0.005, M.rope, g)
def basket(g): slatbox((0.17, 0.22, 0.10), (0.150, 0, 0.030), g); tag(ball(0.05, (0.15, 0.04, 0.125), cloth('brick'), g, scale=(1, 1, 0.6), n=10), True); tag(ball(0.045, (0.15, -0.05, 0.125), cloth('green'), g, scale=(1, 1, 0.6), n=10), True)

def person_(look, frame_, parent):
    """Build one figure, feet on the ground at the origin, facing +X."""
    RNG.seed(look * 31 + 5); walk = frame_ < 4; ph = frame_ * 90 + 30; bob = 0.012 * math.sin(D(ph * 2)) if walk else 0; g = root('p'); g.parent = parent; e = root('hip'); e.parent = g; e.location = (0, 0, HIP + bob); lean = 5 if walk else 0; wave = frame_ == 5
    def body(coat, hat, pose, sk, hair, legs, hold=None, boots='leather', skirt=1.0, scale=1.0):
        e.scale = (scale,) * 3; e.location.z = HIP * scale + bob
        human((0, 0, 0), e, coat, hat, 0, 'wave' if wave else pose, sk, 1.0, lean, None, hair, hold=None if wave else hold, look_=0 if walk else RNG.uniform(-16, 16))
        for sd in (-1, 1): leg(e, sd, ph + (0 if sd < 0 else 180), cloth(legs), boots, not walk)
        hem(e, coat, frame_ % 2, look * 7.0 + frame_, skirt)
    if look == 0: body('yellow', ('hood', 'yellow'), 'hold', 0, 'brown', 'navy', bundle, 'black')
    elif look == 1: body('blue', ('wool', 'brick'), 'hatch', 1, 'black', 'grey', lamp); pack(e)
    elif look == 2:
        body('plum', ('shawl', 'bone'), 'hold', 2, 'grey', 'black', baby, 'black', 1.28)
    elif look == 3: body('canvas', ('brim', 'brown'), 'hatch', 3, 'grey', 'brown', None, 'leather', 1.05); suit(e)
    elif look == 4: body('brick', ('bun', None), 'hold', 1, 'black', 'navy', basket, 'brown', 1.2)
    elif look == 5: body('ochre', ('cap', 'black'), 'hatch', 0, 'brown', 'green', lamp, 'black', 1.0, 0.70)           # a child, trusted with the lamp
    elif look == 6: body('navy', ('helmet', 'grey'), 'hatch', 2, 'black', 'navy', None, 'black', 0.9)                   # Authority crewman
    elif look == 7: body('green', ('hair', None), 'hatch', 2, 'fair', 'grey', None, 'black', 0.95)                      # Jory
    elif look == 8: body('navy', ('cap', 'navy'), 'lap', 0, 'grey', 'black', None, 'black', 1.25)                       # Stroud, long coat
    return g
LOOKS = 9
def expose(a, gain=1.75):
    """Small dark figures vanish on wet ground: lift the cloth the way an eye does, and keep the lamp from burning out."""
    c = a[..., :3] * gain; return np.dstack([np.where(c < 0.7, c, 0.7 + (1 - np.exp(-(c - 0.7) / 0.3)) * 0.3), a[..., 3]]).astype(np.float32)

def sheet():
    s = bpy.context.scene; cols = LOOKS * FRAMES; W, H = cols * CELL, HEADS * CELL; inst = []; src = []; lift = 0.26
    for l in range(LOOKS):
        for f in range(FRAMES):
            holder = root(f'h{l}_{f}'); g = person_(l, f, holder); col = bpy.data.collections.new(f'c{l}_{f}'); mem = [holder] + list(holder.children_recursive)
            for o in mem:
                for c in list(o.users_collection): c.objects.unlink(o)
                col.objects.link(o)
            src.append(col)
            for h in range(HEADS):
                e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = ((l * FRAMES + f + 0.5) * CELL - W / 2, H / 2 - (h + 0.5) * CELL, 0); e.rotation_euler = (0, 0, h * math.pi / 4); s.collection.objects.link(e); inst.append(e)
    d = os.path.join(k.ART, 'FX'); ss = 3; k.frame(W, H, lift=lift, ppu=k.PPU * ss); a = k.bleed(expose(k.downscale(k._render(), ss))); k.save_png(a, d + '/people.png')
    ms = [o for c in src for o in c.objects if o.type in {'MESH', 'CURVE'}]; sh = k.shadow_pass(ms); k.save_png(k.downscale(sh, ss * 2), d + '/people_shadow.png')

if __name__ == '__main__':
    k.reset(samples=40, sun=4.3); a = k.args()
    if a and a[0] == 'look':
        for i in range(LOOKS):
            for f in (1, 5): g = person_(i, f, None); g.location = (-5 + i * 1.2, 0.7 if f == 1 else -0.7, 0); g.rotation_euler = (0, 0, D(-60))
        k.frame(11.5, 3.2, lift=0.25, ppu=160); p = k._render(); bg = np.array([0.5, 0.46, 0.4], np.float32); b = p[..., :3] * p[..., 3:4] + bg * (1 - p[..., 3:4]); k.save_png(np.dstack([b, np.ones(b.shape[:2], np.float32)]), a[1])
    else: sheet()
