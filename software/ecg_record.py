import numpy as np
import pandas as pd

from ecg_simulator_and_processor import FS, analyze


def build_record(t, raw, bandpass, reject_hum):
    output, peaks = analyze(raw, bandpass=bandpass, notch=reject_hum)
    frame = pd.DataFrame({"time_s": t, "input_mV": raw, "output_mV": output,
                          "r_peak": False, "rr_ms": np.nan})
    frame.loc[peaks, "r_peak"] = True
    frame.loc[peaks[1:], "rr_ms"] = np.diff(peaks) * 1000 / FS
    return frame, peaks
