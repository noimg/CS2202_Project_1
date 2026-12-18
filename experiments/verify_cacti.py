"""Rebuild the nine CACTI points from a local copy of the supplied course source."""
import argparse
import csv
import hashlib
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
OUT = ROOT / "reproductions" / "cacti"
CFG_SHA256 = "e1f7663eeb41571f8687bf7f9bbff652e7929875b59e8b95246fc646e9e07818"


def load(name):
    with (EXP / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def configurations():
    for name, size in (("reference-L1", 32768), ("reference-L2", 262144)):
        yield name, size, 8, 64, 1, None, None
    for row in load("arrays.csv"):
        yield ("L" + row["level"], int(row["bytes"]), int(row["ways"]), int(row["line"]),
               int(row["banks"]), int(row["hit_fs"]) / 1e6, float(row["area_mm2"]))
    for row in load("victim.csv"):
        if int(row["lines"]):
            yield ("VC-" + row["lines"], 64 * int(row["lines"]), 0, 64, 1,
                   int(row["hit_fs"]) / 1e6, float(row["vc_mm2"]))


def config(stock, name, size, ways, block, banks):
    mode = "fast" if name == "L1" else "normal"
    fields = {
        "-size (bytes)": size,
        "-associativity": ways,
        "-block size (bytes)": block,
        "-technology (u)": "0.045",
        "-output/input bus width": 128,
        "-UCA bank count": banks,
        "-access mode (normal, sequential, fast)": f'- "{mode}"',
    }
    if name == "L1":
        fields["-design objective (weight delay, dynamic power, leakage power, cycle time, area)"] = "100:0:0:0:0"
        fields["-Optimize ED or ED^2 (ED, ED^2, NONE):"] = '"NONE"'
    for key, value in fields.items():
        stock, count = re.subn("^" + re.escape(key) + r"\s+.*$", f"{key} {value}", stock, flags=re.M)
        if count != 1:
            raise ValueError(f"Unexpected CACTI template field: {key}")
    if ways == 0:
        stock += "\n-search port 1\n"
    return stock


def check(label, actual, expected):
    if not math.isfinite(actual) or actual <= 0:
        raise ValueError(f"{label}: invalid result {actual}")
    if expected is not None and not math.isclose(actual, expected, abs_tol=1e-6, rel_tol=0):
        raise ValueError(f"{label}: measured {actual}, expected {expected}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="extracted course cacti-master directory")
    source = parser.parse_args().source.resolve()
    cfg = source / "cache.cfg"
    if hashlib.sha256(cfg.read_bytes()).hexdigest() != CFG_SHA256:
        raise ValueError("Unexpected cache.cfg. Use the unmodified course archive.")
    stock = cfg.read_text(encoding="ascii")
    OUT.mkdir(exist_ok=True, parents=True)
    if OUT.is_relative_to(source):
        raise ValueError("Choose a CACTI source directory outside the output directory")
    rows = []
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp) / "src"
        shutil.copytree(source, work, ignore=shutil.ignore_patterns(".git", "obj_*", "*.o", "cacti"))
        with (OUT / "build.log").open("w") as build:
            subprocess.run(["make", "-j4", "opt", "NTHREADS=1", "CXXFLAGS=-std=c++11 -O2 -DNTHREADS=1"],
                           cwd=work, stdout=build, stderr=subprocess.STDOUT, check=True)
        for name, size, ways, block, banks, delay, area in configurations():
            key = name + ".cfg"
            entry = config(stock, name, size, ways, block, banks)
            (OUT / key).write_text(entry, encoding="ascii")
            (work / key).write_text(entry, encoding="ascii")
            with (OUT / (name + ".log")).open("w") as log:
                subprocess.run(["./cacti", "-infile", key], cwd=work, stdout=log, stderr=subprocess.STDOUT, check=True)
            with (work / (key + ".out")).open() as f:
                row, = csv.DictReader(f, skipinitialspace=True)
            t = float(row["Access time (ns)"])
            a = float(row["Area (mm2)"])
            check(name + " ns", t, delay)
            check(name + " mm2", a, area)
            rows.append([name, size, ways, block, banks, t, a])
            print(f"{name:13} {t:.6f} ns  {a:.6f} mm2", flush=True)
    budget = sum(row[-1] for row in rows[:2])
    check("area budget", budget, 1.343251)
    with (OUT / "points.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("name bytes ways line_bytes banks delay_ns area_mm2".split())
        writer.writerows(rows)
    print(f"PASS {len(rows)} CACTI points, area budget {budget:.6f} mm2")


if __name__ == "__main__":
    main()
