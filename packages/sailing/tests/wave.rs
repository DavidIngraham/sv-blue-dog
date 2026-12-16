//! Independent analytic motion. Both shared estimators receive the same
//! delayed V2 packets. Only scoring below has access to future CG position.
#![cfg(feature = "host")]
use blue_sailing::*;
use glam::{DQuat, DVec3 as V, EulerRot};

type Waves = &'static [(f64, f64, f64)];
fn truth(sec: f64, waves: Waves) -> V {
    let mut z = V::ZERO;
    for &(amplitude, period, phase) in waves {
        let w = std::f64::consts::TAU / period;
        let (s, c) = (sec * w + phase).sin_cos();
        z += V::new(s, w * c, -w * w * s) * amplitude;
    }
    z
}

fn packets(stop: u64, waves: Waves, seed: u64, step: bool) -> Vec<Packet> {
    let mut events = Vec::new();
    let mut counter = seed;
    let mut uniform = || {
        counter = counter.wrapping_mul(6364136223846793005).wrapping_add(1);
        (counter >> 32) as f64 / 4294967296.
    };
    let mut noise = || uniform() + uniform() - 1.;
    for t in (0..stop).step_by(50) {
        let sec = t as f64 / 1000.;
        let z = truth(sec, waves);
        let (roll, dr, ddr) = (
            0.18 * (1.68 * sec).sin(),
            0.18 * 1.68 * (1.68 * sec).cos(),
            -0.18 * 1.68 * 1.68 * (1.68 * sec).sin(),
        );
        let (pitch, dp, ddp) = (
            0.11 * (0.9 * sec).cos(),
            -0.11 * 0.9 * (0.9 * sec).sin(),
            -0.11 * 0.9 * 0.9 * (0.9 * sec).cos(),
        );
        let q = DQuat::from_euler(EulerRot::ZYX, 0.4, pitch, roll);
        let w = V::new(dr, dp * roll.cos(), -dp * roll.sin());
        let alpha = V::new(
            ddr,
            ddp * roll.cos() - dp * dr * roll.sin(),
            -ddp * roll.sin() - dp * dr * roll.cos(),
        );
        let arm = V::new(0.08, 0., 0.04);
        let f = q.conjugate() * (V::Z * (9.80665 + z.z)) + alpha.cross(arm) + w.cross(w.cross(arm));
        let field = q.conjugate() * V::new(5., 18., -48.);
        for (channel, period, lag) in [(IMU, 50, 30), (MAG, 200, 100), (GNSS, 500, 200)] {
            if t % period != 0 {
                continue;
            }
            let mut p = Packet {
                version: 2,
                epoch: 1,
                capture: t,
                received: t + lag,
                channel: channel as u8,
                sequence: (t / period + 1) as u32,
                valid: 1,
                ..Packet::default()
            };
            match channel {
                IMU => {
                    for i in 0..3 {
                        p.data[i] = (w[i] + 0.005 * noise()) as f32;
                        p.data[i + 3] = (f[i] + 0.08 * noise()) as f32;
                    }
                    p.data[5] += if step {
                        if t == 10000 {
                            10.
                        } else if t >= 20000 {
                            0.05
                        } else {
                            0.
                        }
                    } else {
                        0.03
                    };
                }
                MAG => {
                    for i in 0..3 {
                        p.data[i] = (field[i] + 0.6 * noise()) as f32;
                    }
                }
                GNSS => {
                    p.data[0] = (0.65 * sec) as f32;
                    p.data[2] = 0.65;
                    p.data[4] = (z.x + 1.2 * noise()) as f32;
                    p.data[5] = (z.y + 0.16 * noise()) as f32;
                }
                _ => unreachable!(),
            }
            events.push(p);
        }
    }
    events.sort_by_key(|p| (p.received, p.channel));
    events
}
fn trial() -> Receiver {
    Controller::new(
        1,
        Some(Record::default()),
        guidance::Intent {
            end: 100.,
            limit: 40.,
            corridor: 12.,
            reserve: 5.,
        },
        guidance::line,
    )
    .with_estimation_trial()
    .inputs
}

#[derive(Default)]
struct Stats {
    n: u64,
    matched: u64,
    err: [f64; 2],
    forecast: f64,
    persist: f64,
    inside: [u64; 2],
    projected: [[f64; 2]; 2],
}
fn compare(name: &str, waves: Waves, duration: u64, seed: u64) -> Stats {
    let mut pair = [Receiver::default(), trial()];
    let mut s = Stats::default();
    let stop = 20000 + duration;
    for p in packets(stop, waves, seed, false) {
        let now = p.received.div_ceil(100) * 100;
        for r in &mut pair {
            r.receive(p, now, 1);
        }
        if p.channel as usize != IMU || p.capture < 20000 {
            continue;
        }
        s.n += 1;
        let [old, new] = pair.each_ref().map(|r| r.at(now));
        assert!(old.encounter.is_none());
        let (Some(base), Some(candidate), Some(pred)) =
            (old.heave_m(now), new.heave_m(now), new.encounter)
        else {
            continue;
        };
        assert_eq!(pred.at_ms, p.capture);
        assert_eq!(pred.through_ms, p.capture + 500);
        assert!(pred.sigma_m > 0. && new.heave_sigma_m > 0.);
        let sec = p.capture as f64 / 1000.;
        let z = truth(sec, waves).x;
        let future = truth(sec + 0.5, waves).x;
        let phase = sec * std::f64::consts::TAU / waves[0].1 + waves[0].2;
        for (i, v) in [f64::from(base), f64::from(candidate)]
            .into_iter()
            .enumerate()
        {
            s.err[i] += (v - z).powi(2);
            s.projected[i][0] += v * phase.sin();
            s.projected[i][1] += v * phase.cos();
        }
        s.forecast += (pred.displacement_m as f64 - future).powi(2);
        s.persist += (candidate as f64 - future).powi(2);
        s.inside[0] += u64::from((candidate as f64 - z).abs() <= 2. * new.heave_sigma_m as f64);
        s.inside[1] +=
            u64::from((pred.displacement_m as f64 - future).abs() <= 2. * pred.sigma_m as f64);
        s.matched += 1;
    }
    let n = s.matched as f64;
    let rms = |sq: f64| (sq / n).sqrt();
    println!("{name} paired={}/{} RMS m [baseline,trial]={:?}, [hold,+500ms]={:?}, in 2 sigma [now,future]={:?}",s.matched,s.n,s.err.map(rms),[rms(s.persist),rms(s.forecast)],s.inside);
    if waves.len() == 1 {
        let response = s
            .projected
            .map(|[a, b]| (2. * a.hypot(b) / (n * waves[0].0), b.atan2(a).to_degrees()));
        println!("{name} [(gain, phase lead deg)] {response:?}");
    }
    assert_eq!(s.matched, s.n);
    s
}

#[test]
fn biased_single_frequency_response() {
    for (label, waves, duration) in [
        ("2.4 s", &[(0.10, 2.4, 0.)][..], 84000),
        ("2.8 s", &[(0.10, 2.8, 0.)][..], 84000),
        ("5.0 s", &[(0.10, 5.0, 0.)][..], 90000),
    ] {
        let scores = compare(label, waves, duration, 1071);
        assert!(scores.err[1] < scores.err[0]);
    }
}

#[test]
fn off_grid_encounter_mixture() {
    let scores = compare(
        "mixed",
        &[(0.025, 5.9, 0.8), (0.041, 2.22, 1.4), (0.016, 1.54, 2.1)],
        90000,
        9173,
    );
    assert!(scores.forecast.is_finite() && scores.inside[1] > 0);
}

#[test]
fn impulse_bias_and_gap_do_not_manufacture_forecasts() {
    let mut r = trial();
    let mut baseline = Receiver::default();
    let mut peak = [0f32; 3];
    let mut reference = [0f32; 3];
    let mut settled = [0f32; 2];
    for p in packets(46000, &[], 1873, true) {
        if p.channel as usize == IMU && (30000..30500).contains(&p.capture) {
            continue;
        }
        let now = p.received;
        baseline.receive(p, now, 1);
        r.receive(p, now, 1);
        let b = r.at(now);
        if now < 6000 || (30200..36500).contains(&now) {
            assert!(!b.heave_valid && b.encounter.is_none());
        }
        let k = if now < 10000 {
            0
        } else if now < 20000 {
            1
        } else {
            2
        };
        if let Some(z) = baseline.at(now).heave_m(now) {
            reference[k] = reference[k].max(z.abs());
        }
        if let Some(z) = b.heave_m(now) {
            peak[k] = peak[k].max(z.abs());
            if (18000..20000).contains(&now) {
                settled[0] = settled[0].max(z.abs());
            }
            if (28000..30000).contains(&now) {
                settled[1] = settled[1].max(z.abs());
            }
        }
    }
    println!("absolute peak m [rest,10 m/s² spike,+0.05 m/s² step] baseline {reference:?}, trial {peak:?}, trial 8-10 s later {settled:?}");
    assert!(peak.iter().all(|x| x.is_finite()));
    assert!(settled.iter().all(|&x| x > 0. && x < 0.1));
    assert!(r.estimate.heave_valid);
    assert!(r.at(46500).encounter.is_none());
    assert!(r.history(30400).is_none());
}

#[test]
fn scan_history_tracks_replay_interpolation_and_expiry() {
    let mut r = trial();
    for p in packets(4000, &[], 547, true) {
        r.receive(p, p.received, 1);
    }
    let t = r.estimate.nav_at_ms;
    let recent = r.history(t).unwrap();
    assert_eq!(recent.x, r.estimate.x);
    assert_eq!(recent.yaw, r.estimate.yaw);
    let a = r.history(t - 1500).unwrap();
    let b = r.history(t - 1450).unwrap();
    let mid = r.history(t - 1475).unwrap();
    assert!((mid.x - 0.5 * (a.x + b.x)).abs() < 1e-5);
    assert!(r.history(t - 1501).is_none());
    assert!(r.history(t + 1).is_none());
    assert!(Receiver::legacy().history(0).is_none());
}
