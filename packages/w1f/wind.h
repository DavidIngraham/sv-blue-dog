#ifndef W1F_WIND_H
#define W1F_WIND_H
#include <stdint.h>
#include <stddef.h>

/* Rev F. Packed 12-bit ADC1 low, ADC2 high. One row per A,C,B,D shot. */
enum { SAMPLES=1024, SHOTS=4, PATHS=8, BINS=24 };
typedef struct { uint32_t pair[SHOTS][SAMPLES]; } capture;
typedef struct { float i,q; } iq;
typedef struct { iq bin[BINS]; } trace;
typedef struct {
    trace blank[PATHS], still[PATHS];
    unsigned stage, swapped;
    float still_us;
} reference;
/* Extended STILL opcode 128+2*(calibration sound speed in m/s -315)+swap. */
enum operation { BLANK, STILL, MEASURE, STEP };
enum fault { BAD_FRAME=1, CLIPPED=2, WEAK=4, SHAPE=8, AMBIGUOUS=16,
             DISAGREE=32, RANGE=64, DIAGNOSTIC=128 };
typedef struct {
    float x,y;                 /* m/s, AC and AD, valid only for status zero */
    float delay[PATHS];        /* us relative to still, clockwise TX then RX1, RX2 */
    float min_match, mismatch; /* normalized correlation, opposing-edge error m/s */
    uint32_t status;
} observation;

/* Capture into a private buffer. Reject any missing, late or reordered DMA. */
typedef struct { unsigned next,swap; uint32_t epoch; } sequence;
void begin(sequence *s, unsigned swap, uint32_t epoch);
int complete(sequence *s, uint32_t epoch, unsigned tx, size_t count, unsigned error);
unsigned receiver(unsigned tx, unsigned lane, unsigned swap);
void evaluate(reference *ref, const capture *raw, const sequence *s,
              unsigned op, observation *out);
uint32_t checksum(const void *data, size_t length);
#endif
