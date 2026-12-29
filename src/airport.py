"""A fictional coastal field. Dimensions in metres, centreline +Y, heading 050."""

from math import cos, pi, sin, tau
from random import Random

from PIL import Image, ImageDraw

from .flight import RUNWAY
from .mesh import WHITE, Mesh, font, texture

PAPER = (228, 226, 218)
GLASS = (55, 95, 115)
SILVER = (181, 191, 197)
YELLOW = (255, 186, 33)
ASPHALT = (82, 86, 92)


def tile(m, x, y, w, h, z, col):
    m.face(
        [
            (x - w / 2, y - h / 2, z),
            (x + w / 2, y - h / 2, z),
            (x + w / 2, y + h / 2, z),
            (x - w / 2, y + h / 2, z),
        ],
        col,
    )


def runway(root):
    ground, road, paint, lamps = Mesh(), Mesh(), Mesh(), Mesh()
    tile(ground, -265, 1580, 1740, 3980, -0.16, (112, 139, 69))
    tile(ground, -1540, 1280, 1660, 6680, -0.24, (74, 119, 86))
    ground.finish(root, "infield", kind=3)
    tile(road, 0, 1600, 60, 3300, -0.08, (106, 110, 112))
    tile(road, 0, 1600, 45, RUNWAY, 0, ASPHALT)
    tile(road, -144, 1600, 30, 3200, -0.07, ASPHALT)
    tile(road, -342, 620, 338, 1670, -0.069, (151, 152, 151))
    tile(paint, -144, 1600, 0.27, 3200, -0.024, YELLOW)
    for y in [40, 460, 930, 1380, 2070, 2600, 3150]:
        tile(road, -152, y, 270, 31, -0.044, (114, 116, 117))
        tile(paint, -146, y, 0.31, 31, -0.017, YELLOW)
        tile(paint, -125, y, 194, 0.33, -0.012, YELLOW)
        for x in (-67, -68, -69, -70):
            tile(paint, x, y, 0.31, 31, -0.011, YELLOW)
    for s in (-1, 1):
        tile(paint, 21.88 * s, 1600, 0.72, 3200, 0.016, PAPER)
        for y in range(5, 3200, 32):
            lamps.box((23.2 * s, y, 0.16), (0.26, 0.28, 0.23), (244, 240, 202))
            lamps.box((-144 + 16 * s, y, 0.14), (0.2, 0.25, 0.19), (65, 146, 242))
        for origin, d in [(0, 1), (3200, -1)]:
            for i in range(6):
                tile(paint, s * (2.7 + i * 3.35), origin + d * 23, 1.75, 32, 0.016, PAPER)
            tile(paint, s * 11, origin + d * 358, 5.7, 48, 0.017, PAPER)
            for y in (160, 510, 665, 820, 975):
                for i in range(3 if y < 200 else 2 if y < 780 else 1):
                    tile(paint, s * (9 + i * 2.45), origin + d * y, 1.6, 23, 0.015, PAPER)
            for i in range(9):
                lamps.box(
                    (s * (1 + i * 2.34), origin, -0.01),
                    (0.42, 0.5, 0.18),
                    (40, 255, 155) if d == 1 else (255, 44, 26),
                )
    for y in range(128, 3100, 60):
        tile(paint, 0, y, 0.79, 30, 0.018, PAPER)
    for y in range(-750, 0, 30):
        lamps.box((0, y, 0), (5 if y != -300 else 27, 0.45, 0.42), (255, 238, 147))
    for y, sign in [(74, "05"), (3126, "23")]:
        im = Image.new("RGB", (512, 512), ASPHALT)
        ImageDraw.Draw(im).text((256, 245), sign, PAPER, font=font(412, "arialnb.ttf"), anchor="mm")
        m = Mesh()
        tile(m, 0, 0, 17, 30, 0.023, WHITE)
        num = m.finish(root, "designator", texture(im), 2)
        num.setY(y)
        if y > 1600:
            num.setH(180)
    road.finish(root, "pavement", kind=2)
    paint.finish(root, "markings", kind=2)
    lamps.finish(root, "approach lights", kind=5)
    for i, y in enumerate((54, 144, 465, 950, 1385, 2075, 2605, 3155)):
        im = Image.new("RGB", (512, 128), (29, 30, 32))
        d = ImageDraw.Draw(im)
        d.rectangle((2, 3, 186, 124), outline=YELLOW, width=5)
        d.text((94, 65), f"A{i + 1}", YELLOW, font=font(92), anchor="mm")
        d.rectangle((193, 0, 511, 128), (189, 35, 27))
        d.text((350, 65), "05-23", WHITE, font=font(89), anchor="mm")
        m = Mesh()
        m.face([(-2, 0, 0.16), (2, 0, 0.16), (2, 0, 1.16), (-2, 0, 1.16)], WHITE)
        board = m.finish(root, "taxi sign", texture(im))
        board.setPos(-35, y, 0)
        board.setH(18 if y > 125 else 198)


def terminal(root):
    m = Mesh()
    for y in (-45, 380, 860):
        m.box((-340, y, 10), (95, 370, 21), GLASS)
        for i in range(-180, 181, 9):
            m.box((-292, y + i, 10), (0.8, 0.54, 22), SILVER)
        for h in (1, 7.4, 14.0, 20.5):
            m.box((-291.6, y, h), (2, 370, 0.62), PAPER)
        for j in range(45):
            a = -189 + j * 8.4

            def roof(t, x, y=y):
                return (x, y + t, 26 + 3 * cos(t * pi / 63) + 0.046 * (x + 335))

            m.face([roof(a, -404), roof(a, -271), roof(a + 8.4, -271), roof(a + 8.4, -404)], PAPER)
            m.tube(roof(a, -271), roof(a + 8.4, -271), 0.81, SILVER, 6)
            if j % 3 == 0:
                m.tube((-286, y + a, 0), roof(a + 5, -278), 0.52, PAPER, 6)
        for j in range(-3, 4):
            a = y + j * 51
            m.box((-275, a, 5), (35, 4.1, 3.9), PAPER)
            m.box((-275, a - 2.1, 5), (32, 0.45, 1.62), GLASS)
            m.box((-259, a, 3), (4.9, 5, 6), SILVER)
            m.box((-258, a, 7.4), (2, 4.1, 2.5), YELLOW)
            m.tube((-195, a - 10, 0), (-195, a - 10, 23), 0.18, DARK, 6)
            m.box((-195, a - 10, 23), (0.86, 3, 0.8), PAPER)
            if j % 3:
                parked(m, -232, a)
    # Tower with splayed glass, antennas and gallery.
    x, y = -310, 210
    for z, h, a, b, col in [
        (0, 9, 12, 9, SILVER),
        (9, 49, 7.3, 5.5, PAPER),
        (49, 53, 6, 11, SILVER),
        (53, 56, 11, 11, DARK),
        (56, 62, 9, 12, GLASS),
        (62, 63, 12, 13, PAPER),
        (63, 65, 9, 8, SILVER),
        (65, 69, 4, 3, PAPER),
        (69, 79, 0.36, 0.12, DARK),
    ]:
        m.tube((x, y, z), (x, y, h), a, col, 12, b)
    for j in range(12):
        t = j * tau / 12
        m.tube(
            (x + 9 * cos(t), y + 9 * sin(t), 56),
            (x + 12 * cos(t), y + 12 * sin(t), 62),
            0.22,
            SILVER,
            5,
        )
    for j in range(7):
        m.tube(
            (x - 4, y, 65 + j * 1.34),
            (x - 4, y, 66.34 + j * 1.34),
            0.49,
            (219, 75, 60) if j % 2 else PAPER,
            6,
        )
    for i in range(15):
        y = 100 + i * 193
        m.box((380, y, 8), (65, 105, 18), PAPER)
        m.box((347, y, 8), (2, 93, 14), SILVER)
        m.box((383, y, 18), (80, 119, 2), GLASS)
    m.finish(root, "terminal and control tower")


DARK = (61, 74, 86)


def parked(m, x, y):
    m.tube((x - 15, y, 4), (x + 12, y, 4), 1.84, PAPER, 14)
    m.tube((x + 12, y, 4), (x + 20, y, 5), 1.84, PAPER, 14, 0.25)
    m.tube((x - 15, y, 4), (x - 19, y, 3.35), 1.84, PAPER, 14, 0.5)
    m.face([(x + 8, y, 5), (x + 16, y, 12), (x + 18, y, 12), (x + 16, y, 4)], (12, 119, 176))
    for s in (-1, 1):
        m.face(
            [(x - 4, y, 3), (x + 5, y + s * 17, 4), (x + 7, y + s * 17, 4), (x + 3, y, 3)], SILVER
        )
        m.face(
            [(x + 12, y, 5), (x + 17, y + s * 7, 6), (x + 18, y + s * 7, 6), (x + 16, y, 5)], PAPER
        )
        m.tube((x - 5, y + 6 * s, 1.7), (x - 0.5, y + 6 * s, 1.7), 1.15, PAPER, 10)
        m.box((x, y + s * 3, 1), (0.68, 0.6, 2.6), DARK)
        m.box((x - 2, y + s * 1.82, 4.26), (24, 0.05, 0.33), GLASS)


def islands(root):
    rng = Random(5487)
    sea = Mesh()
    tile(sea, 0, 0, 99000, 99000, -2, WHITE)
    sea.finish(root, "strait", kind=4)
    m = Mesh()
    for layer in range(3):
        for i in range(26):
            theta = tau * (i + rng.random()) / 26
            distance = 3300 + layer * 3100 + rng.uniform(-440, 1200)
            x, y = distance * cos(theta), 1500 + distance * sin(theta)
            if abs(x) < 2200:
                continue
            h = rng.uniform(90, 312) + layer * 175
            r = rng.uniform(840, 1690) + 550 * layer
            rows = []
            for a in range(10):
                t = a / 9
                ring = []
                for b in range(30):
                    ang = tau * b / 30
                    radius = (
                        r
                        * (1 - t) ** 0.76
                        * (0.83 + 0.12 * sin(3 * ang + i) + rng.uniform(-0.02, 0.02))
                    )
                    ring.append(
                        (
                            x + radius * cos(ang) + t * r * 0.2,
                            y + radius * sin(ang),
                            -12 + h * t * (0.96 + rng.uniform(-0.04, 0.045) * (1 - t)),
                        )
                    )
                rows.append(ring + [ring[0]])
            m.grid(rows, (50 + layer * 18, 102 + layer * 6, 94 + layer * 12), loop=True)
    for _ in range(260):
        x, y = rng.uniform(-1860, -760), rng.uniform(-1800, 4330)
        a, b, h = rng.uniform(16, 61), rng.uniform(18, 60), rng.uniform(17, 89)
        col = rng.choice([PAPER, SILVER, (141, 169, 184), (219, 213, 201)])
        m.box((x, y, h * 0.5 - 2), (a, b, h + 4), col)
        for level in range(8, int(h), 9):
            m.box((x + a * 0.5, y, level), (1, b * 0.8, 3), GLASS)
    for _ in range(55):
        x, y = rng.uniform(940, 7000), rng.uniform(-3200, 4800)
        m.box((x, y, 1), (24, 108, 8), DARK)
        m.box((x, y - 32, 7), (23, 16, 9), PAPER)
        m.box((x, y + 5, 6), (21, 55, 6), rng.choice([(201, 92, 63), GLASS]))
    m.finish(root, "islands and city")


def airport(root):
    runway(root)
    terminal(root)
    islands(root)
