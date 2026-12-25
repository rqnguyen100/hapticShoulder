// Minimal PC stand-in for the Arduino functions that main/ uses. It records
// what the firmware writes to the pins; there is no motor or device model.
#ifndef SIM_ARDUINO_H
#define SIM_ARDUINO_H
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <stdexcept>

typedef uint8_t byte;
#define INPUT 0
#define OUTPUT 1
#define LOW 0
#define HIGH 1
#define CHANGE 1
#define LED_BUILTIN 13
// The Arduino core defines abs() as a macro that also works on doubles.
#undef abs
#define abs(x) ((x) > 0 ? (x) : -(x))
#define digitalPinToInterrupt(p) (p)

namespace sim {
extern int level[64];
extern int pwm[64];
extern void (*isr[64])();
extern unsigned long now_ms;
extern int stuck;  // consecutive zero-PWM writes with the LED on
}  // namespace sim

inline void pinMode(int, int) {}
inline int digitalRead(int pin) { return sim::level[pin]; }
inline void digitalWrite(int pin, int value) { sim::level[pin] = value; }
inline void analogWrite(int pin, int value) {
  sim::pwm[pin] = value;
  // The June firmware stops in an endless loop when a safety limit trips.
  sim::stuck = (value == 0 && sim::level[LED_BUILTIN]) ? sim::stuck + 1 : 0;
  if (sim::stuck > 1000) throw std::runtime_error("safety stop");
}
inline void attachInterrupt(int pin, void (*f)(), int) { sim::isr[pin] = f; }
inline unsigned long millis() { return sim::now_ms; }
inline void delay(unsigned long ms) { sim::now_ms += ms; }

struct SerialStub {
  void begin(long) {}
  template <class T> void print(T) {}
  template <class T> void println(T) {}
};
extern SerialStub Serial;
#endif
