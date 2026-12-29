"""Recreate the starboard root close-up and compare the two 737 rigs."""

import argparse
from math import cos, radians, sin

from panda3d.core import Filename, Vec3

from src.hangar import Hangar
from src.mesh import ROOT


def main(name, regs):
    folder = ROOT / ".local" / name
    folder.mkdir(parents=True, exist_ok=True)
    game = Hangar(True, "1120x720")
    game.ui.hide()

    def view(label, x, y, z, az, el, d):
        az, el = radians(az), radians(el)
        look = Vec3(x, y, z)
        game.jet.update(game.f, 0)
        game.camLens.setFilmOffset(0, 0)
        game.camera.setPos(look + Vec3(sin(az) * cos(el), cos(az) * cos(el), sin(el)) * d)
        game.camera.lookAt(look)
        game.studio_shadows()
        game.lighting.update(look, game.camera.getPos(), 0)
        for _ in range(3):
            game.graphicsEngine.renderFrame()
        path = folder / f"{game.jet.reg}-{label}.png"
        assert game.win.saveScreenshot(Filename.fromOsSpecific(str(path)))

    try:
        for reg in regs:
            game.choose(reg)
            game.reset()
            f = game.f
            for n in (0, 5, 15, 30, 40):
                f.flaps = n
                f.gear = 1 - n / 40
                view(f"root-{n}", 2.25, -0.09, 2.42, 105, 13, 10.6)
                if n in (0, 30, 40):
                    view(f"top-{n}", 3.6, -0.51, 2.3, 147, 37, 10.6)
                    view(f"back-{n}", 3.2, -0.8, 2.1, 176, -10, 12)
                if n == 40:
                    view("port", -2.25, -0.09, 2.42, -105, 13, 9.5)
                    view("belly", 0, -0.15, 1.5, 161, -55, 12)
                    view("trailing", 6.7, -1.1, 2.2, 155, 10, 21)
            f.flaps = 0
            f.gear = 1
            for side in (-1, 1):
                view(f"title{side}", side * 1.75, 8.7, 3.04, 90 * side, 1, 27)
                view(f"nose{side}", side * 1.0, 15.6, 3.06, 57 * side, 1, 15)
            print(reg, flush=True)
    finally:
        game.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("regs", nargs="*", default=["B-1395", "B-5487"])
    args = parser.parse_args()
    main(args.folder, args.regs)
