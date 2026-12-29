"""Procedural UV layouts. Colours measured from the user's B-5487 side reference."""

import json
from functools import lru_cache
from math import acos, cos, pi

from PIL import Image, ImageDraw

from .cabin import cabin_marks
from .design import BODY as BODY
from .design import HALF
from .fleet import DEFAULT, resolve
from .mesh import ROOT, font, texture

PAINT = {
    k: tuple(v) for k, v in json.loads((ROOT / "assets/B-5487.colors.json").read_text()).items()
}
INK = (26, 43, 72)
BLUE = PAINT["tail"]


def egret(d, x, y, width, height, color, side):
    points = [
        (0, 0.18),
        (0.36, 0.12),
        (0.40, 0.15),
        (0.44, 0.34),
        (0.5, 0.44),
        (0.56, 0.46),
        (0.65, 0.4),
        (0.83, 0.08),
        (0.88, 0.04),
        (1, 0),
        (0.89, 0.12),
        (0.78, 0.36),
        (0.62, 0.68),
        (0.51, 0.83),
        (0.39, 0.94),
        (0.25, 1),
        (0.13, 0.98),
        (0.03, 0.90),
        (0.18, 0.91),
        (0.27, 0.86),
        (0.31, 0.77),
        (0.3, 0.65),
        (0.26, 0.52),
        (0.19, 0.4),
    ]
    d.polygon([(x + width * (a - 0.5) * side, y + height * (b - 0.5)) for a, b in points], color)


CZ = {k: tuple(v) for k, v in json.loads((ROOT / "assets/B-5699.colors.json").read_text()).items()}


def southern_edges(distance):
    from .ng import PROFILE

    d = max(0, distance)
    if d >= 9:
        return [309, 332, 337, 389, 394, 414]
    for a, b in zip(PROFILE, PROFILE[1:], strict=False):
        if d <= b[0]:
            t = (d - a[0]) / (b[0] - a[0])
            upper, lower = [a[i] + (b[i] - a[i]) * t for i in (2, 3)]
            break
    # The side stripe curves gently down over the radome. A UV-space width
    # would collapse the blue area into a point just ahead of the static ports.
    z = (upper + lower) / 2
    r = (upper - lower) / 2
    values = []
    k = min(1, d / 5.6)
    k = k * k * (3 - 2 * k)
    for px, front in zip(
        (309, 332, 337, 389, 394, 414), (2.835, 2.715, 2.674, 2.139, 2.10, 1.955), strict=True
    ):
        h = front * (1 - k) + (2.97 + 1.96 * cos(px * pi / 640)) * k
        values.append(round(640 * acos(max(-1, min(1, (h - z) / r))) / pi))
    return values


def kapok(d, x, y, w, h):
    # Outline and inner petals of the cotton-tree flower.
    gold = (255, 231, 167)
    red = CZ["flower"]

    def pt(u, v):
        return x + w * u, y + h * v

    for s in (-1, 1):
        shape = [
            (0, 0.51),
            (0.13, 0.48),
            (0.22, 0.39),
            (0.245, 0.27),
            (0.25, -0.08),
            (0.30, -0.16),
            (0.32, -0.07),
            (0.385, -0.015),
            (0.46, -0.05),
            (0.49, -0.15),
            (0.47, -0.24),
            (0.405, -0.31),
            (0.29, -0.345),
            (0.16, -0.335),
            (0.09, -0.36),
            (0, -0.367),
        ]
        outline = [pt(s * u, v) for u, v in shape]
        d.polygon(outline, red)
        d.line(outline, gold, round(0.038 * w), joint="curve")
        for a in (0.06, 0.16):
            d.line(
                [
                    pt(s * u, v)
                    for u, v in [(a, 0.23), (a, -0.14), (a + 0.035, -0.25), (a + 0.14, -0.33)]
                ],
                gold,
                int(0.028 * w),
                joint="curve",
            )
        d.line(
            [
                pt(s * u, v)
                for u, v in [(0, 0.18), (0.06, 0.23), (0.12, 0.31), (0.17, 0.23), (0.23, 0.2)]
            ],
            gold,
            int(0.025 * w),
        )
    for i in (-1, 0, 1):
        u = i * 0.135
        v = -0.44 + 0.045 * abs(i)
        d.ellipse(
            [pt(u - 0.055, v - 0.075), pt(u + 0.055, v + 0.075)], red, gold, max(1, int(0.023 * w))
        )


@lru_cache(8)
def door_texture(reg=DEFAULT):
    a = resolve(reg)
    short = a["paint"] == "southern" or (a["paint"] == "china" and a["series"] == "737 MAX 8")
    white = resolve(reg)["paint"] != "xiamen"
    im = Image.new("RGB", (256, 64), BODY if white else BLUE)
    ImageDraw.Draw(im).text(
        (128, 32),
        resolve(reg)["registration"][-3:] if short else resolve(reg)["registration"].split("-")[-1],
        INK if white else BODY,
        font=font(44),
        anchor="mm",
    )
    return texture(im)


@lru_cache(8)
def winglet_texture(reg=DEFAULT):
    cz = resolve(reg)["paint"] == "southern"
    if resolve(reg)["paint"] not in ("xiamen", "southern"):
        from .liveries import tip

        return tip(reg)
    im = Image.new("RGB", (256, 512), CZ["tail"] if cz else BODY)
    if cz:
        kapok(ImageDraw.Draw(im), 126, 263, 151, 144)
    return texture(im)


@lru_cache(8)
def body_texture(side, reg=DEFAULT):
    cz = resolve(reg)["paint"] == "southern"
    if resolve(reg)["series"] != "737-800" or resolve(reg)["paint"] not in ("southern", "xiamen"):
        from .liveries import fuselage

        return fuselage(side, reg)
    im = Image.new("RGB", (4096, 640), BODY)
    d = ImageDraw.Draw(im)

    def xy(y, h):
        return round(2048 + side * y * 2048 / HALF), round(320 - h * 106)

    def rect(y, h, w, b, col, outline=None, r=0, pen=2):
        a, c = xy(y, h)
        d.rounded_rectangle(
            (a - w / 2, c - b / 2, a + w / 2, c + b / 2), r, fill=col, outline=outline, width=pen
        )

    # The wave rises towards the aft cabin and narrows below the flight deck.
    for i in range(4096):
        y = side * (i - 2048) * HALF / 2048
        if cz:
            # Project physical paint heights onto each elliptical cross-section.
            # Both halves of the radome must converge to the same navy centre.
            edges = southern_edges(HALF - y)
            for j, (color, start) in enumerate(
                zip(
                    (CZ["tail"], (250, 172, 34), CZ["navy"], (251, 175, 37), CZ["tail"]),
                    (-11.9, -11.9, -10.9, -9.7, -9.7),
                    strict=True,
                )
            ):
                if y > start and edges[j + 1] > edges[j]:
                    d.line((i, edges[j], i, edges[j + 1] - 1), color)
            continue
        wave = 0.5 + 0.5 * cos((y + 4) * pi / 20)
        line = 442 - int(85 * wave)
        # Reduce the colour wedge where the two UV charts meet at the radome tip.
        if y > HALF - 2.1:
            t = (HALF - y) / 2.1
            line = round(351 + (line - 351) * t * (2 - t))
        stripe = int(12 + 35 * (1 - wave))
        d.line((i, line, i, 639), PAINT["belly"])
        d.line((i, line - 2, i, line + stripe), PAINT["turquoise"] if y > 1 else BLUE)
        d.line((i, line + stripe, i, line + stripe + 6), BODY)
        if y < -12.1:
            d.line((i, line - 1, i, int(line + 50 * (-y - 12.1))), BODY)
    d.text(
        xy(-10.18, 1.02),
        resolve(reg)["registration"],
        INK,
        font=font(42, "ariali.ttf"),
        anchor="mm",
    )
    if cz:
        d.text(xy(-8.85, -0.46), "BOEING 737-800", BODY, font=font(19, "arialbi.ttf"), anchor="mm")
        d.text(
            xy(4.4 if side > 0 else 9.4, 1.09),
            "CHINA SOUTHERN",
            INK,
            font=font(58, "timesbd.ttf"),
            anchor="mm",
        )
        d.text(
            xy(10 if side > 0 else 4.2, 1.1),
            "空 航 方 南 国 中" if side > 0 else "中 国 南 方 航 空",
            INK,
            font=font(65, "msyh.ttc"),
            anchor="mm",
        )
    else:
        d.text(
            xy(-14.41, 0.23),
            "BOEING 737-800",
            PAINT["navy"],
            font=font(16, "arialbi.ttf"),
            anchor="mm",
        )
        egret(d, *xy(12.17, 1.13), 174, 78, BLUE, side)
        label = "XIAMENAIR"
        d.text(
            xy(5.54 if side > 0 else 7.93, 1.12),
            label,
            (14, 50, 135),
            font=font(79, "ariali.ttf"),
            anchor="mm",
            stroke_width=1,
        )
        d.text(
            xy(9.35 if side > 0 else 3.85, 1.12),
            "空 航 门 厦" if side > 0 else resolve(reg)["operator"],
            (19, 49, 120),
            font=font(59, "msyh.ttc"),
            anchor="mm",
        )
    for y in (13.1, -12.9, 1.5):
        rect(y, -0.19, 9, 12, (76, 92, 116), r=3)
    cabin_marks(im, "737-800", 2 * HALF, False, side)
    tex = texture(im)
    tex.setWrapV(tex.WMClamp)
    tex.setWrapU(tex.WMClamp)
    return tex


@lru_cache(8)
def tail_texture(side, reg=DEFAULT):
    if resolve(reg)["paint"] not in ("xiamen", "southern"):
        from .liveries import tail

        return tail(side, reg)
    if resolve(reg)["paint"] == "southern":
        im = Image.new("RGB", (1024, 1024), CZ["tail"])
        kapok(ImageDraw.Draw(im), 511, 576, 298, 371)
        return texture(im)
    im = Image.new("RGB", (1024, 1024), BLUE)
    d = ImageDraw.Draw(im)
    egret(d, 511, 530, 381, 191, BODY, side)
    return texture(im)


def apply_finish(root, key):
    """Bind only the replaceable slots. Airframe parts and joint state stay untouched."""
    from .liveries import cowling_texture, underwing_titles

    info = resolve(key)
    shader = 10.0 if info["paint"] == "southern" and info["series"] == "737-800" else 0.0
    for slot, fn in (
        ("pressure hull", body_texture),
        ("vertical fin", tail_texture),
        ("winglet", winglet_texture),
        ("cowling", cowling_texture),
        ("underwing titles", underwing_titles),
        ("nose doors", door_texture),
    ):
        for node in root.findAllMatches("**/" + slot):
            if slot == "pressure hull":
                node.setShaderInput("kind", shader)
            side = node.getTag("side")
            node.setTexture(fn(int(side), key) if side else fn(key), 1)
