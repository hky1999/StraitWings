"""Smoke test the real game window and its embedded routes without saving a selection."""

import time

from .flight import Controls
from .hangar import DROP_TOP, ROW


def verify(g):
    handle = g.win.getWindowHandle().getIntHandle()

    def until(check, what, limit=30):
        deadline = time.monotonic() + limit
        while not check():
            g.taskMgr.step()
            if time.monotonic() > deadline or "失败" in g.routes.status:
                raise RuntimeError(f"{what}: {g.routes.status}")

    print("Game window", handle, flush=True)
    g.snapshot("home-unified")
    g.hangar()
    screen = g.studio
    screen.snapshot("unified-list")
    initial = screen.page
    screen.begin(screen.x0 + 148, 330)
    for _ in range(7):
        screen.zoom(1.12)
    assert screen.offset > 0 and screen.page == initial
    screen.snapshot("unified-drop")

    def choose(kind, key):
        if not screen.picker:
            screen.open_picker(kind)
        n = screen.choices().index(key)
        screen.step_choice(n - screen.cursor)
        screen.begin(screen.x0 + 200, DROP_TOP + (n - screen.offset + 0.5) * ROW)

    choose("series", "777-300ER")
    choose("carrier", "emirates")
    assert len(screen.results()) == 3
    screen.snapshot("unified-filter")
    screen.apply()
    screen.preset(3)
    screen.snapshot("unified-nose")
    reg = screen.jet.key
    g.capture = True
    try:
        screen.fly()
    finally:
        g.capture = False
    assert not g.menu and g.studio is None and g.jet.key == reg and g.f.spec.model == "B77W"
    g.reset(True)
    g.f.step(Controls())
    f = g.f
    g.hangar()
    g.studio.choose("B-5487")
    g.studio.escape()
    assert g.f is f and g.pause and g.jet.key == reg
    print("In-window hangar, filters, selection and cancel OK", reg, flush=True)
    g.home()
    for pilot in (False, True):
        g.routes.open(pilot, pilot)
        until(
            lambda: (
                g.routes.panel and g.routes.panel.view is not None and not g.routes.panel.pending
            ),
            "WebView2 initialization",
        )
        view = g.routes.panel.view

        def evaluate(code, view=view):
            task = view.ExecuteScriptAsync(code)
            until(lambda: task.IsCompleted, "script")
            return task.Result

        until(
            lambda: (
                evaluate(
                    'Boolean(document.querySelector("iframe")?.contentDocument?.getElementById("loading")?.hidden)'
                )
                == "true"
            ),
            "rendered route",
            45,
        )
        assert (
            evaluate(
                'document.querySelector("iframe").contentDocument.getElementById("registration").textContent'
            )
            == '"' + reg + '"'
        )
        from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat
        from System.IO import File

        from .session import STATE

        stream = File.Create(str(STATE / ("embedded-ai.png" if pilot else "embedded.png")))
        try:
            shot = view.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png, stream)
            until(lambda shot=shot: shot.IsCompleted, "capture")
            if shot.IsFaulted:
                raise RuntimeError(str(shot.Exception))
        finally:
            stream.Dispose()
        print("Route rendered", pilot, view.Source, flush=True)
        evaluate('document.getElementById("home").click()')
        until(lambda: not g.routes.active, "return to game")
        assert g.win.getWindowHandle().getIntHandle() == handle and g.menu
    print("One window OK", handle, flush=True)
