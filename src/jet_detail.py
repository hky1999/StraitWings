"""Visible shapes for the display fleet. Measurements here are drawing proportions,
in aircraft coordinates, not engineering or performance data.
"""

from math import asin, cos, pi, sin, tau

from panda3d.core import TransparencyAttrib

from .mesh import Mesh

# t, half breadth, upper and lower radii, offset. t runs from nose to tail.
# The J-20 has a long chine and a nearly level spine. The shorter J-35
# has an earlier break at the cheek and a taller fairing behind the glass.
FOREBODIES = {
    "mighty": (
        (0, 0.012, 0.012, 0.012, -0.135),
        (0.009, 0.118, 0.092, 0.074, -0.136),
        (0.025, 0.245, 0.196, 0.165, -0.124),
        (0.057, 0.431, 0.364, 0.293, -0.082),
        (0.095, 0.578, 0.481, 0.407, -0.035),
        (0.122, 0.627, 0.530, 0.469, -0.016),
        (0.161, 0.663, 0.57, 0.536, 0.001),
        (0.194, 0.691, 0.591, 0.592, 0.009),
        (0.236, 0.74, 0.619, 0.631, 0.012),
        (0.278, 0.813, 0.711, 0.648, 0),
        (0.321, 0.924, 0.812, 0.681, 0),
        (0.41, 1.117, 0.826, 0.701, 0),
        (0.509, 1.26, 0.779, 0.707, 0),
        (0.636, 1.28, 0.693, 0.647, 0),
        (0.761, 1.20, 0.547, 0.581, 0.012),
        (0.844, 0.961, 0.429, 0.481, 0.03),
        (0.89, 0.455, 0.303, 0.326, 0.039),
        (0.919, 0.212, 0.221, 0.199, 0.043),
        (0.941, 0.208, 0.198, 0.142, 0.052),
        (0.966, 0.063, 0.09, 0.055, 0.05),
    ),
    "gyrfalcon": (
        (0, 0.014, 0.014, 0.014, -0.27),
        (0.008, 0.125, 0.095, 0.07, -0.25),
        (0.024, 0.263, 0.215, 0.168, -0.219),
        (0.05, 0.43, 0.381, 0.309, -0.167),
        (0.089, 0.568, 0.557, 0.447, -0.10),
        (0.128, 0.638, 0.638, 0.542, -0.051),
        (0.168, 0.702, 0.666, 0.615, -0.021),
        (0.204, 0.735, 0.672, 0.672, -0.008),
        (0.253, 0.787, 0.724, 0.731, 0),
        (0.30, 0.864, 0.868, 0.76, 0.006),
        (0.352, 1.063, 0.947, 0.782, 0.018),
        (0.416, 1.218, 0.926, 0.789, 0),
        (0.55, 1.306, 0.776, 0.755, 0),
        (0.66, 1.312, 0.658, 0.68, 0),
        (0.766, 1.133, 0.567, 0.618, 0),
        (0.85, 0.85, 0.435, 0.491, 0.011),
        (0.909, 0.179, 0.271, 0.247, 0.024),
        (0.952, 0.118, 0.126, 0.117, 0.024),
        (0.969, 0.029, 0.027, 0.035, 0.037),
    ),
}

SHADE = (37, 42, 48)
RECESS = (15, 19, 23)
ALLOY = (122, 126, 130)


def trim(mesh, points, size, tint):
    for a, b in zip(points, points[1:], strict=False):
        mesh.tube(a, b, size, tint, 6, caps=False)


def optical_window(rig):
    # Small, glazed, faceted housing that follows the keel directly.
    mighty = rig.family == "mighty"
    t = 0.113 if mighty else 0.143
    size = 0.97 if mighty else 0.78

    def panel(row):
        v, w, drop = row
        a = t + v * size
        z = rig.body(a, pi, 1)[2]
        return [(-w * size, rig.y(a), z - drop * size), (w * size, rig.y(a), z - drop * size)]

    mesh = Mesh()
    rows = [
        panel(p)
        for p in [
            (-0.018, 0.094, -0.075),
            (-0.009, 0.153, 0.087),
            (0.005, 0.123, 0.19),
            (0.016, 0.109, 0.118),
            (0.022, 0.071, -0.045),
        ]
    ]
    for i in range(len(rows) - 1):
        mesh.face(
            [*rows[i], *reversed(rows[i + 1])],
            ((60, 75, 84), (34, 59, 67), (52, 59, 64), (85, 93, 99))[i],
        )
    for side in (0, 1):
        pp = [r[side] for r in rows]
        trim(mesh, pp, 0.011, ALLOY)
        for i in range(1, len(pp) - 1):
            mesh.face([pp[0], pp[i], pp[i + 1]], (41, 53, 62))
    for row in rows[1:-1]:
        trim(mesh, row, 0.009, ALLOY)
    mesh.finish(rig.root, "chin glazing")


def cockpit(rig):
    # Fit both rails to the real loft at each station instead of intersecting
    # a separate ellipsoid with the nose. Preserve one/two-seat framing.
    a, b = rig.spec["canopy"]
    twin = rig.spec["seats"] == 2
    family = rig.family
    if family == "mighty":
        a, b = 0.155, 0.296
    elif family == "gyrfalcon":
        a, b = (0.154, 0.316) if rig.navy else (0.147, 0.315)
    elif family == "dragon":
        a, b = 0.17, 0.354
    xscale, crown, peak = {
        "mighty": (0.491, 0.588, 0.44),
        "gyrfalcon": (0.466, 0.548, 0.499),
        "falcon": (0.49, 0.657, 0.385),
        "eagle": (0.515, 0.63, 0.431),
        "flanker": (0.499, 0.597, 0.408),
        "leopard": (0.479, 0.622, 0.458),
        "hornet": (0.456, 0.576, 0.40),
        "dragon": (0.47, 0.609, 0.435),
    }.get(family, (0.473, 0.57, 0.415))
    frames, glass, interior = Mesh(), Mesh(), Mesh()
    rails = []
    for i in range(49):
        u = i / 48
        station = a + (b - a) * u
        width = xscale * (0.06 + 0.94 * sin(pi * u) ** (0.40 if twin else 0.488))
        width = min(width, rig.body(station, pi / 2, 1)[0] * 0.842)
        angle = asin(min(1, (width / rig.body(station, pi / 2, 1)[0]) ** (1 / rig.power)))
        _, y, sill = rig.body(station, angle, 1)
        roof = rig.body(station, 0, 1)[2]
        f = u / peak if u < peak else (1 - u) / (1 - peak)
        lift = crown * (sin(f * pi * 0.5) ** (1.17 if u < peak else 1.48))
        if twin:
            lift += 0.146 * sin(pi * u) ** 2 * max(0, sin((u - 0.5) * pi * 2))
        high = roof + lift + 0.014
        rails.append((width, y, sill + 0.005, high))

    def arch(i, pad=0):
        w, y, z, h = rails[i]
        return [
            ((w + pad) * cos(v * pi / 32), y, z + (h - z + pad) * sin(v * pi / 32) ** 0.87)
            for v in range(33)
        ]

    rows = [arch(i) for i in range(49)]
    glass.grid(rows, (69, 89, 103))
    node = glass.finish(rig.root, "canopy", kind=17)
    node.setTransparency(TransparencyAttrib.MAlpha)
    node.setDepthWrite(False)
    node.setBin("transparent", 20)
    for k in (0, -1):
        line = [r[k] for r in rows]
        trim(frames, line, 0.027, SHADE)
        trim(frames, [(x, y, z + 0.018) for x, y, z in line], 0.009, ALLOY)
        frames.grid(
            [[(x, y, z), (x * 0.925, y, z - 0.057), (x * 0.52, y, z - 0.109)] for x, y, z in line],
            (68, 75, 81),
        )
    for i in [0, 48]:
        strip = rows[i]
        for p, q in zip(strip, strip[1:], strict=False):
            frames.face([p, q, (0, p[1], p[2] - 0.034)], SHADE)
    # Retain the broad aft bow on the J-35. The J-20 canopy is nearly continuous.
    hoops = {"mighty": (43,), "gyrfalcon": (9, 43), "falcon": (44,)}.get(family, (9, 44))
    if twin:
        hoops += (25,)
    for i in hoops:
        pad = 0.027 if i > 39 else 0.012
        trim(frames, arch(i, 0.006), pad, SHADE)
        trim(frames, arch(i, 0.011), 0.009, ALLOY)
    deck = []
    for i in range(2, 47):
        w, _, _, _ = rails[i]
        t = a + (b - a) * i / 48
        rail = asin((w / rig.body(t, pi / 2, 1)[0]) ** (1 / rig.power))
        deck.append(
            [
                rig.body(t, theta * 0.019 * rail, s, 0.011)
                for theta, s in [(49, -1), (28, -1), (10, -1), (0, 1), (10, 1), (28, 1), (49, 1)]
            ]
        )
    interior.grid(deck, RECESS)
    for i in [18, 33] if twin else [25]:
        _, y, _, top = rails[i]
        z = top - 0.181
        floor = rig.body(a + (b - a) * i / 48, 0, 1)[2] - 0.035
        # Mount the headrest, harness and coaming on the deck.
        interior.box((0, y - 0.043, (floor + z) / 2), (0.368, 0.16, z - floor), SHADE)
        for side in (-1, 1):
            interior.tube(
                (side * 0.17, y + 0.039, floor),
                (side * 0.14, y + 0.036, z - 0.029),
                0.021,
                (95, 98, 95),
                9,
            )
        interior.box((0, y, z - 0.102), (0.343, 0.208, 0.289), SHADE)
        interior.box((0, y - 0.045, z + 0.065), (0.267, 0.171, 0.103), (68, 70, 70))
        for s in (-1, 1):
            interior.tube(
                (s * 0.151, y + 0.089, z - 0.24),
                (s * 0.091, y + 0.102, z + 0.036),
                0.022,
                (95, 97, 84),
                7,
            )
    _, y, _, h = rails[12]
    interior.box((0, y, h - 0.327), (0.44, 0.193, 0.38), RECESS)
    interior.box((0, y - 0.079, h - 0.214), (0.381, 0.083, 0.151), SHADE)
    for side in (-1, 1):
        interior.tube(
            (side * 0.101, y, h - 0.178), (side * 0.101, y - 0.031, h - 0.054), 0.011, ALLOY, 8
        )
    interior.face(
        [
            (-0.108, y, h - 0.14),
            (0.108, y, h - 0.14),
            (0.107, y - 0.044, h - 0.05),
            (-0.107, y - 0.044, h - 0.05),
        ],
        (65, 122, 116),
    )
    frames.finish(rig.root, "canopy rails")
    interior.finish(rig.root, "seat and instrument hood")


def nozzle(rig, x, front, back, z, radius):
    # Aft view: overlap the sleeve with the casing, then split the exit into
    # petals. Close the centre with a recessed cone, never a flat black disc.
    ring = Mesh()
    j20 = rig.family == "mighty"
    count = {"mighty": 18, "gyrfalcon": 16, "eagle": 15, "hornet": 12, "dragon": 16}.get(
        rig.family, 18
    )

    def at(u, t, r):
        return (
            x + radius * r * cos(u * tau / count),
            front + (back - front) * t,
            z + radius * r * sin(u * tau / count),
        )

    def band(t, r, s, k, tone):
        ring.grid(
            [[at(i * 0.25, v, q) for i in range(count * 4 + 1)] for v, q in ((t, r), (s, k))],
            tone,
            loop=True,
        )

    for t0, t1, r0, r1, c in [
        (-0.04, 0.04, 0.953, 0.988, (99, 101, 104)),
        (0.04, 0.095, 0.988, 0.978, (141, 140, 136)),
        (0.095, 0.18, 0.978, 0.972, (79, 81, 87)),
        (0.18, 0.205, 0.972, 0.979, (157, 151, 139)),
        (0.205, 0.855, 0.948, 0.789, (53, 51, 54)),
        (0.855, 1, 0.789, 0.791, (42, 40, 42)),
        (0.012, 0.51, 0.827, 0.833, (23, 23, 26)),
        (0.51, 0.907, 0.833, 0.733, (45, 42, 42)),
        (0.907, 1, 0.733, 0.744, (80, 75, 70)),
        (1, 1, 0.744, 0.794, (119, 118, 114)),
    ]:
        band(t0, r0, t1, r1, c)
    # A continuous backing ring seals the narrow creases between the petals.
    band(0.195, 0.95, 0.28, 0.925, (41, 42, 43))
    band(0.004, 0.96, 0.016, 0.782, (21, 22, 24))
    for i in range(count):
        t = 0.2
        end = 1.082 if j20 else 1.034
        base = (
            (84, 81, 82)
            if j20
            else (100, 101, 104)
            if rig.family == "gyrfalcon"
            else (111, 111, 110)
        )
        # A broken, chamfered edge catches light on each leaf of the nozzle.
        for a, b in ((0.025, 0.5), (0.5, 0.975)):
            p = at(i + a, t, 0.987)
            q = at(i + b, t, 0.987)
            r = at(i + b, end if b == 0.5 else 0.962, 0.808 if b == 0.5 else 0.814)
            s = at(i + a, end if a == 0.5 else 0.962, 0.808 if a == 0.5 else 0.814)
            ring.face([p, q, r, s], tuple(v + ((i % 3) * 5 if a == 0.5 else -5) for v in base))
            inside = [at(i + w, end if w == 0.5 else 0.962, 0.768) for w in (a, b)]
            ring.face([s, r, inside[1], inside[0]], (143, 139, 132))
        ring.face(
            [
                at(i + 0.011, 0.26, 0.966),
                at(i + 0.064, 0.26, 0.973),
                at(i + 0.12, 0.898, 0.831),
                at(i + 0.05, 0.92, 0.826),
            ],
            (55, 56, 56),
        )
        ring.face(
            [
                at(i, 0.14, 0.796),
                at(i + 0.11, 0.14, 0.796),
                at(i + 0.11, 0.92, 0.73),
                at(i, 0.92, 0.73),
            ],
            (61, 56, 53),
        )
        if rig.family == "eagle":
            ring.tube(at(i, 0.1, 1.022), at(i, 0.684, 0.902), 0.014, (149, 144, 134), 7)
    ring.tube((x, front + 0.02, z), (x, front - 0.01, z), radius * 0.9, RECESS, 48)
    for frac, c in ((0.67, (47, 44, 45)), (0.58, (25, 26, 28)), (0.36, (48, 46, 45))):
        band(0.066, frac, 0.097, frac - 0.041, c)
    ring.tube(
        (x, front - 0.01, z),
        (x, front + (back - front) * 0.38, z),
        radius * 0.27,
        (53, 50, 49),
        32,
        0.039,
    )
    ring.finish(rig.root, "nozzle petals")


def inlet(rig, x, skin):
    """Blended inlet, cheek, dark bent throat and fairing for the two twin jets."""
    s = 1 if x > 0 else -1
    mighty = rig.family == "mighty"
    t, arm, up, down = (0.275, 1.296, 0.431, 0.73) if mighty else (0.264, 1.128, 0.39, 0.675)
    hw = 0.556 if mighty else 0.508
    y, z = rig.y(t), rig.Z
    centre = z + (up - down) * 0.5
    rig.engine_pos = arm, y, centre
    # Normalised outline. The inboard wall blends with the cheek at mid-height.
    path = (
        [
            (1, 0.87),
            (0.97, 0.95),
            (0.86, 1),
            (-0.84, 0.94),
            (-0.935, 0.866),
            (-0.961, 0.725),
            (-0.80, 0.405),
            (-0.71, 0.117),
            (-0.737, -0.194),
            (-0.982, -0.762),
            (-0.95, -0.884),
            (-0.824, -0.932),
            (0.428, -1),
            (0.56, -0.951),
            (0.643, -0.813),
        ]
        if mighty
        else [
            (1, 0.896),
            (0.949, 0.976),
            (0.844, 1),
            (-0.845, 0.835),
            (-0.94, 0.766),
            (-0.981, 0.675),
            (-0.756, 0.363),
            (-0.681, 0.059),
            (-0.72, -0.149),
            (-0.979, -0.79),
            (-0.93, -0.914),
            (-0.779, -0.977),
            (0.309, -1),
            (0.429, -0.971),
            (0.544, -0.831),
        ]
    )
    path.append(path[0])

    def rim(depth, k):
        return [
            (
                s * (arm + hw * u * k),
                y - depth + 0.26 * v + 0.075 * u,
                centre + 0.5 * (up + down) * k * v,
            )
            for u, v in path
        ]

    detail = Mesh()
    detail.grid(
        [rim(0, 1), rim(-0.015, 0.954), rim(0.038, 0.892)],
        (162, 171, 177) if mighty else (134, 142, 152),
        loop=True,
    )
    detail.grid([rim(0.038, 0.892), rim(0.168, 0.87)], (67, 72, 77), loop=True)
    detail.grid([rim(0.168, 0.87), rim(0.491, 0.749), rim(0.767, 0.56)], RECESS, loop=True)
    cap = rim(0.765, 0.569)
    for p, q in zip(cap, cap[1:], strict=False):
        detail.face([p, q, (s * arm, y - 0.758, centre)], (10, 14, 18))
    detail.finish(rig.root, "inlet lips")
    # Smooth, unbroken cheek fairing from the nose to the curved inner lip.
    cheek = Mesh()
    surface = []
    for i in range(22):
        u = i / 21
        line = []
        for j in range(19):
            v = j / 18
            angle = 0.81 + v * 1.56
            station = t - 0.090 + 0.107 * u
            px, py, pz = rig.body(station, angle, s)
            bulge = sin(pi * v) ** 1.23
            raised = u * u * (3 - 2 * u)
            target = (arm - hw - 0.058) + 0.241 * bulge
            line.append(
                (
                    px * (1 - raised) + s * target * raised,
                    py,
                    pz * (1 - raised) + (centre + (0.49 - v) * (up + down) * 1.04) * raised,
                )
            )
        surface.append(line)
    cheek.grid(surface, (251, 251, 251))
    skin(cheek, rig.root, "inlet cheek", s)
    # Break line along the upper edge of each cheek; it ends at the lip.
    trim(rig.m, [line[2] for line in surface], 0.006, ALLOY)
    # The visible fan is occluded in this family. Keep the same drive for animations.
    turbine = Mesh()
    turbine.tube((0, 0, 0), (0, -0.065, 0), 0.145, SHADE, 16, 0.123)
    fan = turbine.finish(rig.root, "turbine")
    fan.setPos(s * arm, y - 1.18, centre)
    rig.fans.append(fan)
    # Blend a faceted outer shoulder into two distinct round rear cases.
    rows = [rim(0, 1), rim(0.061, 1.011), rim(0.217, 1.047)]
    r0 = 0.609 if mighty else 0.528
    tail = 0.982 if mighty else 0.976 if rig.navy else 0.978
    endz = z - 0.034
    stations = [
        (0.334, arm + 0.024, 0.661, 0.643, 0.16),
        (0.405, arm + 0.023, 0.69, 0.737, 0.31),
        (0.556, arm - 0.038, 0.773, 0.74, 0.51),
        (0.665, arm - 0.166, 0.752, 0.68, 0.72),
        (0.774, abs(x) + 0.115, r0 * 1.18, r0 * 1.096, 0.886),
        (0.85, abs(x) + 0.048, r0 * 1.05, r0 * 1.036, 1),
        (tail - 0.062, abs(x), r0 * 0.964, r0 * 0.964, 1),
    ]
    for st, offset, rx, rz, k in stations:
        line = []
        for j, (u, v) in enumerate(path):
            angle = 0.77 + tau * j / (len(path) - 1)
            u = (1 - k) * u + k * cos(angle)
            v = (1 - k) * v + k * sin(angle)
            line.append((s * (offset + u * rx), rig.y(st), centre * (1 - k) + endz * k + rz * v))
        rows.append(line)
    shell = Mesh()
    shell.grid(rows, (255, 255, 255), loop=True)
    skin(shell, rig.root, "engine case", s)
    nozzle(rig, x, rows[-1][0][1], rig.y(tail), endz, r0)
    # Small fixed access panel just aft of the cowl.
    detail = Mesh()
    p = rows[2]
    trim(detail, [p[-3], p[-2], p[-1]], 0.011, (139, 146, 153))
    # A pair of inspection seams and a flush strip follow the tapered case.
    for cut in (0.22, 0.78):
        trim(
            detail,
            [
                tuple(a + (b - a) * cut for a, b in zip(left, right, strict=True))
                for left, right in zip(rows[2][-3:], rows[3][-3:], strict=True)
            ],
            0.006,
            (107, 115, 123),
        )
    detail.finish(rig.root, "intake edge")


def fairing(rig, s, skin):
    # Continuous cross-sections over the upper lip. Stop before the tailplane.
    mighty = rig.family == "mighty"
    section = [
        (0.13, 0.593, 0.153),
        (0.183, 0.681, 0.182),
        (0.205, 0.768, 0.203),
        (0.249, 1.386, 0.349),
        (0.259, 1.872, 0.435),
        (0.301, 1.997, 0.455),
        (0.399, 2.17, 0.421),
        (0.515, 2.49, 0.266),
        (0.648, 2.228, 0.243),
        (0.736, 1.956, 0.179),
        (0.876, 1.619, 0.12),
        (0.912, 1.38, 0.053),
    ]
    if not mighty:
        section = [
            (0.139, 0.608, 0.129),
            (0.186, 0.707, 0.132),
            (0.21, 0.833, 0.177),
            (0.238, 1.29, 0.31),
            (0.247, 1.655, 0.396),
            (0.284, 1.783, 0.422),
            (0.338, 1.926, 0.405),
            (0.47, 2.233, 0.229),
            (0.601, 2.088, 0.186),
            (0.74, 1.827, 0.166),
            (0.858, 1.546, 0.095),
            (0.903, 1.252, 0.059),
        ]
    rows = []
    for t, w, rise in section:
        line = []
        base = rig.Z
        u = rig.body(t, 1.13, 1)[0] * 0.69
        for frac, dz in (
            (0, 1.16),
            (0.304, 1.112),
            (0.704, 1.031),
            (0.939, 0.995),
            (1, 0.859),
            (0.976, 0.691),
            (0.816, 0.464),
            (0.508, 0.233),
            (0, -0.122),
            (0, 1.16),
        ):
            line.append((s * (u + frac * (w - u)), rig.y(t), base + dz * rise))
        rows.append(line)
    skin(rig.loft(rows), rig.root, "shoulder", s)


def nozzle_clearance(rig):
    # Keep stabilators fully outside the nozzle bore, including at full pitch.
    if rig.family == "gyrfalcon":
        return 1.249 if rig.navy else 1.222
    if not rig.large and len(rig.spec["stations"]) == 1:
        return rig.spec["stations"][0] + rig.spec["diameter"] * 0.494
    return 0.324 * rig.R
