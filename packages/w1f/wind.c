#include "wind.h"
#include <math.h>
#include <string.h>

void begin(sequence *s, unsigned swap, uint32_t epoch) {
    *s = (sequence){swap > 1 ? SHOTS+1 : 0,swap,epoch};
}

int complete(sequence *s, uint32_t epoch, unsigned tx, size_t count, unsigned error) {
    if (s->next >= SHOTS || tx != s->next || epoch != s->epoch ||
        count != SAMPLES || error) {
        s->next = SHOTS+1;
        return 0;
    }
    ++s->next;
    return 1;
}

unsigned receiver(unsigned tx, unsigned lane, unsigned swap) {
    return tx ^ ((lane ^ swap) ? 3u : 1u);
}

uint32_t checksum(const void *data, size_t length) {
    const uint8_t *p = data;
    uint32_t v = ~0u;
    while (length--) {
        v ^= *p++;
        for (int j=0; j<8; ++j) v = (v>>1) ^ ((v&1) ? 0xedb88320u : 0);
    }
    return ~v;
}

/* Coherent one-period integrals. A positive delay rotates I+jQ forward.
 * Each 25-sample interval rejects DC. Keep bins spanning 125..724 us.
 * Still check for rail hits throughout the record including transmit. */
static const float sine[25] = {
    0.00000000f, 0.24868989f, 0.48175367f, 0.68454711f, 0.84432793f,
    0.95105652f, 0.99802673f, 0.98228725f, 0.90482705f, 0.77051324f,
    0.58778525f, 0.36812455f, 0.12533323f, -0.12533323f, -0.36812455f,
    -0.58778525f, -0.77051324f, -0.90482705f, -0.98228725f, -0.99802673f,
    -0.95105652f, -0.84432793f, -0.68454711f, -0.48175367f, -0.24868989f
};
static const float cosine[25] = {
    1.00000000f, 0.96858316f, 0.87630668f, 0.72896863f, 0.53582679f,
    0.30901699f, 0.06279052f, -0.18738131f, -0.42577929f, -0.63742399f,
    -0.80901699f, -0.92977649f, -0.99211470f, -0.99211470f, -0.92977649f,
    -0.80901699f, -0.63742399f, -0.42577929f, -0.18738131f, 0.06279052f,
    0.30901699f, 0.53582679f, 0.72896863f, 0.87630668f, 0.96858316f
};

static unsigned rails(const uint32_t *data) {
    for (unsigned n=0; n<SAMPLES; ++n) {
        uint32_t pair=data[n];
        if (pair & 0xf000f000u) return BAD_FRAME;
        if ((pair & 4095u)-5u>=4086u || (pair>>16)-5u>=4086u) return CLIPPED;
    }
    return 0;
}

static void project(const uint32_t *data, unsigned lane, trace *v) {
    for (unsigned k=0; k<BINS; ++k) {
        float a=0,b=0;
        for (unsigned j=0; j<25; ++j) {
            int raw = (data[125+25*k+j] >> (16*lane)) & 4095;
            a += (raw-2048)*cosine[j];
            b += (raw-2048)*sine[j];
        }
        v->bin[k]=(iq){a*0.08f,b*0.08f};
    }
}

static float power(iq v) { return v.i*v.i + v.q*v.q; }

/* A rectangular one-cycle projection includes the negative frequency
 * image of a changing envelope. Remove its first derivative term. */
static void analytic(const trace *v, trace *a) {
    for (int k=1;k<BINS-1;++k) {
        float i=v->bin[k+1].i-v->bin[k-1].i;
        float q=v->bin[k+1].q-v->bin[k-1].q;
        a->bin[k]=(iq){v->bin[k].i+0.01f*i+0.038947f*q,
                       v->bin[k].q+0.038947f*i-0.01f*q};
    }
    a->bin[0]=v->bin[0]; a->bin[BINS-1]=v->bin[BINS-1];
}

static iq shifted(const trace *t, int k, float d) {
    int n=(int)floorf(d);
    int j=k-n;
    float f=d-n;
    iq a=t->bin[j], b=t->bin[j-1];
    iq c=t->bin[j+1], e=t->bin[j-2];
    float g=0.5f*f*(1-f);
    return (iq){a.i+f*(b.i-a.i)+g*((2-3*f)*a.i+(3*f-1)*b.i-(1-f)*c.i-f*e.i),
                a.q+f*(b.q-a.q)+g*((2-3*f)*a.q+(3*f-1)*b.q-(1-f)*c.q-f*e.q)};
}

/* After aligning the direct arrival, check the unexplained energy
 * against a noise floor and a relative allowance. A coherent reflection
 * can bias all four reciprocal pairs without causing disagreement. */
static int unexplained(const trace *t,const trace *v,float direct) {
    trace a,z;
    analytic(t,&a); analytic(v,&z);
    float aa=0,zz=0,r=0,s=0;
    for (int k=4;k<BINS-2;++k) {
        iq x=shifted(&a,k,direct), y=z.bin[k];
        aa+=power(x); zz+=power(y);
        r+=x.i*y.i+x.q*y.q; s+=x.i*y.q-x.q*y.i;
    }
    return aa<=0 || zz-(r*r+s*s)/aa>18*25+0.00024f*zz;
}

/* Fit two complex gains to a shifted still trace and a delayed copy.
 * Solve the 2x2 Hermitian normal equations. The relative carrier phase
 * refines the echo separation inside the chosen cycle. */
static float separate(const trace *t,const trace *v,float direct) {
    trace ta,va;
    analytic(t,&ta); analytic(v,&va);
    t=&ta; v=&va;
    float delay=direct, gap=1.6f;
    for (int pass=0;pass<3;++pass) {
        float aa=0,bb=0,r=0,s=0,x=0,y=0,u=0,w=0;
        for (int k=4;k<BINS-2;++k) {
            iq a=shifted(t,k,delay), b=shifted(t,k,delay+gap), z=v->bin[k];
            aa+=power(a); bb+=power(b);
            r+=a.i*b.i+a.q*b.q; s+=a.i*b.q-a.q*b.i;
            x+=a.i*z.i+a.q*z.q; y+=a.i*z.q-a.q*z.i;
            u+=b.i*z.i+b.q*z.q; w+=b.i*z.q-b.q*z.i;
        }
        if (aa*bb-r*r-s*s <= 0.01f*aa*bb) return direct;
        iq p={x*bb-r*u+s*w,y*bb-r*w-s*u};
        iq q={u*aa-r*x-s*y,w*aa-r*y+s*x};
        if (power(q)<0.0004f*power(p) || power(q)>0.13f*power(p)) return direct;
        delay=atan2f(p.q,p.i)*0.15915494309f;
        float f=atan2f(q.q*p.i-q.i*p.q,q.i*p.i+q.q*p.q)*0.15915494309f;
        gap=f+roundf(gap-f);
        if (gap<0.9f || gap>2.5f || fabsf(delay)>0.44f) return direct;
    }
    return delay;
}

static unsigned estimate(reference *ref, unsigned path, trace *v,
                         unsigned op, observation *out) {
    if (op==BLANK) {
        ref->blank[path]=*v;
        return 0;
    }
    float energy=0,center=0,base=0,origin=0,re=0,im=0;
    for (unsigned k=0; k<BINS; ++k) {
        iq z=v->bin[k], blank=ref->blank[path].bin[k];
        z.i-=blank.i;
        z.q-=blank.q;
        v->bin[k]=z;
        energy+=power(z);
        center+=k*power(z);
        if (op!=STILL) {
            iq t=ref->still[path].bin[k];
            base+=power(t);
            origin+=k*power(t);
            re+=z.i*t.i+z.q*t.q;
            im+=z.q*t.i-z.i*t.q;
        }
    }
    /* Before 175 us the direct electrical signal dominates. A change
     * relative to the blank can masquerade as an acoustic phase shift. */
    if (energy<24*24*BINS || energy<0.06f*base) return WEAK;
    if (power(v->bin[0])+power(v->bin[1])>2*48*48) return SHAPE;
    if (op==STILL) {
        ref->still[path]=*v;
        return 0;
    }
    if (!(base>0)) return BAD_FRAME;
    float match=(re*re+im*im)/(energy*base);
    if (match<out->min_match) out->min_match=match;
    /* Centroid disambiguates the carrier's 25 us cycles. Phase resolves
     * fractional samples. Reject unstable integer-cycle decisions. */
    float coarse=center/energy-origin/base;
    float fine=atan2f(im,re)*0.15915494309f;
    float cycles=fine+roundf(coarse-fine);
    out->delay[path]=25*cycles;
    unsigned error=match<0.85f ? SHAPE : 0;
    if (fabsf(cycles-coarse)>0.36f) error |= AMBIGUOUS;
    return error;
}

static float component(float still, float fwd, float rev) {
    /* W1E geometry, ReflectedWind in microsecond units. Difference form
     * avoids subtracting nearly equal reciprocals. */
    const float span=0.030f*0.70710678119f;
    const float length2=span*span+0.058f*0.058f;
    return (rev-fwd)*(length2*1e6f/(2*span))/((still+fwd)*(still+rev));
}

static void vector(const reference *ref,unsigned swap,observation *out) {
    const float *d=out->delay;
    for (unsigned p=0;p<PATHS;++p)
        if (fabsf(d[p])>11) out->status |= RANGE;
    if (out->status) return;
    unsigned a=swap, b=a^1;
    float x1=component(ref->still_us,d[a],d[2+a]), x2=component(ref->still_us,d[6+a],d[4+a]);
    float y1=component(ref->still_us,d[b],d[6+b]), y2=component(ref->still_us,d[2+b],d[4+b]);
    out->mismatch=fmaxf(fabsf(x1-x2),fabsf(y1-y2));
    float x=(x1+x2)*0.5f,y=(y1+y2)*0.5f;
    /* With uniform flow the four reciprocal mean times agree apart
     * from the small second-order axial contribution. Check this
     * separately from the difference in the two wind estimates. */
    float sum[4]={d[a]+d[2+a],d[6+a]+d[4+a],d[b]+d[6+b],d[2+b]+d[4+b]};
    float lo=sum[0],hi=sum[0];
    for (unsigned k=1;k<4;++k) {
        lo=fminf(lo,sum[k]);
        hi=fmaxf(hi,sum[k]);
    }
    if (out->mismatch>0.40f || hi-lo>0.28f) out->status |= DISAGREE;
    if (x*x+y*y>22*22) out->status |= RANGE;
    if (!out->status) { out->x=x; out->y=y; }
}

void evaluate(reference *ref, const capture *raw, const sequence *s,
              unsigned op, observation *out) {
    *out=(observation){.min_match=1};
    unsigned sound=343;
    if (op>=128 && op<=255) {
        ref->stage=ref->stage==2 ? 1 : ref->stage;
        if ((op&1)!=s->swap) { out->status=BAD_FRAME; return; }
        sound=315+(op-128)/2;
        op=STILL;
    }
    if (op==BLANK) ref->stage=0;
    if (op==STILL && ref->stage==2) ref->stage=1;
    if (!raw || s->next!=SHOTS || s->swap>1 || op>STEP ||
        (op!=BLANK && (s->swap!=ref->swapped || ref->stage<(op==STILL ? 1u : 2u)))) {
        out->status=BAD_FRAME;
        return;
    }
    for (unsigned j=0; j<SHOTS; ++j) out->status |= rails(raw->pair[j]);
    if (out->status) return;
    trace projected[PATHS];
    for (unsigned p=0; p<PATHS; ++p) {
        project(raw->pair[p/2],p&1,&projected[p]);
        out->status |= estimate(ref,p,&projected[p],op,out);
    }
    if (out->status) return;
    if (op==BLANK || op==STILL) {
        /* The time shifts are relative to the measured zero. Its
         * speed of sound sets the absolute flight time for both paths. */
        if (op==STILL) ref->still_us=sqrtf(0.03f*0.03f/2+0.058f*0.058f)*1e6f/sound;
        ref->stage=op+1;
        ref->swapped=s->swap;
        out->status=DIAGNOSTIC;
        return;
    }
    if (op==STEP) {
        out->status=DIAGNOSTIC;
        return;
    }
    vector(ref,s->swap,out);
    /* Only revisit disagreement. Preserve hard failures and clean estimates. */
#ifdef W1F_SINGLE_ECHO
    return; /* matched host control */
#endif
    if (!out->status) {
        for (unsigned p=0;p<PATHS;++p) {
            if (unexplained(&ref->still[p],&projected[p],out->delay[p]/25)) {
                out->status=SHAPE;
                out->x=out->y=0;
                return;
            }
        }
    }
    if (out->status!=DISAGREE) return;
    unsigned changed=0;
    for (unsigned p=0;p<PATHS;++p) {
        float direct=out->delay[p]/25;
        float fit=separate(&ref->still[p],&projected[p],direct);
        if (fit!=direct) ++changed;
        out->delay[p]=25*fit;
    }
    if (changed<3) return;
    out->status=0;
    vector(ref,s->swap,out);
    if (!out->status && out->mismatch>0.26f) {
        out->status=DISAGREE;
        out->x=out->y=0;
    }
}
