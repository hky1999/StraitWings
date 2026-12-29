"""Optional Game2Player takeoff partner. Never call the local model on the game thread."""

import base64
import io
import json
from http.client import HTTPConnection
from queue import SimpleQueue
from threading import Thread
from time import monotonic

from .flight import FT, KT, STEP, Controls, clamp
from .hud import guide, ribbon

ALLOWED = {"roll": "W", "rotate": "ArrowDown", "gear": "G", "climb": "WAIT"}
TTL = 8.0


def decide(hint, *, route=False):
    # Only the exact instruction ribbon is encoded, never the desktop or GPU frame.
    from PIL import Image

    im = Image.new("RGB", (720, 96), (85, 99, 111))
    bar = ribbon(hint).resize((665, 40))
    im.paste(bar, (27, 29), bar)
    data = io.BytesIO()
    im.save(data, "PNG")
    uri = "data:image/png;base64," + base64.b64encode(data.getvalue()).decode("ascii")
    schema = {
        "type": "object",
        "properties": {
            "key": {"type": "string", "enum": ["W", "S", "ArrowDown", "ArrowUp", "G", "WAIT"]}
        },
        "required": ["key"],
        "additionalProperties": False,
    }
    prompt = """Read the first keyboard symbol in the game's center instruction banner, BEFORE the bullet · . Output that key as a JSON object. This is a button matching task.
按住 W means keep pressing W even at full throttle. Ignore the future reminder after the bullet (e.g. 145 KT 抬轮).
Only if the actual down arrow ↓ is shown as the first symbol, use ArrowDown. ↑ means ArrowUp.
G means G. S means S. If no button is displayed (保持爬升 or 对正跑道), choose WAIT.
Return one JSON object with the field key."""
    if route:
        schema["properties"]["key"]["enum"].append("F")
        prompt += "\nF means F. Only output the first indicated key, including when the airplane is descending."
    body = {
        "model": "game2player-4b",
        "temperature": 0,
        "seed": 5487,
        "max_tokens": 32,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "button", "strict": True, "schema": schema},
        },
        "messages": [
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": uri}},
                    {"type": "text", "text": "Choose the next key for the frame."},
                ],
            },
        ],
    }
    client = HTTPConnection("127.0.0.1", 18157, timeout=20 if route else 12)
    try:
        client.request(
            "POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"}
        )
        response = client.getresponse()
        if response.status != 200:
            raise OSError(response.status)
        result = json.loads(response.read(65536))
        key = json.loads(result["choices"][0]["message"]["content"])["key"]
        if key not in ALLOWED.values() and not (route and key in ("S", "F")):
            raise ValueError("unsupported control")
        return key
    finally:
        client.close()


def phase(f):
    if f.airborne:
        return "gear" if f.gear_down else "climb"
    return "roll" if f.v * KT < f.spec.rotate else "rotate"


class Pilot:
    def __init__(self, infer=decide, clock=monotonic):
        self.infer = infer
        self.clock = clock
        self.generation = 0
        self.pending = None
        self.results = SimpleQueue()
        self.observations = []
        self.actions = []
        self.stop()

    def invalidate(self):
        self.generation += 1
        self.agreed = None
        self.next = 0
        self.stamp = self.clock()

    def stop(self, message=""):
        self.invalidate()
        self.enabled = False
        self.status = message
        self.started = False
        self.offline = False
        self.last = ""

    def toggle(self, f):
        if self.enabled:
            self.stop("已手动接管")
        elif f.end:
            return
        else:
            self.stop()
            self.enabled = True
            self.started = f.v > 1 or f.lever > 0.05 or f.airborne
            self.flare_time = 0
            self.hold = f.z if f.success else None
            self.status = (
                "规则辅助进近"
                if f.approach
                else "规则辅助平飞"
                if f.success
                else "AI 起飞    ·    正在读取提示"
            )
            self.observations.clear()
            self.actions.clear()

    def request(self, token, hint):
        try:
            key = self.infer(hint)
        except Exception:
            key = None
        self.results.put((token, key))

    def poll(self, f):
        now = self.clock()
        if not self.enabled:
            if now - self.stamp > 4:
                self.status = ""
            return
        if f.end:
            self.stop()
            return
        if f.approach or f.success:
            if self.pending and not self.results.empty():
                self.results.get_nowait()
                self.pending = None
            if f.success and self.hold is None:
                self.hold = f.z
                self.invalidate()
            self.status = (
                "规则辅助    ·    五边进近与刹停"
                if f.approach
                else f"规则辅助    ·    保持平飞   {self.hold * FT:.0f} FT"
            )
            return
        current = phase(f)
        if not self.results.empty():
            (gen, t0, part), key = self.results.get_nowait()
            self.pending = None
            age = now - t0
            valid = gen == self.generation and age <= TTL and part == current
            used = valid and key == ALLOWED[current] and (current != "roll" or not self.started)
            self.observations.append((part, key, round(age, 2), used))
            if valid:
                self.offline = key is None
                self.next = now + (8 if key is None else 1.3)
                if used:
                    self.agreed = current
                    self.last = f"{key}  {age:.1f}s"
                elif key:
                    self.last = "指令不匹配"
        if self.pending and now - self.pending[1] > TTL:
            self.offline = True
        if (
            current in ("roll", "gear")
            and (current != "roll" or not self.started)
            and self.pending is None
            and now >= self.next
            and self.agreed != current
        ):
            self.pending = (self.generation, now, current)
            Thread(target=self.request, args=(self.pending, guide(f)), daemon=True).start()
        # Rotation takes less time than a model request. Use live telemetry for it.
        if self.agreed == "roll" or now - self.stamp >= TTL or self.offline:
            if not self.started:
                self.actions.append(
                    ("W", "model" if self.agreed == "roll" else "assist", round(f.v * KT, 1))
                )
            self.started = True
        label = (
            "模型离线或超时"
            if self.offline
            else (
                f"模型读取中 {now - self.pending[1]:.1f}s"
                if self.pending
                else "模型 " + self.last
                if self.last
                else "实时控制"
            )
        )
        self.status = (
            f"AI 起飞   ·   {label}   ·   {'实时辅助' if self.started else '等待放行'}   ·   I 接管"
        )

    def control(self, f):
        if f.end:
            return Controls()
        if f.approach:
            if not f.airborne:
                return Controls(throttle=-1, autobrake=True)
            f.gear_down = True
            if f.z < f.spec.flare or self.flare_time:
                self.flare_time += STEP
            return Controls(
                stick=float(
                    0 < self.flare_time <= 0.65 / f.spec.response
                    and f.pitch < min(6.5, f.tail_limit - 0.65)
                ),
                throttle=-1
                if self.flare_time
                else clamp((f.spec.approach[1] - f.lever) * 4 + (f.spec.ref - f.v) * 0.05, -1, 1),
                roll=clamp(-0.1 * f.bank, -0.6, 0.6),
                rudder=clamp(-0.1 * ((f.yaw + 180) % 360 - 180) - 0.02 * f.x, -0.3, 0.3),
            )
        if f.success and f.airborne:
            if self.hold is None:
                self.hold = f.z
            vertical = clamp((self.hold - f.z) * 0.14, -5, 5)
            target = clamp(
                (
                    f.spec.mass * 9.81 / (0.6125 * f.spec.area * max(f.v, 45) ** 2)
                    - f.spec.lift(0, f.flaps, 0)
                )
                / f.spec.alpha_slope,
                1,
                10,
            )
            return Controls(
                stick=clamp(
                    0.10 * (target - f.pitch)
                    + 0.054 * (vertical - f.w)
                    + (0.40 * (target - 5) - 0.43 * f.trim) / (6.5 * f.spec.response),
                    -1,
                    1,
                ),
                throttle=clamp(2 * (0.38 - f.lever) + 0.06 * (f.spec.ref * 1.4 - f.v), -1, 1),
                roll=clamp(-0.08 * f.bank, -0.6, 0.6),
            )
        if not self.started:
            return Controls()
        if not f.airborne:
            return Controls(throttle=1, stick=float(f.v * KT >= f.spec.rotate and f.pitch < 10))
        if f.gear_down and f.w > 0 and f.z > 1 and (self.agreed == "gear" or f.z * FT >= 145):
            self.actions.append(
                ("G", "model" if self.agreed == "gear" else "assist", round(f.z * FT, 1))
            )
            f.gear_down = False
        target = clamp(10.5 + (8 - f.w) * 0.35, 6.5, 13)
        return Controls(
            throttle=1,
            stick=clamp((target - f.pitch) * 0.105, -0.55, 0.75),
            roll=clamp(-0.06 * f.bank, -0.35, 0.35),
        )
