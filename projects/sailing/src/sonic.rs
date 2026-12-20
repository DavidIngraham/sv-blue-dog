//! W1G experimental packet decoder. Units are m/s, radians and capture ms.
//! No access to the simulator state. A configured V2 WIND packet carries
//! four signed edge velocities, reciprocal sum spread (us) and peak lag (us).
use crate::{angle, unit, Belief, Packet};
use core::f32::consts::{FRAC_1_SQRT_2 as K, PI};
use libm::{atan2f, cosf, hypotf};

/// Trilinear in yaw sector, elevation and speed (low Mach scaling).
pub fn paths(yaw: f32, elevation: f32) -> [f32; 8] {
    let u = angle(yaw) * 6. / PI + 12.;
    let i = (u as usize) % 12;
    let j = (i + 1) % 12;
    let a = u - u as usize as f32;
    let b = (elevation.abs() * 9. / PI).min(1.);
    let offset = if elevation < 0. { 12 } else { 24 };
    core::array::from_fn(|k| {
        let row = |n: usize| crate::head_table::HEAD[n][k];
        (1. - b) * ((1. - a) * row(i) + a * row(j))
            + b * ((1. - a) * row(i + offset) + a * row(j + offset))
    })
}
fn mean(v: [f32; 4]) -> [f32; 2] {
    let a = (v[0] + v[1]) * 0.5 * K;
    let b = (v[2] + v[3]) * 0.5 * K;
    [a + b, b - a]
}
fn rotate(x: f32, y: f32, a: f32) -> [f32; 2] {
    let (c, s) = unit(a);
    [x * c - y * s, x * s + y * c]
}
#[derive(Default, Copy, Clone)]
pub struct Mount {
    pub arm: [f32; 3],
    pub rig: [f32; 3],
    pub neutral: f32,
    pub shear: f32,
    pub motion: bool,
    pub calibrate: bool,
    pub gust_mps: f32,
    pub trim: f32,
    pub depower: bool,
}
/// SC-01-PV2-960 bench allocation, relative to loaded CG. Checked against
/// the model-bound native trial by the installation regression.
pub const SPAN960: Mount = Mount {
    arm: [0.15483429, 0., 1.2828933],
    rig: [0.15483429, 0., 0.7263933],
    neutral: PI / 2.,
    shear: 1.0656703,
    motion: true,
    calibrate: true,
    gust_mps: 9.,
    trim: 0.1,
    depower: true,
};
#[derive(Copy, Clone, Default)]
struct Pose {
    t: u64,
    angles: [f32; 3],
    rate: [f32; 3],
    vel: [f32; 3],
}
#[derive(Clone, Copy, Default, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Solution {
    pub ms: u64,
    pub wind_from: f32,
    pub speed: f32,
    pub apparent: f32,
    pub apparent_speed: f32,
    pub gust: f32,
    pub confidence: f32,
    pub incidence: f32,
    pub disagreement: f32,
    pub encoder: f32,
}
#[derive(Default)]
pub struct Estimator {
    pub mount: Option<Mount>,
    pub solution: Option<Solution>,
    poses: [Option<Pose>; 6],
    enc: [Option<(u64, f32)>; 3],
    pub rejected: u32,
    pub accepted: u32,
    /// Host-only comparison on the same measured pose and shaft feedback.
    /// Empty outside the explicit experimental numerical sortie.
    #[cfg(feature = "host")]
    pub preventive: Option<(f32, f32)>,
}
fn cross(w: [f32; 3], r: [f32; 3]) -> [f32; 3] {
    [
        w[1] * r[2] - w[2] * r[1],
        w[2] * r[0] - w[0] * r[2],
        w[0] * r[1] - w[1] * r[0],
    ]
}

impl Estimator {
    pub fn pose(&mut self, b: &Belief) {
        if self.mount.is_none() || !b.nav_valid {
            return;
        }
        self.poses.rotate_right(1);
        self.poses[0] = Some(Pose {
            t: b.nav_at_ms,
            angles: [b.yaw, b.pitch, b.roll],
            vel: [b.vx, b.vy, b.vz],
            rate: b.body_rate,
        });
    }
    pub fn status(&mut self, t: u64, angle: f32) {
        if self.mount.is_some() {
            self.enc.rotate_right(1);
            self.enc[0] = Some((t, angle));
        }
    }
    pub fn observe(&mut self, p: &Packet) -> Option<Solution> {
        let s = self.solve(p);
        if let Some(x) = s {
            self.solution = Some(x);
            self.accepted += 1;
        } else {
            self.rejected += 1;
        }
        s
    }
    fn solve(&self, p: &Packet) -> Option<Solution> {
        let m = self.mount?;
        let v = p.data;
        if p.valid != 1
            || p.version != 2
            || p.channel as usize != crate::WIND
            || p.received < p.capture
            || p.received - p.capture > crate::MAX_AGE[crate::WIND]
            || self.solution.is_some_and(|x| x.ms >= p.capture)
            || p.count != 4
            || !(0.0..=0.28).contains(&v[4])
            || !(0.0..=11.).contains(&v[5])
            || v[..4].iter().any(|x| !x.is_finite() || x.abs() > 32.)
        {
            return None;
        }
        let pose = self
            .poses
            .iter()
            .flatten()
            .find(|x| x.t <= p.capture && p.capture - x.t <= 55)?;
        let mut history = self.enc.iter().flatten().filter(|(t, _)| *t <= p.capture);
        let &(t, shaft) = history.next()?;
        if p.capture - t > 100 {
            return None;
        }
        let rate = history
            .next()
            .filter(|(k, _)| *k < t && t - k <= 200)
            .map_or(0., |(k, s)| {
                ((shaft - s) * 1000. / (t - k) as f32).clamp(-2., 2.)
            });
        let encoder = shaft + rate * ((p.capture - t) as f32 * 0.001 + 0.0045);
        let mount = m.neutral + encoder;
        let [yaw, pitch, roll] = pose.angles;
        let (cp, sp) = unit(pitch);
        let (cr, sr) = unit(roll);
        if cp * cr < 0.65 {
            return None;
        }
        let [vx, vy, vz] = pose.vel;
        let [gx, gy] = rotate(vx, vy, -yaw);
        let spin = cross(pose.rate, m.arm);
        let rig = cross(pose.rate, m.rig);
        let mut pairs = [v[0], v[1], v[2], v[3]];
        // Transport the four pair midpoints to the centre of the 3 ms shot train.
        let [a0, b0] = mean(pairs);
        for (k, dt) in [-0.003, 0.003, 0., 0.].into_iter().enumerate() {
            let phase = rate * dt;
            let [a1, b1] = rotate(a0, b0, -phase);
            pairs[k] -= K * ((a1 - a0) + if k < 2 { b0 - b1 } else { b1 - b0 });
        }
        let [x, y] = mean(pairs);
        if hypotf(x, y) > 22. || hypotf(x, y) < 0.15 {
            return None;
        }
        let mut a = atan2f(y, x);
        let mut speed = hypotf(x, y);
        let mut el = 0.;
        let mut mismatch = (pairs[0] - pairs[1]).abs().max((pairs[2] - pairs[3]).abs());
        let mut body = rotate(x, y, mount);
        let mut gust = 0.;
        if m.motion {
            for _ in 0..if m.calibrate { 5 } else { 1 } {
                let bx = body[0] + spin[0];
                let by = body[1] + spin[1];
                let bz = (-vz + sp * bx - cp * sr * by) / (cp * cr);
                el = atan2f(bz - spin[2], hypotf(body[0], body[1]));
                if m.calibrate {
                    let f = paths(a, el);
                    let [u, w] = mean([f[0], f[1], f[2], f[3]]);
                    a = angle(a + 0.8 * angle(atan2f(y, x) - atan2f(w, u)));
                    speed = hypotf(x, y) / hypotf(u, w).max(0.4);
                    body = rotate(speed * cosf(el), 0., a + mount);
                }
            }
            if m.calibrate {
                if el.abs() > PI / 9. {
                    return None;
                }
                let f = paths(a, el);
                mismatch = (pairs[0] - pairs[1] - speed * (f[0] - f[1]))
                    .abs()
                    .max((pairs[2] - pairs[3] - speed * (f[2] - f[3])).abs());
            }
        }
        if mismatch > 0.4 {
            return None;
        }
        let mut hx = body[0];
        let mut hy = body[1];
        if m.motion {
            let bx = hx + spin[0];
            let by = hy + spin[1];
            let bz = (-vz + sp * bx - cp * sr * by) / (cp * cr);
            hx = cp * bx + sp * (sr * by + cr * bz);
            hy = cr * by - sr * bz;
        }
        let factor = if m.motion { m.shear } else { 1. };
        let wx = (hx + gx) / factor;
        let wy = (hy + gy) / factor;
        let speed = hypotf(wx, wy);
        if speed > 30. || !speed.is_finite() {
            return None;
        }
        if m.motion {
            body = [
                cp * (wx - gx) + sp * vz,
                sp * sr * (wx - gx) + cr * (wy - gy) - cp * sr * vz,
            ];
            body[0] -= rig[0];
            body[1] -= rig[1];
        }
        if let Some(old) = self.solution {
            gust = old.gust * libm::expf(-(p.capture.saturating_sub(old.ms) as f32) * 0.0005);
        }
        Some(Solution {
            ms: p.capture,
            wind_from: angle(yaw + atan2f(-wy, -wx)),
            speed,
            apparent: atan2f(-body[1], -body[0]),
            apparent_speed: hypotf(body[0], body[1]),
            gust: gust.max(speed),
            confidence: (1.
                - 0.5 * mismatch / 0.4
                - 0.25 * el.abs() / (PI / 9.)
                - 0.1 * rate.abs())
            .clamp(0., 1.),
            incidence: el,
            disagreement: mismatch,
            encoder,
        })
    }
    pub fn fast(&self, now: u64) -> bool {
        self.solution.zip(self.mount).is_none_or(|(s, m)| {
            now.saturating_sub(s.ms) > 800
                || s.confidence < 0.6
                || s.gust > m.gust_mps
                || self.poses[0].is_some_and(|p| p.rate.iter().any(|w| w.abs() > 0.25))
        })
    }
    pub fn ease(&self, now: u64, b: &Belief, cmd: f32) -> Option<f32> {
        let m = self.mount?;
        let s = self.solution?;
        #[cfg(feature = "host")]
        let early = self.preventive.is_some_and(|(heel, lead)| {
            b.roll.abs().max((b.roll + lead * b.body_rate[0]).abs()) >= heel
        });
        #[cfg(not(feature = "host"))]
        let early = false;
        if !m.depower
            || now.checked_sub(s.ms)? > 1000
            || !early && s.gust < m.gust_mps && b.roll.abs() < 0.28
        {
            return None;
        }
        let target = angle(b.apparent - m.neutral);
        let target = if target > PI / 2. {
            target - PI
        } else if target < -PI / 2. {
            target + PI
        } else {
            target
        };
        let limit = if early || b.roll.abs() > 0.35 || s.confidence < 0.5 {
            0.
        } else {
            m.trim
        };
        Some((target + (cmd - target).clamp(-limit, limit)).clamp(-1.57, 1.57))
    }
}
