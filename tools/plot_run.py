"""Plot pitch and roll from one CSV. Usage: python tools/plot_run.py logs/<file>.csv"""
import csv, sys
import matplotlib.pyplot as plt

fname = sys.argv[1]
t, pitch, roll = [], [], []
with open(fname) as f:
    for row in csv.DictReader(f):
        t.append(int(row["t_us"]))
        pitch.append(int(row["pitch_cdeg"]) / 100)
        roll.append(int(row["roll_cdeg"]) / 100)
t = [(x - t[0]) / 1e6 for x in t]

plt.figure(figsize=(9, 4))
plt.plot(t, pitch, label="pitch")
plt.plot(t, roll, label="roll")
plt.xlabel("time [s]"); plt.ylabel("angle [deg]")
plt.title(fname); plt.grid(True); plt.legend(); plt.tight_layout()
plt.savefig(fname.replace(".csv", ".png"), dpi=120)
plt.show()