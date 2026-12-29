"""Editable metric loft, integral windshield apertures and external cabin fittings."""

from bisect import bisect_right
from functools import lru_cache
from math import atan2, ceil, cos, pi, sin, sqrt

from panda3d.core import Vec3

from .design import BODY, read
from .joints import ALLOY, DARK, GLASS, METAL, TIRE
from .mesh import WHITE, Mesh

DECKS = read("decks")


def mix(a, b, t):
    return a + (b - a) * t


def sectional(points):
    """Slope-limited cubic interpolation avoids bulges at changes of taper."""
    x, *fields = zip(*points, strict=True)

    def slopes(y):
        g = [(y[i + 1] - v) / (x[i + 1] - x[i]) for i, v in enumerate(y[:-1])]
        return (
            [g[0]]
            + [0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(g, g[1:], strict=False)]
            + [g[-1]]
        )

    gradients = list(map(slopes, fields))

    @lru_cache(4096)
    def sample(d):
        i = max(0, min(len(x) - 2, bisect_right(x, d) - 1))
        delta = x[i + 1] - x[i]
        t = (d - x[i]) / delta
        return tuple(
            mix(y[i], y[i + 1], t * t * (3 - 2 * t)) + delta * t * (1 - t) * mix(m[i], -m[i + 1], t)
            for y, m in zip(fields, gradients, strict=True)
        )

    return sample


def openings(data, length):
    def station(d):
        return length + d if d < 0 else d

    for index, deck in enumerate(data["decks"]):
        doors = [station(d) for d in deck["positions"]]
        exits = deck.get("exits", [])
        for d in doors:
            yield index, "door", d, deck["sill"] + deck["door"][1] * 0.5, *deck["door"]
        for d in exits:
            yield index, "exit", d, deck.get("exit_level", deck["level"] - 0.079), 0.52, 1.12
        a, b = map(station, deck["range"])
        w, h = (0.30, 0.465) if data.get("tailspan") == 19 else (0.26, 0.372)
        # Reserve the outer frame, hatch seal and a strip of clear skin.
        reserved = [(d, deck["door"][0] * 0.5 + 0.032 + w * 0.5 + 0.014 + 0.17) for d in doors]
        reserved.extend((d, 0.26 + 0.032 + w * 0.5 + 0.014 + 0.115) for d in exits)
        pitch = deck["pitch"]
        for j in range(int((b - a) / pitch + 1e-6) + 1):
            d = a + j * pitch
            if any(abs(d - p) < margin for p, margin in reserved):
                continue
            if any(lo < d < hi for lo, hi in deck.get("gaps", [])):
                continue
            yield index, "window", d, deck["level"], w, h


class Shell:
    """Common contour, normal and matched cut-outs for all station-built types."""

    def point(self, d, angle, out=0.0):
        r, h, k = self.sample(d)
        return Vec3(
            self.s * (r + out) * sin(angle),
            self.front - d,
            (h + k) * 0.5 + ((h - k) * 0.5 + out) * cos(angle),
        )

    def normal(self, p):
        d = max(0.001, min(self.rig.L - 0.001, self.front - p.y))
        r, h, k = self.sample(d)
        a = atan2(abs(p.x) / r, (2 * p.z - h - k) / (h - k))
        n = (self.point(d - 0.001, a) - self.point(d + 0.001, a)).cross(
            self.point(d, a + 0.001) - self.point(d, a - 0.001)
        )
        return (n * self.s).normalized()

    def loft(self):
        # Seam vertices are shared with the windshield surround.
        bays = self.rig.landing.bays
        cuts = sorted(
            {0, self.start, self.end, self.rig.L} | {v for a, b, _, _ in bays for v in [a, b]}
        )
        for begin, end in zip(cuts, cuts[1:], strict=False):
            first = self.cut if self.start <= begin < self.end else 0
            last = 112 - next((n for a, b, n, _ in bays if a <= begin < b), 0)
            rows = [
                [self.point(d, pi * i / 112) for i in range(first, last + 1)]
                for d in self.ds
                if begin <= d <= end
            ]
            self.surface.grid(
                rows, WHITE, [[self.chart(p) for p in row] for row in rows], normal_at=self.normal
            )
        for a, b, n, name in bays:
            self.rig.landing.panels(self.s, a, b, n, name, self)

    def wall(self, d, z, offset):
        r, h, k = self.sample(d)
        return Vec3(
            self.s * (offset + r * sqrt(max(0.0, 1 - ((2 * z - h - k) / (h - k)) ** 2))),
            self.front - d,
            z,
        )

    def ring(self, d, z, w, h, r, offset):
        result = []
        for i, (u, v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(5):
                a = (i + j / 4) * pi / 2
                result.append(
                    self.wall(
                        d + u * (w * 0.5 - r) + r * cos(a),
                        z + v * (h * 0.5 - r) + r * sin(a),
                        offset,
                    )
                )
            if w > 0.46:
                if i % 2 == 0:
                    result.extend(
                        self.wall(d + u * (w * 0.5 - r) * (1 - j / 4), z + v * h * 0.5, offset)
                        for j in range(1, 8)
                    )
                else:
                    result.extend(
                        self.wall(d + u * w * 0.5, z + v * (h * 0.5 - r) * (1 - j / 7), offset)
                        for j in range(1, 14)
                    )
        return result + [result[0]]

    def window(self, d, z, w, h):
        r = min(0.107, w * 0.41)

        def rim(k, t):
            return self.ring(d, z, w - 2 * k, h - 2 * k, r - k, t)

        # The raised bevel surrounds a recessed tinted insert.
        edge = rim(0.021, 0.018)
        inner = rim(0.032, 0.012)
        self.frames.grid(
            [rim(-0.014, 0.005), rim(-0.006, 0.016), rim(0.005, 0.022), edge], ALLOY, loop=True
        )
        self.frames.grid([edge, inner], DARK, loop=True)
        center = self.wall(d, z, 0.011)
        middle = [
            self.wall(self.front - (p.y + center.y) / 2, (p.z + center.z) / 2, 0.013) for p in inner
        ]
        self.windows.grid([inner, middle], GLASS, loop=True)
        for p, q in zip(middle, middle[1:], strict=False):
            self.windows.face([center, p, q], GLASS)

    def fitting(self, mesh, d, z, w, h, col, out=0.023):
        mesh.grid(
            [[self.wall(d + i * w / 8, z + v * h / 2, out) for i in range(-4, 5)] for v in (-1, 1)],
            col,
        )

    def fittings(self):
        for _level, kind, d, z, w, h in openings(self.data, self.rig.L):
            if kind == "window":
                self.window(d, z, w, h)
                continue
            is_exit = kind == "exit"
            rad = 0.089 if is_exit else 0.134

            def outline(k, o, d=d, z=z, w=w, h=h, rad=rad):
                return self.ring(d, z, w + k, h + k, rad + k * 0.5, o)

            self.seals.grid([outline(0.064, 0.005), outline(0.039, 0.016)], BODY, loop=True)
            self.seals.grid([outline(0.039, 0.016), outline(0.003, 0.017)], DARK, loop=True)
            self.seals.grid([outline(0.003, 0.017), outline(-0.021, 0.012)], ALLOY, loop=True)
            self.window(
                d,
                self.data["decks"][_level]["level"] if is_exit else z + 0.09,
                0.213 if is_exit else 0.153,
                0.302 if is_exit else 0.18,
            )
            self.fitting(self.seals, d, z - 0.17, 0.31 * w, 0.062, DARK)
            self.fitting(self.seals, d, z - 0.168, 0.25 * w, 0.035, ALLOY, 0.029)
            self.fitting(self.seals, d, z + 0.5 * h - 0.123, 0.119, 0.042, (192, 36, 34))
            self.fitting(self.seals, d, z - 0.5 * h + 0.06, w * 0.83, 0.041, METAL)
            if not is_exit:
                for t in (-0.29, 0, 0.29):
                    self.fitting(self.seals, d - w * 0.5, z + t * h, 0.055, 0.086, METAL, 0.026)
        # Hatch above the C919 flight deck, distinct from the overwing exits.
        if self.rig.model == "C919":
            for x in (0.0, 0.35):
                p0 = None
                for j in range(13):
                    d = 3.59 + 0.68 * j / 12
                    p = self.point(d, x, 0.005)
                    if p0 and x:
                        self.details.tube(p0, p, 0.007, METAL, 6)
                    p0 = p
            for d in (3.59, 4.27):
                for j in range(12):
                    self.details.tube(
                        self.point(d, 0.35 * j / 12, 0.005),
                        self.point(d, 0.35 * (j + 1) / 12, 0.005),
                        0.007,
                        METAL,
                        6,
                    )


class StandardShell(Shell):
    """Polar texture chart and simple sections for the remaining airframes."""

    def __init__(self, rig, sec, side):
        self.rig = rig
        self.s = side
        self.front = rig.L * 0.5
        points = [(round(self.front - y, 7), r, h, k) for y, r, h, k in sec]
        self.sample = sectional(points)
        self.start = self.end = self.cut = 0
        ds = {p[0] for p in points} | {rig.landing.nose_split}
        for a, b, _n, _label in rig.landing.bays:
            ds.update([a, (a + b) * 0.5, b])
        # Fit window bevels to sampled skin even at the taper. Using the raw
        # sparse stations here leaves gaps at the rear service door.
        for (a, *_), (b, *_) in zip(points, points[1:], strict=False):
            count = ceil((b - a) / 0.45)
            ds.update(mix(a, b, j / count) for j in range(1, count))
        self.ds = sorted(ds)
        self.surface = Mesh()
        self.loft()
        self.surface.finish(rig.root, "pressure hull").setTag("side", str(side))
        self.data = {"decks": [DECKS[rig.spec.get("cabin", rig.model)]]}
        self.frames, self.seals, self.windows = Mesh(), Mesh(), Mesh()
        self.fittings()
        self.frames.finish(rig.root, "cabin reveals")
        self.seals.finish(rig.root, "exit markings and handles")
        self.windows.finish(rig.root, "cabin glazing", kind=7)

    def chart(self, p):
        d = self.front - p.y
        r, h, k = self.sample(d)
        a = atan2(abs(p.x) / r, (2 * p.z - h - k) / (h - k))
        t = max(0.0, min(1.0, (0.088 - d / self.rig.L) / 0.048))
        v = 1 - a / pi
        deck = DECKS[self.rig.spec.get("cabin", self.rig.model)]
        # Hold the window line fixed on the UV chart through aft taper.
        if 0.095 < d / self.rig.L < 0.87:
            angle = atan2(
                sqrt(max(0, 1 - ((2 * deck["level"] - h - k) / (h - k)) ** 2)),
                (2 * deck["level"] - h - k) / (h - k),
            )
            v += (
                (angle / pi - 326 / 768)
                * max(0, 1 - abs(p.z - deck["level"]) / 1.45)
                * min(1, (d / self.rig.L - 0.095) * 28, (0.87 - d / self.rig.L) * 24)
            )
        return 0.5 + self.s * p.y / self.rig.L, mix(
            v, 0.5 + (p.z - self.rig.Z) * 0.3183 / self.rig.R, t * t * (3 - 2 * t)
        )


class Hull(Shell):
    def __init__(self, rig):
        self.rig = rig
        self.data = rig.structure
        self.front = rig.L / 2
        points = [
            (d if i == 0 or d > 0 else d + rig.L, r, h, k)
            for i, (d, r, h, k) in enumerate(self.data["sections"])
        ]
        self.sample = sectional(points)
        self.start, self.end, self.cut = self.data["cut"]
        self.details = rig.details
        self.windows = Mesh()
        self.frames = Mesh()
        self.seals = Mesh()
        stations = {self.start, self.end, rig.landing.nose_split}
        for a, b, _, _ in rig.landing.bays:
            stations.update((a, b))
        for (a, *_), (b, *_) in zip(points, points[1:], strict=False):
            count = max(3, ceil((b - a) / (0.18 if a < 10 else 0.44 if b > rig.L - 16 else 1.0)))
            stations.update(mix(a, b, i / count) for i in range(count))
        self.ds = sorted(stations | {rig.L})
        for s in [-1, 1]:
            self.s = s
            self.surface = Mesh()
            self.loft()
            self.bridge()
            self.surface.finish(rig.root, "pressure hull").setTag("side", str(s))
            self.fittings()
        self.frames.finish(rig.root, "cabin reveals")
        self.seals.finish(rig.root, "exit markings and handles")
        self.windows.finish(rig.root, "cabin glazing", kind=7)
        for d in (rig.L * 0.364, rig.L * 0.611):
            z = self.sample(d)[1]
            self.details.tube(
                (0, self.front - d, z), (0, self.front - d, z + 0.059), 0.103, (223, 37, 26), 16
            )
        r, h, k = self.sample(rig.L)
        self.details.tube(
            (0, -self.front, (h + k) / 2), (0, -self.front + 0.12, (h + k) / 2), r, TIRE, 32
        )

    def chart(self, p):
        ref, ppm = self.data["chart"]
        v = ref - ppm * (p[2] - self.data["decks"][0]["level"])
        return 0.5 + self.s * p[1] / self.rig.L, 1 - v / 768

    def loft(self):
        super().loft()
        d = self.data["radome"]
        loop = [self.point(d, pi * i / 68, 0.004) for i in range(69)]
        for a, b in zip(loop, loop[1:], strict=False):
            self.details.tube(a, b, 0.0065, METAL, 5, caps=False)
        for d, z in ((self.start + 0.57, -0.055), (self.start + 0.85, 0.23)):
            if self.rig.jumbo:
                d += 0.75
            p = self.point(d, pi * 0.5 + z, 0.014)
            self.details.tube(p, p + Vec3(self.s * 0.10, 0.185, 0), 0.026, METAL, 9, 0.014)

    def bridge(self):
        s = self.s

        def rail(name):
            return [Vec3(s * x, self.front - d, z) for x, d, z in self.data[name]]

        low, high = rail("lower"), rail("upper")
        pts = low + high[::-1]
        boundary = [(self.start, i * pi / 112) for i in range(self.cut + 1)]
        boundary.extend((d, self.cut * pi / 112) for d in self.ds if self.start < d < self.end)
        boundary.extend((self.end, i * pi / 112) for i in range(self.cut, -1, -1))
        steps = len(boundary) - 1
        knots = (
            [0, 0.24, 0.53, 0.68, 0.826, 1]
            if len(low) == 3
            else [0, 0.214, 0.398, 0.562, 0.67, 0.767, 0.853, 1]
        )
        edge = []
        for i, (a, b) in enumerate(zip(pts, pts[1:], strict=False)):
            n = round(steps * knots[i + 1]) - round(steps * knots[i])
            edge.extend(mix(a, b, j / n) for j in range(n))
        edge.append(high[0])
        rows = [[] for _ in range(11)]
        for p, (d, a) in zip(edge, boundary, strict=True):
            d0 = self.front - p.y
            r, h, k = self.sample(d0)
            a0 = atan2(abs(p.x) / r, (2 * p.z - h - k) / (h - k))
            dev = p - self.point(d0, a0)
            for j, row in enumerate(rows):
                t = j / 10
                row.append(self.point(mix(d0, d, t), mix(a0, a, t)) + dev * (1 - t) ** 1.65)
        # Smooth only the interior control rings. Hold the aperture and skin fixed.
        for _ in range(19):
            other = [row.copy() for row in rows]
            for i in range(1, 10):
                for j in range(1, steps):
                    other[i][j] = (
                        rows[i][j] * 0.29
                        + (rows[i][j - 1] + rows[i][j + 1]) * 0.21
                        + (rows[i - 1][j] + rows[i + 1][j]) * 0.145
                    )
            rows = other
        self.surface.grid(
            rows, WHITE, [[self.chart(p) for p in row] for row in rows], normal_at=self.normal
        )
        for j in range(len(low) - 1):
            self.pane(low[j], low[j + 1], high[j + 1], high[j], j)

    def pane(self, a, b, c, d, index):
        def at(u, v):
            return mix(mix(a, b, u), mix(d, c, u), v)

        def ring(x, y, bevel):
            u = x / (b - a).length()
            v = y / (d - a).length()
            outer = index == len(self.data["lower"]) - 2
            scale = 0.20 if outer and self.rig.dream else 0.05 if outer else 0.023
            result = []
            for i, j, dx, dy in [
                (u, v, 1, 1),
                (1 - u, v, -1, 1),
                (1 - u, 1 - v, -1, -1),
                (u, 1 - v, 1, -1),
            ]:
                rad = scale if dx < 0 else 0.024
                for k in range(4):
                    angle = k * pi / 6
                    du, dv = rad * (1 - cos(angle)), rad * (1 - sin(angle))
                    if dx * dy < 0:
                        du, dv = dv, du
                    result.append(
                        at(i + du * dx, j + dv * dy) - Vec3(0.65 * self.s, 0.62, 0.41) * bevel
                    )
            return result + [result[0]]

        rim = ring(0.023, 0.024, 0)
        gasket = ring(0.04, 0.046, 0.005)
        glass = ring(0.052, 0.059, 0.012)
        for j, p in enumerate((a, b, c, d)):
            for i in range(4):
                n = j * 4 + i
                q = (a, b, c, d)[(j + 1) % 4] if i == 3 else p
                if i == 3:
                    self.details.face([p, q, rim[n + 1], rim[n]], BODY)
                else:
                    self.details.face([p, rim[n + 1], rim[n]], BODY)
        self.details.grid([rim, gasket], DARK if self.rig.dream else METAL)
        self.details.grid([gasket, glass], TIRE)
        pane = Mesh()
        center = at(0.5, 0.5) - Vec3(self.s * 0.009, 0.010, 0.006)
        normal = (b - a).cross(d - a).normalized()
        for p, q in zip(glass, glass[1:], strict=False):
            pane.face([center, p, q], GLASS, normal=normal)
        pane.finish(self.rig.root, "windscreen", kind=7)
        if index == 0:

            def w(u, v):
                return at(u, v) + Vec3(0.007 * self.s, 0.021, 0.013)

            self.details.tube(w(0.075, 0.042), w(0.49, 0.17), 0.011, TIRE, 8)
            self.details.tube(w(0.225, 0.137), w(0.84, 0.189), 0.016, TIRE, 9)
            self.details.tube(w(0.075, 0.042), w(0.075, 0.075), 0.027, DARK, 12)
