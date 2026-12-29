"""Publish original model studies. No photograph or third-party drawing is required."""

from math import cos, radians, sin

from panda3d.core import Filename, Vec3

from src.design import structure
from src.fleet import FLEET
from src.hangar import Hangar
from src.loft import openings, sectional
from src.mesh import ROOT

DEST = ROOT / "docs" / "design"
PROFILES = ["B-659K", "B-2486", "A6-EOQ", "B-1566", "B-2760", "B-304F", "B-309G"]


def draft(reg, number):
    air = FLEET[reg]
    data = structure(air["series"])
    length = air["length"]
    sections = [
        (d if d > 0 or i == 0 else length + d, r, h, k)
        for i, (d, r, h, k) in enumerate(data["sections"])
    ]
    cross = sectional(sections)
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="770" viewBox="0 0 1320 770">',
        '<defs><pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#23465a" stroke-width=".8"/></pattern></defs>',
        '<rect width="1320" height="770" fill="#0b2435"/><rect x="36" y="130" width="1248" height="550" fill="url(#grid)"/>',
    ]
    ink = "#d2eff5"
    muted = "#6e9db3"
    accent = "#82f2de"
    amber = "#ffbb68"

    def text(x, y, value, size=17, color=ink):
        lines.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="Consolas,monospace" font-size="{size}">{value}</text>'
        )

    def path(points, color=ink, width=1, fill="none"):
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        lines.append(
            f'<polyline points="{line}" stroke="{color}" stroke-width="{width}" fill="{fill}" stroke-linejoin="round"/>'
        )

    text(60, 58, "STRAIT WINGS    /    AIRFRAME STUDIES     +     " + reg, 18, accent)
    text(60, 105, air["type"] + "    FUSELAGE   /   FLIGHT DECK", 32)
    text(1070, 62, f"STUDY   {number:02d} / {len(PROFILES):02d}", 18, muted)
    text(1070, 101, f"L    {length:05.2f} m", 21)

    def pane(proj):
        for a, b, c, d in zip(
            data["lower"], data["lower"][1:], data["upper"][1:], data["upper"], strict=False
        ):
            path([proj(*p) for p in (a, b, c, d, a)], accent, 1.8, "#235469")

    scale = 1176 / length

    def side(x, d, z):
        return 66 + d * scale, 368 - z * scale

    path([(66, 368), (1242, 368)], muted)
    for field in (1, 2):
        path([side(0, d, cross(d)[field]) for d in (length * i / 300 for i in range(301))], ink, 2)
    for d, _r, h, k in sections[1:]:
        path([side(0, d, h), side(0, d, k)], muted, 0.75)
    pane(side)
    for _, kind, d, z, w, h in openings(data, length):
        x, y = side(0, d - w * 0.5, z + h * 0.5)
        stroke = muted if kind == "window" else amber
        lines.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" rx="{scale * 0.08:.1f}" width="{w * scale:.1f}" height="{h * scale:.1f}" stroke="{stroke}" fill="none" stroke-width="1.6"/>'
        )
    text(66, 402, "01    STATIONS   /   SIDE", 16, muted)
    text(822, 402, "CABIN GLAZING", 15, muted)
    text(1010, 402, "DOORS + EXITS", 15, amber)
    edge = data["cut"][1] + 1
    base = cross(0)[1] - 0.39
    k = min(600 / edge, 183 / (cross(edge)[1] - base))

    def nose(x, d, z):
        return 66 + d * k, 636 - (z - base) * k

    path([nose(0, d, cross(d)[1]) for d in (edge * i / 110 for i in range(111))], ink, 2)
    for d, _r, h, _ in sections:
        if d < edge:
            path([nose(0, d, base), nose(0, d, h)], muted)
    pane(nose)
    text(66, 668, "02    COCKPIT   /   PROFILE", 16, accent)
    k = 180 / data["lower"][-1][0]
    for s in [-1, 1]:
        pane(lambda x, d, z, s=s: (987 + s * k * x, 554 - (z - data["lower"][0][2] - 0.30) * k))
    path([(987, 438), (987, 641)], muted)
    text(785, 668, "03    WINDSCREEN   /   FRONT", 16, accent)
    text(
        60,
        731,
        "LOFT  /  STRUCTURE.JSON     +     MODEL GEOMETRY     +     DETAIL VIEWS AT INDEPENDENT SCALES",
        16,
    )
    text(1060, 731, "SIMULATION ONLY", 16, amber)
    (DEST / (reg + ".svg")).write_text("\n".join(lines + ["</svg>"]), encoding="utf8", newline="\n")


def studies():
    DEST.mkdir(exist_ok=True)
    for number, reg in enumerate(PROFILES, 1):
        draft(reg, number)
    g = Hangar(True, "1088x640")
    g.ui.hide()

    def view(name, target, az, el, dist):
        jet = g.jet
        jet.update(g.f, 0)
        a, b = radians(az), radians(el)
        target = Vec3(*target)
        g.camLens.setFilmOffset(0, 0)
        g.camera.setPos(target + Vec3(sin(a) * cos(b), cos(a) * cos(b), sin(b)) * dist)
        g.camera.lookAt(target)
        g.studio_shadows()
        g.lighting.update(target, g.camera.getPos(), 0)
        for _ in range(3):
            g.graphicsEngine.renderFrame()
        if not g.win.saveScreenshot(Filename.fromOsSpecific(str(DEST / (name + ".png")))):
            raise OSError(name)
        print(name, flush=True)

    try:
        for reg in PROFILES + ["B-6540", "B-5487", "B-1395", "9M-AFE", "G-TTNW"]:
            g.choose(reg)
            g.reset()
            jet = g.jet
            info = jet.spec
            if reg in PROFILES:
                data = structure(info["series"])
                x, d, z = data["lower"][-1]
                view(reg + "-glass", (0, jet.L / 2 - d + 0.57, z + 0.13), -58, 5, 7.59 * x)
            if info.get("engine"):
                x, y, z = jet.engine_pos
                view(reg + "-pod", (-x, y - 1.76, z + 0.49), -52, 2, 11)
            if reg in ["B-5487", "B-1395", "B-6540", "B-304F", "9M-AFE", "A6-EOQ", "B-659K"]:
                tip = jet.root.findAllMatches("**/winglet")
                low, high = tip[0].getTightBounds(jet.root)
                x, y, z = (low + high) * 0.5
                view(reg + "-tip", (-abs(x), y, z), -62, 7, max(7, (high.z - low.z) * 3.25))
            if reg == "B-1395":
                view("B-1395-aft", (-1.65, -10.35, 3.46), -90, 3, 11.55)
                view("B-1395-front", (-16.48, -3.94, 4.03), -5, 1, 9.74)
            if reg == "B-659K":
                view("exits", (-1.97, 3.47, 4.64), -88, 7, 6.4)
                g.f.flaps = 32
                g.f.aileron = 0.78
                g.f.spoilers = 0.62
                view("surfaces", (8.7, -0.75, 2.83), 155, 19, 27)
                g.paint_as("xiamen")
                view("repaint", (0, 0, 5), -70, 9, 66)
            if reg == "A6-EOQ":
                for tag, gear in [("extended", 1), ("travel", 0.5), ("closed", 0)]:
                    g.f.gear = gear
                    view("gear-" + tag, (0, 0.35, 2.15), 155, -46, 27)
    finally:
        g.destroy()


if __name__ == "__main__":
    studies()
