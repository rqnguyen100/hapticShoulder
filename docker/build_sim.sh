#!/bin/bash
# Compiles main/ for the PC: the released version, the same with the spring law
# of 15-16 September 2024, and the version of June 2024.
# usage: build_sim.sh <repo> <output folder>
set -euo pipefail
repo=$1 out=$2
sim=$repo/docker/sim
mkdir -p "$out/patched/main"

# main.ino still passes two limit-switch pins that commit 77f55c9 removed from
# the motor class. Without them the sketch compiles; nothing else is changed.
cp "$repo"/main/motor.* "$out/patched/main/"
sed -E 's/ (mujBig|separJ|mujSmall)\.(upper|lower)LimitPin,//g' "$repo/main/main.ino" \
  > "$out/patched/main/main.ino"
diff "$repo/main/main.ino" "$out/patched/main/main.ino" || true

# Spring law of commits 0ef067f to 7684693 (15-16 September 2024), in the place
# of the released one. The rest of the firmware is the released version.
mkdir -p "$out/september/main"
cp "$out"/patched/main/* "$out/september/main/"
law='if (motor::thetaE > 0) {\n    motor::forceP = -(0.04*pow(rh*1000*motor::thetaE, 3) + 0.097*pow(rh*1000*motor::thetaE, 2) - 0.051*(rh*1000*motor::thetaE) + 0.0054);\n  } else {\n    motor::forceP = 0;\n  }'
sed -i "s|^  motor::forceP = -kSpring_nL.*|  $law|" "$out/september/main/motor.cpp"
if ! grep -q '0\.0054' "$out/september/main/motor.cpp"; then
  echo "build_sim.sh: the spring law line of main/motor.cpp has changed" >&2
  exit 1
fi

# -fpermissive is also what the Arduino IDE uses.
build() { # <source folder> <angle member> <binary>
  g++ -std=gnu++11 -O1 -fpermissive -w -I"$sim" -I"$1" \
    -DSIM_INO="\"$1/main.ino\"" -DSIM_ANGLE="$2" \
    "$sim/shoulder_sim.cpp" "$1/motor.cpp" -o "$3"
}
build "$out/patched/main" theta "$out/shoulder_sim"
build "$out/september/main" theta "$out/shoulder_sim_september"
build "$repo/docker/june2024" position "$out/shoulder_sim_june"
g++ -O1 "$repo/math_functions/crossProduct.cpp" -o "$out/crossProduct"
