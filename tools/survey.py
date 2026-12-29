"""Measure paint on a reference photo at manually verified positions. Never write the photo."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def measure(spec, photo):
    if sha256(photo.read_bytes()).hexdigest() != spec['sha256']:
        raise ValueError("The reference changed. Re-check the sample positions before updating its digest.")
    result = {}
    with Image.open(photo) as img:
        rgb = np.asarray(img.convert("RGB"))
        for name, (x, y) in spec["sample_pixels"].items():
            sample = rgb[y - 4:y + 5, x - 4:x + 5]
            if sample.shape != (9, 9, 3):
                raise ValueError(f"{name} sample out of bounds")
            result[name] = np.median(sample, (0, 1)).astype(int).tolist()
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("spec", type=Path, nargs="?", default=ROOT / "assets/B-5487.json")
    p.add_argument("--dir", type=Path, default=Path("D:/photos/planes"))
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf8"))
    sample = measure(spec, args.dir / spec["reference"])
    print(spec["registration"], spec["type"], sample)
    if args.write:
        args.spec.with_suffix(".colors.json").write_text(json.dumps(sample, indent=2) + "\n")
