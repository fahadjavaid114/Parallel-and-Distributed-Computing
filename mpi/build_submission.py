"""Build the submission PDF from measured results and real MPI screenshots."""
import argparse
import csv
import hashlib
from pathlib import Path
from urllib.parse import urlparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from verify import CASES, expected_lines

ROOT = Path(__file__).resolve().parents[1]


def page(title, subtitle=None):
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    fig.text(0.08, 0.93, title, fontsize=20, weight="bold", color="#17263a")
    if subtitle:
        fig.text(0.08, 0.899, subtitle, fontsize=9, color="#405a73")
    return fig


def add_page(pdf, fig, number):
    fig.text(0.92, 0.05, str(number), ha="right", fontsize=9, color="#405a73")
    pdf.savefig(fig)
    plt.close(fig)


def cover(pdf, args, missing):
    validated_url = args.repo_url or "______________________________________"
    fig = page("PDC Assignment 5", f"Repository  {validated_url}")
    if args.repo_url:
        fig.texts[-1].set_url(args.repo_url)
    fig.text(0.08, 0.86, f"Roll number  {args.roll}", fontsize=10)
    if args.draft:
        fig.text(0.08, 0.829, f"Draft | {len(missing)} MPI screenshots pending",
                 fontsize=10, color="#884b00", weight="bold")

    entries = [
        ("Q1  MPI point-to-point", "Four-rank chain, blocking and nonblocking ring, and pairwise exchange."),
        ("Q2  MPI collectives", "Timed array sum, distributed prime count, and matrix-vector multiplication."),
        ("Q3  Parallel performance", "Serial sum and Python multiprocessing with 1, 2, 4, or 8 workers."),
    ]
    for index, (heading, details) in enumerate(entries):
        y = 0.77 - index * 0.075
        fig.text(0.08, y, heading, fontsize=12, weight="bold", color="#17263a")
        fig.text(0.08, y - 0.027, details, fontsize=9)
    fig.text(0.08, 0.53, "Measured speedup and efficiency", fontsize=12,
             weight="bold", color="#17263a")
    with (ROOT / "results/metrics.csv").open(newline="", encoding="utf-8") as handle:
        rows = [
            [f"{int(r['n']):,}", r["p"], f"{float(r['serial_time_sec']):.4f}",
             f"{float(r['parallel_time_sec']):.4f}", f"{float(r['speedup']):.3f}",
             f"{float(r['efficiency']):.3f}"] for r in csv.DictReader(handle)
        ]
    ax = fig.add_axes((0.08, 0.135, 0.84, 0.37))
    ax.axis("off")
    table = ax.table(cellText=rows, colLabels=["n", "p", "Serial (s)", "Parallel (s)",
                                              "Speedup", "Efficiency"],
                     cellLoc="center", bbox=(0, 0, 1, 1))
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    for (row, _), cell in table.get_celld().items():
        cell.set_edgecolor("#d9e2ec")
        cell.set_facecolor("#e5eef8" if row == 0 else "#f5f8fb" if row % 2 == 0 else "white")
        if row == 0:
            cell.set_text_props(weight="bold")
    fig.text(0.08, 0.095, "Each time is the median of five runs. Full metrics are in the repository.",
             fontsize=8, color="#405a73")
    add_page(pdf, fig, 1)


def dashboard(pdf):
    fig = page("Performance dashboard", "Q3  |  Sum of the integers from 1 through n")
    ax = fig.add_axes((0.06, 0.27, 0.88, 0.55))
    ax.imshow(plt.imread(ROOT / "figures/dashboard.png"))
    ax.axis("off")
    fig.text(0.08, 0.23, "Five timed runs per worker count and input size.", fontsize=9)
    fig.text(0.08, 0.204, "Parallel timings include dispatch, computation, and result aggregation.",
             fontsize=9)
    add_page(pdf, fig, 2)


def evidence_pages(pdf, directory, missing):
    for offset in range(0, len(CASES), 3):
        subtitle = ("Q1 and Q2  |  Expected results shown where screenshots are missing"
                    if missing else "Q1 and Q2  |  Captured terminal output")
        fig = page("MPI execution evidence", subtitle)
        for slot, (case, program, workers, extra) in enumerate(CASES[offset:offset + 3]):
            top = 0.86 - 0.25 * slot
            label = f"{program}  |  p = {workers}" + (f"  |  {' '.join(extra)}" if extra else "")
            fig.text(0.08, top, label, fontsize=11, weight="bold", color="#17263a")
            ax = fig.add_axes((0.08, top - 0.218, 0.84, 0.195))
            ax.axis("off")
            screenshot = directory / f"{case}.png"
            if screenshot.is_file():
                capture = plt.imread(screenshot)
                # The first submitted capture shows three cases. Display the
                # relevant lines in each slot and keep the source PNG intact.
                shared_rows = {"q1a_p4": (438, 706), "q2c_p2": (141, 278),
                               "q2c_p4": (281, 402)}
                if case in shared_rows and hashlib.sha256(screenshot.read_bytes()).hexdigest() == (
                    "7b89f63132e0605d9bc3be8ebd95bf009a432d4daa71a709b1e20ba1f0eba291"
                ):
                    first, last = shared_rows[case]
                    capture = capture[first:last]
                ax.imshow(capture)
                ax.set_anchor("W")
            else:
                ax.text(0, 0.9, f"Expected output  |  Screenshot pending: {case}.png",
                        fontsize=9, color="#884b00", transform=ax.transAxes)
                lines = expected_lines(program, workers)
                if program == "q2a_sum":
                    lines.append("Elapsed (seconds): varies by run")
                ax.text(0, 0.73, "\n".join(lines), fontsize=8.5, va="top",
                        family="monospace", color="#17263a", transform=ax.transAxes)
        add_page(pdf, fig, 3 + offset // 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    repo = parser.add_mutually_exclusive_group()
    repo.add_argument("--repo-url")
    repo.add_argument("--pending-repo", action="store_true",
                      help="leave the repository link blank when screenshots are complete")
    parser.add_argument("--roll", default="unconfirmed")
    parser.add_argument("--evidence", type=Path, default=ROOT / "mpi_evidence")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    missing = [f"{case[0]}.png" for case in CASES
               if not (args.evidence / f"{case[0]}.png").is_file()]
    if not args.draft:
        if not args.roll or args.roll == "unconfirmed":
            parser.error("supply --roll")
        if not args.repo_url and not args.pending_repo:
            parser.error("supply --repo-url or --pending-repo")
        if missing:
            parser.error("missing MPI screenshots: " + ", ".join(missing))
    if args.repo_url:
        url = urlparse(args.repo_url)
        path = url.path.strip("/").split("/")
        if (url.scheme != "https" or url.netloc != "github.com"
                or len(path) != 2 or not all(path) or url.query or url.fragment):
            parser.error("supply a GitHub repository URL in the form https://github.com/OWNER/REPO")

    if args.output is None:
        filename = "PDC-A5-submission-draft.pdf" if args.draft else f"PDCA5-{args.roll}.pdf"
        args.output = ROOT.parent / filename
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(args.output, metadata={"Title": "PDC Assignment 5"}) as pdf:
        cover(pdf, args, missing)
        dashboard(pdf)
        evidence_pages(pdf, args.evidence, missing)
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()

