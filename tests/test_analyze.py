"""Regression tests for the recording and controlled spectra with known answers."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from analyze import analyze_single_file

ROOT = Path(__file__).resolve().parents[1]


class RecordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.peaks, cls.centroid = analyze_single_file(ROOT / "spectrum.csv")

    def test_fourth_harmonic_is_stronger_than_the_fundamental(self):
        fundamental = self.peaks[0]
        strongest = max(self.peaks, key=lambda peak: peak["amp_raw"])
        self.assertEqual(fundamental["n"], 0)
        self.assertAlmostEqual(fundamental["f_hz"], 140.52, delta=0.005)
        self.assertEqual(strongest["n"], 3)
        self.assertAlmostEqual(strongest["f_hz"], 561.02, delta=0.005)
        self.assertGreater(strongest["amp_raw"], fundamental["amp_raw"])

    def test_peak_count_and_centroid(self):
        self.assertEqual(len(self.peaks), 71)
        self.assertAlmostEqual(sum(p["amp_norm"] for p in self.peaks), 1.0)
        self.assertAlmostEqual(self.centroid, 915.03, delta=0.005)

    def test_cli_finds_the_recording_from_another_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            process = subprocess.run(
                [sys.executable, str(ROOT / "analyze.py")],
                cwd=folder, capture_output=True, text=True, check=True, timeout=30,
            )
        self.assertEqual(process.stdout.splitlines(), [
            "Fundamental: 140.52 Hz",
            "Harmonic peaks including fundamental: 71",
            "Amplitude-weighted centroid: 915.03 Hz",
        ])


class SyntheticSpectrumTests(unittest.TestCase):
    def analyze(self, amplitudes, **options):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.csv"
            rows = [f"{hz},{amplitudes.get(hz, 0)}" for hz in range(1, 501)]
            path.write_text("Frequency (Hz),Amplitude\n" + "\n".join(rows) + "\n")
            return analyze_single_file(path, f0_start=100, max_freq=450, **options)

    def test_parabola_recovers_a_peak_between_bins(self):
        # Three samples of y = 4 - (x - 100.25)^2.
        peaks, _ = self.analyze({99: 2.4375, 100: 3.9375, 101: 3.4375})
        self.assertEqual(len(peaks), 1)
        self.assertAlmostEqual(peaks[0]["f_hz"], 100.25)
        self.assertAlmostEqual(peaks[0]["amp_raw"], 4.0)

    def test_missing_second_harmonic_keeps_the_third_in_place(self):
        # 170 Hz is outside the search windows and 200 Hz is at the threshold.
        peaks, centroid = self.analyze({100: 1, 170: 50, 200: 0.2, 300: 3})
        self.assertEqual([p["n"] + 1 for p in peaks], [1, 3])
        self.assertAlmostEqual(centroid, (100 + 3 * 300) / 4)

    def test_each_peak_guides_the_next_search(self):
        # The initial guess alone would put 220 Hz outside the second window.
        peaks, _ = self.analyze({110: 1, 220: 1, 330: 1})
        self.assertEqual([p["f_hz"] for p in peaks], [110, 220, 330])

    def test_no_peak_above_threshold(self):
        self.assertEqual(self.analyze({100: 0.1}), (None, None))

    def test_missing_fundamental_does_not_renumber_overtones(self):
        peaks, _ = self.analyze({200: 1})
        self.assertEqual([p["n"] + 1 for p in peaks], [2])


if __name__ == "__main__":
    unittest.main()
