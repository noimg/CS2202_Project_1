"""Recheck the delivered Cache Lab counters. Run on Linux x86-64."""
import argparse
import csv
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "cachelab-handout"
sys.path.insert(0, str(ROOT / "src"))
from cache import Cache, records, simulate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--short", action="store_true", help="skip the 80 long.trace cases")
    args = parser.parse_args()
    with (ROOT / "tests/data/reference/comparison.csv").open(encoding="utf-8-sig") as f:
        archived = list(csv.DictReader(f))
    out = ROOT / "reproductions"
    out.mkdir(exist_ok=True)
    seen = set()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        ref = Path(tmp) / "csim-ref"
        shutil.copyfile(LAB / "csim-ref", ref)
        ref.chmod(0o700)
        for row in archived:
            if args.short and row["trace"] == "long.trace":
                continue
            path = LAB / "traces" / row["trace"]
            s, ways, b = (int(row[key]) for key in ("s", "E", "b"))
            answer = subprocess.check_output(
                [ref, "-s", str(s), "-E", str(ways), "-b", str(b), "-t", path],
                cwd=tmp, text=True)
            match = re.search(r"hits:(\d+) misses:(\d+) evictions:(\d+)", answer)
            with path.open(encoding="ascii") as f:
                stats = simulate(records(f), Cache(1 << s, ways, 1 << b))["l1"]
            counts = tuple(stats[key] for key in ("hits", "misses", "evictions"))
            if not match or tuple(map(int, match.groups())) != counts:
                raise ValueError((path.name, s, ways, b, counts, answer))
            if any(stats[key] != int(row[key]) for key in stats):
                raise ValueError(f"Archived counters differ for {row}")
            seen.add((path.name, s, ways, b))
    if len(seen) != (320 if args.short else 400):
        raise ValueError("Unexpected grid size")
    print(f"PASS csim-ref, Python LRU and archived counters: {len(seen)} cases")


if __name__ == "__main__":
    main()
