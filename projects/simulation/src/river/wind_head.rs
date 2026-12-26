//! Host/WASM W1G fixture. The plant supplies reciprocal delay offsets in us.
//! Only a decoded serial reply can supply measurements to the packet scheduler.
use blue_wind::{wire, Capture, Observation, Reference, Sequence, BAD_FRAME, SAMPLES};

#[derive(Clone, Copy, Debug, serde::Deserialize, serde::Serialize)]
pub enum Backend {
    Behavioral,
    Firmware,
}

#[derive(Default)]
pub(super) struct Head {
    reference: Reference,
    serial: u32,
}

// ADC1/ADC2 by shot: AC AD, CA CB, BD BC, DB DA. The plant stores
// reciprocal pairs AC CA, DB BD, AD DA, CB BC in that order.
const LANES: [usize; 8] = [0, 4, 1, 6, 3, 7, 2, 5];

/// Synthetic 1 MHz paired captures. An eight-cycle 40 kHz burst through
/// two identical 50 us poles. No calibrated noise or multipath claim.
/// Travel time is relative to the same still-air reference as the DSP.
fn capture(delays: [f64; 8], blank: bool) -> Box<Capture> {
    let mut adc = Box::new([[0x0800_0800; SAMPLES]; 4]);
    if blank {
        return adc;
    }
    let pulse = |us: f64| {
        let z = us.max(0.) / 50.;
        1. - (1. + z) * (-z).exp()
    };
    let still = (0.03_f64.powi(2) / 2. + 0.058_f64.powi(2)).sqrt() * 1e6 / 343.;
    for (lane, index) in LANES.into_iter().enumerate() {
        let flight = still + delays[index];
        let carrier: [f64; 25] = core::array::from_fn(|i| {
            400. * ((i as f64 - flight) * std::f64::consts::TAU / 25.).cos()
        });
        for (i, pair) in adc[lane / 2].iter_mut().enumerate() {
            let age = i as f64 - flight;
            let echo = carrier[i % 25] * (pulse(age) - pulse(age - 200.));
            let value = (2048. + echo).round() as u32;
            let shift = (lane % 2) * 16;
            *pair = (*pair & !(0xffff << shift)) | (value << shift);
        }
    }
    adc
}

impl Head {
    fn shot(&mut self, op: u8, delays: [f64; 8], blank: bool) -> Observation {
        self.serial = self.serial.wrapping_add(1);
        let mut sequence = Sequence::new(self.serial, false);
        let samples = capture(delays, blank);
        for (i, row) in samples.iter().enumerate() {
            sequence.complete(self.serial, i, row.len(), false);
        }
        self.reference.evaluate(&samples, &sequence, op)
    }

    /// A fresh head starts with its own synthetic blank and still references.
    /// Acquisition time wraps like the device timer. The enclosing scheduler
    /// handles latency and freshness using the full local monotonic clock.
    pub fn measure(
        &mut self,
        backend: Backend,
        ms: u64,
        delays: [f64; 8],
        modeled: [f32; 6],
        blank: bool,
    ) -> (Vec<u8>, Option<[f32; 6]>) {
        let start = ms.wrapping_mul(1000) as u32;
        let mut parser = wire::Parser::default();
        let cmd = [0xa5, 7, !7u8]
            .into_iter()
            .find_map(|b| parser.push(b, start))
            .unwrap();
        let (mut out, edges) = match backend {
            Backend::Firmware => {
                if !self.reference.calibrated(false) {
                    self.shot(0, [0.; 8], true);
                    self.shot(1, [0.; 8], false);
                }
                let out = self.shot(cmd.evaluation(), delays, blank);
                (out, self.reference.edges(&out, cmd.swapped()))
            }
            Backend::Behavioral => {
                // Same boot sequence and UART as the calibrated head, without ADC work.
                self.serial = self.serial.wrapping_add(1);
                let [a, b, c, d, spread, peak] = modeled;
                let mut out = Observation {
                    x: (a + b) * 0.5,
                    y: (c + d) * 0.5,
                    ..Default::default()
                };
                if blank {
                    out.reject(blue_wind::WEAK);
                } else if (a - b).abs().max((c - d).abs()) > 0.4 || spread > 0.28 {
                    out.reject(blue_wind::DISAGREE);
                } else if peak > 11.
                    || out.x * out.x + out.y * out.y > 484.
                    || modeled.iter().any(|v| !v.is_finite())
                    || modeled[..4].iter().any(|v| v.abs() > 32.)
                {
                    out.reject(blue_wind::RANGE);
                }
                (out, (out.status == 0).then_some(modeled))
            }
        };
        if edges.is_none() && out.status == 0 {
            out.reject(BAD_FRAME);
        }
        let mut bytes = wire::header(cmd, self.serial, start, &out, 0).to_vec();
        if let Some(values) = edges {
            bytes.extend(wire::edge_payload(values));
        }
        let received = wire::decode_edges(&bytes)
            .filter(|p| p.start_us == start && p.serial == self.serial && !p.swapped)
            .map(|p| p.values);
        (bytes, received)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reciprocal_order_rejection_and_reacquisition() {
        let mut head = Head::default();
        let mut measure =
            |ms, offsets, blank| head.measure(Backend::Firmware, ms, offsets, [0.; 6], blank);
        let offsets = [-0.54, 0.54, -0.54, 0.54, 0.72, -0.72, 0.72, -0.72];
        let (bytes, packet) = measure(0, offsets, false);
        let edges = packet.unwrap_or_else(|| panic!("{bytes:?}"));
        for (actual, expected) in edges[..4].iter().zip([3., 3., -4., -4.]) {
            assert!((actual - expected).abs() < 0.05, "{edges:?}");
        }
        let (lost, result) = measure(500, offsets, true);
        assert!(result.is_none() && lost.len() == 32 && u32::from(lost[12]) == blue_wind::WEAK);
        let mut crossed = offsets;
        crossed.swap(2, 3);
        let (bad, result) = measure(1000, crossed, false);
        assert!(result.is_none() && u32::from(bad[12]) == blue_wind::DISAGREE);
        let (good, result) = measure(4_294_968, offsets, false);
        assert_eq!(result, Some(edges));
        assert_eq!(wire::decode_edges(&good).unwrap().start_us, 704);
    }
}
