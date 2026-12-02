"""IMU testbed logger: saves a CSV (+ _meta.txt) and reports timing.
Usage: python tools/logger.py --seconds 30 --label tilt_check
"""
import argparse, csv, os, statistics, time
from datetime import datetime
import serial

HEADER = "seq,t_us,ax,ay,az,temp,gx,gy,gz,pitch_cdeg,roll_cdeg,prev_busy_us"
PERIOD_US = 5000


def report(rows, bad, fname, label):
    if len(rows) < 3:
        print("Too few samples.")
        return
    seqs = [r[0] for r in rows]
    ts = [r[1] for r in rows]
    dts = [(b - a) & 0xFFFFFFFF for a, b in zip(ts, ts[1:])]   # micros() wraps
    dseq = [b - a for a, b in zip(seqs, seqs[1:])]
    errs = [abs(dt - PERIOD_US * ds) for dt, ds in zip(dts, dseq)]
    p99 = statistics.quantiles(errs, n=100)[98]
    expected = seqs[-1] - seqs[0] + 1
    dropped = expected - len(rows)
    span_s = sum(dts) / 1e6
    rate = (len(rows) - 1) / span_s                 # delivered samples per second
    tick_rate = (seqs[-1] - seqs[0]) / span_s       # board ticks per second (counts dropped ones)
    busy_max = max(r[11] for r in rows[1:])
    print("\n==== RUN REPORT ====")
    print(f"file              {fname}")
    print(f"samples           {len(rows)}  over {span_s:.2f} s")
    print(f"rate              {rate:.2f} Hz  (target 200)")
    print(f"tick rate         {tick_rate:.2f} Hz  (from sequence numbers)")
    print(f"period error p99  {p99:.0f} us   max {max(errs)} us   (micros() step = 4 us)")
    print(f"dropped samples   {dropped} of {expected}")
    print(f"bad lines         {bad}")
    print(f"max busy per tick {busy_max} us of {PERIOD_US}")
    new = not os.path.exists("logs/runs_summary.csv")
    with open("logs/runs_summary.csv", "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["file", "label", "samples", "seconds", "rate_hz",
                        "p99_err_us", "max_err_us", "dropped", "bad_lines", "max_busy_us"])
        w.writerow([fname, label, len(rows), f"{span_s:.2f}", f"{rate:.2f}",
                    f"{p99:.0f}", max(errs), dropped, bad, busy_max])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port", default="COM3")
    p.add_argument("--baud", type=int, default=1000000)
    p.add_argument("--seconds", type=float, default=30)
    p.add_argument("--label", default="run")
    args = p.parse_args()

    os.makedirs("logs", exist_ok=True)
    fname = f"logs/{datetime.now():%Y%m%d_%H%M%S}_{args.label}.csv"
    ser = serial.Serial(args.port, args.baud, timeout=1)   # opening resets the Mega
    print("Board restarting. KEEP IT STILL for the gyro bias (~3 s)...")
    t0 = time.time()
    meta = []
    while True:
        line = ser.readline().decode(errors="replace").strip()
        if line.startswith("#"):
            print(line)
            meta.append(line)
        if line == HEADER:
            break
        if time.time() - t0 > 10:
            raise SystemExit("No header from board: wrong sketch, port or baud?")
    with open(fname.replace(".csv", "_meta.txt"), "w") as f:
        f.write("\n".join(meta) + "\n")

    rows, bad = [], 0
    print(f"Logging {args.seconds:.0f} s -> {fname}")
    start = last = time.time()
    with open(fname, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER.split(","))
        while time.time() - start < args.seconds:
            parts = ser.readline().decode(errors="replace").strip().split(",")
            try:
                vals = [int(x) for x in parts]
            except ValueError:
                bad += 1
                continue
            if len(vals) != 12:
                bad += 1
                continue
            w.writerow(vals)
            rows.append(vals)
            if time.time() - last > 0.5:
                last = time.time()
                print(f"pitch {vals[9] / 100:7.2f}   roll {vals[10] / 100:7.2f}   deg")
    ser.close()
    report(rows, bad, fname, args.label)


if __name__ == "__main__":
    main()