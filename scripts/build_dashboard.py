"""Build the static historical dashboard from the original public benchmark CSVs."""
import argparse
import csv
import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from metrics import calculate, FIELDS  # original benchmark calculations

METRICS = ROOT / "results/metrics.csv"
RAW = ROOT / "results/raw_timings.csv"
SIZES = (1000000, 10000000, 100000000)
WORKERS = (1, 2, 4, 8)


def verified_data():
    with METRICS.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    original = {(r["workload"], int(r["n"]), int(r["p"])): r for r in rows}
    if len(rows) != len(original) or set(original) != {
        ("sum", n, p) for n in SIZES for p in WORKERS
    }:
        raise ValueError("Unexpected summary dimensions")
    calculated = calculate(RAW)
    if len(calculated) != len(rows):
        raise ValueError("Expected one result per recorded summary row")
    for actual in calculated:
        key = (actual["workload"], actual["n"], actual["p"])
        recorded = original[key]
        for field in FIELDS[3:]:
            if actual[field] is None:
                if recorded[field] != "N/A":
                    raise ValueError(f"{key}: Expected N/A in {field}")
            elif not math.isclose(actual[field], float(recorded[field]), rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError(f"{key}: Inconsistent {field}")
    with RAW.open(newline="", encoding="utf-8") as handle:
        raw_rows = list(csv.DictReader(handle))
    raw = [{"workload": r["workload"], "n": int(r["n"]), "p": int(r["p"]),
            "run": int(r["run"]), "time_sec": float(r["time_sec"])} for r in raw_rows]
    counts = Counter((r["workload"], r["n"], r["p"], r["run"]) for r in raw)
    if counts != Counter({("sum", n, p, run): 1 for n in SIZES
                          for p in (0, *WORKERS) for run in range(1, 6)}):
        raise ValueError("Unexpected raw trial dimensions")
    # Use the exact values in the original metrics CSV, after cross-checking them.
    metrics = [{f: (r[f] if f == "workload" else int(r[f]) if f in ("n", "p")
                    else None if r[f] == "N/A" else float(r[f])) for f in FIELDS} for r in rows]
    return {"metrics": metrics, "raw": raw}


def build(out):
    out = Path(out).resolve()
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose an empty output directory")
    if out == ROOT or ROOT / ".git" == out or ROOT / "dashboard" == out:
        raise ValueError("Do not build over tracked source files")
    out.mkdir(parents=True, exist_ok=True)
    data = verified_data()
    for file in ("index.html", "style.css", "app.js"):
        shutil.copyfile(ROOT / "dashboard" / file, out / file)
    for path in (METRICS, RAW):
        shutil.copyfile(path, out / path.name)
    (out / "data.js").write_text(
        "// Generated from the original verified CSVs by scripts/build_dashboard.py.\n"
        "window.BENCHMARK_DATA = " + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";\n",
        encoding="utf-8")
    (out / ".nojekyll").touch()
    print(f"Wrote {len(data['metrics'])} verified configurations and {len(data['raw'])} timing trials.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", nargs="?", default=ROOT / "dashboard-dist", type=Path)
    build(parser.parse_args().out)
