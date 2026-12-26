//! N1 receive-only proposed bench framing. Detection sample indexes include
//! filter latency. Clock mapping, duplicate suppression and AIS track age
//! remain separate responsibilities of the vessel.
pub const HEALTH: u8 = 2;
pub const SAMPLE_GAP: u8 = 1;
pub const QUEUE_LOSS: u8 = 2;
pub const CLOCK_LOSS: u8 = 4;
pub const RADIO_FAULT: u8 = 8;
const MAX: usize = 56;
pub const WIRE: usize = 2 * MAX + 2;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Record<'a> {
    pub epoch: u32,
    pub sequence: u32,
    pub sample: u32,
    pub channel: u8,
    pub faults: u8,
    pub payload: &'a [u8],
}
#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Length,
    Version,
    Shape,
    Checksum,
    Framing,
}
fn crc(bytes: &[u8]) -> u16 {
    let mut c = 0xffffu16;
    for &b in bytes {
        c ^= u16::from(b) << 8;
        for _ in 0..8 {
            c = (c << 1) ^ if c & 0x8000 != 0 { 0x1021 } else { 0 };
        }
    }
    c
}

impl<'a> Record<'a> {
    fn valid(&self) -> bool {
        matches!(
            (
                self.channel,
                self.payload.len(),
                self.payload.first().map(|b| b >> 2)
            ),
            (HEALTH, 0, None) | (0..=1, 21, Some(1..=3 | 18)) | (0..=1, 39, Some(19))
        )
    }
    pub fn encode(&self, dst: &mut [u8; MAX]) -> Result<usize, Error> {
        if !self.valid() {
            return Err(Error::Shape);
        }
        let n = self.payload.len() + 15;
        dst[..3].copy_from_slice(&[1, self.channel, self.faults]);
        dst[3..7].copy_from_slice(&self.epoch.to_le_bytes());
        dst[7..11].copy_from_slice(&self.sequence.to_le_bytes());
        dst[11..15].copy_from_slice(&self.sample.to_le_bytes());
        dst[15..n].copy_from_slice(self.payload);
        let checksum = crc(&dst[..n]);
        dst[n..n + 2].copy_from_slice(&checksum.to_le_bytes());
        Ok(n + 2)
    }
    pub fn decode(bytes: &'a [u8]) -> Result<Self, Error> {
        if !(17..=MAX).contains(&bytes.len()) {
            return Err(Error::Length);
        }
        let n = bytes.len() - 2;
        if bytes[0] != 1 {
            return Err(Error::Version);
        }
        if crc(&bytes[..n]) != u16::from_le_bytes([bytes[n], bytes[n + 1]]) {
            return Err(Error::Checksum);
        }
        let field = |i: usize| u32::from_le_bytes(bytes[i..i + 4].try_into().unwrap());
        let record = Record {
            channel: bytes[1],
            faults: bytes[2],
            epoch: field(3),
            sequence: field(7),
            sample: field(11),
            payload: &bytes[15..n],
        };
        record.valid().then_some(record).ok_or(Error::Shape)
    }
    pub fn write(&self, dst: &mut [u8; WIRE]) -> Result<usize, Error> {
        let mut raw = [0; MAX];
        let n = self.encode(&mut raw)?;
        dst[0] = 0x7e;
        let mut i = 1;
        for &b in &raw[..n] {
            if matches!(b, 0x7d | 0x7e) {
                dst[i] = 0x7d;
                i += 1;
                dst[i] = b ^ 32
            } else {
                dst[i] = b
            }
            i += 1;
        }
        dst[i] = 0x7e;
        Ok(i + 1)
    }
    /// AIS units are retained, including speed 1022 (at least 102.2 knots)
    /// and seconds 60..63. Missing values become None. Reserved codes fail.
    pub fn position(&self) -> Option<Position> {
        if !self.valid() || self.channel == HEALTH {
            return None;
        }
        let kind = self.payload[0] >> 2;
        let field = |start: usize, bits: usize| {
            (start..start + bits).fold(0u32, |v, i| {
                v << 1 | u32::from((self.payload[i / 8] >> (7 - i % 8)) & 1)
            })
        };
        let coord = |i, bits| (field(i, bits) << (32 - bits)) as i32 >> (32 - bits);
        let mmsi = field(8, 30);
        let s = if kind <= 3 { 50 } else { 46 };
        let speed = field(s, 10) as u16;
        let lon = coord(s + 11, 28);
        let lat = coord(s + 39, 27);
        let course = field(s + 66, 12) as u16;
        let heading = field(s + 78, 9) as u16;
        let second = field(s + 87, 6) as u8;
        if !(1..=999_999_999).contains(&mmsi)
            || course > 3600
            || heading > 359 && heading != 511
            || lon.abs() > 180 * 600000 && lon != 181 * 600000
            || lat.abs() > 90 * 600000 && lat != 91 * 600000
        {
            return None;
        }
        Some(Position {
            kind,
            mmsi,
            second,
            lon_lat: (lon != 181 * 600000 && lat != 91 * 600000).then_some((lon, lat)),
            speed: (speed != 1023).then_some(speed),
            course: (course != 3600).then_some(course),
            heading: (heading != 511).then_some(heading),
        })
    }
}

/// Coordinates in 1/600000 degree, speed in 0.1 knots, course in tenths
/// of a degree, heading in whole degrees.
#[derive(Debug, PartialEq, Eq)]
pub struct Position {
    pub kind: u8,
    pub mmsi: u32,
    pub second: u8,
    pub lon_lat: Option<(i32, i32)>,
    pub speed: Option<u16>,
    pub course: Option<u16>,
    pub heading: Option<u16>,
}
pub struct Reader {
    bytes: [u8; MAX],
    n: usize,
    started: bool,
    escape: bool,
}
impl Default for Reader {
    fn default() -> Self {
        Self {
            bytes: [0; MAX],
            n: 0,
            started: false,
            escape: false,
        }
    }
}
impl Reader {
    /// Returned payload borrows the reader. On framing/CRC error or local
    /// timeout invalidate the Link before consuming further bytes.
    pub fn push(&mut self, byte: u8) -> Result<Option<Record<'_>>, Error> {
        if byte == 0x7e {
            self.started = true;
            let n = core::mem::take(&mut self.n);
            if core::mem::take(&mut self.escape) {
                return Err(Error::Framing);
            }
            if n == 0 {
                return Ok(None);
            }
            return Record::decode(&self.bytes[..n]).map(Some);
        }
        if !self.started {
            return Ok(None);
        }
        if self.n == MAX || self.escape && !matches!(byte, 0x5d | 0x5e) {
            *self = Self::default();
            return Err(Error::Framing);
        }
        if !self.escape && byte == 0x7d {
            self.escape = true;
            return Ok(None);
        }
        self.bytes[self.n] = if self.escape { byte ^ 32 } else { byte };
        self.n += 1;
        self.escape = false;
        Ok(None)
    }
}
#[derive(Default)]
pub struct Link {
    cursor: Option<(u32, u32)>,
    available: bool,
}
impl Link {
    pub fn available(&self) -> bool {
        self.available
    }
    pub fn invalidate(&mut self) {
        *self = Self::default()
    }
    /// Synchronization requires a heartbeat. Only a fresh position may
    /// restore availability. Loss of clock, framing or continuity revokes it.
    pub fn accept(
        &mut self,
        input: Option<Record<'_>>,
        clock_valid: bool,
        fresh: bool,
    ) -> Option<Position> {
        let Some(r) = input.filter(|r| clock_valid && r.faults == 0 && r.valid()) else {
            self.invalidate();
            return None;
        };
        let current = (r.epoch, r.sequence);
        if self.cursor != Some((r.epoch, r.sequence.wrapping_sub(1))) {
            self.available = false;
            self.cursor = (r.channel == HEALTH).then_some(current);
            return None;
        }
        self.cursor = Some(current);
        if !fresh {
            self.available = false;
            return None;
        }
        if r.channel == HEALTH {
            return None;
        }
        // A new unavailable or invalid fix cannot leave a previous contact
        // qualified as current. A heartbeat alone cannot recover a lost fix.
        self.available = false;
        let p = r.position()?;
        p.lon_lat?;
        self.available = true;
        Some(p)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn escaping_and_epoch() {
        let mut buf = [0; WIRE];
        let health = Record {
            channel: HEALTH,
            epoch: 0x7d7e,
            sequence: u32::MAX,
            sample: 456,
            faults: 0,
            payload: &[],
        };
        let n = health.write(&mut buf).unwrap();
        let mut reader = Reader::default();
        let mut link = Link::default();
        for &b in &buf[..n - 1] {
            assert_eq!(reader.push(b), Ok(None))
        }
        let msg = reader.push(buf[n - 1]).unwrap();
        assert_eq!(msg, Some(health));
        assert_eq!(link.accept(msg, true, true), None);
        let mut data = [0u8; 21];
        data[0] = 4;
        data[4] = 4;
        let report = Record {
            sequence: 0,
            channel: 0,
            payload: &data,
            ..health
        };
        assert_eq!(link.accept(Some(report), true, true).unwrap().mmsi, 1);
        assert!(link.available());
        let stale = Record {
            sequence: 1,
            ..report
        };
        assert_eq!(link.accept(Some(stale), true, false), None);
        assert!(!link.available());
        assert_eq!(
            link.accept(
                Some(Record {
                    sequence: 2,
                    ..health
                }),
                true,
                true
            ),
            None
        );
        assert!(!link.available());
        assert!(
            link.accept(
                Some(Record {
                    sequence: 3,
                    ..report
                }),
                true,
                true
            )
            .is_some()
        );
        assert!(link.available());
        let mut unavailable = data;
        unavailable[4] = 0;
        assert_eq!(
            link.accept(
                Some(Record {
                    sequence: 4,
                    payload: &unavailable,
                    ..report
                }),
                true,
                true
            ),
            None
        );
        assert!(!link.available());
        assert!(link.accept(Some(report), true, true).is_none());
        assert!(!link.available());
        assert!(link.accept(Some(health), true, true).is_none());
        assert!(link.accept(Some(report), true, false).is_none());
        assert!(!link.available());
        assert!(link.accept(None, false, true).is_none());
        assert!(reader.push(0x7d).is_ok());
        assert_eq!(reader.push(1), Err(Error::Framing));
        buf[1] = 2;
        for &b in &buf[..n - 1] {
            assert_eq!(reader.push(b), Ok(None))
        }
        assert_eq!(reader.push(0x7e), Err(Error::Version));
    }
}
