#ifndef BLUE_DOG_N1_RECEIVER_H
#define BLUE_DOG_N1_RECEIVER_H

#include <stdint.h>
#include <stddef.h>

/* Bench receiver for signed I,Q pairs at 125 kcomplex samples/s, center
 * 161.9875 MHz. Reset on every discontinuity. Never combine clock epochs.
 * No dynamic memory. One instance per ADC stream. */
typedef struct {
    uint16_t phase, bits, history;
    uint8_t last, collecting, raw[51];
} n1_lane;

typedef struct {
    /* Mirrored delay lines keep the FIR inner loop free of wrap tests. */
    int16_t i[66], q[66], last_i, last_q;
    uint32_t delivered, last_sample;
    n1_lane lane[12];
} n1_channel;

typedef struct {
    n1_channel channel[2];
    uint32_t samples;
    uint8_t head, oscillator;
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
