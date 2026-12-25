#!/bin/bash
# Lower limit and damping of main/motor.cpp, with a simulated device only.
# Every variant is a copy in a temporary folder; main/ is not changed.
# Direction pin: 1 pushes towards smaller angles, 0 towards larger angles.
set -euo pipefail
repo=${SHOULDER_REPO:-/shoulder}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

variant() { # <name> [sed expression ...]
  local dir=$work/$1; shift
  mkdir -p "$dir"
  cp "$repo"/main/motor.* "$dir/"
  local e
  for e in "$@"; do
    sha256sum "$dir"/motor.* > "$work/before"
    sed -i "$e" "$dir"/motor.*
    if sha256sum --status -c "$work/before"; then echo "no match: $e" >&2; exit 1; fi
  done
  g++ -std=gnu++11 -O1 -fpermissive -w -I"$repo/docker/sim" -I"$dir" \
    "$repo/docker/sim/limit_motion.cpp" "$dir/motor.cpp" -o "$dir/run"
}
float='s/int bDamper/float bDamper/'
speed='s/(rh\*motor::thetaE-motor::lastThetaE)/(motor::thetaE-motor::lastThetaE)/; s/omegaE = rh\*(-(\.95/omegaE = (-(.95/'
symmetric='s/0\.194\*((rh\*1000)\*motor::thetaE)/0.194*abs((rh*1000)*motor::thetaE)/'
variant released
variant lower_abs "$symmetric"
variant float "$float"
variant float_speed "$float" "$speed"

for v in released lower_abs; do
  "$work/$v/run" lower | awk -F, -v v="$v" '
    $4 > 0 && $5 == 1 { d = -15 - $2; if (!n++) first = d; last = d; if ($4 > top) top = $4 }
    END { if (n) printf "[lower] %-9s pushes away from the free range from %.2f to %.2f deg below the limit, PWM up to %d\n", v, first, last, top
          else   printf "[lower] %-9s never pushes away from the free range\n", v }'
done

echo "[damping] PWM at the same angles; 'released' has damping 0, so the PWM depends on the angle only"
for v in released float float_speed; do
  "$work/$v/run" out | awk -F, -v v="$v" '
    $1 == "out"  && $2 > 141 && $2 < 142 { o = $4 }
    $1 == "rest" { r = $4 }
    $1 == "back" && $2 > 141 && $2 < 142 { b = $4 }
    $2 < 135 { if ($4 > f) { f = $4; d = $5 } }
    END { printf "[damping] %-11s 141.5 deg moving out %3d, 143 deg at rest %3d, 141.5 deg moving back %3d, inside the free range up to %d (direction %d)\n", v, o, r, b, f, d }'
done
