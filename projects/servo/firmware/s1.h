/* FIT1034 current loop. One state per axis, zero-initialize once at boot. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "profile.h"

enum s1_fault {
    S1_OK, S1_FRAME, S1_BUS, S1_THERMAL, S1_SPEED, S1_PEAK, S1_TRACK,
    S1_RMS, S1_INTERLOCK, S1_TIMER
};

typedef struct {
    uint32_t cycle;  /* monotonic PWM trigger count, wraps modulo 2^32 */
    float vm, iu, iv, ntc_c, rpm, sin_e, cos_e, request_a;
    /* SI units, signed mechanical RPM, electrical angle at current sampling.
       valid requires a fresh calibrated U/V pair in a settled low-side window,
       VM, winding NTC, rotor, position/travel, approved profile and command. */
    bool valid, permit, clear_n, enabled, arm;
} s1_frame;

typedef struct {
    float mean_square[3];
    uint32_t last_cycle;
    bool running, released;
    enum s1_fault fault;
} s1_state;

typedef struct {
    uint16_t ticks[3];  /* TIM1 CCR1..3, active-high centre-aligned PWM */
    float target_a;
    bool drive;
} s1_pwm;

/* Faults persist until a disarmed, unauthorized frame and fresh authorized edge.
   Thermal history survives re-arm. A false result requires immediate inhibition. */
bool s1_step(s1_state *state, const s1_frame *sample, s1_pwm *out);
bool s1_trip(s1_state *state, enum s1_fault reason);
void s1_tim1_configure(void);
bool s1_tim1_cycle(s1_state *state, s1_frame frame);
void s1_tim1_timeout(s1_state *state);
