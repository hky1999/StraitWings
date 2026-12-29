"""Procedural UV layouts. Colours measured from the user's B-5487 side reference."""

import json
from math import cos, pi

from PIL import Image, ImageDraw

from .mesh import ROOT, font, texture

SPEC = json.loads((ROOT / "assets/B-5487.json").read_text(encoding="utf-8-sig"))
PAINT = {
    k: tuple(v) for k, v in json.loads((ROOT / "assets/B-5487.colors.json").read_text()).items()
}
BODY = (247, 249, 252)
INK = (26, 43, 72)
BLUE = PAINT["tail"]
HALF = SPEC["length"] / 2
SPAN = SPEC["span"] / 2
HEIGHT = SPEC["height"]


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


def body_texture(side):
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
        wave = 0.5 + 0.5 * cos((y + 4) * pi / 20)
        line = 442 - int(85 * wave)
        stripe = int(12 + 35 * (1 - wave))
        d.line((i, line, i, 639), PAINT["belly"])
        d.line((i, line - 2, i, line + stripe), PAINT["turquoise"] if y > 1 else BLUE)
        d.line((i, line + stripe, i, line + stripe + 6), BODY)
        if y < -12.1:
            d.line((i, line - 1, i, int(line + 50 * (-y - 12.1))), BODY)
    for i in range(-24, 24):
        y = 0.513 * i + 0.46
        if -0.95 < y < 1.21 or (side == -1 and 7.8 < y < 8.3):
            continue
        rect(y, 0.32, 29, 45, (188, 196, 201), (211, 214, 217), 11)
        rect(y, 0.32, 24, 39, INK, (64, 77, 95), 9)
        rect(y, 0.38, 19, 20, (57, 79, 103), r=6)
    for y in (-0.61, 0.41):
        rect(y, 0.16, 70, 125, None, (164, 176, 188), 13)
        rect(y, 0.32, 27, 41, INK, (135, 142, 161), 9)
        rect(y, 0.64, 22, 5, (175, 78, 65))
    for y in (-12.36, 14.75):
        rect(y, 0.12, 83, 209, BODY, (171, 177, 187), 17, 3)
        rect(y, 0.45, 17, 17, INK, r=8)
        rect(y, 0.24, 43, 6, (90, 103, 119), r=2)
        rect(y, 0.30, 16, 4, (180, 48, 49))
        rect(y, -0.87, 75, 6, (52, 60, 77))
        for h in (-0.36, 0.48, 0.91):
            rect(y - 0.38, h, 7, 12, (185, 187, 192))
    if side > 0:
        for y in (-8.6, 9.5):
            rect(y, -1.18, 156, 119, None, (116, 154, 195), 11)
    d.text(xy(-10.18, 1.02), SPEC["registration"], INK, font=font(42, "ariali.ttf"), anchor="mm")
    d.text(
        xy(-14.41, 0.23), "BOEING 737-800", PAINT["navy"], font=font(16, "arialbi.ttf"), anchor="mm"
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
        "空 航 门 厦" if side > 0 else SPEC["operator"],
        (19, 49, 120),
        font=font(59, "msyh.ttc"),
        anchor="mm",
    )
    for y in (13.1, -12.9, 1.5):
        rect(y, -0.19, 9, 12, (76, 92, 116), r=3)
    tex = texture(im)
    tex.setWrapV(tex.WMClamp)
    tex.setWrapU(tex.WMClamp)
    return tex


def tail_texture(side):
    im = Image.new("RGB", (1024, 1024), BLUE)
    d = ImageDraw.Draw(im)
    egret(d, 511, 530, 381, 191, BODY, side)
    return texture(im)
