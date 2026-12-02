"""Fit IMU angle = gain * reference + offset for each axis of a tilt dataset.
A gain far from 1.0 means a systematic scale error (sensor or reference geometry),
not random noise; the residual is what a 2-parameter correction leaves.
Usage: python tools/fit.py logs/tilt_reference_v2.csv
"""
import csv, math, sys


def fit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    gain = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    offset = my - gain * mx
    res = [y - (gain * x + offset) for x, y in zip(xs, ys)]
    return gain, offset, math.sqrt(sum(e * e for e in res) / n), max(map(abs, res))


def main(path):
    ref = [r for r in csv.DictReader(open(path)) if r.get("file", "").strip()]
    out = {}
    for axis in ("pitch", "roll"):
        xs, ys = [], []
        for r in ref:
            if r["axis"].strip() != axis:
                continue
            with open(r["file"].strip()) as f:
                vals = [int(x[f"{axis}_cdeg"]) / 100 for x in csv.DictReader(f)][-1000:]
            xs.append(float(r["phone_deg"]))
            ys.append(sum(vals) / len(vals))
        if xs:
            out[axis] = fit(xs, ys)
            g, o, rms, mx = out[axis]
            print(f"{axis:5s}  gain {g:.3f}  offset {o:+.2f} deg  residual RMS {rms:.2f} deg  max {mx:.2f} deg  (n={len(xs)})")
    return out


if __name__ == "__main__":
    main(sys.argv[1])
