"""Shared 737-800 and 737-8 body, flight controls and open main wheel wells. Metres, +Y nose, +Z up. Origin on ground beneath the cabin."""

from math import acos, atan2, copysign, cos, pi, sin, sqrt, tau

from panda3d.core import Vec3

from .design import BODY, HALF, HEIGHT, SPAN
from .joints import ALLOY, DARK, GLASS, METAL, TIRE, Hinge
from .max_tip import MAX_JOIN, advanced_tip
from .mesh import WHITE, Mesh
from .power import nacelle
from .wheels import bogie

# Station, half breadth, crown, keel. Extra stations around the windshield and radome.
STATIONS = [
    (-18.285, 0.12, 4.62, 3.81),
    (-17.1, 0.53, 4.95, 3.11),
    (-15.5, 0.97, 4.94, 2.54),
    (-13.2, 1.43, 4.93, 1.87),
    (-11.1, 1.74, 4.93, 1.46),
    (-8.9, 1.865, 4.93, 1.19),
    (-6, 1.88, 4.93, 1.045),
    (0, 1.88, 4.93, 1.01),
]
# Distance aft of radome tip, half breadth, crown and keel, calibrated from
# D6-58325-7 §2.2.6. Nose section curvature is interpolated between measurements.
PROFILE = [
    (0, 0.003, 2.405, 2.40),
    (0.027, 0.164, 2.559, 2.248),
    (0.094, 0.30, 2.703, 2.111),
    (0.215, 0.407, 2.82, 1.99),
    (0.36, 0.491, 2.91, 1.90),
    (0.58, 0.564, 3.04, 1.78),
    (0.9, 0.67, 3.20, 1.62),
    (1.22, 0.77, 3.38, 1.49),
    (1.55, 0.88, 3.67, 1.37),
    (1.83, 0.963, 3.86, 1.29),
    (2.12, 1.058, 4.045, 1.22),
    (2.5, 1.16, 4.24, 1.145),
    (2.85, 1.255, 4.375, 1.09),
    (3.25, 1.356, 4.48, 1.045),
    (3.75, 1.462, 4.56, 1.025),
    (4.25, 1.564, 4.64, 1.015),
    (5.2, 1.71, 4.755, 1.01),
    (6.4, 1.808, 4.866, 1.01),
    (7.5, 1.856, 4.916, 1.01),
    (9.0, 1.88, 4.93, 1.01),
]
STATIONS.extend((HALF - d, r, u, lower) for d, r, u, lower in reversed(PROFILE))


def shell(y, angle, side, extra=0):
    for a, b in zip(STATIONS, STATIONS[1:], strict=False):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            r, u, lower = (p + (q - p) * t for p, q in zip(a[1:], b[1:], strict=False))
            return (
                side * (r + extra) * sin(angle),
                y,
                (u + lower) / 2 + ((u - lower) / 2 + extra) * cos(angle),
            )
    raise ValueError(y)


NG_DOORS = (-12.36, 14.75)
NG_EXITS = (-0.61, 0.41)


def window_stations(side):
    # Centres are measured from the pressure shell origin. Leave a blank frame
    # at the entry doors and at both overwing escape hatches.
    for start, count, step in [(-11.47, 21, 0.505), (1.197, 23, 0.513)]:
        for i in range(count):
            y = start + i * step
            if side < 0 and 7.8 < y < 8.3:
                continue
            yield y


def window_height(y):
    return 3.36 + 0.065 * max(0, (-y - 9) / 2.5) ** 2


def ng_chart(y, z):
    # Map a horizontal waterline to the polar UV chart on the narrowing tail.
    high = shell(y, 0, 1)[2]
    low = shell(y, pi, 1)[2]
    return acos(max(-1, min(1, (2 * z - high - low) / (high - low)))) / pi


def cabin_glazing(root):
    if not root.find("**/NG cabin glass").isEmpty():
        return
    trim, glass = Mesh(), Mesh()
    for side in (-1, 1):
        for y in window_stations(side):
            center = window_height(y)

            def rim(w, h, offset, side=side, y=y, center=center):
                points = []
                for i in range(33):
                    a = i * pi / 16
                    u, v = cos(a), sin(a)
                    station = y + w * copysign(abs(u) ** 0.70, u)
                    z = center + h * copysign(abs(v) ** 0.70, v)
                    x = shell(station, pi * ng_chart(station, z), side)[0]
                    points.append((x + side * offset, station, z))
                return points

            trim.grid(
                [rim(0.148, 0.208, 0.0015), rim(0.137, 0.197, 0.008)], (182, 194, 204), loop=True
            )
            inside = rim(0.119, 0.179, 0.004)
            trim.grid([rim(0.137, 0.197, 0.008), inside], DARK, loop=True)
            mid = rim(0.089, 0.135, 0.005)
            glass.grid([inside, mid], GLASS, loop=True)
            p = rim(0, 0, 0.006)[0]
            for a, b in zip(mid, mid[1:], strict=False):
                glass.face([p, a, b], GLASS, normal=(side, 0, 0))
    trim.finish(root, "NG window frames")
    glass.finish(root, "NG cabin glass", kind=7)


def windscreen(body, root, m, side):
    """Close the opening in the loft with six inset panes and a continuous fairing.

    The perimeter follows the same vertices as the 0.9 m and 3.75 m stations.
    Traverse from the lower centre post outboard, then back across the crown.
    """
    lower = [(0, 1.215, 3.412), (0.691, 1.716, 3.341), (0.959, 2.166, 3.202), (1.13, 2.957, 3.493)]
    upper = [(0, 1.831, 3.870), (0.715, 2.161, 3.760), (0.885, 2.435, 3.716), (1.034, 2.801, 3.704)]

    def xyz(p):
        x, d, z = p
        return Vec3(x * side, HALF - d, z)

    low, high = ([xyz(p) for p in line] for line in (lower, upper))

    def lerp(a, b, t):
        return a * (1 - t) + b * t

    angles = [pi * i / 56 for i in range(29)]
    boundary = [(0.9, a) for a in angles]
    boundary.extend((d, pi / 2) for d, *_ in PROFILE if 0.9 < d < 3.75)
    boundary.extend((3.75, a) for a in reversed(angles))
    # Indices at the three lower rail joints and the three upper ones.
    keys = [
        (0, low[0]),
        (17, low[1]),
        (30, low[2]),
        (40, low[3]),
        (46, high[3]),
        (51, high[2]),
        (55, high[1]),
        (len(boundary) - 1, high[0]),
    ]
    edge = []
    for (a, p), (b, q) in zip(keys, keys[1:], strict=False):
        edge.extend(lerp(p, q, (j - a) / (b - a)) for j in range(a, b))
    edge.append(high[0])
    rows, uvs = [], []
    for j in range(9):
        t = j / 8
        row, uv = [], []
        for point, (d, angle) in zip(edge, boundary, strict=True):
            # Interpolate in the hull's coordinates so the transition stays convex.
            y = point.y * (1 - t) + (HALF - d) * t
            y0 = point.y
            centre = shell(y0, pi / 2, side)
            a0 = atan2(
                abs(point.x / centre[0]),
                (point.z - centre[2]) / (shell(y0, 0, side)[2] - centre[2]),
            )
            a = a0 * (1 - t) + angle * t
            offset = point - Vec3(*shell(y0, a0, side))
            row.append(Vec3(*shell(y, a, side)) + offset * ((1 - t) ** 1.4 * (1 + 0.85 * t)))
            uv.append((0.5 + side * y / (2 * HALF), 1 - a / pi))
        rows.append(row)
        uvs.append(uv)
    # Relax the intermediate control rings without moving any rim or loft seam.
    for _ in range(14):
        out = [r.copy() for r in rows]
        for j in range(1, len(rows) - 1):
            for i in range(1, len(edge) - 1):
                out[j][i] = (
                    rows[j][i] * 0.35
                    + (rows[j][i - 1] + rows[j][i + 1]) * 0.20
                    + (rows[j - 1][i] + rows[j + 1][i]) * 0.125
                )
        rows = out
    # Share the glass perimeter samples so the skin meets the posts without T joints.
    body.grid(rows, WHITE, uvs)
    for i in range(3):
        pts = [low[i], low[i + 1], high[i + 1], high[i]]

        # Each pane is bounded by a painted post, a rubber seal and a recessed lip.
        def inset(u, v, pts=pts):
            return [
                lerp(lerp(pts[0], pts[1], a), lerp(pts[3], pts[2], a), b)
                for a, b in [(u, v), (1 - u, v), (1 - u, 1 - v), (u, 1 - v)]
            ]

        u = [0.037, 0.066, 0.048][i]
        rim = inset(u, 0.049)
        pane = [v - Vec3(0.005 * side, 0.007, 0.006) for v in inset(u * 1.44, 0.082)]
        glass = Mesh()
        glass.face(pane, GLASS)
        glass.finish(root, "windscreen", kind=7)
        for k in range(4):
            segments = ([1, 17, 1, len(boundary) - 1 - 55], [1, 13, 1, 4], [1, 10, 6, 5])[i][k]
            for j in range(segments):
                a, b = j / segments, (j + 1) / segments
                m.face(
                    [
                        lerp(pts[k - 1], pts[k], a),
                        lerp(pts[k - 1], pts[k], b),
                        lerp(rim[k - 1], rim[k], b),
                        lerp(rim[k - 1], rim[k], a),
                    ],
                    BODY,
                )
            m.face([rim[k - 1], rim[k], pane[k], pane[k - 1]], DARK)
            m.tube(rim[k - 1], rim[k], 0.006, METAL, 6)
        if i == 0:
            a, b = pane[:2]
            up = Vec3(0.004 * side, 0.010, 0.010)
            pivot = lerp(a, b, 0.22) + Vec3(0, 0.012, -0.012)
            arm = lerp(a, b, 0.62) + up * 1.7
            m.tube(pivot, arm, 0.010, TIRE, 8)
            m.tube(arm - (b - a) * 0.35, arm + (b - a) * 0.27, 0.012, TIRE, 8)
            m.tube(pivot, pivot + up, 0.023, DARK, 9)


def cabin(root, m):
    for side in [-1, 1]:
        body = Mesh()
        rows, uv = [], []
        stations = sorted({p[0] for p in STATIONS} | {-0.855, 0.805, 15.03, 16.85})
        for y in stations:
            rows.append([shell(y, pi * i / 56, side) for i in range(57)])
            uv.append([(0.5 + side * y / (2 * HALF), 1 - i / 56) for i in range(57)])
        rear = stations.index(HALF - 3.75)
        front = stations.index(HALF - 0.9)
        # Apertures cut into the pressure shell. The rims and bulkheads below
        # cover the cut edges but never cross the path of the wheels.
        for start, end, first in ((0, rear, 0), (rear, front, 28)):
            for j in range(start, end):
                y = (stations[j] + stations[j + 1]) * 0.5
                spans = [(first, 57)]
                if -0.855 < y < 0.805:
                    spans = [(first, 32), (51, 57)]
                elif 15.03 < y < 16.85:
                    spans = [(first, 53)]
                for a, b in spans:
                    body.grid(
                        [p[a:b] for p in rows[j : j + 2]], WHITE, [p[a:b] for p in uv[j : j + 2]]
                    )
        body.grid(rows[front:], WHITE, uv[front:])
        windscreen(body, root, m, side)
        body.finish(root, "pressure hull").setTag("side", str(side))
        for i in range(36):
            m.tube(
                shell(HALF - 0.9, pi * i / 36, side, 0.002),
                shell(HALF - 0.9, pi * (i + 1) / 36, side, 0.002),
                0.007,
                METAL,
                5,
            )
    m.tube((0, -17.92, 4.27), (0, -18.325, 4.29), 0.375, METAL, 24, 0.23)
    m.tube((0, -18.33, 4.29), (0, -18.36, 4.29), 0.17, TIRE, 24)
    for y in (-8.9, -2.1, 5.5, 10.8):
        m.face([(0, y, 4.92), (0, y - 0.21, 4.92), (0, y - 0.35, 5.23), (0, y - 0.21, 5.23)], BODY)
    for z in (1.0, 4.96):
        m.tube((0, 2, z - 0.045), (0, 2, z + 0.045), 0.108, (237, 43, 32), 12)


def engine(root, m, x):
    """-7B nacelle with a round 61-inch fan inside a flattened lower cowl."""
    z = 1.385

    def ring(y, r, flat=1):
        points = []
        for i in range(81):
            a = i * tau / 80
            h = sin(a)
            # Only the outer barrel is flattened. Blend to circular at the throat.
            floor = -0.875
            h = h * (1 - flat) + flat * (0.92 * (h + floor + sqrt((h - floor) ** 2 + 0.005)) * 0.5)
            points.append((x + r * cos(a), y, z + r * h))
        return points

    profile = [
        (1.31, 0.827, 0.55),
        (1.54, 0.899, 0.61),
        (2.22, 1.045, 0.83),
        (2.78, 1.147, 0.96),
        (3.28, 1.19, 1),
        (3.88, 1.214, 1),
        (4.58, 1.204, 1),
        (4.91, 1.18, 1),
        (5.137, 1.15, 1),
        (5.23, 1.121, 1),
        (5.304, 1.066, 0.92),
        (5.35, 1.003, 0.86),
        (5.367, 0.951, 0.77),
        (5.35, 0.903, 0.64),
        (5.304, 0.866, 0.46),
        (5.21, 0.841, 0.28),
        (5.03, 0.818, 0.12),
        (4.78, 0.793, 0.03),
        (4.47, 0.778, 0),
        (4.27, 0.772, 0),
    ]
    for a, b, col in [
        (0, 1, METAL),
        (1, 8, BODY),
        (8, 15, (183, 195, 204)),
        (15, 16, DARK),
        (16, 18, (39, 47, 54)),
        (18, 19, TIRE),
    ]:
        m.grid([ring(*p) for p in profile[a : b + 1]], col, loop=True)
    for idx in (2, 4, 6, 8):
        y, r, f = profile[idx]
        m.grid(
            [ring(y - 0.009, r + 0.004, f), ring(y + 0.009, r + 0.004, f)],
            (128, 141, 152),
            loop=True,
        )
    # Dark, recessed bypass duct and concentric exhaust nozzle.
    m.grid(
        [ring(1.31, 0.827, 0.55), ring(1.334, 0.789, 0.5), ring(1.94, 0.786, 0.3)], DARK, loop=True
    )
    m.tube((x, 1.93, z), (x, 1.98, z), 0.82, TIRE, 48)
    for y1, y2, r1, r2, color in [
        (-0.33, 0.16, 0.054, 0.38, DARK),
        (0.11, 0.19, 0.5, 0.53, METAL),
        (0.19, 0.82, 0.53, 0.668, (106, 106, 101)),
        (0.82, 1.16, 0.668, 0.714, ALLOY),
        (1.16, 1.99, 0.714, 0.713, DARK),
    ]:
        m.tube((x, y1, z), (x, y2, z), r1, color, 56, r2, caps=False)
    m.tube((x, 0.16, z), (x, 0.17, z), 0.5, TIRE, 48)
    m.tube((x, 4.25, z), (x, 4.28, z), 0.777, (10, 14, 19), 64)
    # Streamlined pylon with an upper spine and radiused cheeks.
    spine = []
    for y, b, t, r in [
        (-0.92, 1.84, 1.96, 0.036),
        (0.45, 1.79, 2.3, 0.204),
        (1.94, 1.85, 2.715, 0.304),
        (2.98, 2.236, 2.758, 0.267),
        (4.08, 2.32, 2.588, 0.178),
        (4.83, 2.32, 2.467, 0.054),
    ]:
        spine.append(
            [
                (x + r * u, y, b + v * (t - b))
                for u, v in [
                    (-0.59, 0),
                    (-1, 0.28),
                    (-0.95, 0.85),
                    (-0.55, 1),
                    (0.55, 1),
                    (0.95, 0.85),
                    (1, 0.28),
                    (0.59, 0),
                    (-0.59, 0),
                ]
            ]
        )
    m.grid(spine, BODY, loop=True)
    for row in [spine[0], spine[-1]]:
        for i in range(1, 7):
            m.face([row[0], row[i], row[i + 1]], ALLOY)
    # Inboard strake and fan cowl catches.
    s = -1 if x > 0 else 1
    m.face(
        [
            (x + s * a, y, h)
            for a, y, h in [
                (1.03, 4.65, 1.91),
                (1.32, 4.0, 2.07),
                (1.32, 3.63, 2.08),
                (1.075, 3.39, 1.93),
            ]
        ],
        BODY,
    )
    for j in range(20):
        a = j * tau / 20
        m.tube(
            (x + 0.80 * cos(a), 4.83, z + 0.80 * sin(a)),
            (x + 0.81 * cos(a), 5.025, z + 0.81 * sin(a)),
            0.005,
            DARK,
            5,
        )
    fan = Mesh()
    for i in range(24):
        rows = []
        for j in range(8):
            k = j / 7
            rad = 0.18 + 0.594 * k
            angle = i * tau / 24 + 0.31 * k - 0.16 * k * k
            row = []
            for c in (0, 0.08, 0.33, 0.66, 1):
                a = angle + c * (0.285 - 0.075 * k)
                row.append(
                    (
                        rad * cos(a),
                        0.036 - 0.154 * c + 0.048 * sin(c * pi) + 0.045 * k * k,
                        rad * sin(a),
                    )
                )
            rows.append(row)
        fan.grid([r[1:] for r in rows], (57, 66, 75))
        fan.grid([r[:2] for r in rows], (114, 127, 137))
    fan.tube((0, -0.03, 0), (0, 0.37, 0), 0.222, (18, 24, 30), 48, 0.037)
    node = fan.finish(root, "CFM56 fan")
    node.setPos(x, 4.46, z)
    return node


def wells(root):
    # Circular main wheel apertures and wing/body fillets surround the hub faces.
    m = Mesh()
    doors = []
    for s in (-1, 1):

        def ring(r, z, s=s):
            return [
                (s * (1.34 + r * cos(i * tau / 64)), -0.025 + r * sin(i * tau / 64), z)
                for i in range(65)
            ]

        m.grid([ring(0.583, 1.96), ring(0.583, 0.926), ring(0.606, 0.916)], TIRE, loop=True)
        m.tube((s * 1.34, -0.025, 1.93), (s * 1.34, -0.025, 1.95), 0.585, DARK, 48)
        m.grid([ring(0.606, 0.916), ring(0.638, 0.923), ring(0.656, 0.94)], METAL, loop=True)
        square = []
        for i in range(65):
            a = i * tau / 64
            dx, dy = cos(a), sin(a)
            k = 0.83 / max(abs(dx), abs(dy))
            square.append(
                (s * (1.34 + k * dx), -0.025 + k * dy, 1.05 + 0.15 * max(k * dx / 0.83, 0))
            )
        m.grid([ring(0.656, 0.94), square], ALLOY, loop=True)
        for sign in (-1, 1):
            y = -0.025 + sign * 0.83
            m.grid(
                [
                    [(s * x, y + sign * dy, h) for x, h in profile]
                    for dy, profile in [
                        (
                            0,
                            [
                                (0.51, 1.05),
                                (1.34, 1.05),
                                (2.17, 1.20),
                                (2.49, 1.30),
                                (2.70, 1.52),
                                (2.81, 1.98),
                            ],
                        ),
                        (
                            0.46,
                            [
                                (0.51, 1.052),
                                (1.34, 1.077),
                                (2.13, 1.23),
                                (2.43, 1.36),
                                (2.62, 1.56),
                                (2.74, 2.0),
                            ],
                        ),
                        (
                            1.35,
                            [
                                (0.51, 1.09),
                                (1.34, 1.23),
                                (2.04, 1.46),
                                (2.25, 1.59),
                                (2.36, 1.78),
                                (2.4, 1.99),
                            ],
                        ),
                        (
                            3.5,
                            [
                                (0.51, 1.1),
                                (1.25, 1.43),
                                (1.64, 1.86),
                                (1.67, 1.99),
                                (1.68, 2.15),
                                (1.68, 2.38),
                            ],
                        ),
                    ]
                ],
                ALLOY,
            )
        # Inner wheel well ceiling and ribs.
        for i in range(-2, 3):
            m.box((s * 1.34, -0.025 + i * 0.16, 1.90), (0.89, 0.026, 0.07), METAL)
        for z in (1.06, 1.13):
            m.grid([ring(0.577, z), ring(0.575, z + 0.024)], METAL, loop=True)
        # Hinged strut recess, kept inside the fillet even at full extension.
        m.grid(
            [
                [(s * x, y, h) for x, h in [(2.17, 1.20), (2.49, 1.30), (2.70, 1.52), (2.81, 1.98)]]
                for y in (-0.855, 0.805)
            ],
            ALLOY,
        )
        # Independent doors follow their own hinge, never turn with the nose wheels.
        rail = 0.322 * s

        def base(y):
            return 1.04 + 0.036 * (y - 15.03)

        hinge = Hinge(
            root, "nose door hinge", (rail, 15.03, base(15.03)), (rail, 16.87, base(16.87))
        )
        door = Mesh()
        panel = [
            (rail, 15.94 + s * y, base(15.94 + s * y) - depth)
            for y, depth in [(-0.91, 0.32), (0.91, 0.32), (0.91, 0), (-0.91, 0)]
        ]
        door.face(panel, WHITE)
        door.finish(hinge.content, "nose doors")
        lining = Mesh()
        lining.face([(x - s * 0.008, y, z) for x, y, z in panel], METAL)
        for j in range(5):
            y = 15.18 + 0.38 * j
            lining.tube(
                (rail - 0.014 * s, y, base(y) - 0.30),
                (rail - 0.014 * s, y, base(y) - 0.016),
                0.008,
                ALLOY,
                6,
            )
        lining.finish(hinge.content, "door reinforcement")
        doors.append(hinge)
        seams = sorted({15.03, 16.85} | {y for y, *_ in STATIONS if 15.03 < y < 16.85})
        m.grid([[shell(y, 52 * pi / 56, s), (rail, y, base(y))] for y in seams], BODY)
        m.tube((rail, 15.03, base(15.03)), (rail, 16.85, base(16.85)), 0.012, DARK, 8)
        m.face(
            [
                (rail, y, base(y) + h)
                for y, h in [(15.03, 0), (16.85, 0), (16.85, 0.89), (15.03, 0.89)]
            ],
            ALLOY,
        )
    for y in (15.03, 16.85):
        m.face(
            [
                (x, y, base(y) + h)
                for x, h in [(-0.322, 0), (0.322, 0), (0.322, 0.89), (-0.322, 0.89)]
            ],
            DARK,
        )
    m.face(
        [
            (x, y, base(y) + 0.88)
            for x, y in [(-0.322, 15.03), (0.322, 15.03), (0.322, 16.85), (-0.322, 16.85)]
        ],
        TIRE,
    )
    m.finish(root, "wheel well rims and wing fillets")
    return doors


def fin(root, height=HEIGHT):
    pivot = Hinge(root, "rudder", (0, -15.24, 5), (0, -17.76, height))
    for s in (-1, 1):
        for rudder in (False, True):
            mesh, rows, uv = Mesh(), [], []
            for z, le, te, r in [
                (4.61, -8.3, -16.9, 0.34),
                (4.94, -9.1, -17.05, 0.33),
                (6.6, -11.65, -17.31, 0.30),
                (7.0, -12.42, -17.43, 0.29),
                (7.5, -12.97, -17.56, 0.27),
                (height - 0.17, -16.93, -18.86, 0.112),
                (height, -17.15, -18.9, 0.080),
            ]:
                hinge = -15.24 - 2.52 * (z - 5) / (height - 5)
                line = (
                    [(hinge - 0.016, 0.72), (te, 0.07)]
                    if rudder
                    else [
                        (le, 0),
                        (le + (hinge - le) * 0.06, 0.65),
                        (le + (hinge - le) * 0.27, 1),
                        (hinge, 0.73),
                    ]
                )
                rows.append([(s * r * w, y, z) for y, w in line])
                uv.append([(0.5 + s * (y + 15.45) / 9.2, (z - 5) / (height - 5)) for y, w in line])
            mesh.grid(rows, WHITE, uv)
            mesh.finish(pivot.content if rudder else root, "vertical fin").setTag("side", str(s))
            if not rudder:
                trim = Mesh()
                for a, b in zip(rows[2:], rows[3:], strict=False):
                    trim.tube(a[0], (b[0][0], b[0][1], b[0][2] - 0.03), 0.035, BODY, 6)
                trim.finish(root, "fin leading edge")
    return pivot


def plan(x, tail):
    if tail:
        return -13.18 - 0.69 * x, -16.92 - 0.392 * x, 4.26 + 0.146 * x, 0.23 - 0.021 * x
    return (
        6.15 - 0.659 * min(x, 5.7) - 0.514 * max(0, x - 5.7),
        -1.69 - 0.292 * max(0, x - 5.7),
        1.89 + 0.091 * x,
        0.44 - 0.020 * x,
    )


def foil(x, t, side, tail=False, face=1):
    front, back, z, r = plan(x, tail)
    h = r * (3.25 * sqrt(t) * (1 - t) * 0.79 + 0.035)
    return (side * x, front + (back - front) * t, z + face * h + 0.14 * (1 - t))


def panel(parent, side, tail, start, end, a, b, name, color, moving=False):
    def at(x, t, f=1):
        return foil(x, t, side, tail, f)

    h = None
    if moving:
        pivot = b if name == "leading edge" else a
        h = Hinge(parent, name, at(start, pivot, 0), at(end, pivot, 0))
        parent = h.content
    m = Mesh()
    for f in (-1, 1):
        m.grid(
            [[at(x, a + (b - a) * (i / 14) ** 1.5, f) for i in range(15)] for x in (start, end)],
            color,
        )
    for x in (start, end):
        for i in range(10):
            lo, hi = a + (b - a) * i / 10, a + (b - a) * (i + 1) / 10
            m.face([at(x, lo), at(x, hi), at(x, hi, -1), at(x, lo, -1)], METAL)
    for t in (a, b):
        m.face([at(start, t), at(end, t), at(end, t, -1), at(start, t, -1)], METAL)
    m.finish(parent, name)
    return h


class Wing:
    def __init__(self, rig, s, m):
        root = rig.root
        self.side = s
        self.trim = Hinge(root, "stabilizer", (0, -14.4, 4.6), (1, -14.4, 4.6))
        panel(self.trim.content, s, True, 0.35, 7.175, 0, 0.70, "horizontal stabilizer", ALLOY)
        self.elevator = panel(
            self.trim.content, s, True, 0.35, 7.175, 0.707, 1, "elevator", BODY, True
        )
        self.slats, self.flaps, self.spoilers = [], [], []
        tip = MAX_JOIN if rig.spec["tip"] == "split" else 16.8
        cuts = [1.43, 3.45, 5.7, 8.35, 11.05, 13.65, tip]
        for a, b in zip(cuts, cuts[1:], strict=False):
            self.slats.append(
                panel(root, s, False, a, b - 0.012, 0, 0.13, "leading edge", ALLOY, True)
            )
        for a, b in [(1.33, 5.7), (5.7, 12.95), (12.95, tip)]:
            panel(root, s, False, a, b, 0.13, 0.727, "wing box", (193, 202, 213))
            if b <= 12.95:
                f = panel(root, s, False, a, b - 0.015, 0.732, 0.89, "main flap", ALLOY, True)
                aft = panel(f.content, s, False, a, b - 0.015, 0.895, 1, "aft flap", BODY, True)
                self.flaps.append((f, aft))
            else:
                self.aileron = panel(root, s, False, a, b, 0.735, 1, "aileron", BODY, True)
            for t in (0.13, 0.39, 0.71):
                m.tube(foil(a, t, s), foil(b, t, s), 0.009, METAL, 5)
        for i in range(4):
            a, b = 5.75 + 1.78 * i, 5.75 + 1.78 * i + 1.74

            def p(x, t):
                return Vec3(*foil(x, t, s)) + Vec3(0, 0, 0.015)

            h = Hinge(root, "flight spoiler", p(a, 0.516), p(b, 0.516))
            M = Mesh()
            M.face([p(a, 0.516), p(b, 0.516), p(b, 0.719), p(a, 0.719)], (185, 195, 207))
            M.finish(h.content, "spoiler")
            self.spoilers.append(h)
        for a in (3.7, 6.8, 9.53, 12.6):
            _, y, _, _ = plan(a, False)
            fairing = Mesh()
            arm = self.flaps[0 if a < 5 else 1][0]
            p = foil(a, 0.76, s, False, -1)
            z0 = p[2] - 0.129
            fairing.tube((a * s, p[1], z0), (a * s, y + 0.14, z0), 0.149, ALLOY, 18, 0.141)
            fairing.tube(
                (a * s, y + 0.14, z0), (a * s, y - 0.95, z0 + 0.026), 0.141, ALLOY, 18, 0.031
            )
            fairing.finish(arm.content, "flap track fairing")
            m.tube((a * s, p[1] + 0.8, z0), (a * s, p[1], z0), 0.032, ALLOY, 14, 0.155)
        if rig.spec["tip"] == "split":
            advanced_tip(rig, s, foil)
            return
        # Continuous rising, swept winglet. White inside and out on the reference.
        rows = []
        for x, y, z, c in [
            (16.8, -3.31, 3.45, 1.62),
            (17.14, -3.49, 3.52, 1.45),
            (17.37, -3.72, 3.71, 1.31),
            (17.50, -3.98, 3.95, 1.24),
            (SPAN - 0.08, -5.74, 6.14, 0.52),
            (SPAN - 0.042, -5.85, 6.24, 0.415),
        ]:
            rows.append(
                [
                    (s * (x + dx), y - c * t, z + dz)
                    for dx, t, dz in [
                        (0, 0, 0),
                        (0.042, 0.13, -0.04),
                        (0.019, 1, -0.01),
                        (-0.019, 1, 0.01),
                        (-0.042, 0.13, 0.04),
                        (0, 0, 0),
                    ]
                ]
            )
        tip = Mesh()
        tip.grid(
            rows,
            WHITE,
            [[(u, v) for u in (0, 0.13, 1, 1, 0.13, 0)] for v in (0, 0.03, 0.1, 0.19, 0.96, 1)],
            loop=True,
        )
        tip.finish(root, "winglet")
        for a, b in zip(rows, rows[1:], strict=False):
            m.tube(a[0], b[0], 0.022, METAL, 6)
        m.tube(rows[0][0], rows[1][0], 0.072, (247, 41, 29) if s < 0 else (5, 241, 180), 8)

    def animate(self, f):
        s = self.side
        self.trim.set(-f.trim)
        self.elevator.set(-s * f.elevator * (23 if f.elevator > 0 else 18))
        ail, sp = f.surfaces(s)
        self.aileron.set(-s * ail)
        for h in self.spoilers:
            h.set(-s * sp)
        for i, h in enumerate(self.slats):
            k = (
                min(f.flaps, 1)
                if i < 2
                else 0.58 * min(f.flaps, 1) + 0.42 * min(1, max(0, (f.flaps - 5) / 3))
            )
            h.set(-s * k * 22, (0, 0.19 * k, -0.09 * k))
        ratio = (f.flaps / 40) ** 0.66
        for h, aft in self.flaps:
            h.set(s * f.flaps * 0.78, (0, -0.47 * ratio, -0.15 * ratio))
            aft.set(s * f.flaps * 0.3, (0, -0.16 * ratio, -0.045 * ratio))


class Narrowbody:
    def __init__(self, root, spec):
        self.root = root
        self.spec = spec
        self.S = spec["span"] * 0.5
        self.wide = self.double = False
        self.details = m = Mesh()
        cabin(self.root, m)
        self.fin = fin(self.root, spec["height"])
        self.wings = [Wing(self, s, m) for s in (-1, 1)]
        self.fans = []
        for side in (-1, 1):
            x = spec["station"]
            if spec["engine"] == "LEAP-1B":
                front, _, height, _ = plan(x, False)
                nacelle(self, side * x, front, height)
            else:
                mount = self.root.attachNewNode("CFM56-7B")
                pod = Mesh()
                self.fans.append(engine(mount, pod, 4.76 * side))
                pod.finish(mount, "nacelle").setTag("engine", spec["engine"])
                self.engine_pos = (x, HALF - spec["inlet"], spec["axis"])
                mount.setPos(side * (x - 4.76), self.engine_pos[1] - 5.367, 0)
        self.gear = []
        self.nose, self.axles = bogie(self.root, 0, HALF - 4.09, 1.53, 0.365, 1, True)
        for s in (-1, 1):
            joint, rolls = bogie(self.root, s * 2.86, -0.025, 1.69, 0.56, 1, True)
            self.gear.append(joint)
            self.axles.extend(rolls)
        self.doors = wells(self.root)
        m.finish(self.root, "fixed details")
        self.rotation = 0

    def update(self, f):
        self.fin.set(f.rudder * 27)
        for w in self.wings:
            w.animate(f)
        u = 1 - f.gear
        for s, g, door in zip((-1, 1), self.gear, self.doors, strict=True):
            g.setR(s * u * 90)
            g.setX(s * (2.86 - 0.39 * u))
            g.setZ(1.69 - 0.246 * u)
            door.set(s * 90 * max(0, (u - 0.82) / 0.18))
        self.nose.setP(90 * min(1, u / 0.80))
        self.nose.setH(-f.rudder * 26 if not f.airborne and u == 0 else 0)
        # Keep the folded tyre inside the forward bulkhead as the leg swings up.
        self.nose.setY(HALF - 4.09 - 0.39 * min(1, u / 0.8) ** 2)
        self.nose.setZ(1.53 + 0.035 * u)
