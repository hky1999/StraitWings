"""Smoke test the real game window and its embedded routes without saving a selection."""

import json
import time

from .flight import Controls
from .hangar import DROP_TOP, ROW


def verify(g, fly_routes=False):
    handle = g.win.getWindowHandle().getIntHandle()

    def until(check, what, limit=30):
        deadline = time.monotonic() + limit
        while not check():
            g.taskMgr.step()
            if time.monotonic() > deadline or "失败" in g.routes.status:
                raise RuntimeError(f"{what}: {g.routes.status}")

    print("Game window", handle, flush=True)
    g.snapshot("home-unified")
    prior = "B-5487" if g.jet.military else g.jet.key
    g.capture = True
    assert g.activate(2432, 386)
    display = g.studio
    assert display.airshow and display.jet.military and len(display.results()) == 16
    display.snapshot("airshow-list")
    display.open_picker("carrier")
    display.pick(display.choices().index("knights"))
    assert len(display.results()) == 2
    display.choose("RF-81706")
    display.snapshot("airshow-knights")
    display.choose("054")
    display.fly()
    assert not g.menu and g.jet.key == "054"
    g.reset(True)
    for _ in range(24):
        g.f.step(Controls())
    g.view = 1
    g.refresh(0.06)
    g.snapshot("airshow-deck")
    g.view = 0
    g.refresh(0.06)
    g.snapshot("airshow-flight")
    g.home()
    g.hangar(False)
    assert not g.studio.airshow and "054" not in g.studio.results()
    g.studio.choose(prior)
    g.studio.fly()
    g.capture = False
    g.home()
    assert g.win.getWindowHandle().getIntHandle() == handle
    print("Separate military hangar, Su-30SM, Su-57, controls and flight OK", flush=True)
    g.regional(True)
    assert g.choosing_route and not g.routes.pending
    g.hud.update(force=True)
    g.snapshot("ai-destinations")
    g.route_selected()
    assert g.activate(2570, 165)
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
        screen.snapshot("hangar-action")
        screen.begin(580, 243)
    finally:
        g.capture = False
    assert not g.menu and g.studio is None and g.jet.key == reg and g.f.spec.model == "B77W"
    g.refresh(0)
    g.snapshot("flight-controls")
    assert g.activate(720, 180) and g.pilot.enabled
    assert g.activate(720, 180) and not g.pilot.enabled
    assert g.activate(1180, 180) and g.pause
    g.refresh(0)
    g.snapshot("pause-controls")
    assert g.activate(1820, (g.hud.height - 1052) // 2 + 953) and g.menu
    g.reset(True)
    g.f.step(Controls())
    f = g.f
    g.hangar()
    g.studio.choose("B-5487")
    g.studio.escape()
    assert g.f is f and g.pause and g.jet.key == reg
    print("In-window hangar, filters, selection and cancel OK", reg, flush=True)
    g.home()
    g.change_aircraft("B-5487")
    g.reset()
    g.f.v = 58
    g.f.power = g.f.lever = 1
    for _ in range(1200):
        g.f.step(Controls(stick=1))
        if g.f.end:
            break
    assert "擦尾" in g.f.end
    g.refresh(0.18)
    assert g.jet.damage.kind == "tail" and g.jet.damage.amount > 0
    g.snapshot("tail-strike")
    assert abs(g.jet.root.getTightBounds(g.render)[0].z - 0.026) < 0.002
    assert g.activate(700, 180) and not g.f.end and not g.scrape
    g.reset(True)
    g.f.z, g.f.y, g.f.bank, g.f.pitch = 11, 460, 74, -6
    g.f.step(Controls())
    assert "翼触地" in g.f.end, g.f.end
    g.refresh(0.3)
    assert g.jet.damage.kind == "wing" and g.jet.damage.amount > 0.4
    g.snapshot("wing-contact")
    g.reset(True)
    g.f.z, g.f.y, g.f.pitch, g.f.w, g.f.gear = 3.1, 470, -24, -28, 0
    g.f.gear_down = False
    g.f.step(Controls())
    assert "机鼻撞地" in g.f.end
    for _ in range(18):
        g.refresh(0.05)
    assert g.jet.damage.kind == "nose" and g.jet.damage.amount > 0.7
    g.snapshot("nose-crush")
    assert abs(g.jet.root.getTightBounds(g.render)[0].z - 0.026) < 0.002
    assert g.activate(159, 180) and g.menu
    g.refresh(0.05)
    assert g.jet.damage is None
    g.change_aircraft(reg)
    print("Flight buttons, pause, take-over, tail and wing contact OK", flush=True)
    for destination in (None, "xiang", "kinmen"):
        if fly_routes:
            reg = "B-5487"
        else:
            reg = "054" if destination == "xiang" else "A6-ECM"
        g.change_aircraft(reg)
        pilot = destination is not None
        if pilot:
            g.regional(True)
            assert g.choosing_route
            if fly_routes:
                g.route_selected(destination)
            else:
                g.route_selected()
                g.routes.destination = destination
                g.routes.open(False, True)
        else:
            g.regional(False)
        until(
            lambda: (
                g.routes.panel and g.routes.panel.view is not None and not g.routes.panel.pending
            ),
            "WebView2 initialization",
            105 if fly_routes else 30,
        )
        view = g.routes.panel.view

        def evaluate(code, view=view):
            task = view.ExecuteScriptAsync(code)
            until(lambda: task.IsCompleted, "script")
            return json.loads(task.Result) if task.Result.startswith('"') else task.Result

        def rendered(evaluate=evaluate):
            status = evaluate(
                """(() => {
                    const loading = document.querySelector('iframe')?.contentDocument
                        ?.getElementById('loading');
                    if (loading?.hidden) return 'ready';
                    return loading?.dataset.error || 'loading';
                })()"""
            )
            if status not in ("loading", "ready"):
                raise RuntimeError(f"Route failed to load: {status}")
            return status == "ready"

        until(rendered, "rendered route", 45)
        assert (
            evaluate(
                'document.querySelector("iframe").contentDocument.getElementById("registration").textContent'
            )
            == reg
        )
        assert g.win.getWindowHandle().getIntHandle() == handle
        if pilot:

            def page(code, evaluate=evaluate):
                return evaluate("document.querySelector('iframe').contentDocument." + code)

            name = "厦门翔安" if destination == "xiang" else "金门尚义"
            route = "翔安" if destination == "xiang" else "金门"
            assert route in page("getElementById('routeTitle').textContent")
            assert page("getElementById('tracker').hidden") == "false"
            if fly_routes:
                for _ in range(3):
                    page("getElementById('pace').click()")

                def ended(page=page):
                    if page("getElementById('overlay').hidden") == "true":
                        return False
                    if page("getElementById('dialogTitle').textContent") == "飞行暂停":
                        # A background test can lose focus. Use the actual resume
                        # button, keeping the normal game's pause-on-blur policy.
                        page("querySelector('#dialogButtons button').click()")
                        return False
                    return True

                until(ended, name, 330)
                result = page("getElementById('sheet').innerText")
                print("Completed:", result, flush=True)
                assert name + " · 航程完成" in result
            else:
                # The model can finish loading before the first HUD frame.
                # Check focus and the current state before clicking exactly once.
                def click_assist(expected, evaluate=evaluate):
                    return (
                        evaluate(
                            """
                        ((d, expected) => {
                            if (!d.getElementById('overlay').hidden) {
                                if (d.getElementById('dialogTitle').textContent==='飞行暂停') {
                                    d.querySelector('#dialogButtons button').click();
                                    return 'resumed';
                                }
                                return 'blocked';
                            }
                            const btn=d.getElementById('auto');
                            if (btn.disabled || btn.getAttribute('aria-pressed')!==expected) return 'waiting';
                            btn.click();
                            return 'clicked';
                        })(document.querySelector('iframe').contentDocument, """
                            + json.dumps(expected)
                            + ")"
                        )
                        == "clicked"
                    )

                for expected, label in (("true", "手动"), ("false", "规则")):
                    until(lambda exp=expected, click=click_assist: click(exp), "pilot button ready")
                    until(
                        lambda label=label, page=page: (
                            label in page("getElementById('crew').textContent")
                        ),
                        "crew " + label,
                    )
        from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat
        from System.IO import File

        from .session import STATE

        shot_name = (
            f"trial-{destination}.png"
            if pilot and fly_routes
            else ("embedded-ai.png" if pilot else "embedded.png")
        )

        def capture(name, view=view):
            stream = File.Create(str(STATE / name))
            try:
                shot = view.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png, stream)
                until(lambda shot=shot: shot.IsCompleted, "capture")
                if shot.IsFaulted:
                    raise RuntimeError(str(shot.Exception))
            finally:
                stream.Dispose()

        capture(shot_name)
        if not pilot and not fly_routes:

            def inside(code, evaluate=evaluate):
                return evaluate(
                    "((d)=>{" + code + "})(document.querySelector('iframe').contentDocument)"
                )

            def link_visible(inside=inside):
                return (
                    inside("""
                    const link=d.getElementById('airshow');
                    if (!link) return false;
                    const r=link.getBoundingClientRect();
                    return r.width>0 && r.right<=d.defaultView.innerWidth && r.left>=0
                        && link.contains(d.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
                """)
                    == "true"
                )

            def narrow(evaluate=evaluate, link_visible=link_visible):
                frame = "document.querySelector('iframe').style"
                for width in (375, 320):
                    evaluate(f"{frame}.setProperty('width','{width}px','important')")
                    until(link_visible, "mobile airshow link", 10)
                evaluate(frame + ".removeProperty('width')")

            until(link_visible, "game airshow link")
            narrow()
            inside("d.getElementById('logbook').click()")
            until(
                lambda inside=inside: inside("return !!d.querySelector('nav #airshow')") == "true",
                "logbook",
            )
            until(link_visible, "logbook airshow link")
            capture("web-logbook.png")
            narrow()
            inside("d.getElementById('airshow').click()")
            until(
                lambda inside=inside: (
                    inside("return d.getElementById('results')?.childElementCount") == "16"
                ),
                "web airshow roster",
            )
            until(
                lambda inside=inside: (
                    inside(
                        "return [...d.querySelectorAll('#results img')].slice(0,4).every(i=>i.naturalWidth>0)"
                    )
                    == "true"
                ),
                "web previews",
            )
            capture("web-airshow.png")
            assert (
                inside("""
                const q=d.getElementById('query');
                q.value='歼20';q.dispatchEvent(new d.defaultView.Event('input'));
                const cards=d.querySelectorAll('.choose');
                return cards.length===1 && cards[0].href.includes('aircraft=61223');
            """)
                == "true"
            )
            inside("d.querySelector('.choose').click()")
            until(rendered, "J-20 web preview", 60)
            assert inside("return d.getElementById('registration').textContent") == "61223"
            until(link_visible, "J-20 military menu")
            capture("web-j20.png")
            for variant in ("J35-N", "64061", "8325", "054"):
                inside("d.getElementById('airshow').click()")
                until(
                    lambda inside=inside: (
                        inside("return d.getElementById('results')?.childElementCount") == "16"
                    ),
                    "flight to airshow",
                )
                inside(f"""d.querySelector('.choose[href*="aircraft={variant}"]').click()""")
                until(rendered, f"{variant} web preview", 60)
                assert inside("return d.getElementById('registration').textContent") == variant
                until(link_visible, "return to military menu")
                capture(f"web-{variant}.png")
            print(
                "Web 320/375, logbook and flight to airshow, 61223 / J35-N / 64061 / 8325 / 054 OK",
                flush=True,
            )
        print("Route rendered", pilot, view.Source, flush=True)
        evaluate('document.getElementById("home").click()')
        until(lambda: not g.routes.active, "return to game")
        assert g.win.getWindowHandle().getIntHandle() == handle and g.menu
    print("One window OK", handle, flush=True)
