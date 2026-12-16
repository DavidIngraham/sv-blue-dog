#include "link.h"

static void put32(uint8_t *p, uint32_t x) {
    for (unsigned i = 0; i < 4; ++i) p[i] = (uint8_t)(x >> (8*i));
}

static uint32_t get32(const uint8_t *p) {
    uint32_t x = 0;
    for (unsigned i = 0; i < 4; ++i) x |= (uint32_t)p[i] << (8*i);
    return x;
}

/* CRC-16/CCITT-FALSE over the unescaped header and data. */
static uint16_t check(const uint8_t *p, size_t size) {
    uint16_t crc = 0xffff;
    while (size--) {
        crc ^= (uint16_t)*p++ << 8;
        for (unsigned k = 0; k < 8; ++k)
            crc = (uint16_t)((crc << 1) ^ (crc & 0x8000 ? 0x1021 : 0));
    }
    return crc;
}

static bool shape(const n1_record *r) {
    if (r->channel == N1_HEALTH) return r->length == 0;
    if (r->channel > 1 || !r->payload || (r->length != 21 && r->length != 39)) return false;
    unsigned type = r->payload[0] >> 2;
    return r->length == 39 ? type == 19 : ((type >= 1 && type <= 3) || type == 18);
}

size_t n1_encode(uint8_t *dst, const n1_record *r) {
    if (!shape(r)) return 0;
    dst[0] = 1;
    dst[1] = r->channel;
    dst[2] = r->faults;
    put32(dst + 3, r->epoch);
    put32(dst + 7, r->sequence);
    put32(dst + 11, r->sample);
    for (size_t i = 0; i < r->length; ++i) dst[15+i] = r->payload[i];
    size_t n = 15 + r->length;
    uint16_t crc = check(dst, n);
    dst[n] = (uint8_t)crc;
    dst[n+1] = (uint8_t)(crc >> 8);
    return n + 2;
}

bool n1_decode(n1_record *out, const uint8_t *src, size_t size) {
    if (size < 17 || size > N1_MAX_RECORD || src[0] != 1) return false;
    if (check(src,size-2) != (src[size-2] | (src[size-1] << 8))) return false;
    n1_record r = {get32(src+3),get32(src+7),get32(src+11),src[1],src[2],src+15,size-17};
    if (!shape(&r)) return false;
    *out = r;
    return true;
}

size_t n1_write(uint8_t *dst, const n1_record *r) {
    uint8_t raw[N1_MAX_RECORD];
    size_t length = n1_encode(raw,r);
    if (!length) return 0;
    size_t n = 0;
    dst[n++] = 0x7e;
    for (size_t i = 0; i < length; ++i) {
        if (raw[i] == 0x7e || raw[i] == 0x7d) {
            dst[n++] = 0x7d;
            dst[n++] = raw[i] ^ 0x20;
        } else dst[n++] = raw[i];
    }
    dst[n++] = 0x7e;
    return n;
}

int n1_push(n1_reader *reader, uint8_t byte, n1_record *out) {
    if (byte == 0x7e) {
        int status = 0;
        if (reader->escaped) status = -1;
        else if (reader->count)
            status = n1_decode(out,reader->bytes,reader->count) ? 1 : -1;
        reader->count = 0;
        reader->started = true;
        reader->escaped = false;
        return status;
    }
    if (!reader->started) return 0;
    if (reader->count == N1_MAX_RECORD ||
        (reader->escaped && byte != 0x5d && byte != 0x5e)) {
        *reader = (n1_reader){0};
        return -1;
    }
    if (reader->escaped) {
        byte ^= 0x20;
        reader->escaped = false;
    } else if (byte == 0x7d) {
        reader->escaped = true;
        return 0;
    }
    reader->bytes[reader->count++] = byte;
    return 0;
}

static uint32_t field(const uint8_t *p, unsigned start, unsigned count) {
    uint32_t value = 0;
    for (unsigned i = start; i < start + count; ++i)
        value = (value << 1) | ((p[i/8] >> (7 - i%8)) & 1);
    return value;
}

static int32_t coordinate(const uint8_t *p, unsigned start, unsigned count) {
    int32_t value = (int32_t)field(p,start,count);
    return value & (1 << (count-1)) ? value - (1 << count) : value;
}

bool n1_read_position(n1_position *out, const n1_record *r) {
    if (!shape(r) || r->channel == N1_HEALTH) return false;
    const uint8_t *p = r->payload;
    n1_position v = {0};
    v.type = p[0] >> 2;
    v.mmsi = field(p,8,30);
    unsigned s = v.type <= 3 ? 50 : 46;
    v.speed = (uint16_t)field(p,s,10);
    v.longitude = coordinate(p,s+11,28);
    v.latitude = coordinate(p,s+39,27);
    v.course = (uint16_t)field(p,s+66,12);
    v.heading = (uint16_t)field(p,s+78,9);
    v.second = (uint8_t)field(p,s+87,6);
    v.speed_known = v.speed != 1023;
    v.heading_known = v.heading != 511;
    v.course_known = v.course != 3600;
    bool lon = v.longitude != 181*600000, lat = v.latitude != 91*600000;
    v.position_known = lon && lat;
    if (!v.mmsi || v.mmsi > 999999999 || v.course > 3600 ||
        (v.heading_known && v.heading > 359) ||
        (lon && (v.longitude < -180*600000 || v.longitude > 180*600000)) ||
        (lat && (v.latitude < -90*600000 || v.latitude > 90*600000))) return false;
    *out = v;
    return true;
}

bool n1_accept(n1_link *link, const n1_record *r, bool clock_valid, bool fresh) {
    if (!r || !clock_valid || r->faults || !shape(r)) {
        *link = (n1_link){0};
        return false;
    }
    if (!link->synchronized || r->epoch != link->epoch || r->sequence != link->sequence + 1u) {
        *link = (n1_link){r->epoch,r->sequence,r->channel == N1_HEALTH,false};
        return false;
    }
    link->sequence = r->sequence;
    if (r->channel == N1_HEALTH || !fresh) return false;
    n1_position v;
    if (!n1_read_position(&v,r) || !v.position_known) return false;
    link->available = true;
    return true;
}
