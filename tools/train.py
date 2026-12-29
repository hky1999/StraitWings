"""Run python -m tools.train from the root. Deterministic CPU training, no online data."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from src.fdm import Dynamics
from src.performance import SHAPES, performance
from src.predict import CENTER, OUTPUT, SCALE, WEIGHTS, airframe_features


def trajectories(chunk, mesh="737-800"):
    sim = Dynamics(0.04, mesh)
    result = []
    for row in chunk:
        sim.reset(*map(float, row[:11]))
        for _ in range(100):
            sim.tick()
        v, w, z, *_ = sim.read()
        result.append([z - 150, w, v - row[0]])
    return result


def dataset(rng, n):
    x = rng.uniform(
        [52, -19, -11, 0, 0, 0, 0, 0, -1, 0, -4], [155, 19, 21, 1, 68, 40, 1, 1, 1, 1, 6], (n, 11)
    ).astype("f")
    x[:, 6:8] = np.round(x[:, 6:8])
    x[: n // 2, 7] = 0
    x[: n // 4, 0] = rng.uniform(63, 95, n // 4)
    x[: n // 4, 1] *= 0.4
    x[: n // 4, 2] = rng.uniform(-1, 12, n // 4)
    x[: n // 4, 4] *= 0.2
    x[: n // 4, 8] *= 0.4
    x[n // 2 : 3 * n // 4, 5] = 0
    names = list(SHAPES)
    chunks = np.array_split(x, max(len(names), n // 256))
    keys = [names[i % len(names)] for i in range(len(chunks))]
    with ProcessPoolExecutor(max_workers=5) as pool:
        y = np.vstack(list(pool.map(trajectories, chunks, keys))).astype("f")
    x = np.vstack(
        [
            np.column_stack((a, np.tile(airframe_features(performance(k)), (len(a), 1))))
            for k, a in zip(keys, chunks, strict=True)
        ]
    ).astype("f")
    if not np.isfinite(y).all():
        raise ValueError("Invalid JSBSim sample")
    return (x - CENTER) / SCALE, y / OUTPUT


def train():
    rng = np.random.default_rng(5487)
    x, y = dataset(rng, 90112)
    test_x, test_y = dataset(rng, 5632)
    np.savez_compressed(WEIGHTS.parents[1] / ".local" / "jsb_validation.npz", x=test_x, y=test_y)
    params = []
    for a, b in [(len(CENTER), 128), (128, 128), (128, 96), (96, 3)]:
        params += [rng.normal(0, (1 / a) ** 0.5, (a, b)).astype("f"), np.zeros(b, "f")]
    m, s = [0] * 8, [0] * 8
    for epoch in range(55):
        for ix in rng.permutation(len(x)).reshape(-1, 512):
            h = [x[ix]]
            for j in range(0, 8, 2):
                z = h[-1] @ params[j] + params[j + 1]
                h.append(np.maximum(0.0, z) if j < 6 else z)
            grad = (h[-1] - y[ix]) / len(ix)
            for j in range(6, -1, -2):
                first = h[j // 2]
                grads = first.T @ grad, grad.sum(0)
                if j:
                    grad = (grad @ params[j].T) * (first > 0)
                for k, g in enumerate(grads, j):
                    m[k] = 0.9 * m[k] + 0.1 * g
                    s[k] = 0.999 * s[k] + 0.001 * g * g
                    params[k] -= (0.001 if epoch < 43 else 0.00025) * m[k] / (np.sqrt(s[k]) + 1e-8)
        if epoch % 5 == 4:
            pred = test_x
            for j in range(0, 8, 2):
                pred = pred @ params[j] + params[j + 1]
                if j < 6:
                    pred = np.maximum(0.0, pred)
            print(
                epoch + 1, "MAE (m, m/s, m/s)", np.abs((pred - test_y) * OUTPUT).mean(0), flush=True
            )
    np.savez_compressed(WEIGHTS, *params)


if __name__ == "__main__":
    train()
