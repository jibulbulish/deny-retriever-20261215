# SPDX-License-Identifier: MIT
"""Editorial cartoon: golden retriever denying it exploded the sofa cushion.
Stdlib-only rasterizer (scanline shapes, 2x supersampling) + PNG encoder."""
import math, os, struct, zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

INK    = (36, 31, 46)
WALL   = (176, 222, 200)
HALO   = (255, 243, 205)
FLOOR  = (216, 166, 112)
FLOOR_D= (196, 143, 88)
RUG    = (238, 112, 92)
RUG_D  = (214, 88, 72)
SOFA   = (27, 108, 118)
SOFA_D = (16, 74, 86)
SOFA_L = (47, 141, 149)
GOLD   = (240, 176, 74)
GOLD_D = (199, 124, 41)
GOLD_L = (253, 208, 124)
CREAM  = (255, 241, 208)
FLUFF  = (255, 253, 247)
FLUFF_S= (211, 225, 233)
RED    = (219, 60, 60)
GREY   = (120, 128, 140)
WHITE  = (255, 255, 255)
PINK   = (244, 150, 140)


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W, int(x1))
    if x1 <= x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, cx - dx, cx + dx, c)


def rellipse(cx, cy, rx, ry, deg, c):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    R = max(rx, ry) * S
    cx, cy = cx * S, cy * S
    for yy in range(int(cy - R), int(cy + R) + 1):
        if yy < 0 or yy >= H:
            continue
        x0 = x1 = None
        for xx in range(int(cx - R), int(cx + R) + 1):
            dx, dy = xx - cx, yy - cy
            u = (dx * ca + dy * sa) / (rx * S)
            v = (-dx * sa + dy * ca) / (ry * S)
            if u * u + v * v <= 1:
                if x0 is None:
                    x0 = xx
                x1 = xx
        if x0 is not None:
            span(yy, x0, x1 + 1, c)


def rrect(x, y, w, h, r, c):
    for yy in range(int(y * S), int((y + h) * S)):
        ly = yy / S - y
        inset = 0
        if ly < r:
            inset = r - math.sqrt(max(0, r * r - (r - ly) ** 2))
        elif ly > h - r:
            inset = r - math.sqrt(max(0, r * r - (ly - (h - r)) ** 2))
        span(yy, (x + inset) * S, (x + w - inset) * S, c)


def poly(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], c)


def line(p1, p2, w, c):
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    ellipse(x1, y1, w / 2, w / 2, c)
    ellipse(x2, y2, w / 2, w / 2, c)


def pline(pts, w, c, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(seq) - 1):
        line(seq[i], seq[i + 1], w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c, n=24):
    pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
            cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
           for i in range(n + 1)]
    pline(pts, w, c)


def cloud(cx, cy, s, c=FLUFF, ow=5):
    """Fluff puff: dark silhouette lobes, then inset fill lobes."""
    lobes = [(-0.75, 0.18, 0.52), (-0.32, -0.22, 0.62), (0.22, -0.30, 0.68),
             (0.72, 0.05, 0.55), (0.35, 0.30, 0.58), (-0.25, 0.32, 0.60),
             (0.0, 0.05, 0.66)]
    for dx, dy, r in lobes:
        ellipse(cx + dx * s, cy + dy * s, r * s + ow, r * s * 0.72 + ow, INK)
    for dx, dy, r in lobes:
        ellipse(cx + dx * s, cy + dy * s - ow * 0.4, r * s, r * s * 0.72, c)
    # soft shading scoops
    arc(cx - 0.25 * s, cy + 0.28 * s, 0.34 * s, 0.20 * s, 20, 160, 4, FLUFF_S)
    arc(cx + 0.38 * s, cy + 0.22 * s, 0.28 * s, 0.17 * s, 20, 160, 4, FLUFF_S)


def draw():
    # ---- room ----
    rect(0, 0, 1024, 1024, WALL)
    ellipse(512, 430, 372, 372, HALO)                 # staging halo
    rect(0, 812, 1024, 212, FLOOR)
    for i, yy in enumerate(range(850, 1024, 44)):
        rect(0, yy, 1024, 5, FLOOR_D)
    rect(0, 800, 1024, 14, CREAM)                     # skirting
    # crooked picture (knocked askew by the blast)
    fr = [(118, 92), (268, 122), (248, 252), (98, 222)]
    poly(fr, INK)
    poly([(132, 110), (254, 134), (238, 236), (116, 212)], CREAM)
    ellipse(183, 168, 34, 30, GOLD_D)                 # little dog portrait
    ellipse(152, 178, 13, 26, GOLD_D); ellipse(214, 178, 13, 26, GOLD_D)
    ellipse(183, 184, 17, 12, CREAM); ellipse(183, 176, 8, 6, INK)
    ellipse(170, 160, 5, 6, INK); ellipse(196, 160, 5, 6, INK)
    # rug
    ellipse(512, 905, 455, 105, INK)
    ellipse(512, 900, 448, 100, RUG)
    ellipse(512, 900, 372, 76, RUG_D)
    ellipse(512, 900, 300, 56, RUG)

    # ---- sofa ----
    ellipse(512, 852, 430, 46, (0, 0, 0))             # shadow (repainted below)
    ellipse(512, 848, 430, 44, FLOOR_D)
    rrect(98, 322, 828, 392, 78, INK)                 # back
    rrect(106, 330, 812, 376, 72, SOFA)
    rrect(150, 366, 330, 286, 52, SOFA_L)             # back cushions
    rrect(544, 366, 330, 286, 52, SOFA_L)
    pline([(150, 366), (480, 366), (480, 652), (150, 652)], 5, SOFA_D, True)
    pline([(544, 366), (874, 366), (874, 652), (544, 652)], 5, SOFA_D, True)
    for bx, by in [(315, 500), (709, 500)]:           # buttons
        ellipse(bx, by, 13, 13, SOFA_D)
    rrect(140, 648, 744, 196, 46, INK)                # seat base front
    rrect(148, 656, 728, 180, 40, SOFA)
    rrect(196, 606, 268, 96, 34, INK)                 # left seat cushion (intact)
    rrect(203, 613, 254, 82, 30, SOFA_L)
    rrect(560, 606, 268, 96, 34, INK)                 # right seat cushion (intact)
    rrect(567, 613, 254, 82, 30, SOFA_L)
    # arms
    for ax in (62, 792):
        rrect(ax, 466, 170, 362, 72, INK)
        rrect(ax + 8, 474, 154, 346, 66, SOFA)
        ellipse(ax + 85, 492, 72, 40, SOFA_L)
    rect(180, 830, 34, 52, INK); rect(810, 830, 34, 52, INK)   # legs

    # burst centre cushion: dark torn hole + jagged fabric flaps
    ellipse(512, 700, 252, 74, INK)
    ellipse(512, 694, 240, 66, SOFA_D)
    flaps = [[(300, 672), (212, 622), (292, 716), (238, 724), (330, 730)],
             [(724, 672), (812, 618), (734, 714), (790, 724), (696, 732)],
             [(392, 736), (352, 806), (452, 762), (438, 812), (512, 752)],
             [(632, 736), (674, 806), (574, 762), (590, 812), (512, 752)]]
    for f in flaps:
        poly(f, INK)
        cx = sum(p[0] for p in f) / len(f); cy = sum(p[1] for p in f) / len(f)
        poly([(cx + (x - cx) * 0.86, cy + (y - cy) * 0.86) for x, y in f], SOFA)
    # escaped spring, left of the dog
    spring = [(338 + (26 if i % 2 else -26), 668 - i * 17) for i in range(7)]
    pline(spring, 11, INK); pline(spring, 6, GREY)

    # fluff mounds behind / beside the dog
    cloud(268, 628, 96); cloud(758, 622, 100)
    cloud(352, 700, 78); cloud(676, 702, 80)
    cloud(512, 736, 92)

    # ---- dog: tail sweeping along the seat (drawn after haunches) ----

    # haunches + body
    for hx in (372, 652):
        ellipse(hx, 716, 108, 122, INK)
        ellipse(hx, 712, 99, 113, GOLD)
    ellipse(512, 604, 192, 222, INK)
    ellipse(512, 598, 183, 213, GOLD)
    ellipse(512, 628, 112, 164, CREAM)                # chest
    arc(512, 560, 84, 120, 55, 125, 5, GOLD_L)        # chest fluff scoops
    arc(512, 640, 92, 130, 55, 125, 5, GOLD_L)

    # hind paws splayed
    for px, ang in [(330, -18), (694, 18)]:
        rellipse(px, 826, 70, 38, ang, INK)
        rellipse(px, 822, 62, 31, ang, GOLD_L)
        for t in (-30, 0, 30):
            line((px + t, 806), (px + t, 824), 6, GOLD_D)

    # straight front leg (viewer left), planted proudly
    line((448, 636), (442, 796), 86, INK)
    line((448, 636), (442, 796), 68, GOLD)
    ellipse(442, 812, 56, 34, INK); ellipse(442, 808, 49, 28, GOLD_L)
    for t in (-24, 0, 24):
        line((442 + t, 788), (442 + t, 812), 6, GOLD_D)

    # raised shrug paw (viewer right)
    line((584, 598), (686, 536), 86, INK)
    line((584, 598), (686, 536), 68, GOLD)
    line((686, 536), (722, 446), 80, INK)
    line((686, 536), (722, 446), 62, GOLD)
    rellipse(730, 424, 52, 62, -14, INK)              # paw, pad to viewer
    rellipse(730, 424, 45, 55, -14, GOLD_L)
    ellipse(730, 438, 24, 28, PINK)                   # main pad
    for tx, ty in [(700, 392), (730, 382), (760, 394)]:
        ellipse(tx, ty, 12, 15, PINK)

    # collar + tag
    arc(512, 452, 118, 74, 18, 162, 30, INK)
    arc(512, 452, 118, 74, 18, 162, 20, RED)
    ellipse(512, 536, 21, 21, INK); ellipse(512, 536, 16, 16, (250, 205, 80))

    # ---- head ----
    rellipse(374, 338, 64, 132, 16, INK)              # ears
    rellipse(374, 338, 55, 123, 16, GOLD_D)
    rellipse(650, 338, 64, 132, -16, INK)
    rellipse(650, 338, 55, 123, -16, GOLD_D)
    ellipse(512, 322, 176, 158, INK)
    ellipse(512, 316, 167, 149, GOLD)
    ellipse(512, 238, 112, 56, GOLD_L)                # forehead light
    ellipse(408, 392, 30, 18, PINK)                   # cheeks
    ellipse(616, 392, 30, 18, PINK)
    # muzzle
    ellipse(512, 398, 100, 72, INK)
    ellipse(512, 394, 93, 65, CREAM)
    ellipse(512, 366, 44, 30, INK)                    # nose
    ellipse(496, 356, 14, 8, WHITE)
    line((512, 394), (512, 416), 7, INK)
    arc(488, 402, 26, 18, 15, 120, 7, INK)            # mouth: flat left,
    arc(540, 398, 30, 20, 30, 150, 8, INK)            # smirk curling right
    for dx, dy in [(-58, 392), (-46, 404), (58, 392), (46, 404)]:
        ellipse(512 + dx, dy, 4, 4, GOLD_D)           # whisker dots
    # eyes: half-lidded, pupils slid sideways (who, me?)
    for ex in (436, 588):
        ellipse(ex, 312, 38, 30, INK)
        ellipse(ex, 312, 32, 24, WHITE)
        ellipse(ex - 17, 316, 13, 15, INK)            # pupil looking away
        ellipse(ex - 21, 310, 4, 5, WHITE)
        poly([(ex - 40, 312), (ex + 40, 300), (ex + 40, 272), (ex - 40, 272)], GOLD)
        line((ex - 40, 312), (ex + 40, 300), 9, INK)  # heavy lid line
    arc(436, 262, 42, 22, 195, 335, 11, INK)          # brows: one arched higher
    arc(588, 248, 42, 24, 205, 345, 11, INK)

    # fluff beard along the jaw + tuft on the head (the giveaway)
    for bx, by, br in [(408, 448, 34), (452, 474, 38), (512, 484, 40),
                       (572, 474, 38), (616, 448, 34)]:
        ellipse(bx, by, br + 5, br * 0.85 + 5, INK)
    for bx, by, br in [(408, 448, 34), (452, 474, 38), (512, 484, 40),
                       (572, 474, 38), (616, 448, 34)]:
        ellipse(bx, by - 3, br, br * 0.85, FLUFF)
    cloud(566, 168, 52)                               # fluff wig tuft
    cloud(408, 196, 34)

    # ---- airborne + floor fluff ----
    cloud(168, 344, 46); cloud(862, 312, 50)
    cloud(136, 548, 40); cloud(888, 536, 42)
    cloud(806, 146, 42)
    cloud(196, 806, 72); cloud(838, 812, 76)
    cloud(512, 884, 62)
    for fx, fy, fr in [(316, 240, 17), (716, 224, 15), (120, 428, 14),
                       (912, 420, 16), (392, 120, 13), (648, 104, 14),
                       (282, 884, 16), (742, 890, 15), (96, 700, 15),
                       (928, 692, 14)]:
        ellipse(fx, fy, fr + 4, fr * 0.85 + 4, INK)
        ellipse(fx, fy - 2, fr, fr * 0.85, FLUFF)
    # escaped spring with a stuffing puff on top, front left
    spring = [(246 + (23 if i % 2 else -23), 748 - i * 19) for i in range(7)]
    pline(spring, 12, INK); pline(spring, 7, GREY)
    cloud(246, 600, 38)


def png_bytes():
    # box-downsample 2x
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((buf[i0 + ch] + buf[i0 + 3 + ch] +
                            buf[i1 + ch] + buf[i1 + 3 + ch] + 2) // 4)
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


if __name__ == "__main__":
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    with open(out, "wb") as f:
        f.write(png_bytes())
