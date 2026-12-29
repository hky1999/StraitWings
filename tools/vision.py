"""Local COCO airplane detection and segmentation for photo reference preparation."""

import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import openvino as ov
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
URL = "https://huggingface.co/mobilint/YOLOv8n-seg/resolve/main/yolov8n-seg.onnx"
DIGEST = "cb1e689c548b3fa019691c9c1762f38a76276981ce75d31f6c5aae396dbff78b"
MODEL = ROOT / ".local" / "yolov8n-seg.onnx"


def load(device):
    if not MODEL.exists():
        MODEL.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(URL, MODEL)
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected ONNX checksum")
    core = ov.Core()
    model = core.read_model(MODEL)
    model.reshape([1, 3, 640, 640])
    compiled = core.compile_model(model, device)
    devices = compiled.get_property("EXECUTION_DEVICES")
    if not devices or not all(d.startswith(device) for d in devices):
        raise RuntimeError(devices)
    print("YOLOv8n-seg", devices)
    return compiled


def detect(compiled, path):
    with Image.open(path) as pic:
        w, h = pic.size
        scale = 640 / max(w, h)
        sw, sh = round(w * scale), round(h * scale)
        ox, oy = (640 - sw) // 2, (640 - sh) // 2
        x = np.full((640, 640, 3), 114, dtype="f")
        x[oy : oy + sh, ox : ox + sw] = np.asarray(
            pic.convert("RGB").resize((sw, sh), Image.Resampling.BILINEAR)
        )
    start = time.perf_counter()
    out = compiled([np.ascontiguousarray(x.transpose(2, 0, 1)[None] / 255)])
    elapsed = round(1000 * (time.perf_counter() - start), 2)
    det = out[0][0]
    # COCO zero-based airplane class = 4. Retain the highest-confidence airplane only.
    i = det[8].argmax()
    confidence = float(det[8, i])
    if confidence < 0.35 or det[4:84, i].argmax() != 4:
        return {"photo": path.name, "airplane": False, "confidence": confidence}
    cx, cy, bw, bh = det[:4, i]
    coords = [cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2]
    rect = np.clip(np.round((np.array(coords) - [ox, oy, ox, oy]) / scale), 0, [w, h, w, h]).astype(
        int
    )
    logits = det[84:, i] @ out[1][0].reshape(32, -1)
    mask = logits.reshape(160, 160) > 0
    ys, xs = np.indices(mask.shape)
    mask &= (
        (xs * 4 + 2 >= coords[0])
        & (xs * 4 + 2 < coords[2])
        & (ys * 4 + 2 >= coords[1])
        & (ys * 4 + 2 < coords[3])
    )
    if not mask.any():
        raise ValueError("Empty airplane mask")
    folder = ROOT / ".local" / "masks"
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        folder / (path.stem + ".npz"),
        mask=mask,
        scale=scale,
        offset=(ox, oy),
        source_size=(w, h),
        box=rect,
    )
    data = {
        "photo": path.name,
        "airplane": True,
        "confidence": round(confidence, 4),
        "box_xyxy": rect.tolist(),
        "source_size": [w, h],
        "mask_cells": int(mask.sum()),
        "inference_ms": elapsed,
        "device": compiled.get_property("EXECUTION_DEVICES"),
    }
    (folder / (path.stem + ".json")).write_text(json.dumps(data, indent=2), encoding="utf8")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("photos", nargs="*", type=Path, default=[Path("D:/photos/planes/B-5487.jpg")])
    p.add_argument("--device", choices=["CPU", "NPU"], default="NPU")
    args = p.parse_args()
    model = load(args.device)
    for photo in args.photos:
        print(json.dumps(detect(model, photo)))
