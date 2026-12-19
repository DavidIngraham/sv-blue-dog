#include "wind.h"
#include <assert.h>
#include <string.h>

static capture raw;
static observation out;
static reference ref;

/* The entire frame is a transaction, including the calibration modes. */
int main(void) {
    sequence s;
    assert(checksum("123456789",9)==0xcbf43926);
    for (unsigned i=0;i<4;i++) {
        assert(receiver(i,0,0)==(i^1));
        assert(receiver(i,1,0)==(i^3));
        assert(receiver(i,0,1)==receiver(i,1,0));
    }
    begin(&s,2,4);
    assert(!complete(&s,4,0,1024,0));
    begin(&s,0,4);
    assert(!complete(&s,4,1,1024,0));
    assert(!complete(&s,4,0,1024,0));
    begin(&s,0,5);
    assert(!complete(&s,4,0,1024,0));
    begin(&s,0,5);
    assert(!complete(&s,5,0,1023,0));
    begin(&s,0,5);
    assert(!complete(&s,5,0,1024,1));
    begin(&s,0,5);
    for (int i=0;i<4;i++) {
        evaluate(&ref,&raw,&s,BLANK,&out);
        assert(out.status==BAD_FRAME);
        assert(complete(&s,5,i,1024,0));
        for (int j=0;j<SAMPLES;++j) raw.pair[i][j]=0x08000800;
    }
    evaluate(&ref,&raw,&s,MEASURE,&out);
    assert(out.status==BAD_FRAME);
    evaluate(&ref,&raw,&s,BLANK,&out);
    assert(out.status==DIAGNOSTIC && ref.stage==1);
    evaluate(&ref,&raw,&s,STILL,&out);
    assert(out.status==WEAK && ref.stage==1);
    raw.pair[3][1023]=0x0ffb0800;
    evaluate(&ref,&raw,&s,BLANK,&out);
    assert(out.status==CLIPPED && ref.stage==0);
    raw.pair[3][1023]=0x08001000;
    evaluate(&ref,&raw,&s,BLANK,&out);
    assert(out.status==BAD_FRAME);
    assert(!complete(&s,5,3,1024,0));
    return 0;
}
