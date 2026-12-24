---
venue: ICRA
year: 2025
repo: rqnguyen100__hapticShoulder
url: https://github.com/rqnguyen100/hapticShoulder
commit: 77f55c9
paper: Haptic Shoulder for Rendering Biomechanically Accurate Joint Limits for Human-Robot Physical Interactions
languages: C++ (Arduino, Teensy), MATLAB
ros: none
upstream_docker: none
replication_files: Dockerfile, docker/ (run_demo.py, extra_checks.sh, build_sim.sh, sim/, june2024/, octave/, paper_figures/)
base_image: ubuntu:24.04
gpu_required: "no"
data: "bundled: force/torque and joint-angle recordings of 2 June 2024 (two runs with a Franka arm)"
demo: "runs the authors' MATLAB script in Octave on their recordings (Fig. 1), and the firmware on a PC without the device (Fig. 8); compiles the firmware for the Arduino Mega 2560"
run_command: docker build -t haptic-shoulder . && docker run --rm haptic-shoulder
result: partial
result_detail: "Fig. 1 reproduced from the recordings: peak force 10.36 N without and 11.04 N with haptics, as printed; fts_tester.m gives the 4 maxima of its own figure to 4 decimals. Fig. 8 with simulated device: torque starts at 90.1, 135.1 and 165.0 deg (paper 90, 135, 165), full PWM 1.8 to 2.1 deg later than in the figure; with the spring law of 15-16 September 2024 it is within 0.5 deg. Not covered: the device itself, Fig. 6 and Fig. 9; main.ino does not compile as released"
fixes: "two removed pin arguments deleted from the begin() calls in a copy of main.ino; stand-ins for readtable, xline, yline, string, seconds and sgtitle in Octave; stand-in for the Arduino functions on the PC"
image_size: 2.01 GB
build_minutes: 2
work_minutes: 60
date: "2026-12-24"
---

## Summary

The repository has the firmware of a haptic shoulder and two recordings of a Franka arm that moves it. We have no device, so we tested two parts of the paper.

- **Fig. 1 (real data).** The recordings in `matlab/` are those of Fig. 1. The largest raw force is 10.358 N without haptics and 11.038 N with haptics; the figure prints 10.36 and 11.04 N.
- **Fig. 8 (simulated device).** The firmware, compiled for a PC, starts the torque at the abduction angles of the paper for the three humeral rotations.

The result is `partial`: the device is replaced by a program that only feeds encoder pulses, and the reachable space (Fig. 6) and the torque gauge test (Fig. 9) cannot be repeated from the repository. The released `main.ino` needs a small fix to compile.

## Repository

- `main/`: firmware for the Arduino Mega 2560, three motors. `matlab/`: script and recordings. `math_functions/`: a cross product test. `arduino/`, `teensy/`, `encoder_*`: earlier sketches. `panda_arm_CAD/`: SolidWorks files (not opened).
- The reach cone method of Sec. III-B is not in the repository. The firmware uses three fixed abduction limits, chosen by the humeral angle.
- `math_functions/crossProduct.exe` was not run; we compiled the source.
- Other branches are older. Five open issues, all by the authors; issue 16 says that the tests were done with a wrong lever arm `rh` (0.05 m in the firmware of June, 0.0154 m now), and issue 18 that the time synchronisation of the MATLAB data is poor.

## Steps

1. Read the paper (arXiv:2409.13905) and its LaTeX source. The source contains `force_graph_SHULDRD.png` and `torque_graph_SHULDRD.png`, the output of `fts_tester.m`. They are commented out in the paper, and their maxima (10.17 and 10.84 N) are not those of Fig. 1.
2. Wrote the criterion before running the authors' code:
   - A: `fts_tester.m` gives the four maxima of its own figures within 0.5 %.
   - B: the two maxima of Fig. 1 within 0.5 %, with the same processing for both runs, out of a closed list of four.
   - C: onset within 2 deg of 90, 135 and 165 deg, and full PWM within 3 deg of the plateau in Fig. 8.
3. Octave 8.4 has no `readtable`, `xline`, `yline`, `string`, `seconds` or `sgtitle`. We wrote small versions in `docker/octave`; `fts_tester.m` is unchanged. The first three runs of the demo stopped in part A because of a missing font, `sgtitle` and Ghostscript in our image. The criterion was not changed.
4. Compiled the firmware for the Mega 2560 with arduino-cli 1.6.1 and AVR core 1.8.6:
   ```
   main.ino:59:83: error: 'class motor' has no member named 'upperLimitPin'
   ```
   Commit 77f55c9 removed the limit-switch pins from the class, but not from the three `begin()` calls. Without these arguments the sketch compiles (9780 bytes).
5. Compiled the same fixed copy for the PC. The angles enter as pulses on the encoder pins, so the interrupts, `calcPosition()`, the coupling and `calcTorqueOutput()` all run.
6. Replayed the recorded angles through the firmware of commit 6238379 (2 June 2024, 75 minutes after the recording).
7. Compiled the other sketches in a separate test: the seven for Arduino on the Mega 2560, and the three for Teensy on Teensy 3.1, 4.0 and 4.1. All compile.

## Result

```
[A] f_max   10.1712  script's figure  10.1712  ok
[A] f2_max  10.8421  script's figure  10.8421  ok
[A] t_max    1.3224  script's figure   1.3224  ok
[A] t2_max   1.3701  script's figure   1.3701  ok
[B] B2 raw                          no haptics 10.3581 N, haptics 11.0376 N (Fig. 1: 10.36, 11.04)  ok
[C] humeral  -50 deg: onset  90.07 (paper 90), full PWM 106.81 (Fig. 8 104.9), RMSE to the curve 3.5 of 33.4 Ncm  ok
[I] spring law of 15-16 September, humeral  -50 deg: onset  90.07 (paper 90), full PWM 104.65 (Fig. 8 104.9), RMSE to the curve 0.4 of 33.4 Ncm
[C] humeral    0 deg: onset 135.11 (paper 135), full PWM 151.85 (Fig. 8 150.1), RMSE to the curve 3.6 of 33.4 Ncm  ok
[I] spring law of 15-16 September, humeral    0 deg: onset 135.00 (paper 135), full PWM 149.58 (Fig. 8 150.1), RMSE to the curve 0.5 of 33.4 Ncm
[C] humeral   85 deg: onset 165.02 (paper 165), full PWM 181.87 (Fig. 8 179.8), RMSE to the curve 3.1 of 33.4 Ncm  ok
[I] spring law of 15-16 September, humeral   85 deg: onset 165.02 (paper 165), full PWM 179.60 (Fig. 8 179.8), RMSE to the curve 0.3 of 33.4 Ncm
[E] main/ for the Arduino Mega 2560, as released: does NOT compile
[E] main/ for the Arduino Mega 2560, patched: compiles; Sketch uses 9780 bytes (3%) of program storage space.
[demo] A: PASS
[demo] B: PASS
[demo] C: PASS
[demo] E with fix: PASS
[demo] E as released: FAIL
[demo] exit code 0 (working parts: A, B, C, E with fix; simulated device, no hardware)
```

The limits of A, B and C are those written before the first run. The exit code covers the parts that work (A, B, C and the fixed firmware); `STRICT=1` also asks that `main/` compiles as released. The lines `[I]` were added later.

**Fig. 8 and the spring law.** The full PWM comes about 2 deg late with the released law. We ran the force laws of most commits from May to September 2024 (some older ones use other pins and did not build in this test). The one of 0ef067f, 70ef2d9 and 7684693 (15 and 16 September) reaches full PWM 14.6 deg after the limit and follows the three curves of Fig. 8 with an RMSE of 0.3 to 0.5 of 33.4 Ncm (3.1 to 3.6 with the released law). Commit 3bcdc24 (18 September) replaced it. So Fig. 8 was probably recorded with the earlier law. The lever arm does not explain the difference: it is 0.0154 m in both.

| Paper | Paper value | Ours | Basis |
| --- | --- | --- | --- |
| Fig. 1, peak force without haptics | 10.36 N | 10.358 N | authors' recording, raw |
| Fig. 1, peak force with haptics | 11.04 N | 11.038 N | authors' recording, raw |
| Fig. 8, onset at -50 / 0 / 85 deg | 90 / 135 / 165 deg | 90.1 / 135.1 / 165.0 deg | firmware, simulated device |
| Fig. 8, start of the plateau | 104.9 / 150.1 / 179.8 deg | 106.8 / 151.9 / 181.9 deg | firmware, simulated device |
| same | same | 104.7 / 149.6 / 179.6 deg | spring law of 15-16 September, simulated device |
| Linear spring constant | 0.072 Ncm/deg | 0.0724 Ncm/deg | calculated from `kSpring = 175` in commit 3bcdc24 |

The 135 deg onset is read from Fig. 8; the text gives only 90 and 165 deg. The text says 80 deg for the external rotation, the figure 85 deg; the firmware uses the same limit for both.

Of the four ways to process the forces, only the raw one gives the numbers of Fig. 1. The script gives 10.17 and 10.84 N, because it filters the force and subtracts the first value of the run without haptics (line 173), but not of the run with haptics. The difference between the runs is almost the same: 0.67 N in the script, 0.68 N in Fig. 1.

## Observations about the firmware

- **`main.ino` does not compile since the last commit.** 77f55c9 is the newest commit of all branches. The commit before it, fb8a1be, compiles, and so do the heads of `SKU-Base`, `shoulder-integration` and `L298N-Base`.
- **Damping is off.** `bDamper` is an `int` with default 0.35 (`motor.h:33` and `:78`), so its value is 0. The paper gives 0.35 N-m-s/rad. We found no comment that says it is switched off on purpose. With the present velocity formula, 0 is the safe value.
- **The damper needs more than a new type.** (`docker/extra_checks.sh`, simulated device.)
  - With `float` only, the PWM changes by a few steps of 255, but this is not damping: `motor.cpp:218` subtracts `lastThetaE` from `rh*thetaE`, so the "velocity" is mostly the negative position. It stays at rest too, and up to 4 of 255 PWM remain inside the free range.
  - With `float` and both `rh` factors removed from that line, the PWM is 255 at rest, on the way back, and also just inside the free range. The time step in the formula is 0.0001 s, but `loop()` takes about 50 ms.
  - The sign needs a check as well: `forceD` already opposes the motion, and `Tm = rh*(forceP - forceD)` turns it around. With only the inner `rh` removed, the torque is a little smaller on the way out and larger on the way back.
- **Direction just below a lower limit.** `thetaE` is negative there, and the spring constant of line 235 is negative for small negative angles. The motor then pushes away from the free range from 0 to 6.8 deg of overshoot, with at most 24 of 255 PWM. Above the upper limit the same happens only up to 0.8 deg (PWM 3). The direction pin has the same meaning on both sides, so no wiring or mounting makes both sides right. We do not know if this PWM is enough to move the arm against its friction. With `0.194*abs(...)` in line 235 both sides behave the same (PWM 3 up to 0.8 deg). The law of 15-16 September gave no force below a lower limit. The abduction sweeps of Fig. 8 use the upper limit only.
- **Eq. (9) is not the law in `motor.cpp`.** The coefficients and the units differ. Eq. (9) is close to the slope of the "ideal" curve of Fig. 9 (at 7.1 deg: 0.38 against 0.39 Ncm/deg), so perhaps it is a tangent stiffness; eq. (10) multiplies it by the angle. Not confirmed.
- **Recordings against the firmware of June.** The small joint passes the 10 deg limit at 8.90 s, close to the line "haptics enabled" of the script at 9.03 s. From there the measured force is on average 0.54 N higher than without haptics (0.02 N before). But the committed firmware gives no torque in this motion, because the separate joint passes 10 deg at 8.57 s and releases the limit. With that joint held at 0 the torque starts at 8.90 s. Was the recording made with a slightly different version?

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/rqnguyen100__hapticShoulder.git
cd rqnguyen100__hapticShoulder
docker build -t haptic-shoulder .
docker run --rm haptic-shoulder
mkdir -p out && chmod 777 out
docker run --rm -v "$PWD/out:/out" -e OUT_DIR=/out haptic-shoulder    # keeps the figures
```

The run takes less than one minute. The files of this folder are a later version: they also have `extra_checks.sh` (`docker run --rm haptic-shoulder bash /shoulder/docker/extra_checks.sh`), the lines `[I]` and `STRICT=1`. The firmware of June 2024 is included in `docker/june2024`.

## Limitations / notes

- No device: no motor, friction or arm is modelled. Part C shows when the firmware commands torque, not what a person or a robot would feel.
- The torque axis of Fig. 8 cannot be checked. We scaled the PWM to the plateau of the figure (33.4 Ncm). The match with the law of 15-16 September depends on this scaling only for the RMSE, not for the angle of full PWM.
- Fig. 8 was read from the image of the arXiv source; one pixel is 0.32 deg.
- Fig. 9: the gauge data are not in the repository. From the points of the figure, read by eye, we get RMSE 0.15 (non-linear) and 0.37 (linear); the paper gives 0.0795 and 0.2401. The order is the same. The paper does not say how the RMSE was calculated.
- Fig. 6 (51.5 % and 71.25 % of the space) was not tested: no code and no data for it.
- We read the arXiv version of the paper, not the IEEE version.
- Containers ran with 2 CPUs and without GPU. The sketches in `arduino/` and `teensy/` were compiled only.

## Reviewer note (2026-12-24)

- The two peak forces were computed again from the raw CSV files with a separate script: 10.3581 and 11.0376 N. The labels of Fig. 1 were read in the text of the paper.
- The thresholds of the firmware were calculated by hand from `motor.cpp`: the spring constant is zero at -6.87 and +0.86 deg of overshoot, and full PWM comes 16.8 deg after the limit, as in the simulated runs.
- The `int bDamper = 0.35` default and the two extra arguments of the three `begin()` calls were read in the source.
- `partial`: one figure is confirmed with the authors' recordings, one with a simulated device; the device itself, Fig. 6 and Fig. 9 are not covered.
