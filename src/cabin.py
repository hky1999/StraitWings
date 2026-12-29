"""Type-specific cabin structure. No airline names, colours or registrations."""

from PIL import ImageDraw

from .design import HALF
from .ng import NG_DOORS, NG_EXITS, ng_chart, window_height

INK = (26, 43, 72)


def cabin_marks(im, series, length, wide, side):
    if series in ("737-800", "737 MAX 8"):
        ng_marks(ImageDraw.Draw(im), side, im.height / 640)


def ng_marks(d, side, scale):
    def xy(y, h):
        return round(2048 + side * y * 2048 / HALF), round(
            scale * 640 * ng_chart(y, window_height(y) + h - 0.32)
        )

    def rect(y, h, w, b, col, outline=None, r=0, pen=2):
        a, c = xy(y, h)
        b = b * scale
        d.rounded_rectangle(
            (a - w / 2, c - b / 2, a + w / 2, c + b / 2), r, fill=col, outline=outline, width=pen
        )

    for y in NG_EXITS:
        rect(y, 0.16, 70, 125, None, (164, 176, 188), 13)
        rect(y, 0.32, 27, 41, INK, (135, 142, 161), 9)
        rect(y, 0.64, 22, 5, (175, 78, 65))
    for y in NG_DOORS:
        rect(y, 0.12, 83, 209, None, (171, 177, 187), 17, 3)
        rect(y, 0.45, 17, 17, INK, r=8)
        rect(y, 0.24, 43, 6, (90, 103, 119), r=2)
        rect(y, 0.30, 16, 4, (180, 48, 49))
        rect(y, -0.87, 75, 6, (52, 60, 77))
        for h in (-0.36, 0.48, 0.91):
            rect(y - 0.38, h, 7, 12, (185, 187, 192))
    if side > 0:
        for y in (-8.6, 9.5):
            rect(y, -1.18, 156, 119, None, (116, 154, 195), 11)
