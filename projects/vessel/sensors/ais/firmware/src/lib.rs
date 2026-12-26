//! N1 dual-channel receive-only decoder, 161.9875 MHz center, 125 ksample/s.
//! Equalized lean is the onboard profile. Wide and legacy are for paired replay.
//! A discontinuity invalidates partial bursts, queued observations and source time.
#![no_std]
pub mod link;
mod wide;
pub use wide::Wide;
pub mod service;

#[derive(Debug, PartialEq, Eq)]
pub enum Gap {
    Cut,
    Incomplete,
    Overflow,
}
pub trait Decode: Default {
    /// A callback must copy the borrowed bytes before returning and never block.
    fn feed(
        &mut self,
        cut: u8,
        bytes: &[u8],
        sink: &mut impl FnMut(u8, u32, &[u8]),
    ) -> Result<(), Gap> {
        if !matches!(cut, 1 | 2) || bytes.is_empty() || !bytes.len().is_multiple_of(4) {
            *self = Self::default();
            return Err(if matches!(cut, 1 | 2) {
                Gap::Incomplete
            } else {
                Gap::Cut
            });
        }
        let pairs = bytes.as_chunks::<4>().0;
        if cut == 1 {
            self.pairs::<true>(pairs, sink)
        } else {
            self.pairs::<false>(pairs, sink)
        }
        Ok(())
    }
    fn pairs<const BIG: bool>(&mut self, pairs: &[[u8; 4]], sink: &mut impl FnMut(u8, u32, &[u8])) {
        for &p in pairs {
            let [i, q] = unpack::<BIG>(p);
            self.pair(i, q, sink);
        }
    }
    fn pair(&mut self, i: i16, q: i16, sink: &mut impl FnMut(u8, u32, &[u8]));
    fn samples(&self) -> u32;
}

// Keep byte and halfword fields within Thumb-1 immediate offsets. Private
// representation only. No state is persisted or sent by copying structs.
#[repr(C)]
#[derive(Clone, Copy)]
struct Lane {
    history: u32,
    last: bool,
    collecting: bool,
    ones: u8,
    octet: u8,
    bits: u32,
    decoded: u16,
    crc: u16,
    raw: [u8; 41],
}
impl Lane {
    const EMPTY: Self = Self {
        history: 0,
        last: false,
        collecting: false,
        raw: [0; 41],
        ones: 0,
        octet: 0,
        bits: 0,
        decoded: 0,
        crc: 0,
    };
    /// Keep the last eight bits out of the X.25 residue until the closing
    /// flag can be excluded. Bits arrive least-significant first.
    #[inline(never)]
    fn symbol<const LEAN: bool>(&mut self, level: bool) -> usize {
        self.history = (self.history << 1) | u32::from(level == self.last);
        self.last = level;
        if self.collecting {
            self.bits += 1;
            if self.bits > 8 {
                let bit = ((self.history >> 8) & 1) as u8;
                if self.ones == 5 {
                    if bit != 0 {
                        self.collecting = false
                    }
                    self.ones = 0
                } else if self.decoded < 328 {
                    self.ones = if bit != 0 { self.ones + 1 } else { 0 };
                    let index = self.decoded;
                    self.decoded += 1;
                    // HDLC sends the low bit first. Avoid a data-dependent
                    // array lookup on seven of eight accepted symbols. Only
                    // whole octets can enter the FCS or a complete frame.
                    self.octet = (self.octet >> 1) | (bit << 7);
                    if index & 7 == 7 {
                        self.raw[usize::from(index / 8)] = self.octet;
                        let mut x = (self.crc as u8) ^ self.octet;
                        x ^= x << 4;
                        let v = u16::from(x);
                        self.crc = (self.crc >> 8) ^ (v << 8) ^ (v << 3) ^ (v >> 4);
                    }
                } else {
                    self.collecting = false
                }
            }
            if self.history & 255 == 0x7e {
                let valid = self.collecting && self.ones != 5 && self.crc == 0xf0b8;
                self.collecting = false;
                if valid {
                    match (self.decoded, self.raw[0] >> 2) {
                        (184, 1..=3 | 18) => return 21,
                        (328, 19) => return 39,
                        _ => (),
                    }
                }
            } else if self.bits == 408 || self.history & 127 == 127 {
                self.collecting = false
            }
        }
        // Both synchronization words end in the same flag.
        if self.history as u8 != 0x7e {
            return 0;
        }
        let opening = if LEAN {
            matches!(self.history & 0x3ffff, 0x1557e | 0x2aa7e)
        } else {
            matches!(self.history & 0xffff, 0x557e | 0xaa7e)
        };
        if opening {
            self.collecting = true;
            self.bits = 0;
            self.ones = 0;
            self.octet = 0;
            self.decoded = 0;
            self.crc = 0xffff;
        }
        0
    }
}
fn shift(x: i32, y: i32) -> u32 {
    match x.unsigned_abs() | y.unsigned_abs() {
        0..32768 => 0,
        32768..524288 => 4,
        524288..8388608 => 8,
        8388608..134217728 => 12,
        _ => 16,
    }
}

// Keep the per-sample hot state ahead of the large FIR and packet buffers.
#[repr(C)]
struct Channel {
    sum: [i32; 2],
    cursor: usize,
    last: [i16; 2],
    reference: [i32; 2],
    scale: u32,
    hold: u8,
    pending: u8,
    delay: [i32; 3],
    previous: i32,
    clock: u32,
    phase: usize,
    winner: usize,
    length: usize,
    delivered: Option<u32>,
    conflicts: u32,
    lanes: [Lane; 4],
    history: [[i32; 2]; 31],
}
impl Channel {
    const EMPTY: Self = Self {
        history: [[0; 2]; 31],
        sum: [0; 2],
        cursor: 0,
        last: [0; 2],
        reference: [0; 2],
        scale: 0,
        hold: 0,
        delay: [0; 3],
        previous: 0,
        clock: 0,
        phase: 0,
        lanes: [Lane::EMPTY; 4],
        pending: 0,
        winner: 0,
        length: 0,
        delivered: None,
        conflicts: 0,
    };
    #[inline(never)]
    fn demodulate<const EQ: bool>(
        &mut self,
        x: i16,
        y: i16,
        samples: u32,
        channel: u8,
        sink: &mut impl FnMut(u8, u32, &[u8]),
    ) {
        let [i, q] = self.last.map(i32::from);
        self.last = [x, y];
        let (x, y) = (i32::from(x), i32::from(y));
        let cross = (y * i).wrapping_sub(x * q);
        let dot = (x * i).wrapping_add(y * q);
        let phasor = [cross.wrapping_add(16) >> 5, dot.wrapping_add(16) >> 5];
        let old = core::mem::replace(&mut self.history[self.cursor], phasor);
        self.cursor = if self.cursor == 30 {
            0
        } else {
            self.cursor + 1
        };
        self.sum[0] += phasor[0] - old[0];
        self.sum[1] += phasor[1] - old[1];
        if self.hold == 0 {
            let [a, b] = self.sum;
            let a = a.wrapping_add(a >> 3).wrapping_add(a >> 4);
            let n = shift(a, b);
            self.reference = [a >> n, b >> n];
            self.scale = n + 15;
        } else {
            self.hold -= 1
        }
        let n = shift(cross, dot);
        let [a, b] = self.reference;
        let mut soft = (((cross >> n) * b).wrapping_sub((dot >> n) * a)
            >> self.scale.saturating_sub(n))
        .clamp(-32767, 32767);
        if EQ {
            // Remove adjacent pulse tails using a causal three-sample delay.
            // Each word carries two signed samples three ticks apart.
            // Rotate whole words, bringing the oldest low half into the high half.
            let [a, b, c] = self.delay;
            let center = i32::from(c as i16);
            let adjacent = (c >> 16) + soft;
            self.delay = [(c << 16) | (soft & 0xffff), a, b];
            soft = center - (adjacent >> 3);
        }
        let last = core::mem::replace(&mut self.previous, soft);
        if EQ && self.pending != 0 {
            self.pending -= 1;
            if self.pending == 0 && self.length > 0 {
                sink(
                    channel,
                    self.delivered.unwrap(),
                    &self.lanes[self.winner].raw[..self.length],
                );
            }
        }
        // 38.4 kHz phase ticks at 25 kHz. Divide both interpolation
        // weights by 200 exactly. Only the sign of the sum is observed.
        self.clock += 192;
        while self.clock >= 125 {
            self.clock -= 125;
            let elapsed = self.clock as i32;
            let phase = self.phase;
            self.phase = (phase + 1) & 3;
            let lane = &mut self.lanes[phase];
            let len = lane.symbol::<true>(soft * (192 - elapsed) + last * elapsed > 0);
            let training = if EQ {
                matches!(lane.history & 0x3fff, 0x1555 | 0x2aaa)
            } else {
                matches!(lane.history & 0x3ffff, 0x15555 | 0x2aaaa)
            };
            if lane.collecting || training {
                self.hold = if lane.collecting {
                    4
                } else if EQ {
                    39
                } else {
                    27
                }
            }
            if len == 0 {
                continue;
            }
            if !EQ {
                if self.delivered.is_none_or(|d| samples.wrapping_sub(d) > 16) {
                    self.delivered = Some(samples);
                    sink(channel, samples, &lane.raw[..len]);
                }
            } else if self.pending == 0 {
                self.delivered = Some(samples);
                self.pending = 4;
                self.winner = phase;
                self.length = len;
            } else if self.length > 0
                && (self.length != len
                    || self.lanes[self.winner].raw[..len] != self.lanes[phase].raw[..len])
            {
                self.length = 0;
                self.conflicts = self.conflicts.saturating_add(1)
            }
        }
    }
}

/// 21-tap equalized lean detector. The legacy profile is preserved for testing.
pub type Receiver = Lean<true>;
#[repr(C)]
pub struct Lean<const EQ: bool> {
    head: usize,
    samples: u32,
    overload_windows: u32,
    negative: bool,
    rails: u8,
    observed: u8,
    i: [i32; 70],
    q: [i32; 70],
    channels: [Channel; 2],
}
impl<const EQ: bool> Default for Lean<EQ> {
    fn default() -> Self {
        Self::new()
    }
}
impl<const EQ: bool> Lean<EQ> {
    pub const fn new() -> Self {
        Self {
            i: [0; 70],
            q: [0; 70],
            head: 0,
            negative: false,
            samples: 0,
            channels: [Channel::EMPTY, Channel::EMPTY],
            rails: 0,
            observed: 0,
            overload_windows: 0,
        }
    }
    pub fn overload_windows(&self) -> u32 {
        self.overload_windows
    }
    pub fn conflicts(&self) -> [u32; 2] {
        [self.channels[0].conflicts, self.channels[1].conflicts]
    }
    fn overload(&mut self, i: i16, q: i16) {
        if !(-32752..32752).contains(&i) || !(-32752..32752).contains(&q) {
            self.rails += 1
        }
        self.observed += 1;
        if self.observed < 32 {
            return;
        }
        if self.rails >= 8 {
            self.overload_windows = self.overload_windows.saturating_add(1);
            for c in 0..2 {
                if self.channels[c].sum[1] < self.channels[1 - c].sum[1] >> 3 {
                    for lane in &mut self.channels[c].lanes {
                        lane.collecting = false
                    }
                }
            }
        }
        self.rails = 0;
        self.observed = 0;
    }
}

/// Group the 21 nonzero symmetric taps into the five mixer phases.
#[inline(never)]
fn polyphase(v: &[i32]) -> [i32; 5] {
    let v = &v[..33];
    [
        (1089 * v[10] - 3296 * v[15] + 2093 * v[20] - 96 * v[25] + 8192) >> 14,
        // The symmetric phase uses signed 16-bit inputs carried as i32.
        // Group equal taps without changing roundoff (maximum 215,097,344).
        (-14 * (v[6] + v[26]) + 1573 * (v[11] + v[21]) - 3390 * v[16] + 8192) >> 14,
        (-96 * v[7] + 2093 * v[12] - 3296 * v[17] + 1089 * v[22] + 8192) >> 14,
        (-309 * v[8] + 2602 * v[13] - 3022 * v[18] + 657 * v[23] + 8192) >> 14,
        (-657 * v[9] + 3022 * v[14] - 2602 * v[19] + 309 * v[24] + 8192) >> 14,
    ]
}
fn mix([a, b, c, d, e]: [i32; 5]) -> [i32; 4] {
    [
        5063 * (a - b) - 13255 * (c + e) - 16384 * d,
        15582 * (a + b) + 9630 * (c - e),
        13255 * (b - a) + 5063 * (c + e) - 16384 * d,
        9630 * (a + b) - 15582 * (c - e),
    ]
}
impl<const EQ: bool> Decode for Lean<EQ> {
    fn samples(&self) -> u32 {
        self.samples
    }
    fn pairs<const BIG: bool>(
        &mut self,
        mut pairs: &[[u8; 4]],
        sink: &mut impl FnMut(u8, u32, &[u8]),
    ) {
        // Process five IQ pairs per decimated output. Partial groups carry
        // across DMA halves and retain the exact sample clock on either cut.
        while !self.head.is_multiple_of(5) && !pairs.is_empty() {
            let [i, q] = unpack::<BIG>(pairs[0]);
            self.pair(i, q, sink);
            pairs = &pairs[1..];
        }
        let (groups, tail) = pairs.as_chunks::<5>();
        // SAFETY: every bit pattern is a valid u32. Borrow only immutable
        // complete, aligned groups. A misaligned DMA slice stays byte based.
        let (prefix, words, suffix) = unsafe { groups.align_to::<[u32; 5]>() };
        if prefix.is_empty() && suffix.is_empty() {
            for group in words {
                let data = group.map(|word| {
                    let w = if BIG { word.to_be() } else { word.to_le() };
                    let halves = [w as i16, (w >> 16) as i16];
                    if BIG { [halves[1], halves[0]] } else { halves }
                });
                self.group(data, sink);
            }
        } else {
            for group in groups {
                self.group(group.map(unpack::<BIG>), sink);
            }
        }
        for &p in tail {
            let [i, q] = unpack::<BIG>(p);
            self.pair(i, q, sink);
        }
    }
    fn pair(&mut self, i: i16, q: i16, sink: &mut impl FnMut(u8, u32, &[u8])) {
        self.single(i, q, sink);
    }
}

impl<const EQ: bool> Lean<EQ> {
    #[inline(always)]
    fn group(&mut self, data: [[i16; 2]; 5], sink: &mut impl FnMut(u8, u32, &[u8])) {
        let h = self.head;
        let iv = &mut self.i[h..h + 40];
        let qv = &mut self.q[h..h + 40];
        for (n, [i, q]) in data.into_iter().enumerate() {
            iv[n] = i.into();
            iv[n + 35] = i.into();
            qv[n] = q.into();
            qv[n + 35] = q.into();
        }
        self.head = if h == 30 { 0 } else { h + 5 };
        self.samples = self.samples.wrapping_add(5);
        self.decimate(data[4][0], data[4][1], sink);
    }
    fn single(&mut self, i: i16, q: i16, sink: &mut impl FnMut(u8, u32, &[u8])) {
        let h = self.head;
        self.i[h] = i.into();
        self.i[h + 35] = i.into();
        self.q[h] = q.into();
        self.q[h + 35] = q.into();
        self.samples = self.samples.wrapping_add(1);
        self.head = if h == 34 { 0 } else { h + 1 };
        if !self.head.is_multiple_of(5) {
            return;
        }
        self.decimate(i, q, sink)
    }
}
#[inline(always)]
fn unpack<const BIG: bool>([a, b, c, d]: [u8; 4]) -> [i16; 2] {
    if BIG {
        [i16::from_be_bytes([a, b]), i16::from_be_bytes([c, d])]
    } else {
        [i16::from_le_bytes([a, b]), i16::from_le_bytes([c, d])]
    }
}
impl<const EQ: bool> Lean<EQ> {
    #[inline(never)]
    fn decimate(&mut self, i: i16, q: i16, sink: &mut impl FnMut(u8, u32, &[u8])) {
        if EQ {
            self.overload(i, q)
        }
        let [ar, br, cr, dr] = mix(polyphase(&self.i[self.head + 2..]));
        let [ai, bi, ci, di] = mix(polyphase(&self.q[self.head + 2..]));
        let sign = if self.negative { -1 } else { 1 };
        self.negative = !self.negative;
        for (c, [x, y]) in [[ar - bi, ai + br], [cr - di, ci + dr]]
            .into_iter()
            .enumerate()
        {
            let limit = 1 << 24;
            let n = if ((x + limit) as u32 | (y + limit) as u32) < 2 * limit as u32 {
                13
            } else {
                16
            };
            let component = |z: i32| (sign * ((z + (1 << (n - 1))) >> n)) as i16;
            self.channels[c].demodulate::<EQ>(
                component(x),
                component(y),
                self.samples,
                c as u8,
                sink,
            )
        }
    }
}
