"""Estimate harmonic peaks in one saxophone spectrum."""
from pathlib import Path

import numpy as np
import pandas as pd


def analyze_single_file(file_path, f0_start=140.62, max_freq=14000, min_amplitude=0.2):
    try:
        # Daten laden
        df = pd.read_csv(file_path, sep=None, engine='python', encoding='cp1252', encoding_errors='replace')
        df.columns = [c.strip().replace('"', '') for c in df.columns]
        f_col = [c for c in df.columns if 'Frequency' in c][0]
        a_col = [c for c in df.columns if 'Amplitude' in c][0]

        freqs = pd.to_numeric(df[f_col], errors='coerce').values
        amps = pd.to_numeric(df[a_col], errors='coerce').values
        mask = ~np.isnan(freqs) & ~np.isnan(amps)
        freqs, amps = freqs[mask], amps[mask]

        raw_harmonics = []
        last_found_f0 = f0_start
        real_f0 = None
        n = 0
        
        while True:
            target_freq = last_found_f0 * (n + 1)
            if target_freq > max_freq: break
            
            # Suchfenster: Bei h (294Hz) ist das Fenster mit +/- 15Hz auch noch okay
            mask_win = (freqs >= target_freq - 15) & (freqs <= target_freq + 15)
            mask_win_indices = np.where(mask_win)[0]
            
            if len(mask_win_indices) > 0:
                local_idx = np.argmax(amps[mask_win])
                global_idx = mask_win_indices[local_idx]
                
                if amps[global_idx] > min_amplitude:
                    # --- PARABOLISCHE INTERPOLATION ---
                    if 0 < global_idx < len(amps) - 1:
                        alpha = amps[global_idx - 1]
                        beta = amps[global_idx]
                        gamma = amps[global_idx + 1]
                        
                        denom = alpha - 2*beta + gamma
                        if denom != 0:
                            p = 0.5 * (alpha - gamma) / denom
                            df_step = freqs[global_idx] - freqs[global_idx - 1]
                            actual_f = freqs[global_idx] + p * df_step
                            actual_a = beta - 0.25 * (alpha - gamma) * p
                        else:
                            actual_f, actual_a = freqs[global_idx], amps[global_idx]
                    else:
                        actual_f, actual_a = freqs[global_idx], amps[global_idx]

                    if n == 0:
                        real_f0 = actual_f
                    
                    delta_f = actual_f - (real_f0 * (n + 1)) if real_f0 else 0
                    
                    raw_harmonics.append({
                        'n': n,
                        'amp_raw': actual_a,
                        'f_hz': actual_f, 
                        'inharm_hz': delta_f
                    })
                    last_found_f0 = actual_f / (n + 1)
            n += 1
            if n > 125: break

        h_sum = sum(h['amp_raw'] for h in raw_harmonics)
        centroid = 0
        if h_sum > 0:
            for h in raw_harmonics:
                h['amp_norm'] = h['amp_raw'] / h_sum
                centroid += h['f_hz'] * h['amp_norm']
            return raw_harmonics, centroid
        return None, None

    except Exception as e:
        print(f"\n[!] Fehler in Datei {file_path}: {e}", flush=True)
        return None, None


if __name__ == "__main__":
    spectrum = Path(__file__).with_name("spectrum.csv")
    peaks, centroid = analyze_single_file(spectrum)
    if not peaks or peaks[0]["n"] != 0:
        raise SystemExit("No fundamental detected.")
    print(f"Fundamental: {peaks[0]['f_hz']:.2f} Hz")
    print(f"Harmonic peaks including fundamental: {len(peaks)}")
    print(f"Amplitude-weighted centroid: {centroid:.2f} Hz")
