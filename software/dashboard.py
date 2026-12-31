"""Interactive replay of a synthetic record. No patient or serial input."""
import time

import numpy as np
from ecg_record import build_record
import streamlit as st

from ecg_simulator_and_processor import FS, simulate

st.set_page_config(page_title="ECG lab", layout="wide")
st.title("ECG signal lab")
st.caption("SYNTHETIC REPLAY   /   250 Hz   /   12 seconds   ·   Educational use only")

with st.sidebar:
    st.header("Signal controls")
    with st.form("controls", border=False):
        wander = st.slider("Baseline wander · mV peak", 0., .8, .32, .01)
        hum = st.slider("60 Hz hum · mV peak", 0., .4, .11, .01)
        hiss = st.slider("High-frequency noise · mV RMS", 0., .2, .06, .01)
        st.subheader("Offline filters")
        band = st.checkbox("0.5–40 Hz bandpass", True)
        notch = st.checkbox("60 Hz notch", True)
        st.form_submit_button("Apply settings", type="primary", width="stretch")
    st.caption("Keep the same underlying beats and noise seed for each comparison.")


t, raw, truth = simulate(wander=wander, hum=hum, hiss_rms=hiss)
record, peaks = build_record(t, raw, band, notch)
rr = record.rr_ms.mean()
a, b, c, d = st.columns(4)
a.metric("Estimated rate", f"{60000 / rr:.1f} BPM" if rr > 0 else "Unavailable")
b.metric("Mean RR", f"{rr:.0f} ms" if rr > 0 else "Unavailable")
c.metric("Detected peaks", f"{len(peaks)} / {len(truth)} expected")
d.metric("60 Hz amplitude", f"{2 * abs(np.mean(record.output_mV * np.exp(-2j*np.pi*60*t))):.4f} mV")
if len(peaks) != len(truth) or np.any(abs(peaks - truth) > .02 * FS):
    st.warning("Detections differ from the simulated beats. Rate and RR may be unreliable.")
st.caption("Metrics and CSV cover the full record. Orange dots mark detected peaks.")
left, right = st.columns([3, 1])
playing = left.toggle("Replay a moving 6-second window", value=True)
right.download_button("Download CSV", record.to_csv(index=False), "synthetic_ecg.csv",
                      "text/csv", on_click="ignore")
if playing:
    start_time = time.monotonic()


@st.fragment(run_every=.25 if playing else None)
def trace():
    first = int((time.monotonic() - start_time) * FS) % (6 * FS) if playing else 0
    window = record.iloc[first:first + 6 * FS] if playing else record
    layers = []
    for field, color in [("input_mV", "#8798b5"), ("output_mV", "#008478")]:
        layers.append({"mark": {"type": "line", "color": color, "strokeWidth": 1.5},
                       "encoding": {"y": {"field": field, "type": "quantitative",
                                          "title": "Amplitude (mV)"}}})
    layers.append({"transform": [{"filter": "datum.r_peak"}],
                   "mark": {"type": "circle", "color": "#f26a32", "size": 65, "opacity": 1},
                   "encoding": {"y": {"field": "output_mV", "type": "quantitative"}}})
    st.vega_lite_chart(window, {"height": 330, "layer": layers,
        "encoding": {"x": {"field": "time_s", "type": "quantitative", "title": "Time (s)",
                           "scale": {"nice": False, "zero": False}}}}, width="stretch")


trace()
st.markdown(":blue[**Input**] · :green[**Processed output**] · :orange[**Detected R-peaks**]")
st.caption("Switch replay off to inspect all 12 seconds. Filtering uses the full record, including future samples.")
