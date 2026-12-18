#include "service.h"
#include "monocypher-ed25519.h"
#include "mbedtls/sha256.h"
#include <string.h>

static bd_boot boot;
static bd_port port;
static const bd_supervisor *local;
static uint8_t offered[32], grant[64];
static uint64_t expiry, deadline;
static bool armed, failed;

static uint32_t read32(const uint8_t *p) {
    return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}

static uint32_t crc(const uint8_t *data, unsigned n) {
    uint32_t c = UINT32_MAX;
    for (unsigned i=0; i<n; ++i) {
        c ^= data[i];
        for (unsigned j=0; j<8; ++j) c = (c>>1) ^ ((c&1) ? 0xedb88320u : 0);
    }
    return ~c;
}

/* Verify the exact BD01 extent including signed padding before using version.
 * SHA-256 and Ed25519 use the same byte representation as host.image. */
static uint32_t authenticate(unsigned slot, uint8_t id[32]) {
    const uint8_t *p = port.map(slot);
    uint32_t size = read32(p+12);
    if (memcmp(p,"BD01",4) || read32(p+4)!=slot || !size ||
        size > port.capacity-192 || memcmp(p+20,local->context,32)) return 0;
    uint32_t end = 128 + ((size+15) & ~15u);
    uint8_t hash[32];
    if (mbedtls_sha256(p+128,size,hash,0) || memcmp(hash,p+84,32) ||
        crypto_ed25519_check(p+end,local->release,p,end) ||
        mbedtls_sha256(p,end+64,id,0)) return 0;
    return read32(p+8);
}

static bool authorize(const uint8_t old[32], const uint8_t candidate[32]) {
    const uint8_t *p = port.map(1-boot.slot);
    if (armed || memcmp(candidate,offered,32) || memcmp(old,p+52,32) ||
        boot.length != 192 + ((read32(p+12)+15)&~15u)) return false;
    uint8_t msg[122];
    memcpy(msg,"BD-GRANT-1",10);
    memcpy(msg+10,local->context,32);
    memcpy(msg+42,old,32);
    memcpy(msg+74,candidate,32);
    memcpy(msg+106,&local->epoch,8);
    memcpy(msg+114,&expiry,8);
    if (crypto_ed25519_check(grant,local->authority,msg,sizeof msg) ||
        !local->maintenance()) return false;
    uint64_t now = local->now();
    if (now >= expiry) return false;
    deadline = expiry-now < local->trial_ticks ? expiry : now+local->trial_ticks;
    armed = true; /* Even a failed arm requires a fresh reset. */
    return local->arm(deadline) && local->now() < deadline;
}

static bool healthy(const uint8_t candidate[32]) {
    return armed && local->observe(candidate,local->epoch) && local->now() < deadline;
}

int bd_open(const bd_port *storage, const bd_supervisor *supervisor) {
    failed = true;
    static const uint8_t zero[32] = {0};
    if (!storage || !supervisor || !storage->map || !storage->program ||
        !storage->erase || storage->capacity < 208 || storage->capacity%16 ||
        !supervisor->epoch || !supervisor->trial_ticks || !supervisor->now ||
        !supervisor->maintenance || !supervisor->arm || !supervisor->observe ||
        !memcmp(supervisor->release,zero,32) || !memcmp(supervisor->authority,zero,32) ||
        !memcmp(supervisor->release,supervisor->authority,32)) return -1;
    port = *storage;
    port.authenticate = authenticate;
    port.authorize = authorize;
    port.healthy = healthy;
    local = supervisor;
    armed = false;
    memset(offered,0,sizeof offered);
    int slot = bd_reset(&boot,&port);
    failed = slot < 0;
    return slot;
}

bool bd_local_confirm(void) {
    if (failed || !boot.pending) return false;
    bool ok = bd_confirm(&boot);
    if (!boot.io) failed = true;
    return ok;
}

int bd_request(const uint8_t req[BD_REQUEST], uint8_t reply[BD_REPLY]) {
    int trial = -1;
    bool ok = false;
    unsigned op = req[4], n = req[5];
    uint32_t offset = read32(req+8);
    if (!failed && !armed && !memcmp(req,"BDU1",4) && !req[6] && !req[7] &&
        crc(req,172)==read32(req+172) && n<=128 && local->maintenance()) {
        if (op==1 && !n && offset>=208 && offset%16==0 && offset<=port.capacity) {
            ok = bd_begin(&boot,offset);
            if (ok) memcpy(offered,req+12,32);
            else failed = true;
        } else if (boot.length && !memcmp(offered,req+12,32)) {
            if (op==2 && n && !(n%16) && !(offset%16) && offset<=boot.next &&
                n<=boot.length-offset) {
                ok = bd_chunk(&boot,offset,req+44,n);
                if (!ok && offset==boot.next) failed = true;
            } else if (op==3 && n==72 && offset==boot.length) {
                memcpy(&expiry,req+44,8);
                memcpy(grant,req+52,64);
                trial = bd_trial(&boot);
                ok = trial>=0;
            }
        }
    }
    memset(reply,0,BD_REPLY);
    memcpy(reply,"BDA1",4);
    reply[4] = (uint8_t)op;
    reply[5] = ok;
    if (!failed) {
        reply[6] = (uint8_t)boot.slot;
        memcpy(reply+8,&boot.next,4);
        memcpy(reply+12,offered,32);
    }
    uint32_t check = crc(reply,44);
    memcpy(reply+44,&check,4);
    return trial;
}

int bd_verified_slot(void) {
    uint8_t id[32];
    if (failed || !boot.io || (armed && !boot.pending)) return -1;
    unsigned slot = boot.pending ? 1-boot.slot : boot.slot;
    uint32_t expected = boot.pending ? boot.trial_version : boot.version;
    if (authenticate(slot,id)!=expected ||
        memcmp(id,boot.pending ? boot.trial_id : boot.id,32) ||
        (boot.pending && local->now()>=deadline)) return -1;
    return (int)slot;
}
