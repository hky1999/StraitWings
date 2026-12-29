"""Repeatable nose, wing, exit, tail and gear views of every flyable geometry."""

import argparse
import json
from math import cos, radians, sin
from pathlib import Path

from panda3d.core import Filename, Vec3

from src.design import SHAPES
from src.fleet import FLEET
from src.hangar import Hangar
from src.mesh import ROOT

SAMPLES = {mesh: next(r for r, f in FLEET.items() if f["mesh"] == mesh) for mesh in SHAPES}
SAMPLES.update({"787-8": "B-2760", "787-9": "B-1566"})


def render(regs, folder, size):
    folder.mkdir(parents=True, exist_ok=True)
    g = Hangar(True, size)
    g.ui.hide()

    def view(label, pose, az, el, distance):
        a, b = radians(az), radians(el)
        target = Vec3(*pose)
        g.jet.update(g.f, 0)
        g.camLens.setFilmOffset(0, 0)
        g.camera.setPos(target + Vec3(sin(a) * cos(b), cos(a) * cos(b), sin(b)) * distance)
        g.camera.lookAt(target)
        g.studio_shadows()
        g.lighting.update(target, g.camera.getPos(), 0)
        for _ in range(3):
            g.graphicsEngine.renderFrame()
        file = folder / f"{g.jet.reg}-{label}.png"
        if not g.win.saveScreenshot(Filename.fromOsSpecific(str(file))):
            raise OSError(file)

    try:
        for reg in regs:
            g.choose(reg)
            g.reset()
            spec = g.jet.spec
            length, span, r = spec["length"], spec["span"] * 0.5, spec["width"] * 0.5
            jumbo = spec["series"] == "747-8"
            z = spec["clearance"] + r
            g.f.gear = 1
            g.f.flaps = 0
            target = (
                0,
                length / 2 - (1.92 if jumbo else 1.35) * r,
                z + (0.27 if jumbo else 0.1) * r,
            )
            view("profile", target, 90, 0, r * (6.35 if jumbo else 5.3))
            view("front", target, -35, 2, r * 5.65)
            view("plan", (span * 0.53, -span * 0.042, z), 179, 86, span * 2.17)
            g.f.flaps = 30
            view("flaps", (span * 0.484, -span * 0.133, z - 0.26 * r), 157, 25, span * 1.48)
            view("below", (span * 0.385, span * 0.091, z - r), 23, -30, span * 1.42)
            g.f.airborne = False
            g.f.spoilers = g.f.reverse = 1
            engine = max(g.jet.fans, key=lambda rotor: rotor.getX())
            if spec["series"] == "A380-800":
                engine = min(
                    (f for f in g.jet.fans if f.getX() > 0), key=lambda rotor: rotor.getX()
                )
            center = engine.getPos(g.jet.root) + Vec3(0, -1, 0)
            view("reverse", center, 108, -7, spec["diameter"] * 3.2 if "diameter" in spec else 7.7)
            view("lift-dump", (span * 0.484, -span * 0.133, z - 0.26 * r), 157, 25, span * 1.48)
            g.f.spoilers = g.f.reverse = 0
            g.f.airborne = True
            if jumbo or spec["series"].startswith("787"):
                view("markings", (-span * 0.52, -span * 0.047, z), -14, -64, span * 1.24)
                for demand in (0, 15, 30):
                    g.f.flaps = demand
                    view(
                        f"tracks-{demand}",
                        (span * 0.335, -span * 0.098, z - 0.25 * r),
                        155,
                        19,
                        span * 0.85,
                    )
            g.f.flaps = 0
            view("aft", (-r, -length * 0.315, z + r * 0.57), -103, 8, length * 0.82)
            view("exits", (-r, 0, z), -86, 6, length * 0.85)
            main_y = length / 2 - g.jet.landing.main_d if g.jet.variant else 0
            for pct in (100, 50, 0):
                g.f.gear = pct / 100
                view(
                    f"gear-{pct}",
                    (0, main_y - (1.5 if spec["axles"] > 1 else 0), spec["clearance"]),
                    162,
                    -43,
                    spec["track"] * 2.45,
                )
            print(reg, spec["mesh"], flush=True)
    finally:
        g.destroy()


def index(folder):
    """Index only complete sets in the local render directory."""
    records = []
    for mesh, reg in SAMPLES.items():
        views = ["profile", "front", "plan", "flaps", "below"]
        if not all((folder / f"{reg}-{v}.png").is_file() for v in views):
            continue
        comparison = []
        if folder.name != "review-before":
            # The plan view was reframed to include the full wing tip.
            comparison = [
                v
                for v in views
                if v != "plan" and (folder.parent / "review-before" / f"{reg}-{v}.png").is_file()
            ]
        for key in ("exits", "aft", "reverse", "lift-dump"):
            if (folder / f"{reg}-{key}.png").is_file():
                views.append(key)
        if all((folder / f"{reg}-gear-{n}.png").is_file() for n in (100, 50, 0)):
            views.append("gear")
        if (folder / f"{reg}-markings.png").is_file():
            views.append("markings")
        if all((folder / f"{reg}-tracks-{n}.png").is_file() for n in (0, 15, 30)):
            views.append("tracks")
        records.append(
            dict(mesh=mesh, reg=reg, model=FLEET[reg]["type"], views=views, comparison=comparison)
        )
    if not records:
        return
    records.sort(key=lambda row: row["reg"] not in ("B-2486", "B-2760", "B-1566"))
    records.sort(key=lambda row: row["reg"] != "B-2486")
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    page = template.replace("__REGISTRATIONS__", json.dumps(records).replace("</", "<\\/"))
    (folder / "index.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regs", nargs="*")
    parser.add_argument("--folder", default="review")
    parser.add_argument("--size", default="1088x640")
    args = parser.parse_args()
    folder = ROOT / ".local" / args.folder
    render(args.regs or SAMPLES.values(), folder, args.size)
    index(folder)
