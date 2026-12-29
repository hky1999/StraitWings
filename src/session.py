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
