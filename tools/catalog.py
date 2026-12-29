"""Reconcile local aircraft photos with the registry, then publish the Markdown list."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from src.design import ASSETS, TYPES, read
from src.fleet import AIRLINES, FLEET
from src.mesh import ROOT


def registration(path):
    name = re.sub(r"-\d{1,2}$", "", path.stem.upper())
    return re.sub(r"^B([0-9A-Z]{4})$", r"B-\1", name)


def scan(folder):
    result = {}
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in (".jpg", ".jpeg", ".webp", ".png"):
            continue
        reg = registration(path)
        with path.open("rb") as file:
            sha = hashlib.file_digest(file, "sha256").hexdigest()
        result.setdefault(reg, []).append({"file": path.name, "sha256": sha})
    validate(result)
    return result


def validate(refs):
    absent = set(refs) - FLEET.keys()
    missing = FLEET.keys() - refs.keys()
    if absent or missing:
        raise ValueError(
            f"Uncatalogued photos: {sorted(absent)}. Missing photos: {sorted(missing)}"
        )
    for r, items in refs.items():
        if not items or not all(
            registration(Path(item["file"])) == r and Path(item["file"]).name == item["file"]
            for item in items
        ):
            raise ValueError(r)


def render(refs):
    validate(refs)
    total = sum(map(len, refs.values()))
    lines = [
        "# 海峡之翼 · 机队清单",
        "",
        f"共 **{len(FLEET)} 个注册号**，覆盖 **{len(AIRLINES)} 家航司、{len(TYPES)} 个机型系列**。按机号整理了 {total} 张参考照片，同一机号多张照片合并为一项。航司按参考时期记录，每个机号选用一种代表涂装。外部资料用来核对注册号和型号，可能拍摄于不同年份。",
        "",
        "双击 `hangar.cmd`，按 **F2** 同时筛选机型和航司，支持机号搜索。点一架飞机后按 **F3** 换涂装，按 **F5** 直接进跑道，**Enter** 仅保存。没有对应实机记录的组合以 SW 开头，仅作试涂。点击下表机号看游戏渲染，具体型号链接到外部资料。",
        "",
        "所有条目都能查看、操纵可动部件和用于飞行。737-800 共享可编辑的 Blender 机体，其余机型按尺寸生成参数化外形。全机队沿用同一套游戏驾驶舱、B738W 飞行动力学和预测模型。子型号、个别彩绘、改装及拍摄日期的差异并未逐一复原。",
        "",
        "[设计草图和逐型核对](design/README.md) · [游戏与按键](../README.md) · [建模依据与精度](MODELING.md) · [机号数据](../assets/fleet.json) · [照片索引](../assets/references.json)",
        "",
        "| 机型系列 | 数量 | 注册号 |",
        "|---|---:|---|",
    ]
    for series in TYPES:
        regs = sorted(r for r, a in FLEET.items() if a["series"] == series)
        lines.append(f"| {series} | {len(regs)} | {'、'.join(regs)} |")
    lines += ["", "## 分航司索引", ""]
    lines.append(" · ".join(f"[{a['operator']}](#{a['operator']})" for a in AIRLINES.values()))
    for paint, airline in AIRLINES.items():
        regs = sorted(
            (r for r, a in FLEET.items() if a["paint"] == paint),
            key=lambda r: (FLEET[r]["series"], r),
        )
        lines.extend(
            [
                "",
                f"## {airline['operator']}",
                "",
                f"{airline['title']} · 共 {len(regs)} 架",
                "",
                "| 注册号及预览 | 具体型号及来源 | 系列 | 外形 | 参考照片数 |",
                "|---|---|---|---|---:|",
            ]
        )
        for r in regs:
            a = FLEET[r]
            kind = "Blender" if a["series"] == "737-800" else "参数化"
            lines.append(
                f"| [{r}](fleet/{r}.png) | [{a['type']}]({a['source']}) | {a['series']} | {kind} | {len(refs[r])} |"
            )
    lines += ["", "由 `python -m tools.catalog` 生成。修改机队时请同步更新照片索引与游戏截图。"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scan",
        type=Path,
        help="Refresh metadata from a local folder. No image or absolute path is copied.",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    refs = scan(args.scan) if args.scan else read("references")
    index = ROOT / "docs" / "FLEET.md"
    content = render(refs)
    if args.check:
        if refs != read("references") or index.read_text(encoding="utf8") != content:
            raise SystemExit("Stale photo manifest or list")
        for reg in FLEET:
            if not (index.parent / "fleet" / (reg + ".png")).is_file():
                raise SystemExit("Missing view: " + reg)
    else:
        if args.scan:
            (ASSETS / "references.json").write_text(
                json.dumps(refs, indent=2, ensure_ascii=False) + "\n", encoding="utf8", newline="\n"
            )
        index.write_text(content, encoding="utf8", newline="\n")
    print(
        len(FLEET),
        "registrations,",
        len(AIRLINES),
        "operators,",
        len(TYPES),
        "series,",
        sum(map(len, refs.values())),
        "photos",
    )


if __name__ == "__main__":
    main()
