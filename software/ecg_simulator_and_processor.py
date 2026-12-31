"""Offline ECG demonstration. All times are seconds and amplitudes are synthetic mV."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

FS = 250
OUTPUT = Path(__file__).resolve().parents[1] / "results" / "raw_vs_filtered_ecg.png"


def simulate(seed=42, *, include_clean=False, wander=.32, hum=.11, hiss_rms=.06):
    rng = np.random.default_rng(seed)
    t = np.arange(12 * FS) / FS
    clean = np.zeros_like(t)
    beats = []
    center = 0.6
    # Offset from R, amplitude, Gaussian standard deviation for P, Q, R, S, T.
    waves = [(-.18, .13, .035), (-.042, -.16, .012), (0, 1.1, .014),
             (.044, -.26, .016), (.27, .32, .06)]
    while center < t[-1] - .4:
        beats.append(round(center * FS))
        for offset, height, width in waves:
            clean += height * np.exp(-.5 * ((t - center - offset) / width)**2)
        center += 60 / 72 + .035 * np.sin(2 * np.pi * .24 * center)

    def sine(hz):
        return np.sin(2 * np.pi * hz * t)

    highpass = signal.butter(2, 45, "highpass", fs=FS, output="sos")
    hiss = signal.sosfilt(highpass, rng.normal(size=t.size))
    raw = clean + wander * sine(.25) + hum * sine(60) + hiss_rms * hiss / hiss.std()
    record = t, raw, np.array(beats)
    return (*record, clean) if include_clean else record


def filter_sections():
    notch = signal.tf2sos(*signal.iirnotch(60, Q=30, fs=FS))
    band = signal.butter(2, [.5, 40], "bandpass", fs=FS, output="sos")
    return notch, band


def analyze(raw, *, bandpass=True, notch=True):
    """Return samples and detections even when rate estimation is unavailable."""
    sections = [s for s, enabled in zip(filter_sections(), (notch, bandpass)) if enabled]
    filtered = signal.sosfiltfilt(np.vstack(sections), raw) if sections else raw.copy()
    peaks, _ = signal.find_peaks(filtered, distance=round(.30 * FS), prominence=.55)
    return filtered, peaks


def process(raw):
    filtered, peaks = analyze(raw)
    if peaks.size < 2:
        raise ValueError("Need at least two R-peaks to estimate rate.")
    rr = np.diff(peaks) / FS
    return filtered, peaks, rr, 60 / rr.mean()


def main():
    t, raw, truth = simulate()
    filtered, peaks, rr, bpm = process(raw)
    print(f"{len(peaks)} peaks | {bpm:.2f} BPM | RR (ms):", np.rint(rr * 1000).astype(int))
    if peaks.size != truth.size or np.max(abs(peaks - truth)) > 5:
        raise RuntimeError("Synthetic check failed: expected one peak per beat within 20 ms.")
    print(f"Max timing error: {1000 * max(abs(peaks - truth)) / FS:g} ms")
    fig, axes = plt.subplots(2, 1, figsize=(12, 5.6), sharex=True, sharey=True,
                             layout="constrained")
    fig.suptitle(f"Synthetic ECG   /   250 Hz                         {bpm:.1f} BPM   ·   {len(peaks)} beats",
                 fontsize=16, weight="bold", color="#15314a")
    for ax, values, color, label in zip(axes, [raw, filtered], ["#526785", "#007c78"],
                                       ["Noisy input", "Filtered ECG"]):
        ax.plot(t, values, color=color, lw=1, label=label)
        ax.grid(alpha=.2)
        ax.set_ylabel("Amplitude (mV)")
        ax.set_xlim(0, 12)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].scatter(t[peaks], filtered[peaks], color="#dc502a", s=24, zorder=3, label="R-peaks")
    for ax in axes:
        ax.legend(loc="upper right", ncol=2, frameon=False)
        ax.set_ylim(-.9, 1.9)
    axes[1].set_xlabel("Time (s)")
    OUTPUT.parent.mkdir(exist_ok=True)
    fig.savefig(OUTPUT, dpi=160)
    plt.close(fig)
    print(OUTPUT)


if __name__ == "__main__":
    main()
