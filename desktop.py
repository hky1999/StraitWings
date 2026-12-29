"""Windows entry point for the standalone and development builds."""

import os
import sys
import traceback


def launch():
    from src.session import STATE

    STATE.mkdir(exist_ok=True, parents=True)
    if sys.stdout is None or sys.stderr is None:
        sys.stdout = sys.stderr = (STATE / ("desktop-" + str(os.getpid()) + ".log")).open(
            "w", encoding="utf8", buffering=1
        )
    try:
        if getattr(sys, "frozen", False):
            import pyi_splash

            if pyi_splash.is_alive():
                pyi_splash.close()
        if len(sys.argv) == 1 or sys.argv[1] == "--check-launcher":
            from src.launcher import Launcher

            app = Launcher()
            if len(sys.argv) == 1:
                app.root.mainloop()
            else:
                app.check()
            return
        if sys.argv[1] == "--web":
            from tools.browser_preview import main as preview

            del sys.argv[1]
            return preview()
        if getattr(sys, "frozen", False):
            from pathlib import Path

            from panda3d.core import Filename, loadPrcFileData

            path = Filename.fromOsSpecific(str(Path(sys._MEIPASS) / "panda3d"))
            loadPrcFileData(
                "", f"plugin-path {path}\nload-display pandagl\naudio-library-name p3openal_audio"
            )
        from src.game import main

        main()
    except Exception:
        traceback.print_exc()
        if getattr(sys, "frozen", False) and not {"--capture", "--check-launcher"}.intersection(
            sys.argv
        ):
            import ctypes

            ctypes.windll.user32.MessageBoxW(
                0, f"启动失败，请查看日志 {sys.stderr.name}", "海峡之翼", 16
            )
        raise SystemExit(1) from None


if __name__ == "__main__":
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    launch()
