"""Render the same native 777 nose from both Emirates reference angles and head on."""

from panda3d.core import Filename, Vec3

from src.hangar import Hangar
from src.mesh import ROOT


def main():
    g = Hangar(True, "1240x720")
    g.ui.hide()
    try:
        dest = ROOT / "docs/design"
        for reg, az, name in (
            ("A6-ECM", -56, "quarter"),
            ("A6-ECM", 55, "after"),
            ("A6-ENM", 7, "front"),
            ("A6-EQF", 90, "profile"),
            ("B-1429", 56, "quarter"),
        ):
            g.choose(reg)
            g.preset(3)
            g.target = Vec3(0, g.jet.spec["length"] * 0.5 - 2.81, 5.94)
            g.dist = 8.96
            g.az = az
            g.el = 1.2
            g.refresh(0)
            g.camLens.setFilmOffset(0, 0)
            for _ in range(4):
                g.graphicsEngine.renderFrame()
            filename = dest / f"{reg}-{name}.png"
            if not g.win.saveScreenshot(Filename.fromOsSpecific(str(filename))):
                raise OSError(filename)
    finally:
        g.destroy()


if __name__ == "__main__":
    main()
