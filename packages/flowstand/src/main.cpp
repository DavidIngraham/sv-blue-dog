// W1F temporary tunnel. ESP32 Arduino 2.x (IDF 4.4). No S1 authority.
#include "page.h"
#include "stand.h"
#include <Arduino.h>
#include <WebServer.h>
#include <WiFi.h>
#include <driver/rmt.h>
#ifndef STAND_LIVE
#define STAND_LIVE 0
#endif
#ifndef PIN_ESC
#define PIN_ESC 18
#define PIN_KEY 27
#define PIN_RX 16
#define PIN_TX 17
#endif
constexpr bool live = STAND_LIVE;
constexpr int capacity = 1200;
WebServer web(80);
portMUX_TYPE guard = portMUX_INITIALIZER_UNLOCKED;
Control control;
uint32_t owner = 0;
bool permit = false, driverOK = true;
bool held() { return !live || digitalRead(PIN_KEY) == LOW; }

Control snapshot() {
  portENTER_CRITICAL(&guard);
  Control s = control;
  portEXIT_CRITICAL(&guard);
  return s;
}
void haltDrive(const char *why) {
  portENTER_CRITICAL(&guard);
  control.stop(why);
  owner = 0;
  portEXIT_CRITICAL(&guard);
}
void drive(void *) {
  // No looping DMA or repeated last value. ESC must stop on signal loss.
  rmt_item32_t items[16] = {};
  uint32_t last = micros();
  for (;;) {
    uint32_t us = micros();
    bool key = held();
    portENTER_CRITICAL(&guard);
    if (!live && !control.active())
      control.released = true;
    permit = key;
    if (control.active() && us - last > 20000)
      control.stop("Drive task late");
    control.tick(millis(), key);
    if (!control.active())
      owner = 0;
    unsigned v = control.demand;
    portEXIT_CRITICAL(&guard);
    last = us;
    if (live && driverOK) {
      unsigned word = frame(v);
      for (int j = 0; j < 16; j++) {
        // APB / 2 = 40 MHz. 133 ticks per DShot300 bit.
        unsigned high = (word & (0x8000 >> j)) ? 100 : 50;
        items[j].level0 = 1;
        items[j].duration0 = high;
        items[j].level1 = 0;
        items[j].duration1 = 133 - high;
      }
      if (rmt_write_items(RMT_CHANNEL_0, items, 16, true) != ESP_OK) {
        portENTER_CRITICAL(&guard);
        driverOK = false;
        control.stop("RMT failure");
        owner = 0;
        portEXIT_CRITICAL(&guard);
        rmt_tx_stop(RMT_CHANNEL_0);
      }
    }
    vTaskDelay(1);
  }
}
struct Row {
  uint32_t stamp, seq, us, cycles;
  float x, y;
  uint16_t run, angle, level;
  int16_t status; // -1 missing, -2 corrupt/late, -3 Calypso manual, -4 sequence
};
struct Run {
  uint16_t angle, level, seconds, first;
  bool manual;
  float ref, dir;
  const char *result;
};
Run runs[80];
Row rows[capacity];
unsigned nr = 0, n = 0, slot = 0, good = 0;
bool logging = false;
int awaiting = -1;
uint32_t requested = 0, previous = 0;
bool havePrevious = false;
String calibration = "No calibration this boot";
unsigned stage = 0;
float lastX = 0, lastY = 0;
int latest = -1;

void requestHead(unsigned cmd, int index) {
  while (Serial2.available())
    Serial2.read();
  uint8_t b[] = {0xa5, uint8_t(cmd), uint8_t(cmd ^ 255)};
  Serial2.write(b, 3);
  awaiting = index;
  requested = millis();
}
void sample() {
  Control s = snapshot();
  uint32_t t = millis();
  if (awaiting != -1 && (Serial2.available() >= 32 || t - requested >= 500)) {
    Packet p{};
    bool received = t - requested < 500 && Serial2.available() >= 32 &&
                    Serial2.readBytes(reinterpret_cast<char *>(&p), 32) == 32;
    if (awaiting < 0) {
      if (received && p.valid(-awaiting - 2) && (p.flags & 255) == 128) {
        stage = awaiting == -2 ? 1 : 2;
        calibration = stage == 1 ? "Blank saved" : "Still saved";
      } else {
        stage = 0;
        calibration = "Failed. Repeat blank";
      }
    } else {
      Row &r = rows[awaiting];
      if (received && p.valid(2)) {
        r.seq = p.seq;
        r.us = p.us;
        r.cycles = p.cycles;
        r.status =
            (havePrevious && p.seq != previous + 1) ? -4 : int(p.flags & 255);
        previous = p.seq;
        havePrevious = true;
        if (!r.status) {
          r.x = p.x;
          r.y = p.y;
          lastX = p.x;
          lastY = p.y;
          good++;
        }
      } else if (received || Serial2.available())
        r.status = -2;
      latest = r.status;
    }
    awaiting = -1;
  }
  if (!logging)
    return;
  Run &r = runs[nr - 1];
  if (!s.active()) {
    r.result = s.reason;
    logging = false;
    if (awaiting >= 0)
      awaiting = -1;
    return;
  }
  if (s.mode != Mode::Record)
    return;
  uint32_t age = t - s.stateAt;
  if (slot >= r.seconds || age < slot * 1000u)
    return;
  if (age - slot * 1000u > 250 || awaiting != -1) {
    haltDrive("Log task late");
    return;
  }
  int i = n++;
  rows[i] = {t,
             0,
             0,
             0,
             0,
             0,
             uint16_t(nr),
             r.angle,
             r.level,
             int16_t(r.manual ? -3 : -1)};
  slot++;
  if (!r.manual)
    requestHead(2, i);
  else
    latest = -3;
}

void reply(int code, const String &s) {
  web.sendHeader("Cache-Control", "no-store");
  web.send(code, "text/plain", s);
}
bool number(const char *name, unsigned limit, unsigned &out) {
  String x = web.arg(name);
  if (!x.length() || x.length() > 10)
    return false;
  uint64_t v = 0;
  for (char c : x) {
    if (c < '0' || c > '9')
      return false;
    v = v * 10 + (c - '0');
  }
  if (v > limit)
    return false;
  out = v;
  return true;
}
void status() {
  portENTER_CRITICAL(&guard);
  Control s = control;
  bool key = permit, ready = driverOK && s.released;
  portEXIT_CRITICAL(&guard);
  char b[640];
  const char *modes[] = {"Idle", "Armed", "Ramp", "Settle", "Record"};
  snprintf(b, sizeof b,
           "{\"mode\":\"%s\",\"why\":\"%s\",\"live\":%d,\"enabled\":%d,"
           "\"ready\":%d,\"cap\":%d,"
           "\"tick\":%lu,\"elapsed\":%lu,\"rows\":%u,\"runs\":%u,\"slot\":%u,"
           "\"good\":%u,\"out\":%u,"
           "\"cal\":\"%s\",\"stage\":%u,\"latest\":%d,\"x\":%.3f,\"y\":%.3f,"
           "\"lastAngle\":%d,\"manual\":%d,\"saved\":%d}",
           modes[int(s.mode)], s.reason, live, key, ready, STAND_MAX,
           (unsigned long)millis(), (unsigned long)(millis() - s.stateAt), n,
           nr, slot, good, s.demand, calibration.c_str(), stage, latest, lastX,
           lastY, nr ? runs[nr - 1].angle : 0, nr && runs[nr - 1].manual,
           nr && runs[nr - 1].ref >= 0);
  web.sendHeader("Cache-Control", "no-store");
  web.send(200, "application/json", b);
}
void action() {
  if (web.header("X-Stand") != "local") {
    reply(403, "Use stand page");
    return;
  }
  String op = web.arg("op");
  if (op == "stop") {
    haltDrive("Stopped");
    reply(200, "Stopped");
    return;
  }
  unsigned id = 0, tick = 0;
  if (!number("id", UINT32_MAX, id) || !id ||
      !number("tick", UINT32_MAX, tick) || millis() - tick > 900) {
    reply(409, "Refresh the stand status");
    return;
  }
  if (op == "arm" || op == "beat") {
    bool ok = false;
    portENTER_CRITICAL(&guard);
    uint32_t t = millis();
    if (op == "arm" && !logging && awaiting == -1 && driverOK &&
        control.arm(t, held())) {
      owner = id;
      ok = true;
    } else if (op == "beat" && owner == id && control.active() &&
               t - control.beat < 1200) {
      control.beat = t;
      ok = true;
    }
    portEXIT_CRITICAL(&guard);
    reply(ok ? 200 : 409, ok ? "OK" : "Check enable or arm again");
    return;
  }
  if (op == "start") {
    unsigned angle, level, seconds, manual;
    if (!number("angle", 330, angle) || angle % 30 ||
        !number("level", STAND_MAX, level) || !number("seconds", 90, seconds) ||
        !number("manual", 1, manual) || n + seconds > capacity || nr >= 80 ||
        (!manual && stage != 2) || logging) {
      reply(400, "Check limits, calibration or log space");
      return;
    }
    portENTER_CRITICAL(&guard);
    bool ok = owner == id && control.start(millis(), held(), level, seconds);
    portEXIT_CRITICAL(&guard);
    if (ok) {
      runs[nr++] = {uint16_t(angle),
                    uint16_t(level),
                    uint16_t(seconds),
                    uint16_t(n),
                    bool(manual),
                    -1,
                    -1,
                    "Running"};
      slot = good = 0;
      latest = -1;
      logging = true;
      havePrevious = false;
    }
    reply(ok ? 200 : 409, ok ? "Started" : "Arm for two seconds first");
    return;
  }
  if (snapshot().active() || logging || awaiting != -1) {
    reply(409, "Busy");
    return;
  }
  if (op == "blank" || op == "still") {
    unsigned c = 0;
    if ((live && held()) ||
        (op == "still" &&
         (stage != 1 || !number("sound", 378, c) || c < 315))) {
      reply(409, "Open enable, check blank and sound speed");
      return;
    }
    int cmd = op == "blank" ? 0 : 128 + 2 * (c - 315);
    stage = 0;
    calibration = "Waiting";
    requestHead(cmd, -cmd - 2);
    reply(200, "Requested");
    return;
  }
  unsigned run, v, a;
  if (op == "reference" && nr && number("run", nr, run) && run == nr &&
      runs[nr - 1].manual && number("speed", 2500, v) &&
      number("direction", 3599, a)) {
    runs[nr - 1].ref = v / 100.f;
    runs[nr - 1].dir = a / 10.f;
    reply(200, "Saved");
    return;
  }
  reply(400, "Invalid command");
}

void csv() {
  if (snapshot().active() || logging) {
    reply(409, "Stop before export");
    return;
  }
  web.setContentLength(CONTENT_LENGTH_UNKNOWN);
  web.sendHeader("Content-Disposition", "attachment; filename=stand.csv");
  web.send(200, "text/csv", "");
  web.sendContent(
      "live,run,head,yaw_deg,dshot,planned_s,result,host_ms,status,seq,sensor_"
      "us,cycles,x_mps,y_mps,ref_mean_mps,ref_from_deg\n");
  char b[260];
  for (unsigned i = 0; i < nr; i++) {
    Run &r = runs[i];
    unsigned end = i + 1 < nr ? runs[i + 1].first : n;
    for (unsigned j = r.first; j < end || j == r.first; j++) {
      Row empty{};
      empty.status = -5;
      Row &p = j == end ? empty : rows[j];
      char xy[60] = ",", ref[60] = ",";
      if (!p.status)
        snprintf(xy, sizeof xy, "%.5f,%.5f", p.x, p.y);
      if (r.ref >= 0)
        snprintf(ref, sizeof ref, "%.2f,%.1f", r.ref, r.dir);
      snprintf(b, sizeof b, "%d,%u,%s,%u,%u,%u,%s,%u,%d,%u,%u,%u,%s,%s\n", live,
               i + 1, r.manual ? "Calypso" : "W1F", r.angle, r.level, r.seconds,
               r.result, unsigned(p.stamp), p.status, unsigned(p.seq),
               unsigned(p.us), unsigned(p.cycles), xy, ref);
      web.sendContent(b);
    }
  }
  web.sendContent("");
}
void setup() {
  Serial.begin(115200);
  pinMode(PIN_KEY, INPUT_PULLUP);
  if (live) {
    rmt_config_t cfg =
        RMT_DEFAULT_CONFIG_TX(gpio_num_t(PIN_ESC), RMT_CHANNEL_0);
    cfg.clk_div = 2;
    cfg.tx_config.idle_output_en = true;
    cfg.tx_config.idle_level = RMT_IDLE_LEVEL_LOW;
    driverOK = rmt_config(&cfg) == ESP_OK &&
               rmt_driver_install(RMT_CHANNEL_0, 0, 0) == ESP_OK;
  }
  Serial2.begin(115200, SERIAL_8N1, PIN_RX, PIN_TX);
  if (xTaskCreatePinnedToCore(drive, "esc", 4096, nullptr, 4, nullptr, 1) !=
      pdPASS)
    driverOK = false;
  WiFi.mode(WIFI_AP);
  char key[24];
  snprintf(key, sizeof key, "%08x%08x", unsigned(esp_random()),
           unsigned(esp_random()));
  if (!WiFi.softAP("W1F-Stand", key, 1, false, 1))
    haltDrive("AP failed");
  Serial.printf("W1F-Stand  password %s  http://192.168.4.1/\n", key);
  const char *names[] = {"X-Stand"};
  web.collectHeaders(names, 1);
  web.on("/", HTTP_GET,
         [] { web.send_P(200, "text/html; charset=utf-8", PAGE); });
  web.on("/status", HTTP_GET, status);
  web.on("/action", HTTP_POST, action);
  web.on("/log.csv", HTTP_GET, csv);
  web.begin();
}
void loop() {
  sample();
  web.handleClient();
  delay(1);
}
