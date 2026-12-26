//! V2 packet-only regressions. No plant state or scenario enters the filter.
use blue_sailing::*;

fn packet(channel: usize, t: u64, data: &[f32]) -> Packet {
    let mut p = Packet {
        version: 2,
        channel: channel as u8,
        epoch: 1,
        sequence: t as u32 + 1,
        capture: t,
        received: t + [200, 30, 100, 50, 300, 100][channel],
        valid: 1,
        ..Packet::default()
    };
    p.data[..data.len()].copy_from_slice(data);
    p
}

// Rotate an independently constructed ENU vector to body FLU.
fn body([e, n, u]: [f32; 3], yaw: f32, pitch: f32, roll: f32) -> [f32; 3] {
    let (s, c) = yaw.sin_cos();
    let (x, y) = (c * e + s * n, -s * e + c * n);
    let (s, c) = pitch.sin_cos();
    let (x, z) = (c * x - s * u, s * x + c * u);
    let (s, c) = roll.sin_cos();
    [x, c * y + s * z, -s * y + c * z]
}

const YAW: f32 = 1.35;
const PITCH: f32 = 0.13;

/// 0.1 m sinusoidal vertical translation and roll around a displaced IMU.
/// Translation at the CG excludes the sensor's centripetal/tangential terms.
fn moving(channel: usize, t: u64) -> Packet {
    let sec = t as f32 * 0.001;
    let w = std::f32::consts::TAU / 2.4;
    let (s, c) = (sec * w).sin_cos();
    let roll = 0.20 * s;
    let rate = 0.20 * w * c;
    let alpha = -w * w * roll;
    match channel {
        GNSS => packet(GNSS, t, &[sec, 0., 1., 0., 0.1 * s, 0.1 * w * c]),
        MAG => packet(MAG, t, &body(FIELD_ENU, YAW, PITCH, roll)),
        IMU => {
            let [x, y, z] = body([0., 0., GRAVITY - 0.1 * s * w * w], YAW, PITCH, roll);
            packet(
                IMU,
                t,
                &[rate, 0., 0., x, y - 0.04 * alpha, z - 0.04 * rate * rate],
            )
        }
        _ => unreachable!(),
    }
}

fn rest(channel: usize, t: u64) -> Packet {
    match channel {
        GNSS => packet(GNSS, t, &[0.; 6]),
        MAG => packet(MAG, t, &FIELD_ENU),
        IMU => packet(IMU, t, &[0., 0., 0., 0., 0., GRAVITY]),
        _ => unreachable!(),
    }
}

// Delays match the simulator. A grant drains arrivals in transport order.
fn packets(ms: u64, scene: fn(usize, u64) -> Packet) -> Vec<Packet> {
    let mut v = Vec::new();
    for t in (0..=ms).step_by(50) {
        for (channel, interval) in [(IMU, 50), (MAG, 200), (GNSS, 500)] {
            if t % interval == 0 {
                v.push(scene(channel, t));
            }
        }
    }
    v.sort_by_key(|p| (p.received, p.channel));
    v
}

#[test]
fn delayed_mems_tracks_combined_motion_and_heave_at_cg() {
    let mut r = Receiver::default();
    let mut error = [0f64; 5];
    let mut n = 0;
    for p in packets(20000, moving) {
        let now = p.received.div_ceil(100) * 100;
        assert!(r.receive(p, now, 1));
        let b = r.at(now);
        if now < 200 {
            assert!(!b.nav_valid);
        }
        if p.channel as usize != IMU || now < 1000 {
            continue;
        }
        let raw = r.estimate;
        assert!(b.nav_valid);
        assert!((raw.q_body_to_enu.iter().map(|x| x * x).sum::<f32>() - 1.).abs() < 1e-5);
        assert_eq!(raw.nav_at_ms, p.capture);
        assert!(raw
            .nav_variance
            .into_iter()
            .all(|v| v.is_finite() && v > 0. && v < 10.));
        if now >= 8000 {
            let sec = raw.nav_at_ms as f32 * 0.001;
            let s = (std::f32::consts::TAU * sec / 2.4).sin();
            assert_eq!(raw.heave_at_ms, p.capture);
            let residuals = [
                raw.x - sec,
                angle(b.yaw - YAW),
                b.pitch - PITCH,
                b.roll - 0.20 * s,
                b.heave_m(now).unwrap() - 0.10 * s,
            ];
            for (err, v) in error.iter_mut().zip(residuals) {
                *err += (v as f64).powi(2);
            }
            n += 1;
        }
    }
    let rms = error.map(|v| (v / n as f64).sqrt());
    println!("V2 motion RMS [x m, yaw pitch roll rad, heave m] {rms:?} n={n}");
    assert!(n > 200 && rms[0] < 0.05 && rms[1..4].iter().all(|v| *v < 0.02) && rms[4] < 0.05);
}

#[test]
fn startup_rejects_v1_and_needs_an_independent_heading() {
    let mut r = Receiver::default();
    assert!(!r.receive(
        Packet {
            version: 1,
            ..rest(IMU, 0)
        },
        30,
        1
    ));
    for p in packets(1000, rest) {
        if p.channel as usize != MAG {
            r.receive(p, p.received, 1);
        }
        assert!(!r.at(p.received).nav_valid);
    }
    assert!(!r.fresh(IMU, 1200));
    assert!(!r.fresh(MAG, 1200));
}

#[test]
fn explicit_sensor_invalidation_survives_a_rejected_report() {
    let mut r = Receiver::default();
    for p in packets(300, rest) {
        r.receive(p, p.received, 1);
    }
    assert!(r.fresh(MAG, 330));
    let invalid = Packet {
        valid: 0,
        ..rest(MAG, 250)
    };
    assert!(!r.receive(invalid, 350, 1));
    assert!(!r.at(350).nav_valid);
    let wrong = packet(MAG, 300, &[-5., -18., 48.]);
    assert!(r.receive(wrong, 400, 1));
    assert_eq!(r.estimate.mag_rejected, 1);
    assert!(!r.fresh(MAG, 400));
    assert!(!r.at(400).nav_valid);
}

#[test]
fn armed_controller_latches_loss_of_heading_but_does_not_require_heave() {
    use blue_sailing::guidance::{line, Intent};
    let mut c = Controller::new(
        1,
        Some(Record::default()),
        Intent {
            end: 55.,
            corridor: 12.,
            limit: 40.,
            reserve: 10.,
        },
        line,
    );
    let mut stream = packets(2400, rest)
        .into_iter()
        .filter(|p| p.channel as usize != MAG || p.capture <= 200)
        .peekable();
    for now in (0..=2400).step_by(100) {
        while stream.peek().is_some_and(|p| p.received <= now) {
            c.inputs.receive(stream.next().unwrap(), now, 1);
        }
        for (k, v) in [
            (WIND, [1.5, 4., 0., 0.]),
            (STATUS, [40., 0., 0., 1.]),
            (SCAN, [0.; 4]),
        ] {
            c.inputs.receive(
                Packet {
                    received: now,
                    ..packet(k, now, &v)
                },
                now,
                1,
            );
        }
        let o = c.step(now);
        assert!(!c.inputs.at(now).heave_valid);
        if now < 200 {
            assert!(!o.enabled(now, 1));
        } else if now <= 1700 {
            assert!(o.enabled(now, 1));
        } else {
            assert_eq!(o.mode, Mode::Retrieve);
            assert_eq!(o.fault, Fault::Safety);
        }
    }
}

fn monitored() -> Controller {
    use blue_sailing::guidance::{line, Intent};
    Controller::new(
        1,
        Some(Record::default()),
        Intent {
            end: 55.,
            corridor: 12.,
            limit: 40.,
            reserve: 10.,
        },
        line,
    )
    .with_economy(1.45)
    .with_drive_health()
}

#[test]
fn health_age_and_order_cannot_restore_drive_authority() {
    let clear = drive_report(0, 1, 1, HealthReason::None);
    let mut c = monitored();
    assert!(!Receiver::default().receive(clear, 100, 1));
    assert!(!c.inputs.fresh(DRIVE_HEALTH, 0));
    assert!(c.inputs.receive(clear, 100, 1));
    assert!(c.inputs.fresh(DRIVE_HEALTH, 250));
    assert!(!c.inputs.fresh(DRIVE_HEALTH, 251));
    assert!(c
        .inputs
        .receive(drive_report(200, 1, 3, HealthReason::None), 300, 1));
    assert!(!c.inputs.receive(clear, 300, 1));
    assert!(!c
        .inputs
        .receive(drive_report(200, 7, 4, HealthReason::Stall), 300, 1));
    assert!(c.inputs.fresh(DRIVE_HEALTH, 300));
    assert!(!c
        .inputs
        .receive(drive_report(100, 1, 2, HealthReason::Thermal), 300, 1));
    assert!(!c
        .inputs
        .receive(drive_report(300, 1, 4, HealthReason::None), 400, 1));
    let health = c.inputs.drive_health.unwrap();
    assert_eq!(health.reason, HealthReason::Thermal);
    assert_eq!(health.report_ms, Some(300));
    c.record.finished = true;
    assert_eq!(c.step(400).mode, Mode::Retrieve);
    assert_eq!(c.record.abort, Fault::Servo);
}

#[test]
fn health_rejects_bad_envelopes_and_expired_replacement() {
    let good = drive_report(0, 1, 1, HealthReason::None);
    let mut altered = good;
    altered.data[1] = 1.;
    let mut reserved = good;
    reserved.data[7] = f32::NAN;
    for bad in [
        altered,
        reserved,
        Packet {
            received: 101,
            ..good
        },
        Packet { valid: 0, ..good },
        Packet { version: 1, ..good },
        Packet {
            sequence: 2,
            ..good
        },
        Packet { capture: 5, ..good },
    ] {
        let mut c = monitored();
        assert!(!c.inputs.receive(bad, 100, 1));
        assert!(!c.inputs.receive(good, 100, 1));
        assert_eq!(c.step(100).mode, Mode::Retrieve);
        assert!(c.inputs.drive_health.unwrap().corrupt);
    }
    let mut c = monitored();
    assert!(c.inputs.receive(good, 100, 1));
    let late = Packet {
        received: 251,
        ..drive_report(200, 1, 3, HealthReason::None)
    };
    assert!(!c.inputs.receive(late, 300, 1));
    assert!(c.inputs.drive_health.unwrap().stale);
}

#[test]
fn v2_drive_health_waits_then_arms_and_latches_while_preserving_safety() {
    for fault in [None, Some(Fault::Safety), Some(Fault::Servo)] {
        let mut c = monitored();
        let mut stream = packets(1000, rest).into_iter().peekable();
        for now in (0..=1000).step_by(100) {
            while stream.peek().is_some_and(|p| p.received <= now) {
                c.inputs.receive(stream.next().unwrap(), now, 1);
            }
            let deny = fault == Some(Fault::Safety) && now == 700;
            for (k, v) in [
                (WIND, [1.5, 4., 0., 0.]),
                (STATUS, [40., 0., 0., if deny { 0. } else { 1. }]),
                (SCAN, [0.; 4]),
            ] {
                c.inputs.receive(
                    Packet {
                        received: now,
                        ..packet(k, now, &v)
                    },
                    now,
                    1,
                );
            }
            if now >= 400 && !(now == 600 || now == 700 && fault.is_none()) {
                let why = if now == 700 {
                    HealthReason::Stall
                } else {
                    HealthReason::None
                };
                c.inputs
                    .receive(drive_report(now - 100, 1, (now / 100) as u32, why), now, 1);
            }
            let o = c.step(now);
            if now < 400 {
                assert_eq!(o.mode, Mode::Waiting);
            } else if now < 700 {
                assert!(o.enabled(now, 1));
            } else {
                assert_eq!(o.mode, Mode::Retrieve);
                assert_eq!(o.fault, fault.unwrap_or(Fault::Servo));
                assert!(!o.enabled(now, 1));
                assert_eq!(c.inputs.drive_health.unwrap().stale, fault.is_none());
            }
        }
    }
}

#[test]
fn reset_gap_reacquires_with_noncoincident_heading_and_position() {
    let mut r = Receiver::default();
    for p in packets(9000, rest)
        .into_iter()
        .take_while(|p| p.received <= 9100)
    {
        if p.channel as usize == IMU && matches!(p.capture, 1200 | 1250) {
            continue;
        }
        r.receive(p, p.received, 1);
        let b = r.at(p.received);
        if p.received == 1030 {
            assert!(b.nav_valid);
        }
        if (1330..1700).contains(&p.received) {
            assert!(!b.nav_valid);
        }
        // MAG capture 1400, GNSS capture 1500, latest IMU capture 1650.
        if p.received == 1700 {
            assert!(b.nav_valid && !b.heave_valid);
            assert_eq!(b.nav_at_ms, 1650);
        }
    }
    assert!(r.at(9100).heave_valid);
    let bad = packet(IMU, 9250, &[0., 0., 0., 0., 0., 3. * GRAVITY]);
    assert!(!r.receive(bad, bad.received, 1));
    assert!(!r.at(bad.received).nav_valid && !r.at(bad.received).heave_valid);
    assert!(!r.fresh(MAG, bad.received));
}

#[test]
fn rejected_aids_and_replay_cannot_refresh_authority() {
    let mut r = Receiver::default();
    for mut p in packets(7000, rest) {
        // The two magnetic anomalies include one of correct magnitude.
        if p.capture > 1000 {
            match p.channel as usize {
                MAG => {
                    p.data[0] = if p.capture == 1200 { 200. } else { -5. };
                    p.data[1] = -18.;
                    p.data[2] = 48.;
                }
                GNSS => p.data[0] = 200.,
                _ => {}
            }
        }
        r.receive(p, p.received, 1);
        let b = r.at(p.received);
        if p.received > 2500 {
            assert!(!b.nav_valid && !r.fresh(MAG, p.received));
        }
        if p.received > 6000 {
            assert!(!r.fresh(GNSS, p.received));
        }
    }
    assert_eq!(r.estimate.gnss_rejected, 12);
    assert_eq!(r.estimate.mag_rejected, 30);
    assert!(r.estimate.x.abs() < 1e-4);
}

#[test]
fn staggered_arrivals_reproduce_in_order_navigation_posterior() {
    let mut r = Receiver::default();
    let mut v = packets(5000, moving);
    for &p in &v {
        r.receive(p, p.received, 1);
    }
    v.sort_by_key(|p| {
        (
            p.capture,
            match p.channel as usize {
                IMU => 0,
                MAG => 1,
                _ => 2,
            },
        )
    });
    let mut sorted = Receiver::default();
    for mut p in v {
        p.received = p.capture;
        sorted.receive(p, p.received, 1);
    }
    let (a, b) = (r.estimate, sorted.estimate);
    assert!(a.nav_valid && b.nav_valid);
    assert_eq!(a.nav_at_ms, b.nav_at_ms);
    assert_eq!(a.nav_variance, b.nav_variance);
    assert_eq!((a.x, a.y, a.z, a.yaw), (b.x, b.y, b.z, b.yaw));
}

#[test]
fn heading_rate_on_a_heel_is_not_body_z_rate() {
    let mut r = Receiver::default();
    let roll = 0.6;
    let pitch = 0.3;
    let w = body([0., 0., 0.4], 0., pitch, roll);
    let f = body([0., 0., GRAVITY], 0., pitch, roll);
    for p in [
        packet(IMU, 0, &[w[0], w[1], w[2], f[0], f[1], f[2]]),
        packet(MAG, 0, &body(FIELD_ENU, YAW, pitch, roll)),
        rest(GNSS, 0),
    ] {
        r.receive(p, p.received, 1);
    }
    let b = r.at(200);
    assert!(b.nav_valid && (b.rate - 0.4).abs() < 0.0001);
    assert_eq!(b.body_rate, w);
    assert!((b.yaw - YAW).abs() < 0.0001);
}

#[test]
fn observable_vertical_and_rate_bias_are_estimated() {
    let mut r = Receiver::default();
    for mut p in packets(40000, rest) {
        if p.channel as usize == IMU {
            p.data[2] = 0.004;
            p.data[5] += 0.04;
        }
        r.receive(p, p.received, 1);
    }
    let b = r.estimate;
    println!(
        "V2 rest bias [gyro rad/s, accel m/s²] {:?}, {:?}",
        b.gyro_bias, b.accel_bias
    );
    assert!(b.nav_valid && (b.gyro_bias[2] - 0.004).abs() < 0.001);
    assert!((b.accel_bias[2] - 0.04).abs() < 0.008 && b.vz.abs() < 0.01);
    println!(
        "host byte sizes Receiver={} Controller={}",
        core::mem::size_of::<Receiver>(),
        core::mem::size_of::<Controller>()
    );
}

// Rotate about a stationary CG. A remote antenna describes a circle and
// has nonzero velocity even though the vessel has no translational speed.
#[cfg(feature = "host")]
fn rotating(channel: usize, t: u64) -> Packet {
    let rate = 1.4;
    let yaw = rate * t as f32 / 1000.;
    let (s, c) = yaw.sin_cos();
    match channel {
        GNSS => packet(
            GNSS,
            t,
            &[
                0.21 * c,
                0.21 * s,
                -0.21 * rate * s,
                0.21 * rate * c,
                0.18,
                0.,
            ],
        ),
        IMU => packet(IMU, t, &[0., 0., rate, -0.08 * rate * rate, 0., GRAVITY]),
        MAG => packet(MAG, t, &body(FIELD_ENU, yaw, 0., 0.)),
        _ => unreachable!(),
    }
}

#[cfg(feature = "host")]
#[test]
fn delayed_antenna_aids_follow_capture_rotation_and_realign_after_gap() {
    let mut r = Receiver::default();
    assert!(!r.install_fix_arm([f32::NAN; 3]));
    assert!(!Receiver::legacy().install_fix_arm([0.; 3]));
    assert!(r.install_fix_arm([0.21, 0., 0.18]));
    for p in packets(6000, rotating) {
        if (2050..2500).contains(&p.capture) {
            continue;
        }
        let now = p.received;
        r.receive(p, now, 1);
        assert!(!r.install_fix_arm([0.; 3]));
        if now == 2530 {
            assert!(!r.at(now).nav_valid);
        }
        if p.channel as usize == GNSS && (p.capture <= 1500 || p.capture >= 3000) {
            let b = r.at(now);
            assert!(b.nav_valid);
            assert_eq!(r.accepted_fix_ms(), Some(p.capture));
            assert!(
                b.x.hypot(b.y) < 0.015 && b.vx.hypot(b.vy) < 0.015,
                "{} position {} velocity {} heading {}",
                now,
                b.x.hypot(b.y),
                b.vx.hypot(b.vy),
                b.yaw
            );
            assert!(b.z.abs() < 0.01 && b.vz.abs() < 0.01);
        }
    }
}

#[cfg(feature = "host")]
#[test]
fn bad_or_missing_antenna_data_cannot_renew_navigation() {
    let mut r = Receiver::default();
    assert!(r.install_fix_arm([0.21, 0., 0.18]));
    for mut p in packets(6500, rotating) {
        if p.channel as usize == GNSS && p.capture > 500 {
            if p.capture > 1500 {
                continue;
            }
            p.data[0] += 90.;
        }
        r.receive(p, p.received, 1);
        if p.received >= 1700 {
            assert_eq!(r.accepted_fix_ms(), Some(500));
            assert_eq!(r.fresh(GNSS, p.received), p.received <= 5500);
        }
    }
    assert!(!r.at(6600).nav_valid);
    assert_eq!(r.estimate.gnss_rejected, 2);
}
