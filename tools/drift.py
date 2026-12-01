"""Gyro-only drift vs filtered angle over a still run.
Usage: python tools/drift.py logs/<file>.csv
"""
import csv, sys

GYR_LSB = 131.0
fname = sys.argv[1]
meta = open(fname.replace(".csv", "_meta.txt")).read()
bias = [float(x) for x in meta.split("gyro bias dps:")[1].split()[:3]]

ang = [0.0, 0.0, 0.0]            # integrated gyro-only angle, deg
pitch, roll = [], []
t_first = t_prev = None
with open(fname) as f:
    for row in csv.DictReader(f):
        t = int(row["t_us"])
        if t_prev is None:
            t_first = t
        else:
            dt = ((t - t_prev) & 0xFFFFFFFF) / 1e6
            for i, k in enumerate(("gx", "gy", "gz")):
                ang[i] += (int(row[k]) / GYR_LSB - bias[i]) * dt
        t_prev = t
        pitch.append(int(row["pitch_cdeg"]) / 100)
        roll.append(int(row["roll_cdeg"]) / 100)

dur = ((t_prev - t_first) & 0xFFFFFFFF) / 1e6
n = 200                            # 1 s of samples at 200 Hz
dp = sum(pitch[-n:]) / n - sum(pitch[:n]) / n
dr = sum(roll[-n:]) / n - sum(roll[:n]) / n
print(f"run length            {dur / 60:.2f} min")
print(f"startup gyro bias     {bias} dps")
print(f"GYRO-ONLY drift (deg) X {ang[0]:+.2f}   Y {ang[1]:+.2f}   Z {ang[2]:+.2f}")
print(f"FILTERED change (deg) pitch {dp:+.3f}   roll {dr:+.3f}   (last 1 s minus first 1 s)")