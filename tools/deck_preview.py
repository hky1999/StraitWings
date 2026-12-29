"""Render the actual cockpit for each series using the desktop game camera."""

import sys

from panda3d.core import Filename

from src.fleet import FLEET
from src.flight import Controls
from src.game import Game
from src.mesh import ROOT


def main(keys):
    g = Game(capture=True, device="CPU", size="1200x720")
    out = ROOT / "docs/design/cockpit"
    out.mkdir(parents=True, exist_ok=True)
    try:
        seen = set()
        for reg in keys:
            series = FLEET[reg]["series"]
            if series in seen:
                continue
            seen.add(series)
            g.change_aircraft(reg)
            g.reset(True)
            g.view = 1
            for _ in range(120):
                g.f.step(Controls())
            assert g.jet.spec["mesh"] == g.f.mesh == g.cockpit.spec.mesh == g.f.dynamics.spec.mesh
            g.refresh(0.10)
            g.hud.root.hide()
            for _ in range(4):
                g.graphicsEngine.renderFrame()
            path = out / (series.replace(" ", "-") + ".png")
            if not g.win.saveScreenshot(Filename.fromOsSpecific(str(path))):
                raise OSError(path)
            print(reg, series, g.f.spec.model, flush=True)
    finally:
        g.destroy()


if __name__ == "__main__":
    main(sys.argv[1:] or FLEET)
