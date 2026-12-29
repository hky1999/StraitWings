"""Type-specific cabin structure. No airline names, colours or registrations."""

from PIL import ImageDraw

from .design import HALF, structure

INK = (26, 43, 72)


def cabin_marks(im, series, length, wide, side):
    if structure(series):
        return  # These have separate bevels, glass and frames on the airframe.
    d = ImageDraw.Draw(im)
    if series in ("737-800", "737 MAX 8"):
        ng_marks(d, side, im.height / 640)
        return

    def at(t, h):
        return round(2048 + side * (0.5 - t) * 4095), round(h)

    def rect(t, h, w, b, c, outline=None, r=0, pen=2):
        x, y = at(t, h)
        d.rounded_rectangle(
            (x - w / 2, y - b / 2, x + w / 2, y + b / 2), r, fill=c, outline=outline, width=pen
        )

    # Window and door spacing by fuselage length, including the partial 747 upper deck.
    def deck(start, end, y, h, doors):
        width = h * 0.66
        n = round((end - start) * length / 0.538)
        for j in range(n + 1):
            u = start + j * (end - start) / n
            if min(abs(u - v) for v in doors) < 0.77 / length:
                continue
            rect(u, y, width, h, "#a4b1bc", r=h * 0.24)
            rect(u, y, width * 0.81, h * 0.83, INK, r=h * 0.21)
            rect(u, y - h * 0.1, width * 0.67, h * 0.45, "#456180", r=h * 0.17)
        for t in doors:
            w = 4096 * 0.87 / length
            rect(t, y + 0.56 * h, w, h * 4.5, None, "#8996a4", h * 0.36, 3)
            rect(t, y - 0.12 * h, 0.38 * h, 0.39 * h, INK, r=h * 0.16)
            rect(t, y + 0.42 * h, 0.73 * w, 5, "#718190")
            rect(t, y + 2.74 * h, w, 7, INK)

    doors = [0.115, 0.475, 0.502, 0.812]
    if wide:
        doors = [0.101, 0.294, 0.583, 0.814]
    if series == "777-300ER":
        doors = [0.099, 0.25, 0.456, 0.651, 0.827]
    if series == "A321":
        doors = [0.107, 0.317, 0.634, 0.83]
    if series == "A321neo":
        doors = [0.104, 0.436, 0.462, 0.652, 0.835]
    if series in ("A319", "737-700"):
        doors = [0.132, 0.495, 0.797]
    deck(doors[0], doors[-1], 340, 27 if wide else 44, doors)


def ng_marks(d, side, scale):
    def xy(y, h):
        return round(2048 + side * y * 2048 / HALF), round(scale * (320 - h * 106))

    def rect(y, h, w, b, col, outline=None, r=0, pen=2):
        a, c = xy(y, h)
        b = b * scale
        d.rounded_rectangle(
            (a - w / 2, c - b / 2, a + w / 2, c + b / 2), r, fill=col, outline=outline, width=pen
        )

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
