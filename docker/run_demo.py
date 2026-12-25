"""Checks the recordings and the firmware of the haptic shoulder against the paper.

A  matlab/fts_tester.m (unchanged, GNU Octave) against the script's own figure
B  the same recordings against the maxima printed in Fig. 1
C  main/ compiled for the PC (simulated device) against Fig. 8
E  main/ compiled for the Arduino Mega 2560, as released and with a small fix
The other lines are information only. Outputs go to $OUT_DIR.

The exit code covers what works: A, B, C and the fixed firmware of E.
STRICT=1 also asks that main/ compiles as released.
"""
import csv
import os
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.signal import butter, filtfilt  # noqa: E402

REPO = Path(os.environ.get("SHOULDER_REPO", "/shoulder"))
SIM = Path(os.environ.get("SHOULDER_SIM", "/opt/sim"))
SCRIPT_FIGURE = {"f_max": 10.1712, "f2_max": 10.8421, "t_max": 1.3224, "t2_max": 1.3701}
FIG1 = (10.36, 11.04)
LIMITS = {"medial": (-50, 90), "zero": (0, 135), "lateral": (85, 165)}
# First rows used by fts_tester.m (MATLAB counts from 1).
FIRST = {"ftest2": 226, "ftest3": 2052}
WINDOW = 2900


def run(cmd, **kwargs):
    return subprocess.run([str(c) for c in cmd], check=False, text=True,  # nosec B603
                          capture_output=True, **kwargs)


def simulate(binary, *args):
    done = run([SIM / binary, *args])
    if done.returncode:
        print(f"[sim] {binary} ended with code {done.returncode}: {done.stderr.strip()}")
    rows = [line.split(",") for line in done.stdout.splitlines()[1:]]
    return np.array(rows, dtype=float)


def load_fts(name):
    data, clock = [], []
    with open(REPO / "matlab" / "FTS" / f"{name}.csv", encoding="utf-8") as f:
        for row in csv.reader(f):
            if row and row[0].startswith("0x"):
                data.append([float(v) for v in row[3:9]])
                h, m, s = row[9].split(":")
                clock.append(int(h) * 3600 + int(m) * 60 + float(s))
    data = np.array(data)
    return (np.array(clock), np.linalg.norm(data[:, :3], axis=1),
            np.linalg.norm(data[:, 3:], axis=1))


def within(value, reference, rel=0.005):
    return abs(value - reference) <= rel * reference


def check_script(out):
    env = dict(os.environ, OUT_DIR=str(out), SHOULDER_MATLAB=str(REPO / "matlab"))
    done = run(["octave-cli", REPO / "docker" / "octave" / "run_fts_tester.m"], env=env)
    if done.returncode:
        print(done.stdout, done.stderr)
        return False, None
    with open(out / "fts_tester_maxima.csv", encoding="utf-8") as f:
        got = {k: float(v) for k, v in next(csv.DictReader(f)).items()}
    ok = True
    for key, ref in SCRIPT_FIGURE.items():
        good = within(got[key], ref)
        ok = ok and good
        print(f"[A] {key:6s} {got[key]:8.4f}  script's figure {ref:8.4f}  {'ok' if good else 'DIFFERENT'}")
    return ok, got


def check_fig1(script):
    raw, filt = {}, {}
    b, a = butter(3, 5 / 62.5)
    for name, first in FIRST.items():
        _, force, _ = load_fts(name)
        raw[name] = force[first:]
        # fts_tester.m filters ftest2 before it cuts the window, ftest3 after.
        filt[name] = (filtfilt(b, a, force)[first:] if name == "ftest2"
                      else filtfilt(b, a, force[first:]))
    r2, r3 = raw["ftest2"], raw["ftest3"]
    cases = {
        "B1 script": (script["f_max"], script["f2_max"]),
        "B2 raw": (r2.max(), r3.max()),
        "B3 raw minus first sample": ((r2 - r2[0]).max(), (r3 - r3[0]).max()),
        "B4 filtered, no offset removed": (filt["ftest2"].max(), filt["ftest3"].max()),
    }
    ok = False
    for name, (no_haptics, haptics) in cases.items():
        good = within(no_haptics, FIG1[0]) and within(haptics, FIG1[1])
        ok = ok or good
        print(f"[B] {name:31s} no haptics {no_haptics:7.4f} N, haptics {haptics:7.4f} N "
              f"(Fig. 1: {FIG1[0]}, {FIG1[1]})  {'ok' if good else 'different'}")
    return ok


def check_fig8(out):
    paper = {}
    with open(REPO / "docker" / "paper_figures" / "fig8_curves.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            paper.setdefault(row["trial"], []).append(
                (float(row["abduction_deg"]), float(row["geared_torque_Ncm"])))
    fig, axis = plt.subplots(figsize=(8, 3.5))
    ok = True
    for trial, (humeral, limit) in LIMITS.items():
        ref = np.array(paper[trial])
        plateau = ref[ref[:, 1] >= 33.0][0, 0]
        for binary, style in (("shoulder_sim", "-"), ("shoulder_sim_september", ":")):
            sweep = simulate(binary, "sweep", humeral, 0, 200)
            angle, pwm = sweep[:, 2], sweep[:, 4]
            onset, full = angle[pwm > 0][0], angle[pwm >= 255][0]
            ours = np.interp(ref[:, 0], angle, pwm / 255 * ref[:, 1].max())
            rmse = np.sqrt(np.mean((ours - ref[:, 1]) ** 2))
            text = (f"humeral {humeral:4d} deg: onset {onset:6.2f} (paper {limit}), full PWM {full:6.2f} "
                    f"(Fig. 8 {plateau:.1f}), RMSE to the curve {rmse:.1f} of 33.4 Ncm")
            if binary == "shoulder_sim":
                good = abs(onset - limit) <= 2 and abs(full - plateau) <= 3
                ok = ok and good
                print(f"[C] {text}  {'ok' if good else 'DIFFERENT'}")
            else:
                print(f"[I] spring law of 15-16 September, {text}")
            axis.plot(angle, pwm / 255 * 33.37, style,
                      label=f"{'released' if style == '-' else '15-16 September'}, humeral {humeral}")
        axis.plot(ref[:, 0], ref[:, 1], "k.", markersize=3)
    axis.set(xlabel="Abduction angle (deg)", ylabel="PWM scaled to 33.4 Ncm",
             title="Lines: firmware with a simulated device. Dots: Fig. 8 of the paper")
    axis.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "fig8.png", dpi=120)
    return ok


def info_lower_limit():
    # HIGH on the direction pin is what the firmware uses above the upper limit,
    # so it pushes towards smaller angles; below the lower limit it must be LOW.
    up = simulate("shoulder_sim", "sweep", 0, 0, 145)
    down = simulate("shoulder_sim", "sweep", 0, 0, -40)
    for name, sweep, limit, resist in (("upper", up, 135, 1), ("lower", down, -15, 0)):
        active = sweep[sweep[:, 4] > 0]
        over = np.abs(active[:, 2] - limit)
        wrong = over[active[:, 5] != resist]
        text = f"{wrong.min():.2f} to {wrong.max():.2f} deg" if len(wrong) else "none"
        peak = active[active[:, 5] != resist][:, 4].max() if len(wrong) else 0
        print(f"[H] {name} limit: torque away from the free range at overshoot {text} (max PWM {peak:.0f})")


def info_spring_law():
    rh = 0.0154
    ncm_per_deg = rh * rh * np.pi / 180 * 100
    print(f"[F] linear law, kSpring 175 N/m (commit 3bcdc24): {175 * ncm_per_deg:.4f} Ncm/deg (paper 0.072)")
    for theta in (2.0, 4.0, 6.0, 8.3):
        x = 1000 * rh * theta * np.pi / 180
        k = 0.25 * (0.12 * x * x + 0.194 * x - 0.051)
        paper = -0.002 * theta ** 2 + 0.081 * theta - 0.093
        print(f"[F] {theta:3.1f} deg: firmware K {k:6.3f} N/mm = {k * 1000 * ncm_per_deg:6.3f} Ncm/deg, "
              f"torque {100 * rh * k * x:5.2f} Ncm; eq. (9) Kp {paper:6.3f}, Kp*theta {paper * theta:5.2f}")


def info_replay(out):
    clock2, force2, _ = load_fts("ftest2")
    clock3, force3, _ = load_fts("ftest3")
    t = clock3[2052:2052 + WINDOW] - clock3[2052]
    f3 = force3[2052:2052 + WINDOW]
    f2 = np.interp(t, clock2[226:] - clock2[226], force2[226:])
    recorded = REPO / "matlab" / "Terminal" / "test3.csv"
    # What-if: the same angles with the separate joint at 0, so that the
    # coupling (released beyond 10 deg in the June commit) stays off.
    uncoupled = out / "test3_separate_joint_zero.csv"
    with open(recorded, encoding="utf-8") as f, open(uncoupled, "w", encoding="utf-8") as g:
        for row in csv.reader(f):
            if len(row) == 4 and "deg" not in row[0]:
                g.write(f"{row[0]},{row[1]},0,{row[3]}\n")
    windows = {}
    for name, path in (("as recorded", recorded), ("separate joint at 0", uncoupled)):
        replay = simulate("shoulder_sim_june", "replay", path)[711:]
        replay[:, 0] -= replay[0, 0]
        window = replay[replay[:, 0] <= t[-1]]
        windows[name] = window
        fired = window[window[:, 4] > 0]
        print(f"[D] June firmware, {name}: " + (
            f"first PWM > 0 at {fired[0, 0]:.2f} s, max PWM {fired[:, 4].max():.0f}, "
            f"max commanded motor torque {np.abs(fired[:, 6]).max():.4f} Nm" if len(fired) else "PWM stays 0"))
    window = windows["as recorded"]
    print(f"[D] small joint passes its 10 deg limit at {window[window[:, 2] > 10][0, 0]:.2f} s, the separate joint "
          f"10 deg at {window[np.abs(window[:, 3]) > 10][0, 0]:.2f} s; line 'haptics enabled' at 9.03 s")
    before, after = t < 9.03, (t >= 9.03) & (t < 22.5)
    print(f"[D] measured force, haptics minus no haptics: mean {np.mean((f3 - f2)[before]):+.3f} N before, "
          f"{np.mean((f3 - f2)[after]):+.3f} N after 9.03 s")
    fig, axes = plt.subplots(3, 1, figsize=(8, 7), sharex=True)
    axes[0].plot(t, f2, "b", t, f3, "r", linewidth=0.8)
    axes[0].set_ylabel("raw |F| (N)\nblue off, red on")
    axes[1].plot(window[:, 0], window[:, 1:4])
    axes[1].legend(["big", "small", "separate"], fontsize=7)
    axes[1].set_ylabel("recorded angle (deg)")
    for name, window in windows.items():
        axes[2].plot(window[:, 0], window[:, 4], label=name)
    axes[2].legend(fontsize=7)
    axes[2].set(ylabel="PWM of the June\nfirmware (simulated)", xlabel="time (s)")
    fig.tight_layout()
    fig.savefig(out / "replay.png", dpi=120)


def info_vectors():
    done = run([SIM / "crossProduct"])
    a, b = [7, 6, 4], [2, 1, 3]
    print(f"[G] crossProduct.cpp: {done.stdout.split()} ; numpy: {np.cross(a, b).tolist()}, {int(np.dot(a, b))}")


def check_firmware():
    compiles = []
    for name in ("as released", "patched"):
        sketch = REPO / "main" if name == "as released" else SIM / "patched" / "main"
        with tempfile.TemporaryDirectory() as build:
            done = run(["arduino-cli", "compile", "-b", "arduino:avr:mega", "--build-path", build, sketch])
        compiles.append(done.returncode == 0)
        text = (done.stdout + done.stderr).splitlines()
        keep = [s.strip() for s in text if "error:" in s or "Sketch uses" in s]
        print(f"[E] main/ for the Arduino Mega 2560, {name}: "
              f"{'compiles' if done.returncode == 0 else 'does NOT compile'}; {keep[0] if keep else text[-1:]}")
    return compiles


def main():
    out = Path(os.environ.get("OUT_DIR") or tempfile.mkdtemp(prefix="shoulder_"))
    out.mkdir(parents=True, exist_ok=True)
    a_ok, script = check_script(out)
    b_ok = bool(script) and check_fig1(script)
    c_ok = check_fig8(out)
    info_replay(out)
    released_ok, patched_ok = check_firmware()
    info_spring_law()
    info_vectors()
    info_lower_limit()
    print(f"[demo] outputs in {out}")
    strict = os.environ.get("STRICT", "0") == "1"
    checks = {"A": a_ok, "B": b_ok, "C": c_ok, "E with fix": patched_ok, "E as released": released_ok}
    for name, ok in checks.items():
        print(f"[demo] {name}: {'PASS' if ok else 'FAIL'}")
    working = a_ok and b_ok and c_ok and patched_ok
    passed = working and (released_ok or not strict)
    print(f"[demo] exit code {0 if passed else 1} ("
          f"{'all checks, STRICT=1' if strict else 'working parts: A, B, C, E with fix'}; simulated device, no hardware)")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
