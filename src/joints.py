"""Shared aircraft materials and rigid joints."""

from panda3d.core import Quat, Vec3

METAL = (157, 172, 184)
ALLOY = (204, 212, 219)
TIRE = (24, 26, 34)
DARK = (47, 57, 68)
GLASS = (20, 43, 63)


class Hinge:
    def __init__(self, parent, name, a, b):
        self.pt = Vec3(*a)
        self.axis = (Vec3(*b) - self.pt).normalized()
        self.node = parent.attachNewNode(name)
        self.content = self.node.attachNewNode("parts")
        self.content.setPos(-self.pt)
        self.set(0)

    def set(self, angle, shift=(0, 0, 0)):
        q = Quat()
        q.setFromAxisAngle(angle, self.axis)
        self.node.setQuat(q)
        self.node.setPos(self.pt + Vec3(*shift))
