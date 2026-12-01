"""Make the README figures from saved logs.
Usage: python tools/plot_results.py
Outputs: docs/drift_10min.png, docs/tilt_error.png
"""
import csv, os
import matplotlib.pyplot as plt

DRIFT = "logs/20261126_155321_drift_10min.csv"
TILT_REF = "logs/tilt_reference_v2.csv"
GYR_LSB = 131.0
os.makedirs("docs", exist_ok=True)

# Figure 1: gyro-only angle vs filtered angle over 10 min, board still
meta = open(DRIFT.replace(".csv", "_meta.txt")).read()
bias = [float(x) for x in meta.split("gyro bias dps:")[1].split()[:3]]
t, gyro, pitch, roll = [], [[], [], []], [], []
ang = [0.0, 0.0, 0.0]
t0 = t_prev = None
with open(DRIFT) as f:
    for row in csv.DictReader(f):
        ts = int(row["t_us"])
        if t_prev is None:
            t0 = ts
        else:
            dt = ((ts - t_prev) & 0xFFFFFFFF) / 1e6
            for i, k in enumerate(("gx", "gy", "gz")):
                ang[i] += (int(row[k]) / GYR_LSB - bias[i]) * dt
        t_prev = ts
        t.append(((ts - t0) & 0xFFFFFFFF) / 60e6)
        for i in range(3):
            gyro[i].append(ang[i])
        pitch.append(int(row["pitch_cdeg"]) / 100)
        roll.append(int(row["roll_cdeg"]) / 100)
p0 = sum(pitch[:200]) / 200
r0 = sum(roll[:200]) / 200

plt.figure(figsize=(9, 4.5))
plt.plot(t, gyro[0], label="gyro only, X (roll axis)")
plt.plot(t, gyro[1], label="gyro only, Y (pitch axis)")
plt.plot(t, gyro[2], "--", label="gyro only, Z (heading, no correction)")
plt.plot(t, [p - p0 for p in pitch], lw=2, label="filtered pitch change")
plt.plot(t, [r - r0 for r in roll], lw=2, label="filtered roll change")
plt.xlabel("time [min]"); plt.ylabel("angle change [deg]")
plt.title("Board still for 10 min: gyro-only drift vs complementary filter")
plt.grid(True); plt.legend(fontsize=8); plt.tight_layout()
plt.savefig("docs/drift_10min.png", dpi=130)

# Figure 2: tilt error vs phone level (mounting offset removed)
ref = [r for r in csv.DictReader(open(TILT_REF)) if r.get("file", "").strip()]
pts = {"pitch": [], "roll": []}
for r in ref:
    axis = r["axis"].strip()
    with open(r["file"].strip()) as f:
        vals = [int(x[axis + "_cdeg"]) / 100 for x in csv.DictReader(f)]
    last = vals[-1000:]
    pts[axis].append((float(r["phone_deg"]), sum(last) / len(last)))

plt.figure(figsize=(7, 4))
for axis, mk, dx in (("pitch", "o", -0.7), ("roll", "s", 0.7)):
    v = pts[axis]
    zero = [imu for ph, imu in v if ph == 0]
    off = sum(zero) / len(zero)
    plt.scatter([ph + dx for ph, _ in v], [imu - off - ph for ph, imu in v],
                marker=mk, label=f"{axis} (offset {off:+.2f} deg removed)")
plt.axhline(0, color="gray", lw=0.8)
plt.xticks([0, 15, 30, 45])
plt.xlabel("phone level reference [deg]"); plt.ylabel("IMU error [deg]")
plt.title("Tilt error vs phone level, 3 repeats per angle")
plt.grid(True); plt.legend(); plt.tight_layout()
plt.savefig("docs/tilt_error.png", dpi=130)
print("saved docs/drift_10min.png and docs/tilt_error.png")