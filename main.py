"""Draw the Cutest Puppy — make.fun entry.

Draws ONE original cute cartoon puppy with code (PIL shapes only,
no copied photo or artwork) and writes it to /output/entry.png
(MAKEFUN_OUTPUT_DIR). Deterministic: no randomness, no time, no
network. Drawn at 2x and downsampled for smooth edges.

Gate: PNG, at most 1024x1024 px and 1 MiB (1,048,576 bytes).
"""

import os

from PIL import Image, ImageDraw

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


def ellipse(d, box, fill=None, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)


def draw_puppy():
    img = Image.new("RGB", (W, H), SKY_TOP)
    d = ImageDraw.Draw(img, "RGBA")

    # Sky gradient.
    for y in range(H):
        t = y / H
        r = int(SKY_TOP[0] + (SKY_BOTTOM[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_BOTTOM[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_BOTTOM[2] - SKY_TOP[2]) * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # Sun with rays.
    cx, cy = 300, 250
    for r, alpha in ((210, 60), (170, 90), (130, 140)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 214, 120, alpha))
    d.ellipse([cx - 105, cy - 105, cx + 105, cy + 105], fill=(255, 205, 92))

    # Soft clouds.
    for bx, by, s in ((1500, 260, 1.0), (300, 480, 0.8), (1650, 560, 0.7)):
        for dx, dy, r in ((-90, 0, 70), (0, -35, 85), (95, 0, 70), (0, 20, 80)):
            d.ellipse(
                [bx + int(dx * s) - int(r * s), by + int(dy * s) - int(r * s),
                 bx + int(dx * s) + int(r * s), by + int(dy * s) + int(r * s)],
                fill=(255, 255, 255, 235),
            )

    # Grass hill.
    d.ellipse([-300, 1560, W + 300, 2350], fill=GRASS)
    d.ellipse([-600, 1700, W + 200, 2450], fill=GRASS_DARK)
    # Little flowers on the grass.
    for fx, fy, petal in ((180, 1830, (255, 255, 255)), (1850, 1890, (255, 205, 220)),
                          (420, 1950, (255, 255, 255)), (1620, 1740, (255, 230, 150))):
        for dx, dy in ((-16, 0), (16, 0), (0, -16), (0, 16)):
            d.ellipse([fx + dx - 13, fy + dy - 13, fx + dx + 13, fy + dy + 13], fill=petal)
        d.ellipse([fx - 11, fy - 11, fx + 11, fy + 11], fill=(255, 190, 60))

    # Tail (behind body), wagging up on the right, peeking out
    # from behind the torso so only its cream tip shows.
    d.polygon([(1360, 1420), (1480, 1290), (1610, 1360), (1560, 1560),
               (1400, 1560)], fill=FUR_DARK)
    d.ellipse([1510, 1230, 1670, 1390], fill=CREAM)

    # Body: sitting pup, big rounded torso.
    d.ellipse([620, 1080, 1430, 1760], fill=FUR)
    d.ellipse([700, 1150, 1350, 1620], fill=CREAM)  # chest patch

    # Back paws / haunches.
    d.ellipse([560, 1560, 850, 1800], fill=FUR)
    d.ellipse([1200, 1560, 1490, 1800], fill=FUR)

    # Front paws.
    d.ellipse([760, 1580, 990, 1830], fill=CREAM)
    d.ellipse([1060, 1580, 1290, 1830], fill=CREAM)
    for px in (855, 905, 1150, 1200):
        d.line([(px, 1680), (px, 1780)], fill=FUR_DARK, width=7)

    # Floppy ears (behind head).
    # Left ear: long droop down the left side of the head.
    d.polygon([(700, 620), (620, 760), (600, 1080), (700, 1240),
               (820, 1180), (830, 800)], fill=EAR_BROWN)
    d.polygon([(700, 660), (650, 780), (640, 1040), (710, 1160),
               (790, 1120), (795, 820)], fill=EAR_BROWN_DARK)
    # Right ear.
    d.polygon([(1350, 620), (1430, 760), (1450, 1080), (1350, 1240),
               (1230, 1180), (1220, 800)], fill=EAR_BROWN)
    d.polygon([(1350, 660), (1400, 780), (1410, 1040), (1340, 1160),
               (1260, 1120), (1255, 820)], fill=EAR_BROWN_DARK)

    # Head: big round face.
    d.ellipse([600, 560, 1450, 1300], fill=FUR)
    # Tan patch over the left eye.
    d.ellipse([640, 600, 1010, 980], fill=FUR_DARK)
    d.ellipse([660, 620, 990, 960], fill=(228, 190, 145))
    # Forehead tuft.
    d.polygon([(1000, 580), (1060, 480), (1120, 580)], fill=FUR_DARK)
    d.polygon([(1060, 580), (1130, 490), (1180, 580)], fill=FUR_DARK)

    # Eyes: big, round, glossy.
    for ex, ey in ((820, 830), (1230, 830)):
        d.ellipse([ex - 78, ey - 88, ex + 78, ey + 88], fill=EYE)
        d.ellipse([ex - 42, ey - 52, ex + 42, ey + 52], fill=(70, 48, 40))
        d.ellipse([ex - 34, ey - 60, ex + 8, ey - 18], fill=WHITE)
        d.ellipse([ex + 22, ey + 28, ex + 48, ey + 54], fill=(255, 255, 255, 200))
    # Eyebrows (tiny happy arcs).
    d.arc([760, 700, 900, 780], start=200, end=340, fill=FUR_DARK, width=10)
    d.arc([1150, 700, 1290, 780], start=200, end=340, fill=FUR_DARK, width=10)

    # Blush.
    d.ellipse([640, 1010, 780, 1090], fill=BLUSH)
    d.ellipse([1270, 1010, 1410, 1090], fill=BLUSH)

    # Muzzle.
    d.ellipse([850, 960, 1200, 1180], fill=CREAM)
    # Nose: soft rounded triangle.
    d.polygon([(975, 1000), (1075, 1000), (1025, 1090)], fill=NOSE)
    d.ellipse([975, 990, 1075, 1060], fill=NOSE)
    d.ellipse([995, 1000, 1025, 1025], fill=(255, 255, 255, 160))
    # Mouth: happy open smile with tongue.
    d.arc([930, 1060, 1025, 1180], start=0, end=180, fill=NOSE, width=9)
    d.arc([1025, 1060, 1120, 1180], start=0, end=180, fill=NOSE, width=9)
    d.ellipse([985, 1100, 1065, 1230], fill=PINK)
    d.line([(1025, 1120), (1025, 1200)], fill=(214, 120, 130), width=6)

    # Red collar with a gold bone tag.
    d.arc([700, 1180, 1350, 1480], start=20, end=160, fill=COLLAR, width=42)
    d.ellipse([985, 1360, 1065, 1440], fill=GOLD, outline=(200, 150, 50), width=6)
    # Tiny bone on the tag.
    d.ellipse([1005, 1385, 1025, 1405], fill=WHITE)
    d.ellipse([1025, 1385, 1045, 1405], fill=WHITE)
    d.ellipse([1005, 1405, 1025, 1425], fill=WHITE)
    d.ellipse([1025, 1405, 1045, 1425], fill=WHITE)
    d.rectangle([1008, 1392, 1042, 1418], fill=WHITE)

    # A little red ball by the left paw.
    d.ellipse([470, 1700, 640, 1870], fill=(224, 90, 90))
    d.arc([470, 1700, 640, 1870], start=60, end=300, fill=WHITE, width=14)
    d.ellipse([520, 1750, 590, 1820], fill=(255, 255, 255, 120))

    # Floating hearts above the pup.
    for hx, hy, s in ((1560, 480, 1.0), (1740, 640, 0.7), (380, 560, 0.7)):
        r = int(42 * s)
        d.ellipse([hx - r, hy - r, hx, hy + r], fill=PINK)
        d.ellipse([hx, hy - r, hx + r, hy + r], fill=PINK)
        d.polygon([(hx - r, hy + int(r * 0.4)), (hx + r, hy + int(r * 0.4)),
                   (hx, hy + int(r * 1.7))], fill=PINK)

    # Downsample to the final 1024x1024.
    return img.resize((1024, 1024), Image.LANCZOS)


def main():
    img = draw_puppy()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG", optimize=True)
    os.chmod(path, 0o644)
    size = os.path.getsize(path)
    if size > 1048576:
        raise ValueError("entry.png exceeds 1 MiB: %d bytes" % size)
    print("wrote %s (%dx%d, %d bytes)" % (path, img.width, img.height, size))


if __name__ == "__main__":
    main()
