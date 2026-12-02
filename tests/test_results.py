"""Regression tests: the README numbers must be reproducible from the committed logs,
and the timing math in the logger must handle edge cases (micros() wrap, drops)."""
import os, re, subprocess, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def run(script, *args):
    out = subprocess.run([sys.executable, os.path.join("tools", script), *args],
                         cwd=ROOT, capture_output=True, text=True, check=True)
    return out.stdout


def test_drift_matches_readme():
    out = run("drift.py", "logs/20261126_155321_drift_10min.csv")
    assert "GYRO-ONLY drift (deg) X +0.00   Y -5.68   Z +5.86" in out
    assert "pitch +0.016   roll -0.071" in out


def test_tilt_matches_readme():
    out = run("tilt.py", "logs/tilt_reference_v2.csv")
    rms = re.findall(r"CORRECTED error, 9 tilted runs: RMS ([\d.]+)  max \|err\| ([\d.]+)", out)
    assert rms == [("2.86", "4.76"), ("0.92", "1.39")]          # pitch, roll


def test_fit_gain_explains_pitch_error():
    import fit
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        res = fit.main("logs/tilt_reference_v2.csv")
    finally:
        os.chdir(cwd)
    g, o, rms, _ = res["pitch"]
    assert g == pytest.approx(1.087, abs=0.002) and rms < 1.0


def test_timing_report_handles_wrap_and_drops(tmp_path, monkeypatch, capsys):
    pytest.importorskip("serial")
    import logger
    monkeypatch.chdir(tmp_path)
    (tmp_path / "logs").mkdir()
    t0 = 0xFFFFFFFF - 7000                       # micros() wraps mid-run
    rows = []
    for i in range(400):
        if i == 200:                              # one dropped sample
            continue
        rows.append([i, (t0 + i * 5000) & 0xFFFFFFFF, 0, 0, 16384, 0, 0, 0, 0, 0, 0, 3800])
    logger.report(rows, 0, "logs/synthetic.csv", "synthetic")
    out = capsys.readouterr().out
    assert "dropped samples   1 of 400" in out
    assert "rate              199.50 Hz" in out   # delivered samples
    assert "tick rate         200.00 Hz" in out   # board kept its schedule
    assert "period error p99  0 us" in out
