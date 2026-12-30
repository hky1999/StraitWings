"""Markings on shared body, fin and wing charts. Reference photos stay outside the game."""

from functools import lru_cache
from math import cos, pi, sin

from PIL import Image, ImageDraw, ImageFilter

from .airshow import MILITARY
from .mesh import font, texture

LIGHT = "#e6e9e9"
INK = "#24313e"
RED = "#ce2336"


def star(d, x, y, r, c):
    d.polygon(
        [
            (
                x + sin(i * pi / 5) * r * (0.395 if i % 2 else 1),
                y - cos(i * pi / 5) * r * (0.395 if i % 2 else 1),
            )
            for i in range(10)
        ],
        c,
    )


def insignia(d, code, x, y, r, subtle=False):
    if code in ("knights", "sukhoi"):
        for size, c in ((1.12, RED), (1.05, LIGHT), (0.907, RED)):
            star(d, x, y, r * size, c)
    elif code == "rsa":
        c = "#515965"

        def pts(q):
            return [(x + (i - 50) * r / 50, y + (j - 50) * r / 50) for i, j in q]

        d.ellipse((x - r, y - r, x + r, y + r), outline=c, width=max(2, int(r * 0.11)))
        d.polygon(
            pts(
                [
                    (18, 46),
                    (39, 30),
                    (42, 25),
                    (56, 21),
                    (77, 29),
                    (68, 29),
                    (85, 48),
                    (74, 42),
                    (81, 61),
                    (70, 53),
                    (70, 77),
                    (59, 66),
                    (50, 80),
                    (45, 65),
                    (31, 69),
                    (25, 61),
                    (43, 59),
                    (41, 48),
                    (28, 52),
                    (19, 50),
                ]
            ),
            c,
        )
    elif code == "my":
        d.ellipse((x - r, y - r, x + r, y + r), fill="#162946", outline=LIGHT, width=3)
        gold = "#eaba35"
        d.ellipse((x - 0.72 * r, y - 0.61 * r, x + 0.49 * r, y + 0.61 * r), gold)
        d.ellipse((x - 0.52 * r, y - 0.53 * r, x + 0.53 * r, y + 0.53 * r), "#162946")
        d.polygon(
            [
                (
                    x + r * (0.264 + sin(i * pi / 14) * (0.235 if i % 2 else 0.434)),
                    y - r * cos(i * pi / 14) * (0.235 if i % 2 else 0.434),
                )
                for i in range(28)
            ],
            gold,
        )
    else:
        c = "#88949d" if subtle else RED
        k = "#b8c0c3" if subtle else "#ffcb65"
        d.rectangle(
            (x - 1.95 * r, y - 0.237 * r, x + 1.95 * r, y + 0.237 * r),
            fill=c,
            outline=k,
            width=max(2, int(r * 0.07)),
        )
        star(d, x, y, 1.12 * r, k)
        star(d, x, y, r, c)
        if not subtle:
            d.text((x, y + 0.05 * r), "八一", k, font=font(int(0.39 * r)), anchor="mm")


# Shared by the wing, independently hinged surfaces, speed brakes and root fillet.
# Each half contains a complete plan view using actual dimensions in metres.
PANELS = ("airshow wing", "shoulder", "brake panel", "all moving stabilizer", "foreplane")
FELON = "#435766"
PORCELAIN = "#cdd2d1"
TEAM = "#195594"
SCARLET = "#c12637"
WHITE = "#e3e3dc"


@lru_cache(8)
def plan(key):
    a = MILITARY[key]
    stealth = a["mesh"] == "Su-57"
    w, h = round(a["span"] * 48), round(a["length"] * 96)
    im = Image.new("RGB", (w, 2 * h), PORCELAIN if stealth else TEAM)
    d = ImageDraw.Draw(im)

    def polygon(pts, col, lower=0):
        d.polygon([(round(x * w), round((y + lower) * h)) for x, y in pts], col)

    def line(pts, col, n=2, lower=0):
        d.line([(round(x * w), round((y + lower) * h)) for x, y in pts], col, n)

    if stealth:
        # The dark ridge spreads towards the trailing edge. Use staggered
        # runs in the direction of flight, leaving the forward third pale.
        polygon(
            [
                (0, 0),
                (0.20, 0.25),
                (0.29, 0.45),
                (0.57, 0.63),
                (0.88, 0.73),
                (0.78, 0.786),
                (0.31, 0.826),
                (0.10, 0.975),
                (0, 0.99),
            ],
            FELON,
        )
        bars = (0, 1, -1, 2, -2, 1, 0, -1, -3, 1, 2, -1, 1, -2, 0, 2, 1, -1, 1, -2, 0, -1, 2)
        for i in range(11, 46):
            u = i / 52
            t = 0.41 + 0.34 * u + 0.018 * bars[i % len(bars)]
            t2 = 0.845 - 0.077 * u + 0.012 * bars[(i + 7) % len(bars)]
            x, x1 = round(w * u), round(w * (i + 1) / 52)
            d.rectangle((x, round(t * h), x1, round(t2 * h)), FELON)
            if i % 4 != 0:
                y = t - 0.013 * (1 + (i % 3))
                d.rectangle(
                    (x, round(y * h), x1, round((y + 0.009 + (i % 2) * 0.007) * h)), "#637680"
                )
        for lower in (0, 1):
            polygon(
                [(0.939, 0.66), (1, 0.64), (1, 0.855), (0.967, 0.855), (0.946, 0.79)],
                "#67808b",
                lower,
            )
            line([(0.24, 0.33), (0.94, 0.728), (0.95, 0.81)], "#a5aeae", 3, lower)
            insignia(d, "sukhoi", 0.804 * w, (lower + 0.695) * h, 34)
        polygon([(0.155, 0.79), (0.465, 0.865), (0.522, 0.923), (0.21, 0.858)], "#72838d")
    else:
        for lower in (0, 1):
            polygon([(0, 0), (1, 0), (1, 0.295), (0.29, 0.416), (0, 0.376)], WHITE, lower)
            if lower:
                d.rectangle((0, h, w, 2 * h), "#1e69a2")
            for u0, u1, colour in ((-0.009, 0.024, WHITE), (0.003, 0.018, SCARLET)):
                polygon(
                    [
                        (0.165, 0.71 + u0),
                        (0.59, 0.861 + u0),
                        (0.59, 0.861 + u1),
                        (0.165, 0.71 + u1),
                    ],
                    colour,
                    lower,
                )
            x0, _, x1, _ = a["wing"]
            root = 0.62 * a["width"] / a["span"]
            slope = (x1 - x0) / (1 - root)
            start = x0 - root * slope

            def ribbon(c, width, start=start, slope=slope, x1=x1, lower=lower):
                # One continuous stripe, swept back from the spine to the tip.
                pts = [(0, 0.393), (0.133, 0.398), (0.285, start + 0.285 * slope), (1, x1)]
                pts += [
                    (1, x1 + width * 0.30),
                    (0.285, start + 0.285 * slope + width),
                    (0.133, 0.398 + width * 0.99),
                    (0, 0.393 + width * 1.03),
                ]
                polygon(pts, c, lower)

            if not lower:
                ribbon(WHITE, 0.097)
                ribbon(SCARLET, 0.084)
                ribbon(WHITE, 0.012)
                ribbon(SCARLET, 0.008)
            else:
                ribbon(SCARLET, 0.008)
            insignia(d, "knights", w * 0.802, (lower + 0.729) * h, 36)
    return im


def vertical(a, s):
    # Local UV is projected on the actual side elevation, including rudders.
    head, _, _, aft = a["tail"][:4]
    w = 768
    h = round(w * (a["height"] - a["z"] - 0.136) / ((aft - head) * a["length"]))

    def at(x, y, inner):
        return (round(w * (0.5 + s * (0.5 - x))), round(h * (inner + y)))

    stealth = a["mesh"] == "Su-57"
    im = Image.new("RGB", (w, 2 * h), PORCELAIN if stealth else TEAM)
    d = ImageDraw.Draw(im)
    for inner in (0, 1):

        def poly(pts, col, inner=inner):
            d.polygon([at(x, y, inner) for x, y in pts], col)

        if stealth:
            for i in range(12, 38):
                x = i / 40
                y = 0.86 - 1.01 * x + 0.039 * ((2 * i % 7) - 3)
                poly([(x, y), (x + 0.026, y), (x + 0.026, 0.86), (x, 0.86)], FELON)
            poly([(0.08, 0.848), (1, 0.81), (1, 1), (0.08, 1)], PORCELAIN)
            if not inner:
                insignia(d, "sukhoi", *at(0.646, 0.465, inner), 0.119 * h)
        else:
            if inner:
                poly([(0, 0), (1, 0), (1, 1), (0, 1)], "#1c80a9")
                poly([(0, 0), (1, 0), (1, 0.12), (0, 0.12)], WHITE)
                poly([(0, 0), (0.61, 0), (0.025, 1), (0, 1)], WHITE)
                continue
            # White cap and heel, blue field, thin pinstripes and red rudder.
            poly([(0, 0), (0.701, 0), (0.10, 1), (0, 1)], WHITE)
            for x in (0.653, 0.677, 0.701):
                poly([(x, 0), (x + 0.009, 0), (x - 0.590, 1), (x - 0.599, 1)], SCARLET)
            poly([(0.863, 0), (0.975, 0), (0.874, 1), (0.645, 1)], SCARLET)
            for x in (0.85, 0.868, 0.886):
                poly([(x, 0), (x + 0.008, 0), (x - 0.21, 1), (x - 0.218, 1)], WHITE)
            poly([(0, 0), (1, 0), (1, 0.142), (0, 0.117)], WHITE)
            poly([(0, 0.762), (1, 0.762), (1, 1), (0, 1)], WHITE)
            poly([(0.975, 0.146), (1, 0.148), (1, 1), (0.908, 1)], "#2074a0")
            if not inner:
                insignia(d, "knights", *at(0.674, 0.394, inner), 0.088 * h)
                no = "35" if a["mesh"] == "Su-30SM" else "52"
                d.text(
                    at(0.441, 0.857, 0),
                    no,
                    fill=TEAM,
                    font=font(round(0.159 * h), "arialbd.ttf"),
                    anchor="mm",
                )
                if a["mesh"] == "Su-30SM":
                    d.text(
                        at(0.517, 0.653, 0),
                        "RF-81706",
                        fill=INK,
                        font=font(18, "arialbd.ttf"),
                        anchor="mm",
                    )
                d.text(
                    at(0.512, 0.724, 0),
                    "ВВС РОССИИ",
                    fill=WHITE,
                    font=font(21, "arialbd.ttf"),
                    anchor="mm",
                )
    return im


@lru_cache(3)
def plan_texture(key):
    return mapped(plan(key))


def flight_surface(a, base, subtle):
    """Dorsal and ventral charts at the same scale, including the flap tracks."""
    jet, code = a["mesh"], a["paint"]
    span, length = a["span"] / 2, a["length"]
    px = min(81, 1520 / length)
    w, h = round(span * px), round(length * px)
    im = Image.new("RGB", (w, h * 2), base)
    d = ImageDraw.Draw(im)
    lead, trail, tip, back = a["wing"]
    root = 0.31 * a["width"]

    def pos(u, v, side=0):
        f = lead * (1 - u) + tip * u
        b = trail * (1 - u) + back * u
        return (round((root + (span - root) * u) * px), round(h * (f + (b - f) * v + side)))

    def patch(points, color):
        d.polygon([pos(*p) for p in points], color)

    def edge(points, color, width, side=0):
        d.line([pos(u, v, side) for u, v in points], color, width, joint="curve")

    if jet == "J-20":
        patch(
            [
                (0.06, 0),
                (0.22, 0.14),
                (0.43, 0.23),
                (0.57, 0.39),
                (0.46, 0.53),
                (0.31, 0.49),
                (0.22, 0.69),
                (0.09, 0.61),
            ],
            "#7b858e",
        )
        patch(
            [
                (0.42, 0.024),
                (0.61, 0.09),
                (0.81, 0.08),
                (1, 0.18),
                (1, 1),
                (0.78, 0.91),
                (0.619, 0.73),
                (0.57, 0.564),
                (0.60, 0.37),
                (0.46, 0.24),
            ],
            "#707b86",
        )
        patch(
            [
                (0.14, 0.652),
                (0.316, 0.62),
                (0.415, 0.673),
                (0.557, 0.87),
                (0.68, 0.94),
                (0.72, 1),
                (0.23, 1),
            ],
            "#858f98",
        )
    elif jet in ("J-35A", "J-35"):
        patch([(0.13, 0.057), (0.715, 0.063), (0.445, 0.33), (0.17, 0.386)], "#919ca4")
        patch([(0.62, 0.69), (0.942, 0.64), (0.951, 0.93), (0.815, 0.95)], "#87939c")
    elif jet in ("F-16D", "F/A-18D"):
        patch(
            [
                (0.069, 0.04),
                (0.29, 0.082),
                (0.556, 0.186),
                (0.759, 0.53),
                (0.791, 0.66),
                (0.621, 0.75),
                (0.449, 0.619),
                (0.26, 0.734),
                (0.079, 0.55),
            ],
            "#76818c" if jet == "F-16D" else "#57616b",
        )
    if jet == "J-20":
        im = im.filter(ImageFilter.GaussianBlur(px * 0.067))
        d = ImageDraw.Draw(im)
    for side in (0, 1):
        for u in (0.214, 0.568, 0.813):
            edge([(u, 0.025), (u, 0.72)], "#727c85", 1, side)
        edge([(0.1, 0.132), (1, 0.132)], "#747f88", 1, side)
        edge([(0.09, 0.727), (1, 0.727)], "#5e6973", 1, side)
        if jet in ("J-20", "J-35", "J-35A"):
            edge(
                [(0.09, 0), (0.917, 0), (1, 0.07)],
                "#c7ccca" if jet == "J-20" else "#abb4b8",
                int(px * (0.30 if jet == "J-20" else 0.157)),
                side,
            )
            edge(
                [(0.916, 1), (1, 0.602 if jet == "J-20" else 0.693), (1, 0.067)],
                "#c4c9ca" if jet == "J-20" else "#a3afb5",
                int(px * 0.184),
                side,
            )
            edge([(0.23, 0.998), (0.917, 0.998)], "#b3bdbe", int(px * 0.094), side)
        if jet in ("J-35", "J-15T", "F/A-18D"):
            fold = 0.633 if jet == "J-15T" else 0.711
            edge([(fold, 0), (fold, 1)], "#58616b", 2, side)
        if jet not in ("F-16D", "F-15SG") or not side:
            p = 0.774 if jet in ("J-35", "J-35A", "J-20") else 0.711
            radius = min(0.078 * span, 0.47 if span < 10 else 0.75) * px
            insignia(d, code, *pos(p, 0.453, side), radius, subtle)
    return mapped(im)


def malaysia_tail(d, at, number):
    # Red fin cap, flag, dark squadron shield and a narrow light serial.
    d.rectangle((0, 0, 512, 512), "#343e4d")
    d.rectangle((0, 0, 512, 53), "#c92431")
    x, y = at(0.386, 0.19)
    for j, c in enumerate(("#193051", "#ecbb25", "#193051")):
        d.rectangle((x + 16 * j, y - 20, x + 16 * j + 16, y + 20), c)
    x, y = at(0.50, 0.405)
    d.ellipse((x - 84, y - 81, x + 84, y + 81), fill="#982534", outline="#daaf63", width=4)
    d.ellipse((x - 67, y - 64, x + 67, y + 64), fill="#273144")
    ivory = "#d2d3c6"
    d.polygon(
        [
            (x + i, y + j)
            for i, j in [
                (-46, -39),
                (-29, -29),
                (0, -39),
                (29, -29),
                (46, -39),
                (37, 12),
                (0, 41),
                (-37, 12),
            ]
        ],
        ivory,
    )
    for s in (-1, 1):
        for i in range(3):
            d.polygon(
                [
                    (x + s * 36, y - 23 + 14 * i),
                    (x + s * (5 + 7 * i), y - 11 + 12 * i),
                    (x + s * 33, y - 11 + 14 * i),
                ],
                "#253043",
            )
    d.polygon([(x - 9, y + 10), (x + 9, y + 10), (x, y + 19)], "#343e4d")
    d.text(at(0.49, 0.715), number, fill=LIGHT, font=font(44, "arialbd.ttf"), anchor="mm")


@lru_cache(90)
def chart(key, name, s):
    a = MILITARY[key]
    code = a["paint"]
    jet = a["mesh"]
    number = a["number"]
    flying = code == "knights"
    dim = jet in ("J-20", "J-35", "J-35A", "Y-20A", "J-16")
    base = {
        "rsa": "#64717d" if jet == "F-15SG" else "#939da6",
        "my": "#677480",
        "knights": TEAM,
        "sukhoi": FELON,
        "plan": "#a8b5be",
        "pla": "#9eacb6",
    }[code]
    if code in ("knights", "sukhoi"):
        if name in PANELS:
            return plan_texture(key)
        if name == "airshow fin":
            return mapped(vertical(a, s))
        if name == "engine case":
            nacelle = Image.new("RGB", (256, 768), base)
            pen = ImageDraw.Draw(nacelle)
            pen.rectangle((131, 0, 251, 768), "#20648e" if flying else "#adb6bb")
            pen.rectangle((0, 0, 256, 111 if flying else 149), "#67686a")
            for row in (17, 41, 67, 102):
                pen.line((0, row, 256, row), "#45474a", 3)
            if jet == "Su-57":
                pen.rectangle((0, 432, 255, 767), "#adb4b7")
                for i in (3, 32, 184, 222, 249):
                    pen.line((i, 453, i, 728), "#8c979a", 1)
                for j in (507, 602, 688):
                    pen.line((0, j, 255, j), "#8b959a", 2)
                pen.rectangle((212, 630, 232, 634), "#985955")
            return mapped(nacelle)
    if dim:
        base = {
            "Y-20A": "#626d79",
            "J-20": "#929ca4",
            "J-16": "#929da7",
            "J-35": "#929da6",
            "J-35A": "#8e99a2",
        }[jet]
    if jet == "H-6K":
        base = "#c8cdcf"
    hull = name == "airshow hull"
    fin = name == "airshow fin"
    wing = name == "airshow wing"
    if wing:
        return flight_surface(a, base, dim)
    if name == "inlet cheek" and jet in ("J-35", "J-35A"):
        im = Image.new("RGB", (512, 512), base)
        d = ImageDraw.Draw(im)
        # Legible on the outside of the cheek, clear of the cockpit rails.
        insignia(d, code, 202, 397, 43, True)
        return mapped(im)
    if name == "engine case" and jet in ("J-20", "J-35", "J-35A"):
        image = Image.new("RGB", (512, 512), base)
        d = ImageDraw.Draw(image)
        d.line((476, 458, 503, 431, 476, 402), "#c5cbcd", 4)
        d.line((487, 398, 487, 366), "#747f86", 3)
        d.line((490, 398, 490, 366), "#bcc2c2", 2)
        d.rectangle((492, 452, 495, 468), "#c9cabe")
        d.rectangle((0, 0, 512, 19), "#63696d")
        return mapped(image)
    if jet == "J-20" and name == "foreplane":
        im = Image.new("RGB", (512, 512), "#77838d")
        d = ImageDraw.Draw(im)
        d.line((0, 10, 512, 10, 501, 512), "#c7cdcd", 26)
        d.line((0, 502, 512, 502), "#acb6b9", 16)
        return mapped(im)
    w, h = (2048, 384) if hull else (512, 512) if fin else (32, 32)
    im = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(im)

    def at(t, v):
        return (round((0.5 + s * (0.5 - t)) * w), round(v * h))

    def legend(pos, txt, n, colour):
        d.text(pos, txt, fill=colour, font=font(n, "arialbd.ttf"), anchor="mm")

    def polygon(pts, c):
        d.polygon([at(*p) for p in pts], c)

    if hull:
        if jet == "J-20":
            polygon(
                [
                    (0.254, 0),
                    (0.46, 0),
                    (0.481, 0.218),
                    (0.416, 0.342),
                    (0.369, 0.455),
                    (0.295, 0.331),
                    (0.263, 0.107),
                ],
                "#76828d",
            )
            polygon(
                [
                    (0.532, 0),
                    (0.841, 0),
                    (0.825, 0.33),
                    (0.782, 0.405),
                    (0.675, 0.32),
                    (0.612, 0.445),
                    (0.582, 0.282),
                ],
                "#818d97",
            )
        if jet in ("J-20", "J-35", "J-35A"):
            polygon(
                [(0.121, 0.506), (0.252, 0.582), (0.306, 0.832), (0.279, 0.905), (0.155, 0.752)],
                "#8b969f",
            )
        if jet == "F-16D":
            polygon(
                [
                    (0.309, 0),
                    (0.908, 0),
                    (0.889, 0.386),
                    (0.61, 0.465),
                    (0.443, 0.339),
                    (0.345, 0.194),
                ],
                "#717d89",
            )
        if flying:
            # The 2024 Taiyuan photographs show a red title on the white nose.
            k = 0.362 if jet == "Su-30SM" else 0.32
            im.paste(WHITE, (0, 0, w, h))
            polygon(
                [
                    (0, 0.83),
                    (0.248, 0.695),
                    (0.368, 0.638),
                    (0.666, 0.584),
                    (0.89, 0.385),
                    (1, 0),
                    (1, 1),
                    (0, 1),
                ],
                TEAM,
            )
            polygon([(k, 0), (0.942, 0), (0.82, 0.258), (0.554, 0.553), (k + 0.061, 0.571)], TEAM)
            for offset in (0, 0.006, 0.012):
                polygon(
                    [
                        (k + offset, 0),
                        (k + offset + 0.003, 0),
                        (k + offset + 0.065, 0.571),
                        (k + offset + 0.062, 0.571),
                    ],
                    SCARLET,
                )
            for offset in (0.046, 0.052, 0.058):
                polygon(
                    [
                        (k + offset, 0),
                        (k + offset + 0.003, 0),
                        (k + offset + 0.069, 0.558),
                        (k + offset + 0.066, 0.558),
                    ],
                    WHITE,
                )
            polygon(
                [(k + 0.061, 0), (k + 0.146, 0), (0.622, 0.444), (0.894, 0.583), (k + 0.122, 0.54)],
                SCARLET,
            )
            polygon([(k + 0.14, 0), (k + 0.152, 0), (0.59, 0.314), (0.604, 0.439)], WHITE)
            legend(at(k - 0.077, 0.385), "РУССКИЕ ВИТЯЗИ", 21, "#982a32")
        elif jet == "Su-57":
            # The upper spine is solid. Step only the boundary with the pale belly.
            for i in range(94):
                t, step = i / 94, 1 / 94
                v = (
                    0.4
                    if t < 0.199
                    else 0.419
                    if t < 0.259
                    else 0.377
                    if t < 0.279
                    else 0.398
                    if t < 0.34
                    else 0.432
                    if t < 0.462
                    else 0.483
                )
                v += (0, 2, -1, -2, 1, 0, 3, -1)[i % 8] * 0.025 if t < 0.43 or t > 0.86 else 0
                polygon([(t, v), (t + step + 0.0005, v), (t + step + 0.0005, 1), (t, 1)], PORCELAIN)
                if i in (11, 13, 16, 17, 24, 33, 38, 83, 84, 85):
                    polygon(
                        [
                            (t, v - 0.135),
                            (t + 0.031, v - 0.135),
                            (t + 0.031, v - 0.09),
                            (t, v - 0.09),
                        ],
                        PORCELAIN,
                    )
        elif not dim:
            d.rectangle((0, h * 0.747, w, h), "#c2c9ca" if code != "rsa" else "#9ea6af")
        b = (
            0.054
            if jet == "H-6K"
            else 0.036
            if jet == "Y-20A"
            else 0.105
            if jet == "Su-57"
            else 0.137
        )
        radome = (
            "#343c48"
            if jet in ("J-11B", "JH-7A", "H-6K")
            else "#e3e1d8"
            if flying
            else "#d0d4d3"
            if jet == "Su-57"
            else "#657381"
        )
        radome = {
            "J-15T": "#858f96",
            "J-16": "#b2babe",
            "J-35": "#828c94",
            "J-35A": "#7f8a92",
            "J-20": "#76828d",
            "F/A-18D": "#7d868e",
            "F-15SG": "#606972",
            "F-16D": "#878f97",
        }.get(jet, radome)
        polygon([(0, 0), (b, 0), (b, 1), (0, 1)], radome)
        if code == "my":
            insignia(d, code, *at(0.233, 0.478), 24)
            legend(at(0.293, 0.522), "TUDM", 16, INK)
        if code == "rsa":
            insignia(d, code, *at(0.218, 0.457), 34)
            if jet == "F-15SG":
                legend(at(0.18, 0.461), number, 13, INK)
                d.line((at(0.183, 0.595), at(0.243, 0.595)), "#ac9e69", 4)
                d.line((at(0.249, 0.364), at(0.294, 0.364)), "#31414f", 3)
                for t in (0.147, 0.182, 0.261):
                    d.line((at(t, 0.335), at(t, 0.755)), "#505963", 1)
        if jet == "Su-57":
            d.text(
                at(0.302, 0.283),
                "054",
                font=font(36, "arialbd.ttf"),
                anchor="mm",
                fill="#233e5b",
                stroke_width=1,
                stroke_fill="#c1c8c7",
            )
            # Pale inspection covers and panel seams seen on 054.
            for t in (0.124, 0.238, 0.269, 0.341):
                d.line((at(t, 0.416), at(t, 0.793)), "#9da6a6", 1)
            for t in (0.181, 0.215, 0.328):
                x, y = at(t, 0.584)
                d.rounded_rectangle((x - 10, y - 6, x + 10, y + 6), 3, outline="#959c9e", width=1)
            d.line((at(0.156, 0.726), at(0.249, 0.726)), "#a9ada9", 1)
        if jet == "JH-7A":
            legend(at(0.185, 0.483), number, 32, "#e9c54d")
        if jet == "H-6K":
            legend(at(0.187, 0.515), number, 28, RED)
        if jet in ("Y-20A", "H-6K"):
            insignia(d, code, *at(0.725, 0.469), 23 if dim else 26, dim)
        if jet == "Y-20A":
            for u in (0.16, 0.648):
                x, y = at(u, 0.50)
                d.rounded_rectangle((x - 20, y - 51, x + 20, y + 50), 6, outline=INK, width=2)
                d.ellipse((x - 7, y - 28, x + 7, y - 14), fill=INK)
            for u in (0.2, 0.233, 0.263, 0.59, 0.621):
                x, y = at(u, 0.435)
                d.ellipse((x - 5, y - 7, x + 5, y + 7), fill=INK)
        elif jet == "H-6K":
            for u in (0.136, 0.155, 0.189):
                x, y = at(u, 0.415)
                d.ellipse((x - 9, y - 10, x + 9, y + 10), fill=INK)
        else:
            x, y = at(0.212 if flying else 0.218 if dim else 0.243, 0.492)
            d.polygon(
                [(x - 12, y - 9), (x + 12, y - 9), (x, y + 15)],
                outline="#8daec2" if flying else "#b4baba" if dim else "#d5a449",
                width=3,
            )
        for t in (0.153, 0.287, 0.373, 0.513, 0.79):
            d.line([at(t, 0.065), at(t, 0.969)], fill="#a1a7b0" if flying else "#79838c", width=1)
    if fin:
        if jet == "F-16D":
            d.rectangle((0, 0, w, h), "#929ba2")
            d.line((0, 31, w, 31), fill="#818c94", width=3)
            legend(at(0.472, 0.618), number, 55, "#55616b")
        elif code == "rsa":
            for i in range(17):
                for j in range(2):
                    d.rectangle(
                        (i * 32, j * 19, i * 32 + 32, j * 19 + 19), LIGHT if (i + j) % 2 else INK
                    )
            x, y = at(0.512, 0.396)
            d.polygon(
                [
                    (x - 101, y - 69),
                    (x - 16, y - 19),
                    (x, y - 38),
                    (x + 16, y - 19),
                    (x + 101, y - 69),
                    (x + 54, y + 24),
                    (x, y + 73),
                    (x - 54, y + 24),
                ],
                INK,
            )
            legend(at(0.493, 0.761), number, 77, INK)
        elif code == "my":
            malaysia_tail(d, at, number)
        elif jet == "Y-20A":
            legend(at(0.347, 0.69), number, 32, "#c1c5c9")
        elif jet != "H-6K":
            if jet == "J-20":
                polygon(
                    [
                        (0, 0),
                        (0.772, 0),
                        (0.984, 0.23),
                        (0.815, 0.514),
                        (0.465, 0.674),
                        (0.244, 0.463),
                        (0.189, 0.612),
                        (0, 0.53),
                    ],
                    "#74808a",
                )
                d.line((10, 512, 10, 12, 502, 12, 502, 512), "#c1cacb", 22)
            if jet not in ("J-10C", "J-35A", "J-35"):
                insignia(d, code, *at(0.492, 0.413), 39 if dim else 46, dim)
            if number and jet != "JH-7A":
                legend(
                    at(0.48, 0.623 if jet != "J-10C" else 0.315),
                    number,
                    38 if dim else 46,
                    "#bfc5c7" if dim else "#e4be50" if jet == "J-11B" else "#66737b",
                )
            if jet in ("J-11B", "J-15T"):
                d.rectangle((0, 0, w, 52), "#798692")
            d.line((0, 36, w, 36), fill="#78848a", width=2)
    return mapped(im)


def mapped(im):
    tex = texture(im)
    tex.setWrapU(tex.WMClamp)
    tex.setWrapV(tex.WMClamp)
    return tex


def finish(root, key):
    for node in root.findAllMatches("**/=airshow"):
        node.setTexture(chart(key, node.getTag("airshow"), int(node.getTag("side"))), 1)
