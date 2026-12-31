# Digital ECG Acquisition and Processing System

Experimental ECG acquisition, digital filtering, R-peak detection, and custom enclosure design (Arduino + Python + KiCad + FreeCAD).

**Educational experiment only. This is not a clinical medical device.** Do not use it for diagnosis or monitoring. Phase 1 uses only synthetic data. Keep future USB-connected bench tests off-body with a suitable ECG simulator. This design has no verified patient isolation.

## Architecture

```mermaid
flowchart LR
  A[Synthetic P-QRS-T] --> B[Wander + hum + hiss]
  B --> C[60 Hz notch and 0.5–40 Hz bandpass]
  C --> D[R-peaks] --> E[RR intervals and BPM]
  B --> F[Comparison plot]
  C --> F
  D --> F
  G[Future bench simulator] -.-> H[AD8232] -.-> I[Uno A0 at 250 Hz]
  I -.-> J[Serial 115200 and scaling] -.-> C
```

Solid lines show the current offline workflow. Dashed lines show planned acquisition.

## Phase 1 · Windows PowerShell

Open the repository root. Python 3.14.10 was used for testing. If Python is missing, install [Python for Windows](https://www.python.org/downloads/windows/) first. VS Code is optional.

For a fresh checkout only, run these once.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r software/requirements.txt
```

Verify and run from the root. No activation or hardware is required.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import numpy, scipy, matplotlib; print(numpy.__version__, scipy.__version__, matplotlib.__version__)"
.\.venv\Scripts\python.exe software/ecg_simulator_and_processor.py
Invoke-Item results/raw_vs_filtered_ecg.png
```

In VS Code use **Python → Select Interpreter** from the command palette and select the repository's .venv. NumPy generates samples, SciPy filters and detects peaks, and Matplotlib writes the PNG.

![Synthetic input and filtered ECG with R-peaks](results/raw_vs_filtered_ecg.png)

The 12-second example uses Gaussian P, Q, R, S and T waves with mildly varying beat spacing around 72 BPM. Noise includes 0.25 Hz drift, 60 Hz interference and high-pass filtered random noise above roughly 45 Hz. Seed 42 gives 14 peaks, 13 RR intervals (796–864 ms), 71.77 BPM and a maximum timing error of 4 ms. The script checks equal beat counts and ordered times within 20 ms of the generated centers. Seeds 0–99 also passed with a worst error of 4 ms. Only the noise changes across seeds. This does not validate performance on real ECGs, inverted leads or motion artifacts.

## Phase 1B · Filter validation

Run from the repository root with the existing Phase 1 environment.

```powershell
.\.venv\Scripts\python.exe software/validate_filters.py
```

The script regenerates both figures and [full-precision measurements](results/filter_metrics.csv). The default 12-second record uses seed 42.

| Metric | Input | Filtered | Improvement | Range across seeds 0–99 |
| --- | ---: | ---: | ---: | ---: |
| Reference SNR | −1.86 dB | 13.60 dB | 15.46 dB | 13.22–21.01 dB |
| 0.25 Hz peak amplitude | 0.31717 mV | 0.02542 mV | 21.92 dB | 20.66–24.27 dB |
| 60 Hz peak amplitude | 0.11024 mV | 0.000171 mV | 56.18 dB | 54.95–60.75 dB |

SNR uses 20 log10 of the clean ECG standard deviation divided by the standard deviation of the error relative to that same clean ECG. This ignores DC offset and counts filter distortion as error. The range shows the minimum and maximum improvement when varying only the random hiss. All 100 runs retained the expected 14 beats within 20 ms. The command above reproduces the default run only.

![FFT amplitude and Welch power density](results/ecg_spectrum.png)

The full-record FFT has 1/12 Hz bin spacing. Both interference frequencies fall on exact bins. Attenuation uses 20 log10 of input amplitude divided by output amplitude at each bin. These bins also contain ECG and noise contributions. The lower plot uses Welch averaging with 4-second Hann windows and 50% overlap. The red guide marks mains interference.

![Combined filter response and close-up of the notch](results/filter_response.png)

The theoretical gain uses the squared magnitude of the single-pass response because filtering runs in both directions. The nominal band edges are therefore about −6 dB. The ideal notch has zero gain at 60 Hz, while the finite record retains a small residual from effects such as edge transients. The measured attenuation describes the entire cascade.

## Phase 1C · Interactive ECG lab

Install the dashboard dependencies only when starting Phase 1C. Run from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pip install -r software/requirements-dashboard.txt
.\.venv\Scripts\python.exe -m streamlit run software/dashboard.py --server.address 127.0.0.1
```

Open the local URL printed in the terminal. Stop with Ctrl+C. To run the dashboard test, use `.\.venv\Scripts\python.exe software/test_dashboard.py`.

The moving window replays six seconds at a time from a preprocessed 12-second simulation. Disable replay for the entire trace. BPM, mean RR and 60 Hz amplitude summarize all 3,000 samples. Download CSV includes time in seconds, input and output in mV, peak flags and RR in milliseconds on each peak after the first.

**Try a controlled comparison.** Keep the bandpass enabled. Turn off the notch and click **Apply settings**. Record the 60 Hz amplitude, then restore the notch and compare. The random seed stays fixed. A timing warning means detected beats differ from the known simulation by count or by more than 20 ms.

## Phase 2A · Test the acquisition software without hardware

Run these in PowerShell using the existing Phase 1 environment. Choose a new CSV name for every run. The captures folder is excluded from Git.

```powershell
.\.venv\Scripts\python.exe software/test_capture.py
.\.venv\Scripts\python.exe software/capture_ecg.py --demo --output captures/demo.csv
```

The demo converts the synthetic trace to 10-bit counts using an illustrative offset of 512 and 200 counts per synthetic mV. It feeds ASCII lines into the same parser used for the Uno. It runs without serial timing and does not establish a physical voltage calibration. The parser rejects invalid lines and stops on timeout before writing a CSV.

### Phase 2B · Only after the bench setup is ready

Follow the Arduino and pyserial setup in the roadmap first. Close Serial Monitor, confirm the port and replace COM4 below with the actual port. Use only an off-body bench signal source.

```powershell
.\.venv\Scripts\python.exe software/capture_ecg.py --port COM4 --output captures/bench01.csv
```

The script waits for reset, synchronizes at a newline and collects 3,000 samples at 115200 baud. CSV time is sample index divided by 250. Host throughput is an approximate check. The count-only sketch cannot reveal individual missing samples or measure sample jitter. Verify timing separately before interpreting recorded intervals.

## Engineering choices

- **250 Hz** gives 4 ms per sample and a 125 Hz Nyquist limit. Both the desired band and 60 Hz hum are represented. Before hardware capture, verify analog anti-alias filtering because digital filters cannot undo aliasing.
- **0.5–40 Hz Butterworth bandpass** reduces slow drift and high-frequency noise while retaining prominent QRS peaks for timing. These are single-pass design edges. Forward-backward filtering squares the magnitude response, cancels phase delay and requires future samples. It can distort waveform morphology and introduce edge artifacts. Live processing will need a causal filter and delay checks.
- **60 Hz notch** targets local mains hum left by the gradual bandpass roll-off. Q = 30 gives a single-pass bandwidth of about 2 Hz. See [SciPy iirnotch](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.iirnotch.html).
- **Peak selection** uses [prominence](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.find_peaks.html) of at least 0.55 synthetic mV to reject smaller waves and 75 samples (300 ms) separation to reduce double counts. That limits detection to about 200 BPM. Recalibrate after converting ADC counts into meaningful units. RR is the difference between successive peak indices divided by 250. Rate equals 60 divided by mean RR in seconds.

## Roadmap and installation triggers

- [x] Phase 1 — Simulate, filter, detect, plot and compare against known beat times. Only the three Python packages above are needed.
- [x] Phase 1B — Measure SNR and interference attenuation, inspect spectra and characterize the offline filter response.
- [x] Phase 1C — Replay simulated ECG, adjust noise and filters, inspect metrics and export CSV.
- [x] Phase 2A — Test capture parsing and CSV export with simulated Uno data.
- [ ] Phase 2B — When the replacement AD8232 arrives, install [Arduino IDE](https://www.arduino.cc/en/software/) and the board package for the exact Uno revision. Open firmware/ad8232_reader.ino and accept the IDE prompt to create a matching sketch folder in a working copy. Verify and upload. Check one ADC count per line at 115200 baud and measure the actual sample rate. Close Serial Monitor before Python opens the port. Only then install pyserial with `.\.venv\Scripts\python.exe -m pip install pyserial` and verify with `.\.venv\Scripts\python.exe -m serial.tools.list_ports`. Test the capture script, check for dropped samples and compare bench results.
- [ ] Phase 3 — Once bench wiring is verified, install [KiCad](https://www.kicad.org/download/) for schematic capture, electrical checks, PCB layout, design rules and STEP export. Save design files in hardware/.
- [ ] Phase 4 — Once board dimensions and connectors are fixed, install [FreeCAD](https://www.freecad.org/downloads.php) for a parametric printable enclosure around the STEP model. Save source and print files in cad/. SolidWorks Student can substitute if available. Use TMU AutoCAD only if a separate 2D drawing is needed.
- [ ] Phase 5 — Document repeatability, timing, limitations and assembly. Use TMU MATLAB only if an independent DSP comparison is planned.

## Future figures

| Figure | Planned file |
| --- | --- |
| Bench capture and noise spectrum | results/bench_ecg.png |
| PCB render | results/pcb.png |
| Enclosure and connector clearances | results/enclosure.png |
