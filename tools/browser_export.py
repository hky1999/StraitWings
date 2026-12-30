"""Generate a browser-ready GLB from the desktop geometry, materials and hinge curves."""

import gzip
import io
import json
import struct

import numpy as np
from panda3d.core import GeomNode, NodePath
from PIL import Image

from src.airframe import Airframe
from src.flight import Flight
from src.mesh import ROOT
from src.model_io import walk

OUT = ROOT / "web/assets"
REG = "B-5487"


def pose(n):
    v, q = n.getPos(), n.getQuat()
    return [round(a, 7) for a in (v.x, v.z, -v.y, q.getI(), q.getK(), -q.getJ(), q.getR())]


def main(airframe=None, target=None):
    OUT.mkdir(exist_ok=True, parents=True)
    jet = airframe or Airframe(NodePath("export"), reg=REG)
    nodes = walk(jet.root)
    doc = {
        "asset": {"version": "2.0", "generator": "Strait Wings / desktop rig"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [],
        "meshes": [],
        "bufferViews": [],
        "accessors": [],
        "materials": [],
        "textures": [],
        "images": [],
    }
    binary = bytearray()

    def view(data):
        binary.extend(b"\0" * ((-len(binary)) % 4))
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)})
        binary.extend(data)
        return len(doc["bufferViews"]) - 1

    def acc(data, kind, component=5126, position=False):
        item = {
            "bufferView": view(data.tobytes()),
            "count": len(data),
            "type": kind,
            "componentType": component,
        }
        if position:
            item.update(min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist())
        if component == 5121:
            item["normalized"] = True
        doc["accessors"].append(item)
        return len(doc["accessors"]) - 1

    textures = {}

    def material(path):
        t = path.getTexture()
        key = t or (path.getName() if path.getName() in ("windscreen", "canopy") else "metal")
        if t and target:
            key = ("slot", path.getName(), path.getTag("side"))
        if key in textures:
            return textures[key]
        pbr = {"metallicFactor": 0.07, "roughnessFactor": 0.55}
        mat = {
            "pbrMetallicRoughness": pbr,
            "doubleSided": True,
            "name": path.getName() + path.getTag("side"),
        }
        if t and target:
            mat["extras"] = {"slot": mat["name"]}
        elif t:
            im = Image.frombytes(
                "RGBA", (t.getXSize(), t.getYSize()), bytes(t.getRamImageAs("RGBA"))
            ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            buf = io.BytesIO()
            im.convert("RGB").save(buf, format="PNG")
            doc["images"].append({"bufferView": view(buf.getvalue()), "mimeType": "image/png"})
            doc["textures"].append({"source": len(doc["images"]) - 1})
            pbr["baseColorTexture"] = {"index": len(doc["textures"]) - 1}
        elif key in ("windscreen", "canopy"):
            pbr.update(roughnessFactor=0.12, metallicFactor=0.35)
            if path.getName() == "canopy":
                mat["alphaMode"] = "BLEND"
                pbr["baseColorFactor"] = [1, 1, 1, 0.49]
        idx = len(doc["materials"])
        textures[key] = idx
        doc["materials"].append(mat)
        return idx

    jet.update(Flight(y=0, flaps=0, airborne=True, mesh=jet.shape["mesh"]), 0)
    for i, (path, parent) in enumerate(nodes):
        name = path.getName()
        tr = pose(path)
        entry = {
            "name": f"part{i}",
            "extras": {"part": name},
            "translation": tr[:3],
            "rotation": tr[3:],
        }
        doc["nodes"].append(entry)
        if parent >= 0:
            doc["nodes"][parent].setdefault("children", []).append(i)
        n = path.node()
        if not isinstance(n, GeomNode):
            continue
        g = n.getGeom(0)
        raw = g.getVertexData().getArray(0).getHandle().getData()
        verts = np.frombuffer(
            raw, dtype=[("p", "<3f"), ("n", "<3f"), ("c", "u1", 4), ("uv", "<2f")]
        )
        uniq, indices = np.unique(verts, return_inverse=True)
        prim = g.getPrimitive(0).decompose()
        idx = indices.reshape(-1)[
            np.array([prim.getVertex(k) for k in range(prim.getNumVertices())])
        ]
        compact = len(uniq) < 65536

        def conv(a):
            return (a[:, [0, 2, 1]] * [1, 1, -1]).astype("<f4")

        normal = conv(uniq["n"])
        bad = np.linalg.norm(normal, axis=1) < 0.2
        normal[bad] = [0, 1, 0]
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        color = uniq["c"].copy()
        color[:, :3] = np.round(255 * (color[:, :3] / 255.0) ** 2.2).astype("u1")
        attrs = {
            "POSITION": acc(conv(uniq["p"]), "VEC3", position=True),
            "NORMAL": acc(normal, "VEC3"),
            "COLOR_0": acc(color, "VEC4", 5121),
        }
        if path.getTexture():
            uv = uniq["uv"].copy()
            uv[:, 1] = 1 - uv[:, 1]
            attrs["TEXCOORD_0"] = acc(uv, "VEC2")
        entry["mesh"] = len(doc["meshes"])
        doc["meshes"].append(
            {
                "primitives": [
                    {
                        "indices": acc(
                            idx.astype("<u2" if compact else "<u4"),
                            "SCALAR",
                            5123 if compact else 5125,
                        ),
                        "attributes": attrs,
                        "material": material(path),
                    }
                ]
            }
        )
    for key, samples in {
        "gear": np.linspace(0, 1, 21).tolist(),
        "flaps": [0, 1, 2, 5, 8, 15, 25, 30, 40],
        "aileron": [-1, 0, 1],
        "elevator": [-1, 0, 1],
        "rudder": [-1, 0, 1],
        "spoilers": [0, 1],
        "reverse": [0, 1],
        "trim": [-4, 0, 6],
    }.items():
        frames = []
        for value in samples:
            f = Flight(y=0, flaps=0, airborne=key != "spoilers", mesh=jet.shape["mesh"])
            setattr(f, key, value)
            jet.update(f, 0)
            frames.append([pose(p) for p, _ in nodes])
        for j, series in enumerate(zip(*frames, strict=True)):
            if any(x != series[0] for x in series):
                extra = doc["nodes"][j]["extras"]
                if jet.military and extra.get("drive"):
                    extra.setdefault("mix", {})[key] = list(zip(samples, series, strict=True))
                    continue
                if extra.get("drive") == "flaps" and key == "aileron":
                    extra["droop"] = extra["curve"]
                extra["drive"] = key
                extra["curve"] = list(zip(samples, series, strict=True))
    doc["buffers"] = [{"byteLength": len(binary)}]
    packed = target is not None
    if packed:
        doc.pop("images")
        doc.pop("textures")
    meta = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    meta += b" " * ((-len(meta)) % 4)
    binary.extend(b"\0" * ((-len(binary)) % 4))
    target = target or OUT / f"{REG}.glb"
    data = (
        struct.pack("<4s4I", b"glTF", 2, 28 + len(meta) + len(binary), len(meta), 0x4E4F534A)
        + meta
        + struct.pack("<II", len(binary), 0x004E4942)
        + binary
    )
    target.write_bytes(gzip.compress(data, compresslevel=5, mtime=0) if packed else data)
    print(target, target.stat().st_size, "bytes", len(nodes), "nodes", len(doc["meshes"]), "meshes")


if __name__ == "__main__":
    main()
