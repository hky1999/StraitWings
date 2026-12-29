"""Compare sub-pixel motion at altitude with and without logarithmic depth."""

import numpy as np
from panda3d.core import Shader

from src.game import Game
from src.mesh import ROOT


def main():
    g = Game(capture=True, device="CPU", size="1280x720")
    try:
        g.hud.root.hide()
        g.jet.root.hide()
        g.camLens.setFov(55)
        g.camera.setHpr(0, -90, 0)

        def shot(offset):
            g.camera.setPos(-104 + offset, 1250, 810)
            g.lighting.update(g.jet.root.getPos(), g.camera.getPos(), 0.0)
            for _ in range(3):
                g.graphicsEngine.renderFrame()
            tex = g.win.getScreenshot()
            return (
                np.frombuffer(tex.getRamImageAs("RGB"), np.uint8)
                .reshape(720, 1280, 3)
                .astype(np.int16)
            )

        folder = ROOT / "src/shaders"
        vertex = (folder / "world.vert").read_text()
        fragment = (folder / "world.frag").read_text()
        for name, code in [
            ("log", fragment),
            (
                "standard",
                fragment.replace("gl_FragDepth=log2(1.+1./gl_FragCoord.w)/log2(74001.);", ""),
            ),
        ]:
            g.render.setShader(Shader.make(Shader.SL_GLSL, vertex, code))
            last = shot(0)
            counts = []
            for i in range(1, 9):
                current = shot(i * 0.02)
                counts.append(int((abs(current - last).max(axis=2) > 35).sum()))
                last = current
            print(name, "pixels with >35 channel step", counts, np.mean(counts))
    finally:
        g.coach.close()
        g.destroy()


if __name__ == "__main__":
    main()
