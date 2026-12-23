"""Recover immutable traces from Git-friendly XZ files. Verify bytes before use."""
import argparse
import csv
import hashlib
import lzma
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STAGES = {"training": "traces", "V2": "classic-v2/traces", "V7": "classic-v7/traces"}


def matches(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == expected


def recover(row):
    subdir = ROOT / "reproductions" / STAGES[row["stage"]]
    program = row["program"]
    if not program or Path(program).name != program:
        raise ValueError("Invalid program name")
    path = subdir / (program + ".trace")
    if path.relative_to(ROOT).as_posix() != row["path"]:
        raise ValueError(f"Manifest path mismatch for {program}")
    size = int(row["bytes"])
    expected = row["sha256"]
    if path.exists():
        if path.stat().st_size == size and matches(path, expected):
            return
        raise ValueError(f"Unexpected existing file {path}. Move it aside before retrying.")
    subdir.mkdir(parents=True, exist_ok=True)
    packed = ROOT / 'tests/data' / STAGES[row['stage']] / (program + '.trace.xz')
    with tempfile.NamedTemporaryFile(dir=subdir, prefix=".unpack-", delete=False) as out:
        temp = Path(out.name)
        try:
            with lzma.open(packed) as source:
                for chunk in iter(lambda: source.read(1024 * 1024), b""):
                    if out.tell() + len(chunk) > size:
                        raise ValueError(f"Oversized data in {packed.name}")
                    out.write(chunk)
            out.close()
            if temp.stat().st_size != size or not matches(temp, expected):
                raise ValueError(f"SHA-256 mismatch for {program}")
            os.replace(temp, path)
        finally:
            out.close()
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended", action="store_true", help="include both new scales")
    args = parser.parse_args()
    stages = set(STAGES) if args.extended else {"training"}
    with (ROOT / "tests/data/traces.csv").open(encoding="utf-8-sig") as handle:
        rows = [row for row in csv.DictReader(handle) if row["stage"] in stages]
    expected = 68 if args.extended else 8
    if len(rows) != expected or len({row["path"] for row in rows}) != expected:
        raise ValueError("Trace list is incomplete or contains duplicates")
    for row in rows:
        recover(row)
    print(f"PASS {len(rows)} input traces verified with SHA-256")


if __name__ == "__main__":
    main()

