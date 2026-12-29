"""Build editable neutral rig input and a matching animation sample in local space."""

import argparse
import json

import numpy as np
from panda3d.core import Filename, GeomNode, NodePath

from src.airframe import Airframe
from src.airshow import MILITARY
from src.fleet import DEFAULT, FLEET
from src.flight import Flight
from src.mesh import ROOT
from src.model_io import walk

STAGE = ROOT / ".local" / "stage"


def pose(path):
    q = path.getQuat()
    return [list(path.getPos()), [q.getR(), q.getI(), q.getJ(), q.getK()]]


def main(reg=DEFAULT):
    stage = STAGE if reg == DEFAULT else STAGE / reg
    stage.mkdir(exist_ok=True, parents=True)
    jet = Airframe(NodePath("stage"), use_blender=False, reg=reg)
    jet.update(Flight(mesh=jet.shape["mesh"], flaps=0, flap_index=0, y=0), 0)
    jet.root.setPos(0, 0, 0)
    nodes = walk(jet.root)
    scene = []
    maps = {}
    for i, (path, parent) in enumerate(nodes):
        item = {"name": path.getName(), "parent": parent, "pose": pose(path)}
        n = path.node()
        if isinstance(n, GeomNode):
            g = n.getGeom(0)
            raw = g.getVertexData().getArray(0).getHandle().getData()
            rows = np.frombuffer(
                raw, dtype=[("xyz", "<f4", 3), ("n", "<f4", 3), ("rgba", "u1", 4), ("uv", "<f4", 2)]
            )
            item["coords"] = rows["xyz"].tolist()
            item["normals"] = rows["n"].tolist()
            item["rgba"] = rows["rgba"].tolist()
            item["uv"] = rows["uv"].tolist()
            tri = g.getPrimitive(0).decompose()
            item["tris"] = (
                np.array([tri.getVertex(j) for j in range(tri.getNumVertices())])
                .reshape(-1, 3)
                .tolist()
            )
            tex = path.getTexture()
            if tex:
                if tex not in maps:
                    maps[tex] = f"map-{i}.png"
                    if not tex.write(Filename.fromOsSpecific(str(stage / maps[tex]))):
                        raise RuntimeError("UV image conversion failed")
                item["texture"] = maps[tex]
        scene.append(item)
    jet.update(
        Flight(
            mesh=jet.shape["mesh"],
            y=0,
            flaps=30,
            aileron=0.75,
            elevator=0.55,
            trim=1,
            rudder=0.6,
            gear=0,
        ),
        0,
    )
    jet.root.setPos(0, 0, 0)
    for entry, (path, _) in zip(scene, nodes, strict=True):
        entry["pose2"] = pose(path)
    (stage / "rig.json").write_text(json.dumps(scene, separators=(",", ":")))
    print(len(nodes), "nodes", len(maps), "UV images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reg", choices=[*FLEET, *MILITARY], nargs="?", default=DEFAULT)
    main(parser.parse_args().reg)
