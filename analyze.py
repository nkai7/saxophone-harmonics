"""Estimate harmonic peaks in a measured saxophone spectrum."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

WINDOW_HZ = 15
MAX_HARMONICS = 126


def _load_spectrum(path):
    """Read the frequency and amplitude columns from a spectrum export."""
    data = pd.read_csv(
        path, sep=None, engine="python", encoding="cp1252", encoding_errors="replace"
    )
    columns = []
    for label in ("Frequency", "Amplitude"):
        name = next((col for col in data.columns if label in col), None)
        if name is None:
            raise ValueError(f"Missing {label} column")
        columns.append(pd.to_numeric(data[name], errors="coerce").to_numpy())

    freqs, amps = columns
    valid = np.isfinite(freqs) & np.isfinite(amps)
    return freqs[valid], amps[valid]


def _refine_peak(freqs, amps, index):
    """Estimate the vertex of a parabola through three equally spaced bins."""
    if index == 0 or index == len(amps) - 1:
        return freqs[index], amps[index]

    left, center, right = amps[index - 1 : index + 2]
    curvature = left - 2 * center + right
    if curvature == 0:
        return freqs[index], center

    offset = 0.5 * (left - right) / curvature
    spacing = freqs[index] - freqs[index - 1]
    frequency = freqs[index] + offset * spacing
    amplitude = center - 0.25 * (left - right) * offset
    return frequency, amplitude


def analyze_single_file(file_path, f0_start=140.62, max_freq=14000, min_amplitude=0.2):
    """Return peaks and their amplitude-weighted centroid, or (None, None).

    The input must be an evenly spaced spectrum in ascending frequency order.
    Each peak stores its zero-based index n, so harmonic number = n + 1.
    """
    try:
        freqs, amps = _load_spectrum(file_path)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        print(f"Cannot read spectrum {file_path}: {error}", file=sys.stderr)
        return None, None

    peaks = []
    estimate = f0_start
    fundamental = None

    for order in range(1, MAX_HARMONICS + 1):
        target = estimate * order
        if target > max_freq:
            break

        window = np.flatnonzero((freqs >= target - WINDOW_HZ) & (freqs <= target + WINDOW_HZ))
        if not len(window):
            continue
        index = window[np.argmax(amps[window])]
        if amps[index] <= min_amplitude:
            continue

        frequency, amplitude = _refine_peak(freqs, amps, index)
        if order == 1:
            fundamental = frequency

        peaks.append({
            "n": order - 1,
            "amp_raw": amplitude,
            "f_hz": frequency,
            "inharm_hz": frequency - fundamental * order if fundamental else 0,
        })
        # Adapt the next search while keeping the first peak as the reference.
        estimate = frequency / order

    total = sum(peak["amp_raw"] for peak in peaks)
    if total <= 0:
        return None, None

    centroid = 0.0
    for peak in peaks:
        peak["amp_norm"] = peak["amp_raw"] / total
        centroid += peak["f_hz"] * peak["amp_norm"]
    return peaks, centroid


if __name__ == "__main__":
    spectrum = Path(__file__).with_name("spectrum.csv")
    peaks, centroid = analyze_single_file(spectrum)
    if not peaks or peaks[0]["n"] != 0:
        raise SystemExit("No fundamental detected.")
    print(f"Fundamental: {peaks[0]['f_hz']:.2f} Hz")
    print(f"Harmonic peaks including fundamental: {len(peaks)}")
    print(f"Amplitude-weighted centroid: {centroid:.2f} Hz")
