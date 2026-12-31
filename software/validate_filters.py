"""Phase 1B: compare the finite synthetic record with the ideal filter response."""
import csv
import numpy as np
from scipy import signal
from ecg_simulator_and_processor import FS, OUTPUT, filter_sections, process, simulate
import matplotlib.pyplot as plt

OUT = OUTPUT.parent
BLUE, GREEN, RED = "#486588", "#00776d", "#bc4e26"


def spectrum(x):
    """One-sided peak amplitudes, rectangular window, even record length."""
    amplitude = np.abs(np.fft.rfft(x)) / x.size
    amplitude[1:-1 if x.size % 2 == 0 else None] *= 2
    return np.fft.rfftfreq(x.size, 1 / FS), amplitude


def snr(clean, x):
    # Remove the arbitrary DC level, retaining drift and waveform distortion.
    return 20 * np.log10(clean.std() / (x - clean).std())


def panels(title):
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), layout="constrained")
    fig.suptitle(title, color="#183652", weight="bold", fontsize=16)
    for ax in axes:
        ax.grid(alpha=.18)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlabel("Frequency (Hz)")
    return fig, axes


def response_plot():
    fig, axes = panels("Forward-backward gain   /   250 Hz sampling")
    notch, band = filter_sections()
    for ax, bounds, limits in zip(axes, [(.05, 110), (55, 65)], [(-80, 4), (-105, 4)]):
        f = np.geomspace(*bounds, 6000) if ax is axes[0] else np.linspace(*bounds, 2001)
        for sos, name, color in [(band, "Bandpass", BLUE), (notch, "Notch", RED),
                                 (np.vstack([notch, band]), "Combined", GREEN)]:
            _, h = signal.sosfreqz(sos, worN=f, fs=FS)
            ax.plot(f, 40 * np.log10(np.maximum(abs(h), 1e-12)), color=color,
                    label=name, lw=2 if name == "Combined" else 1.4,
                    ls="-" if name == "Combined" else "--")
        ax.set(xlim=bounds, ylim=limits, ylabel="Gain (dB)")
    axes[0].set_xscale("log")
    axes[0].set_xticks([.05, .1, .5, 1, 5, 10, 40, 60, 100],
                       ["0.05", "0.1", "0.5", "1", "5", "10", "40", "60", "100"])
    axes[0].legend(loc="lower left", ncol=3)
    fig.savefig(OUT / "filter_response.png", dpi=160)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    _, raw, truth, clean = simulate(include_clean=True)
    filtered, peaks, _, bpm = process(raw)
    if len(peaks) != len(truth) or max(abs(peaks - truth)) > .02 * FS:
        raise ValueError("Peak timing check failed")
    fig, (fft, psd) = panels("Synthetic ECG   /   12 seconds before and after filtering")
    rows = []
    for x, label, color in [(raw, "Input", BLUE), (filtered, "Filtered", GREEN)]:
        f, amp = spectrum(x)
        fft.semilogy(f[1:], amp[1:], color=color, lw=1, label=label)
        freq, power = signal.welch(x, fs=FS, window="hann", nperseg=1000, noverlap=500)
        psd.plot(freq, 10 * np.log10(np.maximum(power, 1e-16)), color=color, lw=1.2)
        rows.append([snr(clean, x), *(amp[np.flatnonzero(np.isclose(f, hz)).item()]
                                     for hz in (.25, 60))])
    fft.set(ylabel="FFT peak amplitude (mV)", xlim=(0, 125), ylim=(1e-7, 1))
    fft.legend(loc="upper right")
    psd.set(ylabel="Welch PSD (dB re 1 mV²/Hz)", xlim=(0, 125))
    for ax in (fft, psd):
        ax.axvline(60, color=RED, ls=":", lw=1)
    fig.savefig(OUT / "ecg_spectrum.png", dpi=160)
    plt.close(fig)
    response_plot()
    before, after = np.array(rows)
    changes = [after[0] - before[0], *20 * np.log10(before[1:] / after[1:])]
    with (OUT / "filter_metrics.csv").open("w", newline="", encoding="utf8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["metric", "input", "filtered", "improvement_dB"])
        for row in zip(["SNR_dB", "0.25_Hz_mV", "60_Hz_mV"], before, after, changes):
            writer.writerow(row)
            print(row[0], *(f"{v:.8g}" for v in row[1:]))
    print(f"{len(peaks)} peaks, {bpm:.2f} BPM")


if __name__ == "__main__":
    main()
