# Saxophone harmonics

[![Python tests](https://github.com/nkai7/saxophone-harmonics/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/nkai7/saxophone-harmonics/actions/workflows/tests.yml)

**What happens if you use the tallest peak to identify a saxophone note?** In this recording, you get a pitch almost two octaves too high. The strongest peak is the fourth harmonic at **561.02 Hz**. The fundamental is **140.52 Hz**.

![The first ten harmonics of a saxophone note. The fourth peak rises well above the fundamental.](harmonics.svg)

I recorded this note for my *Jugend forscht* research project. I adapted the peak tracker from my batch analysis script so you can reproduce the result with one spectrum, a short Python program and a set of tests.

## How the tracker works

The first ten peaks in the plot are roughly 140 Hz apart. That spacing gives a clue to the pitch even when higher harmonics dominate the sound.

1. **Find the fundamental.** Start with a rough estimate of 140.62 Hz for this note. Search within 15 Hz on either side and keep the strongest bin above 0.2 amplitude units.
2. **Refine the frequency.** The measured bins are about 1.46 Hz apart. Fit a parabola through the winning bin and its two neighbors to estimate where the peak falls between bins.
3. **Follow the harmonics.** Divide each accepted frequency by its harmonic number to update the pitch estimate. Multiply that estimate by the next harmonic number. If a window has no qualifying peak, skip that harmonic and keep its place in the sequence.

For example, the fourth peak gives a pitch estimate of about 140.25 Hz. Using the unrounded estimate puts the next search at 701.27 Hz. The measured fifth peak is 701.49 Hz.

## Reproduce the result

From the project directory, using Python 3.12 or 3.14 on macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py
```

```text
Fundamental: 140.52 Hz
Harmonic peaks including fundamental: 71
Amplitude-weighted centroid: 915.03 Hz
```

The centroid is the weighted mean frequency of the 71 detected peaks. A peak with twice the amplitude gets twice the weight. The plot shows the first ten peaks for readability.

## Scope and validation

[`spectrum.csv`](spectrum.csv) contains the measured frequencies and amplitudes of a single saxophone note. [The analyzer](analyze.py) starts with this precomputed spectrum. It assumes evenly spaced bins and an approximate starting pitch. The search window, threshold and 14 kHz search limit are specific to this example. The decimal places show the fitted values. They do not establish measurement accuracy.

Run the [tests](tests/test_analyze.py) with

```sh
python -m unittest discover -s tests -v
```

The recording serves as a regression case. Synthetic spectra give known answers for peaks between bins, missing harmonics, thresholding and changes in the pitch estimate. GitHub Actions runs the same suite on Python 3.12 and 3.14.
