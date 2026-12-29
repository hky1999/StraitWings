"""737 MAX AT winglet. Stations in metres, fitted to the -8 plan/front/side views."""

from math import cos, pi, sin, sqrt

from .joints import DARK, METAL
from .mesh import WHITE, Mesh

MAX_JOIN = 16.485
# x from centreline, leading and trailing stations aft of nose, height, half thickness.
# A shorter lower blade runs to nearly the same lateral station as the upper blade.
UPPER = [
    (16.644, 23.08, 24.654, 3.53, 0.068),
    (16.714, 23.21, 24.669, 3.68, 0.061),
    (16.824, 23.41, 24.704, 3.91, 0.056),
    (17.001, 23.69, 24.795, 4.22, 0.048),
    (17.324, 24.14, 24.961, 4.75, 0.038),
    (17.873, 24.932, 25.302, 5.61, 0.021),
    (17.916, 24.996, 25.34, 5.672, 0.012),
    (17.924, 25.023, 25.333, 5.686, 0.007),
]
LOWER = [
    (16.644, 23.08, 24.654, 3.41, 0.066),
    (16.74, 23.219, 24.675, 3.362, 0.056),
    (16.92, 23.474, 24.783, 3.266, 0.052),
    (17.275, 23.957, 24.959, 3.081, 0.044),
    (17.878, 24.798, 25.198, 2.802, 0.02),
    (17.937, 24.89, 25.207, 2.783, 0.012),
    (17.95, 24.931, 25.185, 2.782, 0.006),
]


def advanced_tip(rig, side, foil):
    mesh = Mesh()
    half = rig.spec["length"] / 2
    # Same chordwise coordinates as the fixed wing and its hinged neighbours.
    us = sorted(
        {
            a + (b - a) * (i / 14) ** 1.5
            for a, b in [(0, 0.13), (0.13, 0.727), (0.735, 1)]
            for i in range(15)
        }
    )

    def section(station, up):
        x, le, te, h, r = station
        # Each face starts with a finite nose radius and ends at a fine trailing edge.
        angle = 1.015 if up else -0.46
        row = []
        tex = []
        for sign in (1, -1):
            for u in us if sign == 1 else us[::-1]:
                thick = sign * r * (0.033 + 2.53 * sqrt(u) * (1 - u))
                d = le + (te - le) * u
                row.append((side * (x - thick * sin(angle)), half - d, h + thick * cos(angle)))
                # Map in metres so the airline symbol is upright on a swept, tapering panel.
                tex.append(
                    (
                        min(0.997, max(0.003, 0.5 + (d - 24.328) / 1.32)),
                        min(0.997, max(0.003, 0.5 + (h - 4.275) / 2.74)),
                    )
                    if up
                    else (0.01, 0.01)
                )
        return row + [row[0]], tex + [tex[0]]

    # Join the two blades to the wing with a single Y-shaped skin. The inner
    # faces meet on the outside of the fork instead of intersecting at the root.
    upper, lower = (section(stack[0], up)[0] for stack, up in [(UPPER, True), (LOWER, False)])
    n = len(us)
    top = [foil(MAX_JOIN, u, side, False, 1) for u in us]
    bottom = [foil(MAX_JOIN, u, side, False, -1) for u in us]
    throat = [(side * 16.75, half - (23.163 + 1.49 * u), 3.47 - 0.025 * u) for u in us]

    def strip(a, b):
        mesh.grid([a, b], WHITE, [[TOUCH] * len(a)] * 2)

    TOUCH = (0.01, 0.01)
    strip(top, upper[:n])
    strip(bottom, lower[-2 : n - 1 : -1])
    strip(upper[-2 : n - 1 : -1], throat)
    strip(throat, lower[:n])
    for j in (0, n - 1):
        ring = [
            top[j],
            upper[j],
            upper[2 * n - 1 - j],
            throat[j],
            lower[j],
            lower[2 * n - 1 - j],
            bottom[j],
        ]
        for a, b in zip(ring[1:], ring[2:], strict=False):
            mesh.face([ring[0], a, b], WHITE, [TOUCH] * 3)
    for stack, up in ((UPPER, True), (LOWER, False)):
        rows, uv = zip(*(section(p, up) for p in stack), strict=True)
        mesh.grid(rows, WHITE, uv, loop=True)
        strip(rows[-1][:n], rows[-1][-2 : n - 1 : -1])
        for a, b in zip(rows, rows[1:], strict=False):
            rig.details.tube(a[0], b[0], 0.009, METAL, 9, caps=False)
    mesh.finish(rig.root, "winglet")
    # Recess the red/green lens in a streamlined shoulder at the leading edge.
    lens = (238, 37, 24) if side < 0 else (16, 206, 116)
    for start, finish, color in [
        (-0.16, -0.085, DARK),
        (-0.085, 0.072, lens),
        (0.072, 0.138, DARK),
    ]:

        def ring(dx):
            x = MAX_JOIN + dx
            _, y, z = foil(x, 0, side, False, 0)
            rad = 1 - (dx / 0.184) ** 2
            return [
                (
                    x * side,
                    y + 0.01 + 0.094 * rad * cos(i * pi / 10),
                    z - 0.018 + 0.055 * rad * sin(i * pi / 10),
                )
                for i in range(21)
            ]

        rig.details.grid(
            [ring(start + (finish - start) * i / 5) for i in range(6)], color, loop=True
        )
