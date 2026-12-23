"""Exercise the three replay binaries with synthetic traces, independently of saved CSVs."""
import csv
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import unittest

SEEDS = (2202, 1234567, 314159265, 424242, 987654321, 20261218)
SIZES = (0, 2, 4, 8, 16, 32)
BIN = Path("reproductions").resolve()


def examples():
    rng = Random(2202)
    return {
        "insert": [("L", b * 64, 1) for b in (0, 16, 0, 32, 48, 0, 64, 0, 48)],
        # Access different L1 blocks of the same pages to force L2 references.
        "mfu": [("L", p * 4096 + i * 64, 8)
                for i, p in enumerate((0, 16, 0, 0, 32, 16, 0))],
        "tie": [("S", p * 4096 + i * 64, 8)
                for i, p in enumerate((0, 16, 0, 16, 32, 16, 0))],
        "split": [("I", 0, 1), ("M", 63, 2), ("L", 4095, 2), ("S", 4096, 1),
                  ("M", 0, 2113), ("M", 2**64 - 65, 65)],
        "pressure": [("L", p * 4096, 1) for p in list(range(40)) * 2],
        "random": [(rng.choice("ILSM"), rng.randrange(50) * 4096 + rng.randrange(512),
                    rng.choice((1, 4, 8, 63, 127))) for _ in range(180)],
    }


def blocks(records):
    for op, address, size in records:
        if op != "I":
            for _ in range(2 if op == "M" else 1):
                yield from range(address // 64, (address + size + 63) // 64)


def first_level(trace, seed, threshold):
    # List order is low to high priority. A hit always promotes to the end.
    sets = [[] for _ in range(16)]
    state = [seed] * 16
    for b in trace:
        i = b % 16
        lines = sets[i]
        if b in lines:
            lines.remove(b)
            lines.append(b)
            yield b, False, None
            continue
        old = lines.pop(0) if len(lines) == 2 else None
        x = state[i]
        x ^= (x << 13) & 0xffffffff
        x ^= x >> 17
        x ^= (x << 5) & 0xffffffff
        state[i] = x
        lines.insert(len(lines) if x % 1024 < threshold else 0, b)
        yield b, True, old


def second_level(top, capacity=0, mfu=True):
    # The first key is the least recently used, so max() resolves ties by age.
    sets = [{} for _ in range(16)]
    victims = []
    for block, miss, old in top:
        if not miss:
            continue
        if capacity:
            swap = block in victims
            if swap:
                victims.remove(block)
            if old is not None:
                victims.append(old)
                victims = victims[-capacity:]
            if swap:
                continue
        page = block // 64
        counts = sets[page % 16]
        freq = counts.pop(page, 0)
        replaced = None
        if len(counts) == 2:
            replaced = max(counts, key=counts.get) if mfu else next(iter(counts))
            del counts[replaced]
        counts[page] = freq + 1
        yield page, freq == 0, replaced


def stats(accesses):
    shadow, seen = {}, set()
    misses = evicted = cold = capacity = conflict = 0
    for block, miss, old in accesses:
        evicted += old is not None
        if miss:
            misses += 1
            if block not in seen:
                cold += 1
            elif block not in shadow:
                capacity += 1
            else:
                conflict += 1
        seen.add(block)
        shadow.pop(block, None)
        shadow[block] = True
        if len(shadow) > 32:
            del shadow[next(iter(shadow))]
    return len(accesses), misses, evicted, cold, capacity, conflict


def count_misses(accesses):
    return sum(miss for _, miss, _ in accesses)


@unittest.skipUnless(__name__ == "__main__" or (BIN / "classic").is_file(), "build replay tools first")
class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=BIN)
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.inputs = {}
        for name, records in examples().items():
            self.inputs[name] = list(blocks(records))
            (self.path / (name + ".trace")).write_text(
                "".join(f" {op} {address:x},{size}\n" for op, address, size in records),
                encoding="ascii")
        self.files = [name + ".trace" for name in self.inputs]
        (self.path / "jobs.txt").write_text(
            "".join(f"X {name} {name}.trace\n" for name in self.inputs), encoding="ascii")

    def call(self, binary, *args, valid=True):
        result = subprocess.run([BIN / binary, *args], cwd=self.path, capture_output=True,
                                text=True, timeout=30)
        if valid:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertGreater(result.returncode, 0, (binary, args))
        return result.stdout

    def test_classification_and_swaps(self):
        rows = csv.reader(self.call("classic", *self.files).splitlines())
        self.assertEqual(",".join(next(rows)),
                         "program,seed,lines,N1,M1,evict1,cold1,capacity1,conflict1,"
                         "Nv,vc_swaps,N2,M2,evict2,cold2,capacity2,conflict2")
        for name, trace in self.inputs.items():
            for seed in SEEDS[:3]:
                top = list(first_level(trace, seed, 148))
                l1 = stats(top)
                for size in SIZES:
                    l2 = stats(list(second_level(top, size)))
                    probes = l1[1] if size else 0
                    expected = [seed, size, *l1, probes, l1[1] - l2[0], *l2]
                    self.assertEqual(next(rows), [name, *map(str, expected)])
        self.assertIsNone(next(rows, None))

    def test_parallel_checks(self):
        output = self.call("check", "jobs.txt", "1")
        self.assertEqual(output, self.call("check", "jobs.txt", "4"))
        rows = csv.reader(output.splitlines())
        self.assertEqual(",".join(next(rows)), "stage,program,threshold,seed,N1,M1,M2_MFU,M2_LRU")
        for name, trace in self.inputs.items():
            for threshold, n in ((148, 6), (0, 1), (32, 3), (128, 3), (256, 3), (1024, 1)):
                for seed in SEEDS[:n]:
                    top = list(first_level(trace, seed, threshold))
                    expected = [threshold, seed, len(trace), count_misses(top),
                                count_misses(second_level(top)),
                                count_misses(second_level(top, mfu=False))]
                    self.assertEqual(next(rows), ["X", name, *map(str, expected)])
        self.assertIsNone(next(rows, None))

    def test_amat(self):
        rows = csv.reader(self.call("compare", *self.files).splitlines())
        self.assertEqual(",".join(next(rows)),
                         "program,N1,LRU_M1,LRU_M2,BIP_MFU_M1_mean,BIP_MFU_M2_mean,"
                         "LRU_LRU_ns,BIP_MFU_ns,reduction_pct")
        base_total = design_total = 0.0
        for name, trace in self.inputs.items():
            n = len(trace)
            lru = list(first_level(trace, 0, 1024))
            m1 = count_misses(lru)
            m2 = count_misses(second_level(lru, mfu=False))
            base = 0.209934 + (0.613210 * m1 + 100 * m2) / n
            runs = [list(first_level(trace, seed, 148)) for seed in SEEDS[:3]]
            a = sum(count_misses(run) for run in runs) / 3
            b = sum(count_misses(second_level(run)) for run in runs) / 3
            design = 0.209934 + (0.613210 * a + 100 * b) / n
            row = next(rows)
            self.assertEqual(row[:4], [name, str(n), str(m1), str(m2)])
            expected = [a, b, base, design, 100 * (1 - design / base)]
            for value, ref in zip(row[4:], expected, strict=True):
                self.assertAlmostEqual(float(value), ref, delta=1e-8)
            base_total += base
            design_total += design
        row = next(rows)
        self.assertEqual(row[:6], ["mean", "", "", "", "", ""])
        expected = [base_total / len(self.files), design_total / len(self.files),
                    100 * (1 - design_total / base_total)]
        for value, ref in zip(row[6:], expected, strict=True):
            self.assertAlmostEqual(float(value), ref, delta=1e-8)
        self.assertIsNone(next(rows, None))

    def test_invalid_inputs(self):
        for record in ("I 0,1\n", "X 0,1\n", "M 0,0\n", "L ffffffffffffffff,2\n",
                       "S 0 4\n", "L 0,1\nM 10,\n"):
            (self.path / "bad.trace").write_text(record, encoding="ascii")
            self.call("classic", "bad.trace", valid=False)
        self.call("compare", "bad.trace", valid=False)
        self.call("check", "jobs.txt", "0", valid=False)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 tests/test_replays.py reproductions")
    BIN = Path(sys.argv.pop()).resolve()
    unittest.main()
