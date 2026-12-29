"""Publish the airshow rigs under a distinct asset directory and catalogue."""

import json
from hashlib import sha256
from pathlib import Path

from panda3d.core import NodePath
from PIL import Image

from src.airframe import Airframe
from src.airshow import MILITARY
from src.mesh import ROOT

from .browser_export import OUT
from .browser_export import main as export
from .browser_fleet import finish, save_image


def build(shots):
    output = OUT / "airshow"
    output.mkdir(exist_ok=True)
    manifest = output / "catalog.json"
    previous = json.loads(manifest.read_text("utf8")) if manifest.exists() else {}
    records = {}
    built = set()
    contacts = json.loads((ROOT / "assets/airshow-contacts.json").read_text("utf8"))
    for key, a in MILITARY.items():
        jet = Airframe(NodePath("airshow"), reg=key)
        name = a["series"]
        train = a["training"]
        file = train["model"] + ".bin"
        if file not in built:
            export(jet, output / file)
            built.add(file)
        data = {
            k: a[k]
            for k in (
                "series",
                "manufacturer",
                "length",
                "width",
                "height",
                "span",
                "nose",
                "track",
                "clearance",
                "operator",
                "military",
                "engines",
                "number",
                "source",
            )
        }
        # Match the native aircraft's training speeds. Scale the arcade model's
        # acceleration, gear timing and drag for the lightweight route simulator.
        rating = min(
            6.0,
            max(3.6, a["engines"] * train["thrust_kN"] * 1000 * train["rating"] / train["mass"]),
        )
        profile = [
            train["rotate"],
            train["ref"],
            round(rating, 3),
            min(1.21, train["response"]),
            train["spool"] * 0.196,
            train["gear_time"],
            round(0.845 + train["cd0"] * 7, 3),
        ]
        with Image.open(shots / (key + "-ramp.png")) as preview:
            preview.thumbnail((812, 522))
            save_image(preview, key, output)
        records[key] = dict(
            data,
            type=a["display"],
            title=a["label"],
            profile=profile,
            rig=file,
            slots=finish(jet.root, output),
            contact=contacts[name],
        )
        jet.root.removeNode()
    manifest.write_text(
        json.dumps(records, separators=(",", ":"), ensure_ascii=False) + "\n",
        encoding="utf8",
        newline="\n",
    )

    # Repaints can share a texture. Retire only orphaned hashes from the last export.
    def textures(rows):
        return {slot for row in rows.values() for slot in row["slots"].values()}

    for name in textures(previous) - textures(records):
        path = output / name
        if (
            path.parent == output
            and path.is_file()
            and not path.is_symlink()
            and name == sha256(path.read_bytes()).hexdigest()[:24] + ".webp"
        ):
            path.unlink()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("shots", type=Path)
    build(parser.parse_args().shots)
