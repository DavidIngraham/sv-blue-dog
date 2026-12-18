#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>

#ifndef STAND_MAX
#define STAND_MAX 240
#endif
static_assert(STAND_MAX >= 48 && STAND_MAX <= 2047, "invalid throttle ceiling");

// Conventional unidirectional DShot, telemetry off. No special commands.
inline uint16_t frame(unsigned value) {
  if (value < 48 || value > STAND_MAX)
    return 0;
  unsigned p = value << 1;
  return (p << 4) | ((p ^ (p >> 4) ^ (p >> 8)) & 15);
}
enum class Mode : uint8_t { Off, Ready, Ramp, Settle, Record };
struct Control {
  Mode mode = Mode::Off;
  uint32_t stateAt = 0, beat = 0, started = 0;
  unsigned target = 0, duration = 0, demand = 0;
  bool released = false;
  const char *reason = "Boot";
  bool active() const { return mode != Mode::Off; }
  void stop(const char *why) {
    mode = Mode::Off;
    released = false;
    demand = 0;
    reason = why;
  }
  bool arm(uint32_t now, bool permit) {
    if (active() || !permit || !released)
      return false;
    released = false;
    mode = Mode::Ready;
    stateAt = beat = now;
    reason = "Armed";
    return true;
  }
  bool start(uint32_t now, bool permit, unsigned level, unsigned seconds) {
    if (mode != Mode::Ready || !permit || now - beat >= 1200 ||
        now - stateAt < 2000 || now - stateAt >= 15000 || level < 48 ||
        level > STAND_MAX || seconds < 3 || seconds > 90)
      return false;
    target = level;
    duration = seconds;
    mode = Mode::Ramp;
    stateAt = started = now;
    return true;
  }
  void tick(uint32_t now, bool permit) {
    if (!active()) {
      if (!permit)
        released = true;
      return;
    }
    if (!permit) {
      stop("Enable open");
      return;
    }
    if (now - beat >= 1200) {
      stop("Link lost");
      return;
    }
    const uint32_t age = now - stateAt;
    if (mode == Mode::Ready) {
      if (age >= 15000)
        stop("Arm expired");
      return;
    }
    if (now - started >= 97000) {
      stop("Time limit");
      return;
    }
    if (mode == Mode::Ramp) {
      if (age < 2000) {
        demand = 48 + (target - 48) * age / 2000;
        return;
      }
      demand = target;
      mode = Mode::Settle;
      stateAt = now;
    } else if (mode == Mode::Settle && age >= 4000) {
      mode = Mode::Record;
      stateAt = now;
    } else if (mode == Mode::Record && age >= duration * 1000)
      stop("Complete");
  }
};

inline uint32_t crc32(const uint8_t *data, unsigned n) {
  uint32_t v = ~0u;
  while (n--) {
    v ^= *data++;
    for (unsigned i = 0; i < 8; i++)
      v = (v >> 1) ^ ((v & 1) ? 0xedb88320u : 0);
  }
  return ~v;
}
struct Packet {
  char magic[4];
  uint32_t seq, us, flags;
  float x, y;
  uint32_t cycles, crc;
  bool valid(unsigned cmd) const {
    return !memcmp(magic, "W1F1", 4) && (flags >> 8) == cmd &&
           crc32(reinterpret_cast<const uint8_t *>(this), 28) == crc &&
           ((flags & 255) != 0 || (cmd == 2 && isfinite(x) && isfinite(y) &&
                                   x * x + y * y <= 484 && cycles <= 480000));
  }
};
static_assert(sizeof(Packet) == 32, "W1F packet layout");
