"""Small batched parametric mesh builder. One draw call per material or joint."""

from functools import lru_cache
from math import cos, sin, tau
from pathlib import Path

from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    SamplerState,
    Texture,
    Vec3,
)
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
WHITE = (255, 255, 255)
UV = ((0, 0), (1, 0), (1, 1), (0, 1))


@lru_cache(None)
def font(size, face="msyhbd.ttc"):
    fonts = Path("C:/Windows/Fonts")
    if face == "STXINGKA.TTF" and not (fonts / face).is_file():
        face = "simkai.ttf" if (fonts / "simkai.ttf").is_file() else "msyhbd.ttc"
    return ImageFont.truetype(str(fonts / face), size)


def texture(pic, mip=True):
    t = Texture()
    t.setup2dTexture(*pic.size, Texture.TUnsignedByte, Texture.FRgba8)
    t.setRamImage(pic.convert("RGBA").tobytes("raw", "BGRA", 0, -1))
    t.setMagfilter(SamplerState.FTLinear)
    t.setMinfilter(SamplerState.FTLinearMipmapLinear if mip else SamplerState.FTLinear)
    if mip:
        t.setAnisotropicDegree(8)
    return t


class Mesh:
    def __init__(self):
        self.buf = GeomVertexData("mesh", GeomVertexFormat.getV3n3c4t2(), Geom.UHStatic)
        self.p, self.n, self.c, self.uv = [
            GeomVertexWriter(self.buf, name) for name in ("vertex", "normal", "color", "texcoord")
        ]
        self.tris = GeomTriangles(Geom.UHStatic)
        self.count = 0

    def vertex(self, point, normal, col, st):
        self.p.addData3f(*point)
        self.n.addData3f(*normal)
        self.c.addData4f(col[0] / 255, col[1] / 255, col[2] / 255, 1)
        self.uv.addData2f(*st)
        self.count += 1

    def face(self, points, col, uv=UV, normal=None):
        i = self.count
        a, b, c = [Vec3(*p) for p in points[:3]]
        n = normal if normal is not None else (b - a).cross(c - a).normalized()
        for p, st in zip(points, uv, strict=False):
            self.vertex(p, n, col, st)
        self.tris.addVertices(i, i + 1, i + 2)
        if len(points) == 4:
            self.tris.addVertices(i, i + 2, i + 3)

    def grid(self, rows, col, uvs=None, loop=False, normal_at=None):
        base = self.count
        w = len(rows[0])
        h = len(rows)
        for i, row in enumerate(rows):
            for j, p in enumerate(row):
                left = (j - 1) % (w - 1) if loop else max(0, j - 1)
                right = (j + 1) % (w - 1) if loop else min(w - 1, j + 1)
                across = Vec3(*row[right]) - Vec3(*row[left])
                along = Vec3(*rows[min(i + 1, h - 1)][j]) - Vec3(*rows[max(0, i - 1)][j])
                normal = normal_at(p) if normal_at else across.cross(along).normalized()
                self.vertex(p, normal, col, uvs[i][j] if uvs else (j / (w - 1), i / (h - 1)))
                if i and j:
                    a = base + (i - 1) * w + j - 1
                    self.tris.addVertices(a, a + 1, a + w + 1)
                    self.tris.addVertices(a, a + w + 1, a + w)

    def box(self, center, size, col):
        x, y, z = center
        a, b, c = (v / 2 for v in size)
        base = [
            (x - a, y - b, z - c),
            (x + a, y - b, z - c),
            (x + a, y + b, z - c),
            (x - a, y + b, z - c),
        ]
        top = [(i, j, z + c) for i, j, _ in base]
        self.face(base[::-1], col)
        self.face(top, col)
        for i in range(4):
            self.face([base[i - 1], base[i], top[i], top[i - 1]], col)

    def tube(self, start, end, radius, col, n=12, tip=None, caps=True):
        a, b = Vec3(*start), Vec3(*end)
        d = (b - a).normalized()
        u = d.cross(Vec3(0, 0, 1) if abs(d.z) < 0.95 else Vec3(0, 1, 0)).normalized()
        v = d.cross(u)
        ring = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n + 1)]
        rows = [
            [p + t * r for t in ring] for p, r in [(a, radius), (b, radius if tip is None else tip)]
        ]
        self.grid(rows, col, loop=True)
        if caps:
            for i in range(n):
                self.face([a, rows[0][i + 1], rows[0][i]], col)
                self.face([b, rows[1][i], rows[1][i + 1]], col)

    def finish(self, parent, name="part", tex=None, kind=None):
        g = Geom(self.buf)
        g.addPrimitive(self.tris)
        gn = GeomNode(name)
        gn.addGeom(g)
        path = parent.attachNewNode(gn)
        path.setTwoSided(True)
        if tex is not None:
            path.setTexture(tex)
        if kind is not None:
            path.setShaderInput("kind", float(kind))
        return path
