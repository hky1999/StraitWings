"""Generate standalone JSBSim airframes. No network or third-party FDM is required."""

from xml.etree.ElementTree import Element, SubElement, indent, tostring

from src.airshow import AIRSHOW
from src.design import engine_stations
from src.performance import FDM, SHAPES, performance


def render(p):
    def tag(node, key, value=None, **attributes):
        child = SubElement(node, key, attributes)
        if value is not None:
            child.text = str(value)
        return child

    def point(parent, name, x=0, y=0, z=0):
        loc = tag(parent, "location", unit="M", **({"name": name} if name else {}))
        for key, val in zip("xyz", (x, y, z), strict=True):
            tag(loc, key, round(val, 5))

    doc = Element("fdm_config", name=p.model, version="2.0", release="ALPHA")
    head = tag(doc, "fileheader")
    tag(head, "author", "Strait Wings")
    tag(
        head,
        "description",
        f"{p.mesh} / fixed training load, game control augmentation. See docs/Dynamics.md.",
    )
    m = tag(doc, "metrics")
    for item, n, unit in (
        ("wingarea", p.area, "M2"),
        ("wingspan", p.span, "M"),
        ("chord", p.chord, "M"),
        ("htailarea", 0.262 * p.area, "M2"),
        ("htailarm", 0.39 * p.length, "M"),
        ("vtailarea", 0.192 * p.area, "M2"),
        ("vtailarm", 0.375 * p.length, "M"),
    ):
        tag(m, item, round(n, 5), unit=unit)
    point(m, "AERORP")
    shape = AIRSHOW.get(p.mesh) or SHAPES[p.mesh]
    point(
        m,
        "EYEPOINT",
        -0.5 * p.length + 0.85 * shape["nose"],
        0 if p.mesh in AIRSHOW else -0.51,
        0.8,
    )
    point(m, "VRP")
    mass = tag(doc, "mass_balance")
    for axis, i in zip(("ixx", "iyy", "izz"), p.inertia, strict=True):
        tag(mass, axis, round(i), unit="KG*M2")
    tag(mass, "emptywt", p.mass, unit="KG")
    point(mass, "CG")
    tag(doc, "ground_reactions")
    ext = tag(doc, "external_reactions")
    # Separate engine thrust lines. Symmetric power, no artificial pitch couple.
    arms = shape.get("stations") or engine_stations(shape)
    mounts = sorted({s * a for a in arms for s in (-1, 1)})
    if len(mounts) != p.engines:
        raise ValueError(f"Engine count mismatch for {p.mesh}")
    for index, arm in enumerate(mounts):
        force = tag(ext, "force", frame="BODY", name=f"fan{index}")
        point(force, None, 0, arm)
        direction = tag(force, "direction")
        for key, n in zip("xyz", (1, 0, 0), strict=True):
            tag(direction, key, n)
    tag(doc, "propulsion")
    fcs = tag(doc, "flight_control", name="Training controls")
    for key in ("flaps", "gear", "spoilers", "roll-rate", "pitch-rate", "yaw-rate"):
        tag(fcs, "property", "sw/" + key)
    aero = tag(doc, "aerodynamics")

    def coeff(name, operation):
        return tag(tag(aero, "function", name="aero/sw/" + name), operation)

    def value(node, x):
        tag(node, "property", x) if isinstance(x, str) else tag(node, "value", round(x, 9))

    def product(parent, *factors):
        group = tag(parent, "product")
        for x in factors:
            value(group, x)
        return group

    def lookup(parent, key, curve):
        table = tag(parent, "table")
        tag(table, "independentVar", key, lookup="row")
        tag(
            table,
            "tableData",
            "\n" + "".join(f"            {x}  {y:.9f}\n" for x, y in curve) + "          ",
        )

    cl = coeff("cl", "product")
    lift = tag(cl, "sum")
    lookup(lift, "aero/alpha-deg", p.polar)
    lookup(lift, "sw/flaps", p.flap_curve)
    loss = tag(cl, "sum")
    value(loss, 1)
    product(loss, -0.6, "sw/spoilers")
    cd = coeff("cd", "sum")
    value(cd, p.cd0)
    product(cd, p.induced, "aero/sw/cl", "aero/sw/cl")
    for k, key in ((0.00155, "flaps"), (p.gear_drag, "gear"), (0.12, "spoilers")):
        product(cd, k, "sw/" + key)

    def axis(name):
        return tag(tag(aero, "axis", name=name), "function", name="aero/force/sw-" + name.lower())

    q = ("aero/qbar-psf", "metrics/Sw-sqft")
    product(axis("DRAG"), *q, "aero/sw/cd")
    product(axis("LIFT"), *q, "aero/sw/cl")
    product(axis("SIDE"), *q, -1.33 * p.response**0.25, "aero/beta-rad")
    for name, body, i in zip(("ROLL", "PITCH", "YAW"), "pqr", p.inertia, strict=True):
        moment = product(axis(name), i * 4 * p.response**0.5 / 1.355818)
        err = tag(moment, "difference")
        value(err, "sw/" + name.lower() + "-rate")
        value(err, "velocities/" + body + "-rad_sec")
    indent(doc, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(doc, encoding="unicode") + "\n"


def main():
    for mesh in (*SHAPES, *AIRSHOW):
        p = performance(mesh)
        folder = FDM / p.model
        folder.mkdir(exist_ok=True)
        (folder / (p.model + ".xml")).write_text(render(p), encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
