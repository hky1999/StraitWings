"""Bake airshow contacts, then render each display aircraft from matching cameras."""

import argparse
import json
from math import cos, radians, sin

from panda3d.core import Filename, Vec3

from src.airshow import MILITARY
from src.hangar import Hangar
from src.mesh import ROOT

from .contact_bake import measure


def bake():
    contacts = {}
    for key, a in MILITARY.items():
        name = a["mesh"]
        if name not in contacts:
            contacts[name] = measure(name, key)
    (ROOT / "assets/airshow-contacts.json").write_text(
        json.dumps(contacts, separators=(",", ":")) + "\n", encoding="utf8", newline="\n"
    )


def render(name, regs, details=False):
    out = ROOT / ".local" / name
    out.mkdir(parents=True, exist_ok=True)
    g = Hangar(True, "1120x720")
    g.ui.hide()
    try:
        for key in regs or MILITARY:
            g.choose(key)
            g.reset()
            spec = g.jet.spec
            L = spec["length"]
            views = [
                ("ramp", -57, 12, 1.54, 1),
                ("side", -90, 0, 1.49, 1),
                ("top", -102, 73, 1.86, 0),
                ("bottom", 51, -43, 1.62, 0),
            ]
            if details:
                views.extend(
                    [
                        ("nose", -52, 10, 0.70, 0),
                        ("inlet", -23, -4, 0.62, 0),
                        ("canopy", -103, 12, 0.56, 0),
                        ("exhaust", -158, 11, 0.55, 0),
                        ("head", 0, 3, 1.57, 1),
                        ("rear", 180, 5, 1.5, 1),
                    ]
                )
            for label, a, b, r, gear in views:
                g.f.gear = gear
                g.jet.update(g.f, 0)
                g.camLens.setFilmOffset(0, 0)
                point = Vec3(0, 0, spec["z"] + spec["height"] * 0.052)
                if label in ("nose", "inlet", "canopy"):
                    point.y = L * (0.28 if label == "nose" else 0.239)
                    point.z += 0.24 if label == "canopy" else 0
                if label == "exhaust":
                    point.y = -L * (0.398 if not g.jet.flanker else 0.352)
                    point.z -= 0.15
                a, b = radians(a), radians(b)
                g.camera.setPos(point + Vec3(sin(a) * cos(b), cos(a) * cos(b), sin(b)) * (L * r))
                g.camera.lookAt(point)
                g.studio_shadows()
                g.lighting.update(point, g.camera.getPos(), 0)
                for _ in range(3):
                    g.graphicsEngine.renderFrame()
                assert g.win.saveScreenshot(
                    Filename.fromOsSpecific(str(out / f"{key}-{label}.png"))
                )
            print(key, flush=True)
    finally:
        g.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bake", action="store_true")
    parser.add_argument("--folder")
    parser.add_argument(
        "--details", action="store_true", help="Add nose, inlet, glass and exhaust views"
    )
    parser.add_argument("regs", nargs="*")
    args = parser.parse_args()
    if args.bake:
        bake()
    if args.folder:
        render(args.folder, args.regs, args.details)
