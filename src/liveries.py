"""Airline markings redrawn from the local registration references on shared UV charts."""

from math import cos, pi, sin

from PIL import Image, ImageDraw

from .cabin import cabin_marks, marking_bays, place_mark
from .design import HALF
from .fleet import resolve
from .insignia import SUN, fin_chart, flag, hna, outline, slope_text
from .mesh import font, texture
from .ng import ng_chart, window_height
from .paint import BLUE, BODY, CZ, INK, egret, kapok

RED = "#df1834"
GOLD = "#ffc914"
NAVY = "#132d59"


def emblem(d, paint, x, y, w, h, s):
    def pt(u, v):
        return x + (u - 0.5) * s * w, y + (v - 0.5) * h

    def poly(coords, c):
        d.polygon([pt(*p) for p in coords], c)

    def oval(u, v, r, c):
        d.ellipse(
            (
                x + (u - 0.5) * s * w - r * w,
                y + (v - 0.5) * h - r * h,
                x + (u - 0.5) * s * w + r * w,
                y + (v - 0.5) * h + r * h,
            ),
            c,
        )

    def curve(controls, c, pen):
        out = []
        for i in range(51):
            t = i / 50
            a = [pt(*p) for p in controls]
            while len(a) > 1:
                a = [
                    (p[0] * (1 - t) + q[0] * t, p[1] * (1 - t) + q[1] * t)
                    for p, q in zip(a, a[1:], strict=False)
                ]
            out.extend(a)
        d.line(out, c, max(1, int(pen * w)))

    if paint == "china":
        # Closed cubic outlines, measured from the beak toward the trailing edge.
        def feather(start, *segments):
            a = start
            path = [(1 - a[0], a[1])]
            for bx, by, cx, cy, x1, y1 in segments:
                for j in range(1, 26):
                    t = j / 25
                    q = 1 - t
                    path.append(
                        (
                            1 - (q**3 * a[0] + 3 * q * q * t * bx + 3 * q * t * t * cx + t**3 * x1),
                            q**3 * a[1] + 3 * q * q * t * by + 3 * q * t * t * cy + t**3 * y1,
                        )
                    )
                a = x1, y1
            poly(path, "#e62121")

        feather(
            (0.008, 0.366),
            (0.17, 0.315, 0.175, 0.407, 0.175, 0.451),
            (0.175, 0.52, 0.17, 0.60, 0.175, 0.665),
            (0.179, 0.753, 0.281, 0.75, 0.281, 0.658),
            (0.28, 0.59, 0.28, 0.51, 0.283, 0.459),
            (0.31, 0.035, 0.787, 0.17, 0.995, 0.012),
            (0.883, 0.259, 0.651, 0.173, 0.495, 0.31),
            (0.365, 0.411, 0.396, 0.543, 0.39, 0.671),
            (0.39, 0.89, 0.068, 0.89, 0.068, 0.676),
            (0.068, 0.61, 0.068, 0.497, 0.068, 0.423),
            (0.067, 0.389, 0.052, 0.362, 0.008, 0.366),
        )
        feather(
            (0.089, 0.79),
            (0.191, 0.958, 0.425, 0.882, 0.425, 0.668),
            (0.425, 0.552, 0.396, 0.404, 0.534, 0.327),
            (0.653, 0.247, 0.819, 0.29, 0.94, 0.159),
            (0.88, 0.386, 0.695, 0.313, 0.593, 0.416),
            (0.52, 0.483, 0.538, 0.576, 0.534, 0.665),
            (0.528, 0.941, 0.237, 1.02, 0.089, 0.79),
        )
        feather(
            (0.227, 0.939),
            (0.341, 1.002, 0.565, 0.905, 0.565, 0.691),
            (0.564, 0.535, 0.583, 0.448, 0.707, 0.438),
            (0.838, 0.424, 0.911, 0.58, 0.814, 0.641),
            (0.742, 0.687, 0.675, 0.617, 0.718, 0.568),
            (0.764, 0.554, 0.723, 0.501, 0.682, 0.544),
            (0.644, 0.581, 0.709, 0.759, 0.585, 0.882),
            (0.48, 0.999, 0.304, 1.006, 0.227, 0.939),
        )
        feather(
            (0.087, 0.347),
            (0.161, 0.267, 0.236, 0.347, 0.283, 0.245),
            (0.268, 0.349, 0.212, 0.339, 0.176, 0.335),
            (0.152, 0.335, 0.129, 0.333, 0.087, 0.347),
        )
    elif paint == "eastern":
        # The red wing and the blue swallow meet at the beak.
        outline(
            d,
            pt,
            "#e51a3e",
            (1, 0.46),
            (0.58, 0.43, 0.38, 0.12, 0.08, 0.02),
            (0.23, 0.25, 0.50, 0.43, 0.76, 0.49),
            (0.39, 0.55, 0.42, 0.86, 0.12, 0.92),
            (0.66, 0.99, 0.79, 0.52, 1, 0.46),
        )
        outline(
            d,
            pt,
            "#1b3069",
            (0.06, 0.31),
            (0.37, 0.41, 0.46, 0.44, 0.58, 0.51),
            (0.40, 0.55, 0.18, 0.69, 0, 0.79),
            (0.23, 0.48, 0.29, 0.57, 0.06, 0.31),
        )
    elif paint == "shandong":
        oval(0.5, 0.5, 0.44, BODY)
        for j in range(3):
            u = 0.59 - 0.16 * j
            outline(
                d,
                pt,
                NAVY,
                (u, 0.025 + j * 0.065),
                (u + 0.21, 0.34, u - 0.11, 0.36, u + 0.05, 0.64),
                (u + 0.12, 0.74, u + 0.09, 0.8, u - 0.028, 0.865),
                (u + 0.08, 0.64, u - 0.12, 0.56, u - 0.057, 0.32),
                (u, 0.20, u - 0.01, 0.17, u, 0.025 + j * 0.065),
            )
    elif paint == "shenzhen":
        c = "#ffda94"
        outline(
            d,
            pt,
            c,
            (0.38, 0.06),
            (0.56, 0.20, 0.71, 0.03, 0.80, 0.17),
            (0.90, 0.22),
            (0.66, 0.23),
            (0.55, 0.19, 0.53, 0.26, 0.73, 0.34),
            (0.35, 0.48, 0.49, 0.96, 0.70, 0.75),
            (0.89, 0.59, 0.68, 0.41, 0.50, 0.62),
            (0.66, 0.56, 0.78, 0.66, 0.65, 0.67),
            (0.49, 0.68, 0.52, 0.47, 0.84, 0.43),
            (0.34, 0.22, 0.39, 0.32, 0.27, 0.34),
            (0.28, 0.13, 0.60, 0.21, 0.38, 0.06),
        )
        for j in range(3):
            outline(
                d,
                pt,
                c,
                (0.49 - j * 0.09, 0.42 + j * 0.10),
                (0.26 - j * 0.07, 0.47 + j * 0.10, 0.19, 0.70, 0.01 + j * 0.07, 1),
                (0.15 + j * 0.06, 0.88, 0.30, 0.61, 0.49 - j * 0.09, 0.42 + j * 0.10),
            )
    elif paint == "kunming":
        for j in range(3):
            y0 = 0.18 + j * 0.112
            outline(
                d,
                pt,
                "#ffd77e",
                (0.03, y0),
                (0.37, y0 + 0.18, 0.86, y0 - 0.05, 0.83, 0.71),
                (0.82, 0.40, 0.20, y0 + 0.35, 0.03, y0),
            )
        outline(
            d,
            pt,
            "#ffd77e",
            (0.92, 0.19),
            (0.54, 0.49, 1, 0.63, 0.60, 0.85),
            (0.36, 0.96, 0.16, 0.77, 0.33, 0.65),
            (0.51, 0.52, 0.70, 0.75, 0.43, 0.74),
            (0.57, 0.92, 0.83, 0.62, 0.72, 0.44),
            (0.68, 0.34, 0.76, 0.21, 0.92, 0.19),
        )
    elif paint == "united":
        d.text((x, y), "CUA", BODY, font=font(max(8, int(w * 0.46)), "arialbi.ttf"), anchor="mm")
    elif paint == "fuzhou":
        oval(0.5, 0.5, 0.47, BODY)

        def seal(u, v):
            return x + (u - 0.5) * w, y + (v - 0.5) * h

        outline(
            d,
            seal,
            RED,
            (0.21, 0.50),
            (0.18, 0.12, 0.83, 0.13, 0.73, 0.46),
            (0.69, 0.22, 0.31, 0.2, 0.29, 0.45),
            (0.25, 0.65, 0.53, 0.62, 0.44, 0.43),
            (0.55, 0.46, 0.43, 0.8, 0.26, 0.59),
        )
        for j in range(2):
            d.arc(
                [seal(0.31 + j * 0.10, 0.30 + j * 0.07), seal(0.81 - j * 0.03, 0.80 - j * 0.07)],
                -50,
                250,
                RED,
                max(1, int(w * 0.048)),
            )
        d.line(
            [seal(0.55, 0.5), seal(0.72, 0.52), seal(0.65, 0.59), seal(0.57, 0.55)],
            RED,
            max(1, int(w * 0.04)),
        )
    elif paint == "ruili":
        for j in range(3):
            outline(
                d,
                pt,
                "#e5372c",
                (0.02 + j * 0.06, 0.02 + j * 0.18),
                (0.35, 0.32 + j * 0.10, 0.61, 0.60, 0.94 - j * 0.12, 0.58 + j * 0.063),
                (0.73 - j * 0.14, 0.64 + j * 0.064),
                (0.42, 0.46 + j * 0.10),
            )
        poly([(0.13, 0.97), (0.64, 0.79), (0.43, 0.98)], "#e5372c")
    elif paint == "hebei":
        oval(0.5, 0.5, 0.45, "#0751a3")
        outline(
            d,
            pt,
            RED,
            (0.12, 0.74),
            (-0.16, 0.24, 0.49, -0.20, 0.9, 0.21),
            (0.7, 0.59, 0.12, 0.29, 0.12, 0.74),
        )
        outline(
            d,
            pt,
            BODY,
            (0.82, 0.24),
            (0.73, 0.51, 0.2, 0.36, 0.19, 0.67),
            (0.2, 0.99, 0.67, 0.89, 0.44, 0.7),
            (0.46, 0.59, 0.67, 0.66, 0.82, 0.24),
        )
        for j in range(3):
            curve(
                [(0.36, 0.58 + j * 0.055), (0.63, 0.54 + j * 0.074), (0.77, 0.39 + j * 0.045)],
                BODY,
                0.032,
            )
    elif paint == "airasia":
        d.text(
            (x, y), "AirAsia", BODY, font=font(max(9, int(w * 0.294)), "arialbi.ttf"), anchor="mm"
        )
    elif paint == "malaysia":
        poly(
            [
                (0, 0.13),
                (0.75, 0.13),
                (1, 0.42),
                (0.6, 0.42),
                (0.42, 0.27),
                (0.33, 0.51),
                (0.07, 0.51),
            ],
            RED,
        )
        poly(
            [
                (0.04, 0.56),
                (0.33, 0.56),
                (0.48, 0.75),
                (0.63, 0.52),
                (0.97, 0.52),
                (0.72, 0.91),
                (0.11, 0.91),
            ],
            NAVY,
        )
    elif paint == "xiamen":
        egret(d, x, y, w, h, BODY, s)
    elif paint == "southern":
        kapok(d, x, y, w, h)


def tail(side, reg):
    a = resolve(reg)
    p = a["paint"]
    bg = (
        BODY if p in ("china", "eastern", "ruili", "malaysia", "emirates", "british") else a["base"]
    )
    im = Image.new("RGB", (1024, 1024), bg)
    d = ImageDraw.Draw(im)
    ng = a["series"] in ("737-800", "737 MAX 8")
    project = fin_chart(side, ng)
    if p in ("hainan", "suparna"):
        hna(d, project)
    elif p == "china":
        emblem(
            d,
            p,
            512 - 48 * side if ng else 512 - 36 * side,
            572 if ng else 591,
            342 if ng else 332,
            512 if ng else 545,
            side,
        )
    elif p in ("emirates", "british"):
        flag(d, project, p == "emirates")
    elif p == "airasia":
        slope_text(im, project, "AirAsia", "arialbi.ttf", -side * 51, (702, 209))
    elif p == "united":
        slope_text(im, project, "CUA", "arialbd.ttf", -side * 46, (610, 245))
    else:
        x, y = project(0.55 if p in ("shenzhen", "kunming", "fuzhou", "shandong") else 0.50, 0.575)
        w, h = {
            "shenzhen": (338, 443),
            "kunming": (371, 419),
            "shandong": (359, 432),
            "hebei": (337, 413),
            "fuzhou": (429, 507),
            "ruili": (337, 462),
            "eastern": (328, 441),
            "malaysia": (367, 467),
        }.get(p, (350, 413))
        emblem(d, p, x, y, w, h, side)
    t = texture(im)
    t.setWrapU(t.WMClamp)
    t.setWrapV(t.WMClamp)
    return t


def tip(reg):
    a = resolve(reg)
    p = a["paint"]
    bg = BODY if p in ("china", "eastern", "ruili", "malaysia", "emirates", "xiamen") else a["base"]
    im = Image.new("RGB", (256, 512), bg)
    if p in ("hainan", "suparna"):
        hna(ImageDraw.Draw(im), lambda u, v: (248 * u, 406 * v + 39))
    elif p != "xiamen":
        emblem(ImageDraw.Draw(im), p, 126, 245, 152, 148, -1)
    return texture(im)


def cowling_texture(reg):
    a = resolve(reg)
    color = a["base"] if a["paint"] in ("airasia", "british") else BODY
    return texture(Image.new("RGB", (4, 4), color))


def nose_insignia(d, at, length, operator, series):
    """Small alliance marks sketched from the local B-2486 and B-2760 views."""
    if operator == "china" and series in ("747-8", "737 MAX 8"):
        x, y = at(7.68 / length, 200) if series == "747-8" else at(3.94 / length, 279)
        for j in range(5):
            a = j * 2 * pi / 5 - 0.36

            def point(t, radius, a=a):
                return x + radius * cos(a + t), y + 1.14 * radius * sin(a + t)

            d.polygon([point(0, 21), point(-0.64, 14), point(0.44, 7)], "#495160")
            d.polygon([point(0, 21), point(0.44, 7), point(0.63, 14)], "#aeb4bb")
    elif operator == "xiamen" and series.startswith("787"):
        x, y = at(5.44 / length, 340)
        d.ellipse((x - 26, y - 28, x + 26, y + 28), outline="#596984", width=2)
        for dy in (-6, 0, 6):
            d.line(
                [(x + i, y + dy - 0.46 * i + 3 * sin(i / 5)) for i in range(-17, 18)],
                fill=NAVY,
                width=2,
            )


def underwing_titles(side, reg):
    info = resolve(reg)
    pic = Image.new(
        "RGB", (1024, 436), BODY if info["series"].startswith("787") else (204, 212, 219)
    )
    if info["registration"].startswith("B-"):
        text = info["registration"] if side < 0 else info["operator"]
        pen = ImageDraw.Draw(pic)
        family = "arial.ttf" if side < 0 else "msyh.ttc"
        size = min(123, int(100 * 576 / font(100, family).getlength(text)))
        pen.text((524, 230), text, fill=INK, font=font(size, family), anchor="mm")
    return texture(pic)


def china_max_bands(draw, x, station):
    """Maintain the waterlines over the shrinking nose instead of painting constant UV rows."""
    y = max(-12.8, min(HALF - 0.008, station))
    run = max(0, HALF - y)
    ratio = min(1, run / 5.8)
    spread = min(1, (run / 2.95) ** 0.72)
    z = window_height(y) - 0.324 - 0.63 * (1 - ratio) ** 2
    edges = [round(768 * ng_chart(y, z - offset * spread)) for offset in (0, 0.060, 0.245, 0.515)]
    for start, end, color in (
        (edges[0], edges[1], NAVY),
        (edges[2], edges[3], "#143b69"),
        (edges[3], 767, (230, 232, 232)),
    ):
        draw.line((x, start, x, end), color)


def national_flag(draw, x, y):
    draw.rectangle((x - 40, y - 27, x + 40, y + 27), "#dc1d2a")
    for dx, dy, r, angle in [
        (-26, -13, 8, 0),
        (-13, -22, 3, 0.4),
        (-8, -16, 3, -0.3),
        (-8, -9, 3, 0.3),
        (-13, -4, 3, -0.4),
    ]:
        points = []
        for i in range(10):
            a = angle + pi * i / 5
            radius = r * (0.382 if i % 2 else 1)
            points.append((x + dx + radius * sin(a), y + dy - radius * cos(a)))
        draw.polygon(points, GOLD)


def fuselage(s, reg):
    a = resolve(reg)
    p = a["paint"]
    series = a["series"]
    length = a["length"]
    root = a["base"]
    wide = a["width"] > 5
    jumbo = series == "747-8"
    double = series == "A380-800"
    ca_max = p == "china" and series == "737 MAX 8"
    im = Image.new("RGB", (4096, 768), BODY)
    d = ImageDraw.Draw(im)

    def at(t, h):
        return round(2048 + s * (0.5 - t) * 4095), round(h)

    def rect(t, h, w, b, c, outline=None, r=0, pen=2):
        x, y = at(t, h)
        d.rounded_rectangle(
            (x - w / 2, y - b / 2, x + w / 2, y + b / 2), r, fill=c, outline=outline, width=pen
        )

    bays = list(marking_bays(a))

    def reserve(t, width):
        lo, hi = t - width / 2 - 0.009, t + width / 2 + 0.009
        bays[:] = [
            (x1, x2)
            for left, right in bays
            for x1, x2 in ((left, min(right, lo)), (max(left, hi), right))
            if x2 - x1 > 0.01
        ]

    def title(t, y, txt, px, clr, face="arialbi.ttf", limit=0.33):
        if not txt:
            return
        size = min(px, int(px * limit * 4096 / max(1, font(px, face).getlength(txt))))
        # Oversized wraparound paint and underbelly URLs are separate from the
        # main-deck lettering. Reserve actual glyph bounds on each side.
        if y < 400 and txt != "airasia.com":
            left, _, right, _ = font(size, face).getbbox(txt, anchor="mm")
            width = (2 * max(-left, right) + 6) / 4095
            t, scale = place_mark(bays, t, width)
            size = max(1, int(size * scale + 1e-6))
            reserve(t, width * scale)
        d.text(at(t, y), txt, clr, font=font(size, face), anchor="mm")

    def line(x, y, b, c):
        d.line((x, int(y), x, int(y + b)), c)

    # UV u runs from nose to tail in aircraft coordinates, irrespective of side.
    for x in range(4096):
        t = 0.5 - s * (x - 2048) / 4095
        if p in ("hainan", "suparna"):
            # The gold lower ribbon meets the red belly. Its upper edge then
            # sweeps into the cloud at the base of the fin, below the aft exit.
            if t > 0.163:
                q = max(0, min(1, (t - 0.163) / 0.24))
                y = 385 + 221 * (1 - q) ** 3 + 9 * sin(t * 15)
                ng = series in ("737-800", "737 MAX 8")
                bend = 0.805 if ng else 0.839
                aft = max(0, min(1, (t - 0.545) / (bend - 0.545)))
                roof = y - 430 * aft**2.6
                bottom = 413 + 970 * max(0, t - 0.36) ** 1.55
                line(x, roof, (bottom - roof) * q + 3, root)
                if t < 0.844:
                    line(
                        x, y + 32 * q + 1390 * max(0, t - 0.413) ** 1.95, (46 + 104 * aft) * q, SUN
                    )
                if 0.57 < t < bend + 0.036:
                    line(x, y - 370 * aft**3, 45 * aft + 8, SUN)
        elif p == "fuzhou":
            if t > 0.17:
                y = 405 + 45 * cos((t - 0.17) * 12)
                line(x, y, 24, root)
                if t > 0.42:
                    for j in range(3):
                        line(x, y + 35 + j * 23 + 335 * max(0, t - 0.48), 14, root)
                if t > 0.66:
                    line(x, y - 12300 * (t - 0.66) ** 2, 19600 * (t - 0.66) ** 2, root)
        elif p in ("shenzhen", "kunming"):
            if t > 0.42:
                # Gold ribbons slope from the crown toward the aft belly.
                edge = 205 + (t - 0.51) * 1750
                if p == "kunming":
                    edge = 305 + (t - 0.56) * 1180
                if edge > 0:
                    line(x, 0, edge, root)
                    line(x, edge, 10, a["accent"])
                    line(x, edge + 11, 22, root)
                    line(x, edge + 34, 9, a["accent"])
                    line(x, edge + 44, 19, root)
        elif ca_max:
            china_max_bands(d, x, 2 * HALF * (0.5 - t))
        elif p == "china":
            top = 331 if jumbo else 380 if series == "C919" else 375
            if series in ("737-800", "737 MAX 8"):
                station = max(-12.8, min(12.7, length * (0.5 - t)))
                top = round(768 * ng_chart(station, window_height(station) - 0.308))
            gap = 19 if jumbo else 34
            depth = 32 if jumbo else 37
            line(x, top, 8, NAVY)
            line(x, top + gap, depth, "#154580")
            line(x, top + gap + depth, 400, (208, 216, 222))
        elif p == "southern":
            # Main deck of the A380 is below the widest cross section.
            y = (449 if double else 384) + 16 * cos(4 * t)
            if t < 0.833:
                for top, h, c in [
                    (0, 20, CZ["tail"]),
                    (20, 5, GOLD),
                    (25, 54, CZ["navy"]),
                    (79, 5, GOLD),
                    (84, 15, CZ["tail"]),
                ]:
                    if t < 0.831 - top * 0.00075:
                        line(x, y + top, h + 1, c)
        elif p == "xiamen":
            y = 479 + 52 * cos((t - 0.08) * 6.35)
            line(x, y, 410, "#07519b")
            line(x, y, 26, ("#67c8df" if t < 0.5 else BLUE))
            line(x, y + 27, 5, BODY)
        elif p == "airasia":
            if 0.068 < t < 0.84 and not 0.67 < t < 0.735:
                line(x, 0, 768, RED)
            if t > 0.817:
                line(x, 0, 768, RED)
        elif p == "united":
            line(x, 379, 31, RED)
            line(x, 425, 14, RED)
            if t > 0.694:
                line(x, 0, 180 + 900 * (t - 0.69), RED)
        elif p == "hebei" and t > 0.49:
            y = 179 + 468 * (t - 0.49)
            line(x, y, 18 + 86 * (t - 0.49), root)
            line(x, y + 18 + 86 * (t - 0.49), max(0, 2600 * (t - 0.66)), NAVY)
            if t > 0.70:
                line(x, 0, max(0, 1600 * (t - 0.70)), root)
        elif p == "malaysia" and t > 0.35:
            y = 465 + 76 * cos(t * 13)
            for i in range(4):
                line(x, y + 29 * i, 15, RED)
            if t > 0.66:
                line(x, y - 28, 159, NAVY)
        elif p == "british":
            line(x, 465, 360, NAVY)
            if t > 0.76:
                line(x, 322 + 65 * cos(t * 16), 28, RED)
        elif p == "emirates" and t > 0.69:
            line(x, 682 - (t - 0.69) * 1824, 70, RED)
    if jumbo:
        rect(0.198, 135, 1166, 93, BODY)

    ty = 315 if double else 269 if wide else 235
    if p == "china" and jumbo:
        ty = 281
    elif p == "china" and not wide:
        ty = 266
    if ca_max:
        mark, _ = place_mark(bays, 0.159, 82 / 4095)
        reserve(mark, 82 / 4095)
        national_flag(d, *at(mark, 251))
        en, cn = (0.242, 0.38) if s < 0 else (0.38, 0.242)
        title(en, 253, a["title"], 62, "#172331", "arialbd.ttf", 0.134)
        title(cn, 253, " ".join(a["operator"]), 65, "#172331", "STXINGKA.TTF", 0.141)
    elif p == "airasia":
        title(0.37, 290, "airasia.com", 225, BODY, limit=0.54)
    elif p == "emirates":
        if series == "777-300ER":
            d.text(
                at(3.25 / length, 380),
                "BOEING 777-300ER",
                INK,
                font=font(19, "arialbi.ttf"),
                anchor="mm",
            )
        title(0.292, ty, "Emirates", 158, root, "timesbd.ttf", 0.303)
        title(0.337, 466 if double else 440, "www.emirates.com", 32, "#35363a", "arial.ttf")
    elif p == "shandong":
        title(0.239, 298, "SDA", 156, NAVY, limit=0.18)
        d.arc((at(0.235, 0)[0] - 235, 125, at(0.235, 0)[0] + 235, 359), 45, 165, "#ed7821", 27)
        title(0.479, 240, "山东航空   SHANDONG AIRLINES", 51, NAVY, "msyhbd.ttc")
    elif p in ("british", "malaysia"):
        title(0.342, ty, a["title"], 78, NAVY, "timesbd.ttf")
        if p == "british":
            rect(0.209, 169, 320, 23, RED, r=11)
        else:
            x, y = at(0.707, 431)
            d.ellipse((x - 91, y - 64, x + 91, y + 64), GOLD)
            d.ellipse((x - 63, y - 65, x + 111, y + 56), NAVY)
    else:
        en = a["title"]
        cn = a["operator"]
        if p == "china":
            flag, _ = place_mark(bays, 0.171 if jumbo else 0.169, 91 / 4095)
            reserve(flag, 91 / 4095)
            rect(flag, ty - 3, 91, 50, RED)
            rect(flag + 0.006 * s, ty - 12, 13, 13, GOLD)
            for dx, dy in [(0.003, -21), (0.0016, -15), (0.0016, -8), (0.003, -2)]:
                rect(flag + s * dx, ty + dy, 4, 4, GOLD)
        if p == "xiamen":
            mark, _ = place_mark(bays, 0.156, 134 / 4095)
            reserve(mark, 134 / 4095)
            egret(d, *at(mark, ty), 134, 55, BLUE, s)
        first = 0.256 if p in ("china", "xiamen") else 0.221
        second = 0.444 if not wide else 0.41
        if s == 1 and not jumbo:
            first, second = second, first
        if jumbo:
            first, second = 0.261, 0.44
        if series.startswith("787") and p == "xiamen":
            divider = 18.98 / length
            first, second = (divider + 0.070, 0.237) if s < 0 else (0.237, divider + 0.070)
        if p in ("hainan", "suparna", "shenzhen", "kunming", "fuzhou", "ruili", "hebei"):
            first, second = (0.338, 0.207) if s < 0 else (0.207, 0.338)
            if wide:
                first, second = (0.39, 0.221) if s < 0 else (0.221, 0.39)
        if p == "china" and series in ("A320neo", "A320", "C919"):
            first, second = (0.277, 0.475) if s < 0 else (0.475, 0.277)
        title(
            first,
            ty,
            en,
            63 if not wide else 52,
            NAVY
            if p in ("china", "eastern", "xiamen")
            else RED
            if p in ("hainan", "suparna", "ruili")
            else INK,
            "arialbi.ttf" if p != "southern" else "timesbd.ttf",
            0.181,
        )
        title(
            second,
            ty,
            " ".join(cn[::-1] if s > 0 and p in ("southern", "xiamen") else cn),
            50 if wide else 55,
            RED if p in ("hainan", "eastern", "suparna", "ruili") else NAVY,
            "msyhbd.ttc",
            0.169,
        )
    title(
        0.659
        if p in ("hainan", "suparna")
        else 0.713
        if double
        else 0.675
        if series == "737-700"
        else 0.731
        if series in ("A319", "A320", "A320neo")
        else 0.753,
        315 if double else 256,
        a["registration"],
        32 if wide else 43,
        BODY if p in ("airasia", "united", "shenzhen", "kunming", "fuzhou", "hebei") else INK,
        "arialbd.ttf",
        0.085,
    )
    if ca_max:
        title(3.17 / length, 488, "737-8", 21, INK, "arialbi.ttf", 0.035)
    else:
        title(0.86, 318, series.upper(), 17, INK, "ariali.ttf", 0.085)
    nose_insignia(d, at, length, p, series)
    cabin_marks(im, series, length, wide, s)
    tex = texture(im)
    tex.setWrapU(tex.WMClamp)
    tex.setWrapV(tex.WMClamp)
    return tex
