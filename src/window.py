"""Shared high-DPI window settings for the simulator and model inspector."""

import ctypes
from math import atan, degrees, radians, tan

from panda3d.core import WindowProperties, loadPrcFileData


class DesktopWindow:
    def configure(self, title, size, capture):
        user = ctypes.windll.user32
        user.SetProcessDPIAware()
        self.native = w, h = (user.GetSystemMetrics(0), user.GetSystemMetrics(1))
        self.fullscreen = False
        sw, sh = (w, h) if capture else (int(w * 0.84), int(h * 0.82))
        if size:
            sw, sh = map(int, size.lower().split("x"))
        loadPrcFileData(
            "",
            f"""
            window-title {title}
            win-size {sw} {sh}
            win-origin {max(0, (w - sw) // 2)} {max(0, (h - sh) // 2)}
            undecorated false
            fullscreen false
            win-fixed-size false
            framebuffer-multisample false
            multisamples 0
            gl-version 3 3
            textures-power-2 none
            depth-bits 24
            show-frame-rate-meter false
            sync-video true
            notify-level warning
        """,
        )
        if capture:
            loadPrcFileData("", "window-type offscreen\naudio-library-name null\nsync-video false")

    def enable_samples(self):
        from direct.filter.FilterManager import FilterManager
        from panda3d.core import AntialiasAttrib, FrameBufferProperties

        self.filters = FilterManager(self.win, self.cam)
        fb = FrameBufferProperties()
        fb.setMultisamples(4)
        fb.setDepthBits(24)
        quad = self.filters.renderSceneInto(fbprops=fb)
        self.samples = 0
        if quad is not None:
            quad.setColor(1, 1, 1, 1)
            self.samples = self.filters.buffers[0].getFbProperties().getMultisamples()
            self.render.setAntialias(AntialiasAttrib.MMultisample)
            self.lighting.buffer.setSort(-2000)

    def resize(self):
        if not hasattr(self.win, "requestProperties"):
            return
        props = WindowProperties()
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            old = self.win.getProperties()
            self.saved = (old.getXOrigin(), old.getYOrigin(), old.getXSize(), old.getYSize())
            props.setOrigin(0, 0)
            props.setSize(*self.native)
        else:
            x, y, w, h = self.saved
            props.setSize(w, h)
            props.setOrigin(x, y)
        props.setUndecorated(self.fullscreen)
        props.setFixedSize(False)
        self.win.requestProperties(props)

    def field(self, horizontal, reference=1.6):
        aspect = self.getAspectRatio()
        k = max(1, aspect / reference)
        self.camLens.setFov(degrees(2 * atan(k * tan(radians(horizontal) * 0.5))))
