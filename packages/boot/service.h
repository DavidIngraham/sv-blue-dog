#ifndef BD_SERVICE_H
#define BD_SERVICE_H
#include "boot.h"

/* Single trusted supervisor instance. Inputs must live for the whole boot.
 * context is SHA-256 of exact installation identity. epoch must never repeat.
 * Time uses the same absolute ticks as the signed expiry. The board validates
 * its write protection and partition layout before permitting maintenance.
 * arm must start an independent reset by deadline, with no trial refresh.
 * observe must check the running identity, service and self-test for this boot. */
typedef struct {
    uint8_t context[32], release[32], authority[32];
    uint64_t epoch, trial_ticks;
    uint64_t (*now)(void);
    bool (*maintenance)(void);
    bool (*arm)(uint64_t deadline);
    bool (*observe)(const uint8_t id[32], uint64_t epoch);
} bd_supervisor;

enum { BD_REQUEST = 176, BD_REPLY = 48 };
/* Platform supplies only storage callbacks and geometry. Boot selection is
 * authenticated before any service command can touch flash. */
int bd_open(const bd_port *storage, const bd_supervisor *supervisor);
/* Process one bounded frame. Return trial slot for immediate local handoff,
 * otherwise -1. No wire command can confirm or provision an image. */
int bd_request(const uint8_t req[BD_REQUEST], uint8_t reply[BD_REPLY]);
bool bd_local_confirm(void);
/* Board adapter. Supply an initialized UART handle and a finite timeout.
 * A negative result never grants permission to enter a trial. */
/* The board must attest independent protection and disjoint storage,
 * including PS1 journal, before the port can expose a writable region. */
typedef bool (*bd_layout_check)(uintptr_t base, uint32_t protected_bytes,
                                const uint32_t offsets[4], uint32_t slot_size);
int bd_stm32_open(const bd_supervisor *supervisor, bd_layout_check check);
/* Board helpers. Begin the watchdog only once with an approved reload.
 * Return zero instead of a vector if the selected artifact is invalid. */
bool bd_stm32_watchdog(uint32_t reload);
uintptr_t bd_stm32_vector(void);
int bd_verified_slot(void);
int bd_stm32_poll(void *uart, uint32_t timeout_ms);
#endif
