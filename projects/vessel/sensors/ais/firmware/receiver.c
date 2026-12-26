#include "receiver.h"
#include <string.h>
#include <stdbool.h>

/* Q14 oscillator with ten phases. The reference paths use the original
 * symmetric Q15 Kaiser filter. The lean path uses the 21-tap fit from
 * projects/vessel/sensors/ais/analysis/lean_filter.py, centered in the same window for timing. */
#ifndef N1_LEAN
static const int16_t mixer[2][10][2] = {
    {{16384,0},{13255,9630},{5063,15582},{-5063,15582},{-13255,9630},
     {-16384,0},{-13255,-9630},{-5063,-15582},{5063,-15582},{13255,-9630}},
    {{16384,0},{-5063,-15582},{-13255,9630},{13255,9630},{5063,-15582},
     {-16384,0},{5063,15582},{13255,-9630},{-13255,-9630},{-5063,15582}}
};
#endif
#ifdef N1_LEAN
static const int16_t taps[] = {0,0,0,0,0,0,14,96,309,657,1089,1573,2093,2602,3022,3296,3390};
#else
static const int16_t taps[] = {-2,-7,-18,-32,-43,-38,6,113,311,617,1033,1537,2089,2625,3076,3377,3482};
#endif

void n1_reset(n1_receiver *rx) {
    memset(rx, 0, sizeof *rx);
#ifndef N1_LEAN
    for (unsigned c = 0; c < 2; ++c)
        for (unsigned j = 0; j < 12; ++j)
            rx->channel[c].lane[j].phase = (j % 4) * 31250u / 4u;
#endif
}

#ifdef N1_LEAN
/* Both oscillators reverse sign every five input samples. Group the FIR
 * by index modulo five and rotate only the five real-filter outputs. The
 * first window begins at time index -28 = 2 modulo ten. The next window
 * reverses all coefficients. Absolute tap sum < 34000 bounds int32 sums. */
static __attribute__((noinline)) void polyphase(const int32_t *v, int32_t *z) {
#define T(k) (taps[(k)<=16 ? (k) : 32-(k)] * v[k])
#define GROUP(k) (T(k)-T(k+5)+T(k+10)-T(k+15)+T(k+20)-T(k+25))
    z[0] = (GROUP(0)+T(30)+8192) >> 14;
    z[1] = (GROUP(1)+T(31)+8192) >> 14;
    z[2] = (GROUP(2)+T(32)+8192) >> 14;
    z[3] = (GROUP(3)+8192) >> 14;
    z[4] = (GROUP(4)+8192) >> 14;
#undef GROUP
#undef T
}
#else
static __attribute__((noinline)) int16_t filtered(const int16_t *v) {
    int32_t sum = taps[16] * v[16];
    for (unsigned k = 0; k < 16; ++k)
        sum += taps[k] * (v[k] + v[32-k]);
    return (int16_t)(sum / 32768);
}

#endif

#ifndef N1_LEAN
/* De-stuff a bounded candidate including FCS. X.25 residue includes the
 * transmitted complement. Only complete primary position reports pass. */
static size_t unpack(const n1_lane *l, uint8_t *out) {
    memset(out, 0, 41);
    unsigned ones = 0, bits = 0;
    uint16_t crc = 0xffff;
    for (unsigned k = 0; k + 8 < l->bits; ++k) {
        unsigned bit = (l->raw[k / 8] >> (k % 8)) & 1;
        if (ones == 5) {
            if (bit) return 0;
            ones = 0;
            continue;
        }
        ones = bit ? ones + 1 : 0;
        if (bits >= 41 * 8) return 0;
        out[bits / 8] |= (uint8_t)(bit << (bits % 8));
        ++bits;
        crc = (uint16_t)((crc >> 1) ^ (((crc ^ bit) & 1) ? 0x8408 : 0));
    }
    if (ones == 5 || crc != 0xf0b8) return 0;
    unsigned type = out[0] >> 2;
    if (bits == 23 * 8 && ((type >= 1 && type <= 3) || type == 18)) return 21;
    if (bits == 41 * 8 && type == 19) return 39;
    return 0;
}

#endif

static size_t symbol(n1_lane *l, unsigned level, uint8_t *out) {
    unsigned bit = level == l->last;
    l->last = (uint8_t)level;
    l->history = (l->history << 1) | bit;
    if (l->collecting) {
#ifdef N1_LEAN
        /* Delay eight bits so a closing flag never reaches the CRC.
         * Finish one X.25 byte at a time to bound work on coincident flags. */
        if (++l->bits > 8) {
            unsigned data = (l->history >> 8) & 1;
            if (l->ones == 5) {
                if (data) l->collecting = 0;
                l->ones = 0;
            } else if (l->decoded < 328) {
                l->ones = data ? l->ones+1 : 0;
                unsigned pos = l->decoded++;
                uint8_t *byte = &l->raw[pos/8];
                if (!(pos&7)) *byte = 0;
                *byte |= (uint8_t)(data << (pos&7));
                if ((pos&7)==7) {
                    uint8_t v = (uint8_t)(l->crc ^ *byte);
                    v ^= (uint8_t)(v<<4);
                    l->crc = (uint16_t)((l->crc>>8) ^ (v<<8) ^ (v<<3) ^ (v>>4));
                }
            } else l->collecting = 0;
        }
        if ((l->history & 255)==0x7e) {
            bool valid = l->collecting && l->ones!=5 && l->crc==0xf0b8;
            l->collecting = 0;
            if (valid && out) {
                unsigned type = l->raw[0]>>2;
                if (l->decoded==184 && ((type>=1 && type<=3) || type==18)) {
#ifndef N1_EQ
                    memcpy(out,l->raw,21);
#endif
                    return 21;
                }
                if (l->decoded==328 && type==19) {
#ifndef N1_EQ
                    memcpy(out,l->raw,39);
#endif
                    return 39;
                }
            }
        } else if (l->bits==408 || (l->history&127)==127) l->collecting = 0;
#else
        if (l->bits % 8 == 0) l->raw[l->bits / 8] = 0;
        l->raw[l->bits / 8] |= (uint8_t)(bit << (l->bits % 8));
        ++l->bits;
        if ((l->history & 255) == 0x7e) {
            l->collecting = 0;
            if (out && l->bits >= 192) return unpack(l, out);
        } else if (l->bits == sizeof l->raw * 8 || (l->history & 127) == 127) {
            l->collecting = 0;
        }
#endif
    }
#ifdef N1_LEAN
    /* A false flag can hold the shared frequency estimate for every lane.
     * Require ten alternating training bits immediately before the flag. */
    uint32_t opening = l->history & 0x3ffff;
    if (opening == 0x1557e || opening == 0x2aa7e) {
#else
    if (l->history == 0x557e || l->history == 0xaa7e) {
#endif
        l->collecting = 1;
        l->bits = 0;
#ifdef N1_LEAN
        l->ones = l->decoded = 0;
        l->crc = 0xffff;
#endif
    }
    return 0;
}

#ifndef N1_FIXED_ONLY
/* Scale a phasor by a common power of two before multiplication. Keep at
 * least eleven significant bits for large components. GCC on both targets
 * provides arithmetic right shift. Avoid a 64-bit multiply on Cortex-M0+. */
static unsigned shift_for(int32_t x, int32_t y) {
    uint32_t magnitude = (uint32_t)(x < 0 ? -x : x) | (uint32_t)(y < 0 ? -y : y);
    if (magnitude < (1u << 15)) return 0;
    if (magnitude < (1u << 19)) return 4;
    if (magnitude < (1u << 23)) return 8;
    if (magnitude < (1u << 27)) return 12;
    return 16;
}
#endif

/* Limit register spills on Thumb-1 by keeping the symbol and mixer loops
 * separate. Run only once per decimation interval per channel. */
static __attribute__((noinline)) void demodulate(n1_channel *ch, int16_t x, int16_t y,
        uint32_t samples, unsigned c, n1_frame sink, void *user) {
    /* Try three residual carrier offsets with four timing phases
     * each. tan(2*pi*388/31250) is about 5/64. Shift the dot product
     * first to preserve signed accumulator headroom. */
    int32_t cross = y * ch->last_i - x * ch->last_q;
    int32_t dot = x * ch->last_i + y * ch->last_q;
#ifndef N1_LEAN
    int32_t bias = (dot / 64) * 5;
    unsigned levels[3] = {cross > 0, cross > bias, cross > -bias};
#endif
#ifndef N1_FIXED_ONLY
    /* Average differential phasors over about three balanced training cycles. */
    unsigned k = ch->cursor;
#ifdef N1_LEAN
    /* One shared frequency reference per channel. Keep a rolling sum in
     * one register. Five guard bits bound 31 weighted terms. */
    int32_t dc = (cross+16) >> 5, dd = (dot+16) >> 5;
    ch->sum_cross += dc - ch->cross[k];
    ch->sum_dot += dd - ch->dot[k];
    ch->cross[k] = dc;
    ch->dot[k] = dd;
#else
    ch->sum_cross += (int64_t)cross - ch->cross[k];
    ch->sum_dot += (int64_t)dot - ch->dot[k];
    ch->cross[k] = cross;
    ch->dot[k] = dot;
#endif
    ch->cursor = k == N1_WINDOW-1 ? 0 : k + 1;
#endif
    ch->last_i = x;
    ch->last_q = y;
#ifdef N1_LEAN
    if (!ch->hold) {
        /* Bench slope 19/16 compensates the filter pulling the estimate
         * toward the center. Retain its exponent through the frame. */
        int32_t u = ch->sum_cross + (ch->sum_cross >> 3) + (ch->sum_cross >> 4);
        int32_t v = ch->sum_dot;
        unsigned shift = shift_for(u, v);
        ch->ref_cross = u >> shift;
        ch->ref_dot = v >> shift;
        ch->scale = shift + 15;
    } else {
        --ch->hold;
    }
    unsigned shift = shift_for(cross, dot);
    /* Keep phase error signed until the timing decision. Undo changes in
     * product scaling between adjacent samples. The net shift is 0..31. */
    int32_t soft = ((cross >> shift) * ch->ref_dot - (dot >> shift) * ch->ref_cross)
                 >> (ch->scale > shift ? ch->scale - shift : 0);
    if (soft>32767) soft=32767;
    if (soft< -32767) soft=-32767;
#ifdef N1_EQ
    /* Cancel residual pulse tails from the two adjacent symbols before
     * timing interpolation. Three samples approximate one symbol (2.604).
     * Delay the center by three, keeping both sides causal. The corrected
     * magnitude is <=40959, so the weighted sum below fits int32. */
    int32_t center = ch->delay[2];
    int32_t adjacent = ch->delay[5] + soft;
    ch->delay[5] = ch->delay[4];
    ch->delay[4] = ch->delay[3];
    ch->delay[3] = ch->delay[2];
    ch->delay[2] = ch->delay[1];
    ch->delay[1] = ch->delay[0];
    ch->delay[0] = (int16_t)soft;
    soft = center - (adjacent >> 3);
#endif
    int32_t last = ch->previous;
    ch->previous = soft;
#ifdef N1_EQ
    /* One symbol spans 2.604 decimated samples. Wait for the other
     * phases before delivering. A fresh opening needs eight further
     * decisions before it can overwrite the winning lane's raw bytes.
     * Preserve the first detection timestamp, even across a buffer. */
    if (ch->pending && !--ch->pending && ch->length) {
        ++ch->delivered;
        sink(user, c, ch->last_sample, ch->adaptive[ch->winner].raw, ch->length);
    }
#endif
    /* Schedule four staggered phases from a single accumulator. */
    unsigned ticks = ch->clock + 38400u;
    ch->clock = (uint16_t)(ticks >= 50000 ? ticks-50000 : ticks-25000);
    for (; ticks >= 25000; ticks -= 25000) {
        unsigned phase = ch->phase;
        ch->phase = (phase+1) & 3;
#else
    /* All carrier hypotheses share the same four symbol clocks. */
    for (unsigned phase = 0; phase < 4; ++phase) {
        uint16_t *clock = &ch->lane[phase].phase;
        *clock += 9600;
        if (*clock < 31250) continue;
        *clock -= 31250;
#endif
#ifdef N1_EQ
        n1_lane *lane = &ch->adaptive[phase];
        uint8_t *out = lane->raw;
        size_t bytes;
#else
        uint8_t payload[41];
        size_t bytes = 0;
        /* Advance every lane but check the CRC only until the first
         * success for this burst. No second payload copy on stack. */
        uint8_t *out = ch->delivered && samples - ch->last_sample <= 16
                     ? NULL : payload;
#ifndef N1_LEAN
        for (unsigned h = 0; h < 3; ++h) {
            size_t got = symbol(&ch->lane[phase+4*h], levels[h], out);
            if (got) {
                bytes = got;
                out = NULL;
            }
        }
#endif
#endif
#ifdef N1_LEAN
#ifndef N1_EQ
        n1_lane *lane = &ch->adaptive[phase];
#endif
        /* ticks-25000 is elapsed time since this crossing in units of
         * 1/38400 sample. Weights sum to 38400, so the sum fits int32. */
        unsigned elapsed = ticks-25000;
        unsigned level = soft * (int32_t)(38400-elapsed) + last * (int32_t)elapsed > 0;
        bytes = symbol(lane, level, out);
#ifdef N1_EQ
        /* Account for the equalizer delay. Lock while the 31-sample
         * estimate still covers balanced training, through the flag. */
        uint32_t training = lane->history & 0x3fff;
        if (lane->collecting || training == 0x1555 || training == 0x2aaa)
            ch->hold = lane->collecting ? 4 : 39;
#else
        uint32_t training = lane->history & 0x3ffff;
        if (lane->collecting || training == 0x15555 || training == 0x2aaaa)
            ch->hold = lane->collecting ? 4 : 27;
#endif
#elif !defined(N1_FIXED_ONLY)
        /* Freeze each estimate through the opening flag and frame.
         * Compensate channel filter pull toward zero with a bench-tuned
         * 9/8 slope. Divide both sums by 64 for product headroom. */
        n1_lane *l = &ch->adaptive[phase].lane;
        if (!l->collecting && !ch->adaptive[phase].hold) {
            int32_t u = (int32_t)((ch->sum_cross * 9) / 512);
            int32_t v = (int32_t)(ch->sum_dot / 64);
            unsigned shift = shift_for(u, v);
            ch->adaptive[phase].cross = u >> shift;
            ch->adaptive[phase].dot = v >> shift;
        }
        if (ch->adaptive[phase].hold) --ch->adaptive[phase].hold;
        unsigned shift = shift_for(cross, dot);
        unsigned level = (cross >> shift) * ch->adaptive[phase].dot >
                         (dot >> shift) * ch->adaptive[phase].cross;
        size_t got = symbol(l, level, out);
        if (!l->collecting && (l->history == 0x5555 || l->history == 0xaaaa))
            ch->adaptive[phase].hold = 10;
        if (got) bytes = got;
#endif
        if (bytes) {
#ifdef N1_EQ
            if (!ch->pending) {
                ch->last_sample = samples;
                ch->pending = 4;
                ch->winner = (uint8_t)phase;
                ch->length = (uint8_t)bytes;
            } else if (ch->length && (bytes != ch->length ||
                       memcmp(ch->adaptive[ch->winner].raw, lane->raw, bytes))) {
                ++ch->conflicts;
                ch->length = 0;
            }
#else
            ch->last_sample = samples;
            ++ch->delivered;
            sink(user, c, samples, payload, bytes);
#endif
        }
    }
}

#ifndef N1_LEAN
static inline void mix(n1_channel *ch, unsigned head, int32_t i, int32_t q,
                       const int16_t *coeff) {
    /* Q14 oscillator. One bit of headroom for FIR and phase products. */
    int32_t a = coeff[0], b = coeff[1];
    ch->i[head+33] = ch->i[head] = (int16_t)((i*a - q*b) / 32768);
    ch->q[head+33] = ch->q[head] = (int16_t)((q*a + i*b) / 32768);
}

#endif

#ifdef N1_LEAN
/* Retain three extra low bits for weak channels after separation.
 * Compare both components to +/-2^24 and apply the same exponent to
 * both. This is digital scaling only. It cannot undo ADC clipping. */
static inline void channel_sample(n1_receiver *rx, unsigned c, int32_t x, int32_t y,
                                  int32_t sign, n1_frame sink, void *user) {
    const int32_t limit = 1 << 24;
    unsigned shift = ((uint32_t)(x+limit) | (uint32_t)(y+limit)) < 2u*limit ? 13 : 16;
    int32_t round = 1 << (shift-1);
    demodulate(&rx->channel[c], sign*((x+round)>>shift), sign*((y+round)>>shift),
               rx->samples, c, sink, user);
}

#ifdef N1_THUMB
/* Cortex-M0+, little endian. Unroll a full aligned group. Advance the
 * input pointer in the load, sign extend each half and write both copies.
 * Early-clobber keeps all four destinations distinct from scratch/data. */
static inline __attribute__((always_inline)) void unpack5(
        n1_receiver *rx, unsigned head, const uint8_t *data, unsigned high) {
    int32_t *i = rx->i + head, *q = rx->q + head;
    int32_t word, temp;
#define FIVE(swap) __asm__ volatile ( \
    ".irp off,0,4,8,12,16\n" \
    "ldmia %[p]!, {%[w]}\n" swap \
    "sxth %[t], %[w]\n" \
    "asr %[w], %[w], #16\n" \
    "str %[t], [%[i], #\\off]\n" \
    "str %[t], [%[ii], #\\off]\n" \
    "str %[w], [%[q], #\\off]\n" \
    "str %[w], [%[qq], #\\off]\n" \
    ".endr\n" \
    : [p] "+&l"(data), [w] "=&l"(word), [t] "=&l"(temp) \
    : [i] "l"(i), [q] "l"(q), [ii] "l"(i+35), [qq] "l"(q+35) \
    : "memory", "cc")
    if (high) FIVE("");
    else FIVE("rev16 %[w], %[w]\n");
#undef FIVE
}
#endif

#ifdef N1_EQ
/* Hard clipping can put a CRC-valid copy of A into B. Inspect one raw
 * pair per group for either rail of a left-aligned 12-bit converter.
 * Once per 160 pairs invalidate weak candidates during sustained overload.
 * Use the 31-sample dot sums only as a coarse channel power comparison.
 * Count affected windows so the capture driver can report degraded input. */
static void check_overload(n1_receiver *rx, unsigned tail) {
    unsigned i = (unsigned)(rx->i[tail] + 32752);
    unsigned q = (unsigned)(rx->q[tail] + 32752);
    if (i >= 65504 || q >= 65504) ++rx->rails;
    if (++rx->observed < 32) return;
    if (rx->rails >= 8) {
        ++rx->overload_windows;
        for (unsigned c=0; c<2; ++c) {
            n1_channel *ch = &rx->channel[c];
            if (ch->sum_dot < (rx->channel[1-c].sum_dot >> 3)) {
                for (unsigned j=0; j<4; ++j) ch->adaptive[j].collecting = 0;
            }
        }
    }
    rx->observed = rx->rails = 0;
}
#endif

/* Both radio cuts can arrive unaligned. Decode from bytes in the input
 * loop so even the swapped path avoids staging a second sample block. */
static void consume(n1_receiver *rx, const uint8_t *data, size_t count, n1_frame sink,
                    void *user, unsigned high) {
    unsigned head = rx->head, osc = rx->oscillator, dec = rx->decimator;
    const unsigned low = 1-high;
    while (count) {
        /* Advance a partial or full five-pair group without a wrap test
         * per sample. The mirrored ring holds seven groups. */
        unsigned n = 5-dec;
        if (count < n) n = (unsigned)count;
        count -= n;
        rx->samples += n;
        dec += n;
#ifdef N1_THUMB
        if (n == 5 && !((uintptr_t)data & 3)) {
            unpack5(rx, head, data, high);
            data += 20;
            head += 5;
        } else
#endif
        do {
            int32_t i = (int16_t)(data[low] | (data[high]<<8));
            int32_t q = (int16_t)(data[low+2] | (data[high+2]<<8));
            data += 4;
            rx->i[head+35] = rx->i[head] = i;
            rx->q[head+35] = rx->q[head] = q;
            ++head;
        } while (--n);
        if (dec < 5) break;
        dec = 0;
#ifdef N1_EQ
        check_overload(rx, head-1);
#endif
        if (head == 35) head = 0;
        int32_t u[5], v[5];
        polyphase(rx->i+head+2, u);
        polyphase(rx->q+head+2, v);
        /* Pair equal real and opposite imaginary coefficients around
         * mixer index five. */
        int32_t sign = osc ? -1 : 1;
        osc ^= 1;
        int32_t ar = 5063*(u[0]-u[1])-13255*(u[2]+u[4])-16384*u[3];
        int32_t ai = 5063*(v[0]-v[1])-13255*(v[2]+v[4])-16384*v[3];
        int32_t br = 15582*(u[0]+u[1])+9630*(u[2]-u[4]);
        int32_t bi = 15582*(v[0]+v[1])+9630*(v[2]-v[4]);
        int32_t cr = 13255*(u[1]-u[0])+5063*(u[2]+u[4])-16384*u[3];
        int32_t ci = 13255*(v[1]-v[0])+5063*(v[2]+v[4])-16384*v[3];
        int32_t dr = 9630*(u[0]+u[1])-15582*(u[2]-u[4]);
        int32_t di = 9630*(v[0]+v[1])-15582*(v[2]-v[4]);
        channel_sample(rx, 0, ar-bi, ai+br, sign, sink, user);
        channel_sample(rx, 1, cr-di, ci+dr, sign, sink, user);
    }
    rx->decimator = (uint8_t)dec;
    rx->head = (uint8_t)head;
    rx->oscillator = (uint8_t)osc;
}

#else
void n1_feed(n1_receiver *rx, const int16_t *iq, size_t count, n1_frame sink, void *user) {
    unsigned head = rx->head, osc = rx->oscillator, dec = rx->decimator;
    for (size_t n = 0; n < count; ++n) {
        int32_t i = *iq++, q = *iq++;
        mix(&rx->channel[0], head, i, q, mixer[0][osc]);
        mix(&rx->channel[1], head, i, q, mixer[1][osc]);
        if (++osc == 10) osc = 0;
        if (++head == 33) head = 0;
        ++rx->samples;
        if (++dec == N1_DECIMATION) {
            dec = 0;
            for (unsigned c = 0; c < 2; ++c) {
                n1_channel *ch = &rx->channel[c];
                demodulate(ch, filtered(ch->i+head), filtered(ch->q+head),
                           rx->samples, c, sink, user);
            }
        }
    }
    rx->decimator = (uint8_t)dec;
    rx->head = (uint8_t)head;
    rx->oscillator = (uint8_t)osc;
}

#endif

#ifdef N1_LEAN
void n1_feed(n1_receiver *rx, const int16_t *iq, size_t count, n1_frame sink, void *user) {
    const uint16_t one = 1;
    if (count) consume(rx, (const uint8_t *)iq, count, sink, user, *(const uint8_t *)&one);
}
#endif

int n1_radio_buffer(n1_receiver *rx, unsigned cut, const uint8_t *data,
                    size_t bytes, n1_frame sink, void *user) {
    if ((cut != 1 && cut != 2) || !data || !bytes || bytes % 4 || !sink) {
        n1_reset(rx);
        return 0;
    }
#ifdef N1_LEAN
    consume(rx, data, bytes/4, sink, user, cut == 2);
#else
    const unsigned high = cut == 2;
    int16_t words[32];
    while (bytes) {
        size_t n = bytes < sizeof words ? bytes : sizeof words;
        for (size_t i = 0; i < n; i += 2) {
            int32_t w = data[i+1-high] | (data[i+high] << 8);
            words[i/2] = (int16_t)(w >= 32768 ? w - 65536 : w);
        }
        n1_feed(rx,words,n/4,sink,user);
        bytes -= n;
        data += n;
    }
#endif
    return 1;
}
