"""Read benchmark measurements and calculate scalability metrics."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("workload", "n", "p", "serial_time_sec", "parallel_time_sec",
          "speedup", "efficiency", "cost_worker_sec", "overhead_worker_sec",
          "serial_fraction")


def calculate(raw):
    samples = defaultdict(dict)
    with raw.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            workload, n, p = row["workload"], int(row["n"]), int(row["p"])
            run, seconds = int(row["run"]), float(row["time_sec"])
            runs = samples[workload, n, p]
            if n < 1 or p < 0 or run < 1 or not math.isfinite(seconds) or seconds <= 0:
                raise ValueError(f"Invalid timing row {row}")
            if run in runs:
                raise ValueError(f"Duplicate timing row {row}")
            runs[run] = seconds

    rows = []
    for (workload, n, p), runs in sorted(samples.items()):
        if p == 0:
            continue
        baseline = samples.get((workload, n, 0))
        if not baseline or baseline.keys() != runs.keys():
            raise ValueError(f"Missing or incomplete serial baseline for {workload}, n={n}")
        serial, parallel = median(baseline.values()), median(runs.values())
        speedup = serial / parallel
        cost = p * parallel
        fraction = (1 / speedup - 1 / p) / (1 - 1 / p) if p > 1 else None
        rows.append(dict(zip(FIELDS, (workload, n, p, serial, parallel, speedup,
                                      speedup / p, cost, cost - serial, fraction))))
    if not rows:
        raise ValueError("No parallel runs in raw timings")
    return rows


def print_table(rows):
    print("\n n           p      TS (s)      TP (s)   Speedup   Efficiency"
          "   Cost (worker·s)   Overhead (worker·s)   Serial f")
    for row in rows:
        f = row["serial_fraction"]
        fraction = "N/A" if f is None else f"{f:.4f}"
        print(f"{row['n']:>11,} {row['p']:>2} {row['serial_time_sec']:>11.6f} "
              f"{row['parallel_time_sec']:>11.6f} {row['speedup']:>9.4f} "
              f"{row['efficiency']:>12.4f} {row['cost_worker_sec']:>17.6f} "
              f"{row['overhead_worker_sec']:>21.6f} {fraction:>10}")


def print_efficiency_estimates(rows, target=0.6):
    by_workers = defaultdict(list)
    for row in rows:
        by_workers[row["workload"], row["p"]].append((row["n"], row["efficiency"]))

    print(f"\nEfficiency target: E >= {target:.2f}")
    for (workload, workers), points in sorted(by_workers.items()):
        if (workload, workers // 2) not in by_workers or workers % 2:
            continue
        points.sort()
        for index, (n, efficiency) in enumerate(points):
            if efficiency >= target:
                if index == 0:
                    print(f"{workload}, p={workers}: met at smallest tested n={n:,}")
                else:
                    low_n, low_efficiency = points[index - 1]
                    fraction = (target - low_efficiency) / (efficiency - low_efficiency)
                    estimate = round(math.exp(math.log(low_n) + fraction * math.log(n / low_n)))
                    print(f"{workload}, p={workers}: estimated n≈{estimate:,}, "
                          f"between {low_n:,} and {n:,} (log-size interpolation)")
                break
        else:
            print(f"{workload}, p={workers}: target not observed through n={points[-1][0]:,}")


def generate(raw, output):
    rows = calculate(raw)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "serial_fraction": "N/A"
                             if row["serial_fraction"] is None else row["serial_fraction"]})
    print_table(rows)
    print_efficiency_estimates(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", nargs="?", type=Path, default=ROOT / "results/raw_timings.csv")
    parser.add_argument("output", nargs="?", type=Path, default=ROOT / "results/metrics.csv")
    args = parser.parse_args()
    generate(args.raw, args.output)

