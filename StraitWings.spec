# ruff: noqa: F821 -- PyInstaller supplies the spec context.
# Build on Windows with tools\dev\build-desktop.cmd
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    copy_metadata,
)

from src.launcher import CYAN, NAVY, WHITE, emblem
from tools.webview_runtime import prepare

root = Path(SPECPATH)
icon = Path(workpath) / "StraitWings.ico"
icon.parent.mkdir(parents=True, exist_ok=True)
emblem().save(icon, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
# Display immediately while the single-file package unpacks its native runtime.
splash_file = icon.with_suffix(".png")
card = Image.new("RGB", (480, 146), NAVY)
card.paste(emblem().resize((104, 104)), (27, 21))
pen = ImageDraw.Draw(card)
fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
zh = (fonts / "msyh.ttc").is_file()
face = str(fonts / ("msyh.ttc" if zh else "segoeui.ttf"))
pen.text(
    (148, 48),
    "海峡之翼" if zh else "Strait Wings",
    font=ImageFont.truetype(face, 32),
    fill=WHITE,
    anchor="lm",
)
pen.text(
    (150, 100),
    "正在加载飞行环境…" if zh else "Loading flight simulator...",
    font=ImageFont.truetype(face, 19),
    fill=CYAN,
    anchor="lm",
)
card.save(splash_file)
data = [
    ("web", "web"),
    (str(prepare()), "WebView2"),
    ("assets/*.json", "assets"),
    ("assets/*.npz", "assets"),
    ("assets/fdm", "assets/fdm"),
    ("src/shaders", "src/shaders"),
]
data += collect_data_files("panda3d", includes=["etc/*.prc"])
data += copy_metadata("openvino") + copy_metadata("jsbsim")
binaries = collect_dynamic_libs("jsbsim")
plugins = ("libpandagl.dll", "libp3openal_audio.dll", "openal32.dll")
binaries += [(p, t) for p, t in collect_dynamic_libs("panda3d") if Path(p).name.lower() in plugins]
binaries += [
    (p, t)
    for p, t in collect_dynamic_libs("openvino")
    if not any(
        s in p.lower()
        for s in ("frontend", "gpu_plugin", "hetero_plugin", "auto_plugin", "batch_plugin")
    )
]
hidden = [
    "panda3d.core",
    "direct.showbase.ShowBase",
    "openvino.opset13",
    "openvino._pyopenvino",
    "jsbsim._jsbsim",
    "src.hangar",
]
for package in ("pythonnet", "clr_loader"):
    files, dlls, extra = collect_all(package)
    data.extend(files)
    binaries.extend(dlls)
    hidden.extend(extra)
a = Analysis(
    ["desktop.py"],
    pathex=[str(root)],
    binaries=binaries,
    datas=data,
    hiddenimports=hidden,
    excludes=["torch", "matplotlib", "scipy", "pytest", "IPython", "onnx", "jupyter", "tkinter"],
)
pyz = PYZ(a.pure)
splash = Splash(str(splash_file), binaries=a.binaries, datas=a.datas, always_on_top=False)
exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    a.binaries,
    a.datas,
    [],
    name="StraitWings",
    icon=str(icon),
    console=False,
    upx=False,
    disable_windowed_traceback=True,
)
