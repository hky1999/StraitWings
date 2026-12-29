"""Repeatable sea-level coast training trials at 120 Hz. Not operational data."""

from src.flight import KT, STEP, Controls, Flight
from src.performance import SHAPES, performance


def trial(mesh):
    p = performance(mesh)
    f = Flight(mesh=mesh)
    lift = None
    for i in range(int(90 / STEP)):
        f.step(Controls(stick=int(f.v * KT >= p.rotate and f.pitch < 10.5), throttle=1))
        if f.airborne and not lift:
            lift = (f.v, f.y - 125, (i + 1) * STEP)
        if f.airborne and f.z > 3:
            f.gear_down = False
        if f.success or f.end:
            break
    if not f.success:
        raise AssertionError((mesh, f))
    climb = (i + 1) * STEP
    f = Flight.inbound(mesh)
    flare = touchdown = None
    slope = approach = 0
    for _ in range(int(96 / STEP)):
        if flare is None and f.z < p.flare:
            flare = 0
        if flare is not None:
            flare += STEP
        f.step(
            Controls(
                stick=int(flare is not None and flare <= 0.65 / p.response),
                throttle=-int(flare is not None),
                autobrake=not f.airborne,
            )
        )
        if f.touchdown is not None and touchdown is None:
            touchdown = f.v, f.y
        if f.dynamics and f.dynamics.samples == 1800:
            assert f.dynamics.spec.model == p.model
            slope, approach = f.w, f.v
        if f.end:
            break
    if not f.success:
        raise AssertionError((mesh, f))
    return *lift, climb, slope, approach, *touchdown, f.touchdown, f.y - touchdown[1]


if __name__ == "__main__":
    import argparse
    import csv
    import sys

    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--csv")
    args = cmd.parse_args()
    rows = []
    for mesh in SHAPES:
        p = performance(mesh)
        rows.append([mesh, p.model, *[round(v, 3) for v in trial(mesh)]])

    def write(out):
        table = csv.writer(out, lineterminator="\n")
        table.writerow(
            [
                "mesh",
                "model",
                "liftoff_mps",
                "roll_m",
                "liftoff_s",
                "climb_500ft_s",
                "vertical_15s_mps",
                "approach_15s_mps",
                "touchdown_mps",
                "threshold_m",
                "sink_mps",
                "braking_m",
            ]
        )
        table.writerows(rows)

    if args.csv:
        with open(args.csv, "w", encoding="utf8", newline="") as out:
            write(out)
    else:
        write(sys.stdout)
