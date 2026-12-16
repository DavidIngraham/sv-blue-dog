#include "receiver.h"
#include <string.h>

/* Q14 oscillator with ten phases. Filter follows reviews/ais_rf/single.py
 * taps(33), Kaiser beta 8, 6200 Hz cutoff, symmetric Q15 coefficients. */
static const int16_t mixer[2][10][2] = {
    {{16384,0},{13255,9630},{5063,15582},{-5063,15582},{-13255,9630},
     {-16384,0},{-13255,-9630},{-5063,-15582},{5063,-15582},{13255,-9630}},
    {{16384,0},{-5063,-15582},{-13255,9630},{13255,9630},{5063,-15582},
     {-16384,0},{5063,15582},{13255,-9630},{-13255,-9630},{-5063,15582}}
};
static const int16_t taps[] = {-2,-7,-18,-32,-43,-38,6,113,311,617,1033,1537,2089,2625,3076,3377,3482};

void n1_reset(n1_receiver *rx) {
    memset(rx, 0, sizeof *rx);
    for (unsigned c = 0; c < 2; ++c)
        for (unsigned j = 0; j < 12; ++j)
            rx->channel[c].lane[j].phase = (j % 4) * 31250u / 4u;
}

static int16_t filtered(const int16_t *v) {
    int32_t sum = taps[16] * v[16];
    for (unsigned k = 0; k < 16; ++k)
        sum += taps[k] * (v[k] + v[32-k]);
    return (int16_t)(sum / 32768);
}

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

static size_t symbol(n1_lane *l, unsigned level, uint8_t *out) {
    unsigned bit = level == l->last;
    l->last = (uint8_t)level;
    l->history = (uint16_t)((l->history << 1) | bit);
    if (l->collecting) {
        if (l->bits % 8 == 0) l->raw[l->bits / 8] = 0;
        l->raw[l->bits / 8] |= (uint8_t)(bit << (l->bits % 8));
        ++l->bits;
        if ((l->history & 255) == 0x7e) {
            l->collecting = 0;
            if (l->bits >= 192) return unpack(l, out);
        } else if (l->bits == sizeof l->raw * 8 || (l->history & 127) == 127) {
            l->collecting = 0;
        }
    }
    if (l->history == 0x557e || l->history == 0xaa7e) {
        l->collecting = 1;
        l->bits = 0;
    }
    return 0;
}

void n1_feed(n1_receiver *rx, const int16_t *iq, size_t count, n1_frame sink, void *user) {
    for (size_t n = 0; n < count; ++n) {
        int32_t i = *iq++, q = *iq++;
        unsigned head = rx->head;
        rx->head = head == 32 ? 0 : head + 1;
        ++rx->samples;
        for (unsigned c = 0; c < 2; ++c) {
            n1_channel *ch = &rx->channel[c];
            /* +12.5 and -37.5 kHz mixing. One bit of headroom bounds
             * both the FIR accumulator and the phase discriminator. */
            int32_t a = mixer[c][rx->oscillator][0], b = mixer[c][rx->oscillator][1];
            ch->i[head+33] = ch->i[head] = (int16_t)((i*a - q*b) / 32768);
            ch->q[head+33] = ch->q[head] = (int16_t)((q*a + i*b) / 32768);
            if (rx->samples % 4) continue;
            int16_t x = filtered(ch->i + rx->head), y = filtered(ch->q + rx->head);
            /* Try three residual carrier offsets with four timing phases
             * each. tan(2*pi*388/31250) is about 5/64. Shift the dot product
             * first to preserve signed accumulator headroom. */
            int32_t cross = y * ch->last_i - x * ch->last_q;
            int32_t bias = ((x * ch->last_i + y * ch->last_q) / 64) * 5;
            unsigned levels[3] = {cross > 0, cross > bias, cross > -bias};
            ch->last_i = x;
            ch->last_q = y;
            for (unsigned j = 0; j < 12; ++j) {
                n1_lane *l = &ch->lane[j];
                l->phase += 9600;
                if (l->phase < 31250) continue;
                l->phase -= 31250;
                uint8_t payload[41];
                size_t bytes = symbol(l, levels[j/4], payload);
                if (bytes && (!ch->delivered || rx->samples - ch->last_sample > 16)) {
                    ch->last_sample = rx->samples;
                    ++ch->delivered;
                    sink(user, c, rx->samples, payload, bytes);
                }
            }
        }
        if (++rx->oscillator == 10) rx->oscillator = 0;
    }
}

int n1_radio_buffer(n1_receiver *rx, unsigned cut, const uint8_t *data,
                    size_t bytes, n1_frame sink, void *user) {
    if ((cut != 1 && cut != 2) || !data || !bytes || bytes % 4 || !sink) {
        n1_reset(rx);
        return 0;
    }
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
    return 1;
}
