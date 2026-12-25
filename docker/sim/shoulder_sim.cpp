// Runs the unchanged setup() and loop() of main/main.ino on a PC.
// Joint angles enter as quadrature pulses on the encoder pins, so the
// interrupt decoding, the limits, the coupling and the control law all run.
//   shoulder_sim sweep <humeral deg> <from> <to>   abduction sweep, CSV
//   shoulder_sim replay <csv>                      recorded angles, CSV
#include "Arduino.h"
#include SIM_INO

#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace sim {
int level[64];
int pwm[64];
void (*isr[64])();
unsigned long now_ms = 0;
int stuck = 0;
}  // namespace sim
SerialStub Serial;

static void move_to(motor &m, double degrees) {
  const long target = std::lround(degrees * m.gearRatio * 1000.0 / 360.0);
  while (std::lround(m.encoderCount) != target) {
    const int a = sim::level[m.aPin];
    const int b = std::lround(m.encoderCount) < target ? a : !a;
    sim::level[m.bPin] = b;
    sim::level[m.invBPin] = !b;
    sim::level[m.aPin] = !a;
    sim::level[m.invAPin] = a;
    if (sim::isr[m.aPin] == nullptr) throw std::runtime_error("no interrupt");
    sim::isr[m.aPin]();
  }
}

static void init_encoder(motor &m) {
  sim::level[m.invAPin] = 1;
  sim::level[m.invBPin] = 1;
}

static void report(double t) {
  std::printf("%.3f,%.4f,%.4f,%.4f,%d,%d,%.6f\n", t, double(mujBig.SIM_ANGLE),
              double(mujSmall.SIM_ANGLE), double(separJ.SIM_ANGLE),
              sim::pwm[mujSmall.pwmPin], sim::level[mujSmall.dirPin],
              double(mujSmall.Tm));
}

int main(int argc, char **argv) {
  init_encoder(mujBig);
  init_encoder(mujSmall);
  init_encoder(separJ);
  setup();
  std::puts("t,big,small,separate,pwm,dir,Tm");
  try {
    if (argc == 5 && !std::strcmp(argv[1], "sweep")) {
      const double from = std::atof(argv[3]), to = std::atof(argv[4]);
      const double step = to > from ? 0.108 : -0.108;  // one encoder count
      move_to(separJ, std::atof(argv[2]));
      for (double q = from; (to - q) * step > 0; q += step) {
        move_to(mujSmall, q);
        loop();
        report(sim::now_ms / 1000.0);
      }
    } else if (argc == 3 && !std::strcmp(argv[1], "replay")) {
      std::FILE *f = std::fopen(argv[2], "r");
      if (!f) return 2;
      char line[512];
      while (std::fgets(line, sizeof line, f)) {
        double b, s, j, t;
        if (std::sscanf(line, "%lf ,%lf ,%lf ,%lf", &b, &s, &j, &t) != 4) continue;
        move_to(mujBig, b);
        move_to(mujSmall, s);
        move_to(separJ, j);
        loop();
        report(t / 1000.0);
      }
      std::fclose(f);
    } else {
      return 2;
    }
  } catch (const std::runtime_error &e) {
    std::fprintf(stderr, "[sim] firmware stopped: %s\n", e.what());
    return 3;
  }
  return 0;
}
