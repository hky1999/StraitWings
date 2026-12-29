"""Mesh exchange with the offline Blender build. Hierarchy order is part of the contract."""

import json

import numpy as np
from panda3d.core import Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat

from .mesh import ROOT

MODEL = ROOT / "assets" / "B-5487.mesh.npz"


def walk(root):
    records = []

    def visit(path, parent):
        index = len(records)
        records.append((path, parent))
        for child in path.getChildren():
            visit(child, index)

    visit(root, -1)
    return records


def apply_blender(root, model=MODEL):
    records = walk(root)
    with np.load(model, allow_pickle=False) as pack:
        meta = json.loads(pack["manifest"].item())
        # Legacy archives stored the reference registration as the root node.
        meta["tree"][0][0] = root.getName()
        if meta["tree"] != [[p.getName(), k] for p, k in records]:
            raise ValueError("Rebuild B-5487.mesh.npz after changing the rig")
        for k, record in enumerate(meta["meshes"]):
            name, idx, parent = record
            if idx < 0:
                node = GeomNode(name)
                records[parent][0].attachNewNode(node)
            else:
                path = records[idx][0]
                node = path.node()
                node.removeAllGeoms()
            data = pack[str(k)]
            count = len(data) // 36
            buf = GeomVertexData(name, GeomVertexFormat.getV3n3c4t2(), Geom.UHStatic)
            buf.setNumRows(count)
            buf.modifyArray(0).modifyHandle().setData(data.tobytes())
            tris = GeomTriangles(Geom.UHStatic)
            tris.addNextVertices(count)
            geom = Geom(buf)
            geom.addPrimitive(tris)
            node.addGeom(geom)
    root.setTwoSided(True)
    root.setTag("model_source", "Blender")
