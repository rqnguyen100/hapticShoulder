// One motor with the limits -15 and 135 deg, on a PC (simulated device).
//   limit_motion out|lower
// out:   30 deg/s from 125 to 143 deg, 1 s of rest, and back to 130 deg
// lower: slow motion from -15 to -26 deg
// Prints phase, angle, velocity estimate, PWM and direction pin.
#include "Arduino.h"
#include "motor.h"

#include <cstdio>
#include <cstring>

namespace sim {
int level[64];
int pwm[64];
void (*isr[64])();
unsigned long now_ms = 0;
int stuck = 0;
}  // namespace sim
SerialStub Serial;

static motor m(3, 10. / 3, 19, 20, 21, 22, 9, 8, 135, -15, 10);

static void step(const char *phase, double angle) {
  m.encoderCount = std::lround(angle * m.gearRatio * 1000.0 / 360.0);
  m.calcPosition();
  m.calcTorqueOutput();  // main.ino calls this about every 50 ms
  std::printf("%s,%.2f,%.4f,%d,%d\n", phase, double(m.theta), double(m.omegaE),
              sim::pwm[9], sim::level[8]);
}

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  if (!std::strcmp(argv[1], "lower")) {
    for (double q = -15; q > -26; q -= 0.108) step("lower", q);
    return 0;
  }
  double q = 125;
  while (q < 143) step("out", q += 1.5);
  for (int i = 0; i < 20; i++) step("rest", q);
  while (q > 130) step("back", q -= 1.5);
  return 0;
}
