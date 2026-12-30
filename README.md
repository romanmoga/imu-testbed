# IMU Testbed: MPU-6500 attitude estimation on an ATmega2560

[![tests](https://github.com/romanmoga/imu-testbed/actions/workflows/tests.yml/badge.svg)](https://github.com/romanmoga/imu-testbed/actions/workflows/tests.yml)

A bench testbed that reads an MPU-6500 IMU at 200 Hz on an Arduino Mega 2560 (ATmega2560), estimates pitch and roll with a complementary filter, streams every sample to a Python logger, and measures timing, drift and tilt error.

**My role:** I found and wired the hardware, uploaded the sketches, ran the six-face calibration and ran all 46 logged tests. I ran the flat-book check that showed the phone level reading 10°, and repeated the affected tests.

**AI use:** Claude wrote the firmware, the Python tools, the automated tests and this README. It also proposed most of the test methods and did most of the data analysis. ChatGPT and Gemini reviewed it.

**At a glance**
- **Timing:** 119,634 samples at 200.00 Hz by the board's clock, no sequence gaps.
- **Drift at rest, 10 min:** pitch moved 5.68° with the gyro alone and 0.02° net with the filter.
- **Tilt, 0–45° against a phone level:** pitch error 2.86° RMS after removing the zero offset. The error grows with angle, and the cause is still open.

![Setup](docs/setup.jpg)

## Results

| Test | Result | Source |
|---|---|---|
| Loop rate | 200.00 Hz by the board's clock over 10 min, 119,634 samples, no sequence gaps | [`drift_10min` log](logs/20261126_155321_drift_10min.csv) |
| Timing error | 99th percentile ≤ 4 µs (the resolution of `micros()`), max 12 µs | same run |
| Busy time | max 3,880 µs of each 5,000 µs tick | same run |
| Gyro-only drift, board still | X 0.00°, Y −5.68°, Z +5.86° in 10 min | `tools/drift.py` |
| Filtered net drift, board still | pitch +0.016°, roll −0.071° in 10 min (last 1 s minus first 1 s) | `tools/drift.py` |
| Filtered peak deviation | pitch 0.23°, roll 0.16° from the first-second mean, single samples | same run |
| Pitch error vs phone level, 0–45° | 2.86° RMS, max 4.76° | `tools/tilt.py` |
| Roll error vs nominal angles, 0–45° | 0.92° RMS, max 1.39° | `tools/tilt.py` |

Tilt errors are after removing the zero offset; with it left in they are 3.16° (pitch) and 1.44° (roll). The phone level shows whole degrees. For roll, the reference file holds the target angles, and the phone's exact readings are not confirmed.

![Drift](docs/drift_10min.png)

![Tilt error](docs/tilt_error.png)

## Problems found during testing

- **Bad phone reference.** In the first pitch tests the error jumped by about 10° between 15° and 30°. In a check on a flat book, the phone read 10° while the sensor read about the same as before. The set was rejected, all 12 pitch runs were repeated, and the jump was gone. The rejected set is in `logs/tilt_reference.csv`; the results use `logs/tilt_reference_v2.csv`.
- **The kit list did not match the part.** The kit listed a GY-521 (MPU-6050). The board is printed "MPU-9250/6500/9255", and WHO_AM_I read 0x70, which identifies an MPU-6500.
- **Loop close to its limit.** At 500,000 baud a tick took up to 4,524 µs of its 5,000 µs with the board moving. At 1,000,000 baud the longest tick was 3,688 to 4,088 µs, depending on the run. In the two runs with the board still, the maximum fell from 3,972 to 3,688 µs (7%).
- **Zero offset.** Across the nominal 0° runs the mean sensor readings were −5.3° in pitch and −0.6° in roll. Mounting and phone error may both contribute: turning the phone around on the desk suggested a phone error of about 1.5°.

## Limitations

- **Pitch error grows with angle**, about +1.2°, +2.3° and +4.0° at 15°, 30° and 45°. A straight-line fit (`tools/fit.py`) gives a gain of 1.087 for pitch and 0.975 for roll, fitted and scored on the same runs. The cause is not resolved. The sensor's Z scale factor is 1.0055 in the sketch and about 1.015 once the tilt of the Z-down capture is allowed for.
- **One 45° pitch run was repeated.** In the first attempt the board moved 3.2° while it was being averaged (`20261201_173757`). Using that run in place of the repeat gives 3.47° RMS; using both gives 3.55°. One 45° roll run was also repeated (`20261201_182319`); using it in place of the repeat leaves roll at 0.92°, and using both gives 0.89°.
- **Startup.** Movement during the 2 s bias measurement affects the whole run, and the firmware does not check for it. The startup bias of several tilt runs differs from the still runs by more than 0.1 °/s.
- **Clock.** Against the PC clock the 10-minute run was about 199.4 Hz, 0.3% lower than by the board's clock.
- **Heading.** The MPU-6500 has no magnetometer, so there is no heading reference and Z drift is not corrected.

## How it works

```mermaid
flowchart LR
  IMU["MPU-6500<br/>accel + gyro"] -- "I2C, 14 B every 5 ms" --> MCU["ATmega2560<br/>calibration + complementary filter"]
  MCU -- "CSV @ 1 Mbaud" --> LOG["logger.py<br/>rate, jitter, gaps"]
  LOG --> CSV[("logs/*.csv")]
  CSV --> ANA["drift.py · tilt.py · fit.py"]
  ANA --> TEST["pytest + GitHub Actions"]
```

1. **Firmware** (`firmware/m3_filter_stream`) reads the sensor's registers directly over I2C (Arduino `Wire`, no IMU library). Every 5,000 µs it reads 14 bytes, applies the accelerometer calibration, subtracts the gyro bias measured at startup, and blends 98% integrated gyro with 2% accelerometer tilt.
2. **Telemetry** is one CSV line per sample: sequence number, `micros()` timestamp, raw axes, pitch, roll and the previous tick's busy time.
3. **Logger** (`tools/logger.py`) saves a CSV per run and reports rate, timing error, sequence gaps and busy time.

**Methods.** Calibration: 1,000 samples on each of six faces (`m2_raw_calib`). Drift: board still for 10 minutes. Tilt: targets of 0°, 15°, 30° and 45° with a phone level, three repositioned runs per angle and axis, mean of the last 5 s of each 12 s run, minus the mean of the three 0° runs.

## Reproduce

Without hardware, recompute the main drift, tilt and pitch-gain numbers from the recorded logs. The same checks run on every push. They do not cover the 10-minute timing result, and they do not test live hardware.

```
pip install -r requirements.txt pytest
pytest -q
```

With hardware: these connections are for my breakout board. The MPU-6500 itself is not a 5 V part, so check your module's supply and I2C levels first.

| Sensor pin | Mega pin, as I wired it |
|---|---|
| VCC | 5V |
| GND | GND |
| SCL | 21 (SCL) |
| SDA | 20 (SDA) |

1. In the Arduino IDE select **Arduino Mega or Mega 2560** and upload `firmware/m3_filter_stream`. The calibration constants belong to my unit. To measure yours, upload `firmware/m2_raw_calib`, open the Serial Monitor at 115200 baud and send `c` with each of the six faces up. For each axis, offset = (up + down) / 2 and scale = (up − down) / 2.
2. Log a run, keeping the board still for the first 3 s: `python tools/logger.py --port COM3 --seconds 30 --label test`
3. Analyze it: `python tools/plot_run.py logs/<run>.csv` and `python tools/drift.py logs/<run>.csv`. The drift tool also needs the `_meta.txt` file that the logger saves with each run; the four earliest logs do not have one.

## Next

A motor-driven tilt fixture with a better angle reference. First question: does the 1.087 pitch gain come from the sensor or from the reference?

MIT licensed (see `LICENSE`).
