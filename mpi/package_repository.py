"""Package tracked assignment files and the repository's Git history."""
import argparse
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roll", required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.roll or any(not (char.isalnum() or char in "-_") for char in args.roll):
        parser.error("roll number must contain only letters, digits, hyphens, or underscores")
    git = ROOT / ".git"
    if not (git / "HEAD").is_file():
        parser.error("run this from a normal Git clone with a .git directory")

    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    files = [ROOT / name for name in tracked.decode("utf-8").split("\0") if name]
    files.extend(path for path in git.rglob("*") if path.is_file())
    folder = f"PDC-A5-{args.roll}"
    output = args.output or ROOT.parent / f"PDCA5-{args.roll}.zip"
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, f"{folder}/{path.relative_to(ROOT).as_posix()}")
    with ZipFile(output) as archive:
        assert f"{folder}/.git/HEAD" in archive.namelist()
    print(f"Saved {output} including .git")



if __name__ == "__main__":
    main()
