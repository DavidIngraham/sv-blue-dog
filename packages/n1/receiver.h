#ifndef BLUE_DOG_N1_RECEIVER_H
#define BLUE_DOG_N1_RECEIVER_H

#if defined(N1_LEAN) && defined(N1_FIXED_ONLY)
#error "Choose one N1 receiver configuration"
#endif

#ifdef N1_LEAN
#define N1_DECIMATION 5
#define N1_WINDOW 31
#ifndef N1_LEGACY
#define N1_EQ
#endif
#else
#define N1_DECIMATION 4
#define N1_WINDOW 39
#endif

#include <stdint.h>
#include <stddef.h>

/* Bench receiver for signed I,Q pairs at 125 kcomplex samples/s, center
 * 161.9875 MHz. Reset on every discontinuity. Never combine clock epochs.
 * No dynamic memory. One instance per ADC stream. */
typedef struct {
    uint16_t phase, bits;
#ifdef N1_LEAN
    uint32_t history;
#else
    uint16_t history;
#endif
    uint8_t last, collecting;
#ifdef N1_LEAN
    uint16_t decoded, crc;
    uint8_t ones, raw[41];
#else
    uint8_t raw[51];
#endif
} n1_lane;

typedef struct {
    /* Mirrored delay lines keep the FIR inner loop free of wrap tests. */
#ifdef N1_LEAN
    uint16_t clock, phase;
#else
    int16_t i[66], q[66];
#endif
    int16_t last_i, last_q;
    uint32_t delivered, last_sample;
#ifndef N1_LEAN
    n1_lane lane[12];
#endif
#ifndef N1_FIXED_ONLY
    /* Approximately twelve training symbols at the decimated rate. */
    int32_t cross[N1_WINDOW], dot[N1_WINDOW];
    unsigned cursor;
#ifdef N1_LEAN
    int32_t sum_cross, sum_dot, ref_cross, ref_dot, previous;
    unsigned hold, scale;
#ifdef N1_EQ
    int16_t delay[6];
    uint8_t pending, length, winner;
    uint32_t conflicts;
#endif
    n1_lane adaptive[4];
#else
    int64_t sum_cross, sum_dot;
    struct {
        n1_lane lane;
        int32_t cross, dot;
        unsigned hold;
    } adaptive[4];
#endif
#endif
} n1_channel;

typedef struct {
#ifdef N1_LEAN
    /* Both channels use the same raw window, mirrored at wrap. */
    int32_t i[70], q[70];
#ifdef N1_EQ
    uint32_t overload_windows;
    uint8_t rails, observed;
#endif
#endif
    uint32_t samples;
    uint8_t head, oscillator, decimator;
    n1_channel channel[2];
} n1_receiver;

/* Payload valid only during callback. Channel 0 is 161.975 MHz and 1 is
 * 162.025 MHz. Index is the detection sample modulo 2^32 since reset,
 * including filter delay. It is not yet a calibrated burst-end timestamp. */
typedef void (*n1_frame)(void *user, unsigned channel, uint32_t index,
                         const uint8_t *payload, size_t bytes);

void n1_reset(n1_receiver *rx);
/* Consume count complex pairs, preserving filter, clock and framing state.
 * Sink must copy data before return and must not block or reenter. */
void n1_feed(n1_receiver *rx, const int16_t *iq, size_t count, n1_frame sink, void *user);

/* ST RM0511 Rev 7, I/Q sampling mode. Only pass a completed buffer while
 * owned by software. Cut 1.x stores high bytes first, cut 2 low bytes first.
 * Reject unknown cut or incomplete pairs, reset and signal a gap via return 0.
 * Return 1 after consuming the entire block. Driver owns overrun detection. */
int n1_radio_buffer(n1_receiver *rx, unsigned cut, const uint8_t *data,
                    size_t bytes, n1_frame sink, void *user);
#endif
