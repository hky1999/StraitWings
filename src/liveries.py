"""Airline markings redrawn from the local registration references on shared UV charts."""

from math import cos, sin

from PIL import Image, ImageDraw

from .fleet import FLEET
from .mesh import font, texture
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
        for i in range(3):
            a = 0.15 + 0.16 * i
            curve(
                [
                    (0, a),
                    (0.79, a - 0.19),
                    (0.12, 1.07),
                    (0.45 + i * 0.11, 0.87),
                    (0.22 + i * 0.11, 0.38),
                    (0.68, 0.48 - i * 0.14),
                    (0.96, 0.55 - i * 0.14),
                ],
                RED,
                0.066,
            )
        d.line([pt(0.94, 0.25), pt(0.99, 0.17)], RED, int(0.045 * w) + 1)
    elif paint in ("hainan", "suparna"):
        oval(0.522, 0.54, 0.158, GOLD)
        oval(0.535, 0.535, 0.096, RED)
        for j in range(4):
            curve(
                [
                    (0.16 + j * 0.048, 0.18 + j * 0.062),
                    (0.42, 0.23 + j * 0.065),
                    (0.88, 0.04 + j * 0.091),
                    (0.966, 0.32 + j * 0.036),
                ],
                GOLD,
                0.04,
            )
            curve(
                [
                    (0.18 + j * 0.044, 0.167 + j * 0.058),
                    (0.14, 0.79),
                    (0.92, 0.99 - j * 0.07),
                    (0.74, 0.43 + j * 0.03),
                ],
                GOLD,
                0.043,
            )
    elif paint == "eastern":
        poly(
            [(0.12, 0.12), (0.46, 0.12), (0.98, 0.5), (0.46, 0.88), (0.12, 0.88), (0.62, 0.50)], RED
        )
        poly([(0.16, 0.29), (0.81, 0.52), (0.15, 0.69), (0.42, 0.51)], NAVY)
    elif paint == "shandong":
        oval(0.5, 0.49, 0.4, BODY)
        for k in range(3):
            curve(
                [
                    (0.21 + k * 0.12, 0),
                    (0.02 + k * 0.13, 0.55),
                    (0.75 + k * 0.11, 0.4),
                    (0.54 + k * 0.12, 0.86),
                ],
                NAVY,
                0.079,
            )
    elif paint in ("shenzhen", "kunming"):
        for j in range(3):
            curve(
                [
                    (1, 0.09 + 0.08 * j),
                    (0.66, 0.28 + 0.12 * j),
                    (0.01, 0.26),
                    (0.13, 0.92),
                    (0.61, 0.73),
                    (0.35, 0.43),
                ],
                "#ffd993",
                0.055,
            )
        oval(0.344, 0.50, 0.061, "#ffd993")
    elif paint == "united":
        d.text((x, y), "CUA", BODY, font=font(max(8, int(w * 0.46)), "arialbi.ttf"), anchor="mm")
    elif paint == "fuzhou":
        oval(0.5, 0.5, 0.47, BODY)
        d.text((x, y), "福", RED, font=font(max(8, int(h * 0.61)), "msyhbd.ttc"), anchor="mm")
    elif paint == "ruili":
        for i in range(4):
            poly([(0.07, 0.15 + i * 0.15), (0.92, 0.60), (0.47, 0.43 + i * 0.13)], RED)
    elif paint == "hebei":
        oval(0.5, 0.5, 0.405, "#12409e")
        oval(0.42, 0.416, 0.285, RED)
        for j in range(3):
            curve(
                [(0.29, 0.54 + 0.06 * j), (0.59, 0.66 + 0.1 * j), (0.87, 0.35 + 0.075 * j)],
                BODY,
                0.062,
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
    a = FLEET[reg]
    p = a["paint"]
    bg = (
        BODY if p in ("china", "eastern", "ruili", "malaysia", "emirates", "british") else a["base"]
    )
    im = Image.new("RGB", (1024, 1024), bg)
    d = ImageDraw.Draw(im)
    if p in ("emirates", "british"):
        for i, c in enumerate(
            (["#007944", BODY, "#111a21", RED] if p == "emirates" else [RED, BODY, NAVY, BODY, RED])
        ):
            for x in range(1024):
                u = (x - 512) * side / 1024
                t = round(96 + 195 * i - 580 * u - 87 * sin(u * 8))
                d.line((x, t, x, t + 198), c)
    else:
        emblem(
            d,
            p,
            512 - 53 * side if a["series"] != "737-800" else 502,
            520,
            375 if a["series"] != "737-800" else 435,
            421,
            side,
        )
    t = texture(im)
    t.setWrapU(t.WMClamp)
    t.setWrapV(t.WMClamp)
    return t


def tip(reg):
    a = FLEET[reg]
    p = a["paint"]
    bg = BODY if p in ("china", "eastern", "ruili", "malaysia", "emirates", "xiamen") else a["base"]
    im = Image.new("RGB", (256, 512), bg)
    if p != "xiamen":
        emblem(ImageDraw.Draw(im), p, 126, 245, 152, 148, 1)
    return texture(im)


def cowling_texture(reg):
    a = FLEET[reg]
    color = a["base"] if a["paint"] in ("airasia", "british", "ruili", "fuzhou") else BODY
    return texture(Image.new("RGB", (4, 4), color))


def fuselage(s, reg):
    a = FLEET[reg]
    p = a["paint"]
    series = a["series"]
    length = a["length"]
    root = a["base"]
    wide = a["width"] > 5
    jumbo = series == "747-8"
    double = series == "A380-800"
    im = Image.new("RGB", (4096, 768), BODY)
    d = ImageDraw.Draw(im)

    def at(t, h):
        return round(2048 + s * (0.5 - t) * 4095), round(h)

    def rect(t, h, w, b, c, outline=None, r=0, pen=2):
        x, y = at(t, h)
        d.rounded_rectangle(
            (x - w / 2, y - b / 2, x + w / 2, y + b / 2), r, fill=c, outline=outline, width=pen
        )

    def title(t, y, txt, px, clr, face="arialbi.ttf", limit=0.33):
        if not txt:
            return
        size = min(px, int(px * limit * 4096 / max(1, font(px, face).getlength(txt))))
        d.text(at(t, y), txt, clr, font=font(size, face), anchor="mm")

    def line(x, y, b, c):
        d.line((x, int(y), x, int(y + b)), c)

    # UV u runs from nose to tail in aircraft coordinates, irrespective of side.
    for x in range(4096):
        t = 0.5 - s * (x - 2048) / 4095
        if p in ("hainan", "suparna", "shenzhen", "kunming", "fuzhou"):
            y = 454 - 39 * sin((t - 0.22) * 10)
            thick = max(0, min(1, (t - 0.245) / 0.16))
            if t > 0.245:
                line(x, y, 35 * thick, root)
                line(x, y + 35 * thick, 11 * thick, a["accent"])
                line(x, y + 46 * thick, 13 * thick, root)
            if t > 0.56:
                q = (t - 0.56) / 0.44
                y1 = y - 290 * q * q
                line(x, y1, 770, root)
                line(x, y1, 14, a["accent"])
                line(x, y + 35, 13, a["accent"])
                if q < 0.77:
                    line(x, y + 61, 80 * q + 40, BODY)
        elif p == "china":
            line(x, 430, 9, NAVY)
            line(x, 450, 24, "#164272")
            line(x, 475, 308, (215, 220, 223))
        elif p == "southern":
            # Main deck of the A380 is below the widest cross section.
            y = (406 if double else 366) + 16 * cos(4 * t)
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
            line(x, 227 + (t - 0.49) * 209, 37, root)
            line(x, 258 + (t - 0.49) * 257, 97, NAVY)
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
    if series in ("777-300ER", "747-8", "A380-800"):
        doors = [0.099, 0.25, 0.456, 0.651, 0.827]
    if series == "A321":
        doors = [0.107, 0.317, 0.634, 0.83]
    if series == "A321neo":
        doors = [0.104, 0.436, 0.462, 0.652, 0.835]
    if series in ("A319", "737-700"):
        doors = [0.132, 0.495, 0.797]
    deck(
        doors[0], doors[-1], 409 if double else 340 if not jumbo else 362, 27 if wide else 44, doors
    )
    if double:
        deck(0.154, 0.826, 238, 23, [0.168, 0.443, 0.761])
    if jumbo:
        deck(0.085, 0.33, 159, 22, [0.23])
    ty = 315 if double else 269 if wide else 235
    if p == "airasia":
        title(0.37, 290, "airasia.com", 225, BODY, limit=0.54)
    elif p == "emirates":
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
            rect(0.152, ty - 3, 71, 39, RED)
            rect(0.152 + 0.005 * s, ty - 9, 11, 11, GOLD)
        if p == "xiamen":
            egret(d, *at(0.156, ty), 134, 55, BLUE, s)
        first = 0.256 if p in ("china", "xiamen") else 0.221
        second = 0.444 if not wide else 0.41
        if s == 1 and not jumbo:
            first, second = second, first
        if jumbo:
            first, second = 0.23, 0.427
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
        0.713 if double else 0.753,
        315 if double else 256,
        reg,
        32 if wide else 43,
        BODY if p in ("airasia", "kunming", "shenzhen", "united", "hainan", "suparna") else INK,
        "arialbd.ttf",
        0.085,
    )
    title(0.86, 318, series.upper(), 17, INK, "ariali.ttf", 0.085)
    tex = texture(im)
    tex.setWrapU(tex.WMClamp)
    tex.setWrapV(tex.WMClamp)
    return tex
