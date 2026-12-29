"""Batch short-horizon flight estimates. No model output feeds the simulation."""

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

WEIGHTS = Path(__file__).resolve().parents[1] / "assets/preview.npz"
# Each row proposes a constant elevator and throttle setting for four seconds.
BATCH = 512
# Repeat each policy at nominal state and with bounded small perturbations.
# These are sensitivity probes, not a calibrated probability distribution.
SCENARIOS = 16


def airframe_features(p):
    return [
        p.area * 1000 / p.mass,
        p.thrust(0) / p.mass,
        p.alpha_slope,
        p.flap_curve[2][1],
        p.approach[0],
        p.response,
        p.spool,
        p.cd0,
        p.induced,
    ]


PERTURB = np.zeros((SCENARIOS, 1, 20), "f")
PERTURB[1:, :, :11] = np.random.default_rng(35058).uniform(
    -1, 1, (SCENARIOS - 1, 1, 11)
) * np.array([1.8, 0.7, 0.37, 0.035, 0, 0, 0, 0, 0.05, 0.025, 0.10])
STICKS, LEVERS = np.meshgrid(np.linspace(-1, 1, 31), np.linspace(0, 1, 16))
CENTER = np.array(
    [92, 0, 4, 0.5, 0, 14, 0.5, 0.4, 0, 0.5, 1, 2, 2.75, 0.076, 0.23, 0.68, 0.9, 3, 0.020, 0.042],
    "f",
)
SCALE = np.array(
    [
        50,
        14,
        12,
        0.5,
        45,
        20,
        0.5,
        0.6,
        1,
        0.5,
        5,
        0.32,
        0.48,
        0.008,
        0.19,
        0.23,
        0.28,
        0.7,
        0.005,
        0.008,
    ],
    "f",
)
OUTPUT = np.array([38, 12, 10], "f")


def features(f):
    a = np.tile(
        np.array(
            [
                f.v,
                f.w,
                f.pitch,
                f.power,
                abs(f.bank),
                f.flaps,
                f.gear,
                f.spoilers,
                f.elevator,
                f.lever,
                f.trim,
                *airframe_features(f.spec),
            ],
            "f",
        ),
        (BATCH, 1),
    )
    a[1:497, 8] = STICKS.ravel()
    a[1:497, 9] = LEVERS.ravel()
    a[497:, 8] = np.linspace(-0.12, 0.12, 15)
    return (a - CENTER) / SCALE


def probe_batch(x):
    states = x[None] * SCALE + CENTER + PERTURB
    for i in (3, 8, 9):
        np.clip(states[:, :, i], -1 if i == 8 else 0, 1, out=states[:, :, i])
    states[0] = x * SCALE + CENTER
    return ((states - CENTER) / SCALE).reshape((-1, len(CENTER)))


class Predictor:
    def __init__(self, requested="NPU", strict=False, scenarios=SCENARIOS):
        self.scenarios = scenarios
        self.device = "..."
        self.reason = ""
        self.ms = 0
        self.calls = 0
        self.ov_call = None
        self.strict = strict
        with np.load(WEIGHTS) as saved:
            self.params = list(saved.values())
        if requested == "CPU":
            self.device = "CPU"
            return
        if requested == "OV_CPU":
            requested = "CPU"
        try:
            import openvino as ov
            import openvino.opset13 as ops

            core = ov.Core()
            node = x = ops.parameter([BATCH * scenarios, len(CENTER)], np.float32)
            for i in range(0, len(self.params), 2):
                node = ops.add(ops.matmul(node, self.params[i], False, False), self.params[i + 1])
                if i + 2 < len(self.params):
                    node = ops.relu(node)
            model = ov.Model([node], [x], "strait_preview")
            compiled = core.compile_model(model, requested)
            devices = compiled.get_property("EXECUTION_DEVICES")
            if not all(name.startswith(requested) for name in devices) or not devices:
                raise RuntimeError(str(devices))
            self.device = "+".join(devices)
            self.ov_call = compiled
        except Exception as e:
            self.fallback(e)

    def fallback(self, e):
        if self.strict:
            raise e
        self.reason = str(e)
        self.device = "CPU"
        self.ov_call = None

    def run(self, x):
        t = time.perf_counter()
        if self.scenarios > 1:
            x = probe_batch(x)
        if self.ov_call is not None:
            try:
                y = self.ov_call([x])[0]
                if not np.isfinite(y).all():
                    raise ValueError("Non-finite model output")
            except Exception as e:
                self.fallback(e)
        if self.ov_call is None:
            y = x
            for i in range(0, len(self.params), 2):
                y = y @ self.params[i] + self.params[i + 1]
                if i + 2 < len(self.params):
                    y = np.maximum(0.0, y)
        self.ms = (time.perf_counter() - t) * 1000
        self.calls += 1
        return (y * OUTPUT).reshape(self.scenarios, BATCH, 3)


class Coach:
    """At most one outstanding prediction. UI polling never waits for a worker."""

    def __init__(self, device):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="preview")
        self.worker = self.pool.submit(Predictor, device)
        self.model = None
        self.status = "..."
        self.result = None
        self.pending = None
        self.last = -1

    def reset(self):
        if self.pending:
            self.pending.cancel()
        self.pending = None
        self.result = None
        self.last = -1

    def update(self, f, t):
        if self.model is None:
            if self.worker.done():
                self.model = self.worker.result()
            else:
                return
        if self.pending and self.pending.done():
            outputs = self.pending.result()
            self.pending = None
            self.status = self.model.device
            self.result = outputs
        if not self.pending and (f.airborne or self.result is None) and t - self.last >= 0.1:
            self.last = t
            self.pending = self.pool.submit(self.model.run, features(f))

    def advice(self, f):
        if self.result is None or not f.airborne or not 52 < f.v < 155 or abs(f.w) > 23:
            return None
        target_w = (-0.6 if f.z < 10 else -3.7) if f.approach else 6.0
        target_v = f.spec.ref if f.approach else f.spec.rotate / 1.94384449 + 19
        dz, w, dv = self.result.transpose(2, 0, 1)
        grid = features(f)
        score = (
            abs(w - target_w)
            + 0.45 * abs(f.v + dv - target_v)
            + 1.3 * abs(grid[:, 8])
            + 0.35 * abs(grid[:, 9] - grid[0, 9])
        )
        best = (score.mean(0) + 0.35 * score.std(0)).argmin()
        return float(dz[0, 0]), float(grid[best, 8]), float(grid[best, 9] * 0.5 + 0.5)

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)
