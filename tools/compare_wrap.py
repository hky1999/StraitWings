"""Compare fixed-load desktop trials against a local OpenAP/WRAP wheel."""

import argparse
import csv
from pathlib import Path
from zipfile import ZipFile

from src.design import TYPES
from src.performance import performance

METRICS = {
    "to_v_lof": ("liftoff_mps", 1),
    "to_d_tof": ("roll_m", 1000),
    "fa_va_avg": ("approach_15s_mps", 1),
    "ld_v_app": ("touchdown_mps", 1),
    "ld_d_brk": ("braking_m", 1000),
}


def compare(archive, rows):
    for mesh in TYPES:
        code = {"737-800": "b738"}.get(mesh, performance(mesh).model.lower())
        path = f"openap/data/wrap/{code}.txt"
        if path not in archive.namelist():
            print(f"{mesh} has no direct WRAP record")
            continue
        lines = archive.read(path).decode().splitlines()
        # Fixed-width field boundaries in the 2.6.2 distribution.
        tables = {line.split()[0]: line[75:97].split() for line in lines if line.strip()}
        for key, (column, scale) in METRICS.items():
            ref, low, high = map(float, tables[key])
            value = float(rows[mesh][column]) / scale
            yield (
                mesh,
                code,
                key,
                round(value, 6),
                round(100 * (value / ref - 1), 2),
                int(low <= value <= high),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path, help="Path to the openap 2.6.2 wheel (no installation)")
    parser.add_argument("--trials", type=Path, default=Path("docs/flight-trials.csv"))
    parser.add_argument("--csv", type=Path, default=Path("docs/flight-comparison.csv"))
    args = parser.parse_args()
    with args.trials.open(encoding="utf8") as src, ZipFile(args.wheel) as archive:
        data = list(compare(archive, {row["mesh"]: row for row in csv.DictReader(src)}))
    if not data:
        raise ValueError("No matching WRAP records")
    with args.csv.open("w", encoding="utf8", newline="") as dest:
        table = csv.writer(dest, lineterminator="\n")
        table.writerow(["series", "icao", "metric", "game_mps_or_km", "percent_vs_opt", "in_range"])
        table.writerows(data)
    print(f"{sum(r[-1] for r in data)}/{len(data)} within published interval")
    for k in METRICS:
        diffs = [row[-2] for row in data if row[2] == k]
        print(k, min(diffs), max(diffs))
