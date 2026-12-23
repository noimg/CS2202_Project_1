"""Check kernel extraction and whole-process counts on hand-computed traces."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

EXE = Path(__file__).resolve().parents[1] / "reproductions" / "trace"
SYMBOLS = "00001000 B p3_begin\n00002000 B p3_end\n"
BEGIN = " S 1000,8\n"
END = " S 2000,8\n"
EXIT = "==123== Exit code:       0\n"


@unittest.skipUnless(__name__ == "__main__" or EXE.is_file(), "build reproductions/trace first")
class TraceTests(unittest.TestCase):
    def collect(self, raw, symbols=SYMBOLS, valid=True):
        with tempfile.TemporaryDirectory(dir=EXE.parent) as tmp:
            root = Path(tmp)
            (root / "symbols.txt").write_bytes(symbols.encode("ascii"))
            (root / "lackey.raw").write_bytes(raw.encode("ascii"))
            output = root / "kernel.trace"
            result = subprocess.run([str(EXE), tmp, str(output)], capture_output=True)
            if not valid:
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(result.stdout)
                return
            self.assertEqual(result.returncode, 0, result.stderr)
            return output.read_bytes(), list(map(int, result.stdout.strip().split(b",")))

    def test_shared_last_level_and_crossing_modify(self):
        kernel = " L 0,1\n M 3f,2\n S 40,1\n"
        raw = "I 0,1\n" + BEGIN + "I 0,1\n" + kernel + END + "I 40,1\n" + EXIT
        trace, counts = self.collect(raw)
        self.assertEqual(trace, kernel.encode("ascii"))
        # I 0 supplies the first data load. M 3f touches two lines, supplies
        # the last instruction and counts as a single read, including its miss.
        self.assertEqual(counts, [3, 1, 1, 1, 3, 2, 1, 2, 2, 1, 3, 2, 2, 4])

    def test_eight_way_lru(self):
        # A 32 KiB stride selects the same set in both levels. Reusing block
        # zero in D1 protects it from the ninth fill. LL sees no such hit,
        # evicts zero instead, and serves the final request for block one.
        blocks = [*range(8), 0, 8, 0, 1]
        kernel = "".join(f" L {block * 32768:x},1\n" for block in blocks)
        _, counts = self.collect(BEGIN + kernel + END + EXIT)
        self.assertEqual(counts, [12, 0, 0, 0, 0, 0, 0, 12, 10, 9, 2, 2, 2, 11])

    def test_last_byte_and_spacing(self):
        kernel = "\t" * 320 + "L fffffffffffffffe,2\n"
        trace, counts = self.collect(BEGIN + kernel + END + EXIT.rstrip())
        self.assertEqual(trace, kernel.encode("ascii"))
        self.assertEqual(counts, [1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2, 2, 2, 3])

    def test_incomplete_and_malformed_inputs(self):
        good = " L 100,4\n"
        raw = BEGIN + good + END + EXIT
        for symbols in ("", "1000 B p3_begin\n", SYMBOLS.replace("2000", "1000")):
            with self.subTest(symbols=symbols):
                self.collect(raw, symbols, valid=False)
        for bad in (BEGIN + END + EXIT, END + raw, BEGIN + raw, BEGIN + good + EXIT,
                    BEGIN + good + END, raw.replace("       0", "       1")):
            with self.subTest(raw=bad):
                self.collect(bad, valid=False)
        for record in (" X 1,1", " L 0,0", " M ff,2147483648", " L 20 2",
                       " S ffffffffffffffff,2", " L 10000000000000000,1"):
            with self.subTest(record=record):
                self.collect(BEGIN + record + "\n" + END + EXIT, valid=False)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 tests/test_trace.py reproductions/trace")
    EXE = Path(sys.argv.pop()).resolve()
    unittest.main()
