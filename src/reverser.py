"""Deployable reverser fairings added after binding the Blender airframe."""

from math import cos, pi, sin, sqrt

from .joints import DARK, METAL, TIRE, Hinge
from .mesh import WHITE, Mesh
from .ng import foil


def install(jet):
    # Each fan is the centre of its own engine, irrespective of wing sweep.
    jet.reversers = []
    jet.ground_panels = []
    shape = jet.shape
    if shape["series"] in ("737-800", "737 MAX 8"):
        # Add the inboard and outboard lift dump panels to the four existing
        # roll-assist panels without changing the stored Blender hierarchy.
        for side in (-1, 1):
            for a, b in ((2.58, 4.98), (12.87, 13.74)):

                def point(x, t, s=side):
                    x, y, z = foil(x, t, s)
                    return x, y, z + 0.023

                hinge = Hinge(jet.root, "ground spoiler", point(a, 0.53), point(b, 0.53))
                skin = Mesh()
                skin.grid(
                    [[point(x, t) for t in (0.53, 0.59, 0.65, 0.718)] for x in (a, b)],
                    (185, 195, 207),
                )
                skin.finish(hinge.content, "lift dump panel")
                jet.ground_panels.append((side, hinge))
    for fan in jet.fans:
        x, y, z = fan.getPos()
        if shape["series"] == "A380-800" and abs(x) > min(abs(f.getX()) for f in jet.fans) + 0.1:
            continue
        pod = fan.getParent().attachNewNode("reverser assembly")
        pod.setPos(x, y, z)
        ng = fan.getName() == "CFM56 fan"
        r = 1.21 if ng else shape["diameter"] * 0.5
        # The annular sleeve sits over the original closed nacelle. Static
        # cascade vanes are covered by the skin until it translates aft.
        scale = 1
        if not ng:
            inlet = shape.get("inlet")
            if inlet:
                scale = (shape["length"] * 0.5 - inlet - y) / (0.532 * r)
        pivot = shape["series"] in ("A319", "A320")
        start = 1.29 if ng else 0.52 * scale * r
        length = 0.50 if ng else 0.44 * scale * r

        def point(u, a, depth=0, r=r, ng=ng, start=start, length=length):
            h = sin(a)
            if ng:
                h = 0.46 * (h - 0.875 + sqrt((h + 0.875) ** 2 + 0.005))
            radius = r * (1.0 if ng else 0.994) + depth * r
            return radius * cos(a), -start - u * length, radius * h

        grille = Mesh()
        hinges = []
        sleeve = pod.attachNewNode("reverse sleeve") if not pivot else None
        panels = 4 if pivot else 2
        for j in range(panels):
            angle = pi / 2 + 2 * pi * j / panels
            lo, hi = angle + 0.094, angle + 2 * pi / panels - 0.094
            arc = [lo + (hi - lo) * i / 32 for i in range(33)]
            grille.grid([[point(u, a, 0.008) for a in arc] for u in (0.02, 0.98)], TIRE)
            for i in range(1, 10):
                grille.grid(
                    [[point(u, a, 0.012) for a in arc] for u in (i * 0.1, i * 0.1 + 0.022)], DARK
                )
            for a in arc[::4]:
                grille.grid(
                    [[point(u, b, 0.013) for b in (a - 0.01, a + 0.01)] for u in (0.02, 0.98)],
                    METAL,
                )
            skin = Mesh()
            skin.grid([[point(u, a, 0.019) for a in arc] for u in (0, 1)], WHITE)
            skin.grid([[point(0, a, d) for a in arc] for d in (0.004, 0.02)], METAL)
            skin.grid([[point(1, a, d) for a in arc] for d in (-0.055, 0.019)], METAL)
            if pivot:
                hinge = Hinge(pod, "reverse door", point(1, lo), point(1, hi))
                hinges.append(hinge)
                parent = hinge.content
            else:
                parent = sleeve
            skin.finish(parent, "cowling")
        grille.finish(pod, "cascade vanes")
        jet.reversers.append((sleeve, hinges, length))


def deploy(jet, f):
    for sleeve, hinges, length in jet.reversers:
        if sleeve is not None:
            sleeve.setY(-length * f.reverse)
        for hinge in hinges:
            hinge.set(-31 * f.reverse)
    for s, hinge in jet.ground_panels:
        hinge.set(-s * 55 * f.spoilers if not f.airborne or f.reverse else 0)
