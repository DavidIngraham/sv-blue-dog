//! Independent kinematic inversions, head quality and capture-time ordering.
use blue_sailing::{sonic::*, *};
use core::f32::consts::{FRAC_1_SQRT_2 as K, PI};

fn packet(pairs: [f32; 4]) -> Packet {
    let mut p = Packet {
        version: 2,
        valid: 1,
        capture: 200,
        received: 300,
        sequence: 3,
        channel: WIND as u8,
        epoch: 1,
        count: 4,
        ..Default::default()
    };
    p.data[..4].copy_from_slice(&pairs);
    p
}

fn rig(calibrate: bool) -> Estimator {
    let mut e = Estimator::default();
    e.mount = Some(Mount {
        arm: [0.15, 0., 1.5],
        rig: [0.15, 0., 0.85],
        neutral: PI / 2.,
        shear: 1.,
        motion: true,
        calibrate,
        depower: true,
        trim: 0.1,
        gust_mps: 7.,
    });
    e
}

#[test]
fn gust_trim_tracks_the_rig_without_extending_wind_authority() {
    let mut e = rig(false);
    let mut b = Belief {
        nav_valid: true,
        nav_at_ms: 300,
        apparent: PI / 2.,
        ..Default::default()
    };
    for sign in [-1., 1.] {
        e.solution = Some(Solution {
            ms: 200,
            wind_from: sign * (PI - 0.02),
            speed: 10.,
            gust: 10.,
            apparent: b.apparent,
            confidence: 1.,
            ..Default::default()
        });
        b.roll = 0.2 * sign;
        b.body_rate = [0.25 * sign, 0., 0.];
        assert!((e.ease(300, &b, 0.).unwrap() - sign * 0.055).abs() < 1e-5);
        b.body_rate[0] = sign * 2.;
        assert_eq!(e.ease(450, &b, 0.), Some(sign * 0.1));
        // A pose outside the lease leaves only the accepted beam observation.
        assert_eq!(e.ease(451, &b, 0.), Some(0.));
        assert_eq!(e.ease(199, &b, 0.), None);
        assert_eq!(e.ease(1201, &b, 0.), None);
        b.body_rate = [0.; 3];
        b.sail = -sign * 1.52;
        assert_eq!(e.ease(300, &b, 0.), Some(-sign * 1.57));
        b.sail = 0.;
        b.yaw = sign * PI / 2.;
        assert!(e.ease(300, &b, 0.).unwrap().abs() < 1e-5);
        b.yaw = 0.;
    }
}

#[test]
fn apparent_and_true_with_heel_pitch_yaw_gyro_and_encoder() {
    for roll in [-0.35f32, 0., 0.35] {
        for shaft in [-1.3f32, -0.1, 0.8] {
            let mut e = rig(false);
            let pitch = -0.12f32;
            let yaw = 0.48f32;
            let b = Belief {
                yaw,
                pitch,
                roll,
                nav_valid: true,
                nav_at_ms: 200,
                vx: 1.2,
                vy: -0.3,
                vz: 0.4,
                body_rate: [0.6, -0.3, 0.1],
                ..Default::default()
            };
            e.pose(&b);
            e.status(200, shaft);
            // Independent forward transformation of wind TO (-5,3,0) m/s.
            let (s, c) = yaw.sin_cos();
            let x = c * (-6.2) + s * 3.3;
            let y = c * 3.3 + s * 6.2;
            let z = pitch.sin() * x - pitch.cos() * 0.4;
            let bx = pitch.cos() * x + pitch.sin() * 0.4;
            let by = roll.cos() * y + roll.sin() * z;
            let (s, c) = (shaft + PI / 2.).sin_cos();
            let x = c * (bx + 0.45) + s * (by + 0.885);
            let y = c * (by + 0.885) - s * (bx + 0.45);
            let (a, d) = (K * (x - y), K * (x + y));
            // Later position packets cannot be used as the pulse-time pose.
            e.status(300, -shaft);
            e.pose(&Belief {
                nav_at_ms: 250,
                roll: 0.83,
                ..b
            });
            let w = e.observe(&packet([a, a, d, d])).unwrap();
            assert!((w.speed - 34f32.sqrt()).abs() < 1e-4);
            assert!(angle(w.wind_from - (-3f32).atan2(5.)).abs() < 1e-4);
            assert!(angle(w.apparent - (-(by + 0.495)).atan2(-(bx + 0.255))).abs() < 1e-4);
            assert_eq!(w.encoder, shaft);
            assert_eq!(e.ease(1201, &b, 1.), None);
        }
    }
}

#[test]
fn reject_bad_pairs_missing_encoder_and_stale_pose() {
    let mut e = rig(false);
    let mut p = packet([4., 4., 3., 3.]);
    assert!(e.observe(&p).is_none());
    e.pose(&Belief {
        nav_at_ms: 200,
        nav_valid: true,
        ..Default::default()
    });
    assert!(e.observe(&p).is_none());
    e.status(200, 0.);
    assert!(e.observe(&p).is_some());
    for (i, x) in [(0, 4.41), (1, f32::NAN), (4, 0.281), (5, 11.01)] {
        let mut bad = p;
        bad.capture = 201;
        bad.data[i] = x;
        assert!(e.observe(&bad).is_none());
    }
    p.capture = 301;
    assert!(e.observe(&p).is_none());
    assert_eq!(e.solution.unwrap().ms, 200);
    assert_eq!(e.accepted, 1);
    assert!(e.fast(1250));
}

#[test]
fn corrected_installed_grid_is_scored_with_missing_observations() {
    let mut accepted = 0;
    let mut within = 0;
    for heel in [-20f32, 0., 20.] {
        for deg in (0..360).step_by(30) {
            for speed in [2f32, 5., 10., 15., 20.] {
                let roll = heel.to_radians();
                let theta = (deg as f32).to_radians();
                let mut e = rig(true);
                let b = Belief {
                    nav_at_ms: 200,
                    nav_valid: true,
                    roll,
                    ..Default::default()
                };
                e.pose(&b);
                e.status(200, -PI / 2.);
                let x = theta.cos();
                let y = theta.sin() * roll.cos();
                let z = -theta.sin() * roll.sin();
                let table = paths(y.atan2(x), z.atan2(x.hypot(y)));
                let pairs = core::array::from_fn(|k| table[k] * speed);
                if let Some(w) = e.observe(&packet(pairs)) {
                    accepted += 1;
                    if (w.speed - speed).abs() < 0.5f32.max(0.05 * speed)
                        && angle(w.wind_from - theta - PI).abs().to_degrees() < 5.
                    {
                        within += 1;
                    }
                }
            }
        }
    }
    println!("180 nominal inversion probes, {accepted} usable, {within} within target");
    assert!(within > 120 && within <= accepted && accepted <= 180);
}

#[test]
fn adverse_head_grid_and_calibration_are_distinct() {
    // Withheld finer mesh at yaw zero. No runtime oracle supplies its gain.
    let mut e = rig(true);
    e.pose(&Belief {
        nav_at_ms: 200,
        nav_valid: true,
        ..Default::default()
    });
    e.status(200, -PI / 2.);
    let mut p = packet([2.5, 3.86, 2.555, 3.915]);
    let w = e.observe(&p).unwrap();
    assert!((w.speed - 5.).abs() > 0.1);
    p.capture += 1;
    p.data[0] += 2.;
    assert!(e.observe(&p).is_none());
}
