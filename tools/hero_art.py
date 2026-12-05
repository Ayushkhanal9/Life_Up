"""Draws the 6 hero stages as SVG, in a dark Korean-manhwa style.

An original character (not anyone from an existing series): spiky black hair,
sharp jaw, glowing eyes, long coat, and a shadow aura that grows with level.
Each stage adds gear and effects on top of the same base body.

Run:  uv run python tools/hero_art.py   -> writes build/hero_svg/stage_N.svg
The PNGs the app uses live in src/life_up/assets/hero/ (rendered from these).
Drop your own art there with the same names to replace it.
"""

import math
import random
from pathlib import Path

W, H = 420, 640

# Per stage: eye glow, rim light, aura strength, which gear is on.
STAGES = {
    1: {
        "eye": "#3a3f55",
        "rim": None,
        "aura": 0.0,
        "coat": "hoodie",
        "blade": False,
        "armor": False,
        "veins": False,
        "lightning": 0,
        "wings": False,
        "crown": False,
    },
    2: {
        "eye": "#7fb4ff",
        "rim": "#7fb4ff",
        "aura": 0.0,
        "coat": "jacket",
        "blade": True,
        "armor": False,
        "veins": False,
        "lightning": 0,
        "wings": False,
        "crown": False,
    },
    3: {
        "eye": "#6ec8ff",
        "rim": "#6ec8ff",
        "aura": 0.35,
        "coat": "long",
        "blade": True,
        "armor": False,
        "veins": False,
        "lightning": 0,
        "wings": False,
        "crown": False,
    },
    4: {
        "eye": "#9d7bff",
        "rim": "#9d7bff",
        "aura": 0.55,
        "coat": "long",
        "blade": True,
        "armor": True,
        "veins": False,
        "lightning": 2,
        "wings": False,
        "crown": False,
    },
    5: {
        "eye": "#b57bff",
        "rim": "#c28bff",
        "aura": 0.75,
        "coat": "long",
        "blade": True,
        "armor": True,
        "veins": True,
        "lightning": 4,
        "wings": False,
        "crown": False,
    },
    6: {
        "eye": "#d6a8ff",
        "rim": "#e0b8ff",
        "aura": 1.0,
        "coat": "long",
        "blade": True,
        "armor": True,
        "veins": True,
        "lightning": 6,
        "wings": True,
        "crown": True,
    },
}

SKIN, SKIN_SH = "#f0c9a8", "#c99a7c"
HAIR, HAIR_HI = "#0d0f1a", "#3b4f8f"
INK = "#07070c"


def poly(points, fill, extra=""):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}" {extra}/>'


def mirror(points):
    return [(W - x, y) for x, y in points]


def path(d, fill="none", extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def defs(c):
    eye, rim = c["eye"], c["rim"] or "#000"
    return f"""
<defs>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="4" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="softglow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="10"/>
  </filter>
  <radialGradient id="auraG" cx="50%" cy="55%" r="55%">
    <stop offset="0%" stop-color="{rim}" stop-opacity="0.55"/>
    <stop offset="55%" stop-color="#2a0f4d" stop-opacity="0.5"/>
    <stop offset="100%" stop-color="#000" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="flame" x1="0" y1="1" x2="0" y2="0">
    <stop offset="0%" stop-color="#05030a" stop-opacity="0.95"/>
    <stop offset="70%" stop-color="#2b0f52" stop-opacity="0.8"/>
    <stop offset="100%" stop-color="{rim}" stop-opacity="0.0"/>
  </linearGradient>
  <linearGradient id="coatG" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#1b1d2e"/><stop offset="100%" stop-color="#0c0d16"/>
  </linearGradient>
  <linearGradient id="bladeG" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#e8ecff"/><stop offset="100%" stop-color="{eye}"/>
  </linearGradient>
</defs>"""


def aura(c, rnd):
    if not c["aura"]:
        return ""
    a = c["aura"]
    out = [
        (
            f'<ellipse cx="210" cy="330" rx="{150 + 50 * a:.0f}" ry="{250 + 40 * a:.0f}" '
            f'fill="url(#auraG)" opacity="{a:.2f}" filter="url(#softglow)"/>'
        )
    ]
    # Wispy shadow flames rising around the body.
    n = int(8 + 10 * a)
    for i in range(n):
        side = -1 if i % 2 else 1
        x0 = 210 + side * rnd.uniform(40, 120 + 40 * a)
        y0 = rnd.uniform(380, 600)
        h = rnd.uniform(120, 240) * (0.6 + a)
        w = rnd.uniform(18, 40)
        lean = side * rnd.uniform(10, 50)
        d = (
            f"M{x0 - w:.0f},{y0:.0f} Q{x0 - w * 0.2 + lean * 0.4:.0f},{y0 - h * 0.5:.0f} "
            f"{x0 + lean:.0f},{y0 - h:.0f} Q{x0 + w * 0.6 + lean * 0.3:.0f},{y0 - h * 0.45:.0f} "
            f"{x0 + w:.0f},{y0:.0f} Z"
        )
        out.append(path(d, "url(#flame)", f'opacity="{0.5 + 0.5 * a:.2f}"'))
    return "\n".join(out)


def wings(c):
    if not c["wings"]:
        return ""
    left = [
        (170, 210),
        (60, 120),
        (90, 175),
        (20, 170),
        (75, 225),
        (10, 250),
        (80, 280),
        (30, 330),
        (110, 320),
        (90, 380),
        (160, 300),
    ]
    s = poly(left, "#07040f", f'stroke="{c["rim"]}" stroke-width="2" opacity="0.95"')
    s += poly(mirror(left), "#07040f", f'stroke="{c["rim"]}" stroke-width="2" opacity="0.95"')
    return f'<g filter="url(#glow)">{s}</g>'


def crown(c):
    if not c["crown"]:
        return ""
    spikes = []
    for i, ang in enumerate(range(-70, 71, 20)):
        r = math.radians(ang)
        length = 70 if i % 2 else 95
        bx, by = 210 + 55 * math.sin(r), 105 - 40 * math.cos(r)
        tx, ty = 210 + (55 + length) * math.sin(r), 105 - (40 + length) * math.cos(r)
        px, py = 8 * math.cos(r), 8 * math.sin(r)
        spikes.append(
            poly(
                [(bx - px, by - py), (tx, ty), (bx + px, by + py)],
                "#0a0614",
                f'stroke="{c["rim"]}" stroke-width="1.5"',
            )
        )
    return f'<g filter="url(#glow)" opacity="0.9">{"".join(spikes)}</g>'


def legs():
    left = [(172, 330), (208, 330), (204, 545), (176, 545)]
    s = poly(left, "#141625") + poly(mirror(left), "#10121e")
    s += poly([(196, 330), (208, 330), (204, 545), (198, 545)], "#0b0c15")  # inner shadow
    boot = [(168, 540), (206, 540), (210, 575), (160, 578)]
    s += poly(boot, INK) + poly(mirror(boot), INK)
    return s


def torso(c):
    if c["armor"]:
        shirt = poly([(178, 190), (242, 190), (250, 335), (170, 335)], "#121424")
        plates = poly(
            [(180, 205), (240, 205), (236, 260), (210, 272), (184, 260)],
            "#1d2036",
            f'stroke="{c["rim"]}" stroke-width="1.2"',
        )
        plates += poly(
            [(184, 270), (236, 270), (232, 320), (188, 320)],
            "#181a2c",
            f'stroke="{c["rim"]}" stroke-width="1"',
        )
        return shirt + plates
    shirt_col = "#e9e9f0" if c["coat"] != "hoodie" else "#2c3040"
    s = poly([(180, 188), (240, 188), (248, 335), (172, 335)], shirt_col)
    s += poly(
        [(212, 188), (240, 188), (248, 335), (214, 335)], "#c9c9d6" if c["coat"] != "hoodie" else "#232634"
    )
    return s


def coat(c):
    kind = c["coat"]
    bottom = {"hoodie": 340, "jacket": 360, "long": 520}[kind]
    col = {"hoodie": "#2c3040", "jacket": "#171a28", "long": "url(#coatG)"}[kind]
    left = [
        (178, 182),
        (140, 196),
        (126, 260),
        (124, bottom - 40),
        (118, bottom),
        (176, bottom - 10),
        (182, 300),
        (188, 205),
    ]
    s = poly(left, col) + poly(mirror(left), col if kind != "long" else "#0c0d16")
    # high collar (manhwa trench coat look)
    if kind != "hoodie":
        collar = [(176, 160), (150, 196), (172, 214), (190, 190)]
        s += poly(collar, "#20233a") + poly(mirror(collar), "#14162a")
    else:  # hood bunched behind neck
        s += path("M160,190 Q210,150 260,190 Q210,205 160,190 Z", "#262a3a")
    # cel-shade fold lines
    s += path(f"M150,240 L140,{bottom - 30}", extra='stroke="#05060b" stroke-width="3" opacity="0.6"')
    s += path(f"M272,240 L282,{bottom - 30}", extra='stroke="#000" stroke-width="3" opacity="0.6"')
    if c["rim"]:
        s += path(
            f"M140,196 L126,260 L124,{bottom - 40} L118,{bottom}",
            extra=f'stroke="{c["rim"]}" stroke-width="2.5" filter="url(#glow)" opacity="0.9"',
        )
    return s


def arms(c):
    sleeve = {"hoodie": "#2c3040", "jacket": "#171a28", "long": "#14162a"}[c["coat"]]
    left = [(142, 196), (122, 205), (106, 330), (128, 335), (150, 240)]
    s = poly(left, sleeve) + poly(mirror(left), "#0e1020")
    hand = [(104, 328), (130, 332), (128, 362), (108, 360)]
    s += poly(hand, SKIN) + poly(mirror(hand), SKIN_SH)
    if c["armor"]:
        pauldron = [(178, 182), (128, 186), (110, 215), (126, 232), (150, 206)]
        spike = [(134, 190), (112, 160), (146, 186)]
        for p in (pauldron, spike):
            s += poly(p, "#1d2036", f'stroke="{c["rim"]}" stroke-width="1.5"')
            s += poly(mirror(p), "#151729", f'stroke="{c["rim"]}" stroke-width="1.5"')
        gaunt = [(104, 300), (130, 304), (130, 336), (104, 332)]
        s += poly(gaunt, "#1d2036", f'stroke="{c["rim"]}" stroke-width="1"')
        s += poly(mirror(gaunt), "#151729", f'stroke="{c["rim"]}" stroke-width="1"')
    return s


def blade(c):
    if not c["blade"]:
        return ""
    # reverse-grip dagger in the right hand
    b = poly(
        [(298, 352), (308, 352), (322, 470), (303, 446)],
        "url(#bladeG)",
        'stroke="#0a0a12" stroke-width="1.5"',
    )
    g = poly([(288, 344), (318, 344), (316, 354), (290, 354)], "#2a2338")
    h = poly([(296, 318), (308, 318), (308, 346), (296, 346)], "#3a2a2a")
    glow = 'filter="url(#glow)"' if c["armor"] else ""
    return f"<g {glow}>{b}</g>{g}{h}"


def head(c):
    s = ""
    # neck
    s += poly([(196, 150), (224, 150), (226, 190), (194, 190)], SKIN)
    s += poly([(196, 150), (224, 150), (224, 172), (196, 164)], SKIN_SH)
    # face: sharp manhwa jaw
    face = [(178, 92), (242, 92), (245, 128), (236, 152), (210, 172), (184, 152), (175, 128)]
    s += poly(face, SKIN)
    s += poly([(210, 92), (242, 92), (245, 128), (236, 152), (210, 172)], SKIN_SH, 'opacity="0.55"')
    # ears
    s += poly([(176, 118), (168, 112), (170, 138), (178, 140)], SKIN_SH)
    s += poly([(244, 118), (252, 112), (250, 138), (242, 140)], SKIN_SH)
    # brows (angled down to the centre: serious look)
    s += poly([(184, 113), (204, 120), (203, 124), (183, 117)], INK)
    s += poly(mirror([(184, 113), (204, 120), (203, 124), (183, 117)]), INK)
    # eyes: narrow, sharp, glowing iris
    eye_l = [(186, 126), (204, 127), (201, 133), (188, 132)]
    s += poly(eye_l, "#f4f4f8") + poly(mirror(eye_l), "#f4f4f8")
    glow = 'filter="url(#glow)"' if c["rim"] else ""
    s += f"<g {glow}>"
    s += f'<ellipse cx="196" cy="129.5" rx="3.6" ry="3.4" fill="{c["eye"]}"/>'
    s += f'<ellipse cx="224" cy="129.5" rx="3.6" ry="3.4" fill="{c["eye"]}"/></g>'
    s += path("M185,126 L205,126", extra=f'stroke="{INK}" stroke-width="2.2"')
    s += path("M215,126 L235,126", extra=f'stroke="{INK}" stroke-width="2.2"')
    # nose and mouth
    s += path("M211,133 L208,147 L212,148", extra=f'stroke="{SKIN_SH}" stroke-width="1.6"')
    s += path("M202,157 L218,156", extra='stroke="#8a5a50" stroke-width="1.8"')
    return s


def hair():
    outline = [
        (172, 132),
        (166, 104),
        (150, 100),
        (168, 86),
        (158, 60),
        (182, 70),
        (186, 40),
        (204, 64),
        (218, 34),
        (226, 64),
        (248, 46),
        (242, 76),
        (266, 78),
        (248, 96),
        (262, 112),
        (246, 112),
        (248, 134),
        (238, 112),
        (232, 124),
        (226, 104),
        (218, 126),
        (210, 102),
        (202, 128),
        (196, 104),
        (188, 124),
        (182, 106),
        (178, 126),
    ]
    # scale the mass up a bit around the head centre so it reads as thick, messy hair
    outline = [(210 + (x - 210) * 1.18, 100 + (y - 100) * 1.12) for x, y in outline]
    s = poly(outline, HAIR)
    # glossy blue-black highlight strands, kept inside the hair mass
    for d in (
        "M196,66 Q204,78 200,94",
        "M222,58 Q224,76 216,92",
        "M240,72 Q236,86 230,98",
        "M180,80 Q188,90 188,102",
    ):
        s += path(d, extra=f'stroke="{HAIR_HI}" stroke-width="2.5" stroke-linecap="round" opacity="0.7"')
    # a few bangs falling over the brow
    for pts in (
        [(196, 100), (204, 100), (198, 128)],
        [(214, 100), (222, 100), (220, 126)],
        [(228, 104), (236, 102), (238, 124)],
    ):
        s += poly(pts, HAIR)
    return s


def veins(c, rnd):
    if not c["veins"]:
        return ""
    out = []
    starts = [(210, 220), (190, 260), (232, 250), (140, 230), (280, 230), (210, 300)]
    for x, y in starts:
        pts = [(x, y)]
        for _ in range(5):
            x += rnd.uniform(-14, 14)
            y += rnd.uniform(6, 18)
            pts.append((x, y))
        d = "M" + " L".join(f"{px:.0f},{py:.0f}" for px, py in pts)
        out.append(path(d, extra=f'stroke="{c["rim"]}" stroke-width="2" stroke-linecap="round"'))
    return f'<g filter="url(#glow)">{"".join(out)}</g>'


def lightning(c, rnd):
    out = []
    for i in range(c["lightning"]):
        side = -1 if i % 2 else 1
        x, y = 210 + side * rnd.uniform(70, 170), rnd.uniform(150, 420)
        pts = [(x, y)]
        for _ in range(7):
            x += side * rnd.uniform(-6, 16)
            y += rnd.uniform(12, 26)
            pts.append((x, y))
        d = "M" + " L".join(f"{px:.0f},{py:.0f}" for px, py in pts)
        out.append(path(d, extra=f'stroke="{c["rim"]}" stroke-width="2.5" stroke-linejoin="bevel"'))
        out.append(path(d, extra='stroke="#ffffff" stroke-width="1"'))
    return f'<g filter="url(#glow)">{"".join(out)}</g>'


def draw(stage: int) -> str:
    c = STAGES[stage]
    rnd = random.Random(stage * 7)  # same "random" flames every time
    layers = [
        defs(c),
        '<ellipse cx="210" cy="580" rx="110" ry="14" fill="#000" opacity="0.45"/>',
        aura(c, rnd),
        wings(c),
        crown(c),
        legs(),
        coat(c) if c["coat"] == "long" else "",
        torso(c),
        coat(c) if c["coat"] != "long" else "",
        arms(c),
        blade(c),
        head(c),
        hair(),
        veins(c, rnd),
        lightning(c, rnd),
    ]
    body = "\n".join(layers)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{body}</svg>'
    )


if __name__ == "__main__":
    out = Path("build/hero_svg")
    out.mkdir(parents=True, exist_ok=True)
    for n in STAGES:
        (out / f"stage_{n}.svg").write_text(draw(n))
    print(f"wrote {len(STAGES)} SVGs to {out}")
