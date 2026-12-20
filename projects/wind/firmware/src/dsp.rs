//! Coherent 40 kHz demodulation with a still-air reference and a bounded
//! second-echo fit. Every stage uses fixed arrays. Time in microseconds.
#![allow(clippy::excessive_precision, clippy::approx_constant)]
use super::*;
const BINS: usize = 24;
const RAD_TO_CYCLES: f32 = 0.15915494309;
const SIN: [f32; 25] = [
    0.00000000,
    0.24868989,
    0.48175367,
    0.68454711,
    0.84432793,
    0.95105652,
    0.99802673,
    0.98228725,
    0.90482705,
    0.77051324,
    0.58778525,
    0.36812455,
    0.12533323,
    -0.12533323,
    -0.36812455,
    -0.58778525,
    -0.77051324,
    -0.90482705,
    -0.98228725,
    -0.99802673,
    -0.95105652,
    -0.84432793,
    -0.68454711,
    -0.48175367,
    -0.24868989,
];
const COS: [f32; 25] = [
    1.00000000,
    0.96858316,
    0.87630668,
    0.72896863,
    0.53582679,
    0.30901699,
    0.06279052,
    -0.18738131,
    -0.42577929,
    -0.63742399,
    -0.80901699,
    -0.92977649,
    -0.99211470,
    -0.99211470,
    -0.92977649,
    -0.80901699,
    -0.63742399,
    -0.42577929,
    -0.18738131,
    0.06279052,
    0.30901699,
    0.53582679,
    0.72896863,
    0.87630668,
    0.96858316,
];
#[derive(Clone, Copy, Default)]
pub(super) struct Iq {
    i: f32,
    q: f32,
}
impl Iq {
    fn power(self) -> f32 {
        self.i * self.i + self.q * self.q
    }
    fn dot(self, z: Self) -> f32 {
        self.i * z.i + self.q * z.q
    }
    fn cross(self, z: Self) -> f32 {
        self.i * z.q - self.q * z.i
    }
}
pub(super) type Trace = [Iq; BINS];

pub(super) fn rails(row: &[u32; SAMPLES]) -> u32 {
    for &p in row {
        if p & 0xf000_f000 != 0 {
            return BAD_FRAME;
        }
        if !(5..4091).contains(&(p & 4095)) || !(5..4091).contains(&(p >> 16)) {
            return CLIPPED;
        }
    }
    0
}

pub(super) fn project(row: &[u32; SAMPLES], lane: usize) -> Trace {
    let mut t = Trace::default();
    for (z, chunk) in t.iter_mut().zip(row[125..].as_chunks::<25>().0.iter()) {
        let (mut i, mut q) = (0., 0.);
        for j in 0..25 {
            let adc = (((chunk[j] >> (16 * lane)) & 4095) as i32 - 2048) as f32;
            i += adc * COS[j];
            q += adc * SIN[j];
        }
        *z = Iq {
            i: i * 0.08,
            q: q * 0.08,
        };
    }
    t
}

fn analytic(t: &Trace) -> Trace {
    let mut r = *t;
    for k in 1..BINS - 1 {
        let i = t[k + 1].i - t[k - 1].i;
        let q = t[k + 1].q - t[k - 1].q;
        r[k] = Iq {
            i: t[k].i + 0.01 * i + 0.038947 * q,
            q: t[k].q + 0.038947 * i - 0.01 * q,
        }
    }
    r
}
fn shifted(t: &Trace, k: usize, d: f32) -> Iq {
    let n = libm::floorf(d);
    let j = (k as i32 - n as i32) as usize;
    let f = d - n;
    let g = 0.5 * f * (1. - f);
    let interp = |a: f32, b: f32, c: f32, e: f32| {
        a + f * (b - a) + g * ((2. - 3. * f) * a + (3. * f - 1.) * b - (1. - f) * c - f * e)
    };
    let (a, b, c, e) = (t[j], t[j - 1], t[j + 1], t[j - 2]);
    Iq {
        i: interp(a.i, b.i, c.i, e.i),
        q: interp(a.q, b.q, c.q, e.q),
    }
}

#[inline(never)]
fn unexplained(t: &Trace, v: &Trace, direct: f32) -> bool {
    let a = analytic(t);
    let z = analytic(v);
    let (mut aa, mut zz, mut r, mut s) = (0., 0., 0., 0.);
    for (k, &y) in z.iter().enumerate().take(BINS - 2).skip(4) {
        let x = shifted(&a, k, direct);
        aa += x.power();
        zz += y.power();
        r += x.dot(y);
        s += x.cross(y);
    }
    aa <= 0. || zz - (r * r + s * s) / aa > 450. + 0.00024 * zz
}

/// Solve the two complex gain normal equations for at most three passes.
/// A singular fit or unsupported separation preserves the direct estimate.
#[inline(never)]
fn separate(t: &Trace, v: &Trace, direct: f32) -> f32 {
    let t = analytic(t);
    let v = analytic(v);
    let (mut delay, mut gap) = (direct, 1.6);
    for _ in 0..3 {
        let (mut aa, mut bb, mut r, mut s, mut x, mut y, mut u, mut w) =
            (0., 0., 0., 0., 0., 0., 0., 0.);
        for (k, &z) in v.iter().enumerate().take(BINS - 2).skip(4) {
            let a = shifted(&t, k, delay);
            let b = shifted(&t, k, delay + gap);
            aa += a.power();
            bb += b.power();
            r += a.dot(b);
            s += a.cross(b);
            x += a.dot(z);
            y += a.cross(z);
            u += b.dot(z);
            w += b.cross(z)
        }
        if aa * bb - r * r - s * s <= 0.01 * aa * bb {
            return direct;
        }
        let p = Iq {
            i: x * bb - r * u + s * w,
            q: y * bb - r * w - s * u,
        };
        let q = Iq {
            i: u * aa - r * x - s * y,
            q: w * aa - r * y + s * x,
        };
        if q.power() < 0.0004 * p.power() || q.power() > 0.13 * p.power() {
            return direct;
        }
        delay = libm::atan2f(p.q, p.i) * RAD_TO_CYCLES;
        let f = libm::atan2f(p.cross(q), q.dot(p)) * RAD_TO_CYCLES;
        gap = f + libm::roundf(gap - f);
        if !(0.9..=2.5).contains(&gap) || delay.abs() > 0.44 {
            return direct;
        }
    }
    delay
}

pub(super) fn estimate(
    r: &mut Reference,
    path: usize,
    v: &mut Trace,
    op: Operation,
    out: &mut Observation,
) -> u32 {
    if op == Operation::Blank {
        r.blank[path] = *v;
        return 0;
    }
    let (mut energy, mut center, mut base, mut origin, mut re, mut im) = (0., 0., 0., 0., 0., 0.);
    for (k, z) in v.iter_mut().enumerate() {
        let b = r.blank[path][k];
        z.i -= b.i;
        z.q -= b.q;
        energy += z.power();
        center += k as f32 * z.power();
        if !matches!(op, Operation::Still(_)) {
            let t = r.still[path][k];
            base += t.power();
            origin += k as f32 * t.power();
            re += z.dot(t);
            im += t.cross(*z)
        }
    }
    if energy < 24. * 24. * BINS as f32 || energy < 0.06 * base {
        return WEAK;
    }
    if v[0].power() + v[1].power() > 2. * 48. * 48. {
        return SHAPE;
    }
    if matches!(op, Operation::Still(_)) {
        r.still[path] = *v;
        return 0;
    }
    if base <= 0. {
        return BAD_FRAME;
    }
    let score = (re * re + im * im) / (energy * base);
    out.min_match = score.min(out.min_match);
    let coarse = center / energy - origin / base;
    let fine = libm::atan2f(im, re) * RAD_TO_CYCLES;
    let cycles = fine + libm::roundf(coarse - fine);
    out.delay[path] = 25. * cycles;
    let mut error = if score < 0.85 { SHAPE } else { 0 };
    if (cycles - coarse).abs() > 0.36 {
        error |= AMBIGUOUS
    }
    error
}
pub(super) fn paths(r: &Reference, d: &[f32; 8]) -> [f32; 6] {
    let a = usize::from(r.swap);
    let b = a ^ 1;
    const SPAN: f32 = 0.030 * 0.70710678119;
    const LENGTH2: f32 = SPAN * SPAN + 0.058 * 0.058;
    let mut edges = [0.; 6];
    let mut lo = f32::INFINITY;
    let mut hi = f32::NEG_INFINITY;
    for (k, (f, g)) in [(a, 2 + a), (6 + a, 4 + a), (b, 6 + b), (2 + b, 4 + b)]
        .into_iter()
        .enumerate()
    {
        let (fwd, rev) = (d[f], d[g]);
        edges[k] =
            (rev - fwd) * (LENGTH2 * 1e6 / (2. * SPAN)) / ((r.still_us + fwd) * (r.still_us + rev));
        lo = lo.min(fwd + rev);
        hi = hi.max(fwd + rev)
    }
    edges[4] = hi - lo;
    edges[5] = d.iter().fold(0f32, |m, v| m.max(v.abs()));
    edges
}
fn vector(r: &Reference, o: &mut Observation) {
    if o.delay.iter().any(|d| d.abs() > 11.) {
        o.reject(RANGE);
        return;
    }
    let [a, b, c, d, spread, _] = paths(r, &o.delay);
    o.mismatch = (a - b).abs().max((c - d).abs());
    let (x, y) = ((a + b) * 0.5, (c + d) * 0.5);
    if o.mismatch > 0.40 || spread > 0.28 {
        o.reject(DISAGREE)
    }
    if x * x + y * y > 22. * 22. {
        o.reject(RANGE)
    }
    if o.status == 0 {
        o.x = x;
        o.y = y
    }
}
pub(super) fn measure(r: &Reference, projected: &[Trace; PATHS], o: &mut Observation) {
    vector(r, o);
    if o.status == 0 {
        for (p, t) in projected.iter().enumerate() {
            if unexplained(&r.still[p], t, o.delay[p] / 25.) {
                o.reject(SHAPE);
                return;
            }
        }
    }
    if o.status != DISAGREE {
        return;
    }
    let mut changed = 0;
    for (p, t) in projected.iter().enumerate() {
        let direct = o.delay[p] / 25.;
        let fit = separate(&r.still[p], t, direct);
        changed += usize::from(fit != direct);
        o.delay[p] = 25. * fit;
    }
    if changed < 3 {
        return;
    }
    o.status = 0;
    vector(r, o);
    if o.status == 0 && o.mismatch > 0.26 {
        o.reject(DISAGREE)
    }
}
