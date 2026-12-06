"""Draw the Cutest Puppy — make.fun entry.

Draws ONE original cute cartoon puppy with code (shapes only, no
copied photo or artwork) and writes it to /output/entry.png
(MAKEFUN_OUTPUT_DIR). Deterministic: no randomness, no time, no
network. Drawn at 2x and downsampled for smooth edges.

Standard library ONLY (no Pillow): this file contains its own tiny
rasterizer (filled ellipse / polygon / thick line / arc, alpha
blending) and a hand-rolled PNG encoder (zlib + struct). The grader
sandbox runs `python3 -P -s /bot/main.py` with no third-party
packages, so any non-stdlib import would exit with code 1.

Gate: PNG, at most 1024x1024 px and 1 MiB (1,048,576 bytes).
"""

import math
import os
import struct
import zlib

# Canvas: final 1024x1024, drawn at 2x for anti-aliasing.
S = 2
W = H = 1024 * S

CREAM = (255, 246, 232)
FUR = (250, 228, 196)
FUR_DARK = (222, 184, 138)
EAR_BROWN = (146, 94, 52)
EAR_BROWN_DARK = (122, 76, 40)
NOSE = (58, 42, 38)
EYE = (46, 32, 28)
PINK = (244, 164, 178)
BLUSH = (248, 176, 176)
COLLAR = (214, 69, 65)
GOLD = (240, 196, 90)
SKY_TOP = (186, 226, 246)
SKY_BOTTOM = (232, 244, 250)
GRASS = (168, 214, 150)
GRASS_DARK = (138, 196, 124)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- rasterizer
# Pixels live in a flat bytearray, 3 bytes per pixel (RGB), row-major.
# All coordinates are in the 2048x2048 drawing space, matching the
# original PIL version (inclusive bounding boxes, y grows downward).

buf = bytearray(W * H * 3)


def _row_bytes(rgb, n):
    return bytes(rgb) * n


def _blend(x, y, rgb, a):
    """Alpha-blend rgb (alpha 0..255) over the pixel at x, y."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        inv = 255 - a
        buf[i] = (rgb[0] * a + buf[i] * inv) // 255
        buf[i + 1] = (rgb[1] * a + buf[i + 1] * inv) // 255
        buf[i + 2] = (rgb[2] * a + buf[i + 2] * inv) // 255


def _hspan(y, x0, x1, rgb, alpha):
    """Fill one horizontal run on row y (clipped)."""
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha is None or alpha >= 255:
        buf[i:i + n * 3] = _row_bytes(rgb, n)
    else:
        inv = 255 - alpha
        r, g, b = rgb
        for k in range(n):
            j = i + k * 3
            buf[j] = (r * alpha + buf[j] * inv) // 255
            buf[j + 1] = (g * alpha + buf[j + 1] * inv) // 255
            buf[j + 2] = (b * alpha + buf[j + 2] * inv) // 255


def fill_rect(x0, y0, x1, y1, rgb, alpha=None):
    for y in range(max(0, y0), min(H, y1 + 1)):
        _hspan(y, x0, x1, rgb, alpha)


def fill_ellipse(box, rgb, alpha=None):
    """Fill the ellipse inscribed in inclusive box [x0, y0, x1, y1]."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    if rx <= 0 or ry <= 0:
        return
    for y in range(max(0, y0), min(H, y1 + 1)):
        dy = (y + 0.5 - cy) / ry
        if dy < -1.0 or dy > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        _hspan(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)),
               rgb, alpha)


def fill_disc(cx, cy, r, rgb, alpha=None):
    fill_ellipse([cx - r, cy - r, cx + r, cy + r], rgb, alpha)


def fill_polygon(points, rgb, alpha=None):
    """Scanline fill (even-odd) for a simple polygon."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y_min = max(0, min(ys))
    y_max = min(H - 1, max(ys))
    n = len(points)
    for y in range(y_min, y_max + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                t = (yc - y1) / (y2 - y1)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            _hspan(y, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])),
                   rgb, alpha)


def thick_line(x0, y0, x1, y1, width, rgb, alpha=None):
    """Line drawn as a chain of discs (round caps/joins)."""
    dx = x1 - x0
    dy = y1 - y0
    length = math.hypot(dx, dy)
    r = max(1, width // 2)
    if length == 0:
        fill_disc(x0, y0, r, rgb, alpha)
        return
    steps = max(1, int(length))
    for i in range(steps + 1):
        t = i / steps
        fill_disc(int(round(x0 + dx * t)), int(round(y0 + dy * t)),
                  r, rgb, alpha)


def arc(box, start, end, width, rgb, alpha=None):
    """Arc outline like PIL's ImageDraw.arc: angles in degrees,
    0 = 3 o'clock, increasing clockwise (y grows downward)."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    rx = (x1 - x0) / 2.0
    ry = (y1 - y0) / 2.0
    if end < start:
        end += 360
    span = end - start
    steps = max(8, int(span * max(rx, ry) / 12.0))
    prev = None
    for i in range(steps + 1):
        a = math.radians(start + span * i / steps)
        px = int(round(cx + rx * math.cos(a)))
        py = int(round(cy + ry * math.sin(a)))
        if prev is not None:
            thick_line(prev[0], prev[1], px, py, width, rgb, alpha)
        prev = (px, py)


# ---------------------------------------------------------------- drawing
def draw_puppy():
    global buf
    buf = bytearray(W * H * 3)

    # Sky gradient.
    for y in range(H):
        t = y / H
        r = int(SKY_TOP[0] + (SKY_BOTTOM[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_BOTTOM[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_BOTTOM[2] - SKY_TOP[2]) * t)
        i = y * W * 3
        buf[i:i + W * 3] = bytes((r, g, b)) * W

    # Sun with rays.
    cx, cy = 300, 250
    for r, alpha in ((210, 60), (170, 90), (130, 140)):
        fill_ellipse([cx - r, cy - r, cx + r, cy + r],
                     (255, 214, 120), alpha)
    fill_ellipse([cx - 105, cy - 105, cx + 105, cy + 105], (255, 205, 92))

    # Soft clouds.
    for bx, by, s in ((1500, 260, 1.0), (300, 480, 0.8), (1650, 560, 0.7)):
        for dx, dy, r in ((-90, 0, 70), (0, -35, 85), (95, 0, 70),
                          (0, 20, 80)):
            fill_ellipse(
                [bx + int(dx * s) - int(r * s), by + int(dy * s) - int(r * s),
                 bx + int(dx * s) + int(r * s), by + int(dy * s) + int(r * s)],
                WHITE, 235)

    # Grass hill.
    fill_ellipse([-300, 1560, W + 300, 2350], GRASS)
    fill_ellipse([-600, 1700, W + 200, 2450], GRASS_DARK)
    # Little flowers on the grass.
    for fx, fy, petal in ((180, 1830, WHITE), (1850, 1890, (255, 205, 220)),
                          (420, 1950, WHITE), (1620, 1740, (255, 230, 150))):
        for dx, dy in ((-16, 0), (16, 0), (0, -16), (0, 16)):
            fill_ellipse([fx + dx - 13, fy + dy - 13, fx + dx + 13,
                          fy + dy + 13], petal)
        fill_ellipse([fx - 11, fy - 11, fx + 11, fy + 11], (255, 190, 60))

    # Tail (behind body), wagging up on the right, peeking out
    # from behind the torso so only its cream tip shows.
    fill_polygon([(1360, 1420), (1480, 1290), (1610, 1360), (1560, 1560),
                  (1400, 1560)], FUR_DARK)
    fill_ellipse([1510, 1230, 1670, 1390], CREAM)

    # Body: sitting pup, big rounded torso.
    fill_ellipse([620, 1080, 1430, 1760], FUR)
    fill_ellipse([700, 1150, 1350, 1620], CREAM)  # chest patch

    # Back paws / haunches.
    fill_ellipse([560, 1560, 850, 1800], FUR)
    fill_ellipse([1200, 1560, 1490, 1800], FUR)

    # Front paws.
    fill_ellipse([760, 1580, 990, 1830], CREAM)
    fill_ellipse([1060, 1580, 1290, 1830], CREAM)
    for px in (855, 905, 1150, 1200):
        thick_line(px, 1680, px, 1780, 7, FUR_DARK)

    # Floppy ears (behind head).
    # Left ear: long droop down the left side of the head.
    fill_polygon([(700, 620), (620, 760), (600, 1080), (700, 1240),
                  (820, 1180), (830, 800)], EAR_BROWN)
    fill_polygon([(700, 660), (650, 780), (640, 1040), (710, 1160),
                  (790, 1120), (795, 820)], EAR_BROWN_DARK)
    # Right ear.
    fill_polygon([(1350, 620), (1430, 760), (1450, 1080), (1350, 1240),
                  (1230, 1180), (1220, 800)], EAR_BROWN)
    fill_polygon([(1350, 660), (1400, 780), (1410, 1040), (1340, 1160),
                  (1260, 1120), (1255, 820)], EAR_BROWN_DARK)

    # Head: big round face.
    fill_ellipse([600, 560, 1450, 1300], FUR)
    # Tan patch over the left eye.
    fill_ellipse([640, 600, 1010, 980], FUR_DARK)
    fill_ellipse([660, 620, 990, 960], (228, 190, 145))
    # Forehead tuft.
    fill_polygon([(1000, 580), (1060, 480), (1120, 580)], FUR_DARK)
    fill_polygon([(1060, 580), (1130, 490), (1180, 580)], FUR_DARK)

    # Eyes: big, round, glossy.
    for ex, ey in ((820, 830), (1230, 830)):
        fill_ellipse([ex - 78, ey - 88, ex + 78, ey + 88], EYE)
        fill_ellipse([ex - 42, ey - 52, ex + 42, ey + 52], (70, 48, 40))
        fill_ellipse([ex - 34, ey - 60, ex + 8, ey - 18], WHITE)
        fill_ellipse([ex + 22, ey + 28, ex + 48, ey + 54], WHITE, 200)
    # Eyebrows (tiny happy arcs).
    arc([760, 700, 900, 780], 200, 340, 10, FUR_DARK)
    arc([1150, 700, 1290, 780], 200, 340, 10, FUR_DARK)

    # Blush.
    fill_ellipse([640, 1010, 780, 1090], BLUSH)
    fill_ellipse([1270, 1010, 1410, 1090], BLUSH)

    # Muzzle.
    fill_ellipse([850, 960, 1200, 1180], CREAM)
    # Nose: soft rounded triangle.
    fill_polygon([(975, 1000), (1075, 1000), (1025, 1090)], NOSE)
    fill_ellipse([975, 990, 1075, 1060], NOSE)
    fill_ellipse([995, 1000, 1025, 1025], WHITE, 160)
    # Mouth: happy open smile with tongue.
    arc([930, 1060, 1025, 1180], 0, 180, 9, NOSE)
    arc([1025, 1060, 1120, 1180], 0, 180, 9, NOSE)
    fill_ellipse([985, 1100, 1065, 1230], PINK)
    thick_line(1025, 1120, 1025, 1200, 6, (214, 120, 130))

    # Red collar with a gold bone tag.
    arc([700, 1180, 1350, 1480], 20, 160, 42, COLLAR)
    fill_ellipse([985, 1360, 1065, 1440], (200, 150, 50))
    fill_ellipse([991, 1366, 1059, 1434], GOLD)
    # Tiny bone on the tag.
    fill_ellipse([1005, 1385, 1025, 1405], WHITE)
    fill_ellipse([1025, 1385, 1045, 1405], WHITE)
    fill_ellipse([1005, 1405, 1025, 1425], WHITE)
    fill_ellipse([1025, 1405, 1045, 1425], WHITE)
    fill_rect(1008, 1392, 1042, 1418, WHITE)

    # A little red ball by the left paw.
    fill_ellipse([470, 1700, 640, 1870], (224, 90, 90))
    arc([470, 1700, 640, 1870], 60, 300, 14, WHITE)
    fill_ellipse([520, 1750, 590, 1820], WHITE, 120)

    # Floating hearts above the pup.
    for hx, hy, s in ((1560, 480, 1.0), (1740, 640, 0.7), (380, 560, 0.7)):
        r = int(42 * s)
        fill_ellipse([hx - r, hy - r, hx, hy + r], PINK)
        fill_ellipse([hx, hy - r, hx + r, hy + r], PINK)
        fill_polygon([(hx - r, hy + int(r * 0.4)), (hx + r, hy + int(r * 0.4)),
                      (hx, hy + int(r * 1.7))], PINK)

    # Downsample 2x -> 1x with a simple box average.
    out = bytearray(1024 * 1024 * 3)
    for oy in range(1024):
        src = (oy * 2) * W * 3
        dst = oy * 1024 * 3
        for ox in range(1024):
            i = src + ox * 6
            j = i + W * 3
            for c in range(3):
                out[dst + ox * 3 + c] = (
                    buf[i + c] + buf[i + 3 + c]
                    + buf[j + c] + buf[j + 3 + c] + 2) // 4
    return bytes(out)


# ---------------------------------------------------------------- PNG encoder
def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(rgb, width, height):
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def main():
    rgb = draw_puppy()
    png = encode_png(rgb, 1024, 1024)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    size = os.path.getsize(path)
    if size > 1048576:
        raise ValueError("entry.png exceeds 1 MiB: %d bytes" % size)
    print("wrote %s (1024x1024, %d bytes)" % (path, size))


if __name__ == "__main__":
    main()
