"""Compare CPU and NPU inference. Check sampled trajectories against JSBSim."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"

import json
import time

import numpy as np

from src.flight import Flight
from src.predict import (
    BATCH,
    CENTER,
    SCALE,
    SCENARIOS,
    Predictor,
    features,
    probe_batch,
)
from tools.train import trajectories


def measure(fn, states, n):
    t = []
    for i in range(n):
        start = time.perf_counter_ns()
        fn(features(states[i % len(states)]))
        t.append((time.perf_counter_ns() - start) / 1e6)
    return dict(
        zip(["median_ms", "p95_ms"], np.percentile(t, [50, 95]).round(3).tolist(), strict=False)
    )


def main():
    states = [
        Flight.inbound(),
        Flight.inbound("A380-800"),
        Flight.inbound("C919"),
        Flight.inbound("787-9"),
        Flight(v=87, w=6, pitch=9, power=0.91, lever=1),
        Flight(v=118, w=-2, pitch=1, bank=25, flaps=0, gear=0, power=0.5, lever=0.5),
    ]
    t = time.perf_counter()
    x = features(states[0])
    npu = Predictor(strict=True)
    a = npu.run(x)
    first = (time.perf_counter() - t) * 1000
    assert npu.device.startswith("NPU")
    cpu = Predictor("CPU")
    cpu_ov = Predictor("OV_CPU", strict=True)
    cpu_ov.run(x)
    b = cpu.run(x)
    assert np.max(np.abs(a - b)) < 1
    errors = []
    for state in states:
        batch = features(state)
        actual = probe_batch(batch) * SCALE + CENTER
        take = np.arange(0, len(actual), 32)
        expected = trajectories(actual[take], state.mesh)
        observed = npu.run(batch).reshape(-1, 3)[take]
        errors.extend(np.abs(observed - expected))
    errors = np.asarray(errors)
    small = Predictor(strict=True, scenarios=1)
    single = Predictor("CPU", scenarios=1)
    small.run(x)
    single.run(x)
    report = {
        "device": npu.device,
        "candidates": BATCH,
        "scenarios": SCENARIOS,
        "nominal_npu": measure(small.run, states, 250),
        "nominal_cpu": measure(single.run, states, 250),
        "setup_and_first_ms": round(first, 2),
        "npu": measure(npu.run, states, 250),
        "cpu_numpy": measure(cpu.run, states, 250),
        "cpu_openvino": measure(cpu_ov.run, states, 250),
        "comparison_rows": len(errors),
        "mean_abs_error_vs_jsbsim_m_mps_mps": errors.mean(0).round(3).tolist(),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
