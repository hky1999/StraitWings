"""Reconcile local aircraft photos with the registry, then publish the Markdown list."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from src.contact import geometry
from src.design import ASSETS, SHAPES, TYPES, read
from src.fleet import AIRLINES, FLEET
from src.mesh import ROOT
from src.performance import performance

TIPS = {
    "blend": "融合式翼梢",
    "split": "上下分叉翼梢",
    "raked": "后掠翼尖",
    "shark": "鲨鳍小翼",
    "fence": "翼尖围板",
    "tip": "外倾小翼",
    "sabre": "弯刀形翼尖",
    "curved": "上弯翼尖",
}


def cockpit(series):
    return f"design/cockpit/{series.replace(' ', '-')}.png"


def dynamics(mesh):
    model = performance(mesh).model
    return f"[{model}](../assets/fdm/{model}/{model}.xml)"


def check_assets():
    if {a["mesh"] for a in FLEET.values()} != SHAPES.keys():
        raise ValueError("Each shape needs a registered example")
    folder = ROOT / "web" / "assets" / "fleet"
    web = json.loads((folder / "catalog.json").read_text(encoding="utf8"))
    if web.keys() != FLEET.keys():
        raise ValueError("Browser and desktop registrations differ")
    for reg, a in FLEET.items():
        rig = a["mesh"].replace(" ", "-") + ".bin"
        if web[reg]["rig"] != rig or web[reg]["operator"] != a["operator"]:
            raise ValueError(f"Browser and desktop variants differ for {reg}")
        model = performance(a["mesh"]).model
        for path in (
            ROOT / "docs" / "fleet" / (reg + ".png"),
            ROOT / "docs" / cockpit(a["series"]),
            ASSETS / "fdm" / model / (model + ".xml"),
            folder / rig,
        ):
            if not path.is_file():
                raise FileNotFoundError(path)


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
        "这是民航索引。按 **F4** 可进入[军机机库](AIRSHOW.md)，单独查看 16 型军机及其参考照片。",
        "",
        f"共 **{len(FLEET)} 个注册号**，覆盖 **{len(AIRLINES)} 家航司、{len(TYPES)} 个机型系列、{len(SHAPES)} 种构型**。按机号整理了 {total} 张参考照片，同一机号多张照片合并为一项。航司按参考时期记录，每个机号选用一种代表涂装。外部资料用来核对注册号和型号，可能拍摄于不同年份。",
        "",
        "首页右上角点 **选择飞机** 或按 **L** 进入机库。下拉筛选机型、航司或输入机号，点击机号后，点[驾驶这架飞机](previews/hangar-action.png)或按 **F5** 从跑道开始。点 **选用并回主菜单** 可以继续选进近或航线。**F3** 更换涂装，**Enter** 保存选择，SW 开头为试涂。点击下表机号看游戏渲染，具体型号链接到外部资料。",
        "",
        "所有条目都能查看、操纵可动部件和用于飞行。737-800 共享可编辑的 Blender 机体，其余机型按尺寸生成参数化外形。桌面版按构型加载 JSBSim，按系列选择驾驶舱。换涂装保留构型和动力学。网页版按系列使用独立的简化飞行算法。子型号、个别彩绘、改装及拍摄日期的差异并未逐一复原。",
        "",
        "[设计草图和逐型核对](design/README.md) · [游戏与按键](../README.md) · [建模依据与精度](MODELING.md) · [机号数据](../assets/fleet.json) · [照片索引](../assets/references.json)",
        "",
        "[按构型查找](#按构型查找) · [分航司索引](#分航司索引) · [起降速度与操纵](Dynamics.md) · [机体复核图册](design/wing-review/README.md) · [各航司尾标](design/liveries/README.md) · [反推与滑跑](Rollout.md)",
        "",
        "## 按构型查找",
        "",
        "点机型看驾驶舱，点 JSBSim 代号查看桌面版动力学文件。机库按系列合并筛选。[游戏擦尾角](Dynamics.md#机体接地)是当前网格主轮在地、无侧倾时的几何接触角，仅供检查建模，不能用于实际飞行。",
        "",
        "| 机型与驾驶舱 | 构型 | 翼尖 | 游戏擦尾角 | JSBSim | 数量 | 注册号及预览 |",
        "|---|---|---|---:|---|---:|---|",
    ]
    for series in TYPES:
        for mesh, shape in SHAPES.items():
            if shape["series"] != series:
                continue
            regs = sorted(r for r, a in FLEET.items() if a["mesh"] == mesh)
            links = "、".join(f"[{r}](fleet/{r}.png)" for r in regs)
            lines.append(
                f"| [{series}]({cockpit(series)}) | `{mesh}` | {TIPS[shape['tip']]} "
                f"| {geometry(mesh)['limit']:.1f}° | {dynamics(mesh)} | {len(regs)} | {links} |"
            )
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
                "| 注册号及预览 | 具体型号及来源 | 机体构型 | JSBSim | 参考照片数 |",
                "|---|---|---|---|---:|",
            ]
        )
        for r in regs:
            a = FLEET[r]
            lines.append(
                f"| [{r}](fleet/{r}.png) | [{a['type']}]({a['source']}) | [{a['mesh']}]({cockpit(a['series'])}) | {dynamics(a['mesh'])} | {len(refs[r])} |"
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
        check_assets()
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
        len(SHAPES),
        "variants,",
        sum(map(len, refs.values())),
        "photos",
    )


if __name__ == "__main__":
    main()
