# IMU Testbed: MPU-6500 attitude estimation on an ATmega2560

Bench test platform that reads an MPU-6500 IMU at **200 Hz** on an Arduino Mega 2560 (ATmega2560), estimates pitch and roll with a complementary filter, streams every sample to a Python logger, and measures the system's timing, drift and tilt accuracy.

![Setup](docs/setup.jpg)

## Results (all from logs in this repo)

| Test | Result | Source |
|---|---|---|
| Loop rate | 200.00 Hz over 10 min (119,634 samples) | `logs/20261126_155321_drift_10min.csv` |
| Timing jitter | 99th-percentile period error ≤ 4 µs (= `micros()` resolution), max 12 µs | same run |
| Dropped samples | 0 of 119,634 | same run |
| CPU budget | max 3,880 µs busy of 5,000 µs per tick | same run |
| Gyro-only drift (bias-corrected) | X 0.00°, Y −5.68°, Z +5.86° over 10 min | `tools/drift.py` |
| Filtered drift | pitch +0.016°, roll −0.071° over 10 min | `tools/drift.py` |
| Tilt error vs phone level, 0–45° | **roll 0.92° RMS** (max 1.39°), **pitch 2.86° RMS** (max 4.76°), mounting offset removed | `tools/tilt.py logs/tilt_reference_v2.csv` |

![Drift](docs/drift_10min.png)

![Tilt error](docs/tilt_error.png)

## How it works

1. **Firmware** (`firmware/m3_filter_stream`): talks to the MPU-6500 with direct register reads/writes over I2C (Arduino `Wire`, no IMU library). Every 5,000 µs it reads 14 bytes (accel, temperature, gyro), applies the accelerometer calibration, subtracts the gyro bias measured at startup, and runs a complementary filter (98% integrated gyro, 2% accelerometer tilt).
2. **Telemetry**: each sample is sent at 1,000,000 baud as one CSV line with a sequence number, `micros()` timestamp, raw axes, pitch/roll and the previous tick's busy time.
3. **Logger** (`tools/logger.py`): saves a CSV per run and reports actual rate, 99th-percentile period error, dropped samples (sequence gaps) and CPU budget use.

## Hardware and wiring

ELEGOO Mega 2560 R3, MPU-6500 breakout (board labeled "MPU-9250/6500/9255"), breadboard, jumper wires, USB to a Windows laptop.

| Sensor pin | Mega pin |
|---|---|
| VCC | 5V |
| GND | GND |
| SCL | 21 (SCL) |
| SDA | 20 (SDA) |

## Reproduce

1. Wire as above. In Arduino IDE, select **Arduino Mega or Mega 2560**, open `firmware/m3_filter_stream`, and upload.
   The accelerometer calibration constants in the sketch belong to this unit. To calibrate your own, upload `firmware/m2_raw_calib` and capture the six faces.
2. Set up Python:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Log a run (keep the board still for the first 3 s while the gyro bias is measured):
   ```
   python tools/logger.py --port COM3 --seconds 30 --label test
   ```
4. Analyze:
   ```
   python tools/plot_run.py logs/<run>.csv
   python tools/drift.py logs/<run>.csv
   python tools/tilt.py logs/tilt_reference_v2.csv
   python tools/plot_results.py
   ```

## Test methods

- **Chip ID**: I2C scan found one device at 0x68; WHO_AM_I (0x75) returned 0x70, which identifies an MPU-6500.
- **Calibration** (`m2_raw_calib`): 1,000 samples at 200 Hz on each of 6 faces. Accel offsets X +0.005 g, Y −0.001 g, Z +0.066 g. Stationary noise std 0.001–0.002 g (accel), 0.06–0.08 °/s (gyro).
- **Timing**: sequence numbers and `micros()` timestamps on every sample, checked against the 5,000 µs schedule.
- **Drift**: board still for 10 min; bias-corrected gyro integrated alone and compared with the filter output.
- **Tilt**: book tilted to 0/15/30/45° with a phone level (Measure app, 1° resolution) taped flat beside the sensor; 3 repositioned repeats per angle; mean of the last 5 s of each 12 s run. The mounting offset is measured from the three 0° runs per axis and removed.

## What broke and how I debugged it

- **Wrong part label**: the kit listed a GY-521 (MPU-6050), but WHO_AM_I read 0x70. The board carries an MPU-6500, so the register map and temperature formula were checked against that part.
- **CPU budget at 90%**: at 500,000 baud each 5 ms tick used up to 4,524 µs. Raising the serial rate to 1,000,000 baud cut it to about 3,700–3,900 µs, with 0 dropped samples over 10 minutes. Most of the remaining time is likely integer-to-text formatting (not yet verified).
- **Bad reference, not a bad sensor**: the first tilt dataset showed a sudden +11° error at 30–45°. A flat-surface check showed the hand-held phone was seated about 10° off the book. The phone was taped flat, 0° was verified before each set, and all runs were redone. The invalid set is kept in `logs/tilt_reference.csv`.
- **Mounting misalignment**: the sensor sits about 5.3° (pitch) and 0.6° (roll) off parallel to the breadboard. This was measured with 0° reference runs and removed in analysis.
- **Temperature-dependent gyro bias**: the Z bias moved from −0.79 to −0.87 °/s as the chip warmed from 28.2 to 29.5 °C, so the bias is re-measured at every startup.

## Limitations

- The reference is a phone level with 1° resolution.
- Pitch error grows with angle (about +1.2/+2.3/+4.0° at 15/30/45°) while roll does not. A coarse geometric check at ~45° could not tell whether the phone or the sensor is responsible (±5° uncertainty).
- Heading (Z) cannot be corrected: the MPU-6500 has no magnetometer.
- In several roll runs the board was disturbed during the 2 s startup bias measurement (estimated effect 0.1–0.3°).

## Repository layout

```
firmware/   m1_chip_id, m2_raw_calib, m3_filter_stream (Arduino sketches)
tools/      logger.py, plot_run.py, drift.py, tilt.py, plot_results.py
logs/       every run's CSV (+ _meta.txt), runs_summary.csv, tilt reference files
docs/       lab_log.txt, setup photo, figures
```

## Next

Automated hardware-in-the-loop test station: a servo-driven tilt fixture with a better angle reference, and pytest checks over serial.