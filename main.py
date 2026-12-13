import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def px(x, y, c, a=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a == 255:
            buf[i:i + 3] = bytes(c)
        else:
            for k in range(3):
                buf[i + k] = (c[k] * a + buf[i + k] * (255 - a)) // 255


def rect(x0, y0, x1, y1, c, a=255):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            px(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            px(x, y, c, a)


def ring(cx, cy, rx, ry, thick, c, a=255):
    for y in range(int(cy - ry - thick), int(cy + ry + thick) + 1):
        for x in range(int(cx - rx - thick), int(cx + rx + thick) + 1):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if 0.82 < d < 1.18:
                px(x, y, c, a)


def poly(pts, c, a=255):
    ys = [p[1] for p in pts]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                px(x, y, c, a)


def line(x0, y0, x1, y1, thick, c, a=255):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = thick // 2
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s // steps
        y = y0 + (y1 - y0) * s // steps
        ellipse(x, y, r, r, c, a)


def arc(cx, cy, r, a0, a1, thick, c):
    steps = 90
    prev = None
    for s in range(steps + 1):
        t = a0 + (a1 - a0) * s / steps
        p = (int(cx + r * math.cos(t)), int(cy + r * math.sin(t)))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self, n):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s % n


def pawprint(cx, cy, scale, c, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(dx, dy):
        return int(cx + dx * ca - dy * sa), int(cy + dx * sa + dy * ca)
    bx, by = rot(0, int(14 * scale))
    ellipse(bx, by, int(26 * scale), int(20 * scale), c)
    for dx, dy in ((-30, -12), (-11, -24), (11, -24), (30, -12)):
        tx, ty = rot(int(dx * scale), int(dy * scale))
        ellipse(tx, ty, int(10 * scale), int(14 * scale), c)


def scene():
    rng = Rng(20261213)
    # kitchen wall: warm vertical gradient + wallpaper diamonds
    for y in range(0, 700):
        t = y / 700
        c = (int(246 - 38 * t), int(222 - 44 * t), int(184 - 40 * t))
        rect(0, y, W, y + 1, c)
    for gy in range(40, 680, 72):
        for gx in range(36, 1024, 72):
            off = 36 if (gy // 72) % 2 else 0
            poly([(gx + off, gy - 13), (gx + off + 13, gy),
                  (gx + off, gy + 13), (gx + off - 13, gy)],
                 (226, 190, 150), 90)
            ellipse(gx + off, gy, 3, 3, (198, 150, 108), 120)
    # window with daylight, left
    rect(64, 70, 330, 430, (120, 84, 58))
    rect(84, 90, 310, 410, (176, 216, 232))
    for i in range(46):
        x = 90 + rng.next(214)
        ellipse(x, 100 + rng.next(120), 26 + rng.next(30), 10, (240, 248, 250), 130)
    ellipse(252, 152, 40, 40, (252, 226, 130))
    ellipse(252, 152, 58, 58, (252, 226, 130), 60)
    rect(188, 90, 206, 410, (120, 84, 58))
    rect(84, 238, 310, 256, (120, 84, 58))
    poly([(64, 70), (150, 70), (118, 430), (64, 430)], (178, 62, 66))
    poly([(330, 70), (244, 70), (276, 430), (330, 430)], (178, 62, 66))
    for i in range(9):
        line(84 + i * 8, 84, 76 + i * 6, 416, 5, (146, 44, 50), 160)
        line(310 - i * 8, 84, 318 - i * 6, 416, 5, (146, 44, 50), 160)
    # tilted fish picture, right wall: the portrait saw everything
    poly([(742, 96), (962, 128), (936, 330), (716, 298)], (104, 70, 44))
    poly([(762, 118), (940, 144), (918, 306), (740, 280)], (214, 232, 226))
    ellipse(838, 212, 62, 30, (86, 150, 178))
    poly([(894, 212), (934, 182), (930, 244)], (86, 150, 178))
    ellipse(806, 204, 7, 7, (30, 40, 48))
    arc(786, 220, 16, 2.6, 4.4, 5, (52, 104, 132))
    for i in range(5):
        ellipse(776 + i * 34, 158 + (i % 2) * 16, 6, 6, (150, 196, 214), 170)
    # shelf with surviving jars
    rect(690, 408, 980, 428, (130, 90, 58))
    for jx, jc in ((716, (196, 84, 60)), (806, (232, 166, 64)), (896, (120, 168, 96))):
        rect(jx, 330, jx + 62, 408, jc)
        rect(jx - 4, 316, jx + 66, 334, (90, 60, 44))
        rect(jx + 8, 342, jx + 20, 396, (255, 255, 255), 70)
    # floorboards
    for y in range(700, H):
        t = (y - 700) / 324
        rect(0, y, W, y + 1, (int(176 - 40 * t), int(124 - 30 * t), int(82 - 20 * t)))
    for i in range(9):
        y = 706 + i * 40
        line(0, y, W, y, 4, (118, 78, 48))
    for i in range(14):
        x = i * 78 - 40
        line(x, 700, x - 90, H, 4, (128, 86, 52), 170)
    for i in range(420):
        x, y = rng.next(W), 706 + rng.next(312)
        line(x, y, x + 24 + rng.next(60), y, 2, (150, 104, 64), 90)
    # round rug under the accused
    ellipse(560, 884, 360, 118, (150, 52, 58))
    ellipse(560, 884, 322, 102, (196, 92, 84))
    ellipse(560, 884, 278, 86, (232, 196, 150))
    ellipse(560, 884, 228, 68, (168, 70, 72))
    for i in range(48):
        t = i * math.pi / 24
        ellipse(int(560 + 300 * math.cos(t)), int(884 + 94 * math.sin(t)),
                9, 5, (246, 226, 180), 200)
    # soft shadow
    ellipse(566, 928, 240, 44, (70, 40, 34), 110)
    # ---- THE CRIME SCENE: smashed jam jar, lower left ----
    jam = (178, 26, 44)
    jam_hi = (224, 62, 78)
    ellipse(196, 902, 150, 42, jam)
    ellipse(196, 896, 118, 32, jam_hi)
    for dx, dy, r in ((-150, 18, 26), (148, 10, 30), (-96, 44, 20),
                      (104, 42, 22), (10, 56, 26), (-186, -6, 16)):
        ellipse(196 + dx, 902 + dy, r, r // 2, jam)
    # jar on its side, lid rolled away
    poly([(128, 806), (262, 838), (246, 906), (112, 874)], (206, 228, 232), 190)
    poly([(140, 820), (248, 846), (238, 890), (130, 864)], jam, 215)
    ellipse(254, 872, 20, 36, (226, 240, 242), 210)
    ellipse(254, 872, 12, 26, jam)
    ellipse(96, 946, 44, 16, (196, 44, 52))
    ellipse(96, 942, 44, 14, (228, 84, 88))
    for i in range(12):
        x = 84 + rng.next(24)
        line(x, 934, x, 952, 3, (150, 34, 44))
    # glass shards catching light
    for sx, sy, s in ((330, 872, 34), (300, 930, 26), (368, 924, 22),
                      (118, 790, 20), (282, 800, 18)):
        poly([(sx, sy), (sx + s, sy + s // 3), (sx + s // 3, sy + s)],
             (222, 242, 246), 220)
        line(sx, sy, sx + s // 3, sy + s, 3, (255, 255, 255))
    # ---- pawprint trail: jar -> cat. The prosecution rests. ----
    trail = [(318, 952, 0.8, 0.55), (388, 976, 0.86, 0.3),
             (452, 962, 0.92, 0.1)]
    for cx, cy, sc, ang in trail:
        pawprint(cx, cy, sc, jam, ang)
        pawprint(cx - 3, cy - 3, sc * 0.55, jam_hi, ang)
    # ---- THE ACCUSED: saintly, haloed, one paw raised in oath ----
    fur = (238, 146, 56)
    fur_dark = (206, 104, 34)
    cream = (252, 236, 210)
    # tail curled around the front, striped, tip dipped in jam
    prev = None
    for s in range(61):
        t = math.pi * s / 60
        p = (int(560 + 238 * math.cos(t)), int(876 + 66 * math.sin(t)))
        if prev:
            line(prev[0], prev[1], p[0], p[1], 46, fur)
        prev = p
    for t in (0.45, 0.85, 1.25, 1.65, 2.05, 2.45):
        x = int(560 + 238 * math.cos(t))
        y = int(876 + 66 * math.sin(t))
        line(x - 6, y - 20, x + 6, y + 20, 12, fur_dark)
    ellipse(330, 892, 32, 24, jam)
    ellipse(322, 884, 17, 11, jam_hi)
    # body
    ellipse(560, 720, 168, 196, fur)
    ellipse(560, 764, 104, 142, cream)
    # haunches
    ellipse(420, 852, 82, 66, fur)
    ellipse(700, 852, 82, 66, fur)
    for hx in (420, 700):
        for i in range(3):
            arc(hx, 852, 44 + i * 16, 3.4, 5.9, 9, fur_dark)
    # front leg down: the guilty paw, still red
    line(496, 748, 478, 908, 62, fur)
    ellipse(478, 916, 52, 30, fur)
    ellipse(478, 922, 50, 26, jam)
    for dx in (-32, -11, 11, 32):
        ellipse(478 + dx, 900, 13, 16, jam)
        ellipse(478 + dx - 3, 894, 5, 6, jam_hi)
    # raised oath paw, outlined so the arm reads against the head
    line(628, 706, 734, 546, 66, fur_dark)
    line(636, 700, 742, 540, 54, fur)
    ellipse(752, 522, 46, 52, fur)
    for dx, dy in ((-30, -34), (-10, -46), (12, -46), (32, -32)):
        ellipse(752 + dx, 522 + dy, 15, 20, fur)
        ellipse(752 + dx, 522 + dy - 6, 7, 9, (244, 178, 178))
    ellipse(752, 532, 20, 24, (244, 178, 178))
    for i in range(3):
        line(676 + i * 22, 648 - i * 30, 700 + i * 22, 622 - i * 30, 10, fur_dark)
    # head
    poly([(452, 452), (478, 330), (548, 420)], fur)
    poly([(668, 452), (642, 330), (572, 420)], fur)
    poly([(472, 430), (486, 362), (526, 416)], (246, 186, 186))
    poly([(648, 430), (634, 362), (594, 416)], (246, 186, 186))
    ellipse(560, 500, 150, 128, fur)
    # forehead stripes
    for dx in (-52, -18, 18, 52):
        line(560 + dx, 392, 560 + dx, 438, 13, fur_dark)
    for side in (-1, 1):
        for i in range(3):
            line(560 + side * 118, 486 + i * 30,
                 560 + side * 146, 478 + i * 30, 9, fur_dark)
    # muzzle: cream, serene — with jam on one whisker side
    ellipse(560, 562, 88, 58, cream)
    ellipse(616, 592, 24, 14, jam, 225)
    ellipse(636, 578, 10, 8, jam)
    # closed, blameless eyes
    arc(498, 500, 34, 0.25, math.pi - 0.25, 10, (84, 48, 30))
    arc(622, 500, 34, 0.25, math.pi - 0.25, 10, (84, 48, 30))
    # nose + tiny innocent smile
    poly([(544, 540), (576, 540), (560, 558)], (226, 110, 128))
    arc(544, 556, 18, 0.3, 2.4, 7, (120, 66, 48))
    arc(578, 556, 18, 0.7, 2.85, 7, (120, 66, 48))
    # whiskers, one tipped red
    for side in (-1, 1):
        for i, dy in enumerate((-14, 2, 18)):
            x0 = 560 + side * 62
            x1 = 560 + side * 196
            line(x0, 552 + dy, x1, 540 + dy * 2, 5, (255, 252, 244))
    ellipse(646, 590, 7, 5, jam)
    # halo, slightly tilted, glowing
    ring(560, 318, 104, 30, 22, (250, 214, 92), 70)
    ring(560, 318, 104, 30, 13, (252, 224, 116))
    ring(560, 314, 104, 30, 5, (255, 244, 190))
    # fur strokes for texture
    for i in range(520):
        x = 410 + rng.next(300)
        y = 630 + rng.next(290)
        if ((x - 560) / 170) ** 2 + ((y - 760) / 190) ** 2 < 1:
            line(x, y, x + rng.next(7) - 3, y + 8 + rng.next(10), 2,
                 fur_dark if rng.next(2) else (250, 178, 96), 70)
    # light rays from window
    for i in range(5):
        poly([(120 + i * 44, 120), (170 + i * 44, 120),
              (560 + i * 60, 900), (430 + i * 60, 900)],
             (255, 244, 200), 26)
    # painterly grain over every pixel: rich texture, deterministic
    for y in range(H):
        base = y * W * 3
        for x in range(W):
            if x % 2 or y % 2:
                continue
            d = rng.next(21) - 10
            d2 = rng.next(7) - 3
            j = base + x * 3
            buf[j] = max(0, min(255, buf[j] + d))
            buf[j + 1] = max(0, min(255, buf[j + 1] + d + d2))
            buf[j + 2] = max(0, min(255, buf[j + 2] + d - d2))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
