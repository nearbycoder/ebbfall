#!/usr/bin/env python3
"""Ebbfall interface icons: white stencils on transparent, 128 px.

Two weights only: H (heavy, 12) and L (light, 6). White is ink, black is cut away, so every bridge and gap is
authored in the drawing. A 6 px cut is a little over one pixel at the smallest HUD size (24 px).
The drawings are then worn (wear.py): the edge of hand-cut card, flaked gaps, scratches, thin paint. White stays white,
only the coverage changes, so the interface can still tint them. Glyphs with fine detail are worn less.
usage: build_icons.py [--sheet path] [--out folder] [--clean]
"""
import math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "portraits"))
import printkit as pk
sys.path.insert(0, HERE)
import wear
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "png")   # the game draws its marks itself and no longer ships these
H, L = 12, 6
def P(d, f="#fff", **k): return f'<path d="{d}" fill="{f}"{ats(k)}/>'
def S(d, w=H, c="#fff", cap="butt", join="miter", **k): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="{join}"{ats(k)}/>'
def R(x, y, w, h, r=2, f="#fff", **k): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}"{ats(k)}/>'
def C(x, y, r, f="#fff"): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}"/>'
def O(x, y, r, w=H, c="#fff"): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{c}" stroke-width="{w}"/>'
def G(s, t): return f'<g transform="{t}">{s}</g>'
def ats(k): return "".join(f' {a.replace("_", "-")}="{v}"' for a, v in k.items())
K = "#000"
def cut(d, w=L, **k): return S(d, w, K, **k)
def pol(cx, cy, r, a): return cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
def arc(cx, cy, r, a0, a1, w=H, c="#fff", cap="butt"):
    x0, y0 = pol(cx, cy, r, a0); x1, y1 = pol(cx, cy, r, a1)
    return S(f"M{x0:.2f} {y0:.2f}A{r} {r} 0 {int(abs(a1 - a0) > 180)} {int(a1 > a0)} {x1:.2f} {y1:.2f}", w, c, cap)
def gear(cx, cy, r, n, tooth, w, hole, off=0):
    s = C(cx, cy, r)
    for i in range(n): s += G(R(cx - w / 2, cy - r - tooth, w, tooth + 8, 2), f"rotate({off + i * 360 / n} {cx} {cy})")
    return s + C(cx, cy, hole, K)
def poly(cx, cy, r, n, off=0): return "M" + "L".join("%.2f %.2f" % pol(cx, cy, r, off + i * 360 / n) for i in range(n)) + "Z"

BELL = "M64 14C45 14 40 30 38 48C36 66 31 76 20 86V96H108V86C97 76 92 66 90 48C88 30 83 14 64 14Z"
DIAMOND = "M64 8L120 64L64 120L8 64Z"
SHIELD = "M64 10L112 24V62C112 90 92 108 64 120C36 108 16 90 16 62V24Z"
def sup(a): return f'<g transform="{a}">'

I = {}
# ---- rigs, seen from above, nose up
I["rig_kestrel"] = (R(14, 22, 20, 32, 5) + R(94, 22, 20, 32, 5) + R(14, 78, 20, 34, 5) + R(94, 78, 20, 34, 5)
    + S("M34 38H94M34 95H94", 8) + cut("M40 20V120M88 20V120", 5) + P("M50 22H78L84 60L88 104L76 118H52L40 104L44 60Z")
    + R(51, 4, 8, 34, 2) + R(69, 4, 8, 34, 2) + cut("M50 62H78L81 84H47Z") + cut("M64 88V118", L))
I["rig_bulwark"] = (R(8, 22, 26, 98, 5) + R(94, 22, 26, 98, 5) + cut("M8 40H34M8 56H34M8 72H34M8 88H34M8 104H34M94 40H120M94 56H120M94 72H120M94 88H120M94 104H120", 5)
    + P("M40 34L50 26H78L88 34V108L80 116H48L40 108Z") + O(64, 74, 23, L, K) + R(57, 3, 14, 58, 2) + cut("M54 4V48M74 4V48", L) + R(54, 3, 20, 13, 2))
I["rig_sandpiper"] = (P("M64 4C92 4 108 24 110 50L112 98C112 114 98 122 64 122C30 122 16 114 16 98L18 50C20 24 36 4 64 4Z")
    + S("M64 16C84 16 96 30 98 52L100 94C100 104 90 110 64 110C38 110 28 104 28 94L30 52C32 30 44 16 64 16Z", L, K) + C(46, 88, 15, K) + C(82, 88, 15, K) + S("M46 76V100M34 88H58M82 76V100M70 88H94", 7) + P("M64 28L78 46V62H50V46Z", K) + P("M64 37L71 48V56H57V48Z"))
I["rig_anvil"] = (R(16, 14, 16, 26, 4) + R(96, 14, 16, 26, 4) + R(16, 56, 16, 24, 4) + R(96, 56, 16, 24, 4) + R(16, 86, 16, 24, 4) + R(96, 86, 16, 24, 4)
    + P("M44 6H84L90 14V40H38V14Z") + cut("M46 24H82", 7) + P("M38 47H90V118H38Z") + O(64, 86, 20, L, K) + C(64, 86, 9, K) + R(57, 52, 14, 16, 1, K) + S("M32 27H38M90 27H96", 8) + S("M4 122L20 116M124 122L108 116", 8))
I["rig_lamprey"] = (R(14, 50, 22, 72, 5) + R(92, 50, 22, 72, 5) + cut("M14 66H36M14 82H36M14 98H36M92 66H114M92 82H114M92 98H114", 5) + P("M42 58H86V114L80 120H48L42 114Z") + cut("M42 96H86") + C(64, 78, 11, K) + C(64, 78, 5)
    + R(59, 36, 10, 38, 1) + arc(64, 24, 15, 125, 415, 10) + P("M60 30h8l-4 12z", K) + C(64, 22, 4))
I["rig_petrel"] = (G(R(58, -12, 12, 128, 4), "rotate(45 64 52)") + G(R(58, -12, 12, 128, 4), "rotate(-45 64 52)") + P("M64 14C80 14 86 34 84 54C82 74 74 82 72 96H56C54 82 46 74 44 54C42 34 48 14 64 14Z", K, stroke="#000", stroke_width="12")
    + P("M64 14C80 14 86 34 84 54C82 74 74 82 72 96H56C54 82 46 74 44 54C42 34 48 14 64 14Z") + C(64, 52, 8, K) + R(59, 94, 10, 24, 1) + P("M40 106H88L94 122H34Z") + cut("M64 100V124", 5))
# ---- abilities
I["dash"] = P("M62 18H84L122 64L84 110H62L98 64Z") + P("M34 34H52L76 64L52 94H34L56 64Z") + R(6, 58, 34, H, 1) + R(14, 36, 12, L, 1) + R(14, 86, 12, L, 1)
I["brace"] = P("M6 58C14 24 36 6 64 6C92 6 114 24 122 58L100 64C94 42 82 30 64 30C46 30 34 42 28 64Z") + cut("M40 6L50 36M88 6L78 36", L) + "".join(C(x, y, 4.5, K) for x, y in ((23, 42), (64, 17), (105, 42))) + P("M42 70H86V114H42Z") + cut("M42 98H86") + S("M50 72L38 50M78 72L90 50", 9) + R(22, 76, 14, 44, 3) + R(92, 76, 14, 44, 3)
I["skip"] = arc(58, 66, 42, 180, 322, H) + P("M78 24L116 20L106 58Z") + S("M6 96Q16 84 27 96T48 96T69 96T90 96T111 96T132 96", 8) + S("M6 114Q16 102 27 114T48 114T69 114T90 114T111 114T132 114", L) + C(48, 62, 5) + C(64, 72, 4) + C(66, 54, 4)
I["dig_in"] = P("M46 10H82V52H46Z") + cut("M46 30H82") + S("M50 46L22 88M78 46L106 88", H) + P("M4 86H40L22 112Z") + P("M88 86H124L106 112Z") + R(56, 52, 16, 34, 1) + P("M42 84H86L64 112Z") + R(6, 116, 116, L, 1)
I["weld"] = G(R(2, 88, 62, 24, 4) + P("M66 92H82L96 97V103L82 108H66Z") + cut("M20 86V114M34 86V114", 5), "rotate(-45 64 64) translate(0 -6)") + G(P("M64 34L70 54L92 42L78 60L100 66L78 72L92 92L70 80L64 100L58 80L40 88L50 72L28 66L50 60L38 44L58 54Z"), "translate(37 -24) scale(.86)")
I["updraft"] = P("M64 6L104 48H78V74H50V48H24Z") + S("M16 84H74C90 84 92 100 80 102C74 103 70 99 71 94", 9) + S("M30 104H58C70 104 72 120 60 121", 7) + S("M92 76H114", 7)
I["deck_gun"] = G(R(62, 34, 66, 14, 2) + R(112, 30, 13, 22, 2) + cut("M74 32V50", 5), "rotate(-38 62 50)") + P("M18 84V58C18 42 34 32 54 32H72L84 54V84Z") + cut("M30 60H60", 7) + R(10, 91, 84, 12, 2) + R(22, 109, 60, 11, 2)
# ---- economy and rating
I["salvage"] = P(poly(64, 64, 58, 6, 30)) + C(64, 64, 25, K) + O(64, 64, 37, 5, K) + cut("M64 0V30M64 98V128", L) + S("M52 47L64 59M60 41L76 57", 0.01)
I["bell"] = R(56, 4, 16, 12, 3) + P(BELL) + cut("M20 86H108", 0.01) + R(16, 95, 96, 9, 2) + P("M50 109H78C77 118 72 122 64 122C56 122 51 118 50 109Z") + cut("M50 76C52 62 50 42 56 30", L)
I["bell_empty"] = R(57, 5, 14, 10, 3) + S("M64 18C48 18 44 32 42 49C40 67 35 78 25 87V99H103V87C93 78 88 67 86 49C84 32 80 18 64 18Z", L) + S("M54 108C55 116 58 119 64 119C70 119 73 116 74 108", L)
# ---- squad orders
I["order_follow"] = P("M64 6L96 56L64 44L32 56Z") + P("M30 62L52 98L30 89L8 98Z") + P("M98 62L120 98L98 89L76 98Z") + R(60, 56, 8, 14, 1) + R(60, 78, 8, 14, 1) + R(60, 100, 8, 14, 1)
I["order_hold"] = O(64, 19, 10, 9) + R(58, 28, 12, 88, 1) + R(34, 40, 60, H, 2) + S("M18 74C20 100 38 114 64 114C90 114 108 100 110 74", H) + P("M4 84L18 58L34 82Z") + P("M124 84L110 58L94 82Z") + cut("M55 60V104M73 60V104", 5)
I["order_free"] = P("M64 2L84 32H70V58H58V32H44Z") + G(P("M64 2L84 32H70V54H58V32H44Z"), "rotate(-62 64 76)") + G(P("M64 2L84 32H70V54H58V32H44Z"), "rotate(62 64 76)") + C(64, 84, 15) + C(64, 84, 6, K) + S("M30 116H98", H)
# ---- upgrade tracks
I["up_armour"] = P(SHIELD) + cut("M64 22V108", L) + cut("M16 56H112", L) + "".join(C(x, y, 5, K) for x, y in ((34, 40), (94, 40), (40, 78), (88, 78)))
I["up_engine"] = R(30, 8, 68, 46, 4) + cut("M30 22H98M30 34H98", 5) + C(64, 44, 0) + P("M54 54H74L80 84H48Z") + C(64, 96, 24) + C(64, 96, 10, K) + cut("M44 58H84", 5) + S("M14 30V70M114 30V70", H)
I["up_primary"] = P("M64 4C80 20 86 36 86 56H42C42 36 48 20 64 4Z") + R(42, 62, 44, 40, 0) + R(36, 108, 56, 14, 3) + cut("M52 62V102", L)
I["up_special"] = gear(64, 64, 42, 8, 14, 20, 0) + P("M72 24L42 70H60L52 104L88 56H68Z", K)
# ---- objectives
I["objective"] = S("M64 14L114 64L64 114L14 64Z", H) + P("M64 42L86 64L64 86L42 64Z") + cut("M64 0V26M64 102V128", L)
I["objective_done"] = P(DIAMOND) + S("M38 64L57 83L92 46", H + 1, K)
I["objective_fail"] = P(DIAMOND) + S("M44 44L84 84M84 44L44 84", H + 1, K)
I["optional"] = S("M64 14L114 64L64 114L14 64Z", L, stroke_dasharray="28 14.35 14 14.35", stroke_dashoffset="14") + R(58, 42, 12, 44, 1) + R(42, 58, 44, 12, 1)
I["marker_arrow"] = P("M18 14L120 64L18 114L44 64Z") + cut("M44 64H92", L)                     # points right (heading 0)
I["alarm"] = P("M34 92V66C34 44 46 32 64 32C82 32 94 44 94 66V92Z") + cut("M50 82V66C50 56 54 50 62 48", 7) + R(22, 98, 84, 18, 3) + S("M64 4V22M20 22L34 35M108 22L94 35M4 62H22M106 62H124", 9)
I["water"] = P("M64 4C82 32 102 54 102 80C102 104 86 122 64 122C42 122 26 104 26 80C26 54 46 32 64 4Z") + S("M20 84Q31 72 42 84T64 84T86 84T108 84", 7, K) + cut("M30 102Q42 92 53 102T75 102T97 102", 5)
I["clock"] = O(64, 68, 46, H) + cut("M64 14V34M64 102V122M10 68H30M98 68H118", L) + S("M64 38V70L86 84", 10, join="round") + R(54, 4, 20, 12, 2)
I["rigs_lost"] = (G(P("M22 60L34 30H84L106 52L116 56V78H12V62Z") + cut("M40 54L46 40H60V54Z", 0.01) + P("M42 54L48 40H62V54ZM70 40H80L92 54H70Z", K), "rotate(-14 64 64)")
    + G(C(38, 84, 15) + C(38, 84, 6, K), "translate(0 12)") + G(C(98, 70, 15) + C(98, 70, 6, K), "translate(6 14)") + cut("M74 16L62 46L78 60L60 98", 8) + S("M24 22L14 12M8 36H0", 0.01))
I["kills"] = O(64, 64, 38, H) + S("M64 4V38M64 90V124M4 64H38M90 64H124", H) + cut("M37 37L22 22M91 37L106 22M37 91L22 106M91 91L106 106", 7) + P("M64 52L76 64L64 76L52 64Z")
# ---- system
I["settings"] = gear(64, 64, 42, 8, 15, 20, 19, 22.5) + cut("M64 10V30M64 98V118", L)
I["sound"] = P("M8 46H32L64 18V110L32 82H8Z") + cut("M35 36V92", L) + arc(58, 64, 28, -48, 48, 10) + arc(58, 64, 50, -48, 48, 10)
I["music"] = P("M46 18L112 6V30L58 40V98H46Z") + R(100, 26, H, 60, 0) + G(f'<ellipse cx="38" cy="100" rx="22" ry="16" fill="#fff"/>', "rotate(-18 38 100)") + G(f'<ellipse cx="92" cy="88" rx="22" ry="16" fill="#fff"/>', "rotate(-18 92 88)") + cut("M58 46L100 38", 0.01)
I["radio"] = R(22, 44, 84, 78, 5) + R(32, 4, 10, 46, 2) + C(37, 8, 8) + C(54, 84, 20, K) + "".join(S(f"M{54 - w} {y}H{54 + w}", 5) for y, w in ((76, 14), (84, 17), (92, 14))) + R(82, 56, 14, 14, 1, K) + C(89, 88, 6, K) + C(89, 106, 6, K) + R(50, 32, 40, 7, 1)
I["lock"] = S("M38 58V40C38 23 48 14 64 14C80 14 90 23 90 40V58", H) + R(20, 58, 88, 62, 4) + C(64, 82, 10, K) + R(60, 84, 8, 20, 1, K) + cut("M20 66H108", 0.01)
I["checkpoint"] = P("M42 92L50 46H78L86 92Z") + cut("M46 70H82", 8) + R(59, 8, 10, 40, 0) + P("M69 8L108 20L69 34Z") + S("M6 104Q17 92 28 104T50 104T72 104T94 104T116 104T138 104", 9) + S("M6 120Q17 108 28 120T50 120T72 120T94 120T116 120T138 120", 5)
I["play"] = P("M28 12L112 64L28 116Z") + cut("M48 0V128", L)
I["pause"] = R(24, 14, 30, 100, 2) + R(74, 14, 30, 100, 2)
I["back"] = P("M60 12L8 64L60 116V82H120V46H60Z") + cut("M76 40V88", L)
I["next"] = P("M68 12L120 64L68 116V82H8V46H68Z") + cut("M52 40V88", L)
I["retry"] = arc(64, 68, 42, -38, 248, H + 1) + P("M112 12V56H68Z")
I["home"] = P("M64 8L122 58H104V118H24V58H6Z") + P("M52 118V82H76V118Z", K) + cut("M24 64H104", L) + R(88, 12, 14, 22, 0)
I["fullscreen"] = S("M12 46V14H46M82 14H116V46M116 82V114H82M46 114H12V82", H + 1) + R(40, 42, 48, 44, 2)
I["gamepad"] = P("M36 30H92C112 30 122 64 122 90C122 108 106 112 96 98L86 84H42L32 98C22 112 6 108 6 90C6 64 16 30 36 30Z") + cut("M40 44V70M27 57H53", 8) + C(84, 64, 6, K) + C(98, 50, 6, K)
I["keyboard"] = R(4, 30, 120, 70, 6) + "".join(R(x, y, 11, 10, 1, K) for y, xs in ((42, (16, 34, 52, 70, 88)), (59, (16, 34, 52, 70, 88))) for x in xs) + R(105, 42, 9, 27, 1, K) + R(34, 77, 60, 10, 1, K) + R(16, 77, 11, 10, 1, K) + R(101, 77, 13, 10, 1, K)
I["mouse"] = R(30, 6, 68, 116, 34) + cut("M30 54H98", L) + cut("M64 0V54", L) + R(57, 20, 14, 26, 6, K) + R(60.5, 24, 7, 18, 3)
I["star_chart"] = P("M8 20L44 8L84 20L120 8V108L84 120L44 108L8 120Z") + cut("M44 4V112M84 16V124", L) + S("M22 88L60 60L98 84", 5, K, stroke_dasharray="7 5") + "".join(G(P("M0 -15L4 -4L15 0L4 4L0 15L-4 4L-15 0L-4 -4Z", K), f"translate({x} {y}) scale({k})") for x, y, k in ((22, 88, .8), (62, 58, 1.25), (101, 84, .85), (98, 36, .6), (26, 42, .6)))
I["warning"] = P("M64 8L122 112H6Z", stroke="#fff", stroke_width="6", stroke_linejoin="round") + P("M56 44H72L69 82H59Z", K) + C(64, 97, 8, K)
I["check"] = S("M12 68L46 102L116 26", 20)
I["cross"] = S("M22 22L106 106M106 22L22 106", 20)
I["plus"] = R(54, 12, 20, 104, 2) + R(12, 54, 104, 20, 2)

NAMES = "rig_kestrel rig_bulwark rig_sandpiper rig_anvil rig_lamprey rig_petrel dash brace skip dig_in weld updraft deck_gun salvage bell bell_empty order_follow order_hold order_free up_armour up_engine up_primary up_special objective objective_done objective_fail optional marker_arrow alarm water clock rigs_lost kills settings sound music radio lock checkpoint play pause back next retry home fullscreen gamepad keyboard mouse star_chart warning check cross plus".split()

GENTLE = dict.fromkeys('updraft rigs_lost optional order_free rig_petrel keyboard'.split(), .7)

def main():
    assert not [n for n in NAMES if n not in I], [n for n in NAMES if n not in I]
    n = len(NAMES); cols = 9; rows = math.ceil(n / cols); cell = 128
    body = "".join(f'<svg x="{(i % cols) * cell}" y="{(i // cols) * cell}" width="128" height="128" viewBox="0 0 128 128"><rect width="128" height="128" fill="#000"/>{I[k]}</svg>' for i, k in enumerate(NAMES))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols * cell}" height="{rows * cell}">{body}</svg>'
    open(os.path.join(HERE, "icons_sheet.svg"), "w").write(svg)
    k_ = 4; px = 128 * k_; out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT; os.makedirs(out, exist_ok=True)
    a = pk.chrome_svg(svg, cols * cell, rows * cell, os.path.join(pk.WORK, "icons.png"), scale=k_)[..., 0]
    for i, k in enumerate(NAMES):
        x, y = (i % cols) * px, (i // cols) * px; m = a[y:y + px, x:x + px].astype(float)
        if "--clean" not in sys.argv: m = wear.stencil(m, 700 + i, k_, amount=GENTLE.get(k, 1.0))
        m = m.reshape(128, k_, 128, k_).mean((1, 3)); im = Image.new("RGBA", (128, 128), (255, 255, 255, 0)); im.putalpha(Image.fromarray((m * 255 + .5).astype(np.uint8))); im.save(os.path.join(out, k + ".png"), optimize=True)
    if "--sheet" in sys.argv:                                                  # proof: full size, then 32 and 24 px
        sh = Image.new("RGB", (cols * 140, rows * 140 + rows * 44), (20, 32, 43))
        for i, k in enumerate(NAMES):
            im = Image.open(os.path.join(out, k + ".png")); x, y = (i % cols) * 140 + 6, (i // cols) * 184 + 6; sh.paste(im, (x, y), im)
            for s, dx in ((32, 18), (24, 70)): q = im.resize((s, s), Image.BOX if s == 32 else Image.LANCZOS); sh.paste(q, (x + dx, y + 134), q)
        sh.save(sys.argv[sys.argv.index("--sheet") + 1])
    print(n, "icons")

if __name__ == "__main__": main()
