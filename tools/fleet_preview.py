"""Render the registration gallery directly from the same rig and shader as the studio."""

import argparse
from math import cos, radians, sin

from panda3d.core import Filename, Vec3

from src.fleet import FLEET
from src.hangar import Hangar
from src.mesh import ROOT


def gallery(regs):
    folder = ROOT / "docs" / "fleet"
    folder.mkdir(exist_ok=True)
    g = Hangar(True, "1344x616")
    g.ui.hide()
    try:
        for reg in sorted(regs, key=lambda r: FLEET[r]["mesh"]):
            g.choose(reg)
            jet = g.jet
            a = jet.spec
            for f in (0, 0.5, 1):
                g.f.gear = f
                jet.update(g.f, 0)
            lo, hi = jet.root.getTightBounds()
            # Running envelope check catches e.g. floating gear and stray geometry.
            if (
                max(
                    abs(hi[i] - lo[i] - a[key])
                    for i, key in enumerate(("span", "length", "height"))
                )
                > 0.06
                or abs(lo.z) > 0.01
            ):
                raise ValueError((reg, lo, hi))
            if len(jet.fans) != a["engines"] or jet.reg != reg:
                raise ValueError(reg)
            angle = radians(-69)
            elevation = radians(8)
            size = max(a["length"], a["span"] * 0.96)
            distance = size * 1.53
            target = Vec3(-0.018 * size, 0.012 * size, a["height"] * 0.415)
            g.camLens.setFilmOffset(0, 0)
            g.camera.setPos(
                target
                + Vec3(sin(angle) * cos(elevation), cos(angle) * cos(elevation), sin(elevation))
                * distance
            )
            g.camera.lookAt(target)
            g.studio_shadows()
            g.lighting.update(target, g.camera.getPos(), 0)
            for _ in range(3):
                g.graphicsEngine.renderFrame()
            if not g.win.saveScreenshot(Filename.fromOsSpecific(str(folder / (reg + ".png")))):
                raise OSError(reg)
            print(reg, a["type"], len(jet.axles) * 2, "wheels", flush=True)
    finally:
        g.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("regs", nargs="*")
    gallery(parser.parse_args().regs or FLEET)
