"""Draws the 5 sunflower growth stages for the Focus timer as SVG (original art).

One pot, one plant, five moments:
    0 seed   -> a striped sunflower seed resting in fresh soil
    1 sprout -> first session done: two baby seed leaves
    2 plant  -> second session: a little plant with real leaves
    3 bud    -> third session: tall stem, a closed bud peeking yellow
    4 bloom  -> fourth session: full sunflower with a sun-like glow

Run:  python tools/sunflower_art.py            -> writes build/sunflower_svg/stage_N.svg
Then render to 800x1180 transparent PNGs in src/life_up/assets/sunflower/
(any SVG renderer works; we used headless Chromium with a transparent page).
"""

import math
from pathlib import Path

W, H = 400, 590
TOP = -90  # extra sky above the pot so the bloom's glow fits
CX = 200
SOIL_Y = 372  # top of the soil inside the pot

POT = f"""
  <ellipse cx="200" cy="482" rx="98" ry="10" fill="#000" opacity="0.18"/>
  <path d="M112 380 L288 380 L268 478 Q200 488 132 478 Z" fill="url(#pot)"/>
  <path d="M120 400 L280 400" stroke="#8A3B12" stroke-width="3" opacity="0.35"/>
  <rect x="98" y="352" width="204" height="34" rx="10" fill="url(#rim)"/>
  <ellipse cx="200" cy="{SOIL_Y - 8}" rx="92" ry="9" fill="#3B1D0E"/>
  <ellipse cx="200" cy="{SOIL_Y - 10}" rx="80" ry="5" fill="#5A2E16" opacity="0.8"/>
"""

DEFS = """
<defs>
  <linearGradient id="pot" x1="0" x2="1">
    <stop offset="0" stop-color="#B4532A"/><stop offset="0.45" stop-color="#D9773F"/>
    <stop offset="1" stop-color="#9A4220"/>
  </linearGradient>
  <linearGradient id="rim" x1="0" x2="1">
    <stop offset="0" stop-color="#C2602F"/><stop offset="0.5" stop-color="#E88B4E"/>
    <stop offset="1" stop-color="#A9471F"/>
  </linearGradient>
  <linearGradient id="stem" x1="0" x2="1">
    <stop offset="0" stop-color="#3F7D2A"/><stop offset="0.5" stop-color="#6DB33F"/>
    <stop offset="1" stop-color="#2F6420"/>
  </linearGradient>
  <linearGradient id="leaf" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#8BD15A"/><stop offset="1" stop-color="#3C8A2A"/>
  </linearGradient>
  <radialGradient id="petal" cx="0.5" cy="0.9" r="0.9">
    <stop offset="0" stop-color="#F59E0B"/><stop offset="0.6" stop-color="#FACC15"/>
    <stop offset="1" stop-color="#FDE68A"/>
  </radialGradient>
  <radialGradient id="disk" cx="0.45" cy="0.4" r="0.6">
    <stop offset="0" stop-color="#7A4A1E"/><stop offset="0.7" stop-color="#4A2A10"/>
    <stop offset="1" stop-color="#2E1808"/>
  </radialGradient>
  <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#FFF7C2" stop-opacity="0.95"/>
    <stop offset="0.35" stop-color="#FDE047" stop-opacity="0.55"/>
    <stop offset="1" stop-color="#FBBF24" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="seedglow" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#FFF4C2" stop-opacity="0.9"/>
    <stop offset="1" stop-color="#FFF4C2" stop-opacity="0"/>
  </radialGradient>
</defs>
"""


def leaf(x, y, length, angle, width=0.42):
    """A pointed leaf from (x, y), `angle` in degrees (0 = right, -90 = up), with a midrib."""
    w = length * width
    return (
        f'<g transform="translate({x} {y}) rotate({angle})">'
        f'<path d="M0 0 Q{length * 0.45} {-w} {length} 0 Q{length * 0.45} {w} 0 0 Z" fill="url(#leaf)"/>'
        f'<path d="M2 0 Q{length * 0.5} {-w * 0.12} {length * 0.92} 0" stroke="#2F6B1F" '
        f'stroke-width="2" fill="none" opacity="0.7"/></g>'
    )


def stem(x0, y0, x1, y1, bend, width):
    mx, my = (x0 + x1) / 2 + bend, (y0 + y1) / 2
    return (
        f'<path d="M{x0} {y0} Q{mx} {my} {x1} {y1}" stroke="url(#stem)" stroke-width="{width}" '
        f'fill="none" stroke-linecap="round"/>'
    )


def seed(x, y, scale=1.0, angle=-20):
    return (
        f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})">'
        '<path d="M0 -26 Q15 -10 11 10 Q6 24 0 26 Q-6 24 -11 10 Q-15 -10 0 -26 Z" fill="#2A2420"/>'
        '<path d="M-5 -18 Q-7 0 -4 20 M5 -18 Q7 0 4 20 M0 -24 L0 24" stroke="#E9E2D0" '
        'stroke-width="2.4" fill="none" opacity="0.9"/>'
        '<path d="M-6 -12 Q-4 -20 2 -22" stroke="#fff" stroke-width="2" opacity="0.35" fill="none"/></g>'
    )


def sparkle(x, y, r, opacity=0.9):
    return (
        f'<path d="M{x} {y - r} Q{x} {y} {x + r} {y} Q{x} {y} {x} {y + r} Q{x} {y} {x - r} {y} '
        f'Q{x} {y} {x} {y - r} Z" fill="#FFFBEB" opacity="{opacity}"/>'
    )


def flower_head(x, y, r, open_amount=1.0):
    """Two rings of petals around a seed disk drawn with the golden-angle spiral."""
    parts = []
    for ring, (count, length, shade, offset) in enumerate(
        [(22, r * 1.05, 0.82, 0), (22, r * 0.95, 1.0, 360 / 44)]
    ):
        for i in range(count):
            a = i * 360 / count + offset
            ln = length * (0.92 + 0.08 * math.sin(i * 2.3 + ring))
            pw = r * 0.22
            parts.append(
                f'<g transform="translate({x} {y}) rotate({a})" opacity="{shade}">'
                f'<path d="M0 {-r * 0.55} Q{pw} {-r * 0.55 - ln * 0.5} 0 {-r * 0.55 - ln * open_amount} '
                f'Q{-pw} {-r * 0.55 - ln * 0.5} 0 {-r * 0.55} Z" fill="url(#petal)" '
                f'stroke="#D97706" stroke-width="1" stroke-opacity="0.35"/></g>'
            )
    disk_r = r * 0.62
    parts.append(f'<circle cx="{x}" cy="{y}" r="{disk_r}" fill="url(#disk)"/>')
    golden = math.pi * (3 - math.sqrt(5))
    n = 160
    for i in range(1, n):
        rr = disk_r * 0.93 * math.sqrt(i / n)
        a = i * golden
        sx, sy = x + rr * math.cos(a), y + rr * math.sin(a)
        dot = 1.1 + 1.6 * (i / n)
        parts.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{dot:.2f}" fill="#C08A3E" opacity="0.55"/>')
    parts.append(
        f'<ellipse cx="{x - disk_r * 0.3}" cy="{y - disk_r * 0.35}" rx="{disk_r * 0.35}" '
        f'ry="{disk_r * 0.2}" fill="#fff" opacity="0.08"/>'
    )
    return "".join(parts)


def sun_rays(x, y, r_in, r_out, count=16):
    rays = []
    for i in range(count):
        a = math.radians(i * 360 / count)
        a1, a2 = a - 0.07, a + 0.07
        p = [
            (x + r_in * math.cos(a1), y + r_in * math.sin(a1)),
            (x + r_out * math.cos(a), y + r_out * math.sin(a)),
            (x + r_in * math.cos(a2), y + r_in * math.sin(a2)),
        ]
        pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in p)
        rays.append(f'<polygon points="{pts}" fill="#FEF08A" opacity="{0.35 if i % 2 else 0.55}"/>')
    return "".join(rays)


def stage(n: int) -> str:
    back, front = [], []
    s = SOIL_Y - 10
    if n == 0:
        back.append(f'<circle cx="{CX}" cy="{s - 14}" r="46" fill="url(#seedglow)"/>')
        front.append(seed(CX + 4, s - 12, 0.95, -62))
        front.append(sparkle(CX + 40, s - 52, 9))
        front.append(sparkle(CX - 34, s - 36, 6, 0.7))
    elif n == 1:
        front.append(stem(CX, s, CX + 2, s - 62, -14, 7))
        front.append(leaf(CX + 2, s - 60, 46, -30, 0.5))
        front.append(leaf(CX + 2, s - 60, 46, -150, 0.5))
        front.append(seed(CX - 32, s - 2, 0.5, -100))  # the empty husk left behind
    elif n == 2:
        front.append(stem(CX, s, CX - 4, s - 150, 20, 9))
        front.append(leaf(CX + 6, s - 50, 70, -18))
        front.append(leaf(CX + 2, s - 92, 62, -160))
        front.append(leaf(CX - 4, s - 148, 44, -40, 0.5))
        front.append(leaf(CX - 4, s - 148, 40, -140, 0.5))
    elif n == 3:
        front.append(stem(CX, s, CX + 2, s - 230, -22, 11))
        front.append(leaf(CX - 4, s - 50, 84, -165))
        front.append(leaf(CX + 6, s - 96, 88, -14))
        front.append(leaf(CX - 6, s - 148, 72, -168))
        front.append(leaf(CX + 6, s - 186, 60, -22))
        bx, by = CX + 2, s - 250
        for i in range(8):  # yellow petal tips peeking out
            a = -90 + (i - 3.5) * 18
            front.append(
                f'<g transform="translate({bx} {by + 6}) rotate({a + 90})">'
                f'<path d="M0 -18 Q7 -32 0 -42 Q-7 -32 0 -18 Z" fill="#FACC15"/></g>'
            )
        front.append(f'<ellipse cx="{bx}" cy="{by + 4}" rx="26" ry="24" fill="#4E8F2E"/>')
        for i in range(7):  # sepals
            a = -150 + i * 20
            front.append(leaf(bx, by + 14, 30, a, 0.35))
    else:
        hx, hy, hr = CX, s - 268, 68
        back.append(f'<circle cx="{hx}" cy="{hy}" r="180" fill="url(#glow)"/>')
        back.append(sun_rays(hx, hy, 116, 174))
        front.append(stem(CX, s, hx, hy + 30, -26, 13))
        front.append(leaf(CX - 4, s - 52, 96, -168))
        front.append(leaf(CX + 6, s - 104, 100, -12))
        front.append(leaf(CX - 8, s - 160, 82, -170))
        front.append(leaf(CX + 6, s - 204, 66, -26))
        front.append(flower_head(hx, hy, hr))
        front.append(sparkle(hx + 120, hy - 70, 11))
        front.append(sparkle(hx - 128, hy - 30, 8, 0.8))
        front.append(sparkle(hx + 96, hy + 92, 7, 0.7))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {TOP} {W} {H}" width="{W}" height="{H}">'
        f"{DEFS}{''.join(back)}{POT}{''.join(front)}</svg>"
    )


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "build" / "sunflower_svg"
    out.mkdir(parents=True, exist_ok=True)
    for n in range(5):
        (out / f"stage_{n}.svg").write_text(stage(n))
    print(f"wrote 5 stages to {out}")
