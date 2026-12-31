"""Bench acquisition for the Uno's default 10-bit ADC. No patient input."""
import argparse
import csv
from io import BytesIO
from pathlib import Path
from time import monotonic, sleep

from ecg_simulator_and_processor import FS, simulate


def demo_stream():
    """Encode the Phase 1 trace as simulated Uno serial lines, without pacing."""
    _, raw, _ = simulate()
    counts = (512 + 200 * raw).round().clip(0, 1023).astype(int)
    return BytesIO(b"".join(f"{value}\r\n".encode("ascii") for value in counts))


def read_counts(stream, total):
    counts = []
    for index in range(total):
        line = stream.readline(16)
        if not line:
            raise TimeoutError(f"Stream stopped after {index} of {total} samples")
        token = line.rstrip(b"\r\n")
        if not line.endswith(b"\n") or not token.isdigit() or int(token) > 1023:
            raise ValueError(f"Invalid ADC line at sample {index}: {line!r}")
        counts.append(int(token))
    return counts


def save_csv(path, counts, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["source", "sample", "nominal_time_s", "adc_count"])
        for i, value in enumerate(counts):
            writer.writerow([source, i, f"{i / FS:.3f}", value])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--port", help="Uno serial port, for example COM4")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output filename to preserve the previous capture.")
    total = 12 * FS
    if args.demo:
        counts = read_counts(demo_stream(), total)
    else:
        try:
            import serial
        except ImportError:
            parser.error("Install pyserial in the project environment before bench capture.")
        with serial.Serial(args.port, 115200, timeout=2) as stream:
            sleep(2)  # Allow the Uno to reset after the port opens.
            stream.reset_input_buffer()
            if not stream.readline(16).endswith(b"\n"):
                raise TimeoutError("Could not synchronize to a complete serial line")
            start = monotonic()
            counts = read_counts(stream, total)
            print(f"Host throughput: {total / (monotonic() - start):.1f} samples/s")
    save_csv(args.output, counts, "synthetic" if args.demo else "uno")
    print(f"Saved {len(counts)} samples to {args.output} (range {min(counts)}–{max(counts)})")


if __name__ == "__main__":
    main()
