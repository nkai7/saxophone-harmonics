# Saxophone harmonics

I packaged this standalone demo for my Helmholtz AI application using work from my earlier Jugend forscht project. The question here is how to estimate the pitch of a saxophone note and the balance of its harmonics.

![Measured saxophone spectrum up to 1,500 Hz with the first ten harmonic peaks marked. The fourth peak is the strongest.](harmonics.svg)

The fundamental sets the pitch at **140.52 Hz**. The strongest peak is the fourth harmonic at **561.02 Hz**. The plot shows the first 10 of the 71 peaks detected across the full analysis range.

## What comes from the project

I adapted the analysis function (`analyze_single_file` in `analyze.py`) from my batch script. For this demo I added a command-line wrapper that loads one fixed input, checks for a fundamental and prints three results.

The input, `spectrum.csv`, is a precomputed spectrum of one low B (German notation) from my own saxophone recording. Each row gives frequency in Hz and amplitude in arbitrary units. The demo reads those values directly. It does not process raw audio or run an FFT.

## Run

From this folder, with Python installed, run the following commands. A virtual environment is optional.

```sh
python -m pip install -r requirements.txt
python analyze.py
```

Expected output with Python 3.14.6, NumPy 2.4.6 and pandas 3.0.3

```text
Fundamental: 140.52 Hz
Harmonic peaks including fundamental: 71
Amplitude-weighted centroid: 915.03 Hz
```

## How to read the results

Starting at 140.62 Hz, the function searches within 15 Hz of each predicted harmonic. It takes the strongest bin above the amplitude threshold of 0.2 and fits a parabola through that bin and its two neighbors to refine the peak. Each accepted peak updates the pitch estimate for the next search.

The first peak gives the fundamental. The centroid is the mean frequency of the detected peaks weighted by their amplitudes. It excludes other spectrum bins. The starting pitch and thresholds are specific to this recording.
