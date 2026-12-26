//! W1F1 UART framing, LE header and independently checksummed diagnostic payload.
//! Frame time wraps modulo 2^32 microseconds. Never infer a clock epoch here.
use crate::Observation;

pub const MAX_CYCLES: u32 = 480_000;
/// W1F1 board timing, all elapsed values in microseconds. The slot starts
/// channel selection. ADC sampling and acoustic launch follow that step.
pub const FIRST_SLOT_US: u32 = 2_000;
pub const SLOT_US: u32 = 3_000;
pub const SETTLE_US: u32 = 100;
pub const CLOCK_MHZ: u32 = 80;
pub const UART_DIVISOR: u32 = 694;
pub const EDGE_BYTES: usize = 60;

/// Ideal lower elapsed time from the command's start timestamp to a
/// complete 7/23 reply. Use the measured DSP cycles from the CRC-checked
/// header, final 1 MHz ADC block and all 8N1 UART symbols. Board setup,
/// interrupt latency and host dispatch can only increase the delay.
pub fn earliest_edge_us(cycles: u32) -> Option<u32> {
    if cycles > MAX_CYCLES {
        return None;
    }
    let finish =
        FIRST_SLOT_US + (crate::SHOTS as u32 - 1) * SLOT_US + SETTLE_US + crate::SAMPLES as u32;
    Some(finish + (cycles + 10 * EDGE_BYTES as u32 * UART_DIVISOR).div_ceil(CLOCK_MHZ))
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Command(u8);
impl Command {
    pub fn new(cmd: u8) -> Option<Self> {
        (cmd >= 128 || cmd < 32 && cmd & 15 <= 7).then_some(Self(cmd))
    }
    pub fn raw(self) -> u8 {
        self.0
    }
    pub fn swapped(self) -> bool {
        if self.0 >= 128 {
            self.0 & 1 != 0
        } else {
            self.0 & 16 != 0
        }
    }
    pub fn op(self) -> u8 {
        if self.0 >= 128 { 1 } else { self.0 & 15 }
    }
    pub fn evaluation(self) -> u8 {
        if self.0 >= 128 {
            self.0
        } else if self.op() == 7 {
            2
        } else {
            self.op()
        }
    }
    pub fn measurement(self) -> Self {
        Self(2 | (self.0 & 16))
    }
}
#[derive(Default)]
pub struct Parser {
    step: u8,
    cmd: u8,
    last: u32,
}
impl Parser {
    pub fn push(&mut self, b: u8, us: u32) -> Option<Command> {
        if us.wrapping_sub(self.last) > 10_000 {
            self.step = 0
        }
        self.last = us;
        match self.step {
            0 => self.step = u8::from(b == 0xa5),
            1 => {
                self.cmd = b;
                self.step = 2
            }
            _ => {
                self.step = 0;
                if b == !self.cmd {
                    return Command::new(self.cmd);
                }
            }
        }
        None
    }
}
pub fn checksum(data: &[u8]) -> u32 {
    let mut c = u32::MAX;
    for &b in data {
        c ^= u32::from(b);
        for _ in 0..8 {
            c = (c >> 1) ^ if c & 1 != 0 { 0xedb8_8320 } else { 0 }
        }
    }
    !c
}
pub fn header(
    cmd: Command,
    serial: u32,
    start_us: u32,
    out: &Observation,
    cycles: u32,
) -> [u8; 32] {
    let mut bytes = [0; 32];
    let valid = out.status == 0;
    let fields = [
        0x31463157,
        serial,
        start_us,
        out.status | u32::from(cmd.raw()) << 8,
        if valid { out.x.to_bits() } else { 0 },
        if valid { out.y.to_bits() } else { 0 },
        cycles,
    ];
    for (dst, v) in bytes.as_chunks_mut::<4>().0.iter_mut().zip(fields) {
        dst.copy_from_slice(&v.to_le_bytes())
    }
    let c = checksum(&bytes[..28]);
    bytes[28..].copy_from_slice(&c.to_le_bytes());
    bytes
}

/// Append the diagnostic payload to a W1F1 header. Both CRCs cover wire
/// bytes in transmit order. A rejected observation sends the header alone.
pub fn edge_payload(edges: [f32; 6]) -> [u8; 28] {
    let mut payload = [0; 28];
    for (slot, edge) in payload[..24].as_chunks_mut::<4>().0.iter_mut().zip(edges) {
        slot.copy_from_slice(&edge.to_le_bytes());
    }
    let crc = checksum(&payload[..24]);
    payload[24..].copy_from_slice(&crc.to_le_bytes());
    payload
}

#[derive(Debug, PartialEq)]
pub struct EdgePacket {
    pub serial: u32,
    pub start_us: u32,
    pub dsp_cycles: u32,
    pub swapped: bool,
    /// Signed AC, DB, AD, CB in m/s, reciprocal spread and peak delay in us.
    pub values: [f32; 6],
}
/// Validate the proposed 7/23 diagnostic with both CRCs and W1F checks.
/// VC1 must also validate command echo, freshness, absolute time and epoch.
pub fn decode_edges(bytes: &[u8]) -> Option<EdgePacket> {
    if bytes.len() != EDGE_BYTES || &bytes[..4] != b"W1F1" {
        return None;
    }
    let word = |i: usize| u32::from_le_bytes(bytes[4 * i..4 * i + 4].try_into().unwrap());
    if !matches!(word(3), 0x700 | 0x1700)
        || word(6) > MAX_CYCLES
        || checksum(&bytes[..28]) != word(7)
        || checksum(&bytes[32..56]) != word(14)
    {
        return None;
    }
    let values = core::array::from_fn(|i| f32::from_bits(word(i + 8)));
    let [a, b, c, d, spread, peak] = values;
    let x = f32::from_bits(word(4));
    let y = f32::from_bits(word(5));
    if !values.iter().all(|v| v.is_finite())
        || values[..4].iter().any(|v| v.abs() > 32.)
        || !(0.0..=0.28).contains(&spread)
        || !(0.0..=11.).contains(&peak)
        || (a - b).abs().max((c - d).abs()) > 0.4
        || x != (a + b) * 0.5
        || y != (c + d) * 0.5
        || x * x + y * y > 484.
    {
        return None;
    }
    Some(EdgePacket {
        serial: word(1),
        start_us: word(2),
        dsp_cycles: word(6),
        swapped: word(3) == 0x1700,
        values,
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn framing() {
        let mut p = Parser::default();
        assert!(p.push(165, u32::MAX).is_none());
        assert!(p.push(7, 5).is_none());
        assert_eq!(p.push(248, 6), Command::new(7));
        p.push(165, 10);
        p.push(7, 11);
        assert!(p.push(248, 10_012).is_none());
        assert!(Command::new(8).is_none());
        assert_eq!(checksum(b"123456789"), 0xcbf43926);
    }
    #[test]
    fn edges_fail_closed() {
        let cmd = Command::new(23).unwrap();
        let o = Observation {
            x: 2.,
            y: -3.,
            ..Observation::default()
        };
        let mut v = [0u8; 60];
        v[..32].copy_from_slice(&header(cmd, 42, 123, &o, MAX_CYCLES));
        for (i, x) in [2f32, 2., -3., -3., 0.25, 11.].iter().enumerate() {
            v[32 + 4 * i..36 + 4 * i].copy_from_slice(&x.to_le_bytes())
        }
        let c = checksum(&v[32..56]);
        v[56..].copy_from_slice(&c.to_le_bytes());
        assert!(decode_edges(&v).unwrap().swapped);
        for i in 0..60 {
            let mut f = v;
            f[i] ^= 1;
            assert!(decode_edges(&f).is_none());
            assert!(decode_edges(&v[..i]).is_none())
        }
        v[..32].copy_from_slice(&header(cmd, 42, 123, &o, MAX_CYCLES + 1));
        assert!(decode_edges(&v).is_none());
        v[..32].copy_from_slice(&header(
            cmd,
            42,
            123,
            &Observation { status: 32, ..o },
            12000,
        ));
        assert!(decode_edges(&v).is_none());
    }
}
