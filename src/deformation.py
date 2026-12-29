"""Bind a collision response to the posed aircraft, keeping the clean rig immutable."""

import numpy as np
from panda3d.core import Geom, GeomVertexData, Vec3

from .structure import RATE, beam, compression, displacement, mode


class Damage:
    def __init__(self, root, f):
        self.flight = f
        self.kind = mode(f)
        self.samples = compression(f)
        self.patches = []
        self.posed_only = []
        self.amount = None
        # Parent hinge and slider transforms have already run. Convert every
        # part to one reference frame, including windows and separate fairings.
        for path in root.findAllMatches("**/+GeomNode"):
            matrix = np.asarray(path.getMat(root), dtype=np.float32)
            node = path.node()
            for i in range(node.getNumGeoms()):
                original = node.getGeom(i).getVertexData()
                values = np.frombuffer(original.getArray(0), np.float32).reshape(-1, 9)
                xyz = values[:, :3] @ matrix[:3, :3] + matrix[3, :3]
                delta = displacement(f, xyz)
                flex = beam(xyz[:, 0], xyz[:, 1], f.spec.span, f.spec.length) * f.flex
                active = np.flatnonzero(np.any(delta != 0, axis=1))
                if not active.size and not np.any(flex):
                    continue
                # These joints are rigid. The inverse of their rotation is its transpose.
                rot = matrix[:3, :3]
                posed = values.copy()
                posed[:, :3] += flex[:, None] * rot[:, 2]
                geom = node.modifyGeom(i)
                working = GeomVertexData(original)
                if not active.size:
                    working.modifyArray(0).modifyHandle().setData(posed.tobytes())
                    geom.setVertexData(working)
                    node.markBoundsStale()
                    self.posed_only.append((node, geom, original))
                    continue
                xyz = xyz[active]
                delta = delta[active]
                n = values[active, 3:6] @ rot
                # First derivative of the inverse transpose. Preserve authored
                # smooth normals and the winding of the mirrored surfaces.
                dn = np.empty_like(n)
                for j in range(3):
                    xyz[:, j] += 0.003
                    gradient = (displacement(f, xyz) - delta) / 0.003
                    xyz[:, j] -= 0.003
                    dn[:, j] = -np.einsum("ij,ij->i", gradient, n)
                working.setUsageHint(Geom.UHDynamic)
                self.patches.append(
                    (node, geom, original, working, posed, active, delta @ rot.T, dn @ rot.T)
                )

    def apply(self, dt):
        f = self.flight
        f.damage_time += dt
        tick = min(len(self.samples) - 1, round(f.damage_time * RATE))
        amount = self.samples[tick]
        if amount == self.amount:
            return
        self.amount = amount
        for node, geom, _, working, posed, active, delta, dn in self.patches:
            updated = posed.copy()
            updated[active, :3] += amount * delta
            normals = posed[active, 3:6] + amount * dn
            updated[active, 3:6] = normals / np.maximum(
                1e-6, np.linalg.norm(normals, axis=1, keepdims=True)
            )
            working.modifyArray(0).modifyHandle().setData(updated.tobytes())
            geom.setVertexData(working)
            node.markBoundsStale()

    def focus(self):
        f = self.flight
        pt = np.array([f.impact], dtype=float)
        shift = displacement(f, pt)[0] * self.amount
        shift[2] += f.flex * beam(*f.impact[:2], f.spec.span, f.spec.length)
        return Vec3(*(pt[0] + shift))

    def restore(self):
        for node, geom, original, *_ in self.patches + self.posed_only:
            geom.setVertexData(original)
            node.markBoundsStale()
        self.patches.clear()
        self.posed_only.clear()
