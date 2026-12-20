//! Analytic echo pulses. The reference geometry is the fixed W1F protocol
//! fixture, not a physical calibration. Compare the full status and diagnostics.
use blue_wind::{Capture, Observation, Reference, SAMPLES, SHOTS, Sequence, wire::*};
use std::f64::consts::{FRAC_1_SQRT_2, TAU};

#[repr(C)]
struct CSequence {
    next: u32,
    swap: u32,
    epoch: u32,
}
#[repr(C)]
struct CReference {
    traces: [f32; 768],
    stage: u32,
    swap: u32,
    still_us: f32,
}
unsafe extern "C" {
    fn evaluate(
        state: &mut CReference,
        capture: &Capture,
        sequence: &CSequence,
        op: u32,
        out: &mut Observation,
    );
}

fn echo(swap: bool, amplitude: f64, xy: [f64; 2], bias: f64) -> Capture {
    let [x, y] = xy;
    let along = [x, y, -x, y, -x, -y, x, -y];
    let span = 0.03 * FRAC_1_SQRT_2;
    let length = span * span + 0.058 * 0.058;
    let q = 343. * 343. - x * x - y * y;
    let step = |age: f64| {
        let t = age.max(0.) / 45.;
        1. - (1. + t) * (-t).exp()
    };
    let mut raw = [[0; SAMPLES]; SHOTS];
    for k in 0..8 {
        let path = k ^ usize::from(swap);
        let v = along[path] * span;
        let time = 1e6 * ((v * v + q * length).sqrt() - v) / q + if path == 0 { bias } else { 0. };
        for (i, sample) in raw[k / 2].iter_mut().enumerate() {
            let age = i as f64 - time;
            let pulse = (TAU * age / 25.).cos() * (step(age) - step(age - 200.));
            let adc = (2048. + amplitude * pulse).round() as u32;
            *sample |= adc << (16 * (k % 2));
        }
    }
    raw
}

#[test]
fn calibration_reciprocals_and_failures() {
    for swap in [false, true] {
        let mut state = Reference::default();
        let mut golden = CReference {
            traces: [0.; 768],
            stage: 0,
            swap: 0,
            still_us: 0.,
        };
        let mut cases = vec![
            (0, echo(swap, 0., [0., 0.], 0.)),
            (1, echo(swap, 400., [0., 0.], 0.)),
        ];
        for xy in [
            [3., -4.],
            [-4., 2.],
            [0., 0.],
            [12., 8.],
            [-21., 0.],
            [22., 12.],
        ] {
            cases.push((2, echo(swap, 400., xy, 0.)))
        }
        cases.push((2, echo(swap, 400., [3., -4.], 0.45)));
        cases.push((2, echo(swap, 0., [0., 0.], 0.)));
        cases.push((2, [[0; SAMPLES]; 4]));
        cases.push((1, echo(swap, 0., [0., 0.], 0.)));
        cases.push((2, echo(swap, 400., [0., 0.], 0.)));
        for (i, (op, raw)) in cases.into_iter().enumerate() {
            let epoch = i as u32;
            let mut seq = Sequence::new(epoch, swap);
            for k in 0..SHOTS {
                assert!(seq.complete(epoch, k, SAMPLES, false))
            }
            let o = state.evaluate(&raw, &seq, op);
            let mut c = Observation::default();
            let token = CSequence {
                next: 4,
                swap: swap.into(),
                epoch,
            };
            // SAFETY: the arrays, reference, sequence and output exactly match wind.h.
            unsafe { evaluate(&mut golden, &raw, &token, op.into(), &mut c) }
            assert_eq!(o.status, c.status, "case {i} swapped={swap}");
            for (x, y) in o
                .delay
                .into_iter()
                .chain([o.x, o.y, o.min_match, o.mismatch])
                .zip(
                    c.delay
                        .into_iter()
                        .chain([c.x, c.y, c.min_match, c.mismatch]),
                )
            {
                assert!((x - y).abs() < 0.0003, "diagnostic {x} != {y}");
            }
            if o.status != 0 {
                assert!(state.edges(&o, swap).is_none());
                assert_eq!((o.x, o.y), (0., 0.));
            }
            if i == 2 {
                assert_eq!(o.status, 0);
                let cmd = Command::new(if swap { 23 } else { 7 }).unwrap();
                let e = state.edges(&o, swap).unwrap();
                let mut packet = [0; 60];
                packet[..32].copy_from_slice(&header(cmd, 44, 1234, &o, MAX_CYCLES));
                for (dst, v) in packet[32..56].as_chunks_mut::<4>().0.iter_mut().zip(e) {
                    *dst = v.to_le_bytes()
                }
                let crc = checksum(&packet[32..56]);
                packet[56..].copy_from_slice(&crc.to_le_bytes());
                let decoded = decode_edges(&packet).unwrap();
                assert_eq!(decoded.swapped, swap);
                for (v, want) in decoded.values[..4].iter().zip([3., 3., -4., -4.]) {
                    assert!((v - want).abs() < 0.08)
                }
            }
            if i >= 7 {
                assert_ne!(o.status, 0)
            }
        }
    }
}
