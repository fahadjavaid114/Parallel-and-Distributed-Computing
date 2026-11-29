# Check and submit PDC Assignment 5

| Item | Name |
|---|---|
| Public GitHub repository | `Parallel-and-Distributed-Computing` |
| Submission PDF | `PDCA5-<RollNo>.pdf` |
| Repository ZIP | `PDCA5-<RollNo>.zip` |

The commands below use roll number `23F-0683`. Run the commands from the project folder unless specified.

## 1. Open the project folder and verify Q3

In Windows PowerShell, run:

```powershell
Set-Location -LiteralPath 'C:\Users\fahad\.codex\visualizations\2026\11\29\01a228c2-f821-79e3-afb8-684e64f89e28\PDC-A5'
Get-Item requirements.txt
python -m pip install -r requirements.txt
python src/main.py
(Import-Csv results/raw_timings.csv).Count
(Import-Csv results/metrics.csv).Count
Get-ChildItem figures -Name
```

If you move the project, change the first path to the folder containing `requirements.txt`. Expect **5 successful repeat messages**, **75 raw timing rows**, **12 metrics rows**, and **5 PNG figures**.

- The raw CSV includes 15 serial baseline measurements (`p=0`) and 60 parallel measurements. Each metric uses the median of five runs.
- Check that the serial fraction is `N/A` at `p=1` and that the speedup chart shows the dashed ideal line.
- The included README analysis describes the supplied results. If you keep newly generated results, update its table, analysis, and machine specs to match.

## 2. Run and verify Q1 and Q2

**Windows option.** Install the [MS-MPI runtime and SDK](https://learn.microsoft.com/en-us/message-passing-interface/microsoft-mpi) and Visual Studio Build Tools with the **Desktop development with C++** workload. Wait for both installers to finish. Open a fresh PowerShell window, use the same `Set-Location` command, and run. The build script loads the x64 compiler environment automatically:

```powershell
powershell -ExecutionPolicy Bypass -File mpi/build-msmpi.ps1
python mpi/verify.py
```

**Ubuntu or WSL option.** Open a shell in the project folder and run:

```bash
sudo apt update
sudo apt install -y build-essential mpich libmpich-dev python3
make -C mpi
python3 mpi/verify.py
```

The checker should finish with **Verified 12 MPI case(s)**. It checks the chain result **94**, both ring versions at 4 and 6 ranks, per-rank receive buffers at 3 ranks, the sum **500000500000** for all three runs, the prime total **9592**, and the matrix-vector result **[168, 204, 240, 276, 312, 348, 384, 420]** for both runs. MPI rank output order can vary. If `mpiexec` is missing after installation, reopen your shell and verify it is on PATH.

### Capture the MPI evidence

Run `python mpi/verify.py --case CASE` for each case (use `python3` on Ubuntu). Screenshot the command and output from the real execution. Save the PNGs in `mpi_evidence/` as listed below. The checker writes a separate text log for each case.

| Section | PNG filenames |
|---|---|
| Q1A | `q1a_p4.png` |
| Q1B | `q1b_blocking_p4.png`, `q1b_nonblocking_p4.png`, `q1b_blocking_p6.png`, `q1b_nonblocking_p6.png` |
| Q1C | `q1c_p3.png` |
| Q2A | `q2a_p1.png`, `q2a_p2.png`, `q2a_p4.png` |
| Q2B | `q2b_p4.png` |
| Q2C | `q2c_p2.png`, `q2c_p4.png` |

## 3. Finish Git history and publish

1. Make **at least 10 meaningful commits across different sessions**. The local repo already has the MPI setup and Q1A commit. Suggested remaining commits cover the ring, exchange, array sum, prime counter, matrix-vector multiplication, benchmark, metrics, plots, and submission documentation. A bulk upload or commits all within one hour earn zero for commit history.
2. Run `git log --format="%h %ai %s"` to check the commit messages and times. Run `git status --short` to confirm the assignment files are committed.
3. Use the existing public GitHub repository. In PowerShell, run:

   ```powershell
   $roll = '23F-0683'
   $repo = 'https://github.com/fahadjavaid114/Parallel-and-Distributed-Computing'
   git remote set-url origin $repo
   git fetch origin
   git ls-tree -r --name-only origin/main
   ```

   If the remote contains only its initial empty README and the histories are still separate, run `git merge --allow-unrelated-histories -s ours origin/main -m "Connect GitHub repository"`. Then run `git push -u origin main` and open the GitHub page while signed out to verify public access.

## 4. Generate, check, and upload

In the same PowerShell window, run:

```powershell
python mpi/build_submission.py --repo-url $repo --roll $roll
python mpi/package_repository.py --roll $roll
```

After capturing all 12 screenshots, you can make a copy with the GitHub line blank by running `python mpi/build_submission.py --pending-repo --roll $roll`. Re-run the PDF command above after creating the public repository.

Both files appear one folder above the project. Open the PDF and check the Assignment 5 heading, public GitHub link at the top, roll number, and all 12 readable screenshots. The ZIP script checks that `.git/HEAD` is present. Check that the ZIP also contains `src/`, `mpi/`, `results/`, `figures/`, `README.md`, `requirements.txt`, and `.gitignore`.

Upload `PDCA5-<RollNo>.pdf` and `PDCA5-<RollNo>.zip` to the Assignment 5 submission. Post the same public GitHub link on Google Classroom.

