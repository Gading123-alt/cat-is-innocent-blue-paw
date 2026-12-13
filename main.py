"""The Frosting Mustache: a perfectly innocent cat, one missing cake slice.

Stdlib-only flat-shape rasterizer. Draws at 2x and box-downscales to a
1024x1024 PNG so edges stay clean at thumbnail size. Deterministic:
same bytes on every run.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
buf = bytearray(CW * CH * 3)


def put(x, y, rgb):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        buf[i:i + 3] = bytes(rgb)


def rect(x0, y0, x1, y1, rgb):
    x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
    row = bytes(rgb) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, rgb):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS)
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for y in range(max(0, y0), min(CH, y1)):
        dy = ((y / SS) - cy) / ry
        if abs(dy) >= 1:
            continue
        half = rx * math.sqrt(1 - dy * dy)
        xa, xb = int((cx - half) * SS), int((cx + half) * SS)
        row = bytes(rgb) * max(0, xb - xa)
        i = (y * CW + max(0, xa)) * 3
        buf[i:i + len(row)] = row


def polygon(points, rgb):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            xa, xb = max(0, int(a)), min(CW, int(b))
            row = bytes(rgb) * max(0, xb - xa)
            i = (y * CW + xa) * 3
            buf[i:i + len(row)] = row


def line(x1, y1, x2, y2, width, rgb):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    r = width / 2
    for s in range(steps + 1):
        t = s / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, rgb)


def arc(cx, cy, rx, ry, a0, a1, width, rgb):
    steps = max(8, int(abs(a1 - a0) * 60))
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, rgb)
        prev = p


# Palette: deep teal wall so the orange cat and pink frosting pop.
WALL = (24, 78, 92)
WALL_D = (17, 60, 72)
FLOOR = (238, 205, 160)
FLOOR_D = (222, 184, 132)
CREAM = (255, 244, 222)
ORANGE = (244, 140, 52)
ORANGE_D = (214, 104, 34)
ORANGE_L = (255, 183, 102)
PINK = (247, 108, 160)
PINK_D = (224, 72, 132)
PINK_L = (255, 178, 208)
INK = (46, 34, 40)
GOLD = (255, 196, 64)
WHITE = (255, 252, 246)
RED = (214, 48, 70)
TEAL_L = (64, 170, 178)


def scene():
    # Room: wall, floor, skirting, party bunting, spotlight behind cat.
    rect(0, 0, 1024, 760, WALL)
    rect(0, 760, 1024, 1024, FLOOR)
    rect(0, 744, 1024, 762, WALL_D)
    for x in range(0, 1024, 170):
        line(x, 1024, x + 90, 762, 5, FLOOR_D)
    ellipse(700, 470, 330, 400, (33, 98, 112))
    ellipse(700, 470, 262, 330, (43, 118, 130))
    for i, col in enumerate([PINK, GOLD, TEAL_L, RED, PINK_L, GOLD, TEAL_L]):
        x = 40 + i * 140
        polygon([(x, 26), (x + 96, 26), (x + 48, 118)], col)
    arc(512, -140, 560, 190, 0.25, math.pi - 0.25, 6, CREAM)

    # Table (left) holding the evidence.
    rect(88, 636, 452, 664, (122, 76, 52))
    rect(116, 664, 148, 884, (102, 62, 42))
    rect(392, 664, 424, 884, (102, 62, 42))
    ellipse(270, 646, 196, 30, WHITE)
    ellipse(270, 640, 196, 30, (232, 238, 244))

    # Cake: two pink layers, one wedge cleanly missing at front-right.
    rect(128, 528, 412, 640, PINK)
    ellipse(270, 640, 142, 26, PINK_D)
    rect(128, 528, 412, 556, PINK_L)
    ellipse(270, 528, 142, 34, PINK_L)
    # Missing wedge: cut a cream wedge out of the front, show sponge inside.
    polygon([(270, 528), (412, 576), (412, 640), (318, 640)], CREAM)
    polygon([(270, 528), (412, 576), (398, 596), (292, 552)], (255, 226, 170))
    line(270, 528, 318, 640, 7, PINK_D)
    line(412, 576, 412, 640, 7, PINK_D)
    # Drips of frosting down the cake sides.
    for x, ln in [(150, 44), (196, 66), (238, 40), (352, 58), (392, 38)]:
        line(x, 540, x, 540 + ln, 20, WHITE)
        ellipse(x, 546 + ln, 11, 13, WHITE)
    # Cherries and sprinkles on top.
    for x, y in [(176, 508), (238, 492), (316, 500), (372, 520)]:
        ellipse(x, y, 20, 20, RED)
        ellipse(x - 6, y - 7, 6, 6, (255, 150, 160))
        arc(x, y - 18, 14, 12, -2.6, -0.6, 5, (70, 130, 70))
    for x, y, col in [(150, 596, GOLD), (205, 612, TEAL_L), (255, 592, RED),
                      (170, 566, TEAL_L), (228, 572, GOLD)]:
        line(x, y, x + 20, y + 8, 8, col)
    # Two candles left standing; the third is missing from the cake.
    for x in (196, 300):
        rect(x - 11, 428, x + 11, 502, TEAL_L)
        for yy in range(438, 498, 20):
            line(x - 11, yy, x + 11, yy + 10, 7, WHITE)
        ellipse(x, 408, 13, 22, GOLD)
        ellipse(x, 414, 6, 11, (255, 240, 180))
    ellipse(356, 516, 26, 10, PINK_D)  # empty candle socket in the frosting

    # THE CAT: huge, prim, chin up, eyes serenely closed.
    # Tail curled around the front, frosting on its tip.
    arc(716, 838, 218, 92, 0.15, math.pi - 0.35, 56, ORANGE)
    arc(716, 838, 218, 92, 0.15, math.pi - 0.35, 56, ORANGE)
    for a in (0.55, 1.0, 1.45, 1.9, 2.35):
        x, y = 716 + 218 * math.cos(a), 838 + 92 * math.sin(a)
        line(x, y - 24, x, y + 24, 13, ORANGE_D)
    ellipse(512, 884, 40, 34, PINK)  # tail tip dunked in frosting
    # Body: sitting pear, round guilty belly.
    ellipse(712, 716, 196, 218, ORANGE)
    ellipse(712, 762, 128, 150, CREAM)
    ellipse(712, 806, 104, 96, (255, 236, 204))
    # Front legs together, paws neat; one paw still pink.
    rect(648, 748, 700, 916, ORANGE)
    rect(724, 748, 776, 916, ORANGE)
    ellipse(674, 922, 42, 26, ORANGE_L)
    ellipse(750, 922, 42, 26, PINK)
    line(674, 908, 674, 934, 6, ORANGE_D)
    line(750, 908, 750, 934, 6, PINK_D)
    # Ears.
    polygon([(560, 392), (592, 238), (676, 330)], ORANGE)
    polygon([(864, 392), (832, 238), (748, 330)], ORANGE)
    polygon([(584, 366), (602, 282), (648, 336)], PINK_L)
    polygon([(840, 366), (822, 282), (776, 336)], PINK_L)
    # Head.
    ellipse(712, 442, 196, 168, ORANGE)
    ellipse(712, 512, 118, 84, CREAM)
    # Forehead stripes.
    for dx in (-64, 0, 64):
        line(712 + dx, 292, 712 + dx, 348, 16, ORANGE_D)
    for dx in (-150, 150):
        line(712 + dx, 420, 712 + dx * 0.82, 436, 13, ORANGE_D)
        line(712 + dx, 472, 712 + dx * 0.82, 484, 13, ORANGE_D)
    # Eyes closed in perfect innocence; raised brows.
    arc(632, 440, 44, 30, 0.15 * math.pi, 0.85 * math.pi, 13, INK)
    arc(792, 440, 44, 30, 0.15 * math.pi, 0.85 * math.pi, 13, INK)
    arc(632, 404, 40, 22, 1.15 * math.pi, 1.85 * math.pi, 9, ORANGE_D)
    arc(792, 404, 40, 22, 1.15 * math.pi, 1.85 * math.pi, 9, ORANGE_D)
    # Nose and smug little mouth.
    polygon([(694, 500), (730, 500), (712, 522)], PINK_D)
    arc(690, 522, 24, 18, 0.1 * math.pi, 0.9 * math.pi, 8, INK)
    arc(734, 522, 24, 18, 0.1 * math.pi, 0.9 * math.pi, 8, INK)
    # Whiskers, one carrying a blob of frosting.
    for sx, sy, ex, ey in [(596, 500, 472, 478), (596, 528, 478, 540),
                           (828, 500, 952, 478), (828, 528, 946, 540)]:
        line(sx, sy, ex, ey, 7, WHITE)
    ellipse(902, 488, 20, 16, PINK)
    # THE CLUE: a thick pink frosting mustache, dripping.
    ellipse(664, 548, 58, 26, PINK)
    ellipse(760, 548, 58, 26, PINK)
    ellipse(712, 536, 40, 24, PINK)
    for x, ln in [(632, 40), (676, 58), (748, 52), (792, 36)]:
        line(x, 556, x, 556 + ln, 18, PINK)
        ellipse(x, 562 + ln, 10, 12, PINK)
    ellipse(712, 592, 30, 20, PINK_L)
    # Halo, tilted; the missing candle stuck in a frosting dollop beside it.
    arc(668, 196, 96, 30, 0, 2 * math.pi, 15, GOLD)
    ellipse(806, 268, 44, 26, PINK)
    rect(792, 168, 820, 258, TEAL_L)
    for yy in range(182, 250, 20):
        line(792, yy, 820, yy + 10, 8, WHITE)
    ellipse(806, 146, 14, 24, GOLD)
    ellipse(806, 153, 7, 12, (255, 240, 180))
    # A cherry perched on the other ear, for no reason at all.
    ellipse(566, 300, 24, 24, RED)
    ellipse(558, 292, 7, 7, (255, 150, 160))
    # Pink pawprint trail across the front floor: table -> the cat's paw.
    for x, y, s in [(408, 922, 0.95), (486, 964, 1.05), (566, 928, 1.0)]:
        ellipse(x, y, 26 * s, 20 * s, PINK)
        for dx, dy in [(-30, -22), (-10, -32), (12, -32), (30, -20)]:
            ellipse(x + dx * s, y + dy * s, 10 * s, 13 * s, PINK)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for c in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + c
                    s += buf[base] + buf[base + 3]
                out[i + c] = s // (SS * SS)
    return out


def png(rgb):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rgb[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    scene()
    data = png(downscale())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
