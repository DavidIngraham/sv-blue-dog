//! Deterministic synthetic boundary data, shared by host and Thumb emulator.
//! A stationary dry vessel, healthy delivered traffic watch, independent
//! measured-zero shafts and unqualified PS1 inputs. No plant state is read.
use super::{Bench, Inputs, Review, bus::*, power::*, ps1::*, sensors::*, state::*};
use blue_n1::link;
use blue_sailing::{FIELD_ENU, GNSS, GRAVITY, IMU, MAG, Packet, SCAN, guidance::Intent, sonic};
use blue_wind::{Observation, wire};

pub const ID: Identity = Identity {
    vessel: 1,
    fit: 960,
};
pub const GOAL: Intent = Intent {
    end: crate::trial::EAST_M,
    corridor: 12.,
    limit: 40.,
    reserve: crate::trial::RESERVE_WH,
};
pub const FIRST: u64 = LOADED_MS + POLL_MS;
pub use crate::trial::UTC;

#[derive(Clone)]
pub struct Memory(pub [Slot; 2]);
impl Default for Memory {
    fn default() -> Self {
        Self([ERASED; 2])
    }
}
impl Store for Memory {
    fn read(&self, i: usize) -> Option<Slot> {
        self.0.get(i).copied()
    }
    fn replace(&mut self, i: usize, d: &Slot) -> bool {
        if let Some(slot) = self.0.get_mut(i) {
            *slot = *d;
            true
        } else {
            false
        }
    }
}

pub fn bank(t: u64) -> Bank {
    Bank {
        at_ms: t,
        minimum_cell_uv: CELL_RELEASE_UV,
        bus_uv: BUS_RELEASE_UV,
        valid: true,
        protection_healthy: true,
        loaded: true,
        ..Default::default()
    }
}
pub fn review(t: u64, serial: u32) -> Review {
    Review {
        boot: 1,
        sequence: serial,
        reviewed_reach: true,
        non_ais_watch: true,
        recovery_ready: true,
        healthy: true,
        operator_ready: true,
        finite_bound: true,
        usable_wh: 350.,
        next_wh: 4.,
        return_wh: 10.,
        captured_ms: t - 50,
    }
}
pub fn conditions() -> Conditions {
    Conditions {
        hardware_healthy: true,
        local_run_loop: true,
        trip_latch_clear: true,
        commissioned: true,
        exclusive_owner: true,
        actuator_ready: true,
        motion_permission: true,
        service_or_update: false,
    }
}
pub fn sample(t: u64) -> Sample {
    const HZ: u32 = blue_s1::profile::HZ;
    const _: () = assert!(HZ.is_multiple_of(1000));
    let cycle = (t as u32).wrapping_mul(HZ / 1000);
    Sample {
        at_ms: t,
        apex: t.checked_mul(1000).map(|at_us| Apex {
            at_us,
            adc_cycle: cycle,
            encoder_cycle: cycle,
        }),
        shaft_rad: Some(0.),
        motor: Some(blue_s1::Frame {
            cycle,
            valid: true,
            vm: 12.4,
            ntc_c: 25.,
            cos_e: 1.,
            ..Default::default()
        }),
        fit1034_profile_verified: true,
        independent_inhibit: true,
        shunts_valid: true,
        jammed: false,
    }
}

fn packet(channel: usize, t: u64, serial: u32) -> Packet {
    let mut p = Packet {
        version: 2,
        channel: channel as u8,
        capture: t,
        received: t + 30,
        sequence: serial,
        epoch: 1,
        valid: 1,
        ..Packet::default()
    };
    match channel {
        MAG => p.data[..3].copy_from_slice(&FIELD_ENU),
        IMU => p.data[5] = GRAVITY,
        _ => (),
    }
    p
}

/// Synthesize the reply to the real W1F1 7/23 decoder from prescribed
/// acoustic velocities at one calibrated angle. No ADC or flight claim.
pub fn wind(serial: u32, start_us: u32, command: u8) -> [u8; 60] {
    let p = sonic::paths(core::f32::consts::FRAC_PI_6, 0.);
    let pairs = [4. * p[0], 4. * p[1], 4. * p[2], 4. * p[3], 0.1, 1.];
    let out = Observation {
        x: (pairs[0] + pairs[1]) * 0.5,
        y: (pairs[2] + pairs[3]) * 0.5,
        ..Default::default()
    };
    let command = wire::Command::new(command).expect("fixture opcode");
    let mut b = [0; 60];
    b[..32].copy_from_slice(&wire::header(command, serial, start_us, &out, 220_000));
    for (word, v) in b[32..56].as_chunks_mut::<4>().0.iter_mut().zip(pairs) {
        *word = v.to_le_bytes();
    }
    let crc = wire::checksum(&b[32..56]);
    b[56..].copy_from_slice(&crc.to_le_bytes());
    b
}

pub struct Scene {
    pub now: u64,
    pub serial: u32,
    pub nav: [Packet; 5],
    pub head: [u8; 60],
    pub raw: [u8; link::WIRE],
    pub count: usize,
    pub pulse: Option<Challenge>,
    pub responses: [Option<Wire>; 2],
}
impl Scene {
    pub fn new(now: u64, serial: u32) -> Self {
        let mut raw = [0; link::WIRE];
        let count = link::Record {
            epoch: 1,
            sequence: serial - 1,
            sample: ((now - 100) as u32).wrapping_mul(125),
            channel: link::HEALTH,
            faults: 0,
            payload: &[],
        }
        .write(&mut raw)
        .expect("fixture");
        Self {
            now,
            serial,
            head: wind(serial, ((now - 52) as u32).wrapping_mul(1000), 7),
            nav: [
                packet(IMU, now - 100, 2 * serial - 1),
                packet(MAG, now - 100, serial),
                packet(GNSS, now - 100, serial),
                packet(IMU, now - 50, 2 * serial),
                packet(SCAN, now - 100, serial),
            ],
            raw,
            count,
            pulse: None,
            responses: [None; 2],
        }
    }
    pub fn capture(&mut self, axes: &mut [Monitor; 2], requests: [Wire; 2], readings: [Sample; 2]) {
        self.responses = [0, 1].map(|j| axes[j].respond(&requests[j], readings[j]));
    }
    pub fn inputs(&self) -> Inputs<'_> {
        let now = self.now;
        let clock = |khz: u32| ClockMap {
            vc_boot: 1,
            node_boot: 1,
            valid: true,
            raw: ((now - 100) as u32).wrapping_mul(khz),
            aligned_us: (now - 100) * 1000,
        };
        Inputs {
            navigation: &self.nav,
            feedback: self.responses,
            review: review(now, self.serial),
            conditions: conditions(),
            water: Some(false),
            challenge: self.pulse,
            stop: None,
            air: Some(Wind {
                report: Report {
                    clock: clock(1000),
                    received_ms: now,
                    bytes: &self.head,
                },
                requested: 7,
                serial: self.serial,
                calibrated: true,
            }),
            ais: Some(Report {
                clock: clock(125),
                received_ms: now,
                bytes: &self.raw[..self.count],
            }),
        }
    }
}

/// Exercise the representative load before a single safety check can pass.
pub fn prime<S: Store>(bench: &mut Bench<S>) -> [Wire; 2] {
    for t in (0..=LOADED_MS).step_by(POLL_MS as usize) {
        let _ = bench.request_power(t, bank(t));
    }
    bench.probe(LOADED_MS).expect("fixture PS1 qualification")
}

pub fn capture<S: Store>(
    bench: &mut Bench<S>,
    axes: &mut [Monitor; 2],
    issued: [Wire; 2],
    n: u32,
) -> Scene {
    let now = LOADED_MS + POLL_MS * u64::from(n);
    let mut scene = Scene::new(now, n);
    scene.pulse = bench.request_power(now, bank(now));
    scene.capture(axes, issued, [sample(now - 50); 2]);
    scene
}

pub fn axes() -> [Monitor; 2] {
    AXES.map(|a| Monitor::new(ID, 1, a))
}
