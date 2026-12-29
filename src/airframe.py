"""Assemble one unpainted rig, then bind a replaceable finish to its material slots."""

from math import pi

from . import reverser
from .design import SHAPES
from .fleet import DEFAULT, repaint_key, resolve
from .ng import Narrowbody, cabin_glazing
from .ng import windscreen as windscreen
from .paint import apply_finish
from .transport import Transport


class Airframe:
    def __init__(self, parent, use_blender=True, reg=DEFAULT):
        self.shape = SHAPES[resolve(reg)["mesh"]]
        self.root = parent.attachNewNode(self.shape["mesh"])
        self.use_blender = use_blender
        self.rotation = 0
        self.key = None
        if self.shape["series"] in ("737-800", "737 MAX 8"):
            self.rig = Narrowbody(self.root, self.shape)
            self.variant = None
            if use_blender and self.shape["series"] == "737-800":
                from .model_io import MODEL, apply_blender

                if MODEL.exists():
                    apply_blender(self.root)
            cabin_glazing(self.root)
        else:
            self.variant = self.rig = Transport(self.root, self.shape)
        reverser.install(self)
        self.paint(reg)

    def __getattr__(self, attr):
        return getattr(self.rig, attr)

    def switch(self, reg):
        if self.key == reg:
            return self
        if self.shape["mesh"] == resolve(reg)["mesh"]:
            self.paint(reg)
            return self
        replacement = Airframe(self.root.getParent(), self.use_blender, reg)
        self.root.removeNode()
        return replacement

    def repaint(self, airline):
        self.paint(repaint_key(self.key, airline))

    def paint(self, reg):
        if self.key == reg:
            return
        info = resolve(reg)
        if self.shape["mesh"] != info["mesh"]:
            raise ValueError("A different mesh requires a new Airframe")
        apply_finish(self.root, reg)
        self.key = reg
        self.spec = info
        self.reg = info["registration"]
        self.root.setName(self.reg)

    def update(self, f, dt):
        self.root.setPos(f.x, f.y, f.z + 0.005)
        self.root.setHpr(-f.yaw, f.pitch, f.bank)
        if not f.airborne and f.gear > 0.99:
            for axle, r in self.axles:
                axle.setP((axle.getP() - dt * f.v * 180 / (pi * r)) % 360)
        self.rotation = (self.rotation + dt * (110 + 2270 * f.power)) % 360
        for fan in self.fans:
            fan.setR(self.rotation)
        self.rig.update(f)
        reverser.deploy(self, f)
