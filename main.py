#!/usr/bin/env python3
"""The Fridge at 3 A.M. — the pickles' poker game, guarded by the milk.

Pure-stdlib raster painter: draws at 2x, box-downsamples, writes a PNG.
No dependencies, so it runs in any bare Python 3 sandbox.
"""
import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024     # final image size
CW, CH = W * S, H * S
px = bytearray(CW * CH * 3)


def blend(x, y, color, a=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        elif a > 0:
            px[i] = int(px[i] * (1 - a) + color[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + color[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + color[2] * a)


def span(x0, x1, y, color, a=1.0):
    """Fill one supersampled row segment [x0, x1] (final-image coords)."""
    iy = int(y)
    if iy < 0 or iy >= CH:
        return
    ix0 = max(0, int(x0 * S))
    ix1 = min(CW - 1, int(x1 * S))
    if ix1 < ix0:
        return
    if a >= 1.0:
        start = (iy * CW + ix0) * 3
        px[start:start + (ix1 - ix0 + 1) * 3] = bytes(color) * (ix1 - ix0 + 1)
    else:
        for x in range(ix0, ix1 + 1):
            blend(x, iy, color, a)


def rect(x0, y0, x1, y1, color, a=1.0):
    for y in range(int(y0 * S), int(y1 * S)):
        span(x0, x1, y, color, a)


def ellipse(cx, cy, rx, ry, color, a=1.0):
    for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (y / S - cy) / ry
        if abs(dy) > 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        span(cx - dx, cx + dx, y, color, a)


def ring(cx, cy, rx, ry, thick, color, a=1.0):
    for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        for x in range(int((cx - rx) * S), int((cx + rx) * S) + 1):
            dx = (x / S - cx) / rx
            dy = (y / S - cy) / ry
            d = dx * dx + dy * dy
            inner = 1.0 - thick / min(rx, ry)
            if inner * inner <= d <= 1.0:
                blend(x, y, color, a)


def polygon(points, color, a=1.0):
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        fy = y / S
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                nodes.append(x1 + (fy - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(nodes[i], nodes[i + 1], y, color, a)


def line(x1, y1, x2, y2, thick, color, a=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                thick / 2, thick / 2, color, a)


def rrect(x0, y0, x1, y1, r, color, a=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, a)
    rect(x0, y0 + r, x1, y1 - r, color, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color, a)


# palette
DARK = (10, 18, 38)
WALL = (26, 48, 84)
WALL2 = (34, 62, 104)
SHELF = (150, 190, 220)
SHELF_D = (90, 130, 170)
GLOW = (255, 226, 150)
CREAM = (255, 244, 214)
PICKLE = (86, 168, 62)
PICKLE_D = (52, 120, 40)
PICKLE_L = (140, 210, 96)
CHEESE = (250, 196, 64)
CHEESE_D = (222, 158, 36)
RED = (216, 64, 64)
WHITE = (250, 250, 246)
INK = (24, 28, 44)
MILK = (246, 248, 252)
MILK_BLUE = (70, 130, 210)
CAKE = (244, 160, 190)
BROWN = (110, 66, 38)


def background():
    rect(0, 0, W, H, DARK)
    # fridge cavity with a soft vertical falloff
    for y in range(60, 980):
        t = (y - 60) / 920
        c = tuple(int(WALL[i] * (1 - t) + (14, 26, 52)[i] * t) for i in range(3))
        rect(70, y, 954, y + 1, c)
    # side walls in perspective
    polygon([(70, 60), (150, 130), (150, 900), (70, 980)], WALL2)
    polygon([(954, 60), (874, 130), (874, 900), (954, 980)], WALL2)
    polygon([(70, 60), (954, 60), (874, 130), (150, 130)], (44, 76, 122))
    polygon([(70, 980), (954, 980), (874, 900), (150, 900)], (16, 30, 58))
    # bulb glow, top centre
    for r, a in ((430, 0.10), (320, 0.12), (220, 0.14), (130, 0.18)):
        ellipse(512, 150, r, r * 0.72, GLOW, a)
    ellipse(512, 128, 34, 26, (255, 240, 190))
    ellipse(512, 128, 18, 14, (255, 252, 230))
    rect(496, 92, 528, 108, (200, 210, 225))
    # fridge door frame: a plain rectangular rim, brighter on the left
    rect(44, 34, 980, 62, (196, 214, 232))
    rect(44, 962, 980, 990, (150, 176, 205))
    rect(44, 34, 72, 990, (210, 226, 242))
    rect(952, 34, 980, 990, (140, 166, 196))
    # shelves
    for y in (352, 900):
        rect(150, y, 874, y + 14, SHELF)
        rect(150, y + 14, 874, y + 20, SHELF_D)


def eyes(cx, cy, gap=17, r=10, look=(0, 0), sleepy=False):
    for s in (-1, 1):
        ellipse(cx + s * gap, cy, r, r, WHITE)
        ellipse(cx + s * gap + look[0], cy + look[1], r * 0.48, r * 0.48, INK)
        if sleepy:
            rect(cx + s * gap - r, cy - r, cx + s * gap + r, cy - r * 0.25, PICKLE)


def pickle(cx, cy, h, flip=1, look=(0, 0), hat=None, cards=True):
    w = h * 0.34
    ellipse(cx, cy + h * 0.52, w * 0.72, 12, (0, 0, 0), 0.25)   # shadow
    rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, w / 2, PICKLE)
    rrect(cx - w / 2, cy - h / 2, cx - w / 2 + w * 0.34, cy + h / 2, w * 0.17, PICKLE_L, 0.55)
    for bx, by in ((-0.22, -0.28), (0.18, -0.05), (-0.1, 0.22), (0.24, 0.34)):
        ellipse(cx + bx * w, cy + by * h, 5, 7, PICKLE_D, 0.7)
    eyes(cx, cy - h * 0.30, gap=w * 0.22, r=w * 0.15, look=look)
    # worried / sly mouth
    line(cx - 12, cy - h * 0.13, cx + 12, cy - h * 0.16, 5, INK)
    # arms reaching to the table
    line(cx + flip * w * 0.4, cy + h * 0.05, cx + flip * w * 1.15, cy + h * 0.30, 13, PICKLE_D)
    ellipse(cx + flip * w * 1.18, cy + h * 0.31, 11, 11, PICKLE)
    if cards:
        hx, hy = cx + flip * w * 1.05, cy + h * 0.22
        for k in range(3):
            tilt = (k - 1) * 9 * flip
            ox = hx + (k - 1) * 30
            polygon([(ox - 21, hy + 30), (ox - 21 + tilt, hy - 34),
                     (ox + 21 + tilt, hy - 34), (ox + 21, hy + 30)], WHITE)
            polygon([(ox - 21, hy + 30), (ox - 21 + tilt, hy - 34),
                     (ox - 15 + tilt, hy - 34), (ox - 15, hy + 30)], (214, 220, 230))
            ellipse(ox + tilt / 2, hy - 2, 7, 9, RED if k != 1 else INK)
            ellipse(ox + tilt / 2 - 11, hy - 22, 4, 5, RED if k != 1 else INK)
    if hat == "cap":
        ellipse(cx, cy - h * 0.5, w * 0.62, 20, RED)
        rect(cx - w * 0.62, cy - h * 0.52, cx + w * 0.62, cy - h * 0.44, RED)
        ellipse(cx + flip * w * 0.75, cy - h * 0.46, 30, 9, (170, 40, 40))
    elif hat == "shades":
        rrect(cx - w * 0.42, cy - h * 0.38, cx + w * 0.42, cy - h * 0.22, 10, INK)
        line(cx - w * 0.3, cy - h * 0.34, cx - w * 0.05, cy - h * 0.26, 5, (150, 200, 240))


def cheese_table(cx, cy):
    ellipse(cx, cy + 118, 300, 42, (0, 0, 0), 0.3)
    ellipse(cx, cy + 62, 292, 96, CHEESE_D)          # rind side
    ellipse(cx, cy + 30, 292, 96, CHEESE)            # top
    for hx, hy, r in ((-170, 6, 34), (60, -28, 26), (180, 34, 30),
                      (-40, 58, 22), (120, 66, 16), (-230, 44, 18)):
        ellipse(cx + hx, cy + hy, r, r * 0.55, CHEESE_D, 0.85)
        ellipse(cx + hx, cy + hy - 4, r * 0.8, r * 0.42, (238, 176, 48))
    # poker chips: peas and olive slices
    chips = [(-90, 18, RED), (-58, 30, MILK_BLUE), (30, 8, RED),
             (66, 26, (60, 170, 90)), (0, 44, (240, 240, 240)), (-120, 44, (60, 170, 90))]
    for dx, dy, c in chips:
        ellipse(cx + dx, cy + dy + 7, 24, 10, tuple(max(0, v - 50) for v in c))
        ellipse(cx + dx, cy + dy, 24, 10, c)
        ellipse(cx + dx, cy + dy, 11, 5, WHITE, 0.85)
    # face-up cards in the middle
    for k, (dx, dy, suit) in enumerate(((-46, -6, RED), (6, -14, INK), (58, -4, RED))):
        polygon([(cx + dx - 26, cy + dy + 30), (cx + dx - 18, cy + dy - 34),
                 (cx + dx + 30, cy + dy - 26), (cx + dx + 22, cy + dy + 38)], WHITE)
        ellipse(cx + dx + 2, cy + dy + 2, 9, 11, suit)


def milk_guard(cx, cy):
    ellipse(cx, cy + 210, 92, 16, (0, 0, 0), 0.3)
    polygon([(cx - 74, cy - 120), (cx, cy - 196), (cx + 74, cy - 120)], MILK)  # gable
    polygon([(cx, cy - 196), (cx + 74, cy - 120), (cx + 74, cy + 200), (cx, cy + 200)], (222, 232, 244))
    rect(cx - 74, cy - 120, cx, cy + 200, MILK)
    rect(cx - 74, cy - 30, cx + 74, cy + 66, MILK_BLUE)
    ellipse(cx, cy + 18, 34, 34, WHITE)
    ellipse(cx, cy + 18, 20, 20, MILK_BLUE)
    eyes(cx, cy - 84, gap=24, r=13, look=(-4, 2))
    line(cx - 16, cy - 48, cx + 16, cy - 48, 6, INK)   # stern mouth
    line(cx - 58, cy - 120, cx + 58, cy - 120, 7, (190, 205, 225))
    # arm holding a flashlight toward the game
    line(cx - 70, cy + 40, cx - 138, cy + 86, 16, (200, 214, 232))
    polygon([(cx - 150, cy + 66), (cx - 116, cy + 78), (cx - 122, cy + 112), (cx - 156, cy + 100)], (70, 78, 96))
    polygon([(cx - 156, cy + 66), (cx - 430, cy - 60), (cx - 430, cy + 190), (cx - 156, cy + 104)], GLOW, 0.20)


def cake_sneak(cx, cy):
    ellipse(cx, cy + 96, 110, 15, (0, 0, 0), 0.3)
    polygon([(cx - 96, cy + 88), (cx + 84, cy + 88), (cx + 30, cy - 84), (cx - 40, cy - 84)], CAKE)
    polygon([(cx - 96, cy + 88), (cx + 84, cy + 88), (cx + 66, cy + 34), (cx - 76, cy + 34)], (250, 205, 220))
    rect(cx - 44, cy - 96, cx + 34, cy - 72, (255, 240, 246))     # frosting cap
    ellipse(cx - 6, cy - 108, 20, 20, RED)                        # cherry
    line(cx - 6, cy - 124, cx + 10, cy - 142, 5, PICKLE_D)
    eyes(cx - 12, cy - 18, gap=20, r=11, look=(5, -2))
    line(cx - 26, cy + 16, cx + 2, cy + 10, 5, INK)
    # tiptoe legs
    line(cx - 40, cy + 88, cx - 56, cy + 118, 11, BROWN)
    line(cx + 30, cy + 88, cx + 52, cy + 112, 11, BROWN)


def top_shelf():
    # sleeping leftovers up top, one eye open
    rrect(196, 268, 356, 352, 16, (120, 170, 200), 0.9)      # tub
    rrect(186, 248, 366, 276, 12, (90, 140, 180))
    eyes(276, 306, gap=22, r=11, look=(4, 3), sleepy=True)
    line(258, 332, 294, 332, 5, INK)
    # jam jar with a nightcap
    rrect(664, 236, 764, 352, 18, (190, 44, 70))
    rect(656, 218, 772, 242, (240, 200, 80))
    eyes(714, 292, gap=20, r=10, look=(-4, 2))
    ellipse(714, 326, 13, 9, INK)
    polygon([(676, 222), (752, 222), (790, 160)], (90, 70, 170))
    ellipse(792, 158, 15, 15, WHITE)
    # eggs in a carton, one awake
    rrect(420, 300, 604, 352, 12, (196, 164, 120))
    for i, ex in enumerate((456, 512, 568)):
        ellipse(ex, 292, 27, 34, CREAM)
    eyes(512, 288, gap=11, r=7, look=(0, 3))


def clock():
    ellipse(806, 196, 46, 46, WHITE)
    ring(806, 196, 46, 46, 7, INK)
    line(806, 196, 806, 166, 7, INK)      # minute hand up: :00
    line(806, 196, 834, 196, 8, RED)      # hour hand right: 3 a.m.
    ellipse(806, 196, 6, 6, INK)


def draw():
    background()
    top_shelf()
    clock()
    # back-row pickles behind the table
    pickle(330, 520, 250, flip=1, look=(4, 3), hat="cap")
    pickle(640, 512, 262, flip=-1, look=(-4, 3), hat="shades")
    cheese_table(486, 700)
    # front pickle, back three-quarter to us, holding cards up
    pickle(238, 742, 300, flip=1, look=(5, -2))
    milk_guard(858, 652)
    cake_sneak(692, 792)
    # scattered peas on the floor shelf
    for gx, gy in ((420, 880), (560, 892), (660, 876)):
        ellipse(gx, gy, 13, 13, (96, 190, 80))
        ellipse(gx - 4, gy - 4, 4, 4, (180, 235, 150))


def save(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += px[i]
                    acc[1] += px[i + 1]
                    acc[2] += px[i + 2]
            n = S * S
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    draw()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    print("wrote", out, save(out), "bytes")
