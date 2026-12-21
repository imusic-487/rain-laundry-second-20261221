#!/usr/bin/env python3
"""Rain Starts the Second the Laundry Goes Out.

A single deterministic frame drawn with nothing but the standard library.
The scene is rasterised at twice final size and box-downsampled, which gives
clean anti-aliased edges without any imaging dependency.  No randomness, no
clock and no network: two runs produce byte-identical PNGs.
"""

import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersampling factor
IW = IH = W * S

# Palette: deliberately loud so the joke survives thumbnail size.
INK    = (24, 32, 54)
SKY_HI = (86, 190, 238)
SKY_LO = (196, 240, 252)
STORM  = (74, 92, 122)
CLOUD  = (52, 66, 96)
CLOUD2 = (92, 112, 146)
SUN    = (255, 201, 40)
SUN2   = (255, 230, 120)
GRASS  = (74, 178, 82)
GRASS2 = (46, 140, 64)
WOOD   = (122, 78, 44)
RED    = (238, 52, 62)
RED_D  = (150, 30, 46)     # wet spots on the red shirt
YELLOW = (255, 196, 32)
TEAL   = (0, 176, 178)
WHITE  = (252, 252, 248)
PINK   = (255, 120, 170)
SKIN   = (255, 196, 150)
HAIR   = (66, 38, 24)
PURPLE = (124, 72, 196)
NAVY   = (36, 58, 120)
RAIN   = (38, 128, 238)
RAIN_H = (190, 230, 255)
BASKET = (214, 154, 74)
BASKET_D = (150, 100, 44)


class Canvas:
    def __init__(self):
        self.px = bytearray(IW * IH * 3)

    def _set(self, x, y, c):
        if 0 <= x < IW and 0 <= y < IH:
            i = (y * IW + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = (int(round(v * S)) for v in (x0, y0, x1, y1))
        row = bytes(c) * max(0, x1 - x0)
        for y in range(max(0, y0), min(IH, y1)):
            i = (y * IW + max(0, x0)) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), c)

    def _span(self, y, x0, x1, c):
        if y < 0 or y >= IH:
            return
        x0, x1 = max(0, x0), min(IW - 1, x1)
        if x1 < x0:
            return
        i = (y * IW + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def poly(self, pts, c):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]), c)

    def line(self, ax, ay, bx, by, width, c):
        ax, ay, bx, by, r = ax * S, ay * S, bx * S, by * S, width * S / 2
        dx, dy = bx - ax, by - ay
        ln2 = dx * dx + dy * dy or 1.0
        for y in range(int(min(ay, by) - r - 1), int(max(ay, by) + r + 2)):
            for x in range(int(min(ax, bx) - r - 1), int(max(ax, bx) + r + 2)):
                t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ln2))
                ex, ey = ax + t * dx - x, ay + t * dy - y
                if ex * ex + ey * ey <= r * r:
                    self._set(x, y, c)

    def curve(self, pts, width, c):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, c)

    def outlined_poly(self, pts, fill, width=7):
        self.poly(pts, INK)
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        inner = []
        for x, y in pts:
            vx, vy = x - cx, y - cy
            d = math.hypot(vx, vy) or 1.0
            k = max(0.0, d - width) / d
            inner.append((cx + vx * k, cy + vy * k))
        self.poly(inner, fill)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, width=7):
        self.ellipse(cx, cy, rx + width, ry + width, INK)
        self.ellipse(cx, cy, rx, ry, fill)


def blend(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def drop(cv, x, y, size):
    """One fat teardrop, leaning with the wind, plus a pale highlight."""
    pts = []
    for i in range(25):
        t = i / 24 * 2 * math.pi
        # teardrop: pinched at the top, round at the bottom
        r = size * (0.62 + 0.38 * math.sin(t))
        pts.append((x + r * math.cos(t) * 0.72 - size * 0.34 * max(0.0, -math.sin(t)),
                    y + r * math.sin(t)))
    cv.poly(pts, INK)
    inner = [(x + (px - x) * 0.82, y + (py - y) * 0.86) for px, py in pts]
    cv.poly(inner, RAIN)
    cv.ellipse(x - size * 0.20, y + size * 0.30, size * 0.13, size * 0.24, RAIN_H)


def splash(cv, x, y, size):
    for ang in (-70, -40, -12, 18, 48):
        a = math.radians(ang)
        cv.line(x, y, x + size * math.sin(a), y - size * math.cos(a), 6, RAIN)
        cv.ellipse(x + size * 1.12 * math.sin(a), y - size * 1.12 * math.cos(a),
                   6, 8, RAIN)


def shirt(cv, x, y, w, h, colour):
    """A T-shirt hanging from (x, y), w wide, h tall."""
    pts = [(x + w * 0.30, y), (x + w * 0.70, y), (x + w, y + h * 0.22),
           (x + w * 0.80, y + h * 0.42), (x + w * 0.80, y + h),
           (x + w * 0.20, y + h), (x + w * 0.20, y + h * 0.42),
           (x, y + h * 0.22)]
    cv.outlined_poly(pts, colour, 8)
    # collar
    cv.curve([(x + w * 0.36, y + 4), (x + w * 0.50, y + h * 0.13),
              (x + w * 0.64, y + 4)], 8, INK)
    # clothespins
    for px in (x + w * 0.28, x + w * 0.72):
        cv.rect(px - 8, y - 26, px + 8, y + 12, YELLOW)
        cv.rect(px - 8, y - 26, px + 8, y - 16, INK)


def draw():
    cv = Canvas()

    # --- sky: bright gradient, storm sweeping in from the right ----------
    for y in range(0, 800, 4):
        cv.rect(0, y, W, y + 4, blend(SKY_HI, SKY_LO, y / 800))
    # diagonal storm wash over the right half
    cv.poly([(560, 0), (1024, 0), (1024, 762), (812, 792)], STORM)
    cv.poly([(560, 0), (660, 0), (898, 786), (812, 792)], blend(STORM, SKY_LO, 0.35))

    # --- sun, still shining on the left -----------------------------------
    for i in range(12):
        a = i * math.pi / 6
        cv.line(150 + 104 * math.cos(a), 148 + 104 * math.sin(a),
                150 + 146 * math.cos(a), 148 + 146 * math.sin(a), 17, SUN)
    cv.outlined_ellipse(150, 148, 92, 92, SUN, 8)
    cv.ellipse(150, 148, 70, 70, SUN2)
    # a blissfully unaware sun face
    cv.curve([(112, 140), (126, 152), (140, 140)], 8, INK)
    cv.curve([(164, 140), (178, 152), (192, 140)], 8, INK)
    cv.curve([(128, 172), (150, 190), (174, 172)], 8, INK)
    cv.ellipse(104, 168, 15, 10, (255, 160, 90))
    cv.ellipse(198, 168, 15, 10, (255, 160, 90))

    # --- the cloud that waited ---------------------------------------------
    for cx, cy, rx, ry in [(700, 150, 150, 96), (830, 108, 168, 112),
                            (950, 158, 140, 94), (820, 186, 220, 84)]:
        cv.ellipse(cx, cy, rx, ry, CLOUD)
    for cx, cy, rx, ry in [(760, 118, 110, 62), (905, 92, 105, 58)]:
        cv.ellipse(cx, cy, rx, ry, CLOUD2)
    # sly sideways eyes and a smirk: it knew exactly when to start
    for ex in (792, 862):
        cv.ellipse(ex, 168, 26, 17, WHITE)
        cv.ellipse(ex - 11, 172, 9, 11, INK)          # pupils glancing left/down
    cv.line(758, 140, 820, 128, 11, INK)              # raised brow
    cv.line(830, 128, 896, 140, 11, INK)
    cv.curve([(784, 208), (812, 226), (848, 228), (884, 210)], 11, INK)  # smirk
    cv.line(884, 210, 900, 194, 11, INK)

    # --- ground --------------------------------------------------------------
    cv.rect(0, 792, W, H, GRASS)
    cv.poly([(0, 792), (1024, 760), (1024, 1024), (0, 1024)], GRASS)
    cv.poly([(620, 1024), (1024, 780), (1024, 1024)], GRASS2)
    for gx, gy in [(70, 900), (180, 960), (300, 880), (120, 830), (430, 960),
                   (60, 990), (250, 1010), (520, 900)]:
        for dx in (-14, 0, 14):
            cv.line(gx, gy, gx + dx, gy - 34, 7, GRASS2)
    for fx, fy, fc in [(96, 862, PINK), (210, 916, SUN), (330, 946, WHITE),
                       (150, 990, PINK), (452, 862, SUN)]:
        for i in range(5):
            a = i * 2 * math.pi / 5
            cv.ellipse(fx + 13 * math.cos(a), fy + 13 * math.sin(a), 11, 11, fc)
        cv.ellipse(fx, fy, 8, 8, SUN if fc != SUN else RED)

    # --- clothesline ---------------------------------------------------------
    for px in (86, 938):
        cv.line(px, 316, px, 846, 20, WOOD)
        cv.line(px - 34, 352, px + 34, 352, 14, WOOD)
    line_pts = []
    for i in range(41):
        t = i / 40
        x = 86 + t * (938 - 86)
        y = 330 + 62 * math.sin(math.pi * t)          # gentle sag
        line_pts.append((x, y))
    cv.curve(line_pts, 7, INK)

    def line_y(x):
        t = (x - 86) / (938 - 86)
        return 330 + 62 * math.sin(math.pi * t)

    # white sheet with a sun print, still dry on the sunny side
    sx, sw = 128, 196
    sy = line_y(sx + sw / 2) + 6
    cv.outlined_poly([(sx, sy), (sx + sw, sy - 14), (sx + sw - 8, sy + 252),
                      (sx + 14, sy + 266)], WHITE, 8)
    cv.ellipse(sx + 98, sy + 118, 44, 44, SUN)
    for i in range(8):
        a = i * math.pi / 4
        cv.line(sx + 98 + 52 * math.cos(a), sy + 118 + 52 * math.sin(a),
                sx + 98 + 70 * math.cos(a), sy + 118 + 70 * math.sin(a), 9, SUN)
    for px in (sx + 26, sx + sw - 26):
        cv.rect(px - 8, line_y(px) - 24, px + 8, line_y(px) + 14, RED)

    # THE red shirt, centre stage, already spotted by the first drops
    rx, rw = 356, 216
    ry = line_y(rx + rw / 2) + 4
    shirt(cv, rx, ry, rw, 258, RED)
    for dx, dy, r in [(70, 60, 17), (128, 44, 13), (104, 108, 21),
                      (58, 150, 14), (150, 140, 17), (96, 196, 15),
                      (140, 214, 11), (44, 96, 10)]:
        cv.ellipse(rx + dx, ry + dy, r, r * 0.8, RED_D)
    splash(cv, rx + 104, ry + 96, 24)
    splash(cv, rx + 150, ry + 128, 18)
    # drips off the hem
    for dx in (62, 108, 152):
        drop(cv, rx + dx, ry + 292, 15)

    # yellow dress
    dx0, dw = 598, 150
    dy0 = line_y(dx0 + dw / 2) + 4
    cv.outlined_poly([(dx0 + 42, dy0), (dx0 + dw - 42, dy0),
                      (dx0 + dw - 30, dy0 + 84), (dx0 + dw, dy0 + 198),
                      (dx0, dy0 + 198), (dx0 + 30, dy0 + 84)], YELLOW, 8)
    for px in (dx0 + 46, dx0 + dw - 46):
        cv.rect(px - 8, line_y(px) - 24, px + 8, line_y(px) + 14, TEAL)
    for ox, oy in [(52, 122), (98, 152), (70, 176)]:
        cv.ellipse(dx0 + ox, dy0 + oy, 13, 10, (214, 150, 20))

    # teal trousers
    tx, tw = 778, 132
    ty = line_y(tx + tw / 2) + 4
    cv.outlined_poly([(tx, ty), (tx + tw, ty), (tx + tw - 8, ty + 246),
                      (tx + tw * 0.58, ty + 246), (tx + tw / 2, ty + 110),
                      (tx + tw * 0.42, ty + 246), (tx + 8, ty + 246)], TEAL, 8)
    cv.rect(tx + 6, ty + 8, tx + tw - 6, ty + 30, (0, 138, 142))
    for px in (tx + 24, tx + tw - 24):
        cv.rect(px - 8, line_y(px) - 24, px + 8, line_y(px) + 14, PINK)
    for ox, oy in [(36, 90), (92, 150), (44, 196)]:
        cv.ellipse(tx + ox, ty + oy, 12, 9, (0, 138, 142))

    # --- first fat raindrops (behind the owner) ------------------------------
    drops = [(430, 300, 34), (520, 240, 38), (610, 320, 32), (700, 268, 40),
             (790, 330, 34), (880, 262, 38), (960, 340, 34), (486, 430, 28),
             (660, 452, 30), (920, 470, 30), (560, 540, 26), (980, 560, 28),
             (392, 210, 26), (726, 208, 28)]
    for x, y, s in drops:
        cv.line(x - s * 0.42, y - s * 1.9, x - s * 0.20, y - s * 1.0, 8, RAIN_H)
        drop(cv, x, y, s)

    # --- the owner, sprinting in with the basket ------------------------------
    # motion lines
    for my, ln in [(742, 76), (812, 96)]:
        cv.line(838, my, 838 + ln, my, 10, RAIN_H)
    # legs mid-stride (drawn first, torso over the hips)
    cv.line(668, 884, 528, 962, 44, NAVY)             # back leg reaching left
    cv.line(528, 962, 392, 952, 40, NAVY)
    cv.line(706, 888, 806, 946, 44, NAVY)             # front leg driving right-down
    cv.line(806, 946, 862, 906, 40, NAVY)
    cv.outlined_ellipse(356, 948, 46, 24, RED, 7)     # shoes
    cv.outlined_ellipse(878, 900, 44, 24, RED, 7)
    cv.rect(320, 958, 400, 976, WHITE)
    cv.rect(842, 910, 918, 928, WHITE)
    # torso leaning into the sprint
    cv.outlined_poly([(612, 742), (748, 724), (782, 884), (640, 906),
                      (596, 820)], PURPLE, 9)
    cv.line(618, 806, 772, 788, 12, (96, 52, 160))
    # left arm stretched toward the shirt, right fist shaken at the cloud
    cv.line(628, 764, 508, 738, 38, SKIN)
    cv.line(628, 764, 572, 752, 52, PURPLE)
    cv.outlined_ellipse(500, 742, 30, 30, SKIN, 7)
    cv.line(742, 748, 856, 646, 38, SKIN)
    cv.line(742, 748, 800, 696, 52, PURPLE)
    cv.outlined_ellipse(868, 636, 32, 32, SKIN, 7)
    for fx in (848, 868, 888):                        # clenched fingers
        cv.line(fx, 614, fx, 640, 8, INK)
    # head: big, tilted up at the cloud
    hx, hy, hr = 672, 622, 108
    cv.outlined_ellipse(hx, hy, hr, hr, SKIN, 9)
    # hair swept back by the run
    cv.poly([(hx - hr, hy - 6), (hx - hr - 34, hy - 66), (hx - 58, hy - 74),
             (hx - 70, hy - hr - 16), (hx + 6, hy - hr - 26),
             (hx + 70, hy - hr + 6), (hx + hr - 6, hy - 58),
             (hx + 62, hy - 66), (hx + 18, hy - 44), (hx - 30, hy - 60),
             (hx - 72, hy - 34)], HAIR)
    cv.outlined_ellipse(hx + hr - 2, hy + 24, 18, 26, SKIN, 6)  # ear
    cv.curve([(hx - 60, hy - 84), (hx - 6, hy - 62), (hx + 44, hy - 76)], 7, (96, 58, 36))
    cv.curve([(hx - 84, hy - 52), (hx - 30, hy - 40), (hx + 20, hy - 50)], 7, (96, 58, 36))
    # eyebrows shot up, angled in disbelief
    cv.line(hx - 78, hy - 34, hx - 22, hy - 58, 13, INK)
    cv.line(hx + 16, hy - 60, hx + 72, hy - 38, 13, INK)
    # wide eyes, pupils rolled up toward the cloud
    for ex in (hx - 48, hx + 44):
        cv.outlined_ellipse(ex, hy - 6, 30, 36, WHITE, 6)
        cv.ellipse(ex + 8, hy - 26, 13, 15, INK)
        cv.ellipse(ex + 12, hy - 32, 5, 6, WHITE)
    # nose and a betrayed open mouth
    cv.curve([(hx + 2, hy + 16), (hx - 10, hy + 42), (hx + 8, hy + 48)], 8, INK)
    cv.outlined_ellipse(hx - 2, hy + 82, 34, 28, (122, 34, 44), 7)
    cv.ellipse(hx - 2, hy + 96, 20, 13, (232, 110, 130))   # tongue
    cv.rect(hx - 24, hy + 58, hx + 20, hy + 72, WHITE)    # teeth
    # flushed cheeks, one raindrop already on the forehead
    cv.ellipse(hx - 82, hy + 52, 20, 13, (255, 150, 130))
    cv.ellipse(hx + 80, hy + 50, 20, 13, (255, 150, 130))
    drop(cv, hx + 58, hy - 66, 16)

    # laundry basket dragged along, clothes spilling out
    bx, by = 330, 812
    cv.curve([(bx + 30, by - 6), (bx + 110, by - 78), (bx + 196, by - 10)],
             13, BASKET_D)
    cv.outlined_poly([(bx, by), (bx + 228, by), (bx + 198, by + 128),
                      (bx + 30, by + 128)], BASKET, 9)
    for i in range(1, 5):
        cv.line(bx + i * 46 - 6, by + 8, bx + 24 + i * 38, by + 120, 8, BASKET_D)
    cv.line(bx + 12, by + 44, bx + 216, by + 44, 8, BASKET_D)
    cv.line(bx + 20, by + 86, bx + 208, by + 86, 8, BASKET_D)
    # a sock escaping over the rim
    cv.outlined_poly([(bx + 150, by - 44), (bx + 196, by - 40),
                      (bx + 192, by + 16), (bx + 226, by + 34),
                      (bx + 212, by + 66), (bx + 158, by + 40)], PINK, 7)
    cv.outlined_ellipse(bx + 66, by - 22, 52, 34, TEAL, 7)
    cv.outlined_ellipse(bx + 122, by - 34, 46, 32, WHITE, 7)
    cv.line(bx + 88, by - 44, bx + 156, by - 48, 7, PINK)
    cv.line(bx + 84, by - 24, bx + 160, by - 28, 7, TEAL)

    # --- foreground rain + splashes -------------------------------------------
    for x, y, s in [(330, 640, 24), (596, 668, 20), (948, 700, 26),
                    (296, 696, 20), (860, 800, 20)]:
        cv.line(x - s * 0.42, y - s * 1.9, x - s * 0.20, y - s * 1.0, 8, RAIN_H)
        drop(cv, x, y, s)
    splash(cv, 300, 986, 30)
    splash(cv, 700, 1000, 34)
    splash(cv, 930, 972, 28)
    # fresh puddle with ripples under the line
    cv.ellipse(768, 976, 176, 28, (120, 196, 240))
    cv.ellipse(768, 976, 112, 18, (160, 216, 248))
    cv.ellipse(768, 976, 54, 9, (120, 196, 240))

    return cv


def encode_png(cv):
    # box-downsample the supersampled buffer to final size
    raw = bytearray()
    px = cv.px
    for y in range(H):
        raw.append(0)                                  # filter: none
        top = (2 * y) * IW * 3
        bot = (2 * y + 1) * IW * 3
        for x in range(W):
            i = top + 6 * x
            j = bot + 6 * x
            for k in range(3):
                raw.append((px[i + k] + px[i + 3 + k] +
                            px[j + k] + px[j + 3 + k] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    data = encode_png(draw())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "entry.png"), "wb") as fh:
            fh.write(data)
    except OSError:
        with open("entry.png", "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
