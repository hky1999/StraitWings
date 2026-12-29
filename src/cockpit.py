"""Captain view. Separate cockpit geometry and live instruments in front of the eye."""

from math import cos, pi, radians, sin

from PIL import Image, ImageDraw

from .design import read
from .flight import FT, KT
from .mesh import WHITE, Mesh, font, texture
from .performance import performance

LAYOUTS = read("cockpits")

CHARCOAL = (31, 38, 46)
PANEL = (65, 72, 79)
EDGE = (107, 118, 124)
INK = (8, 12, 16)
GREEN = (104, 251, 163)
GOLD = (255, 194, 71)
PINK = (237, 112, 239)
CYAN = (90, 226, 255)


def readouts(f, layout=None):
    layout = layout or LAYOUTS[f.spec.series]
    style = layout["layout"]
    airbus = f.spec.series.startswith("A")
    im = Image.new("RGB", (1428, 420), INK)
    d = ImageDraw.Draw(im)

    def txt(x, y, label, n=20, c=WHITE):
        d.text((x, y), str(label), c, font=font(n, "consolab.ttf"), anchor="mm")

    # Attitude indicator
    p = -radians(f.bank)

    def rotate(x, y):
        y += 5 * f.pitch
        return 223 + x * cos(p) - y * sin(p), 209 + x * sin(p) + y * cos(p)

    d.rectangle((0, 0, 452, 420), (29, 118, 176))
    d.polygon(
        [rotate(i, j) for i, j in ((-450, 0), (450, 0), (450, 460), (-450, 460))], (133, 80, 41)
    )
    d.line([rotate(-300, 0), rotate(300, 0)], WHITE, 3)
    for h in range(-50, 55, 5):
        if h == 0:
            continue
        w = 45 if h % 10 == 0 else 20
        d.line([rotate(-w, h * 5), rotate(w, h * 5)], WHITE, 2)
        if w == 45:
            txt(*rotate(w + 16, h * 5), abs(h), 15)
    for x in (0, 364):
        d.rectangle((x, 0, x + 87, 420), (39, 48, 56))
    for k in range(-5, 6):
        y = 210 + k * 36
        txt(39, y, int(f.v * KT) - k * 10, 17)
        txt(413, y, round(f.z * FT / 100) * 100 - k * 100, 17)
    for x, label in [(44, f"{f.v * KT:03.0f}"), (407, f"{f.z * FT:04.0f}")]:
        d.rectangle((x - 42, 184, x + 42, 236), INK, WHITE, 2)
        txt(x, 210, label, 27)
    d.rectangle((0, 0, 452, 38), INK)
    d.rectangle((0, 371, 452, 420), INK)
    txt(
        220,
        21,
        "SPEED   |   HDG   |   ALT" if airbus else "SPD     |     HDG     |     ALT",
        20,
        GREEN,
    )
    txt(223, 395, f"{f.heading:03.0f} MAG", 24)
    for s in (-1, 1):
        d.line([(223 + 90 * s, 210), (223 + 43 * s, 210), (223 + 43 * s, 223)], INK, 10)
        d.line([(223 + 90 * s, 210), (223 + 43 * s, 210), (223 + 43 * s, 223)], GOLD, 4)
    d.rectangle((219, 205, 228, 214), GOLD)
    d.rectangle((452, 0, 1428, 420), INK)
    # Course / map and engine displays
    for x in (462, 946):
        d.rectangle((x, 0, x + 17, 420), PANEL)
    for r in (72, 144, 216, 275):
        d.arc((711 - r, 334 - r, 711 + r, 334 + r), 224, 316, (133, 160, 166), 2)
    for a in range(-45, 46, 5):
        k = radians(a)
        d.line(
            [(711 + cos(k - pi / 2) * r, 334 + sin(k - pi / 2) * r) for r in (265, 275)], WHITE, 3
        )
        if a % 15 == 0:
            txt(711 + 303 * sin(k), 334 - 303 * cos(k), f"{(f.heading + a) % 360:03.0f}", 18)
    txt(545, 21, f"GS {f.v * KT:.0f}", 19, GREEN)
    txt(873, 21, "RW 05", 19, CYAN)
    drift = max(-101, min(101, -f.x * 0.3))
    d.line((711 + drift, 64, 711 + drift, 380), PINK, 3)
    d.polygon([(711, 317), (695, 345), (711, 340), (727, 345)], WHITE)
    txt(711, 396, f"VS {f.w * 197:+.0f} FPM", 21, GREEN)
    n = f.spec.engines
    if n == 4 or airbus or style in ("COMAC", "AIRSHOW"):
        label = "ECAM" if airbus else "EICAS"
        txt(1190, 23, f"{label}   {f.spec.series}", 22, CYAN)
        for i in range(n):
            x = 963 + (i + 0.5) * 461 / n
            txt(x, 66, f"ENG {i + 1}", 18, WHITE)
            for y, pct, name in ((140, 21 + 78 * f.power, "N1"), (273, 31 + 57 * f.power, "N2")):
                r = 47 if n == 4 else 58
                box = x - r, y - r, x + r, y + r
                d.arc(box, 150, 390, WHITE, 3)
                d.arc(box, 150, 150 + 2.4 * pct, GREEN, 4)
                a = radians(150 + 2.4 * pct)
                d.line([x, y, x + r * cos(a), y + r * sin(a)], GREEN, 3)
                txt(x, y + 19, f"{pct:.1f}", 20, GREEN)
                txt(x, y + 43, name, 15, CYAN)
        txt(1193, 359, f"FLAPS {f.flaps:02.0f}   GEAR {f.gear * 100:03.0f}%", 21, GREEN)
        txt(1193, 393, f"V APP {f.spec.ref * KT:.0f}   VR {f.spec.rotate}", 20, CYAN)
    else:
        twin_gauges(f, d, txt)
    if style in ("MAX", "DREAM", "XWB", "COMAC", "A380"):
        # The captain's primary and navigation pages share a continuous wide panel.
        d.rectangle((456, 0, 474, 419), INK)
        d.line([465, 38, 465, 393], (49, 86, 98), 2)
        d.line([4, 417, 945, 417], CYAN, 2)
    return im


def twin_gauges(f, d, txt):
    for x in (1080, 1310):
        for y, pct in ((105, 21 + f.power * 78), (277, 31 + f.power * 57)):
            d.ellipse((x - 70, y - 70, x + 70, y + 70), fill=(26, 32, 39))
            d.arc((x - 70, y - 70, x + 70, y + 70), 135, 405, WHITE, 3)
            d.arc((x - 68, y - 68, x + 68, y + 68), 135, 135 + 2.7 * pct, GREEN, 6)
            a = radians(135 + 2.7 * pct)
            d.line((x, y, x + 64 * cos(a), y + 64 * sin(a)), WHITE, 4)
            txt(x, y + 25, f"{pct:.1f}", 24)
    txt(1194, 88, "N1", 22, CYAN)
    txt(1194, 257, "N2", 22, CYAN)
    txt(1195, 390, f"FLAPS {f.flaps:.0f}    TRIM {f.trim:+.1f}", 23, GREEN)


class Cockpit:
    def __init__(self, world, mesh="737-800"):
        self.spec = performance(mesh)
        self.layout = layout = LAYOUTS[self.spec.series]
        self.style = style = layout["layout"]
        self.side = self.spec.series.startswith("A") or style == "COMAC"
        self.root = world.attachNewNode("flight deck " + mesh)
        self.root.setTag("airframe", mesh)
        self.wide = style in ("MAX", "DREAM", "XWB", "COMAC", "A380")
        panel = (
            (56, 76, 94)
            if self.side
            else (88, 71, 60)
            if style in ("JUMBO", "TRIPLE")
            else (55, 62, 70)
        )
        self.colour = panel
        self.systems()
        m = Mesh()
        # Local coordinate system relative to the pilot's eye.
        m.box((0.24, 1.1, -0.86), (3.34, 0.36, 1.4), panel)
        m.box((0, 0.51, -0.99), (3.1, 0.96, 0.21), CHARCOAL)
        m.box((0.1, 0.81, -0.72), (2.86, 0.12, 0.245), CHARCOAL)
        for x in (0.82,) if self.wide else (-0.625, 0.791):
            m.box((x, 0.81, -0.448), (0.145, 0.095, 0.31), CHARCOAL)
            for j in range(6):
                for i in (-1, 1):
                    m.box((x + i * 0.03, 0.756, -0.31 - j * 0.046), (0.042, 0.016, 0.031), INK)
                    m.box(
                        (x + i * 0.03, 0.746, -0.307 - j * 0.046),
                        (0.023, 0.002, 0.004),
                        GREEN if j in [1, 3, 5] else GOLD,
                    )
        for x in () if self.wide else (-0.94, -0.8):
            for j in range(5):
                m.box((x, 0.79, -0.32 - j * 0.055), (0.118, 0.045, 0.041), CHARCOAL)
                m.box((x, 0.765, -0.32 - j * 0.055), (0.091, 0.014, 0.022), EDGE)
                m.box((x, 0.755, -0.32 - j * 0.055), (0.065, 0.004, 0.005), WHITE)
        m.box((0.24, 0.94, -0.16), (3.48, 0.42, 0.07), CHARCOAL)
        m.box((0.24, 0.875, -0.213), (3.38, 0.095, 0.124), EDGE)
        m.box((0.14, 0.66, 0.56), (3.42, 1.02, 0.20), panel)
        if style == "DREAM":
            m.box((-0.12, 0.80, 0.444), (0.56, 0.29, 0.06), CHARCOAL)
            m.tube((-0.25, 0.71, 0.43), (-0.25, 0.98, 0.26), 0.013, EDGE)
        if style in ("JUMBO", "TRIPLE"):
            m.tube((-0.37, 1.14, -0.169), (-0.88, 1.1, 0.39), 0.022, panel)
        if self.side:
            # Recessed annunciators on the side-stick flight decks.
            for x in (-0.632, 0.657):
                m.box((x, 0.749, -0.168), (0.117, 0.054, 0.093), panel)
                for j in (-1, 1):
                    m.box((x, 0.716, -0.169 + 0.018 * j), (0.077, 0.012, 0.024), INK)
                    m.box(
                        (x, 0.707, -0.17 + 0.018 * j),
                        (0.037, 0.003, 0.005),
                        GOLD if j == 1 else GREEN,
                    )
        for x, s in [(-layout["brow"] * 1.1, -1), (layout["brow"], 1), (1.445, 1)]:
            m.tube((x, 1.07, -0.18), (x * 0.82, 0.8, 0.53), 0.042, CHARCOAL)
            m.tube((x + 0.017 * s, 1.07, -0.16), (x * 0.82 + 0.017 * s, 0.8, 0.53), 0.043, EDGE)
            m.tube((x, 1.08, -0.14), (x * 0.44, 1.07, -0.095), 0.008, INK)
        for i in range(23):
            x = (i - 9) * 0.086
            m.tube((x, 0.857, -0.224), (x, 0.797, -0.224), 0.024, CHARCOAL)
            m.tube((x, 0.798, -0.224), (x, 0.789, -0.224), 0.018, EDGE)
            m.box((x, 0.784, -0.213), (0.003, 0.003, 0.009), WHITE)
        m.box((0.171, 0.825, -0.45), (1.18, 0.05, 0.374), CHARCOAL)
        for x in (-0.755, 0.928) if self.wide else (-0.497, 0.905):
            for i in range(6):
                m.tube((x, 0.87, -0.32 - i * 0.052), (x, 0.79, -0.32 - i * 0.052), 0.018, EDGE)
        m.finish(self.root, "glareshield and brow").setZ(-0.054)
        strip = Image.new("RGB", (1840, 120), panel)
        d = ImageDraw.Draw(strip)
        modes = self.side and style != "COMAC"
        for i, (name, number) in enumerate(
            (
                ("BARO" if modes else "COURSE", "1013" if modes else "050"),
                ("A/THR" if modes else "A/T", "ARM"),
                ("SPD / MACH" if modes else "IAS / MACH", str(round(self.spec.ref * KT))),
                ("HEADING", "050"),
                ("ALTITUDE", "0500"),
                ("VERT SPEED", "----"),
                ("AP 1   AP 2" if modes else "AP ENGAGE", "OFF"),
            )
        ):
            x = 134 + i * 262
            d.text((x, 22), name, WHITE, font=font(28, "consolab.ttf"), anchor="mm")
            d.rounded_rectangle((x - 90, 46, x + 90, 111), 6, INK, EDGE, 2)
            d.text((x, 80), number, (255, 213, 144), font=font(55, "consolab.ttf"), anchor="mm")
        stripmesh = Mesh()
        stripmesh.face(
            [
                (-0.558, 0.711, -0.237),
                (0.584, 0.711, -0.237),
                (0.584, 0.711, -0.162),
                (-0.558, 0.711, -0.162),
            ],
            WHITE,
        )
        stripmesh.finish(self.root, "mode panel", texture(strip), 6)
        cm = Mesh()
        cm.face(
            [
                (-0.402, 0.798, -0.62),
                (0.745, 0.798, -0.62),
                (0.745, 0.798, -0.284),
                (-0.402, 0.798, -0.284),
            ],
            WHITE,
        )
        self.display = cm.finish(self.root, "PFD ND EICAS", kind=6)
        sx = layout["panel"]
        self.display.setScale(sx, 1, 0.85 if self.wide else 0.78)
        self.display.setZ(-0.077 if self.wide else -0.097)
        fascia = Mesh()
        fascia.box((0.17 * sx, 0.819, -0.45), (1.19 * sx, 0.027, 0.345), panel)
        for x in (-0.409, 0.362, 0.75) if self.wide else (-0.409, -0.035, 0.36, 0.75):
            fascia.box((x * sx, 0.785, -0.446), (0.009, 0.014, 0.307), INK)
        if style in ("ECAM", "EFIS", "JUMBO", "TRIPLE"):
            # Standby instrument and the lower system page on stacked centre panels.
            fascia.box((0.67, 0.808, -0.522), (0.098, 0.051, 0.151), panel)
            for j in range(3):
                z = -0.47 - 0.049 * j
                fascia.tube((0.67, 0.785, z), (0.67, 0.765, z), 0.021, INK, 24)
                fascia.box((0.67, 0.764, z), (0.029, 0.002, 0.002), GOLD)
        for i in range(7):
            fascia.box((-0.33 + i * 0.048, 0.773, -0.602), (0.032, 0.02, 0.016), EDGE)
        fascia.finish(self.root, style + " instrument surround")
        plaque = Image.new("RGB", (630, 58), INK)
        ImageDraw.Draw(plaque).text(
            (315, 28),
            f"{self.spec.series}    /    {style}     VR {self.spec.rotate}",
            WHITE,
            font=font(35, "consolab.ttf"),
            anchor="mm",
        )
        badge = Mesh()
        badge.face(
            [
                (-0.343, 0.75, -0.284),
                (0.006, 0.75, -0.284),
                (0.006, 0.75, -0.253),
                (-0.343, 0.75, -0.253),
            ],
            WHITE,
        )
        badge.finish(self.root, "type placard", texture(plaque), 6)
        self.last = -1
        if self.side:
            self.sidestick()
        else:
            self.yoke()
        self.quadrant()

    def systems(self):
        """Auxiliary screen, brake/gear lights and family-specific panel equipment."""
        panel = self.colour
        console = Mesh()
        x = -0.571 if self.wide else 0.673
        if self.wide:
            console.box((x, 0.793, -0.43), (0.258, 0.051, 0.302), panel)
            width, height = 0.218, 0.264
        else:
            x = 0.108
            console.box((x, 0.756, -0.721), (0.245, 0.067, 0.253), panel)
            width, height = 0.201, 0.215
        y = 0.757 if self.wide else 0.712
        z = -0.434 if self.wide else -0.72
        m = Mesh()
        m.face(
            [
                (x + a * width, y, z + b * height)
                for a, b in [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
            ],
            WHITE,
        )
        self.system = m.finish(self.root, "status display", kind=6)
        for side in (-1, 1):
            for j in range(5):
                console.box(
                    (x + side * (width / 2 + 0.011), y, z + height * (0.36 - 0.18 * j)),
                    (0.011, 0.014, 0.015),
                    INK,
                )
        if self.side:
            for i in range(4):
                tx = 0.195 + i * 0.069
                console.tube((tx, 0.731, -0.257), (tx, 0.705, -0.257), 0.014, panel, 20)
                console.box((tx, 0.701, -0.253), (0.003, 0.004, 0.011), WHITE)
        console.finish(self.root, "display housing")

    def system_page(self, f):
        im = Image.new("RGB", (372, 425), (8, 16, 23))
        draw = ImageDraw.Draw(im)

        def row(y, t, c=WHITE, size=25):
            draw.text((186, y), t, font=font(size, "consolab.ttf"), fill=c, anchor="mm")

        row(25, self.spec.series + "   " + ("WHEEL" if self.side else "STATUS"), CYAN)
        draw.line((15, 50, 357, 50), EDGE, 2)
        row(79, f"FLAPS  {f.flaps:.1f}    TRIM {f.trim:+.1f}", GREEN, 23)
        if self.style in ("XWB", "A380", "JUMBO", "TRIPLE", "COMAC"):
            for i in range(self.spec.engines):
                x = 186 + (i - (self.spec.engines - 1) * 0.5) * 75
                draw.rounded_rectangle((x - 31, 107, x + 31, 155), 7, outline=GREEN, width=2)
                draw.text(
                    (x, 131), str(i + 1), font=font(26, "consolab.ttf"), fill=WHITE, anchor="mm"
                )
            row(184, "HYD    /    ENG", CYAN, 21)
        else:
            row(125, f"GS   {f.v * KT:.0f} KT", GREEN)
            row(167, f"V/S  {f.w * 197:+.0f} FPM", WHITE)
        c = GREEN if f.gear > 0.999 else GOLD if f.gear > 0.001 else EDGE
        for x, y in [(186, 232), (106, 298), (266, 298)]:
            draw.polygon([(x - 27, y - 18), (x + 27, y - 18), (x, y + 22)], outline=c, width=4)
        row(
            354, "GEAR  " + ("DOWN" if f.gear > 0.999 else "UP" if f.gear < 0.001 else "TRANSIT"), c
        )
        row(396, f"SPEED BRAKE   {f.spoilers:.0%}", CYAN, 21)
        return im

    def sidestick(self):
        x, y = -0.429, self.layout["control_y"]
        base = Mesh()
        base.box((x, y, -0.78), (0.2, 0.45, 0.35), self.colour)
        base.tube((x, y, -0.623), (x, y, -0.577), 0.075, INK, 36)
        for i in range(4):
            base.tube(
                (x, y, -0.581 + i * 0.008),
                (x, y, -0.574 + i * 0.008),
                0.066 - i * 0.009,
                CHARCOAL,
                30,
            )
        base.finish(self.root, "outboard console")
        self.column = self.root.attachNewNode("sidestick pitch")
        self.column.setPos(x, y, -0.565)
        self.wheel = self.column.attachNewNode("sidestick roll")
        m = Mesh()
        m.tube((0, 0, 0), (0.008, 0.008, 0.115), 0.023, INK, 20)
        m.tube((0.008, 0.008, 0.11), (0.016, 0.023, 0.157), 0.03, CHARCOAL, 22)
        m.box((0.019, 0.026, 0.157), (0.068, 0.052, 0.045), INK)
        m.tube((0.033, 0.001, 0.157), (0.033, -0.005, 0.157), 0.011, (213, 40, 32), 18)
        m.box((0.004, -0.004, 0.165), (0.014, 0.01, 0.018), EDGE)
        m.finish(self.wheel, "sidestick grip")

    def yoke(self):
        self.wheel = self.root.attachNewNode("yoke")
        m = Mesh()
        for s in (-1, 1):
            m.tube((0, 0, 0), (0.113 * s, 0, -0.014), 0.014, INK)
            m.tube((0.113 * s, 0, -0.014), (0.142 * s, 0, 0.061), 0.018, INK)
            m.box((0.141 * s, 0, 0.063), (0.039, 0.04, 0.033), CHARCOAL)
            m.box((0.14 * s, -0.02, 0.067), (0.019, 0.005, 0.008), (191, 67, 45))
        m.box((0, 0, 0), (0.085, 0.055, 0.075), INK)
        m.box((0, -0.029, 0), (0.063, 0.009, 0.053), EDGE)
        for s in (-1, 1):
            m.tube((s * 0.129, -0.003, 0.024), (s * 0.141, -0.013, 0.07), 0.018, CHARCOAL)
            m.box((s * 0.141, -0.017, 0.082), (0.032, 0.029, 0.014), INK)
        m.tube((0, 0, 0), (0, 0.077, 0), 0.037, CHARCOAL)
        m.box((0, -0.036, 0), (0.058, 0.008, 0.051), CHARCOAL)
        for k in range(5):
            m.box((0, -0.041, 0.014 - k * 0.007), (0.045, 0.002, 0.002), WHITE if k else GOLD)
        m.finish(self.wheel, "control wheel")
        self.column = self.root.attachNewNode("column")
        self.column.setPos(self.layout["captain"], self.layout["control_y"], -0.88)
        m = Mesh()
        m.tube((0, 0, 0), (0, 0, 0.391), 0.033, CHARCOAL, 24)
        m.tube((0, 0, 0.265), (0, 0, 0.35), 0.035, EDGE, 24)
        m.tube((0, 0, 0.345), (0, 0, 0.399), 0.042, INK, 24)
        m.finish(self.column, "control column")
        self.wheel.reparentTo(self.column)
        self.wheel.setPos(0, -0.057, 0.393)

    def quadrant(self):
        n = self.spec.engines
        slots = [0.263, *[0.412 + (i - (n - 1) * 0.5) * 0.063 for i in range(n)], 0.56]
        m = Mesh()
        m.box((0.412, 0.563, -0.744), (0.371, 0.49, 0.334), PANEL)
        m.box((0.412, 0.55, -0.591), (0.36, 0.398, 0.052), CHARCOAL)
        for x in slots:
            m.box((x, 0.55, -0.562), (0.019, 0.332, 0.01), INK)
            for i in range(9):
                m.box(
                    (x + 0.018, 0.41 + 0.035 * i, -0.559),
                    (0.014 if i % 2 == 0 else 0.008, 0.004, 0.003),
                    WHITE,
                )
        for s in (-1, 1):
            x = 0.412 + s * 0.174
            m.tube((x - 0.011, 0.563, -0.589), (x + 0.011, 0.563, -0.589), 0.122, INK, 40)
            for j in range(26):
                a = j * pi / 13
                m.box(
                    (x, 0.563 + 0.12 * cos(a), -0.589 + 0.12 * sin(a)),
                    (0.025, 0.012, 0.012),
                    WHITE if j in (4, 12) else CHARCOAL,
                )
        m.finish(self.root, "throttle pedestal")
        self.handles = []
        for j, x in enumerate(slots):
            pivot = self.root.attachNewNode(
                "speed brake" if j == 0 else "flaps" if j == n + 1 else f"thrust {j}"
            )
            self.handles.append(pivot)
            pivot.setPos(x, 0.571, -0.628)
            m = Mesh()
            big = 1 <= j <= n
            h = 0.224 if big else 0.178
            col = (
                (61, 72, 86)
                if big and self.side
                else (232, 226, 205)
                if big or j == n + 1
                else EDGE
            )
            m.box((0, 0, h * 0.5), (0.019, 0.024, h), (166, 174, 180))
            m.box((0, -0.012, h * 0.56), (0.012, 0.005, h * 0.63), CHARCOAL)
            if big:
                m.box((0, 0.034, h - 0.032), (0.041, 0.07, 0.016), INK)
                m.tube((-0.027, 0.064, h - 0.032), (0.027, 0.064, h - 0.032), 0.014, INK)
                m.tube((-0.031, 0, h), (0.031, 0, h), 0.028, col, 22)
                m.tube((-0.033, 0, h), (-0.031, 0, h), 0.018, CHARCOAL)
                im = Image.new("RGB", (96, 74), col)
                ImageDraw.Draw(im).text(
                    (48, 36),
                    str(j),
                    WHITE if self.side else INK,
                    font=font(62, "arialbd.ttf"),
                    anchor="mm",
                )
                tag = Mesh()
                tag.face(
                    [
                        (-0.021, -0.029, h - 0.014),
                        (0.021, -0.029, h - 0.014),
                        (0.021, -0.029, h + 0.016),
                        (-0.021, -0.029, h + 0.016),
                    ],
                    WHITE,
                )
                tag.finish(pivot, "lever number", texture(im))
            else:
                m.box((0, 0, h), (0.053, 0.034, 0.038), col)
                m.box((0, -0.018, h), (0.029, 0.005, 0.006), INK)
            m.finish(pivot, "grip and shaft")

    def update(self, f, t):
        self.root.setPos(*self.position(f))
        self.root.setHpr(-f.yaw, f.pitch, f.bank)
        self.column.setP((16 if self.side else 8) * f.elevator)
        for node, angle in zip(
            self.handles,
            (
                -17 + 43 * f.spoilers,
                *([18 - 44 * f.lever] * self.spec.engines),
                -18 + 43 * f.flaps / 40,
            ),
            strict=True,
        ):
            node.setP(angle)
        self.wheel.setR(f.aileron * (19 if self.side else 72))
        if t - self.last > 1 / 16:
            self.system.setTexture(texture(self.system_page(f), False))
            self.display.setTexture(texture(readouts(f), False))
            self.last = t

    @staticmethod
    def position(f):
        h = radians(f.yaw)
        return f.x + 16 * sin(h), f.y + 16 * cos(h), f.z + 3.71 + 16 * sin(radians(f.pitch))
