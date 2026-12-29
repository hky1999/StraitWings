import numpy as np
from panda3d.core import (
    BitMask32,
    Mat4,
    OrthographicLens,
    RenderState,
    SamplerState,
    Shader,
    ShaderAttrib,
    Vec3,
)
from PIL import Image

from .mesh import ROOT, Mesh, texture


class Daylight:
    """Directional sunlight with a moving orthographic shadow map over the player."""

    def __init__(self, game):
        self.root = game.render
        self.root.setTexture(texture(Image.new("RGB", (2, 2), "white")))
        self.root.setShaderInput("kind", 0.0)
        self.root.setShaderInput("wingBend", 0.0, 1.0, 1.0, 0.0)
        self.root.setShaderInput("bodyFromWorld", Mat4.identMat())
        self.root.setShaderInput("studioGear", 0.0, 0.0, 0.0, 0.0)
        self.root.setShaderInput("studioBody", 1.0, 0.0, 0.0, 0.0)
        self.root.setShaderInput("siteShade", self.root.getTexture())
        noise = np.random.default_rng(5487).integers(0, 256, (512, 512), dtype=np.uint8)
        self.root.setShaderInput("randomMap", texture(Image.fromarray(noise)))
        s = ROOT / "src/shaders"
        vertex = (s / "world.vert").read_text()
        self.root.setShader(Shader.make(Shader.SL_GLSL, vertex, (s / "world.frag").read_text()))
        self.sun = Vec3(0.68, 0.46, 0.67).normalized()
        right = Vec3(0, 0, 1).cross(self.sun).normalized()
        self.root.setShaderInput("east", right)
        self.root.setShaderInput("north", self.sun.cross(right))
        self.root.setShaderInput("sun", self.sun)
        self.buffer = game.win.makeTextureBuffer("Sunlight", 1536, 1536)
        self.buffer.setClearColor((0, 0, 0, 1))
        self.buffer.setSort(-5)
        self.buffer.getTexture().setMinfilter(SamplerState.FTLinear)
        self.root.setShaderInput("shade", self.buffer.getTexture())
        lens = OrthographicLens()
        lens.setFilmSize(52, 52)
        lens.setNearFar(1, 108)
        self.cam = game.makeCamera(self.buffer, lens=lens, scene=self.root, camName="sun")
        self.cam.reparentTo(self.root)
        self.cam.node().setCameraMask(BitMask32.bit(2))
        game.cam.node().setCameraMask(BitMask32.bit(1))
        frag = """#version 330
        uniform vec3 sun;
        uniform vec3 plane;
        in vec3 world;
        out vec4 frag;
        void main(){frag=vec4(vec3(dot(world-plane,sun)/64.+.5),1.);}
        """
        override = ShaderAttrib.make(Shader.make(Shader.SL_GLSL, vertex, frag), 100)
        self.cam.node().setInitialState(RenderState.make(override))
        m = Mesh()
        m.box((0, 0, 0), (88000, 88000, 88000), (255, 255, 255))
        self.sky = m.finish(game.world, "sky", kind=1)
        self.sky.setBin("background", 0)
        self.sky.setDepthWrite(False)

    def update(self, pos, eye, t):
        self.cam.setPos(pos + self.sun * 52)
        self.cam.lookAt(pos)
        self.sky.setPos(eye)
        self.root.setShaderInput("plane", pos)
        self.root.setShaderInput("eye", eye)
        self.root.setShaderInput("seconds", float(t))
