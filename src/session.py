"""One launcher, a persistent selection and a single writable location."""

import os
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(__file__).resolve().parents[1]
WORK = Path(sys.executable).parent if FROZEN else ROOT
if FROZEN and WORK.name == "dist" and (WORK.parent / "StraitWings.spec").exists():
    WORK = WORK.parent
if FROZEN and not os.access(WORK, os.W_OK):
    WORK = Path(os.environ["LOCALAPPDATA"]) / "StraitWings"
STATE = WORK / ".local"


def command(module, *args):
    if FROZEN:
        return [sys.executable, *(["--hangar"] if module == "src.hangar" else []), *args]
    return [sys.executable, "-m", module, *args]


def child_env():
    # A detached game must own its unpacked data after the inspector exits.
    return dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1") if FROZEN else None
