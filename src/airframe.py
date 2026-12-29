"""Assemble one unpainted rig, then bind a replaceable finish to its material slots."""

from math import pi

from . import reverser
from .airshow import AIRSHOW
from .contact import pivot, wheel_plane
from .deformation import Damage
from .design import SHAPES
from .fleet import DEFAULT, repaint_key, resolve
from .ng import Narrowbody, cabin_glazing
from .ng import windscreen as windscreen
from .paint import apply_finish
from .transport import Transport


class Airframe:
    def __init__(self, parent, use_blender=True, reg=DEFAULT):
        mesh = resolve(reg)["mesh"]
        self.shape = AIRSHOW.get(mesh) or SHAPES[mesh]
        self.military = mesh in AIRSHOW
        self.root = parent.attachNewNode(self.shape["mesh"])
        self.use_blender = use_blender
        self.rotation = 0
        self.damage = None
        self.settled = None
        self.key = None
        if self.military:
            from .military import DisplayRig

            self.rig = DisplayRig(self.root, self.shape)
            self.variant = None
        elif self.shape["series"] in ("737-800", "737 MAX 8"):
            self.rig = Narrowbody(self.root, self.shape)
            self.variant = None
            cabin_glazing(self.root)
        else:
            self.variant = self.rig = Transport(self.root, self.shape)
        if not self.military:
            reverser.install(self)
        # Stage and runtime must enumerate the same mesh hierarchy, including
        # the cabin glazing, wing saddle and deployable parts.
        if use_blender and self.shape["series"] == "737-800":
            from .model_io import MODEL, apply_blender

            if MODEL.exists():
                apply_blender(self.root)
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
        if self.military:
            from .milpaint import finish

            finish(self.root, reg)
        else:
            apply_finish(self.root, reg)
        self.key = reg
        self.spec = info
        self.reg = info["registration"]
        self.root.setName(self.reg)

    def update(self, f, dt):
        if self.damage and (not f.impact or self.damage.flight is not f):
            self.damage.restore()
            self.damage = self.settled = None
        elapsed = dt
        if f.end:
            dt = 0
        z = f.z + pivot(f)
        if f.gear >= 0.995 and f.airborne and f.z < 7 and (f.pitch or f.bank):
            z = max(z, wheel_plane(f.mesh, f.pitch, f.bank))
        self.root.setPos(f.x, f.y, z + 0.005)
        self.root.setHpr(-f.yaw, f.pitch, f.bank)
        if not f.airborne and f.gear > 0.99:
            for axle, r in self.axles:
                axle.setP((axle.getP() - dt * f.v * 180 / (pi * r)) % 360)
        self.rotation = (self.rotation + dt * (110 + 2270 * f.power)) % 360
        for fan in self.fans:
            fan.setR(self.rotation)
        self.rig.update(f)
        if not self.military:
            reverser.deploy(self, f)
        if f.impact:
            if not self.damage:
                self.damage = Damage(self.root, f)
            self.damage.apply(elapsed)
        # In flight the vertex shader and collision hull share a bending mode.
        # On impact the posed flex is baked into the deforming geometry.
        flex = 0 if f.end else f.flex
        self.root.setShaderInput("wingBend", flex, f.spec.span, f.spec.length, 0.0)
        if flex:
            self.root.setShaderInput("bodyFromWorld", self.root.getTop().getMat(self.root))
        # Keep real vertices above the ground through compression and rebound.
        if f.end and not f.airborne:
            key = (
                id(f),
                f.pitch,
                f.bank,
                f.gear,
                f.flaps,
                f.spoilers,
                self.damage.amount if self.damage else None,
            )
            if not self.settled or key != self.settled[0]:
                bottom = self.root.getTightBounds(self.root.getParent())[0].z
                self.settled = key, self.root.getZ() + 0.026 - bottom
            self.root.setZ(self.settled[1])
        else:
            self.settled = None
