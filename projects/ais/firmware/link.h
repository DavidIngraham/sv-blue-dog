#ifndef BLUE_DOG_N1_LINK_H
#define BLUE_DOG_N1_LINK_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Proposed bench protocol. The serial driver frames each encoded record with
 * 0x7e on both sides and escapes 0x7e/0x7d as 0x7d followed by byte XOR 0x20.
 * Decode only complete unescaped records. Overflow or partial loss must
 * invalidate continuity. All multibyte header fields are little-endian. */
enum { N1_HEALTH = 2, N1_MAX_RECORD = 56 };
enum { N1_SAMPLE_GAP=1, N1_QUEUE_LOSS=2, N1_CLOCK_LOSS=4, N1_RADIO_FAULT=8 };
typedef struct {
    uint32_t epoch, sequence, sample;
    uint8_t channel, faults;
    const uint8_t *payload;
    size_t length;
} n1_record;

/* Return byte count or zero for invalid input. Destination holds 56 bytes. */
size_t n1_encode(uint8_t *dst, const n1_record *record);
/* On success payload borrows the input until that buffer is reused. */
bool n1_decode(n1_record *out, const uint8_t *src, size_t size);

enum { N1_MAX_WIRE = 2*N1_MAX_RECORD+2 };
typedef struct {
    uint8_t bytes[N1_MAX_RECORD];
    size_t count;
    bool started, escaped;
} n1_reader;
/* Encode into N1_MAX_WIRE bytes. Zero means no valid record. */
size_t n1_write(uint8_t *dst, const n1_record *record);
/* Zero-initialize the reader. Consume one byte. 1 = record borrowing reader
 * storage, 0 = incomplete, -1 = framing or CRC fault, invalidate link now. */
int n1_push(n1_reader *reader, uint8_t byte, n1_record *out);

/* Preserve AIS integer units and special values. Coordinates in 1/600000 deg,
 * speed in tenths of a knot, course in tenths of a degree, heading in degrees.
 * second 60..63 carries source status, not a clock reading. */
typedef struct {
    uint32_t mmsi;
    int32_t longitude, latitude;
    uint16_t speed, course, heading;
    uint8_t type, second;
    bool position_known, speed_known, course_known, heading_known;
} n1_position;

/* Parse a validated report. Reject reserved numeric fields. No age or
 * association decision is implied by successful decoding. */
bool n1_read_position(n1_position *out, const n1_record *record);

/* Zero-initialize at host start. Clear on local timeout or serial failure.
 * The host supplies clock validity and freshness after time mapping, age,
 * duplicate and ordering checks. A heartbeat alone cannot restore service. */
typedef struct {
    uint32_t epoch, sequence;
    bool synchronized, available;
} n1_link;

/* Consume one complete record. Return true only for an accepted new report.
 * Pass NULL on any framing, integrity, timeout or local queue error. */
bool n1_accept(n1_link *link, const n1_record *record, bool clock_valid, bool fresh);
#endif
