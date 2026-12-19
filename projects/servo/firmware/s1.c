#include "s1.h"
#include <math.h>

_Static_assert(S1_ARR * 2 * S1_HZ == S1_CLOCK, "PWM period");
_Static_assert(S1_ARR <= 65535, "TIM1 compare range");

bool s1_trip(s1_state *s, enum s1_fault why) {
    if (s->fault == S1_OK) s->fault = why;
    s->running = s->released = false;
    return false;
}

static float lesser(float a, float b) { return a < b ? a : b; }
static float greater(float a, float b) { return a > b ? a : b; }

bool s1_step(s1_state *s, const s1_frame *f, s1_pwm *out) {
    *out = (s1_pwm){0};
    if (!f) return s1_trip(s, S1_FRAME);
    if (!f->arm && !f->permit && !f->enabled) {
        s->running = false;
        s->released = true;
        s->last_cycle = f->cycle;
        return false;
    }
    if (!f->arm || !f->permit || !f->clear_n || !f->enabled ||
        (!s->running && !s->released)) return s1_trip(s, S1_INTERLOCK);
    if (!f->valid || (s->running && f->cycle != s->last_cycle + 1u) ||
        !isfinite(f->iu) || !isfinite(f->iv) || !isfinite(f->request_a))
        return s1_trip(s, S1_FRAME);
    if (!(f->vm >= S1_MIN_V && f->vm <= S1_MAX_V)) return s1_trip(s, S1_BUS);
    if (!(f->ntc_c >= S1_MIN_C && f->ntc_c < S1_STOP_C))
        return s1_trip(s, S1_THERMAL);
    if (!(fabsf(f->rpm) <= S1_RPM)) return s1_trip(s, S1_SPEED);

    float sn = f->sin_e, cs = f->cos_e;
    float norm = sn*sn + cs*cs;
    if (!(norm > 0.998f && norm < 1.002f)) return s1_trip(s, S1_FRAME);
    float inv = 1.0f / sqrtf(norm);
    sn *= inv;
    cs *= inv;
    const float i[3] = {f->iu, f->iv, -f->iu - f->iv};
    for (unsigned j = 0; j < 3; ++j)
        if (fabsf(i[j]) >= S1_PEAK_A) return s1_trip(s, S1_PEAK);
    const float alpha = i[0], beta = (i[1] - i[2]) / S1_ROOT3;
    if (alpha*alpha + beta*beta >= S1_SAMPLE_A*S1_SAMPLE_A)
        return s1_trip(s, S1_TRACK);

    /* Include a conservative ripple contribution even for stationary holding.
       Do not clear accumulated heating on a permit or fault transition. */
    for (unsigned j = 0; j < 3; ++j) {
        float ms = i[j]*i[j] + S1_RIPPLE_A*S1_RIPPLE_A;
        s->mean_square[j] += (ms - s->mean_square[j]) / (S1_HZ*S1_RMS_S);
        if (!(s->mean_square[j] < S1_RMS_A*S1_RMS_A))
            return s1_trip(s, S1_RMS);
    }

    const float limit = S1_CMD_A * lesser(1.0f, (S1_STOP_C - f->ntc_c) /
                                              (S1_STOP_C - S1_DERATE_C));
    float iq = lesser(limit, greater(-limit, f->request_a));
    /* Zero d current. Resistive, inductive and back-EMF feed-forward plus
       proportional current feedback in the rotating frame, no windup. */
    float omega = f->rpm * 0.10471975512f;
    float vd = -S1_GAIN*(alpha*cs + beta*sn) - omega*S1_PAIRS*S1_H*iq;
    float vq = S1_GAIN*(iq + alpha*sn - beta*cs) + S1_R*iq +
               (2.0f/3.0f)*S1_KT*omega;
    float a = vd*cs - vq*sn, b = vd*sn + vq*cs;
    float phase[3] = {a, (S1_ROOT3*b-a)*0.5f, (-S1_ROOT3*b-a)*0.5f};
    float bottom = lesser(a, lesser(phase[1], phase[2]));
    /* Remove common mode, reserving the all-low aperture at timer apex.
       Two counts cover worst vector-norm growth after flooring CCRs. */
    float ceiling = lesser(S1_LIMIT_V, f->vm*S1_DUTY) - 2.0f*f->vm/S1_ARR;
    float mag2 = 3.0f*(vd*vd + vq*vq);
    float scale = S1_ARR/f->vm;
    if (mag2 > ceiling*ceiling) scale *= ceiling / sqrtf(mag2);
    for (unsigned j = 0; j < 3; ++j)
        out->ticks[j] = (uint16_t)((phase[j]-bottom)*scale);
    out->target_a = iq;
    s->last_cycle = f->cycle;
    s->released = false;
    s->running = out->drive = true;
    s->fault = S1_OK;
    return true;
}
