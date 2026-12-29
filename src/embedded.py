"""Own the Windows WebView2 controller as a child of the Panda3D game window."""

import ctypes
import time
from urllib.parse import urlsplit

from .session import FROZEN, ROOT, STATE


def init_apartment():
    # WebView2, Panda and its HWND all live on the main UI thread.
    return ctypes.windll.ole32.CoInitializeEx(None, 2)


class RouteView:
    def __init__(self, hwnd):
        import clr

        folder = (ROOT if FROZEN else ROOT / ".local") / "WebView2"
        self.loader = ctypes.WinDLL(str(folder / "WebView2Loader.dll"))
        clr.AddReference("System.Drawing")
        clr.AddReference(str(folder / "Microsoft.Web.WebView2.Core.dll"))
        from Microsoft.Web.WebView2.Core import CoreWebView2Environment
        from System import IntPtr

        self.hwnd = IntPtr(hwnd)
        self.env = self.controller = self.view = None
        self.size = None
        self.origin = self.pending = None
        self.back = False
        self.visible = False
        self.created = time.monotonic()
        self.task = CoreWebView2Environment.CreateAsync(None, str(STATE / "WebView"), None)

    def navigate(self, url):
        self.pending = url
        self.origin = urlsplit(url).netloc
        self.back = False
        self.aircraft = None
        self.visible = True
        self.created = time.monotonic()

    def on_navigation(self, _, args):
        target = urlsplit(args.Uri)
        if args.Uri != "about:blank" and (target.scheme != "http" or target.netloc != self.origin):
            args.Cancel = True

    def on_popup(self, _, args):
        args.Handled = True

    def on_message(self, _, args):
        if urlsplit(args.Source).netloc == self.origin:
            import json

            payload = json.loads(args.WebMessageAsJson)
            if isinstance(payload, dict) and payload.get("command") == "home":
                reg = payload.get("aircraft")
                self.aircraft = reg if isinstance(reg, str) else None
                self.back = True

    def update(self, width, height):
        if self.task is not None:
            if not self.task.IsCompleted:
                if time.monotonic() - self.created > 30:
                    raise TimeoutError("Waiting for WebView2")
                return
            if self.env is None:
                self.env = self.task.Result
                self.task = self.env.CreateCoreWebView2ControllerAsync(self.hwnd)
                return
            self.controller = self.task.Result
            self.task = None
            self.view = self.controller.CoreWebView2
            self.view.NavigationStarting += self.on_navigation
            self.view.NewWindowRequested += self.on_popup
            self.view.WebMessageReceived += self.on_message
            self.view.Settings.AreDevToolsEnabled = False
            self.view.Settings.AreDefaultContextMenusEnabled = False
            self.view.Settings.IsZoomControlEnabled = False
            self.controller.IsVisible = False
        if not self.visible:
            return
        if self.size != (width, height):
            from System.Drawing import Rectangle

            self.size = width, height
            self.controller.Bounds = Rectangle(0, 0, width, height)
            self.controller.NotifyParentWindowPositionChanged()
        if self.pending:
            self.view.Navigate(self.pending)
            self.pending = None
            self.controller.IsVisible = True
            from Microsoft.Web.WebView2.Core import CoreWebView2MoveFocusReason

            self.controller.MoveFocus(CoreWebView2MoveFocusReason.Programmatic)

    def hide(self):
        self.pending = None
        self.visible = self.back = False
        if self.controller:
            self.controller.IsVisible = False
            self.view.Navigate("about:blank")
            ctypes.windll.user32.SetFocus(ctypes.c_void_p(self.hwnd.ToInt64()))

    def close(self):
        if self.controller:
            self.view.NavigationStarting -= self.on_navigation
            self.view.NewWindowRequested -= self.on_popup
            self.view.WebMessageReceived -= self.on_message
            self.controller.Close()
            self.controller = self.view = None
