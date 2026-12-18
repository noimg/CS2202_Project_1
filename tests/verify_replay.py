"""Compare replays to recorded counts and times, allowing numeric round-off."""
import csv
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reproductions"
EXPECTED = ROOT / "experiments/validation"


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def compare(name, dst=OUT):
    actual, recorded = table(dst / name), table(EXPECTED / name)
    for i, (row, ref) in enumerate(zip(actual, recorded, strict=True), start=2):
        if row.keys() != ref.keys():
            raise ValueError(f"Header mismatch in {name}")
        for field, want in ref.items():
            got = row[field]
            if got == want:
                continue
            if not math.isclose(float(got), float(want), rel_tol=0, abs_tol=1e-8):
                raise ValueError(f"{name}:{i} {field}: {got} != {want}")
    return actual


if __name__ == "__main__":
    group = sys.argv[1]
    paired = compare(f"paired-{group}.csv")
    if paired[-1]["program"] != "mean" or len(paired) != {"training": 9, "new60": 61}[group]:
        raise ValueError("Missing paired counters")
    average = paired[-1]
    print(f"PASS {group}: LRU + LRU {average['LRU_LRU_ns']} ns, "
          f"BIP + MFU {average['BIP_MFU_ns']} ns, reduction {average['reduction_pct']}%")
    if group == "new60":
        for name in ("programs", "summary", "uncertainty", "omit", "refit", "sensitivity"):
            compare(name + ".csv", OUT / "validation")
        print("PASS all 526 program conditions, uncertainty intervals and sensitivity tables")

