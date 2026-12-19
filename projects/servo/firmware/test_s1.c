/* Host regression for the actual ISR control kernel, no simulated registers. */
#include "s1.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

static s1_frame nominal(void) {
    return (s1_frame){.valid=true,.permit=true,.clear_n=true,.enabled=true,
        .arm=true,.vm=S1_MAX_V,.ntc_c=25,.cos_e=1,.request_a=2};
}

static void release(s1_state *s) {
    s1_pwm out;
    assert(!s1_step(s, &(s1_frame){0}, &out) && !out.drive);
}

static void fault(s1_frame f, enum s1_fault expected) {
    s1_state s = {0};
    s1_pwm pwm;
    release(&s);
    assert(!s1_step(&s,&f,&pwm) && s.fault==expected);
    assert(!pwm.drive && !pwm.ticks[0] && !pwm.ticks[1] && !pwm.ticks[2]);
    f = nominal();
    assert(!s1_step(&s,&f,&pwm) && s.fault==expected);
    release(&s);
    assert(s1_step(&s,&f,&pwm));
}

int main(void) {
    s1_frame f = nominal();
    s1_pwm p;
    s1_state s = {0};
    assert(!s1_step(&s,&f,&p));
    release(&s);
    f.cycle = UINT32_MAX;
    assert(s1_step(&s,&f,&p));
    f.cycle++;
    assert(s1_step(&s,&f,&p));
    assert(!s1_step(&s,&f,&p) && s.fault==S1_FRAME);
    assert(!s1_step(&s,NULL,&p));
    f=nominal(); f.vm=nextafterf(S1_MAX_V,100); fault(f,S1_BUS);
    f=nominal(); f.vm=nextafterf(S1_MIN_V,0); fault(f,S1_BUS);
    f=nominal(); f.vm=NAN; fault(f,S1_BUS);
    f=nominal(); f.valid=false; fault(f,S1_FRAME);
    f=nominal(); f.iu=NAN; fault(f,S1_FRAME);
    f=nominal(); f.cos_e=0; fault(f,S1_FRAME);
    f=nominal(); f.request_a=INFINITY; fault(f,S1_FRAME);
    f=nominal(); f.clear_n=false; f.vm=19; fault(f,S1_INTERLOCK);
    f=nominal(); f.enabled=false; fault(f,S1_INTERLOCK);
    f=nominal(); f.permit=false; fault(f,S1_INTERLOCK);
    f=nominal(); f.ntc_c=S1_STOP_C; fault(f,S1_THERMAL);
    f=nominal(); f.ntc_c=NAN; fault(f,S1_THERMAL);
    f=nominal(); f.rpm=-S1_RPM-1; fault(f,S1_SPEED);
    f=nominal(); f.iu=-S1_PEAK_A; fault(f,S1_PEAK);
    f=nominal(); f.iu=f.iv=S1_PEAK_A/2; fault(f,S1_PEAK);
    f=nominal(); f.iu=S1_SAMPLE_A; f.iv=-f.iu/2; fault(f,S1_TRACK);
    f=nominal(); f.ntc_c=55; release(&s);
    assert(s1_step(&s,&f,&p) && fabsf(p.target_a-S1_CMD_A/2)<1e-5f);

    unsigned cases=0;
    f=nominal();
    for (int v=100;v<=168;v++) for (int j=0;j<720;j++) for(int sign=-1;sign<=1;sign+=2) {
        f.vm=v/10.0f; f.cos_e=cosf(j*0.00872664626f); f.sin_e=sinf(j*0.00872664626f);
        f.rpm=sign*S1_RPM; f.request_a=sign*10;
        f.iu=sign*0.22f; f.iv=-sign*0.31f;
        release(&s);
        assert(s1_step(&s,&f,&p) && p.target_a==sign*S1_CMD_A);
        double mean=(p.ticks[0]+p.ticks[1]+p.ticks[2])/3.0, mag=0;
        for(int k=0;k<3;k++) {
            assert(p.ticks[k]<=S1_DUTY*S1_ARR);
            double z=(p.ticks[k]-mean)*f.vm/S1_ARR;
            mag+=2*z*z;
        }
        assert(sqrt(mag)<=S1_LIMIT_V && sqrt(mag)<=S1_DUTY*f.vm+1e-5);
        cases++;
    }
    /* Steady stall: exact RL solution for the averaged, quantized PWM. */
    s=(s1_state){0}; release(&s); f=nominal();
    double decay=exp(-S1_R/(S1_H*S1_HZ));
    for (unsigned j=0;j<500;j++) {
        f.cycle=j;
        f.request_a=j<250 ? 1 : -1;
        assert(s1_step(&s,&f,&p));
        double mean=(p.ticks[0]+p.ticks[1]+p.ticks[2])/3.0;
        f.iu=decay*f.iu+(1-decay)*(p.ticks[0]-mean)*f.vm/(S1_ARR*S1_R);
        f.iv=decay*f.iv+(1-decay)*(p.ticks[1]-mean)*f.vm/(S1_ARR*S1_R);
        if(j==249 || j==499) assert(fabsf(f.iv*2/S1_ROOT3-p.target_a)<0.005f);
    }
    s=(s1_state){0}; release(&s); f=nominal();
    f.iu=S1_CMD_A; f.iv=-S1_CMD_A/2;
    while(f.cycle<3*S1_HZ && s1_step(&s,&f,&p)) ++f.cycle;
    assert(s.fault==S1_RMS && f.cycle>S1_HZ);
    release(&s);
    assert(!s1_step(&s,&f,&p) && s.fault==S1_RMS);
    printf("%u vector checks, reversal, derating, latch and RMS tests passed\n",cases);
}
