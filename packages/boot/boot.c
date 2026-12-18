#include "boot.h"
#include <string.h>

/* Little-endian bench format. Version increases strictly across both pages.
 * The last 16 bytes are programmed only after the body has been read back. */
typedef struct {
    uint32_t version, slot;
    uint8_t id[32];
    uint32_t crc, reserved, seal[4];
} record;
_Static_assert(sizeof(record) == 64, "selector layout");

static uint32_t checksum(const record *r) {
    const uint8_t *p = (const uint8_t *)r;
    uint32_t crc = UINT32_MAX;
    for (unsigned i = 0; i < 40; ++i) {
        crc ^= p[i];
        for (unsigned j = 0; j < 8; ++j)
            crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320u : 0);
    }
    return ~crc;
}

static bool valid(const record *r) {
    return r->slot < 2 && r->version && r->crc == checksum(r) &&
           !(r->seal[0] | r->seal[1] | r->seal[2] | r->seal[3]);
}

static bool commit(const bd_port *io, unsigned page, unsigned slot,
                   uint32_t version, const uint8_t *id) {
    record r = {.version = version, .slot = slot};
    memcpy(r.id, id, 32);
    r.crc = checksum(&r);
    return io->erase(page) && io->program(page, 0, &r, 48) &&
           !memcmp(io->map(page), &r, 48) &&
           io->program(page, 48, r.seal, 16) &&
           !memcmp(io->map(page), &r, sizeof r);
}

static bool geometry(const bd_port *io) {
    return io && io->unit && 16 % io->unit == 0 && io->capacity >= 64;
}

bool bd_factory(const bd_port *io) {
    if (!geometry(io)) return false;
    for (unsigned p = 2; p <= 3; ++p)
        for (unsigned i = 0; i < sizeof(record); ++i)
            if (io->map(p)[i] != 255) return false;
    uint8_t id[32];
    uint32_t version = io->authenticate(0, id);
    return version && commit(io, 2, 0, version, id);
}

int bd_reset(bd_boot *b, const bd_port *io) {
    memset(b, 0, sizeof *b);
    if (!geometry(io)) return -1;
    record best = {0};
    for (unsigned p = 2; p <= 3; ++p) {
        record r;
        memcpy(&r, io->map(p), sizeof r);
        if (!valid(&r)) continue;
        if (r.version == best.version) return -1;
        if (r.version > best.version) {
            best = r;
            b->page = p;
        }
    }
    if (!best.version || io->authenticate(best.slot, b->id) != best.version ||
        memcmp(best.id, b->id, 32)) return -1;
    b->io = io;
    b->version = best.version;
    b->slot = best.slot;
    return (int)b->slot;
}

bool bd_begin(bd_boot *b, uint32_t length) {
    if (!b->io || b->pending || !length || length > b->io->capacity ||
        length % b->io->unit) return false;
    b->length = b->next = 0;
    if (!b->io->erase(1-b->slot)) return false;
    b->length = length;
    return true;
}

bool bd_chunk(bd_boot *b, uint32_t offset, const uint8_t *data, uint32_t bytes) {
    if (!b->io || b->pending || !data || !bytes || offset > b->next ||
        bytes > b->length-offset || bytes % b->io->unit || offset % b->io->unit)
        return false;
    unsigned slot = 1-b->slot;
    if (offset < b->next)
        return bytes <= b->next-offset && !memcmp(b->io->map(slot)+offset, data, bytes);
    if (!b->io->program(slot, offset, data, bytes) ||
        memcmp(b->io->map(slot)+offset, data, bytes)) return false;
    b->next += bytes;
    return true;
}

int bd_trial(bd_boot *b) {
    if (!b->io || b->pending || !b->length || b->next != b->length) return -1;
    unsigned slot = 1-b->slot;
    uint8_t id[32];
    uint32_t version = b->io->authenticate(slot, b->trial_id);
    if (version <= b->version || b->io->authenticate(b->slot, id) != b->version ||
        memcmp(id, b->id, 32) || !b->io->authorize(b->id, b->trial_id)) return -1;
    b->trial_version = version;
    b->pending = true;
    return (int)slot;
}

bool bd_confirm(bd_boot *b) {
    uint8_t id[32];
    if (!b->pending || b->io->authenticate(1-b->slot, id) != b->trial_version ||
        memcmp(id, b->trial_id, 32) || !b->io->healthy(id)) return false;
    const bd_port *io = b->io;
    b->pending = false;
    b->io = 0; /* require reset and re-selection after any commit attempt */
    return commit(io, 5-b->page, 1-b->slot, b->trial_version, id);
}

uint32_t bd_state_bytes(void) { return sizeof(bd_boot); }
