"""Build a single shared rig per variant, with separately cached airline materials."""

import io
import json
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


def save_image(image, name=None, destination=DEST):
    out = io.BytesIO()
    image.convert("RGB").save(out, format="WEBP", quality=89, method=3)
    payload = out.getvalue()
    file = (name or sha256(payload).hexdigest()[:24]) + ".webp"
    if not (destination / file).exists() or name:
        (destination / file).write_bytes(payload)
    return file


def finish(root, destination=DEST):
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
        slots[key] = save_image(image, destination=destination)
    return slots


def main(only, paint_only=False):
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = DEST / "catalog.json"
    previous = json.loads(manifest.read_text("utf8")) if manifest.exists() else {}
    records = previous.copy() if only else {}
    variants = sorted({row["mesh"] for row in FLEET.values()})
    for shape in variants:
        regs = [key for key, row in FLEET.items() if row["mesh"] == shape]
        if only and not any(key in only for key in regs):
            continue
        jet = Airframe(NodePath("browser"), reg=regs[0])
        file = shape.replace(" ", "-") + ".bin"
        if not paint_only:
            export(jet, DEST / file)
        elif not (DEST / file).is_file():
            raise FileNotFoundError(file)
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
            slots = finish(jet.root)
            if paint_only and (
                previous[key]["rig"] != file or previous[key]["slots"].keys() != slots.keys()
            ):
                raise ValueError(f"Regenerate the rig for {key} before refreshing paint")
            records[key] = {**data, "rig": file, "slots": slots}
            print(key, shape, flush=True)
        jet.root.removeNode()
    manifest.write_text(
        json.dumps(records, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf8",
        newline="\n",
    )

    # Retire only unreferenced output actually produced by save_image.
    def textures(entries):
        return {name for row in entries.values() for name in row["slots"].values()}

    for name in textures(previous) - textures(records):
        old = DEST / name
        if (
            old.parent == DEST
            and old.is_file()
            and not old.is_symlink()
            and name == sha256(old.read_bytes()).hexdigest()[:24] + ".webp"
        ):
            old.unlink()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paint-only", action="store_true")
    parser.add_argument("registrations", nargs="*")
    args = parser.parse_args()
    main(args.registrations, args.paint_only)
