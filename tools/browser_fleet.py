"""Build a single shared rig per variant, with separately cached airline materials."""

import io
import json
import sys
from hashlib import sha256

from panda3d.core import NodePath
from PIL import Image

from src.airframe import Airframe
from src.fleet import FLEET
from src.mesh import ROOT
from src.model_io import walk

from .browser_export import OUT
from .browser_export import main as export

DEST = OUT / "fleet"


def save_image(image, name=None):
    out = io.BytesIO()
    image.convert("RGB").save(out, format="WEBP", quality=89, method=3)
    payload = out.getvalue()
    file = (name or sha256(payload).hexdigest()[:24]) + ".webp"
    if not (DEST / file).exists() or name:
        (DEST / file).write_bytes(payload)
    return file


def finish(root):
    slots = {}
    for node, _ in walk(root):
        texture = node.getTexture()
        if not texture:
            continue
        key = node.getName() + node.getTag("side")
        if key in slots:
            continue
        image = Image.frombytes(
            "RGBA", (texture.getXSize(), texture.getYSize()), bytes(texture.getRamImageAs("RGBA"))
        ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        slots[key] = save_image(image)
    return slots


def main(only):
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = DEST / "catalog.json"
    records = json.loads(manifest.read_text("utf8")) if only and manifest.exists() else {}
    variants = sorted({row["mesh"] for row in FLEET.values()})
    for shape in variants:
        regs = [key for key, row in FLEET.items() if row["mesh"] == shape]
        if only and not any(key in only for key in regs):
            continue
        jet = Airframe(NodePath("browser"), reg=regs[0])
        file = shape.replace(" ", "-") + ".bin"
        export(jet, DEST / file)
        for key in regs:
            jet.paint(key)
            info = jet.spec
            data = {
                k: info[k]
                for k in (
                    "type",
                    "series",
                    "operator",
                    "manufacturer",
                    "title",
                    "length",
                    "span",
                    "height",
                    "width",
                    "track",
                    "nose",
                    "clearance",
                    "tip",
                    "engines",
                    "engine",
                )
                if k in info
            }
            with Image.open(ROOT / "docs" / "fleet" / (key + ".png")) as shot:
                shot.thumbnail((824, 378))
                save_image(shot, key)
            records[key] = {**data, "rig": file, "slots": finish(jet.root)}
            print(key, shape, flush=True)
        jet.root.removeNode()
    manifest.write_text(
        json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    main(sys.argv[1:])
