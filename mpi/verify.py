"""Run each required MPI case, verify its output, and save the terminal log."""
import argparse
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = (
    ("q1a_p4", "q1a_chain", 4, ()),
    ("q1b_blocking_p4", "q1b_ring", 4, ("blocking",)),
    ("q1b_nonblocking_p4", "q1b_ring", 4, ("nonblocking",)),
    ("q1b_blocking_p6", "q1b_ring", 6, ("blocking",)),
    ("q1b_nonblocking_p6", "q1b_ring", 6, ("nonblocking",)),
    ("q1c_p3", "q1c_exchange", 3, ()),
    ("q2a_p1", "q2a_sum", 1, ()),
    ("q2a_p2", "q2a_sum", 2, ()),
    ("q2a_p4", "q2a_sum", 4, ()),
    ("q2b_p4", "q2b_primes", 4, ("2", "100000")),
    ("q2c_p2", "q2c_matvec", 2, ()),
    ("q2c_p4", "q2c_matvec", 4, ()),
)


def sieve_counts(a, b, workers):
    flags = bytearray(b"\x01") * (b + 1)
    flags[:2] = b"\x00\x00"
    for factor in range(2, int(b**0.5) + 1):
        if flags[factor]:
            start = factor * factor
            flags[start::factor] = bytes((b - start) // factor + 1)
    chunk = (b - a + 1) // workers
    return [
        sum(flags[a + rank * chunk : b + 1 if rank == workers - 1 else a + (rank + 1) * chunk])
        for rank in range(workers)
    ]


def expected_lines(program, p):
    if program == "q1a_chain":
        return [
            "Process 0: initialized 42, sent 42 to P1",
            "Process 1: received 42 from P0, sent 84 to P2",
            "Process 2: received 84 from P1, sent 94 to P3",
            "Process 3: received 94 from P2, final value 94",
        ]
    if program == "q1b_ring":
        return [
            f"Process {r}: sent {r} to P{(r + 1) % p}, received {(r - 1) % p} from P{(r - 1) % p}"
            for r in range(p)
        ]
    if program == "q1c_exchange":
        return [f"Process {r}: recv_buf = {[10 * i + r for i in range(p)]} PASS"
                for r in range(p)]
    if program == "q2a_sum":
        return [f"p={p} sum=500000500000 expected=500000500000 PASS"]
    if program == "q2b_primes":
        counts = sieve_counts(2, 100000, p)
        return [f"Process {r}: {count} primes" for r, count in enumerate(counts)] + [
            "Total primes between 2 and 100000: 9592",
            "Known total verification: PASS",
        ]
    return [
        f"p={p} y = [168, 204, 240, 276, 312, 348, 384, 420]",
        "Serial comparison: PASS",
    ]


def verify_output(program, p, output):
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if program == "q2a_sum":
        timings = [line for line in lines
                   if re.fullmatch(r"Elapsed \(seconds\): \d+\.\d+", line)]
        if len(timings) != 1:
            raise ValueError(f"Expected exactly one timing line. Got {lines}")
        lines.remove(timings[0])
    if sorted(lines) != sorted(expected_lines(program, p)):
        raise ValueError(f"Unexpected {program} output for p={p}. Got {lines}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launcher", default="mpiexec", help="MPI launcher executable")
    parser.add_argument("--mpi-arg", action="append", default=[],
                        help="extra launcher argument, e.g. --mpi-arg=--oversubscribe")
    parser.add_argument("--evidence", type=Path, default=ROOT.parent / "mpi_evidence")
    parser.add_argument("--case", choices=[case[0] for case in CASES])
    args = parser.parse_args()
    if not shutil.which(args.launcher):
        parser.error(f'MPI launcher not found: {args.launcher}. See SUBMIT.md for setup.')
    args.evidence.mkdir(parents=True, exist_ok=True)
    tested = 0
    for case, program, p, extra in CASES:
        if args.case and case != args.case:
            continue
        binary = ROOT / "bin" / (program + (".exe" if os.name == "nt" else ""))
        if not binary.is_file():
            parser.error(f'Missing {binary.name}. Build the MPI programs first.')
        command = [args.launcher, *args.mpi_arg, "-n", str(p), str(binary), *extra]
        display = subprocess.list2cmdline(command) if os.name == 'nt' else shlex.join(command)
        print(f"\n$ {display}", flush=True)
        run = subprocess.run(command, capture_output=True, text=True, timeout=45)
        print(run.stdout, end="")
        log = f"$ {display}\n{run.stdout}"
        if run.stderr:
            log += f"\n[stderr]\n{run.stderr}"
        (args.evidence / f"{case}.txt").write_text(log, encoding="utf-8")
        run.check_returncode()
        verify_output(program, p, run.stdout)
        print(f"Verified {case}", flush=True)
        tested += 1
    print(f"Verified {tested} MPI case(s).")


if __name__ == "__main__":
    main()

