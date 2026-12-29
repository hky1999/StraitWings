"""Native-resolution overlay. Static menu artwork and independently updated HUD strips."""

from panda3d.core import CardMaker, TransparencyAttrib
from PIL import Image, ImageDraw

from .fleet import resolve
from .flight import FT, KT
from .mesh import font, texture

WHITE = "#f5faff"
ICE = "#99f5eb"
ORANGE = "#ffb46d"
MUTED = "#c0d4e0"
DARK = (7, 24, 38, 211)
NAMES = ["追尾", "驾驶舱", "右翼", "左后方", "环绕", "机鼻"]


def label(d, pt, txt, size, color=WHITE, anchor="lm", face="msyhbd.ttc"):
    d.text(pt, txt, font=font(size, face), anchor=anchor, fill=color)


def mono(d, pt, txt, size, color=WHITE, anchor="lm"):
    label(d, pt, txt, size, color, anchor, "consolab.ttf")


class Strip:
    def __init__(self, parent, name):
        card = CardMaker(name)
        card.setFrame(0, 1, -1, 0)
        self.node = parent.attachNewNode(card.generate())
        self.node.setTransparency(TransparencyAttrib.MAlpha)
        self.node.setDepthWrite(False)
        self.node.setDepthTest(False)
        self.tex = None

    def draw(self, pic, x, y):
        self.node.show()
        w, h = pic.size
        self.node.setPos(x, 0, -y)
        self.node.setScale(w, 1, h)
        if self.tex is None or self.tex.getXSize() != w or self.tex.getYSize() != h:
            self.tex = texture(pic, False)
            self.node.setTexture(self.tex)
        else:
            self.tex.setRamImage(pic.tobytes("raw", "BGRA", 0, -1))


# Menu artwork and hit tests use the same bounds in the 2880-wide HUD.
DESTINATIONS = (
    (108, 1185, "xiang", "厦门翔安", "07", "约 5 分钟"),
    (1224, 2301, "kinmen", "金门尚义", "06", "约 6 分半"),
)
ROUTE_BACK = (2340, 2772)
SELECT_PLANE = (1690, 75, 2772, 262)
DISPLAY_HANGAR = (2184, 341, 2772, 456)


def flight_buttons(g):
    yield 60, 297, "主菜单  M", "home"
    yield 314, 535, "选机  L", "hangar"
    if g.f.end:
        yield 552, 889, "重新飞行  R", "retry"
    elif not (g.pause or g.help_open):
        label = "AI 驾驶中   /   手动接管  I" if g.pilot.enabled else "手动飞行   /   AI 接管  I"
        yield 552, 1078, label, "pilot"
        yield 1095, 1350, "暂停  Esc", "pause"


def pause_buttons(h):
    top = (h - 1052) // 2 + 908
    for index, (text, action) in enumerate(
        (("继续飞行", "pause"), ("选择飞机", "hangar"), ("返回主菜单", "home"))
    ):
        left = 890 + index * 374
        yield (left, top, left + 350, top + 90), text, action


def hit(box, x, y):
    a, b, c, d = box
    return a <= x <= c and b <= y <= d


def toolbar(g):
    im = Image.new("RGBA", (1292, 90))
    d = ImageDraw.Draw(im)
    for x, end, text, action in flight_buttons(g):
        primary = action in ("pilot", "retry")
        color = ORANGE if action == "pilot" and g.pilot.enabled else ICE
        d.rounded_rectangle(
            (x - 60, 0, end - 60, 89),
            13,
            color if primary else DARK,
            outline=color if primary else (147, 187, 200, 180),
            width=2,
        )
        label(d, ((x + end) / 2 - 60, 43), text, 34, "#092a3b" if primary else WHITE, "mm")
    return im


def menu_image(h, device, reg, status="", choosing=False):
    spec = resolve(reg)
    reg = spec["registration"]
    im = Image.new("RGBA", (2880, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        strength = max(0, 1 - y / (h * 0.32), 1 - (h - y) / (h * 0.30))
        d.line((0, y, 2880, y), (4, 19, 35, int((235 if y > h / 2 else 136) * strength**0.72)))
    d.polygon([(105, 95), (213, 95), (164, 110), (105, 110)], ICE)
    d.polygon([(105, 119), (158, 119), (132, 135), (105, 135)], ICE)
    mono(d, (238, 116), "S T R A I T   W I N G S", 34)
    label(d, (99, 249), "海峡之翼", 112)
    label(d, (110, 364), "海岬湾国际机场     /     跑道 05     /     晴", 36)
    d.rounded_rectangle(SELECT_PLANE, 22, DARK, (162, 224, 233, 180), 2)
    label(d, (1730, 135), "当前飞机", 32, ICE)
    mono(d, (1910, 135), reg, 59)
    caption = f"{spec['type']}   /   {spec['label']}"
    mono(d, (1730, 213), caption, min(33, int(990 / len(caption))), WHITE)
    if not choosing:
        d.rounded_rectangle((2410, 112, 2736, 225), 13, ICE)
        label(d, (2573, 169), "选择飞机  L", 42, "#092a3b", "mm")
        d.rounded_rectangle(DISPLAY_HANGAR, 16, DARK, ICE, 2)
        label(d, (2222, 397), "军机机库", 42, ICE)
        mono(d, (2734, 397), "F4", 38, ICE, "rm")
    mono(
        d,
        (2772, 302),
        "AIRSHOW    /    JSBSIM" if spec.get("military") else f"FLIGHT PREVIEW    {device} ",
        29,
        ICE,
        "rm",
    )
    y = h - 214
    if choosing:
        d.rounded_rectangle((74, y - 206, 2806, y + 180), 27, (6, 24, 38, 229))
        label(d, (132, y - 140), "AI 全程飞行    /    厦门高崎 05 起飞", 46)
        label(d, (2732, y - 140), "选择目的地后自动起飞、进近和着陆", 36, ICE, "rm")
        for n, (x, end, _, name, runway, eta) in enumerate(DESTINATIONS, 1):
            d.rounded_rectangle((x, y - 65, end, y + 65), 13, ICE)
            label(d, (x + 46, y), f"{n}    {name}", 48, "#092a3b")
            label(d, (end - 46, y), f"跑道 {runway}    /    {eta}", 36, "#133c49", "rm")
        x, end = ROUTE_BACK
        d.rounded_rectangle((x, y - 65, end, y + 65), 13, DARK, MUTED, 2)
        label(d, (x + 48, y), "返回", 45)
        mono(d, (end - 50, y), "ESC", 38, ICE, "rm")
        label(
            d,
            (130, y + 125),
            "本机模型辅助决策，失联时由规则驾驶接手。飞行中按 I 可随时接管。",
            34,
            MUTED,
        )
        return im
    d.rounded_rectangle((108, y - 65, 571, y + 65), 13, ICE)
    label(d, (167, y), "开始飞行", 46, "#092a3b")
    mono(d, (519, y), "ENTER", 34, "#092a3b", "rm")
    d.rounded_rectangle((610, y - 65, 1058, y + 65), 13, (9, 27, 45, 152), MUTED, 2)
    label(d, (662, y), "五边进近", 46)
    mono(d, (996, y), "T", 36, ICE, "rm")
    d.rounded_rectangle((1097, y - 65, 1545, y + 65), 13, (9, 27, 45, 175), MUTED, 2)
    label(d, (1149, y), "民航机库", 46)
    mono(d, (1483, y), "L" if not spec.get("military") else "›", 36, ICE, "rm")
    d.rounded_rectangle((1584, y - 65, 2032, y + 65), 13, (9, 27, 45, 183), MUTED, 2)
    label(d, (1632, y), "厦门自由飞", 46)
    mono(d, (1982, y), "X", 36, ICE, "rm")
    d.rounded_rectangle((2071, y - 65, 2772, y + 65), 13, "#113e50", ICE, 3)
    label(d, (2119, y - 22), "AI 全程飞行", 45, ICE)
    label(d, (2119, y + 30), "高崎  →  翔安 / 金门", 31)
    mono(d, (2722, y), "U", 38, ICE, "rm")
    if status:
        label(d, (109, y - 139), status, 38, ICE)
    label(
        d,
        (109, h - 71),
        "I   AI 起飞       H   操作说明       F11   窗口切换       ESC   退出",
        29,
        MUTED,
    )
    mono(d, (2770, h - 71), "01    /    COASTAL TRAINING", 28, MUTED, "rm")
    return im


def guide(f):
    if f.end:
        return f.end + "    ·    R  重试     M  主菜单"
    if f.airborne and f.aoa > 15:
        return "迎角过大    ↑  推杆减小迎角"
    if (
        not f.airborne
        and f.pitch > 1
        and f.tail_limit - f.pitch < 1.8
        and f.rotation is not None
        and f.rotation < f.spec.rotate - 5
    ):
        return "擦尾风险    ↑  推杆减小抬头角"
    if not f.approach:
        if f.success:
            return "起飞完成    自由飞行     ·     T  进近训练"
        if f.airborne:
            return "G  收起落架    ·    爬升至 500 FT" if f.gear_down else "保持爬升至 500 FT"
        if f.v * KT < f.spec.rotate:
            return f"按住 W 加油门至 100%    ·    {f.spec.rotate} KT 抬轮"
        return "↓  拉杆抬轮    ·    离地后抬至 10° 松杆"
    if not f.airborne:
        if f.lever >= 0.06:
            return "S  收油门    ·    按住空格刹车至停止"
        return f"扰流板 {f.spoilers:.0%}   反推行程 {f.reverse:.0%}   轮刹 {f.wheel_brake:.0%}   {f.rollout:.0f} m   空格刹车"
    if f.z < f.spec.flare:
        return "轻点 ↓ 拉平    ·    S 收油门"
    return (
        f"对正跑道 05    ·    保持 {f.spec.ref * KT:.0f} KT    ·    {f.spec.flare * FT:.0f} FT 拉平"
    )


def ribbon(text, color=WHITE):
    im = Image.new("RGBA", (1330, 80))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 1329, 79), 18, DARK)
    label(d, (665, 39), text, 32, color, "mm")
    return im


def help_image(paused, reg):
    im = Image.new("RGBA", (1250, 1052))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 1249, 1051), 26, (5, 21, 37, 244), outline=(103, 142, 157), width=2)
    label(d, (76, 96), "飞行暂停" if paused else "飞行操作", 55)
    mono(d, (1172, 96), f"{reg}   /   05", 31, ICE, "rm")
    items = [
        ("W / S", "加油门 / 收油门"),
        ("↓ / ↑", "拉杆抬头 / 推杆低头"),
        ("A / D    Q / E", "左右滚转     左右方向舵"),
        ("J / K", "水平安定面配平     低头 / 抬头"),
        ("F / V", "放下一档襟翼 / 收上一档襟翼"),
        ("G   B   Z   SPACE", "起落架   扰流板   反推   机轮刹车"),
        ("C    1 – 6", "循环视角 / 直接选择     拖动环视"),
        ("R    T    M", "重新开始     进近     主菜单"),
        ("I    L    F11", "切换 AI     机库选机     全屏"),
        ("H    ESC / P", "操作说明     暂停 / 继续"),
    ]
    for i, (key, desc) in enumerate(items):
        y = 202 + (71 if paused else 80) * i
        d.line((77, y - 40, 1169, y - 40), (65, 91, 107), 2)
        label(d, (79, y), key, 32, ICE)
        label(d, (525, y), desc, 33)
    if paused:
        for (left, top, right, bottom), text, action in pause_buttons(1052):
            primary = action == "pause"
            d.rounded_rectangle(
                (left - 815, top, right - 815, bottom), 12, ICE if primary else DARK, ICE, 2
            )
            label(
                d,
                ((left + right) / 2 - 815, (top + bottom) / 2),
                text,
                36,
                "#092a3b" if primary else WHITE,
                "mm",
            )
    return im


class HUD:
    def __init__(self, game):
        self.root = game.pixel2d.attachNewNode("flight UI")
        self.game = game
        self.menu, self.top, self.bottom, self.note, self.help = [
            Strip(self.root, n) for n in ("menu", "top", "bottom", "note", "help")
        ]
        self.buttons = Strip(self.root, "actions")
        self.cache = None
        self.last = -1

    def update(self, force=False):
        g = self.game
        w, h = g.win.getXSize(), g.win.getYSize()
        if not w or not h:
            return
        scale = min(w / 2880, h / 1390)
        self.width = w / scale
        h = self.height = min(round(h / scale), 4800)
        self.root.setScale(scale)
        self.root.setX((w - 2880 * scale) / 2)
        key = (
            g.menu,
            g.pause,
            g.help_open,
            g.coach.status,
            w,
            h,
            g.view,
            g.jet.key,
            g.routes.status,
            g.choosing_route,
            g.pilot.enabled,
            g.f.end,
        )
        if self.cache != key or force:
            self.cache = key
            self.last = -1
            for el in [self.menu, self.top, self.bottom, self.note, self.help, self.buttons]:
                el.node.hide()
            if g.menu:
                self.menu.draw(
                    menu_image(h, g.coach.status, g.jet.key, g.routes.status, g.choosing_route),
                    0,
                    0,
                )
            elif not g.help_open:
                self.buttons.draw(toolbar(g), 60, 149)
            if g.pause or g.help_open:
                self.help.draw(help_image(g.pause, g.jet.reg), 815, (h - 1052) // 2)
                self.help.node.setBin("fixed", 90)
        if g.menu or g.t - self.last < 1 / 15:
            return
        self.last = g.t
        f = g.f
        im = Image.new("RGBA", (2760, 85))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 611, 84), 10, DARK)
        mono(d, (28, 42), f"{g.jet.reg}  /  {g.jet.shape['series']}", 31)
        label(d, (564, 42), NAMES[g.view], 30, ICE, "rm")
        d.rounded_rectangle((1144, 0, 1616, 84), 10, DARK)
        mono(d, (1380, 42), f"HDG {f.heading:03.0f}   {f.pitch:+.1f}°", 36, WHITE, "mm")
        d.rounded_rectangle((1895, 0, 2759, 84), 10, DARK)
        advice = g.coach.advice(f)
        if f.impact:
            msg = (
                f"{f.end}   /   形变 {g.jet.damage.amount * 100:.0f} cm   ·   滚轮缩放"
                if g.jet.damage
                else f.end
            )
        elif g.jet.military:
            msg = "航展飞行    /    JSBSim    ·    F4  军机机库"
        elif advice:
            dz, stick, power = advice
            msg = f"{g.coach.status}    4s {dz * FT:+.0f} FT    杆 {stick:+.2f}    油门 {power:.0%}"
        else:
            msg = f"航迹预测    /    {g.coach.status}       ·       H  操作说明"
        label(d, (2327, 42), msg, 29, ICE, "mm")
        self.top.draw(im, 60, 44)
        im = Image.new("RGBA", (2760, 148))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 2759, 147), 14, DARK)
        gear = "DN" if f.gear > 0.995 else "UP" if f.gear < 0.005 else "..."
        items = [
            ("空速   KT", f"{f.v * KT:03.0f}"),
            ("高度   FT", f"{f.z * FT:04.0f}"),
            ("升降率   FPM", f"{f.w * 197:+.0f}"),
            ("油门", f"{f.lever:.0%}"),
            ("襟翼    实际 / 档位", f"{f.flaps:.1f} / {f.flap_target}"),
            ("起落架", gear),
            ("扰流板", f"{f.spoilers:.0%}"),
            ("平尾配平", f"{f.trim:+.1f}°"),
        ]
        for i, (title, value) in enumerate(items):
            x = 43 + i * 344
            if i:
                d.line((x - 36, 32, x - 36, 116), (76, 99, 117), 2)
            label(d, (x, 39), title, 25, MUTED)
            mono(d, (x, 97), value, 51, ICE if i < 2 else WHITE)
        if g.view != 1:
            self.bottom.draw(im, 60, h - 191)
        if g.pause or g.help_open:
            return
        im = ribbon(guide(f), ORANGE if f.end and not f.success else WHITE)
        if g.pilot.status:
            overlay = Image.new("RGBA", (1330, 154))
            overlay.paste(im, (0, 0))
            d = ImageDraw.Draw(overlay)
            d.rounded_rectangle((0, 85, 1329, 153), 14, DARK)
            label(d, (665, 119), g.pilot.status, 29, ICE, "mm")
            im = overlay
        self.note.draw(
            im, 775, 265 if g.view in (1, 5) else h - 298 - (74 if g.pilot.status else 0)
        )
