"""Fighter canopy sections shared by the hull opening, sill, glass and cockpit tub."""

from dataclasses import dataclass
from math import asin, cos, pi, sin, tau

from panda3d.core import TransparencyAttrib

from .jet_detail import trim
from .mesh import Mesh


# Width and rise samples follow the windshield, hood and aft fairing, in order.
# Relative heights are measured above the original deck line. Bows are
# (sill station, distance swept aft at the crown, frame half-width).
@dataclass(frozen=True)
class Hood:
    span: float
    widths: tuple
    rises: tuple
    bows: tuple
    seats: tuple
    roundness: float = 0.92


# A broad, shallow windshield on 054. The SG has a long, rising tandem sill.
HOODS = {
    "felon": Hood(
        0.454,
        (0, 0.599, 0.81, 0.958, 1, 0.976, 0.89, 0.634, 0),
        (0, 0.09, 0.251, 0.394, 0.447, 0.395, 0.282, 0.156, 0),
        ((0.348, -0.045, 0.035),),
        (0.648,),
        1.035,
    ),
    "eagle": Hood(
        0.473,
        (0, 0.652, 0.883, 0.987, 1, 0.971, 0.914, 0.731, 0),
        (0, 0.143, 0.317, 0.446, 0.48, 0.441, 0.33, 0.159, 0),
        ((0.194, 0.071, 0.031), (0.572, -0.048, 0.028)),
        (0.421, 0.735),
        0.988,
    ),
    "falcon": Hood(
        0.437,
        (0, 0.65, 0.904, 1, 0.985, 0.97, 0.898, 0.724, 0),
        (0, 0.244, 0.429, 0.546, 0.543, 0.495, 0.435, 0.252, 0),
        ((0.528, -0.036, 0.029),),
        (0.401, 0.748),
        0.96,
    ),
    "hornet": Hood(
        0.434,
        (0, 0.72, 0.878, 0.967, 1, 0.966, 0.872, 0.657, 0),
        (0, 0.19, 0.379, 0.496, 0.54, 0.509, 0.42, 0.218, 0),
        ((0.204, 0.071, 0.034), (0.576, -0.037, 0.018)),
        (0.425, 0.75),
    ),
    "leopard": Hood(
        0.469,
        (0, 0.653, 0.882, 0.99, 1, 0.992, 0.928, 0.74, 0),
        (0, 0.193, 0.392, 0.505, 0.511, 0.464, 0.391, 0.233, 0),
        ((0.196, 0.055, 0.038), (0.515, 0.031, 0.044), (0.6, 0.043, 0.028)),
        (0.409, 0.793),
    ),
    "dragon": Hood(
        0.453,
        (0, 0.681, 0.89, 0.982, 1, 0.94, 0.813, 0.607, 0),
        (0, 0.192, 0.395, 0.518, 0.526, 0.437, 0.344, 0.209, 0),
        ((0.292, 0.048, 0.029),),
        (0.641,),
    ),
    "flanker": Hood(
        0.468,
        (0, 0.621, 0.826, 0.939, 1, 0.967, 0.886, 0.653, 0),
        (0, 0.143, 0.32, 0.486, 0.518, 0.472, 0.338, 0.183, 0),
        ((0.335, 0.033, 0.03),),
        (0.65,),
    ),
    "tandem": Hood(
        0.481,
        (0, 0.691, 0.917, 0.991, 1, 0.999, 0.935, 0.728, 0),
        (0, 0.187, 0.399, 0.52, 0.524, 0.539, 0.498, 0.306, 0),
        ((0.21, 0.064, 0.036), (0.558, 0.015, 0.025)),
        (0.426, 0.723),
    ),
    "mighty": Hood(
        0.489,
        (0, 0.614, 0.885, 0.975, 1, 0.975, 0.878, 0.682, 0),
        (0, 0.13, 0.346, 0.489, 0.519, 0.452, 0.345, 0.219, 0),
        (),
        (0.624,),
        0.961,
    ),
    "gyrfalcon": Hood(
        0.449,
        (0, 0.615, 0.805, 0.968, 1, 0.967, 0.862, 0.63, 0),
        (0, 0.139, 0.296, 0.436, 0.497, 0.442, 0.336, 0.187, 0),
        ((0.278, 0.031, 0.016),),
        (0.628,),
        0.97,
    ),
}


def spline(values, u):
    """Interpolate each profile without a hard tangent break on the glass."""
    p = max(0, min(1, u)) * (len(values) - 1)
    i = min(len(values) - 2, int(p))
    v = p - i
    a, b, c, d = (values[min(max(j, 0), len(values) - 1)] for j in (i - 1, i, i + 1, i + 2))
    return b + 0.5 * v * ((c - a) + v * ((2 * a - 5 * b + 4 * c - d) + v * (3 * (b - c) + d - a)))


SHADE = (32, 40, 47)
RUBBER = (23, 26, 29)
RAIL = (87, 97, 105)
CUSHION = (75, 77, 66)
WEB = (161, 153, 129)
FLOOR = (19, 26, 33)


class Opening:
    STEPS = 64

    def __init__(self, rig):
        self.rig = rig
        self.a, self.b = rig.spec["canopy"]
        self.data = HOODS["tandem" if rig.flanker and rig.spec["seats"] == 2 else rig.family]
        self.stations = [self.at(i / self.STEPS) for i in range(self.STEPS + 1)]
        self.edges = [self.section(i / self.STEPS) for i in range(self.STEPS + 1)]

    def at(self, u):
        return self.a + (self.b - self.a) * u

    def angle(self, t):
        if not self.a < t < self.b:
            return 0.0
        k = (t - self.a) / (self.b - self.a)
        width = self.data.span * spline(self.data.widths, k)
        width *= 0.907 if self.rig.family in ("eagle", "felon", "flanker") else 0.95
        half = self.rig.body(t, pi / 2, 1)[0]
        return asin(min(0.884, width / half) ** (1 / self.rig.power))

    def section(self, u):
        t = self.at(u)
        w, y, z = self.rig.body(t, self.angle(t), 1)
        top = self.rig.body(t, 0, 1)[2] + spline(self.data.rises, u)
        return w, y, z, top

    def arch(self, u, theta, pad=0):
        w, y, z, top = self.section(u)
        c = max(0, sin(theta))
        # A slightly undercut lower side and a convex crown.
        x = (w + pad) * cos(theta) * (1 + 0.125 * c * (1 - c))
        return (x, y, z + (top - z + pad) * c**self.data.roundness)

    def build(self):
        glass, frames, well = Mesh(), Mesh(), Mesh()
        rows = [
            [self.arch(i / self.STEPS, j * pi / 40) for j in range(41)]
            for i in range(self.STEPS + 1)
        ]
        glass.grid(rows, (160, 185, 197))
        node = glass.finish(self.rig.root, "canopy", kind=17)
        node.setTransparency(TransparencyAttrib.MAlpha)
        node.setDepthWrite(False)
        node.setBin("transparent", 20)
        for side in (-1, 1):
            lip = [(side * w, y, z) for w, y, z, _ in self.edges]
            trim(frames, lip, 0.022, RUBBER)
            rail = []
            for i in range(len(lip)):
                t = self.stations[i]
                angle = self.angle(t)
                k = sin(i * pi / self.STEPS) ** 0.4
                rail.append(
                    [
                        self.rig.body(t, angle + q * k, side, 0.008 + pad)
                        for q, pad in ((0, 0.006), (0.044, 0.012), (0.103, 0.005), (0.114, 0))
                    ]
                )
            frames.grid(rail, RAIL)
            trim(frames, [line[2] for line in rail], 0.006, (145, 151, 151))
            for line in rail[6:-5:5]:
                x, y, z = line[1]
                frames.tube((x, y, z), (x + 0.009 * side, y, z + 0.009), 0.009, (177, 177, 166), 7)
        for u, sweep, size in self.data.bows:

            def hoop(d, u=u, sweep=sweep):
                return [
                    self.arch(u + sweep * sin(j * pi / 36) + d, j * pi / 36, 0.008)
                    for j in range(37)
                ]

            trim(frames, hoop(0), size, RUBBER)
            trim(frames, hoop(-0.002), size * 0.74, RAIL)
            band = []
            for row in (-1, 0, 1):
                band.append(
                    [
                        (x * 1.018, y, z + 0.009 * sin(j * pi / 36))
                        for j, (x, y, z) in enumerate(
                            hoop(row * size / ((self.b - self.a) * self.rig.L))
                        )
                    ]
                )
            frames.grid(band, RAIL)
        # The floor and the two sidewalls replace the excised strip of hull.
        tub = []
        for i, (w, y, z, _) in enumerate(self.edges):
            dy = sin(i * pi / self.STEPS) ** 0.77
            bottom = max(z - 0.747 * dy, self.rig.body(self.stations[i], pi, 1)[2] + 0.173)
            tub.append(
                [
                    (w * scale, y, z + (bottom - z) * d)
                    for scale, d in (
                        (1, 0),
                        (0.918, 0.062),
                        (0.825, 0.112),
                        (0.746, 0.439),
                        (0.55, 1),
                        (-0.55, 1),
                        (-0.746, 0.439),
                        (-0.825, 0.112),
                        (-0.918, 0.062),
                        (-1, 0),
                    )
                ]
            )
        well.grid(tub, FLOOR)
        for i in (2, -3):
            trim(well, [r[i] for r in tub[1:-1]], 0.014, (75, 85, 90))
        for side in (-1, 1):
            for i in range(13, 54, 4):
                x, y, z = tub[i][2 if side > 0 else -3]
                well.box((x * 0.933, y, z + 0.022), (0.04, 0.071, 0.019), (88, 101, 102))
        # Narrow windshield seals and the fixed aft skirt.
        if self.rig.family in ("felon", "eagle", "flanker", "leopard", "hornet"):
            end, sweep, _ = self.data.bows[0]
            for side in (-1, 1):
                points = []
                for j in range(20):
                    u = j / 19
                    angle = 0.415 * u**0.73
                    points.append(
                        self.arch(
                            0.027 + (end + sweep * sin(angle) - 0.027) * u,
                            angle if side > 0 else pi - angle,
                            0.006,
                        )
                    )
                trim(frames, points, 0.011, (72, 80, 86))
        for side in (-1, 1):
            strip = []
            for i in range(54, 65):
                t = self.stations[i]
                start = self.angle(t)
                strip.append([self.rig.body(t, start + q, side, 0.013) for q in (0.0, 0.077, 0.12)])
            frames.grid(strip, (85, 94, 99))
        frames.finish(self.rig.root, "canopy rails")
        well.finish(self.rig.root, "cockpit tub")
        self.seating()
        if self.rig.family in ("flanker", "felon", "dragon"):
            self.forward_dome()

    def seating(self):
        cockpit = Mesh()
        for slot, u in enumerate(self.data.seats):
            _, y, sill, high = self.section(u)
            seat = Mesh()
            ceiling = high - 0.154

            # Chamfered cushion, rails and an inclined padded backrest.
            def cushion(y0, z0, rx, ry, height, skew, col, seat=seat):
                rows = []
                for f, r in ((0, 0.78), (0.125, 1), (0.893, 1), (1, 0.738)):
                    rows.append(
                        [
                            (r * rx * x, y0 + r * ry * a - skew * f, z0 + height * f)
                            for x, a in (
                                (1, 0.65),
                                (0.74, 1),
                                (-0.74, 1),
                                (-1, 0.65),
                                (-1, -0.65),
                                (-0.74, -1),
                                (0.74, -1),
                                (1, -0.65),
                                (1, 0.65),
                            )
                        ]
                    )
                seat.grid(rows, col, loop=True)
                for row in (rows[0], rows[-1]):
                    for j in range(1, 7):
                        seat.face([row[0], row[j], row[j + 1]], col)

            cushion(y + 0.026, sill - 0.304, 0.199, 0.107, ceiling - sill + 0.166, 0.064, SHADE)
            cushion(y + 0.094, sill - 0.243, 0.158, 0.08, ceiling - sill + 0.063, 0.077, CUSHION)
            cushion(y - 0.028, ceiling - 0.202, 0.142, 0.125, 0.163, 0.027, (49, 55, 57))
            cushion(y - 0.044, ceiling - 0.056, 0.111, 0.092, 0.056, 0.014, (89, 94, 91))
            for s in (-1, 1):
                seat.tube(
                    (s * 0.184, y - 0.023, sill - 0.32),
                    (s * 0.154, y - 0.121, ceiling - 0.083),
                    0.017,
                    RAIL,
                    9,
                )
                seat.grid(
                    [
                        [(s * x + k, dy + y, z) for k in (-0.024, 0.024)]
                        for x, dy, z in (
                            (0.116, 0.033, ceiling - 0.151),
                            (0.123, 0.11, ceiling - 0.208),
                            (0.093, 0.164, sill + 0.021),
                            (0.103, 0.173, sill - 0.175),
                        )
                    ],
                    WEB,
                )
                seat.box(
                    (s * 0.108, y + 0.164, sill + 0.027), (0.051, 0.031, 0.046), (102, 106, 100)
                )
                seat.tube(
                    (s * 0.172, y - 0.105, ceiling - 0.163),
                    (s * 0.136, y - 0.103, ceiling - 0.163),
                    0.027,
                    (156, 118, 54),
                    9,
                )
            # A curved throw-over handle and visible fittings above the cushion.
            arch = [
                (0.082 * cos(j * pi / 14), y - 0.04, ceiling - 0.009 + 0.037 * sin(j * pi / 14))
                for j in range(15)
            ]
            for i in range(14):
                seat.tube(
                    arch[i], arch[i + 1], 0.009, (190, 145, 51) if i % 2 else RUBBER, 6, caps=False
                )
            seat.finish(self.rig.root, "ejection seat")
            # The rear cockpit has its own coaming. Only the forward
            # instrument hood carries a glass combiner.
            pos = u - (0.216 if len(self.data.seats) == 2 and not slot else 0.164 if slot else 0.34)
            ww, y, z, upper = self.section(pos)
            span = min(0.29, 0.734 * ww)
            hood = min(z + 0.214, upper - 0.166)
            cockpit.grid(
                [
                    [
                        (a * span, y + dy, hood + dz - (abs(a) ** 3) * 0.106)
                        for a in (-1, -0.79, -0.59, 0, 0.59, 0.79, 1)
                    ]
                    for dy, dz in (
                        (0.245, -0.348),
                        (0.162, -0.088),
                        (0.022, 0),
                        (-0.124, 0.006),
                        (-0.14, -0.312),
                    )
                ],
                SHADE,
            )
            cockpit.box((0, y - 0.144, hood - 0.139), (0.326, 0.067, 0.214), RUBBER)
            for s in (-1, 1):
                cockpit.box(
                    (s * 0.078, y - 0.181, hood - 0.122), (0.115, 0.014, 0.085), (48, 73, 71)
                )
            if not slot:
                top = min(hood + 0.141, upper - 0.068)
                cockpit.face(
                    [
                        (-0.089, y, hood),
                        (0.089, y, hood),
                        (0.085, y - 0.089, top),
                        (-0.085, y - 0.089, top),
                    ],
                    (84, 145, 145),
                )
                for s in (-1, 1):
                    cockpit.tube(
                        (s * 0.091, y, hood), (s * 0.085, y - 0.089, top), 0.007, (73, 90, 90), 7
                    )
        # Rear turtledeck inside the canopy.
        cover = []
        for i in range(52, 64):
            w, y, z, top = self.edges[i]
            cover.append(
                [
                    (w * x, y, z + (top - z) * (0.09 + 0.25 * (1 - abs(x))))
                    for x in (-0.87, -0.71, 0, 0.71, 0.87)
                ]
            )
        cockpit.grid(cover, (53, 62, 68))
        cockpit.finish(self.rig.root, "seat and instrument hood")

    def forward_dome(self):
        rig = self.rig
        offset = 0.136 if rig.family == "felon" else 0.237
        t = self.a - 0.009
        radius = 0.124 if rig.family == "felon" else 0.117
        phi = asin((offset / rig.body(t, pi / 2, 1)[0]) ** (1 / rig.power))
        x, y, z = rig.body(t, phi, 1)
        mesh = Mesh()
        mesh.tube((x, y, z - 0.052), (x, y, z + 0.047), radius * 1.21, RAIL, 18, radius * 0.987)
        for i in range(6):
            a, b = i * pi / 12, (i + 1) * pi / 12
            rows = [
                [
                    (
                        x + radius * cos(angle) * cos(j * tau / 24),
                        y + radius * cos(angle) * sin(j * tau / 24),
                        z + 0.045 + radius * sin(angle),
                    )
                    for j in range(25)
                ]
                for angle in (a, b)
            ]
            mesh.grid(rows, (64, 77, 85) if i < 2 else (111, 96, 80), loop=True)
        mesh.tube(
            (x, y + 0.098, z + 0.086), (x, y + 0.124, z + 0.086), 0.059, (61, 90, 101), 15, 0.041
        )
        mesh.finish(rig.root, "windscreen fairing")
