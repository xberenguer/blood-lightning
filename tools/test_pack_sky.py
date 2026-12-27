"""Run from the generator root with python -B tools/test_pack_sky.py."""

from pathlib import Path
import re
import shutil
from struct import Struct
import sys
import tempfile
import unittest

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build
from tools.pack_sky import pack_sky


class SkyPackingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.src = self.work / "src"

    def test_stage_round_trip(self):
        original = build.ROOT / "src"
        source = (original / "sky.blood").read_text()
        letters = (original / "letters.blood").read_text()
        build.stage(self.work)
        self.assertEqual((original / "sky.blood").read_text(), source)
        self.assertEqual((original / "letters.blood").read_text(), letters)

        sky = (self.src / "sky.blood").read_text()
        canvas = (self.src / "letters.blood").read_text()
        tables = re.findall(r"priv const CLOUD_\w+:[^=]+= \[([^\]]+)\]", source)
        expected = [float(t) for table in tables for t in table.split(",")]
        self.assertEqual(len(expected), 1190)
        self.assertNotIn("CLOUD_", sky)
        for offset in range(0, 1190, 238):
            self.assertEqual(sky.count(f"c.levels.read_at(CELLS+{offset}+y)"), 1)
        for hook in ("Sys.alloc((CELLS+1190)*4)", "expand(c.levels)", "Sys.free(c.levels.raw())"):
            self.assertEqual(canvas.count(hook), 1)

        # Decode the emitted bytes independently, following Blood's running sums.
        fit = re.search(r"priv const FIT:\[u8;(\d+)\] = \[([0-9,]+)\]", sky)
        self.assertIsNotNone(fit)
        data = bytes(map(int, fit[2].split(",")))
        self.assertEqual(len(data), int(fit[1]))
        stream = iter(data)
        sums = [0] * 5
        f32 = Struct("<f")
        for row, sample in enumerate(expected):
            code = shift = 0
            while True:
                part = next(stream)
                code |= (part & 127) << shift
                self.assertLess(code, 1 << 31)
                if part < 128:
                    break
                shift += 7
                self.assertLessEqual(shift, 28)
            delta = (code >> 1) ^ -(code & 1)
            for i in range(5):
                sums[i] += delta
                delta = sums[i]
                self.assertTrue(-(1 << 31) <= delta < 1 << 31)
            numerator = f32.unpack(f32.pack(delta))[0]
            self.assertEqual(f32.pack(numerator / 10_000_000), f32.pack(sample), row)
        self.assertIsNone(next(stream, None))

    def test_unsafe_edits_fail_before_writing(self):
        shutil.copytree(build.ROOT / "src", self.src)
        sky = self.src / "sky.blood"
        letters = self.src / "letters.blood"
        source = sky.read_text()
        canvas = letters.read_text()
        start = source.index("= [", source.index("priv const CLOUD_PIVOT")) + 3
        end = source.index(",", start)
        for value, reason in (
            ("0.00000001", "seven decimal places"),
            ("-0.0000000", "cannot reconstruct"),
            ("1.9999999", "cannot reconstruct"),  # i32 -> f32 loses a bit
            ("215.0000000", "outside i32"),
            ("80.0000000", "overflows i32"),
            ("20.0000000", "zigzag"),
            ("0.0000000, 0.0000000", "238 samples"),
        ):
            with self.subTest(value=value):
                edited = source[:start] + value + source[end:]
                sky.write_text(edited)
                with self.assertRaisesRegex(ValueError, reason):
                    pack_sky(self.src)
                self.assertEqual(sky.read_text(), edited)
                self.assertEqual(letters.read_text(), canvas)

        sky.write_text(source)
        letters.write_text(canvas.replace("    for i in 0..3290u64 {", ""))
        with self.assertRaisesRegex(ValueError, "exactly one"):
            pack_sky(self.src)
        self.assertEqual(sky.read_text(), source)


if __name__ == "__main__":
    unittest.main()
