"""
Small stencilled pictures of what a control does: rockets, dash, shield, orders... for the touch buttons and the list of buttons.
    uv run --with numpy --with pillow python art-src/ui-sea/deeds.py game/Assets/Ebbfall/Resources/UI/Controls
Writes deeds.png and deeds.json. Every picture is cut like a stencil (bridges between the parts), painted in the interface's cream on its own dark stain.
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]; CELL, K, COLS = 160, 4, 8; N = CELL * K
def P(*xy): return [(x / 100 * N, y / 100 * N) for x, y in xy]

class Pic:
    def __init__(self): self.im = Image.new("L", (N, N), 0); self.d = ImageDraw.Draw(self.im)
    def poly(self, *xy, on=255): self.d.polygon(P(*xy), fill=on); return self
    def disc(self, x, y, r, on=255): self.d.ellipse(P((x - r, y - r), (x + r, y + r)), fill=on); return self
    def box(self, x0, y0, x1, y1, on=255): self.d.rectangle(P((x0, y0), (x1, y1)), fill=on); return self
    def arc(self, x, y, r, a, b, w, on=255): self.d.arc(P((x - r, y - r), (x + r, y + r)), a, b, fill=on, width=int(w / 100 * N)); return self
    def line(self, *xy, w=6, on=255): self.d.line(P(*xy), fill=on, width=int(w / 100 * N), joint="curve"); return self
    def turn(self, deg): self.im = self.im.rotate(deg, Image.BICUBIC, center=(N / 2, N / 2)); self.d = ImageDraw.Draw(self.im); return self

def rocket(p, x, s=1.0):
    q = lambda u, v: (x + u * s, 50 + v * s)
    p.poly(q(0, -36), q(6.5, -23), q(6.5, -19), q(-6.5, -19), q(-6.5, -23)).poly(q(-6.5, -16), q(6.5, -16), q(6.5, 14), q(-6.5, 14)).poly(q(-9.5, 2), q(-9.5, 20), q(-16, 24), q(-16, 13)).poly(q(9.5, 2), q(9.5, 20), q(16, 24), q(16, 13)).poly(q(-5, 18), q(5, 18), q(0, 38)); return p
def rockets(): p = Pic(); rocket(p, 30); rocket(p, 69); return p.turn(-35)
def bullets():
    p = Pic()
    for x in (26, 50, 74): p.poly((x - 8, 40), (x - 7, 28), (x, 15), (x + 7, 28), (x + 8, 40)).box(x - 8, 44, x + 8, 76).box(x - 9.5, 80, x + 9.5, 86)
    return p.turn(-22)
def flak():
    p = Pic()
    for i in range(8): a = i * math.pi / 4 + 0.2; c, s = math.cos(a), math.sin(a); r = 43 if i % 2 == 0 else 34; p.poly((50 + c * 17 - s * 7, 50 + s * 17 + c * 7), (50 + c * r, 50 + s * r), (50 + c * 17 + s * 7, 50 + s * 17 - c * 7))
    return p.disc(50, 50, 11)
def smoke():
    p = Pic(); p.disc(34, 42, 17).disc(56, 34, 20).disc(71, 50, 16).disc(50, 54, 16).box(26, 50, 78, 62)
    p.arc(46, 40, 10, 190, 330, 4, 0).arc(66, 50, 9, 180, 320, 4, 0); p.line((22, 72), (58, 72), w=6).line((38, 84), (80, 84), w=6); return p
def mine():
    p = Pic()
    for i in range(8): a = i * math.pi / 4; c, s = math.cos(a), math.sin(a); p.line((50 + c * 28, 50 + s * 28), (50 + c * 42, 50 + s * 42), w=8)
    return p.disc(50, 50, 26).disc(50, 50, 12, 0).disc(50, 50, 6)
def bomb(): p = Pic(); p.disc(50, 58, 19).poly((31, 58), (69, 58), (50, 90)).box(28, 48, 72, 51.5, 0).poly((38, 36), (62, 36), (58, 44), (42, 44)).poly((28, 10), (46, 22), (46, 33), (34, 33)).poly((72, 10), (54, 22), (54, 33), (66, 33)); return p
def dash():
    p = Pic()
    for x in (44, 66): p.poly((x - 12, 18), (x + 2, 18), (x + 26, 50), (x + 2, 82), (x - 12, 82), (x + 12, 50))
    return p.line((8, 34), (32, 34), w=6.5).line((4, 50), (40, 50), w=6.5).line((8, 66), (32, 66), w=6.5)
def shield(): p = Pic(); p.poly((50, 8), (84, 20), (84, 48), (74, 72), (50, 92), (26, 72), (16, 48), (16, 20)); p.box(47.5, 0, 52.5, 100, 0).box(10, 44, 90, 49, 0); return p
def skip(): p = Pic(); p.arc(43, 62, 34, 180, 338, 9); p.poly((60, 56), (93, 52), (82, 84)).line((6, 84), (24, 84), w=7).poly((36, 88), (43, 70), (50, 88)).line((62, 92), (94, 92), w=6); return p
def dig():
    p = Pic(); p.poly((42, 8), (58, 8), (58, 34), (74, 34), (50, 60), (26, 34), (42, 34)); p.line((8, 66), (26, 66), w=7).line((74, 66), (92, 66), w=7).poly((24, 70), (34, 70), (42, 84), (58, 84), (66, 70), (76, 70), (62, 93), (38, 93)); return p
def weld():
    p = Pic(); p.poly((62, 6), (74, 12), (44, 52), (34, 46)).poly((31, 50), (42, 57), (36, 64), (29, 60))
    for a, r in ((20, 30), (62, 26), (105, 30), (150, 26), (195, 24)): t = math.radians(a); c, s = math.cos(t), math.sin(t); p.line((32 + c * 13, 70 + s * 13), (32 + c * r, 70 + s * r), w=6)
    p.box(66, 60, 78, 92).box(54, 70, 90, 82); return p
def climb():
    p = Pic(); p.poly((50, 8), (80, 40), (61, 40), (61, 62), (39, 62), (39, 40), (20, 40)); p.arc(28, 76, 10, 160, 400, 5.5).arc(50, 84, 9, 160, 400, 5.5).arc(72, 76, 10, 160, 400, 5.5); return p
def shell(): p = Pic(); p.poly((34, 38), (36, 24), (50, 6), (64, 24), (66, 38)).box(34, 42, 66, 74).box(30, 78, 70, 84).box(30, 87, 70, 92); return p.turn(-24)
def orders():
    p = Pic(); p.disc(50, 24, 8.5).poly((42, 36), (58, 36), (57, 64), (43, 64)).poly((43, 67), (49, 67), (48, 92), (39, 92)).poly((51, 67), (57, 67), (61, 92), (52, 92))
    p.line((40, 40), (20, 26), w=6).line((60, 40), (80, 54), w=6); p.poly((19, 4), (35, 14), (24, 31), (8, 21)).poly((78, 46), (94, 56), (84, 73), (68, 62)); return p
def swap():
    p = Pic(); p.arc(50, 50, 33, 200, 330, 10).arc(50, 50, 33, 20, 150, 10); p.poly((66, 34), (94, 34), (84, 60)).poly((34, 66), (6, 66), (16, 40)); return p
def wheel(): p = Pic(); p.arc(50, 50, 40, 0, 360, 10).disc(50, 50, 11); p.line((12, 50), (36, 50), w=9).line((64, 50), (88, 50), w=9).line((50, 64), (50, 88), w=9); return p
def sight():
    p = Pic(); p.arc(50, 50, 32, 12, 78, 7).arc(50, 50, 32, 102, 168, 7).arc(50, 50, 32, 192, 258, 7).arc(50, 50, 32, 282, 348, 7).disc(50, 50, 6)
    return p.line((50, 6), (50, 32), w=7).line((50, 68), (50, 94), w=7).line((6, 50), (32, 50), w=7).line((68, 50), (94, 50), w=7)

PICS = [("rocket_pair", rockets), ("coax_mg", bullets), ("flak_burst", flak), ("smoke_shell", smoke), ("mine_layer", mine), ("bomb_stick", bomb), ("deck_gun", shell), ("order", orders),
        ("dash", dash), ("brace", shield), ("skip", skip), ("dig_in", dig), ("weld", weld), ("updraft", climb), ("swap", swap), ("drive", wheel), ("aim", sight)]

def noise(n, step, rng): a = rng.random((n // step + 3, n // step + 3)); return np.asarray(Image.fromarray((a * 255).astype("uint8")).resize((n, n), Image.BICUBIC)).astype(float) / 255
rows = -(-len(PICS) // COLS); sheet = np.zeros((rows * CELL, COLS * CELL, 4)); cells = []; rng = np.random.default_rng(7)
for i, (name, make) in enumerate(PICS):
    # Drawn into the middle 76 percent, so the stain has room; the edge is roughened a little, as paint through a worn stencil is.
    m = make().im; s = int(N * 0.76); face = Image.new("L", (N, N), 0); face.paste(m.resize((s, s), Image.LANCZOS), ((N - s) // 2, (N - s) // 2))
    soft = np.asarray(face.filter(ImageFilter.GaussianBlur(3.2))).astype(float) / 255; rough = soft + (noise(N, 9, rng) - 0.5) * 0.30 + (noise(N, 34, rng) - 0.5) * 0.12; ink = np.clip((rough - 0.5) * 9 + 0.5, 0, 1)
    worn = np.clip((noise(N, 14, rng) * 0.6 + noise(N, 50, rng) * 0.4 - 0.20) * 12, 0, 1); ink *= 0.5 + 0.5 * worn
    wide = np.asarray(face.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(9))).astype(float) / 255; far = np.asarray(face.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(26))).astype(float) / 255; bed = np.clip(np.maximum(wide * 1.35, far * 0.85), 0, 0.94)
    small = lambda a: np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).resize((CELL, CELL), Image.LANCZOS)).astype(float) / 255
    f, b = small(ink), small(bed); a = f + b * (1 - f); tone = 0.93 + 0.07 * small(noise(N, 40, rng)); cream = np.array([1.0, 0.957, 0.855]); y, x = i // COLS * CELL, i % COLS * CELL
    sheet[y:y + CELL, x:x + CELL, :3] = (cream * (f * tone)[..., None] + np.array([0.055, 0.05, 0.045]) * (b * (1 - f))[..., None]) / np.maximum(a, 1e-4)[..., None]; sheet[y:y + CELL, x:x + CELL, 3] = a; cells.append(dict(id="do_" + name, x=x, y=y, w=CELL, h=CELL))
Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype("uint8"), "RGBA").save(OUT + "/deeds.png", optimize=True)
json.dump(dict(width=COLS * CELL, height=rows * CELL, cells=cells), open(OUT + "/deeds.json", "w"), indent=1)
