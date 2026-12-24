# Parallel Performance Analyzer

**Live demo:** [https://fahadjavaid114.github.io/Parallel-and-Distributed-Computing/](https://fahadjavaid114.github.io/Parallel-and-Distributed-Computing/)

Benchmark serial and parallel workloads and see how execution time, speedup, efficiency, and overhead change with input size and worker count. This implementation uses **Option 1 — sum of n numbers** and computes the sum of the integers from 1 through n. The C programs under `mpi/` demonstrate point-to-point communication and MPI collectives.

## Interactive historical-results dashboard

The standalone browser explorer visualizes the original `results/metrics.csv` and
`results/raw_timings.csv`: 3 input sizes, 4 worker counts and 75 recorded timings.
Select a configuration, compare charts and inspect all five trials. The dashboard
does **not** run a live benchmark or measure the visitor's hardware. It does not
claim MPI measurements; the original C/MPI programs remain intact.

Generate a dependency-free static site and serve it locally:

```bash
python scripts/build_dashboard.py
python -m http.server --directory dashboard-dist 8877
```

Open http://localhost:8877. The build cross-checks the stored metrics against
medians and calculations from the original `src/metrics.py` before packaging
a byte-identical copy of each original CSV. GitHub Pages can serve the static
output from the `gh-pages` branch; the original Python and MPI source stays on
`main`.

## Local run setup

Clone the repository (or download its ZIP and open the extracted folder):

```sh
git clone https://github.com/fahadjavaid114/Parallel-and-Distributed-Computing.git
cd Parallel-and-Distributed-Computing
```

```bash
python -m pip install -r requirements.txt
python src/main.py
```

Python's built-in `sum(range(...))` provides the serial and worker kernels. The arithmetic formula verifies each result after timing. Each of the five repeat rounds runs the three input sizes with the serial implementation and with 1, 2, 4, and 8 worker processes in a seeded shuffled order. The benchmark warms the pools and excludes startup and shutdown. The measured parallel section includes dispatch, computation, and result collection. Only the pool under measurement receives work.

The raw CSV includes individual measurements and uses `p=0` for the independently timed serial baseline. The metrics CSV uses median times and reports `N/A` for the undefined Amdahl estimate at `p=1`. See [Check and submit](SUBMIT.md) for the MPI build and verification commands.

## Benchmark machine

- Intel Core i7-10610U at 1.80 GHz, 4 physical cores and 8 logical processors
- 16 GB RAM
- Windows 11, build 26300, with Python 3.13 and Matplotlib 3.10.6

## Results

| n | p | TS (s) | TP (s) | Speedup | Efficiency | Cost (worker-s) | Overhead (worker-s) | Serial f |
|--:|--:|-------:|-------:|--------:|-----------:|----------------:|--------------------:|---------:|
| 1,000,000 | 1 | 0.024279 | 0.023605 | 1.0286 | 1.0286 | 0.023605 | -0.000674 | N/A |
| 1,000,000 | 2 | 0.024279 | 0.014247 | 1.7042 | 0.8521 | 0.028494 | 0.004215 | 0.1736 |
| 1,000,000 | 4 | 0.024279 | 0.009914 | 2.4489 | 0.6122 | 0.039657 | 0.015378 | 0.2111 |
| 1,000,000 | 8 | 0.024279 | 0.006285 | 3.8627 | 0.4828 | 0.050283 | 0.026004 | 0.1530 |
| 10,000,000 | 1 | 0.221660 | 0.221165 | 1.0022 | 1.0022 | 0.221165 | -0.000494 | N/A |
| 10,000,000 | 2 | 0.221660 | 0.118196 | 1.8754 | 0.9377 | 0.236391 | 0.014732 | 0.0665 |
| 10,000,000 | 4 | 0.221660 | 0.083171 | 2.6651 | 0.6663 | 0.332685 | 0.111025 | 0.1670 |
| 10,000,000 | 8 | 0.221660 | 0.059133 | 3.7485 | 0.4686 | 0.473065 | 0.251405 | 0.1620 |
| 100,000,000 | 1 | 2.205564 | 2.218930 | 0.9940 | 0.9940 | 2.218930 | 0.013366 | N/A |
| 100,000,000 | 2 | 2.205564 | 1.050469 | 2.0996 | 1.0498 | 2.100938 | -0.104627 | -0.0474 |
| 100,000,000 | 4 | 2.205564 | 0.690617 | 3.1936 | 0.7984 | 2.762470 | 0.556905 | 0.0842 |
| 100,000,000 | 8 | 2.205564 | 0.594637 | 3.7091 | 0.4636 | 4.757099 | 2.551535 | 0.1653 |

## Analysis

For the largest input, eight workers gave the lowest median execution time. The time fell from 2.206 seconds in the serial baseline to 0.595 seconds, a speedup of 3.71 and an efficiency of 0.464. Four workers completed the same workload in 0.691 seconds, yielding a speedup of 3.19 and an efficiency of 0.798. Moving from four to eight workers saved about 0.096 seconds of elapsed time, while total cost increased from 2.76 to 4.76 worker-seconds. This strong-scaling comparison holds the workload fixed and shows why the best worker count depends on whether the goal is shorter elapsed time or lower aggregate worker time.

Each task receives two integer bounds and sums a contiguous range. The ranges differ by at most one integer, so the work is balanced by construction. Each timing includes delivering work to the pool, scheduling the processes, waiting for their subtotals, and combining the results in the parent process. The pool was created before the timed trials, so starting workers and shutting them down are outside the measured interval. The host has four physical cores and eight logical processors. The eight-worker configuration can therefore share execution resources on the same cores. The benchmark did not measure the effects of scheduling, CPU frequency, and shared hardware resources separately.

The speedup curve falls below the ideal linear line at higher worker counts. At eight workers the speedup is between 3.71 and 3.86 across all three sizes, and none of the tested sizes reaches the 0.60 efficiency target. Four workers meet that target at the smallest tested size and at both larger sizes. For the largest input, the Amdahl estimate is about 0.084 at four workers and 0.165 at eight. The estimates reflect the serial work and the overhead for each configuration. At two workers, the observed speedup of 2.10 gives a small negative fitted fraction and negative calculated overhead. Timing variability and differences in execution conditions can produce this result, so the fitted fraction is best read alongside the observed speedup and cost.

## Figures

![Execution time](figures/execution_time.png)
![Speedup](figures/speedup.png)
![Efficiency](figures/efficiency.png)
![Total overhead](figures/overhead.png)
![Dashboard](figures/dashboard.png)
