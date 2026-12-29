"""Batch short-horizon flight estimates. No model output feeds the simulation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
import numpy as np

WEIGHTS = Path(__file__).resolve().parents[1] / 'assets/preview.npz'
# Each row proposes a constant elevator and throttle setting for four seconds.
BATCH = 512
STICKS, LEVERS = np.meshgrid(np.linspace(-1, 1, 31), np.linspace(0, 1, 16))
CENTER = np.array([92, 0, 4, .5, 0, 14, .5, .4, 0, .5, 1], 'f')
SCALE = np.array([50, 14, 12, .5, 45, 20, .5, .6, 1, .5, 5], 'f')
OUTPUT = np.array([38, 12, 10], 'f')


def features(f):
    a = np.tile(np.array([f.v, f.w, f.pitch, f.power, abs(f.bank), f.flaps, f.gear,
                         f.spoilers, f.elevator, f.lever, f.trim], 'f'), (BATCH, 1))
    a[1:497, 8] = STICKS.ravel()
    a[1:497, 9] = LEVERS.ravel()
    a[497:, 8] = np.linspace(-.12, .12, 15)
    return (a - CENTER) / SCALE


class Predictor:
    def __init__(self, requested="NPU", strict=False):
        self.device = "..."
        self.reason = ""
        self.ms = 0
        self.calls = 0
        self.ov_call = None
        self.strict = strict
        self.params = list(np.load(WEIGHTS).values())
        if requested == "CPU":
            self.device = "CPU"
            return
        try:
            import openvino as ov
            import openvino.opset13 as ops
            core = ov.Core()
            node = x = ops.parameter([BATCH, len(CENTER)], np.float32)
            for i in range(0, len(self.params), 2):
                node = ops.add(ops.matmul(node, self.params[i], False, False), self.params[i+1])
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
                y = y @ self.params[i] + self.params[i+1]
                if i + 2 < len(self.params):
                    y = np.maximum(0., y)
        self.ms = (time.perf_counter() - t) * 1000
        self.calls += 1
        return y * OUTPUT


class Coach:
    """At most one outstanding prediction. UI polling never waits for a worker."""
    def __init__(self, device):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="preview")
        self.worker = self.pool.submit(Predictor, device)
        self.model = None
        self.status = '...'
        self.result = None
        self.pending = None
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
        if not self.pending and t - self.last >= (.1 if f.airborne else .5):
            self.last = t
            self.pending = self.pool.submit(self.model.run, features(f))

    def advice(self, f):
        if self.result is None or not f.airborne or not 52 < f.v < 155 or abs(f.w) > 23:
            return None
        target_w = (-.6 if f.z < 10 else -3.7) if f.approach else 6.
        target_v = 72 if f.approach else 94
        dz, w, dv = self.result.T
        grid = features(f)
        score = (abs(w-target_w) + .45 * abs(f.v+dv-target_v) +
                 1.3 * abs(grid[:,8]) + .35 * abs(grid[:,9]-grid[0,9]))
        best = score.argmin()
        return float(dz[0]), float(grid[best,8]), float(grid[best,9] * .5 + .5)

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)
