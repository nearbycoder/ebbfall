#!/usr/bin/env python3
"""Build the portraits.   build.py [ids...] [--final] [--half] [--small-only]
(without --final, previews go to .work/portraits; --small-only reprints the <id>_sm.png face crops from the last plates)

Maquette (sculpt.py / cast.py) -> flat cut shapes -> SVG assembly in Chrome -> print pass -> Resources/Art/Portraits."""
import os, sys, importlib
import numpy as np
from PIL import Image
import sculpt, printkit as pk, cast
from cast import css

OUT = os.path.join(pk.ROOT, "game/Assets/Ebbfall/Resources/Art/Portraits")
W, H = 768, 960
# face crops for radio chatter (x, y, width on the full sheet; always 4:5). Printed in solid tints: at 110 px wide a dot screen only turns to noise.
FACE = dict(marshal=(120, 66, 620), oda=(166, 60, 420), jory=(104, 70, 430), brakka=(160, 70, 430), ilse=(150, 50, 450), nan=(140, 60, 430), lyle=(130, 80, 430), stroud=(176, 8, 440), dispatch=(150, 70, 480))


def small(cid, c=None):
    c = c or cast.CAST[cid](); pl = np.asarray(Image.open(os.path.join(pk.WORK, f"{cid}_sep.png")).convert("RGBA")).astype(np.float32) / 255
    im = pk.press(pl[..., :3] * pl[..., 3:], c["inks"], paper=c.get("paper", "salt"), seed=sum(map(ord, cid)), reg=((0, 0), (2.0, -1.4), (-1.6, 1.8)), rough=.5, flat=True)
    k = pl.shape[1] / W; x, y, w = FACE[cid]; im = im.crop((int(x * k), int(y * k), int((x + w) * k), int((y + w * 1.25) * k))).resize((256, 320), Image.LANCZOS); im.save(os.path.join(OUT, f"{cid}_sm.png"), optimize=True)


def build(cid, scale=2, out=None):
    c = cast.CAST[cid](); w, h = W * scale, H * scale
    tag = f"{cid}"
    if c.get("scene") or c.get("field"):
        r = c["field"](w, h, scale) if c.get("field") else c["scene"].render(w, h, c["ppu"] * scale, cam=c["cam"], light=c["light"], soft=c.get("soft", 14), tag=tag)
        v = pk.tones(r, c["light"], amb=c.get("amb", 0.10))
        ey = np.isin(r["mat"], [2, 3, 4, 5]); L = np.array(c["light"], float); L /= np.linalg.norm(L)
        v[ey] = (np.clip((r["n"][ey] * L).sum(-1) * .8 + .2, 0, 1) * (c.get("eye_lit", .5) + (1 - c.get("eye_lit", .5)) * r["sh"][ey]) * (.4 + .6 * r["ao"][ey]))
        for m, (sh, wrap) in c.get("soft_mats", {}).items():                   # hair and the like: light creeps round the form
            k = r["mat"] == sculpt.MATS[m]; nl = np.clip(((r["n"][k] * L).sum(-1) + wrap) / (1 + wrap), 0, 1)
            v[k] = nl * (1 - sh + sh * r["sh"][k]) * (.45 + .55 * r["ao"][k]) + c.get("amb", .10) * r["ao"][k]
        for lx, ly, lz, lr, la, lit in [(*q, 0) for q in c.get("lift", [])] + [(*q, 1) for q in c.get("lift0", [(-2.5, -2.2, 8.5, 1.8, .10), (2.5, -2.2, 8.5, 1.8, .10)])]:                            # reflected light where a cast shadow would read as something else
            p = (c["pose"] @ np.array([lx, ly, lz, 1.0]))[:3]; q = np.sqrt(((r["pos"] - p) ** 2).sum(-1)); v += np.where(np.isin(r["mat"], [1, 7]), la * np.clip(1.6 - 1.6 * q / lr, 0, 1) * (r["sh"] if lit else 1), 0).astype(np.float32)
        M = c["pose"]; fine = np.zeros(v.shape, bool)
        for fx, fy, fz, fr in c.get("fine", []):
            p = (M @ np.array([fx, fy, fz, 1.0]))[:3]; fine |= (((r["pos"] - p) ** 2).sum(-1) < fr * fr) & (r["mat"] > 0)
        rims = {}
        for k, (d, th, sw) in c.get("rims", {}).items():
            d = np.array(d, float); d /= np.linalg.norm(d); rims[k] = ((np.clip((r["n"] * d).sum(-1), 0, 1) * r["ao"]).astype(np.float32), th, sw)
        sep = pk.cut(r, v, c["ramps"], smooth=c.get("smooth", 3.2) * scale, fine=fine, rims=rims)
        if c.get("line", True): sep[pk.outline(r, width=c.get("line_w", 1.6) * scale, jump=c.get("jump", 1.4))] = c.get("line_c", (1, 0, 0))
        figs = {}
        layers = c.get("layers") or {"FIG": None}
        for name, mats in layers.items():
            mk = r["mat"] > 0
            if mats is not None: mk = mk & np.isin(r["mat"], [sculpt.MATS[m] for m in mats])
            f = os.path.join(pk.WORK, f"{tag}_{name}.png")
            Image.fromarray((np.dstack([sep, mk.astype(np.float32)]) * 255 + .5).astype(np.uint8)).save(f); figs[name] = f'<image href="file://{f}" x="0" y="0" width="{W}" height="{H}"/>'
    else: figs = {"FIG": ""}
    vs = {k: css(x) for k, x in c.get("vars", {}).items()}
    body = c.get("svg") or (c.get("back", "") + "{FIG}" + c.get("front", ""))
    for k, x in {**figs, **vs}.items(): body = body.replace("{" + k + "}", x)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{body}</svg>'
    open(os.path.join(pk.WORK, f"{tag}.svg"), "w").write(svg)
    plate = pk.chrome_svg(svg, W, H, os.path.join(pk.WORK, f"{tag}_sep.png"), scale=scale)
    sepc = plate[..., :3] * plate[..., 3:]
    p = out or os.path.join(OUT, f"{cid}.png")
    return pk.press(sepc, c["inks"], paper=c.get("paper", "salt"), seed=sum(map(ord, cid)), pitch=c.get("pitch", 5.2) * scale, angles=c.get("angles", (45, 75, 15)), reg=c.get("reg", ((0, 0), (4.2, -2.6), (-3.4, 3.6))), out=p, size=(W, H))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    half = "--half" in sys.argv
    for cid in [a for a in sys.argv[1:] if not a.startswith("-")] or list(cast.CAST):
        if "--small-only" not in sys.argv: build(cid, 1 if half else 2, os.path.join(pk.WORK, f"{cid}_preview.png") if "--final" not in sys.argv else None)
        if "--final" in sys.argv or "--small-only" in sys.argv: small(cid)
        print("printed", cid)
