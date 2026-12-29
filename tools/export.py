"""Export a static neutral pose, preserving the hierarchy for joint inspection."""

import argparse

from panda3d.core import Filename, Loader, NodePath, ShaderAttrib, loadPrcFileData

from src.airframe import Airframe
from src.fleet import DEFAULT, FLEET
from src.flight import Flight
from src.mesh import ROOT


def export(reg=DEFAULT):
    if reg not in FLEET:
        raise ValueError(reg)
    target = ROOT / "dist" / f"{reg}.bam"
    target.parent.mkdir(exist_ok=True)
    path = Filename.fromOsSpecific(str(target))
    loadPrcFileData("", "bam-texture-mode rawdata")
    jet = Airframe(NodePath("export"), reg=reg)
    jet.update(Flight(y=0, flaps=0, flap_index=0), 0)
    jet.root.setPos(0, 0, 0)
    # Scene-only shader inputs are not serializable. Keep vertex colour and UV data.
    for node in jet.root.findAllMatches("**/+GeomNode"):
        node.clearAttrib(ShaderAttrib.getClassType())
    if not jet.root.writeBamFile(path):
        raise RuntimeError("BAM export failed")
    loaded = NodePath(Loader.getGlobalPtr().loadSync(path))
    if loaded.find("**/rudder").isEmpty() or loaded.find("**/aileron").isEmpty():
        raise RuntimeError("Missing control surfaces")
    if not loaded.findAllTextures() or not all(t.hasRamImage() for t in loaded.findAllTextures()):
        raise RuntimeError("Missing textures")
    lo, hi = loaded.getTightBounds()
    print(target, target.stat().st_size, "bytes")
    print("Size (span, length, height):", hi - lo)
    print("Textures:", len(loaded.findAllTextures()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reg", choices=list(FLEET), nargs="?", default=DEFAULT)
    export(parser.parse_args().reg)
