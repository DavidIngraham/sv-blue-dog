//! Replay alternatives using the original 33-tap matched filter.
use crate::{Decode, Lane, shift};
const MIX: [[[i32; 2]; 10]; 2] = [
    [
        [16384, 0],
        [13255, 9630],
        [5063, 15582],
        [-5063, 15582],
        [-13255, 9630],
        [-16384, 0],
        [-13255, -9630],
        [-5063, -15582],
        [5063, -15582],
        [13255, -9630],
    ],
    [
        [16384, 0],
        [-5063, -15582],
        [-13255, 9630],
        [13255, 9630],
        [5063, -15582],
        [-16384, 0],
        [5063, 15582],
        [13255, -9630],
        [-13255, -9630],
        [-5063, 15582],
    ],
];
fn filter(v: &[i16]) -> i16 {
    const TAPS: [i32; 16] = [
        -2, -7, -18, -32, -43, -38, 6, 113, 311, 617, 1033, 1537, 2089, 2625, 3076, 3377,
    ];
    let mut sum = 3482 * i32::from(v[16]);
    for (k, tap) in TAPS.iter().enumerate() {
        sum += tap * (i32::from(v[k]) + i32::from(v[32 - k]));
    }
    (sum / 32768) as i16
}
struct Branch {
    i: [i16; 66],
    q: [i16; 66],
    last: [i32; 2],
    last_sample: Option<u32>,
    lanes: [Lane; 16],
    phase: [u16; 4],
    cursor: usize,
    history: [[i32; 2]; 39],
    sum: [i64; 2],
    hold: [u8; 4],
    reference: [[i32; 2]; 4],
}
impl Branch {
    const EMPTY: Self = Self {
        i: [0; 66],
        q: [0; 66],
        last: [0; 2],
        last_sample: None,
        lanes: [Lane::EMPTY; 16],
        phase: [0, 7812, 15625, 23437],
        cursor: 0,
        history: [[0; 2]; 39],
        sum: [0; 2],
        hold: [0; 4],
        reference: [[0; 2]; 4],
    };
    fn demodulate<const FIXED: bool>(
        &mut self,
        head: usize,
        samples: u32,
        channel: u8,
        sink: &mut impl FnMut(u8, u32, &[u8]),
    ) {
        let (x, y) = (
            i32::from(filter(&self.i[head..])),
            i32::from(filter(&self.q[head..])),
        );
        let [i, q] = core::mem::replace(&mut self.last, [x, y]);
        let cross = (y * i).wrapping_sub(x * q);
        let dot = (x * i).wrapping_add(y * q);
        let bias = (dot / 64) * 5;
        if !FIXED {
            let [a, b] = core::mem::replace(&mut self.history[self.cursor], [cross, dot]);
            self.cursor = (self.cursor + 1) % 39;
            self.sum[0] += i64::from(cross) - i64::from(a);
            self.sum[1] += i64::from(dot) - i64::from(b);
        }
        for p in 0..4 {
            self.phase[p] += 9600;
            if self.phase[p] < 31250 {
                continue;
            }
            self.phase[p] -= 31250;
            let mut levels = [cross > 0, cross > bias, cross > -bias, false];
            if !FIXED {
                if !self.lanes[12 + p].collecting && self.hold[p] == 0 {
                    let a = (self.sum[0] * 9 / 512) as i32;
                    let b = (self.sum[1] / 64) as i32;
                    let k = shift(a, b);
                    self.reference[p] = [a >> k, b >> k];
                }
                self.hold[p] = self.hold[p].saturating_sub(1);
                let [a, b] = self.reference[p];
                let k = shift(cross, dot);
                levels[3] = (cross >> k) * b > (dot >> k) * a;
            }
            for (h, &level) in levels.iter().enumerate().take(if FIXED { 3 } else { 4 }) {
                let lane = &mut self.lanes[p + 4 * h];
                let len = lane.symbol::<false>(level);
                if h == 3 && !lane.collecting && matches!(lane.history & 65535, 0x5555 | 0xaaaa) {
                    self.hold[p] = 10
                }
                if len > 0
                    && self
                        .last_sample
                        .is_none_or(|t| samples.wrapping_sub(t) > 16)
                {
                    self.last_sample = Some(samples);
                    sink(channel, samples, &lane.raw[..len])
                }
            }
        }
    }
}
/// FIXED suppresses the adaptive frequency hypothesis for control experiments.
pub struct Wide<const FIXED: bool> {
    channels: [Branch; 2],
    head: usize,
    osc: usize,
    samples: u32,
}
impl<const FIXED: bool> Default for Wide<FIXED> {
    fn default() -> Self {
        Self {
            channels: [Branch::EMPTY, Branch::EMPTY],
            head: 0,
            osc: 0,
            samples: 0,
        }
    }
}
impl<const FIXED: bool> Decode for Wide<FIXED> {
    fn samples(&self) -> u32 {
        self.samples
    }
    fn pair(&mut self, i: i16, q: i16, sink: &mut impl FnMut(u8, u32, &[u8])) {
        let (i, q) = (i32::from(i), i32::from(q));
        let h = self.head;
        self.samples = self.samples.wrapping_add(1);
        self.head = (h + 1) % 33;
        for (c, ch) in self.channels.iter_mut().enumerate() {
            let [a, b] = MIX[c][self.osc];
            ch.i[h] = ((i * a - q * b) / 32768) as i16;
            ch.i[h + 33] = ch.i[h];
            ch.q[h] = ((q * a + i * b) / 32768) as i16;
            ch.q[h + 33] = ch.q[h];
            if self.samples.is_multiple_of(4) {
                ch.demodulate::<FIXED>(self.head, self.samples, c as u8, sink)
            }
        }
        self.osc = (self.osc + 1) % 10;
    }
}
