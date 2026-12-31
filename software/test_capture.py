import csv
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from capture_ecg import demo_stream, read_counts, save_csv


class CaptureTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(read_counts(BytesIO(b"0\r\n1023\n"), 2), [0, 1023])

    def test_invalid(self):
        for line in [b"1024\n", b"-1\n", b"1.5\n", b"\n", b"xyz\n", b"512"]:
            with self.subTest(line=line), self.assertRaises(ValueError):
                read_counts(BytesIO(line), 1)

    def test_timeout(self):
        with self.assertRaises(TimeoutError):
            read_counts(BytesIO(b"12\n"), 2)

    def test_demo_csv(self):
        counts = read_counts(demo_stream(), 3000)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "demo.csv"
            save_csv(path, counts, "synthetic")
            with path.open() as file:
                rows = list(csv.DictReader(file))
            self.assertEqual([int(r["adc_count"]) for r in rows], counts)
            self.assertEqual(rows[-1]["nominal_time_s"], "11.996")
            self.assertEqual(rows[0]["source"], "synthetic")
            with self.assertRaises(FileExistsError):
                save_csv(path, counts, "uno")


if __name__ == "__main__":
    unittest.main()
