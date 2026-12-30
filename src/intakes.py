"""Intake outlines and the visible transition to each engine casing.

Airshow art only. All samples are drawing coordinates, with no internal flow model.
The rim, recessed walls and skin meet at a common ring. Index zero is the
upper outboard corner, followed by the upper, inner, lower and outer edges.
"""

from dataclasses import dataclass
from math import cos, pi, sin, tau

from .jet_detail import nozzle, trim
from .mesh import WHITE, Mesh


@dataclass(frozen=True)
class Profile:
    station: float
    arm: float
    offset: float
    width: float
    height: float
    rake: float
    sweep: float
    radius: float
    tail: float
    drop: float


MOUTHS = {
    "eagle": Profile(0.291, 1.318, -0.103, 0.464, 0.643, 0.116, 0.054, 0.602, 0.986, -0.014),
    "felon": Profile(0.372, 1.544, -0.485, 0.588, 0.516, -0.414, -0.144, 0.572, 0.944, -0.066),
    "flanker": Profile(0.364, 1.401, -0.602, 0.529, 0.566, 0.317, 0.011, 0.594, 0.919, -0.148),
    "leopard": Profile(0.283, 1.132, -0.184, 0.39, 0.552, -0.136, 0.122, 0.505, 0.986, -0.028),
    "hornet": Profile(0.307, 1.099, -0.299, 0.424, 0.474, 0.074, -0.202, 0.534, 0.98, -0.053),
    "falcon": Profile(0.225, 0, -0.772, 0.608, 0.367, 0.116, 0, 0.584, 0.986, -0.051),
    "dragon": Profile(0.233, 0, -0.834, 0.661, 0.416, 0.067, 0, 0.587, 0.986, -0.035),
}

LIP = (142, 149, 154)
SEAL = (54, 63, 71)
GAP = (21, 25, 30)
THROAT = (11, 15, 19)
RAMP = (62, 71, 78)


def outline(family):
    # The chin of the F-16 is a semicircle with a shallow bowed upper edge.
    # The J-10 has a narrower lower edge and a convex roof.
    if family == "falcon":
        top = [(cos(i * pi / 12), 0.564 + 0.122 * sin(i * pi / 12)) for i in range(13)]
        return top + [
            (cos(pi + i * pi / 20), 0.564 + 1.564 * sin(pi + i * pi / 20)) for i in range(1, 21)
        ]
    sharp = family in ("felon", "eagle", "flanker")
    fillet = 0.047 if sharp else 0.171
    path = []
    for j in range(32):
        side = j // 8
        v = (j % 8) / 8
        a = 1 - 2 * v
        x, z = ((a, 1), (-1, a), (-a, -1), (1, -a))[side]
        if j % 8 == 0:
            x *= 1 - fillet
            z *= 1 - fillet
        if family == "felon":
            x = 0.957 * x + 0.182 * z
            z -= 0.094 * (1 - x) * 0.5
        elif family == "eagle":
            x *= 0.991 - 0.018 * z
            if abs(x) > 0.9 and z < -0.9:
                x *= 0.935
                z *= 0.931
        elif family == "flanker":
            x *= 0.965 + 0.035 * z
            z += 0.036 * x
        elif family == "dragon":
            x *= 0.909 + 0.085 * z
            if z > 0.8:
                z -= 0.46 * (1 - x * x) ** 2
        elif family == "hornet":
            x = 0.921 * x - 0.232 * z
            z += 0.118 * x
        elif family == "leopard":
            x += 0.131 * z
        path.append((x, z))
    return path + [path[0]]


def mouth(rig, x, skin):
    family = rig.family
    s = 1 if x >= 0 else -1
    p = MOUTHS[family]
    y = rig.y(p.station)
    z = rig.Z + p.offset
    rig.engine_pos = p.arm, y, z
    shape = outline(family)

    def ring(depth, scale):
        pts = []
        for u, v in shape:
            rake = p.rake * v + p.sweep * u
            if family == "eagle":
                # A sharp forward point on the SG sidewall, not a round pipe.
                rake += max(0, u) * (0.516 * max(0, 1 - abs(v - 0.148)))
            if family == "hornet":
                rake += 0.111 * u * u
            pts.append(
                (s * (p.arm + p.width * u * scale), y - depth + rake, z + p.height * v * scale)
            )
        return pts

    start = ring(0, 1)
    lip = Mesh()
    lip.grid([start, ring(-0.016, 0.981), ring(-0.011, 0.96), ring(0.029, 0.931)], LIP, loop=True)
    lip.grid([ring(0.029, 0.931), ring(0.121, 0.918)], SEAL, loop=True)
    # Close the visible recess ahead of the wheel bay and wing root. A fully
    # straight, deep duct would expose structural parts through the lip.
    depth = 0.362 if not x else 0.675 if family == "eagle" else 0.794
    cap = ring(depth, 0.676)
    lip.grid([ring(0.121, 0.918), ring(depth * 0.62, 0.786), cap], GAP, loop=True)
    lip.grid([cap, ring(depth + 0.022, 0.63)], THROAT, loop=True)
    cap = ring(depth + 0.022, 0.63)
    for a, b in zip(cap, cap[1:], strict=False):
        lip.face([a, b, (s * p.arm, y - depth - 0.047, z)], (8, 12, 16))
    # On the SG the top edge is a distinct inclined ramp with two break lines.
    if family not in ("falcon", "dragon"):
        roof = []
        for distance, k, drop in (
            (0.049, 0.932, 0.005),
            (0.215, 0.896, 0.033),
            (0.436, 0.79, 0.104),
            (0.592, 0.703, 0.16),
        ):
            roof.append([(u, v, h - drop) for u, v, h in ring(distance, k)[:9]])
        lip.grid(roof, RAMP)
        trim(lip, roof[1], 0.008, (92, 97, 102))
        trim(lip, roof[2], 0.007, GAP)
    lip.finish(rig.root, "inlet lips")

    # Station strips transition from the angular intake to the round aft case.
    rows = [start, ring(0.066, 1.007), ring(0.206, 1.022)]
    endz = rig.Z + p.drop
    for u, k, wr, hr in (
        (0.143, 0.11, 1.037, 1.047),
        (0.227, 0.207, 1.088, 1.071),
        (0.356, 0.479, 1.153, 1.173),
        (0.514, 0.726, 1.166, 1.15),
        (0.711, 0.969, 1.079, 1.093),
        (0.858, 1.0, 1.031, 1.01),
        (1.0, 1.0, 0.975, 0.975),
    ):
        st = p.station + (p.tail - 0.052 - p.station) * u
        half = p.arm + (abs(x) - p.arm) * k
        center = z + (endz - z) * k
        row = []
        for j, (a, b) in enumerate(shape):
            phi = pi * 0.25 + j * tau / 32
            rx = p.width * a * (1 - k) + p.radius * cos(phi) * k
            rz = p.height * b * (1 - k) + p.radius * sin(phi) * k
            row.append((s * (half + rx * wr), rig.y(st), center + rz * hr))
        rows.append(row)
    case = Mesh()
    case.grid(rows, WHITE, loop=True)
    skin(case, rig.root, "engine case", s)
    turbine = Mesh()
    turbine.tube((0, 0, 0), (0, -0.042, 0), 0.161, GAP, 16, 0.101)
    hub = turbine.finish(rig.root, "turbine")
    hub.setPos(s * p.arm, y - 1.389, z)
    rig.fans.append(hub)
    nozzle(rig, x, rows[-1][0][1], rig.y(p.tail), endz, p.radius)
    seams = Mesh()
    for i in (2, 3, 4, 7):
        trim(seams, rows[i][21:] + rows[i][1:5], 0.006, (85, 94, 106))
    trim(seams, [row[28] for row in rows[1:6]], 0.006, (115, 126, 135))

    if family == "eagle":
        # Three planes of the prominent outboard wedge and a separated inner lip.
        a, b, c, d, e = start[32], start[29], start[24], rows[3][24], rows[3][32]
        ridge = (b[0] + s * 0.1, e[1], b[2] - 0.178)
        f = Mesh()
        for face in ((a, b, ridge, e), (b, c, d, ridge)):
            f.face(face, WHITE)
        skin(f, rig.root, "intake wedge", s)
        trim(seams, [b, ridge], 0.012, SEAL)
        trim(seams, [a, b, c], 0.016, (95, 104, 112))
        # Recessed joint at the base of the tilting outer panel.
        edge = rows[2]
        trim(seams, edge[25:32], 0.009, (63, 73, 81))
        trim(seams, [a, e], 0.015, (116, 126, 135))
        trim(seams, [c, d], 0.009, SEAL)
        splitter(seams, rows, s)
    elif family in ("falcon", "flanker", "felon"):
        rim = ring(0.033, 1.022)
        n = 13 if family == "falcon" else 9
        gap = 0.063 if family == "falcon" else 0.071
        plate = [(u, v + 0.125, h + gap) for u, v, h in rim[:n]]
        seams.grid([plate, [(u, v - 0.58, h + 0.01) for u, v, h in plate]], (109, 115, 120))
        trim(seams, plate, 0.012, LIP)
        if family == "falcon":
            for u, v, h in plate[3:11:3]:
                seams.face(
                    [
                        (u, v, h),
                        (u, v - 0.147, h),
                        (u, v - 0.159, h - gap - 0.022),
                        (u, v - 0.008, h - gap - 0.022),
                    ],
                    SEAL,
                )
    elif family == "leopard":
        splitter(seams, rows, s)
    seams.finish(rig.root, "intake panels")


def splitter(mesh, rows, s):
    front = [(x - s * 0.038, y + 0.124, z) for x, y, z in rows[0][8:17]]
    mesh.grid([front, [(x - s * 0.048, y - 0.908, z) for x, y, z in front]], (103, 113, 122))
    trim(mesh, front, 0.011, (151, 159, 161))
    for x, y, z in front[2:7:2]:
        mesh.tube((x, y - 0.391, z), (x + s * 0.084, y - 0.396, z), 0.021, SEAL, 8)


# Outline samples on the upper shoulder and leading-edge extension.
# station, outer edge, height of the outer lip, fullness above and below it
SHOULDERS = {
    "felon": (
        (0.144, 0.73, 0.027, 0.037, 0.051),
        (0.201, 0.862, 0.006, 0.132, 0.057),
        (0.249, 1.009, 0.035, 0.142, 0.059),
        (0.295, 1.249, 0.074, 0.144, 0.091),
        (0.313, 1.967, 0.133, 0.159, 0.08),
        (0.33, 2.366, 0.157, 0.193, 0.102),
        (0.383, 2.527, 0.172, 0.283, 0.196),
        (0.458, 2.887, 0.186, 0.303, 0.26),
        (0.547, 3.176, 0.119, 0.273, 0.294),
        (0.681, 2.346, 0.083, 0.245, 0.267),
        (0.776, 2.065, 0.035, 0.154, 0.205),
        (0.845, 1.791, 0.029, 0.097, 0.078),
    ),
    "eagle": (
        (0.319, 0.897, 0.356, 0.116, 0.137),
        (0.342, 1.402, 0.428, 0.134, 0.327),
        (0.378, 1.821, 0.442, 0.116, 0.445),
        (0.414, 2.012, 0.41, 0.116, 0.549),
        (0.461, 2.17, 0.301, 0.176, 0.737),
        (0.534, 2.126, 0.176, 0.247, 0.879),
        (0.646, 1.98, 0.118, 0.214, 0.832),
        (0.766, 1.742, 0.073, 0.147, 0.524),
        (0.852, 1.581, 0.014, 0.098, 0.261),
        (0.903, 1.375, -0.017, 0.079, 0.073),
    ),
    "hornet": (
        (0.188, 0.459, 0.037, 0.046, 0.027),
        (0.223, 0.756, 0.115, 0.077, 0.034),
        (0.248, 1.127, 0.165, 0.071, 0.044),
        (0.267, 1.443, 0.201, 0.08, 0.061),
        (0.303, 1.696, 0.222, 0.095, 0.05),
        (0.346, 1.815, 0.235, 0.126, 0.065),
        (0.39, 1.985, 0.233, 0.187, 0.128),
        (0.482, 2.176, 0.128, 0.172, 0.122),
        (0.565, 1.869, 0.081, 0.112, 0.093),
    ),
    "flanker": (
        (0.212, 0.497, 0.015, 0.091, 0.05),
        (0.243, 0.804, 0.048, 0.106, 0.048),
        (0.295, 1.513, 0.082, 0.135, 0.063),
        (0.328, 1.947, 0.096, 0.155, 0.071),
        (0.384, 2.315, 0.174, 0.177, 0.159),
        (0.474, 2.614, 0.187, 0.19, 0.173),
        (0.592, 2.573, 0.154, 0.213, 0.192),
        (0.74, 2.07, 0.134, 0.172, 0.179),
        (0.837, 1.846, 0.089, 0.083, 0.099),
    ),
}


def shoulder(rig, s, skin):
    shape = SHOULDERS[rig.family]
    rows = []
    for t, extent, z, top, down in shape:
        start = rig.body(t, 1.02, 1)[0] * 0.714
        if rig.family == "eagle":
            profile = (
                (0, 1.316),
                (0.357, 1.092),
                (0.673, 0.881),
                (0.876, 0.508),
                (0.965, -0.066),
                (1, -0.256),
                (0.988, -0.577),
                (0.929, -0.862),
                (0.767, -1.0),
                (0.378, -0.981),
                (0, -0.957),
                (0, 1.316),
            )
        else:
            profile = (
                (0, 1.018),
                (0.276, 0.963),
                (0.541, 0.763),
                (0.771, 0.421),
                (0.931, 0.132),
                (1.0, 0.014),
                (0.99, -0.104),
                (0.702, -0.834),
                (0.492, -1),
                (0.261, -0.77),
                (0, -0.341),
                (0, 1.018),
            )
        rows.append(
            [
                (
                    s * (start + (extent - start) * u),
                    rig.y(t),
                    rig.Z + z + h * (top if h > 0 else down),
                )
                for u, h in profile
            ]
        )
    skin(rig.loft(rows, shoulder=True), rig.root, "shoulder", s)
    trim(rig.m, [line[5] for line in rows[1:6]], 0.007, (128, 138, 144))
    if rig.family == "felon":
        # A distinct front panel instead of a flat strip all the way to the tip.
        trim(rig.m, [rows[6][j] for j in range(1, 7)], 0.012, (57, 72, 83))
        trim(rig.m, [rows[j][2] for j in range(3, 7)], 0.008, (63, 80, 89))
        for u in (0.22, 0.47, 0.74):
            a, b = rows[6][4], rows[7][4]
            x, y, z = (left + (right - left) * u for left, right in zip(a, b, strict=True))
            rig.m.tube((x, y, z), (x + s * 0.092, y - 0.086, z - 0.011), 0.012, (58, 68, 78), 8)
    if rig.family == "eagle":
        # Long conformal cheek, faired into the aircraft behind the lip.
        tank = []
        for t, arm, level, w, h in (
            (0.343, 1.704, 0.154, 0.041, 0.061),
            (0.365, 1.663, 0.082, 0.259, 0.224),
            (0.414, 1.593, -0.096, 0.462, 0.512),
            (0.482, 1.529, -0.149, 0.595, 0.669),
            (0.586, 1.46, -0.159, 0.606, 0.684),
            (0.694, 1.379, -0.117, 0.566, 0.554),
            (0.784, 1.326, -0.054, 0.368, 0.343),
            (0.854, 1.306, -0.081, 0.143, 0.12),
            (0.87, 1.286, -0.056, 0.059, 0.056),
        ):
            tank.append(
                [
                    (
                        s * (arm + w * cos(i * tau / 28)),
                        rig.y(t),
                        rig.Z + level + h * sin(i * tau / 28),
                    )
                    for i in range(29)
                ]
            )
        skin(rig.loft(tank), rig.root, "conformal fairing", s)
        for row in (tank[2], tank[5], tank[6]):
            trim(rig.m, row, 0.008, (68, 78, 88))
        trim(rig.m, [row[1] for row in tank], 0.009, (112, 119, 127))
        # Small cooling inlet on each outer cheek.
        x, y, z = tank[2][1]
        rig.m.tube((x, y + 0.24, z + 0.114), (x, y - 0.33, z + 0.114), 0.079, SEAL, 14, 0.114)
        rig.m.tube((x, y + 0.241, z + 0.114), (x, y + 0.265, z + 0.114), 0.067, GAP, 14, 0.06)
