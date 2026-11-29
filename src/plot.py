"""Generate four scalability plots and a combined dashboard."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PLOTS = (
    ("parallel_time_sec", "execution_time", "Execution time", "Median time (s)"),
    ("speedup", "speedup", "Speedup", "Speedup (ratio)"),
    ("efficiency", "efficiency", "Efficiency", "Efficiency (ratio)"),
    ("overhead_worker_sec", "overhead", "Total overhead", "Overhead (worker-seconds)"),
)


def draw(ax, series, workers, field, title, label):
    for (workload, n), rows in sorted(series.items()):
        points = sorted((int(row["p"]), float(row[field])) for row in rows)
        x, y = zip(*points)
        ax.plot(x, y, marker="o", label=f"{workload}, n={n:,}")
    if field == "speedup":
        ax.plot(workers, workers, "--", color="0.35", label="Ideal linear speedup")
    ax.set(title=title, xlabel="Worker count p (processes)", ylabel=label, xticks=workers)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)


def generate(metrics_file, figures):
    with metrics_file.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("No metrics to plot")
    series = defaultdict(list)
    for row in rows:
        series[row["workload"], int(row["n"])].append(row)
    workers = sorted({int(row["p"]) for row in rows})
    figures.mkdir(parents=True, exist_ok=True)

    dashboard, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    dashboard.suptitle("Parallel performance dashboard", fontsize=16)
    for ax, (field, filename, title, label) in zip(axes.flat, PLOTS):
        draw(ax, series, workers, field, title, label)
        figure, single = plt.subplots(figsize=(7.5, 4.8), layout="constrained")
        draw(single, series, workers, field, title, label)
        figure.savefig(figures / f"{filename}.png", dpi=150)
        plt.close(figure)
    dashboard.savefig(figures / "dashboard.png", dpi=150)
    plt.close(dashboard)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metrics", nargs="?", type=Path, default=ROOT / "results/metrics.csv")
    parser.add_argument("figures", nargs="?", type=Path, default=ROOT / "figures")
    args = parser.parse_args()
    generate(args.metrics, args.figures)

