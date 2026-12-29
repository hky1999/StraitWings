"""Measure paint on a reference photo at manually verified positions. Never write the photo."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def measure(spec, photo, mask_path=None):
    if sha256(photo.read_bytes()).hexdigest() != spec["sha256"]:
        raise ValueError(
            "The reference changed. Re-check the sample positions before updating its digest."
        )
    if mask_path:
        with np.load(mask_path) as labels:
            for name, point in spec["sample_pixels"].items():
                ix, iy = ((np.array(point) * labels["scale"] + labels["offset"]) / 4).astype(int)
                if not labels["mask"][iy, ix]:
                    raise ValueError(f"{name} sample outside detected airplane")
    result = {}
    with Image.open(photo) as img:
        rgb = np.asarray(img.convert("RGB"))
        for name, (x, y) in spec["sample_pixels"].items():
            sample = rgb[y - 4 : y + 5, x - 4 : x + 5]
            if sample.shape != (9, 9, 3):
                raise ValueError(f"{name} sample out of bounds")
            result[name] = np.median(sample, (0, 1)).astype(int).tolist()
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("spec", type=Path, nargs="?", default=ROOT / "assets/B-5487.json")
    p.add_argument("--dir", type=Path, default=Path("D:/photos/planes"))
    p.add_argument("--write", action="store_true")
    p.add_argument("--mask", type=Path)
    args = p.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf8"))
    sample = measure(spec, args.dir / spec["reference"], args.mask)
    print(spec["registration"], spec["type"], sample)
    if args.write:
        args.spec.with_suffix(".colors.json").write_text(json.dumps(sample, indent=2) + "\n")
