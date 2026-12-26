/* Native unit checks for status, field order, escaping and fault recovery. */
#include "link.h"
#include <assert.h>
#include <string.h>

static const uint8_t known[] = {0x4,0x1d,0x6f,0x34,0x54,0x0,0x6,0x55,0xcf,0x3d,0x50,0x19,0xf0,0xa0,0xd,0xf9,0xb0,0xf6,0x0,0x0,0x0};
static const uint8_t missing[] = {0x4c,0x1d,0x6f,0x34,0x54,0x3,0xff,0x33,0xc8,0xd6,0x3,0x41,0x21,0x40,0xe1,0xf,0xff,0xe0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0,0x0};

int main(void) {
    n1_position p;
    n1_record r = {0x7d7e,0,0,0,0,known,sizeof known}, parsed;
    assert(n1_read_position(&p,&r));
    assert(p.mmsi == 123456789 && p.type == 1 && p.second == 59);
    assert(p.position_known && p.longitude == -73500000 && p.latitude == 27200000);
    assert(p.speed_known && p.speed == 101 && p.course_known && p.course == 3577);
    assert(p.heading_known && p.heading == 353);
    n1_record unknown = {1,3,1,1,0,missing,sizeof missing};
    assert(n1_read_position(&p,&unknown));
    assert(!p.position_known && !p.course_known && !p.speed_known && !p.heading_known);
    assert(p.second == 63 && p.type == 19);
    uint8_t bytes[N1_MAX_WIRE];
    n1_reader reader = {0};
    size_t n = n1_write(bytes,&r);
    assert(n >= sizeof known + 21 && n <= sizeof bytes);
    for (size_t i = 0; i < n; ++i)
        assert(n1_push(&reader,bytes[i],&parsed) == (i+1 == n));
    assert(parsed.epoch == r.epoch && !memcmp(parsed.payload,known,sizeof known));
    n = n1_encode(bytes,&unknown);
    assert(n == N1_MAX_RECORD && n1_decode(&parsed,bytes,n));
    for (size_t i = 0; i < n; ++i) {
        assert(!n1_decode(&parsed,bytes,i));
        bytes[i] ^= 1;
        assert(!n1_decode(&parsed,bytes,n));
        bytes[i] ^= 1;
    }
    assert(!n1_push(&reader,0x7d,&parsed));
    assert(n1_push(&reader,0x7e,&parsed) < 0);
    for (unsigned i = 0; i < N1_MAX_RECORD; ++i) assert(!n1_push(&reader,0,&parsed));
    assert(n1_push(&reader,0,&parsed) < 0);

    n1_link link = {0};
    n1_record health = {r.epoch,UINT32_MAX,0,N1_HEALTH,0,NULL,0};
    assert(!n1_accept(&link,&r,true,true));
    assert(!n1_accept(&link,&health,true,false) && !link.available);
    assert(n1_accept(&link,&r,true,true) && link.available);
    assert(!n1_accept(&link,&r,true,true) && !link.available);
    health.sequence = 2;
    assert(!n1_accept(&link,&health,true,false));
    r.sequence = 3;
    assert(!n1_accept(&link,&r,true,false) && !link.available);
    r.sequence = 4;
    assert(n1_accept(&link,&r,true,true));
    r.sequence = 6;
    assert(!n1_accept(&link,&r,true,true) && !link.available);
    assert(!n1_accept(&link,&health,true,false));
    r.sequence = 3;
    r.epoch++;
    assert(!n1_accept(&link,&r,true,true) && !link.available);
    assert(!n1_accept(&link,&health,true,false));
    assert(!n1_accept(&link,&r,false,true) && !link.synchronized);
    health.faults = N1_QUEUE_LOSS | N1_SAMPLE_GAP;
    assert(!n1_accept(&link,&health,true,false) && !link.synchronized);
    assert(!n1_accept(&link,NULL,false,false) && !link.available);
    return 0;
}
