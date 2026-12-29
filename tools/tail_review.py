"""Render both sides of the same fin with a fixed, neutral rudder."""

import argparse

from panda3d.core import Filename, Vec3

from src.fleet import AIRLINES, FLEET
from src.hangar import Hangar
from src.mesh import ROOT

EXAMPLES = {paint: next(r for r, a in FLEET.items() if a["paint"] == paint) for paint in AIRLINES}
EXAMPLES.update(hainan="B-1728", eastern="B-305X", china="B-1395")


def inspect(regs):
    folder = ROOT / "docs" / "design" / "liveries"
    folder.mkdir(parents=True, exist_ok=True)
    g = Hangar(True, "800x560")
    g.ui.hide()
    try:
        for reg in regs:
            g.choose(reg)
            g.reset()
            spec = g.jet.spec
            h, length = spec["height"], spec["length"]
            g.jet.update(g.f, 0)
            for side, label in ((-1, "left"), (1, "right")):
                pos = Vec3(0, -length * 0.407, h * 0.676)
                g.camLens.setFilmOffset(0, 0)
                g.camera.setPos(pos + Vec3(side * h * 1.56, -h * 0.07, 0.04 * h))
                g.camera.lookAt(pos)
                g.studio_shadows()
                g.lighting.update(pos, g.camera.getPos(), 0)
                for _ in range(3):
                    g.graphicsEngine.renderFrame()
                path = folder / f"{reg}-{label}.png"
                if not g.win.saveScreenshot(Filename.fromOsSpecific(str(path))):
                    raise OSError(path)
            print(reg, spec["paint"], flush=True)
    finally:
        g.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registrations", nargs="*")
    inspect(parser.parse_args().registrations or [*EXAMPLES.values(), "B-1020", "B-207U"])
