import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2
SW = W * SS
SH = H * SS
buf = bytearray(SW * SH * 3)


def blend(x, y, color, alpha=1.0):
    if x < 0 or y < 0 or x >= SW or y >= SH:
        return
    i = (y * SW + x) * 3
    if alpha >= 1.0:
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]
    else:
        keep = 1.0 - alpha
        buf[i] = int(buf[i] * keep + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * keep + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * keep + color[2] * alpha)


def span(x0, x1, y, color, alpha=1.0):
    x0 = max(0, x0)
    x1 = min(SW, x1)
    if x1 <= x0 or y < 0 or y >= SH:
        return
    start = (y * SW + x0) * 3
    end = (y * SW + x1) * 3
    if alpha >= 1.0:
        buf[start:end] = bytes(color) * (x1 - x0)
    else:
        keep = 1.0 - alpha
        for i in range(start, end, 3):
            buf[i] = int(buf[i] * keep + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * keep + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * keep + color[2] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(int(y0 * SS), int(y1 * SS)):
        span(int(x0 * SS), int(x1 * SS), y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    if rot == 0.0:
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS)):
            py = (y / SS - cy) / ry
            if abs(py) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - py * py)
            span(int((cx - dx) * SS), int((cx + dx) * SS), y, color, alpha)
        return
    cr = math.cos(rot)
    sr = math.sin(rot)
    reach = max(rx, ry) + 2
    x_lo = int((cx - reach) * SS)
    x_hi = int((cx + reach) * SS)
    y_lo = int((cy - reach) * SS)
    y_hi = int((cy + reach) * SS)
    for y in range(y_lo, y_hi):
        py = y / SS - cy
        for x in range(x_lo, x_hi):
            px = x / SS - cx
            u = (px * cr + py * sr) / rx
            v = (-px * sr + py * cr) / ry
            if u * u + v * v <= 1.0:
                blend(x, y, color, alpha)


def ring(cx, cy, rx, ry, width, color, alpha=1.0, rot=0.0):
    cr = math.cos(rot)
    sr = math.sin(rot)
    reach = max(rx, ry) + width + 2
    for y in range(int((cy - reach) * SS), int((cy + reach) * SS)):
        py = y / SS - cy
        for x in range(int((cx - reach) * SS), int((cx + reach) * SS)):
            px = x / SS - cx
            u = (px * cr + py * sr) / rx
            v = (-px * sr + py * cr) / ry
            d = math.sqrt(u * u + v * v)
            if abs(d - 1.0) * min(rx, ry) <= width / 2:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    for y in range(int(min(ys) * SS), int(max(ys) * SS)):
        py = y / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                nodes.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(int(nodes[i] * SS), int(nodes[i + 1] * SS), y, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color, alpha)


def curve(points, width, color, alpha=1.0):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0],
             points[i + 1][1], width, color, alpha)


def pawprint(cx, cy, size, rot, color):
    cr = math.cos(rot)
    sr = math.sin(rot)

    def place(dx, dy, rx, ry):
        ellipse(cx + dx * cr - dy * sr, cy + dx * sr + dy * cr,
                rx, ry, color, 0.92, rot)

    place(0, size * 0.34, size * 0.52, size * 0.42)
    place(-size * 0.62, -size * 0.28, size * 0.20, size * 0.27)
    place(-size * 0.22, -size * 0.48, size * 0.21, size * 0.29)
    place(size * 0.22, -size * 0.48, size * 0.21, size * 0.29)
    place(size * 0.62, -size * 0.28, size * 0.20, size * 0.27)


CREAM = (250, 238, 214)
PEACH = (246, 205, 160)
FLOOR = (38, 105, 110)
FLOOR_DARK = (28, 82, 88)
RUG = (196, 74, 74)
RUG_IN = (222, 112, 96)
ORANGE = (238, 138, 52)
ORANGE_DARK = (198, 96, 34)
ORANGE_LIGHT = (252, 176, 92)
BELLY = (255, 236, 205)
PINK = (244, 150, 158)
INK = (42, 34, 38)
BLUE = (28, 92, 235)
BLUE_LIGHT = (86, 150, 255)
BLUE_DARK = (18, 62, 180)
GOLD = (250, 196, 64)
METAL = (196, 204, 212)
METAL_DARK = (128, 140, 152)
WHITE = (255, 255, 255)


def draw_room():
    for y in range(0, 700, 4):
        t = y / 700
        col = tuple(int(CREAM[i] + (PEACH[i] - CREAM[i]) * t)
                    for i in range(3))
        rect(0, y, W, y + 4, col)
    rect(0, 700, W, H, FLOOR)
    for i in range(9):
        x = -160 + i * 160
        line(x, H, x + 190, 700, 5, FLOOR_DARK, 0.55)
    rect(0, 678, W, 706, (255, 248, 232))
    rect(0, 700, W, 708, (214, 178, 140))
    ellipse(385, 905, 330, 92, RUG)
    ellipse(385, 905, 282, 72, RUG_IN)
    ellipse(385, 905, 225, 52, RUG)


def draw_picture():
    polygon([(96, 118), (330, 82), (356, 268), (122, 306)],
            (120, 76, 44))
    polygon([(118, 132), (316, 102), (338, 254), (140, 286)],
            (170, 220, 228))
    ellipse(232, 196, 62, 30, (250, 170, 70), 1.0, -0.12)
    polygon([(286, 194), (322, 168), (320, 222)], (250, 170, 70))
    ellipse(206, 188, 7, 7, INK)
    curve([(150, 238), (200, 224), (252, 240), (306, 226)],
          7, (70, 150, 190), 0.8)


def draw_paint():
    ellipse(818, 872, 178, 54, (0, 0, 0), 0.18)
    ellipse(760, 848, 190, 52, BLUE)
    ellipse(688, 866, 120, 38, BLUE)
    ellipse(830, 828, 130, 40, BLUE_LIGHT, 0.55)
    ellipse(650, 842, 58, 20, BLUE)
    ellipse(598, 874, 34, 13, BLUE, 0.9)
    polygon([(792, 726), (948, 762), (922, 884), (766, 846)], METAL)
    polygon([(792, 726), (948, 762), (940, 812), (782, 778)], BLUE)
    ellipse(780, 786, 52, 66, METAL_DARK, 1.0, 0.22)
    ellipse(776, 788, 40, 54, BLUE_DARK, 1.0, 0.22)
    ellipse(770, 786, 29, 42, BLUE, 1.0, 0.22)
    ellipse(760, 764, 12, 18, BLUE_LIGHT, 0.8, 0.22)
    curve([(806, 724), (868, 660), (940, 700), (950, 764)],
          9, METAL_DARK)
    ellipse(928, 884, 66, 20, BLUE)
    ellipse(884, 902, 30, 11, BLUE, 0.9)


def draw_trail():
    prints = [
        (818, 922, 47, -1.35),
        (718, 966, 49, -1.10),
        (628, 926, 47, -1.42),
        (548, 968, 49, -1.16),
    ]
    for cx, cy, size, rot in prints:
        pawprint(cx, cy, size, rot, BLUE)


def draw_cat():
    ellipse(382, 902, 215, 48, (0, 0, 0), 0.20)
    curve([(520, 842), (610, 880), (596, 936), (486, 946),
           (392, 938)], 54, ORANGE_DARK)
    curve([(520, 842), (610, 880), (596, 936), (486, 946),
           (392, 938)], 40, ORANGE)
    for x, y in [(584, 902), (540, 930), (478, 940)]:
        line(x, y - 18, x + 12, y + 16, 13, ORANGE_DARK, 0.85)
    ellipse(382, 742, 188, 202, ORANGE)
    ellipse(382, 776, 118, 150, BELLY)
    ellipse(252, 838, 82, 104, ORANGE, 1.0, 0.35)
    ellipse(512, 838, 82, 104, ORANGE, 1.0, -0.35)
    for i in range(4):
        y = 668 + i * 52
        line(222, y, 282, y + 18, 15, ORANGE_DARK, 0.75)
        line(542, y, 482, y + 18, 15, ORANGE_DARK, 0.75)
    line(338, 800, 330, 902, 58, ORANGE_LIGHT)
    line(426, 800, 434, 902, 58, ORANGE_LIGHT)
    ellipse(328, 914, 52, 30, BELLY)
    ellipse(438, 914, 52, 30, BLUE)
    ellipse(420, 902, 18, 12, BLUE_LIGHT, 0.75)
    for dx in (-24, 0, 24):
        line(328 + dx, 896, 328 + dx, 922, 6, ORANGE_DARK, 0.65)
        line(438 + dx, 896, 438 + dx, 922, 6, BLUE_DARK, 0.8)
    polygon([(258, 420), (286, 250), (392, 356)], ORANGE)
    polygon([(506, 420), (478, 250), (372, 356)], ORANGE)
    polygon([(292, 382), (306, 298), (362, 358)], PINK)
    polygon([(472, 382), (458, 298), (402, 358)], PINK)
    ellipse(382, 468, 176, 158, ORANGE)
    ellipse(382, 520, 118, 92, ORANGE_LIGHT, 0.55)
    for dx, ln in [(-58, 54), (0, 68), (58, 54)]:
        line(382 + dx, 330, 382 + dx, 330 + ln, 17, ORANGE_DARK, 0.8)
    ring(382, 232, 100, 27, 11, GOLD, 0.95, -0.06)
    ellipse(314, 462, 40, 46, WHITE)
    ellipse(450, 462, 40, 46, WHITE)
    ellipse(330, 470, 19, 27, INK)
    ellipse(466, 470, 19, 27, INK)
    ellipse(337, 458, 7, 9, WHITE)
    ellipse(473, 458, 7, 9, WHITE)
    curve([(276, 416), (314, 402), (350, 414)], 10, ORANGE_DARK)
    curve([(414, 414), (450, 402), (488, 416)], 10, ORANGE_DARK)
    ellipse(382, 522, 24, 16, PINK)
    curve([(382, 538), (382, 554), (362, 566), (342, 556)], 8, INK)
    curve([(382, 554), (402, 566), (422, 556)], 8, INK)
    ellipse(286, 530, 34, 20, PINK, 0.55)
    ellipse(478, 530, 34, 20, PINK, 0.55)
    for dy, tilt in [(-18, -22), (0, 0), (18, 22)]:
        line(300, 522 + dy, 176, 522 + dy + tilt, 6, INK, 0.72)
        line(464, 522 + dy, 588, 522 + dy + tilt, 6, INK, 0.72)


def render():
    draw_room()
    draw_picture()
    draw_paint()
    draw_cat()
    draw_trail()
    rows = []
    stride = SW * 3
    for y in range(H):
        top = buf[y * SS * stride:(y * SS + 1) * stride]
        low = buf[(y * SS + 1) * stride:(y * SS + 2) * stride]
        row = bytearray(W * 3 + 1)
        for x in range(W):
            i = x * 6
            j = 1 + x * 3
            row[j] = (top[i] + top[i + 3] + low[i] + low[i + 3]) // 4
            row[j + 1] = (top[i + 1] + top[i + 4] +
                          low[i + 1] + low[i + 4]) // 4
            row[j + 2] = (top[i + 2] + top[i + 5] +
                          low[i + 2] + low[i + 5]) // 4
        rows.append(bytes(row))
    return b"".join(rows)


def chunk(kind, data):
    body = kind + data
    return (struct.pack(">I", len(data)) + body +
            struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))


def main():
    raw = render()
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    main()
