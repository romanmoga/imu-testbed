"""Tilt accuracy vs phone level (raw and mounting-offset-corrected).
Usage: python tools/tilt.py logs/tilt_reference_v2.csv
"""
import csv, math, sys

def rms(e):
    return math.sqrt(sum(x * x for x in e) / len(e))

ref = [r for r in csv.DictReader(open(sys.argv[1])) if r.get("file", "").strip()]
data = {"pitch": [], "roll": []}
for r in ref:
    axis = r["axis"].strip()
    col = "pitch_cdeg" if axis == "pitch" else "roll_cdeg"
    with open(r["file"].strip()) as f:
        vals = [int(x[col]) / 100 for x in csv.DictReader(f)]
    last = vals[-1000:]                      # last 5 s at 200 Hz
    data[axis].append((float(r["phone_deg"]), sum(last) / len(last), r["file"].strip()[-28:]))

for axis, v in data.items():
    if not v:
        continue
    zero = [imu for ph, imu, _ in v if ph == 0]
    off = sum(zero) / len(zero) if zero else 0.0
    print(f"\n=== {axis.upper()} ===  mounting offset (mean of {len(zero)} zero runs): {off:+.2f} deg")
    print(f"{'run':28s} {'phone':>6s} {'imu':>7s} {'raw err':>8s} {'corr err':>9s}")
    for ph, imu, name in v:
        print(f"{name:28s} {ph:6.1f} {imu:7.2f} {imu - ph:+8.2f} {imu - off - ph:+9.2f}")
    raw = [imu - ph for ph, imu, _ in v]
    corr = [imu - off - ph for ph, imu, _ in v if ph != 0]
    print(f"RAW error, all {len(raw)} runs:        RMS {rms(raw):.2f}  max |err| {max(map(abs, raw)):.2f}")
    if corr and zero:
        print(f"CORRECTED error, {len(corr)} tilted runs: RMS {rms(corr):.2f}  max |err| {max(map(abs, corr)):.2f}")