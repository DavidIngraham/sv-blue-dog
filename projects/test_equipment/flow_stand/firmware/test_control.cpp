// Native regression for the same state machine and W1F decoder as the ESP32.
#include "src/stand.h"
#include <cassert>
#include <cstdio>

static void run(uint32_t t) {
  Control s;
  s.tick(t, true);
  assert(!s.arm(t, true));
  s.tick(t, false);
  assert(!s.arm(t, false) && s.arm(t, true));
  assert(!s.start(t, true, 60, 3));
  s.beat = t + 1900;
  assert(!s.start(t + 2000, true, 47, 3));
  assert(!s.start(t + 2000, true, 241, 3));
  assert(!s.start(t + 2000, true, 60, 2));
  assert(!s.start(t + 2000, true, 60, 91));
  assert(s.start(t + 2000, true, 240, 3));
  for (unsigned age = 0; age <= 9000; age++) {
    uint32_t now = t + 2000 + age;
    if (age % 300 == 0)
      s.beat = now;
    s.tick(now, true);
    assert(s.demand <= 240);
    if (age < 2000)
      assert(s.mode == Mode::Ramp && s.demand >= 48);
    else if (age < 6000)
      assert(s.mode == Mode::Settle && s.demand == 240);
    else if (age < 9000)
      assert(s.mode == Mode::Record && s.demand == 240);
    if (age < 9000) {
      Control unplug = s;
      unplug.tick(now, false);
      assert(!unplug.active() && !unplug.demand);
      Control timeout = s;
      timeout.tick(s.beat + 1200, true);
      assert(!timeout.active() && !timeout.demand);
    }
  }
  assert(!s.active() && !s.demand && !s.arm(t + 12000, true));
  s.tick(t + 13000, false);
  assert(s.arm(t + 14000, true));
  s.beat = t + 29000;
  s.tick(t + 29000, true);
  assert(!s.active());
}
int main() {
  run(5);
  run(UINT32_MAX - 3300);
  for (unsigned x = 0; x < 65536; x++) {
    unsigned w = frame(x);
    if (x < 48 || x > STAND_MAX)
      assert(w == 0);
    else {
      assert((w >> 5) == x && !(w & 16));
      assert(((w ^ (w >> 4) ^ (w >> 8) ^ (w >> 12)) & 15) == 0);
    }
  }
  assert(frame(48) == 0x606);
  assert(crc32((const uint8_t *)"123456789", 9) == 0xcbf43926u);
  Packet p = {{'W', '1', 'F', '1'}, 1, 2, 0x200, 3, -4, 480000, 0};
  p.crc = crc32((uint8_t *)&p, 28);
  assert(p.valid(2) && !p.valid(1));
  for (int i = 0; i < 256; i++) {
    Packet q = p;
    reinterpret_cast<uint8_t *>(&q)[i / 8] ^= 1u << (i % 8);
    assert(!q.valid(2));
  }
  p.cycles++;
  p.crc = crc32((uint8_t *)&p, 28);
  assert(!p.valid(2));
  puts("PASS: 65536 throttle inputs, 18000 timed abort positions, MCU wrap, "
       "packet integrity");
}
