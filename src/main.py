"""Run and verify the serial and multiprocessing sum benchmark."""
import argparse
import csv
import multiprocessing as mp
from contextlib import ExitStack
import random
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
SIZES = (10**6, 10**7, 10**8)
WORKERS = (1, 2, 4, 8)
REPEATS = 5
WORKLOAD = "sum"


def chunk_bounds(n, workers):
    """Split 1 through n into balanced half-open ranges."""
    size, extra = divmod(n, workers)
    return [
        (1 + rank * size + min(rank, extra),
         1 + (rank + 1) * size + min(rank + 1, extra))
        for rank in range(workers)
    ]


def sum_chunk(start, stop):
    return sum(range(start, stop))


def measure(operation, n):
    started = perf_counter()
    total = operation()
    elapsed = perf_counter() - started
    expected = n * (n + 1) // 2
    if total != expected:
        raise RuntimeError(f"n={n}: expected {expected}, got {total}")
    return elapsed


def benchmark():
    rows = []
    context = mp.get_context("spawn")
    rng = random.Random(42)
    with ExitStack() as stack:
        pools = {
            workers: stack.enter_context(context.Pool(workers))
            for workers in WORKERS
        }
        for workers, pool in pools.items():
            pool.starmap(sum_chunk, chunk_bounds(1_000_000, workers), chunksize=1)
        sum_chunk(1, 1_000_001)

        for run in range(1, REPEATS + 1):
            cases = [(n, workers) for n in SIZES for workers in (0, *WORKERS)]
            rng.shuffle(cases)
            for n, workers in cases:
                if workers == 0:
                    elapsed = measure(lambda: sum_chunk(1, n + 1), n)
                else:
                    chunks = chunk_bounds(n, workers)
                    elapsed = measure(
                        lambda: sum(pools[workers].starmap(sum_chunk, chunks, chunksize=1)), n
                    )
                rows.append((WORKLOAD, n, workers, run, elapsed))
            print(f"Verified all {len(cases)} configurations for repeat {run}/{REPEATS}",
                  flush=True)
    return sorted(rows)


def main():
    import metrics
    import plot

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT,
                        help="parent directory for results/ and figures/")
    args = parser.parse_args()
    results = args.output_dir / "results"
    results.mkdir(parents=True, exist_ok=True)
    raw = results / "raw_timings.csv"
    rows = benchmark()
    with raw.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(("workload", "n", "p", "run", "time_sec"))
        writer.writerows(rows)
    output = results / "metrics.csv"
    metrics.generate(raw, output)
    plot.generate(output, args.output_dir / "figures")


if __name__ == "__main__":
    mp.freeze_support()
    main()

