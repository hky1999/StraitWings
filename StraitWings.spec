# ruff: noqa: F821 -- PyInstaller supplies SPECPATH, Analysis, PYZ and EXE.
# Build on Windows with python -m PyInstaller --noconfirm StraitWings.spec
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    copy_metadata,
)

root = Path(SPECPATH)
data = [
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
a = Analysis(
    ["desktop.py"],
    pathex=[str(root)],
    binaries=binaries,
    datas=data,
    hiddenimports=hidden,
    excludes=["torch", "matplotlib", "scipy", "tkinter", "pytest", "IPython", "onnx", "jupyter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="StraitWings",
    console=False,
    upx=False,
    disable_windowed_traceback=True,
)
