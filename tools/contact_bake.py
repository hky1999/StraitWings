"""Bake ground support points from the assembled game meshes. Run after geometry edits."""

import json
import math

import numpy as np
from panda3d.core import NodePath

from src.airframe import Airframe
from src.flight import Flight
from src.mesh import ROOT

from .airframe_review import SAMPLES


def vertices(root):
    rows = []
    for path in root.findAllMatches("**/+GeomNode"):
        if path.isHidden():
            continue
        mat = np.asarray(path.getMat(root), dtype=np.float32)
        for i in range(path.node().getNumGeoms()):
            data = path.node().getGeom(i).getVertexData()
            stride = data.getFormat().getArray(0).getStride() // 4
            points = np.frombuffer(data.getArray(0), np.float32).reshape(-1, stride)[:, :3]
            rows.append(points @ mat[:3, :3] + mat[3, :3])
    return np.concatenate(rows)


def measure(mesh, reg):
    jet = Airframe(NodePath("bake"), reg=reg)
    f = Flight(airborne=True, mesh=mesh, gear=1, flaps=0)
    jet.update(f, 0)
    wheels = [
        [round(abs(a.getX(jet.root)), 4), round(a.getY(jet.root), 4), round(r, 4)]
        for a, r in jet.axles
        if a.getX(jet.root) >= 0
    ]
    f.gear = 0
    jet.update(f, 0)
    xyz = vertices(jet.root)
    jet.root.removeNode()
    xyz[:, 0] = np.abs(xyz[:, 0])
    xyz = np.unique(xyz.round(4), axis=0)
    x, y, z = xyz.T.copy()
    indices = set()
    # Narrow fins and nozzle rims need a finer angular sweep than airliners.
    increment = 3 if jet.military else 6
    for bank in range(0, 181, increment):
        b = math.radians(bank)
        height = z * math.cos(b) - x * math.sin(b)
        for pitch in range(-90, 91, increment):
            a = math.radians(pitch)
            indices.add(int(np.argmin(height * math.cos(a) + y * math.sin(a))))
    # Exact limiting pitch of the lower aft shell, relative to the rear tyre.
    axle = min(wheels, key=lambda w: w[1])
    aft = y < axle[1] - 0.12 * jet.spec["length"]
    low, high = 0, 30
    for _ in range(20):
        p = math.radians((high + low) / 2)
        clearance = (y - axle[1]) * math.sin(p) + (z - axle[2]) * math.cos(p) + axle[2]
        idx = int(np.argmin(np.where(aft, clearance, np.inf)))
        if clearance[idx] < 0:
            high = math.degrees(p)
        else:
            low = math.degrees(p)
    indices.add(idx)
    points = [[round(float(c), 4) for c in xyz[i]] for i in sorted(indices)]
    print(mesh, round(low, 2), xyz[idx], axle, len(points), flush=True)
    return {
        "massKg": f.spec.mass,
        "pitchRadius": f.spec.pitch_radius,
        "wheels": wheels,
        "limit": round(low, 3),
        "tail": points[sorted(indices).index(idx)],
        "hull": points,
    }


if __name__ == "__main__":
    results = {mesh: measure(mesh, reg) for mesh, reg in SAMPLES.items()}
    out = ROOT / "web/assets/contacts.json"
    out.write_text(json.dumps(results, separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
