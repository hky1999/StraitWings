"""Display aircraft in body metres (+Y forward, +Z up). Clean airshow configurations."""

from math import copysign, cos, pi, sin, sqrt, tau

from . import jet_detail
from .joints import Hinge
from .mesh import WHITE, Mesh
from .wheels import pair

TITANIUM = (100, 110, 118)
SEAM = (68, 78, 87)
RUBBER = (27, 31, 35)
SHAFT = (181, 189, 194)
DARK = (23, 29, 36)


def power(x, n):
    return copysign(abs(x) ** n, x)


def skin(mesh, root, part, side=1):
    node = mesh.finish(root, part)
    node.setTag("airshow", part)
    node.setTag("side", str(side))
    return node


def pipe(m, line, r, c):
    for a, b in zip(line, line[1:], strict=False):
        m.tube(a, b, r, c, 6, caps=False)


def cap(m, ring, c):
    center = tuple(sum(a) / len(a) for a in zip(*ring[:-1], strict=True))
    for p, q in zip(ring, ring[1:], strict=False):
        m.face([center, p, q], c)


def yzring(x, y, z, w, h, p=0.97):
    return [
        (x + w * power(cos(i * tau / 32), p), y, z + h * power(sin(i * tau / 32), p))
        for i in range(33)
    ]


class DisplayRig:
    def __init__(self, root, a):
        self.root, self.spec = root, a
        self.series, self.family = a["mesh"], a["family"]
        self.L, self.S, self.Z, self.R = a["length"], a["span"] * 0.5, a["z"], a["width"] * 0.5
        self.large = self.family in ("transport", "badger")
        self.cargo = self.family == "transport"
        self.stealth = self.family in ("felon", "mighty", "gyrfalcon")
        self.shaped = self.family in jet_detail.FOREBODIES
        self.flanker = self.family == "flanker"
        self.plan_map = self.series in ("Su-30SM", "Su-35S", "Su-57")
        self.navy = self.series in ("J-35", "J-15T", "F/A-18D")
        self.duck = self.series in ("Su-30SM", "J-15T", "J-10C", "J-20")
        self.fans, self.axles, self.gear, self.controls = [], [], [], []
        self.m = Mesh()
        self.hull()
        if self.shaped:
            jet_detail.optical_window(self)
        if self.large:
            self.deck()
        else:
            self.bubble()
        for s in (-1, 1):
            self.wing(s)
            self.tail(s)
            if self.duck:
                self.foreplane(s)
            if not self.large:
                self.chine(s)
        for arm in a["stations"]:
            for side in (1, -1) if arm else (1,):
                self.engine(side * arm)
        if self.series == "H-6K":
            for s in (-1, 1):
                x = s * a["track"] * 0.5
                rows = [
                    yzring(x, self.y(t), self.Z, r, 0.77 * r)
                    for t, r in (
                        (0.388, 0.08),
                        (0.45, 0.95),
                        (0.52, 0.99),
                        (0.653, 0.6),
                        (0.725, 0.05),
                    )
                ]
                skin(self.loft(rows), self.root, "gear blister", s)
        if self.cargo:
            for s in (-1, 1):
                rows = [
                    yzring(2.59 * s, self.y(t), 2.33, r * 0.97, r * 0.79)
                    for t, r in (
                        (0.279, 0.05),
                        (0.338, 0.96),
                        (0.445, 1.59),
                        (0.603, 1.61),
                        (0.713, 0.76),
                        (0.779, 0.05),
                    )
                ]
                skin(self.loft(rows), self.root, "gear blister", s)
        self.undercarriage()
        self.m.finish(root, "stainless details")

    def y(self, t):
        return (0.5 - t) * self.L

    def plan_uv(self, rows, upper):
        # A metre has the same texel size on both axes. Keep the leading edge,
        # control surfaces and fillet continuous in the undeployed position.
        return [
            [(abs(x) / self.S, (0.75 if upper else 0.25) + y / (2 * self.L)) for x, y, z in row]
            for row in rows
        ]

    def loft(self, rows, shoulder=False):
        m = Mesh()
        uv = None
        if self.plan_map and shoulder:
            uv = self.plan_uv(rows, True)
        m.grid(rows, WHITE, uv, loop=True)
        cap(m, rows[0], SEAM)
        cap(m, rows[-1], SEAM)
        return m

    def hull(self):
        # Width, dorsal height, keel depth and centreline offset as radii.
        if self.cargo:
            stations = [
                (0, 0.018, 0.018, 0.02, -0.27),
                (0.016, 0.51, 0.27, 0.35, -0.23),
                (0.04, 0.735, 0.53, 0.62, -0.13),
                (0.064, 0.87, 0.79, 0.79, -0.07),
                (0.092, 0.952, 0.965, 0.917, -0.02),
                (0.144, 1, 1.037, 1, 0),
                (0.3, 1, 1.037, 1, 0),
                (0.59, 1, 1.037, 1, 0),
                (0.681, 0.964, 1, 0.895, 0.025),
                (0.741, 0.86, 0.862, 0.71, 0.118),
                (0.821, 0.622, 0.653, 0.48, 0.311),
                (0.918, 0.353, 0.37, 0.32, 0.458),
                (0.971, 0.233, 0.26, 0.19, 0.52),
                (1, 0.037, 0.045, 0.04, 0.56),
            ]
        elif self.large:
            stations = [
                (0, 0.016, 0.01, 0.01, -0.21),
                (0.014, 0.51, 0.346, 0.38, -0.21),
                (0.043, 0.77, 0.585, 0.648, -0.14),
                (0.07, 0.83, 0.65, 0.81, -0.05),
                (0.104, 0.92, 0.953, 0.92, 0),
                (0.15, 1, 1, 1, 0),
                (0.345, 1, 1, 1, 0),
                (0.614, 1, 1, 1, 0),
                (0.741, 0.878, 0.89, 0.805, 0.07),
                (0.866, 0.624, 0.72, 0.575, 0.162),
                (0.963, 0.33, 0.427, 0.355, 0.31),
                (1, 0.05, 0.03, 0.03, 0.32),
            ]
        elif self.shaped:
            stations = jet_detail.FOREBODIES[self.family]
        else:
            broad = self.stealth
            tail = 0.912 if self.flanker or self.family == "felon" else 0.89
            stations = [
                (0, 0.008, 0.008, 0.009, -0.188),
                (0.019, 0.168, 0.151, 0.152, -0.17),
                (0.058, 0.37, 0.355, 0.352, -0.14),
                (0.116, 0.526, 0.551, 0.507, -0.073),
                (0.157, 0.604, 0.602, 0.572, -0.016),
                (0.191, 0.622, 0.64, 0.622, 0.011),
                (0.239, 0.687, 0.695, 0.694, 0.021),
                (0.314, 0.818, 0.78, 0.778, 0.02),
                (0.39, 1.12 if broad else 0.942, 0.897, 0.858, 0),
                (0.514, 1.36 if broad else 1.03, 0.788, 0.825, 0),
                (0.653, 1.34 if broad else 0.966, 0.686, 0.662, 0.014),
                (0.759, 1.12 if broad else 0.913, 0.564, 0.561, 0.018),
                (0.83, 0.81, 0.443, 0.43, 0.031),
                (tail, 0.465 if not self.flanker else 0.354, 0.292, 0.314, 0.037),
            ]
            if self.flanker or self.family == "felon":
                stations.extend(
                    [
                        (0.952, 0.235, 0.23, 0.217, 0.048),
                        (0.992, 0.156, 0.15, 0.137, 0.054),
                        (1, 0.074, 0.072, 0.065, 0.054),
                    ]
                )
            else:
                stations.extend(
                    [(0.932, 0.108, 0.108, 0.104, 0.047), (0.933, 0.041, 0.042, 0.041, 0.045)]
                )
            if self.family in ("dragon", "falcon"):
                stations = stations[:-2] + [(0.92, 0.139, 0.127, 0.127, 0)]
            # Distinct forebody sections: nose droop, width, radome depth,
            # shoulder fullness and dorsal spine. Fade before the nozzles.
            drop, wide, deep, spine = {
                "flanker": (0.058, 1.085, 1.12, 0.053),
                "hornet": (0.119, 0.997, 1.04, 0.105),
                "eagle": (0.10, 1.20, 1.08, 0.185),
                "falcon": (0.085, 0.964, 1.10, 0.088),
                "dragon": (0.059, 1.065, 1.12, 0.177),
                "leopard": (0.079, 1.149, 1.15, 0.242),
                "felon": (0.01, 1.22, 0.85, -0.094),
            }[self.family]
            for i, (t, w, r, k, o) in enumerate(stations):
                taper = max(0, 1 - t / 0.37)
                roof = max(0, 1 - abs(t - 0.425) / 0.365)
                stations[i] = (
                    t,
                    w * (1 + (wide - 1) * taper),
                    r * (1 + (deep - 1) * taper) + spine * roof,
                    k * (1 + (deep - 1) * taper),
                    o - drop * taper,
                )
        self.sections = stations
        self.power = (
            0.82
            if self.cargo
            else 1.245
            if self.family == "gyrfalcon"
            else 1.32
            if self.stealth
            else 0.88
            if self.family == "eagle"
            else 1.0
        )
        for s in (-1, 1):
            rows, uv = [], []
            for (a, *_), (b, *_) in zip(stations, stations[1:], strict=False):
                n = max(1, round((b - a) * self.L / 0.38))
                for i in range(n):
                    t = a + (b - a) * i / n
                    rows.append([self.body(t, j * pi / 30, s) for j in range(31)])
                    uv.append([(0.5 + s * (0.5 - t), 1 - j / 30) for j in range(31)])
            t = stations[-1][0]
            rows.append([self.body(t, j * pi / 30, s) for j in range(31)])
            uv.append([(0.5 + s * (0.5 - t), 1 - j / 30) for j in range(31)])
            m = Mesh()
            m.grid(rows, WHITE, uv)
            skin(m, self.root, "airshow hull", s)
            for t in [0.043, 0.172, 0.766] if self.large else [0.137, 0.176, 0.389, 0.821]:
                pipe(
                    self.m,
                    [self.body(t, i * pi / 24, s, 0.002) for i in range(25)],
                    0.0045,
                    TITANIUM,
                )
        for t in (0, self.sections[-1][0]):
            cap(self.m, [self.body(t, j * tau / 32, 1) for j in range(33)], TITANIUM)
        if self.series in ("J-11B", "J-15T", "Su-30SM", "JH-7A", "F-16D"):
            self.m.tube(
                self.body(0.009, 0, 1),
                (0, self.y(0) + 0.475, self.body(0, 0, 1)[2]),
                0.026,
                SEAM,
                10,
                0.008,
            )
        if self.cargo:
            for s in (-1, 1):
                pipe(
                    self.m,
                    [self.body(t, 2.23, s, 0.016) for t in (0.686, 0.736, 0.772, 0.816, 0.86)],
                    0.02,
                    SEAM,
                )
        if not self.large:
            # Lo-profile aerials and attachment pads, set on the actual spine.
            for station in (0.432,) if self.stealth else (0.408, 0.598):
                x, y, z = self.body(station, 0, 1, -0.009)
                self.m.box((x, y, z), (0.056, 0.31, 0.037), TITANIUM)
                self.m.face(
                    [
                        (0, y + 0.091, z),
                        (0, y - 0.012, z + 0.143),
                        (0, y - 0.098, z + 0.137),
                        (0, y - 0.132, z),
                    ],
                    SHAFT,
                )
        if self.series == "F-16D":
            rows = [
                yzring(0, self.y(t), self.Z + 0.68 * self.R, w, h, 0.71)
                for t, w, h in (
                    (0.306, 0.23, 0.05),
                    (0.356, 0.391, 0.234),
                    (0.565, 0.334, 0.237),
                    (0.704, 0.283, 0.142),
                    (0.765, 0.125, 0.028),
                )
            ]
            skin(self.loft(rows), self.root, "dorsal spine")

    def body(self, t, u, side, pad=0):
        for a, b in zip(self.sections, self.sections[1:], strict=False):
            if t <= b[0] + 1e-7:
                k = (t - a[0]) / (b[0] - a[0])
                w, h, d, o = [(v + (q - v) * k) * self.R for v, q in zip(a[1:], b[1:], strict=True)]
                return (
                    side * (w + pad) * power(sin(u), self.power),
                    self.y(t),
                    self.Z + o + (pad + (h if cos(u) > 0 else d)) * power(cos(u), self.power),
                )
        raise ValueError(t)

    def bubble(self):
        jet_detail.cockpit(self)
        if self.flanker or self.series in ("J-10C", "Su-57"):
            a = 0.17 if self.family == "dragon" else self.spec["canopy"][0]
            loc = self.body(a + 0.012, 0.382, 1, 0.055)
            self.m.tube(loc, (loc[0], loc[1] - 0.18, loc[2]), 0.123, SEAM, 20, 0.102)
            self.m.tube(loc, (loc[0], loc[1] + 0.082, loc[2]), 0.10, (24, 52, 58), 20, 0.04)

    def deck(self):
        glass = Mesh()
        for s in (-1, 1):
            for _j, (u, v) in enumerate(
                ((0.009, 0.414), (0.441, 0.824), (0.851, 1.189), (1.22, 1.474))
            ):

                def edge(q, top, s=s):
                    theta = (0.018 + 0.75 * q) if top else (0.023 + 0.976 * q)
                    t = (0.035 if self.cargo else 0.061) + 0.028 * q * q + (0.016 if top else 0)
                    return self.body(t, theta, s, 0.04)

                rows = [[edge(u + (v - u) * k / 5, i) for k in range(6)] for i in range(2)]
                glass.grid(rows, DARK)
                for r in rows:
                    pipe(self.m, r, 0.011, SEAM)
        glass.finish(self.root, "windscreen", kind=7)
        for side in (-1, 1):
            for station in (0.088, 0.095, 0.103):
                end = self.body(station, 1.92, side, 0.011)
                self.m.tube(
                    end, (end[0], end[1] + 0.257, end[2] - 0.034), 0.038, TITANIUM, 10, 0.012
                )

    def surface(
        self, side, name, outline, thick, dihedral=0, control=None, start=0, end=1, lo=0, hi=1
    ):
        """Airfoil strips share the root chord, hinge line and spanwise UV chart."""
        root, tip, lead, trail, outer, back, z = outline

        def p(u, v, f=0):
            x = root + (tip - root) * u
            chord = (trail - lead) * (1 - u) + (back - outer) * u
            front = lead + (outer - lead) * u
            if self.shaped and name == "airshow wing":
                # Narrow clipped tips, with a separate break at the outboard corner.
                cut = max(0.0, u * 12 - 11)
                front += 0.011 * cut
                chord -= (0.064 if self.family == "mighty" else 0.049) * cut
            if name == "all moving stabilizer" and self.family == "gyrfalcon":
                clip = max(0.0, u * 6 - 5)
                chord -= 0.043 * clip
                front -= 0.019 * u * (1 - u)
            return (
                side * x,
                self.y(front + v * chord),
                z + dihedral * u + f * thick * (1 - 0.67 * u) * (0.10 + 2.34 * sqrt(v) * (1 - v)),
            )

        parent = self.root
        if control:
            hinge = Hinge(parent, control, p(start, lo), p(end, lo))
            parent = hinge.content
            self.controls.append((hinge, control, side))
        us = [start + (end - start) * i / 12 for i in range(13)]
        vs = [lo + (hi - lo) * i / 10 for i in range(11)]
        m = Mesh()
        for f in (-1, 1):
            rows = [[p(u, v, f) for v in vs] for u in us]
            uv = (
                self.plan_uv(rows, f > 0)
                if self.plan_map or name == "airshow wing"
                else [[(u, 1 - v) for v in vs] for u in us]
            )
            m.grid(rows, WHITE, uv)
        for u in [start, end]:
            m.grid([[p(u, v, 1), p(u, v, -1)] for v in vs], TITANIUM)
        for v in (lo, hi):
            m.grid([[p(u, v, 1), p(u, v, -1)] for u in us], TITANIUM)
        skin(m, parent, name, side)
        return p

    def wing(self, s):
        r = 0.62 * self.R
        z = self.Z + (
            1.846 if self.cargo else 0.57 if self.large else 0.166 if self.flanker else 0.05
        )
        dz = (
            -1.57
            if self.cargo
            else -0.34
            if self.large
            else -0.239
            if self.flanker
            else 0.119
            if self.family == "eagle"
            else -0.05
        )
        outline = (r, self.S, *self.spec["wing"], z)
        thick = 0.62 if self.cargo else 0.433 if self.large else 0.209 if self.flanker else 0.154
        point = self.surface(s, "airshow wing", outline, thick, dz, hi=0.731)
        for lo, hi, ctrl in ((0, 0.580, "flap"), (0.586, 1, "aileron")):
            self.surface(s, "airshow wing", outline, thick, dz, ctrl, lo, hi, 0.736, 1)
        for u in (0.214, 0.568, 0.813):
            pipe(self.m, [point(u, i / 20, 1) for i in range(1, 15)], 0.005, TITANIUM)
        pipe(self.m, [point(i / 28, 0.137, 1) for i in range(29)], 0.006, TITANIUM)
        if self.large:
            for u in (0.24, 0.42, 0.564, 0.719):
                x, y, h = point(u, 0.705, -1)
                self.m.tube(
                    (x, y + 0.61, h - 0.08), (x, y - 1.6, h - 0.178), 0.149, TITANIUM, 14, 0.041
                )
        elif self.flanker or self.family in ("eagle", "hornet", "falcon", "leopard"):
            x, y, h = point(1, 0)
            self.m.tube((x, y + 0.266, h), (x, y - 0.996, h), 0.046, TITANIUM, 10, 0.064)
        if self.navy:
            u = 0.633 if self.series == "J-15T" else 0.711
            pipe(self.m, [point(u, i / 20, 1) for i in range(15)], 0.012, SEAM)
            for v in (0.148, 0.321, 0.663):
                self.m.box(point(u, v, 1), (0.108, 0.16, 0.038), TITANIUM)
        self.m.box(
            point(1, 0.09), (0.067, 0.115, 0.062), (226, 38, 32) if s < 0 else (18, 203, 123)
        )
        if self.large or self.family in ("eagle", "flanker", "leopard"):
            # Inboard speed brake panels pivot independently of the ailerons.
            def pt(u, v):
                x, y, h = point(u, v, 1)
                return x, y, h + 0.014

            arm = Hinge(self.root, "speed brake", pt(0.289, 0.53), pt(0.532, 0.53))
            self.controls.append((arm, "speed brake", s))
            panel = Mesh()
            rows = [[pt(u, v) for v in (0.53, 0.61, 0.72)] for u in (0.289, 0.401, 0.532)]
            panel.grid(rows, WHITE, self.plan_uv(rows, True) if self.plan_map else None)
            skin(panel, arm.content, "brake panel", s)

    def chine(self, s):
        if self.shaped:
            jet_detail.fairing(self, s, skin)
            return
        # Leading-edge root extensions and blended shoulders on the twin jets.
        span = {
            "flanker": 0.335,
            "falcon": 0.361,
            "hornet": 0.381,
            "felon": 0.425,
            "eagle": 0.32,
            "dragon": 0.252,
            "leopard": 0.24,
        }[self.family]
        if self.flanker or self.family in ("hornet", "falcon"):
            start = 0.201
        else:
            start = 0.157 if self.stealth else 0.286
        end = self.spec["wing"][0] + 0.241
        rows = []
        for i in range(21):
            k = i / 20
            t = start + (end - start) * k
            x0 = 0.39 * self.R
            width = 0.513 * self.R + (self.S * span - 0.513 * self.R) * (
                k**0.77 if self.family == "hornet" else k**1.15
            )
            z = self.Z + (0.12 if self.flanker else 0.035)
            rows.append(
                [
                    (
                        s * (x0 + (width - x0) * u),
                        self.y(t),
                        z + self.R * h * (0.1 + 0.90 * sin(k * pi * 0.92) ** 0.75),
                    )
                    for u, h in (
                        (0, 0.1),
                        (0.21, 0.32),
                        (0.518, 0.229),
                        (0.89, 0.083),
                        (1, 0.008),
                        (0.95, -0.054),
                        (0.38, -0.182),
                        (0, -0.13),
                        (0, 0.1),
                    )
                ]
            )
        skin(self.loft(rows, shoulder=True), self.root, "shoulder", s)

    def foreplane(self, s):
        if self.family == "dragon":
            o = (0.41, 2.24, 0.274, 0.414, 0.392, 0.447, self.Z + 0.482)
        elif self.family == "mighty":
            o = (0.79, 3.65, 0.247, 0.420, 0.363, 0.453, self.Z + 0.267)
        else:
            o = (0.84, 3.14, 0.278, 0.412, 0.382, 0.44, self.Z + 0.243)
        self.surface(s, "foreplane", o, 0.084, 0.154, "canard")

    def tail(self, s):
        a, b, c, d, e, f, g, station, cant = self.spec["tail"]
        if station or s == 1:
            xc = s * station * self.S
            base = self.Z + (0.68 * self.R if not station else 0.136)
            # Keep fin feet on the upper fixed shell, forward of the nozzle petals.
            if self.flanker:
                a, b, c, d = a - 0.012, b - 0.03, min(0.856, c - 0.029), 0.865
                base = self.Z + 0.298
            elif self.family == "eagle":
                c, d = min(c, 0.914), 0.931
                base = self.Z + 0.318
            elif self.family == "mighty":
                a, b, c, d = 0.665, 0.814, 0.904, 0.918
                base = self.Z + 0.087
            elif self.family == "gyrfalcon":
                a, b, c, d = 0.652, 0.799, 0.891, 0.904
                base = self.Z + 0.184
            elif self.family == "hornet":
                c, d = 0.873, 0.918
            if self.cargo:
                base += 0.427

            def at(t, u, q=0):
                t0 = a + (b - a) * t
                width = (d - a) * (1 - t) + (c - b) * t
                z = base + (self.spec["height"] - base) * t
                return (
                    xc
                    + s * (z - base) * cant
                    + q * (0.029 + 0.068 * (1 - t)) * (0.26 + sin(u * pi) * 0.74),
                    self.y(t0 + u * width),
                    z,
                )

            for control, lo, hi in ((False, 0, 0.704), (True, 0.708, 1)):
                parent = self.root
                if control:
                    hinge = Hinge(parent, "rudder", at(0, lo), at(1, lo))
                    parent = hinge.content
                    self.controls.append((hinge, "rudder", s))
                m = Mesh()
                for side in (-1, 1):
                    uv, rows = [], []
                    for i in range(13):
                        t = i / 12
                        us = [lo + (hi - lo) * j / 8 for j in range(9)]
                        rows.append([at(t, u, side) for u in us])
                        if self.plan_map:
                            # Project the star at constant scale, despite fin sweep and taper.
                            projected = [
                                (a + (b - a) * t + u * ((d - a) * (1 - t) + (c - b) * t) - a)
                                / (d - a)
                                for u in us
                            ]
                            # Outside face carries the registration, inside only the base paint.
                            uv.append(
                                [(0.5 + s * (0.5 - u), (t + int(side == s)) / 2) for u in projected]
                            )
                        elif station and side != s:
                            uv.append([(0.992, 0.005)] * len(us))
                        else:
                            uv.append([(0.5 + side * (0.5 - u), t) for u in us])
                    m.grid(rows, WHITE, uv)
                for t in (0, 1):
                    m.grid([[at(t, u, -1), at(t, u, 1)] for u in us], TITANIUM)
                for u in (lo, hi):
                    m.grid([[at(i / 12, u, -1), at(i / 12, u, 1)] for i in range(13)], TITANIUM)
                skin(m, parent, "airshow fin", s)
            pipe(self.m, [at(i / 16, 0) for i in range(17)], 0.025, TITANIUM)
            if self.flanker or self.series in ("J-20", "F-16D"):
                x = s * (station * self.S if station else 0.579)
                # Flanker ventral fins end before the sleeve as well.
                aft = 0.858 if self.flanker else 0.886
                z = self.Z - 0.395 * self.R
                self.m.face(
                    [
                        (x, self.y(0.761), z),
                        (x, self.y(aft), z),
                        (x + s * 0.335, self.y(0.907), z - 0.725),
                        (x + s * 0.30, self.y(0.87), z - 0.675),
                    ],
                    TITANIUM,
                )
        if not e:
            return
        r = 0.01 if self.cargo else jet_detail.nozzle_clearance(self)
        z = (
            self.spec["height"] - 0.247
            if self.cargo
            else self.Z + 0.619 * self.R
            if self.large
            else self.Z - 0.01
        )
        o = (
            r,
            self.S
            * (
                0.399
                if self.cargo
                else 0.43
                if self.large
                else 0.63
                if self.family == "gyrfalcon"
                else 0.55
                if self.family != "falcon"
                else 0.587
            ),
            e,
            0.987 if self.large else 0.935 if self.family == "gyrfalcon" else 0.944,
            f,
            g,
            z,
        )
        if self.large:
            self.surface(s, "horizontal stabilizer", o, 0.161, 0.18, hi=0.71)
            self.surface(s, "horizontal stabilizer", o, 0.161, 0.18, "elevator", lo=0.717)
        else:
            self.surface(s, "all moving stabilizer", o, 0.108, -0.15, "stabilator")

    def engine(self, x):
        if self.shaped:
            jet_detail.inlet(self, x, skin)
            return
        s = 1 if x >= 0 else -1
        y = self.y
        r = self.spec["diameter"] * 0.5
        z = self.Z
        if self.cargo:
            u = abs(x) / self.S
            t = 0.22 + 0.30 * u
            z = 3.82 - 1.4 * u
            self.m.face(
                [
                    (x, y(t + 0.036), z),
                    (x, y(t + 0.106), z),
                    (x, y(t + 0.192), z + 1.99),
                    (x, y(t + 0.066), z + 2.68),
                ],
                SHAFT,
            )
            self.m.tube(
                (x, y(t + 0.058), z + 0.891), (x, y(t + 0.13), z + 2.05), 0.265, SHAFT, 16, 0.356
            )
        elif self.large:
            t = 0.236
        elif not x:
            t = 0.235 if self.series == "J-10C" else 0.228
            z -= (0.792 if self.family == "dragon" else 0.749) * self.R
        elif self.family == "leopard":
            t = 0.234
            z -= 0.234
        elif self.family == "eagle":
            t = 0.239
            z -= 0.126
        elif self.flanker:
            t = 0.335
            z -= 0.452
        elif self.family == "felon":
            t = 0.323
            z -= 0.312
        else:
            t = 0.267
            z -= 0.115
        # Ramp, lip, recessed throat and transition into the round jet case.
        round_duct = self.large or self.family == "falcon"
        chin = not x
        height = 0.614 if chin else 0.879 if self.family == "hornet" else 0.978
        width = 1.219 if chin else 0.914 if self.family == "hornet" else 1.05
        front = (
            x
            if self.large or self.flanker or chin or self.family == "felon"
            else s * (self.R + (0.442 if self.stealth else 0.358))
        )
        self.engine_pos = abs(front), y(t), z
        if self.flanker or self.family in ("leopard", "eagle", "falcon"):
            # Set the splitter and boundary-layer gap above the inlet throat.
            zlip = z + height * r + 0.024
            self.m.box((front, y(t) - 0.476, zlip), (2 * r * width, 0.978, 0.044), TITANIUM)
            for i in (-1, 1):
                self.m.box(
                    (front + i * width * r * 0.61, y(t) - 0.304, zlip + 0.045),
                    (0.033, 0.231, 0.129),
                    SEAM,
                )
        if self.stealth or self.family == "dragon":
            # Curved inner ramp at the side intakes, chin ramp on the J-10.
            cx = front - s * width * r * 0.763 if x else 0.0
            self.m.grid(
                [
                    yzring(
                        cx,
                        y(t) - r * depth,
                        z + (0 if x else r * 0.43),
                        size * r * (0.6 if x else 1.95),
                        size * r * (1.08 if x else 0.4),
                        0.94,
                    )
                    for depth, size in (
                        (-0.05, 0.016),
                        (0.088, 0.314),
                        (0.36, 0.499),
                        (0.887, 0.444),
                    )
                ],
                TITANIUM,
                loop=True,
            )

        def rim(q, k):
            ring = yzring(
                front,
                y(t) + q * r,
                z,
                r * width * k,
                r * height * k,
                0.99 if round_duct else 0.648 if self.family == "hornet" else 0.416,
            )
            if self.large:
                return ring
            return [
                (
                    u
                    + (
                        0.218 * s * (h - z)
                        if self.stealth
                        else -0.279 * s * (h - z)
                        if self.family == "hornet"
                        else 0.04 * s * (h - z)
                        if self.family == "eagle"
                        else 0
                    ),
                    v
                    + (
                        0.438
                        if self.family == "eagle"
                        else 0.284
                        if self.stealth or self.flanker
                        else -0.152
                    )
                    * (h - z),
                    min(h, z + r * 0.219 * k) if self.family == "falcon" else h,
                )
                for u, v, h in ring
            ]

        self.m.grid([rim(-1.10, 0.717), rim(-0.342, 0.846), rim(0, 0.874)], DARK, loop=True)
        self.m.grid(
            [rim(0, 0.874), rim(0.047, 0.935), rim(0, 1)],
            SHAFT if self.large else TITANIUM,
            loop=True,
        )
        cap(self.m, rim(-1.12, 0.721), DARK)
        fan = Mesh()
        for i in range(22):

            def blade(h, a, i=i):
                u = i * tau / 22 + a
                return h * r * cos(u), 0, h * r * height * sin(u)

            fan.face(
                [blade(0.16, 0.01), blade(0.661, 0.28), blade(0.679, 0.467), blade(0.19, 0.24)],
                (55, 64, 69),
            )
        fan.tube((0, 0.02, 0), (0, 0.28 * r, 0), 0.145 * r, TITANIUM, 20, 0.03)
        turbine = fan.finish(self.root, "turbine")
        # The compressor of a fighter sits behind the intake ramp.
        turbine.setPos(front, y(t) - (1.04 if self.large else 1.64) * r, z)
        self.fans.append(turbine)
        if self.cargo:
            rows = [
                rim(0, 1),
                rim(-0.19, 1.04),
                rim(-1.6, 1.11),
                rim(-2.22, 1.04),
                rim(-3.61, 0.859),
            ]
            tail = t + 4.19 * r / self.L
            endz = z
        elif self.large:
            rows = [
                rim(0, 1),
                rim(-1, 1.06),
                yzring(x * 0.974, y(0.389), z, 1.25 * r, r),
                yzring(x, y(0.485), z, 0.932 * r, 0.952 * r),
            ]
            tail = 0.551
            endz = z + 0.11
        else:
            tail = 0.919 if self.flanker else 0.944 if self.family == "felon" else 0.986
            endz = self.Z - (0.148 if self.flanker else 0.028)
            rows = [rim(0, 1), rim(-0.19, 1.034), rim(-0.56, 1.045)]
            for u, rad in ((0.19, 1.042), (0.414, 1.114), (0.67, 1.122), (0.875, 1.021), (1, 0.97)):
                blend = min(1, u * 1.60)
                h = z + (endz - z) * blend
                cx = front + (x - front) * blend
                rows.append(
                    yzring(
                        cx,
                        y(t + (tail - 0.052 - t) * u),
                        h,
                        r * rad * width ** (1 - blend),
                        r * rad * height ** (1 - blend),
                        0.97 if u > 0.265 else 0.6,
                    )
                )
        case = Mesh()
        case.grid(rows, WHITE, loop=True)
        skin(case, self.root, "engine case", s)
        _, ey, _ = rows[-1][0]
        ey2 = y(tail)
        if not self.large:
            jet_detail.nozzle(self, x, ey, ey2, endz, r)
            return
        radius = r * 0.664
        self.m.tube(
            (x, ey + 0.016, endz), (x, ey2, endz), radius * 1.109, TITANIUM, 32, radius, caps=False
        )
        self.m.tube(
            (x, ey + 0.01, endz),
            (x, ey2 + 0.022, endz),
            radius * 0.781,
            DARK,
            32,
            radius * 0.966,
            caps=False,
        )
        self.m.tube((x, ey, endz), (x, ey - 0.014, endz), radius * 0.81, DARK, 32)
        if self.large:
            self.m.tube(
                (x, ey2 + 0.205, endz), (x, ey2 - 0.275, endz), radius * 0.49, SEAM, 26, 0.039
            )
        for n in range(20):

            def lip(a, k):
                return (
                    x + k * radius * cos(a * tau / 20),
                    ey2 if k <= 1 else ey - 0.01,
                    endz + k * radius * sin(a * tau / 20),
                )

            self.m.face(
                [lip(n, 1.116), lip(n + 0.924, 1.116), lip(n + 0.829, 1), lip(n + 0.088, 1)],
                SEAM if n % 3 else TITANIUM,
            )

    def undercarriage(self):
        a = self.spec
        multi = self.large
        for s in (0, -1, 1):
            main = s != 0
            x = s * a["track"] * 0.5
            y = (
                self.y(0.558 if self.large else 0.584 if self.flanker else 0.573)
                if main
                else self.y(a["nose"] / self.L)
            )
            radius = (
                (0.612 if self.cargo else 0.519 if self.large else 0.435 if self.flanker else 0.36)
                if main
                else 0.409
                if self.large
                else 0.283
            )
            count = a["axles"] if main else 1
            w = 0.282 if multi else 0.158
            twin = multi or (
                not main
                and self.series != "J-35A"
                and (self.navy or self.flanker or self.stealth or self.family == "dragon")
            )
            bay = self.root.attachNewNode("main landing gear" if main else "nose landing gear")
            top = self.Z - (0.63 if self.large else 0.035 if main else 0.316)
            if main and self.cargo:
                top = 2.08
            arm = Mesh()
            arm.tube((0, 0, top), (0, 0, radius + 0.33), w * 0.56, SHAFT, 16, w * 0.45)
            arm.tube((0, 0, radius + 0.51), (0, 0, radius), w * 0.276, TITANIUM, 16)
            arm.tube((0, 0, radius + 0.223), (-s * 0.18, 0.292, top), w * 0.147, SHAFT, 10)
            if count > 1:
                arm.tube(
                    (0, -1.092 * radius * (count - 1), radius),
                    (0, 1.092 * radius * (count - 1), radius),
                    0.101,
                    SEAM,
                    14,
                )
            for i in range(count):
                dy = (i - (count - 1) * 0.5) * radius * 2.184
                wheel = Mesh()
                if twin:
                    pair(wheel, radius, w, segments=24)
                else:
                    ring = []
                    for j, k in [
                        (-0.41, 0.48),
                        (-0.45, 0.76),
                        (-0.37, 0.93),
                        (-0.24, 0.994),
                        (0, 1),
                        (0.24, 0.994),
                        (0.37, 0.93),
                        (0.45, 0.76),
                        (0.41, 0.48),
                    ]:
                        ring.append(
                            [
                                (
                                    j * w * 1.57,
                                    radius * k * cos(n * tau / 32),
                                    radius * k * sin(n * tau / 32),
                                )
                                for n in range(33)
                            ]
                        )
                    wheel.grid(ring, RUBBER, loop=True)
                    for j, k in ((0.69, 0.51), (0.732, 0.421), (0.77, 0.158)):
                        wheel.tube(
                            (-j * w, 0, 0),
                            (j * w, 0, 0),
                            radius * k,
                            SEAM if k == 0.421 else SHAFT,
                            24,
                        )
                node = wheel.finish(bay, "rolling axle")
                node.setPos(0, dy, radius)
                self.axles.append((node, radius))
            if self.navy and not main:
                arm.tube((0, 0, radius + 0.308), (0, 0.757, 0.132), 0.039, TITANIUM, 12)
            for dy, k in ((0.065, 0.49), (0.226, 0.51), (0.371, 0.556)):
                arm.tube((0, 0, radius + dy), (0, 0, radius + dy + 0.031), w * k, TITANIUM, 16)
            if main:
                arm.tube(
                    (0, 0, radius + 0.167), (-s * 0.329, 0.424, top + 0.114), 0.034, TITANIUM, 10
                )
                arm.tube(
                    (-s * 0.329, 0.424, top + 0.114),
                    (-s * 0.264, 0.257, top + 0.202),
                    0.041,
                    SHAFT,
                    10,
                )
            else:
                if self.series in ("J-15T", "J-35"):
                    for side in (-1, 1):
                        arm.tube(
                            (side * 0.082, 0.025, radius + 0.22),
                            (side * 0.028, 0.51, radius - 0.051),
                            0.025,
                            SHAFT,
                            10,
                        )
                    arm.tube(
                        (-0.13, 0.51, radius - 0.051),
                        (0.13, 0.51, radius - 0.051),
                        0.034,
                        TITANIUM,
                        10,
                    )
                for dx in (-0.095, 0.095):
                    arm.tube((dx, 0, radius + 0.296), (dx, 0.115, radius + 0.296), 0.059, SEAM, 14)
                    arm.tube(
                        (dx, 0.118, radius + 0.296),
                        (dx, 0.13, radius + 0.296),
                        0.05,
                        (245, 237, 207),
                        14,
                    )
            arm.finish(bay, "oleo")
            panels = []
            for side in [-1, 1] if not main else [s]:
                dx = 0.46 if multi else 0.234
                leng = radius * (count * 2.23)
                h = (
                    self.body(a["nose"] / self.L, pi, 1)[2] + 0.009
                    if not main
                    else 1.363
                    if self.cargo
                    else self.Z - 0.766
                    if self.large
                    else self.Z - 0.094
                )
                if not main and not a["stations"][0]:
                    h = min(h, self.engine_pos[2] - 0.303 * a["diameter"])
                hinge = Hinge(
                    self.root, "gear door", (x + side * dx, y, h), (x + side * dx, y + 1, h)
                )
                door = Mesh()
                door.box((x + side * dx * 0.5, y, h), (dx * 0.976, leng, 0.035), SHAFT)
                door.box(
                    (x + side * dx * 0.5, y, h + 0.023), (dx * 0.7, leng * 0.85, 0.02), TITANIUM
                )
                door.finish(hinge.content, "gear door")
                panels.append((side, hinge))
            self.gear.append((bay, x, y, top, panels))

    def update(self, f):
        q = f.flaps / 40
        for arm, kind, s in self.controls:
            elev = f.elevator * 21 + f.trim
            values = {
                "flap": s * q * 34,
                "aileron": -s * f.surfaces(s)[0],
                "rudder": -24 * f.rudder,
                "stabilator": -s * elev - f.aileron * 5,
                "elevator": -s * elev,
                "canard": s * elev,
                "speed brake": -s * f.spoilers * 38,
            }
            arm.set(values[kind])
        for bay, x, y, h, panels in self.gear:
            g = f.gear
            # Rotate the leg around its trunnion without scaling wheels.
            angle = (1 - g) * pi * 0.48 * (-1 if x else 1)
            recess = x if self.large else x * (0.65 + 0.35 * cos(angle))
            bay.setPos(recess, y + h * sin(angle), h * (1 - cos(angle)))
            bay.setP(angle * 180 / pi)
            if g < 0.026:
                bay.hide()
            else:
                bay.show()
            for side, arm in panels:
                arm.set(-side * 79 * min(1, g * 4))
