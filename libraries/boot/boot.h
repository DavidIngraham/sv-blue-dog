#ifndef BLUE_DOG_BOOT_H
#define BLUE_DOG_BOOT_H
#include <stdint.h>
#include <stdbool.h>

/* Trusted platform adapter. Logical regions 0/1 are independent image slots,
 * 2/3 are independent selector pages. map returns a stable read-only mapping.
 * program must read back before returning true. A failed mutation requires reset.
 * authenticate verifies signed bytes, extent, target, role and slot before
 * returning a nonzero version and the 32-byte signed artifact identity. */
typedef struct {
    const uint8_t *(*map)(unsigned region);
    bool (*erase)(unsigned region);
    bool (*program)(unsigned region, uint32_t offset, const void *data, uint32_t bytes);
    uint32_t (*authenticate)(unsigned slot, uint8_t id[32]);
    /* Check signed grant, baseline, local guards and expiry. Consume once
     * and arm independent reset before success. Reject unknown evidence. */
    bool (*authorize)(const uint8_t baseline[32], const uint8_t candidate[32]);
    bool (*healthy)(const uint8_t candidate[32]);
    uint32_t capacity, unit;
} bd_port;

typedef struct {
    const bd_port *io;
    uint32_t version, next, length, trial_version;
    unsigned slot, page;
    uint8_t id[32], trial_id[32];
    bool pending;
} bd_boot;

/* Opaque context size in bytes for foreign host adapters. */
uint32_t bd_state_bytes(void);

/* Factory only. Start with both selectors erased and signed slot zero. */
bool bd_factory(const bd_port *io);
/* Every reset discards any trial. Returns confirmed slot or -1 (stay in recovery). */
int bd_reset(bd_boot *b, const bd_port *io);
/* Start a new inactive-slot download. Chunks are contiguous and unit aligned.
 * Exact retries are accepted. A reset requires a fresh download. */
bool bd_begin(bd_boot *b, uint32_t length);
bool bd_chunk(bd_boot *b, uint32_t offset, const uint8_t *data, uint32_t bytes);
/* Return slot to enter immediately in this boot, or -1. Confirmation must
 * execute in the trusted supervisor, before the independent trial deadline. */
int bd_trial(bd_boot *b);
bool bd_confirm(bd_boot *b);
#endif
