//! BD02 streaming chart reader and bounded global planner.
//!
//! Data are immutable for a mount. The storage driver must return an error on
//! short reads or media change. Mount and search run before motion is granted.
//! Only decoded tiles, a route and small counters persist during a voyage.
//! All coordinates passed to Passage after construction are local ENU metres.
use crate::{angle, geography::Policy, Belief};
use libm::{atan2f, ceilf, cosf, floorf, hypotf, sinf};
use sha2::{Digest, Sha256};

pub type Point = [f32; 2];
const HEADER: u32 = 64;
const ENTRY: u32 = 12;
const MAX_TILES: usize = 448 * 304;
const FRONTIER: usize = 2048;
const STEPS: usize = 768;
const EMPTY: u32 = u32::MAX;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    Read,
    Format,
    Integrity,
    Bounds,
    NoRoute,
    Capacity,
    Expired,
    MissingLevel,
    Policy,
}

/// Random access on an immutable flash, SD or read-only host snapshot.
pub trait ReadAt {
    fn bytes(&self) -> u32;
    fn read(&self, offset: u32, dest: &mut [u8]) -> Result<(), Error>;
}
pub struct Slice<'a>(pub &'a [u8]);
impl ReadAt for Slice<'_> {
    fn bytes(&self) -> u32 {
        u32::try_from(self.0.len()).unwrap_or(u32::MAX)
    }
    fn read(&self, offset: u32, dest: &mut [u8]) -> Result<(), Error> {
        let range = (offset as usize)
            ..(offset as usize)
                .checked_add(dest.len())
                .ok_or(Error::Read)?;
        dest.copy_from_slice(self.0.get(range).ok_or(Error::Read)?);
        Ok(())
    }
}
/// Provisioned by the approved release, never trusted from a package header.
#[derive(Clone, Copy)]
pub struct Approval {
    pub sha256: [u8; 32],
    pub crc32: u32,
    pub revision: u32,
}

#[derive(Clone, Copy, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Header {
    pub reach: u32,
    pub reference: u32,
    pub valid_from: u64,
    pub valid_to: u64,
    pub lon_e7: i32,
    pub lat_e7: i32,
    pub west: i32,
    pub south: i32,
    pub nx: u16,
    pub ny: u16,
    pub revision: u32,
    size: u32,
}
#[derive(Clone, Copy)]
struct Entry {
    offset: u32,
    runs: u16,
    coarse: u16,
    crc: u32,
}
fn half(b: &[u8], i: usize) -> u16 {
    u16::from_le_bytes([b[i], b[i + 1]])
}
fn word(b: &[u8], i: usize) -> u32 {
    u32::from(half(b, i)) | (u32::from(half(b, i + 2)) << 16)
}
fn long(b: &[u8], i: usize) -> u64 {
    u64::from(word(b, i)) | (u64::from(word(b, i + 4)) << 32)
}

impl Header {
    /// Verify all bytes using 1 KiB reads before the image becomes eligible.
    /// Run during provisioning or boot, separate from the steering deadline.
    pub fn open(src: &dyn ReadAt, pin: Approval) -> Result<Self, Error> {
        let mut b = [0; 1024];
        src.read(0, &mut b[..64])?;
        let h = Self {
            reach: word(&b, 8),
            reference: word(&b, 12),
            valid_from: long(&b, 16),
            valid_to: long(&b, 24),
            lon_e7: word(&b, 32) as i32,
            lat_e7: word(&b, 36) as i32,
            west: word(&b, 40) as i32,
            south: word(&b, 44) as i32,
            nx: half(&b, 48),
            ny: half(&b, 50),
            size: word(&b, 56),
            revision: word(&b, 60),
        };
        if &b[..4] != b"BD02"
            || h.revision == 0
            || word(&b, 4) != HEADER
            || h.revision != pin.revision
            || h.valid_from >= h.valid_to
            || h.reach == 0
            || h.reference == 0
            || h.lon_e7.unsigned_abs() > 1800000000
            || h.lat_e7.unsigned_abs() >= 900000000
            || h.west.unsigned_abs() > 100000
            || h.south.unsigned_abs() > 100000
            || !(1..=448).contains(&h.nx)
            || !(1..=304).contains(&h.ny)
            || half(&b, 52) != 32
            || half(&b, 54) != 2
            || h.size != src.bytes()
            || h.size < h.payload_start()
            || h.size > h.payload_start() + h.tiles() * 4096
        {
            return Err(Error::Format);
        }
        let mut sha = Sha256::new();
        let mut crc = crc32fast::Hasher::new();
        let mut at = 0;
        while at < h.size {
            let n = (h.size - at).min(1024) as usize;
            src.read(at, &mut b[..n])?;
            sha.update(&b[..n]);
            crc.update(&b[..n]);
            at += n as u32;
        }
        if crc.finalize() != pin.crc32 || <[u8; 32]>::from(sha.finalize()) != pin.sha256 {
            return Err(Error::Integrity);
        }
        Ok(h)
    }
    fn tiles(self) -> u32 {
        u32::from(self.nx) * u32::from(self.ny)
    }
    fn payload_start(self) -> u32 {
        HEADER + self.tiles() * ENTRY
    }
    fn tile(self, x: i32, y: i32) -> Option<u32> {
        if x >= 0 && x < i32::from(self.nx) && y >= 0 && y < i32::from(self.ny) {
            Some(x as u32 + y as u32 * u32::from(self.nx))
        } else {
            None
        }
    }
    fn entry(self, src: &dyn ReadAt, id: u32) -> Result<Entry, Error> {
        if id >= self.tiles() {
            return Err(Error::Bounds);
        }
        let mut b = [0; 12];
        src.read(HEADER + ENTRY * id, &mut b)?;
        let e = Entry {
            offset: word(&b, 0),
            runs: half(&b, 4),
            coarse: half(&b, 6),
            crc: word(&b, 8),
        };
        if b != [0; 12]
            && (!(1..=1024).contains(&e.runs)
                || e.coarse > 65530
                || e.offset < self.payload_start()
                || e.offset > self.size.saturating_sub(u32::from(e.runs) * 4))
        {
            return Err(Error::Format);
        }
        Ok(e)
    }
    pub fn check_policy(self, p: Policy) -> Result<(), Error> {
        if p.reach != self.reach
            || p.reference != self.reference
            || p.home_from.is_some()
            || !p.valid()
        {
            return Err(Error::Policy);
        }
        if p.start < self.valid_from
            || p.valid_to != self.valid_to
            || p.start.saturating_add(ceilf(p.duration) as u64) > self.valid_to
        {
            return Err(Error::Expired);
        }
        Ok(())
    }
}

struct Tile {
    tag: u32,
    cells: [u16; 1024],
}
impl Tile {
    const ZERO: Self = Self {
        tag: EMPTY,
        cells: [0; 1024],
    };
}
#[derive(Clone, Copy, Default)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Activity {
    pub tile: Option<u32>,
    pub decoded: u32,
    pub prefetched: u32,
    pub crossings: u32,
    pub checked: u32,
    pub failure: bool,
}
/// Four tiles cover the worst-case cell corner. Two slots permit look-ahead
/// without replacing the working footprint when a heading crosses an edge.
pub struct Cache {
    header: Header,
    tiles: [Tile; 6],
    fifo: usize,
    pub stats: Activity,
}
impl Cache {
    pub const fn new(header: Header) -> Self {
        Self {
            header,
            tiles: [Tile::ZERO; 6],
            fifo: 0,
            stats: Activity {
                tile: None,
                decoded: 0,
                prefetched: 0,
                crossings: 0,
                checked: 0,
                failure: false,
            },
        }
    }
    fn load(&mut self, src: &dyn ReadAt, id: u32) -> Result<usize, Error> {
        if self.stats.failure {
            return Err(Error::Read);
        }
        if let Some(k) = self.tiles.iter().position(|t| t.tag == id) {
            return Ok(k);
        }
        // Latch the read fault before any access. A partial decode never publishes.
        self.stats.failure = true;
        let e = self.header.entry(src, id)?;
        let k = self.fifo;
        let t = &mut self.tiles[k];
        t.tag = EMPTY;
        if e.runs == 0 {
            t.cells.fill(0)
        } else {
            let mut scratch = [0; 256];
            // Include the logical address and directory fields. A later read
            // returning a different intact tile must not pass authentication.
            let mut crc = crc32fast::Hasher::new();
            crc.update(&id.to_le_bytes());
            crc.update(&e.offset.to_le_bytes());
            crc.update(&e.runs.to_le_bytes());
            crc.update(&e.coarse.to_le_bytes());
            let mut at = 0usize;
            let mut used = 0u32;
            while used < u32::from(e.runs) {
                let n = 64.min(u32::from(e.runs) - used);
                let bytes = &mut scratch[..(n * 4) as usize];
                src.read(e.offset + used * 4, bytes)?;
                crc.update(bytes);
                for pair in bytes.chunks_exact(4) {
                    let len = half(pair, 0) as usize;
                    let code = half(pair, 2);
                    if len == 0 || at + len > 1024 || matches!(code, 65531 | 65532) {
                        return Err(Error::Format);
                    }
                    t.cells[at..at + len].fill(code);
                    at += len;
                }
                used += n;
            }
            if at != 1024 || crc.finalize() != e.crc {
                return Err(Error::Integrity);
            }
            let least = t.cells.iter().copied().min().unwrap_or_default();
            if e.coarse > 0 && (e.coarse > least || t.cells.iter().any(|&c| c > 65530)) {
                return Err(Error::Format);
            }
        }
        t.tag = id;
        self.fifo = (k + 1) % self.tiles.len();
        self.stats.decoded = self.stats.decoded.saturating_add(1);
        self.stats.failure = false;
        Ok(k)
    }
    /// Depth in cm or BD01 sentinel for one absolute regional ENU point.
    pub fn depth(&mut self, src: &dyn ReadAt, point: Point) -> Result<u16, Error> {
        let c = self.cell(point)?;
        self.value(src, c[0], c[1])
    }
    fn cell(&self, [x, y]: Point) -> Result<[i32; 2], Error> {
        let x = x - self.header.west as f32;
        let y = y - self.header.south as f32;
        if !(x >= 0.
            && x < 64. * self.header.nx as f32
            && y >= 0.
            && y < 64. * self.header.ny as f32)
        {
            return Err(Error::Bounds);
        }
        Ok([floorf(x * 0.5) as i32, floorf(y * 0.5) as i32])
    }
    fn value(&mut self, src: &dyn ReadAt, i: i32, j: i32) -> Result<u16, Error> {
        let id = self.header.tile(i / 32, j / 32).ok_or(Error::Bounds)?;
        let k = self.load(src, id)?;
        Ok(self.tiles[k].cells[((j & 31) * 32 + (i & 31)) as usize])
    }
    pub fn footprint(&mut self, src: &dyn ReadAt, [x, y]: Point, r: f32) -> Result<u16, Error> {
        if !(0.0..=16.).contains(&r) {
            return Err(Error::Bounds);
        }
        let lo = self.cell([x - r, y - r])?;
        let hi = self.cell([x + r, y + r])?;
        let mut least = 65530;
        for j in lo[1]..=hi[1] {
            for i in lo[0]..=hi[0] {
                let z = self.value(src, i, j)?;
                if z == 0 || z > 65530 {
                    return Ok(z);
                }
                least = least.min(z);
            }
        }
        Ok(least)
    }
    fn track(&mut self, src: &dyn ReadAt, p: Point, v: Point) -> Result<(), Error> {
        let [x, y] = self.cell(p)?;
        let id = self.header.tile(x / 32, y / 32).ok_or(Error::Bounds)?;
        if self.stats.tile.is_some_and(|prev| prev != id) {
            self.stats.crossings = self.stats.crossings.saturating_add(1)
        }
        self.stats.tile = Some(id);
        self.load(src, id)?;
        let mut ahead = p;
        for i in 0..2 {
            ahead[i] += v[i] * 12.;
        }
        if let Ok([i, j]) = self.cell(ahead) {
            let q = self.header.tile(i / 32, j / 32).ok_or(Error::Bounds)?;
            if !self.tiles.iter().any(|t| t.tag == q) {
                self.load(src, q)?;
                self.stats.prefetched = self.stats.prefetched.saturating_add(1);
            }
        }
        Ok(())
    }
}

/// Four-bit parent directions per tile. The search arena is reusable after
/// admission. No full chart, graph or elevation arrays are required on board.
pub struct Search {
    links: [u8; MAX_TILES / 2],
    queue: [u32; FRONTIER],
}
impl Search {
    pub const EMPTY: Self = Self {
        links: [0; MAX_TILES / 2],
        queue: [0; FRONTIER],
    };
    fn link(&self, id: u32) -> u8 {
        (self.links[(id / 2) as usize] >> ((id & 1) * 4)) & 15
    }
    fn mark(&mut self, id: u32, code: u8) {
        let i = (id / 2) as usize;
        let k = (id & 1) * 4;
        self.links[i] = (self.links[i] & !(15 << k)) | (code << k);
    }
}

#[derive(Clone, Copy, Debug)]
#[cfg_attr(
    feature = "host",
    derive(serde::Serialize, serde::Deserialize),
    serde(deny_unknown_fields)
)]
pub struct Voyage {
    pub origin: Point,
    pub target: Point,
    pub revision: u32,
}
pub struct Passage {
    pub mission: Voyage,
    pub cache: Cache,
    points: [Point; STEPS],
    len: usize,
    pub next: usize,
    pub metres: f32,
    pub minimum_cm: u16,
}
fn dist(a: Point, b: Point) -> f32 {
    hypotf(a[0] - b[0], a[1] - b[1])
}
pub fn allowed(z: u16, p: Policy, stage: f32) -> bool {
    z > 0
        && z <= 65530
        && z as f32 * 0.01 + stage >= p.draft + p.clearance + p.motion + p.uncertainty
}
impl Passage {
    pub fn new(header: Header, mission: Voyage) -> Self {
        Self {
            mission,
            cache: Cache::new(header),
            points: [[0.; 2]; STEPS],
            len: 0,
            next: 0,
            metres: 0.,
            minimum_cm: 65530,
        }
    }
    pub fn path(&self) -> &[Point] {
        &self.points[..self.len]
    }
    pub fn global(&self, p: Point) -> Point {
        [p[0] + self.mission.origin[0], p[1] + self.mission.origin[1]]
    }
    fn center(&self, id: u32) -> Point {
        let h = self.cache.header;
        let n = u32::from(h.nx);
        [
            h.west as f32 + (id % n) as f32 * 64. + 32. - self.mission.origin[0],
            h.south as f32 + (id / n) as f32 * 64. + 32. - self.mission.origin[1],
        ]
    }
    fn line(
        &mut self,
        src: &dyn ReadAt,
        a: Point,
        b: Point,
        p: Policy,
        stage: f32,
    ) -> Result<u16, Error> {
        let n = ceilf(dist(a, b)).max(1.) as usize;
        if n > 256 {
            return Err(Error::Bounds);
        }
        let mut least = 65530;
        for k in 0..=n {
            let q = self.global([
                a[0] + (b[0] - a[0]) * (k as f32 / n as f32),
                a[1] + (b[1] - a[1]) * (k as f32 / n as f32),
            ]);
            let z = self.cache.footprint(src, q, p.radius + 0.51)?;
            if !allowed(z, p, stage) {
                return Ok(0);
            }
            least = least.min(z)
        }
        Ok(least)
    }
    fn connector(
        &mut self,
        src: &dyn ReadAt,
        a: Point,
        p: Policy,
        stage: f32,
    ) -> Result<u32, Error> {
        let [i, j] = self.cache.cell(self.global(a))?;
        let mut best = None;
        for x in -1..=1 {
            for y in -1..=1 {
                let Some(id) = self.cache.header.tile(i / 32 + x, j / 32 + y) else {
                    continue;
                };
                let d = dist(a, self.center(id));
                if best.is_some_and(|(v, _)| d >= v) {
                    continue;
                }
                if allowed(self.cache.header.entry(src, id)?.coarse, p, stage)
                    && self.line(src, a, self.center(id), p, stage)? > 0
                {
                    best = Some((d, id))
                }
            }
        }
        best.map(|(_, id)| id).ok_or(Error::NoRoute)
    }
    /// Find a connected four-neighbour chain then resweep each simplified
    /// leg against the detailed cells. A closed/gap tile is never a shortcut.
    pub fn plan(
        &mut self,
        src: &dyn ReadAt,
        s: &mut Search,
        p: Policy,
        stage: f32,
    ) -> Result<(), Error> {
        self.plan_from(src, s, p, stage, [0.; 2])
    }
    fn plan_from(
        &mut self,
        src: &dyn ReadAt,
        s: &mut Search,
        p: Policy,
        stage: f32,
        start: Point,
    ) -> Result<(), Error> {
        self.len = 0;
        self.next = 0;
        let h = self.cache.header;
        h.check_policy(p)?;
        if !stage.is_finite() || self.mission.revision != h.revision {
            return Err(Error::Policy);
        }
        let goal = self.mission.target;
        self.cache.cell(self.global(start))?;
        self.cache.cell(self.global(goal))?;
        let mut count = 1;
        self.points[0] = goal;
        if dist(start, goal) > 160. || self.line(src, start, goal, p, stage)? == 0 {
            let first = self.connector(src, start, p, stage)?;
            let last = self.connector(src, goal, p, stage)?;
            s.links[..h.tiles().div_ceil(2) as usize].fill(0);
            s.queue[0] = first;
            s.mark(first, 1);
            let (mut begin, mut end) = (0usize, 1usize);
            let n = u32::from(h.nx);
            while s.link(last) == 0 {
                if begin == end {
                    return Err(Error::NoRoute);
                }
                let id = s.queue[begin % FRONTIER];
                begin += 1;
                for (k, (dx, dy)) in [(1, 0), (-1, 0), (0, 1), (0, -1)].into_iter().enumerate() {
                    let Some(nb) = h.tile((id % n) as i32 + dx, (id / n) as i32 + dy) else {
                        continue;
                    };
                    if s.link(nb) != 0 {
                        continue;
                    }
                    self.cache.stats.checked += 1;
                    if !allowed(h.entry(src, nb)?.coarse, p, stage) {
                        s.mark(nb, 15);
                        continue;
                    }
                    if end - begin >= FRONTIER {
                        return Err(Error::Capacity);
                    }
                    s.mark(nb, 2 + k as u8);
                    s.queue[end % FRONTIER] = nb;
                    end += 1;
                }
            }
            let mut id = last;
            loop {
                if count + 1 >= STEPS {
                    return Err(Error::Capacity);
                }
                self.points[count] = self.center(id);
                count += 1;
                if id == first {
                    break;
                }
                id = match s.link(id) {
                    2 => id - 1,
                    3 => id + 1,
                    4 => id - n,
                    5 => id + n,
                    _ => return Err(Error::Format),
                };
            }
        }
        self.points[count] = start;
        count += 1;
        self.points[..count].reverse();
        let mut cur = 0;
        let mut used = 1;
        self.minimum_cm = 65530;
        self.metres = 0.;
        while cur + 1 < count {
            let mut k = (cur + 5).min(count - 1);
            loop {
                if k <= cur {
                    return Err(Error::NoRoute);
                }
                let a = self.points[cur];
                let b = self.points[k];
                if dist(a, b) <= 180. {
                    let least = self.line(src, a, b, p, stage)?;
                    if least > 0 {
                        self.minimum_cm = self.minimum_cm.min(least);
                        self.metres += dist(a, b);
                        self.points[used] = b;
                        used += 1;
                        cur = k;
                        break;
                    }
                }
                k -= 1;
            }
        }
        self.next = 1;
        self.len = used;
        Ok(())
    }
    /// Stage a replacement on a separate candidate. The return reserve must
    /// still reach the fixed launch. Keep a freshly checked path from there
    /// to the live fix in the same point array, before the first active leg.
    /// A return-to-launch request already ends at home, with no second trip.
    #[cfg(feature = "host")]
    pub fn redirect(
        &mut self,
        src: &dyn ReadAt,
        s: &mut Search,
        p: Policy,
        stage: f32,
        pos: Point,
    ) -> Result<(), Error> {
        if !pos
            .iter()
            .chain(self.mission.target.iter())
            .all(|v| v.is_finite())
            || dist(pos, self.mission.target) <= 3.
        {
            return Err(Error::Bounds);
        }
        self.plan_from(src, s, p, stage, pos)?;
        if pos == [0.; 2] || self.mission.target == [0.; 2] {
            return Ok(());
        }
        let mut prefix = Self::new(
            self.header(),
            Voyage {
                target: pos,
                ..self.mission
            },
        );
        prefix.plan(src, s, p, stage)?;
        let offset = prefix.len - 1;
        if self.len + offset > STEPS {
            return Err(Error::Capacity);
        }
        self.points.copy_within(..self.len, offset);
        self.points[..offset].copy_from_slice(&prefix.path()[..offset]);
        self.len += offset;
        self.next += offset;
        self.metres += prefix.metres;
        self.minimum_cm = self.minimum_cm.min(prefix.minimum_cm);
        Ok(())
    }
    pub fn header(&self) -> Header {
        self.cache.header
    }
    pub fn active(&self) -> (Point, Point) {
        (self.points[self.next - 1], self.points[self.next])
    }
    pub fn update(&mut self, src: &dyn ReadAt, b: &Belief) -> Result<(), Error> {
        if self.next == 0 || self.next >= self.len {
            return Err(Error::NoRoute);
        }
        let p = [b.x, b.y];
        self.cache.track(src, self.global(p), [b.vx, b.vy])?;
        while self.next + 1 < self.len && dist(p, self.points[self.next]) < 8. {
            self.next += 1
        }
        Ok(())
    }
    /// Predicted remaining passage and reciprocal costs. Account for each turn
    /// and the wind/current on each segment, independent of solar charging.
    pub fn cost(&self, p: Policy, pos: Point, wind: f32) -> Option<(f32, f32, f32)> {
        let mut t = 0.;
        let mut wh = [0.; 2];
        let leg = |a: Point, b: Point, turn: bool| -> Option<(f32, f32)> {
            let theta = atan2f(b[1] - a[1], b[0] - a[0]);
            let beat = angle(theta - wind).abs() < 0.98;
            let v = p.progress * if beat { 0.55 } else { 1. }
                + p.flow[0] * cosf(theta)
                + p.flow[1] * sinf(theta);
            if v <= 0. {
                return None;
            }
            let sec = dist(a, b) / v;
            Some((
                sec,
                sec * p.watts / 3600. + p.turn_wh * (u8::from(turn) + u8::from(beat)) as f32,
            ))
        };
        for k in self.next..self.len {
            let (sec, w) = leg(
                if k == self.next {
                    pos
                } else {
                    self.points[k - 1]
                },
                self.points[k],
                k > self.next,
            )?;
            t += sec;
            wh[0] += w;
        }
        if self.mission.target == [0.; 2] {
            return Some((t, wh[0], 0.));
        }
        for k in 1..self.len {
            let (sec, w) = leg(self.points[k], self.points[k - 1], k > 1)?;
            t += sec;
            wh[1] += w;
        }
        Some((t, wh[0], wh[1]))
    }
}

#[cfg(all(test, feature = "host"))]
mod tests {
    use super::*;
    fn sample() -> ([u8; 192], Approval) {
        let mut d = [0u8; 192];
        d[..4].copy_from_slice(b"BD02");
        for (at, value) in [
            (4usize, 64u32),
            (8, 1),
            (12, 1),
            (16, 100),
            (24, 5000),
            (48, 8 + (1 << 16)),
            (52, 32 + (2 << 16)),
            (56, 192),
            (60, 1),
        ] {
            d[at..at + 4].copy_from_slice(&value.to_le_bytes());
        }
        for i in 0usize..8 {
            let at = 64 + i * 12;
            let off = 160 + i * 4;
            d[at..at + 4].copy_from_slice(&(off as u32).to_le_bytes());
            d[at + 4..at + 8].copy_from_slice(&[1, 0, 200, 0]);
            d[off..off + 4].copy_from_slice(&[0, 4, 200, 0]);
            let mut crc = crc32fast::Hasher::new();
            crc.update(&(i as u32).to_le_bytes());
            crc.update(&d[at..at + 8]);
            crc.update(&d[off..off + 4]);
            d[at + 8..at + 12].copy_from_slice(&crc.finalize().to_le_bytes());
        }
        let pin = Approval {
            sha256: Sha256::digest(d).into(),
            crc32: crc32fast::hash(&d),
            revision: 1,
        };
        (d, pin)
    }
    #[test]
    fn cold_mount_never_trusts_an_old_pin_or_empty_storage() {
        let (d, pin) = sample();
        for bytes in [&d[..0], &d[..63], &d[..191], &[0u8; 192][..]] {
            assert!(Header::open(&Slice(bytes), pin).is_err());
        }
        let mut newer = pin;
        newer.revision += 1;
        assert!(Header::open(&Slice(&d), newer).is_err());
        let mut changed = pin;
        changed.sha256[5] ^= 1;
        assert!(Header::open(&Slice(&d), changed).is_err());
        // Even a complete fresh mount starts with no route or active waypoint.
        let v = Passage::new(
            Header::open(&Slice(&d), pin).unwrap(),
            Voyage {
                origin: [10., 32.],
                target: [80., 0.],
                revision: 1,
            },
        );
        assert!(v.path().is_empty());
    }
    #[test]
    fn corrupt_media_fails_closed() {
        let (d, pin) = sample();
        let h = Header::open(&Slice(&d), pin).unwrap();
        for change in [0, 1, 2] {
            let mut b = d;
            match change {
                0 => b.copy_within(64..76, 76),
                1 => b[166] ^= 1,
                _ => b[82] ^= 1,
            }
            assert!(Header::open(&Slice(&b), pin).is_err());
            let mut c = Cache::new(h);
            assert!(c.depth(&Slice(&b), [65., 10.]).is_err());
            assert!(c.depth(&Slice(&d), [65., 10.]).is_err());
            assert!(c.stats.failure);
        }
        let mut c = Cache::new(h);
        assert!(c.depth(&Slice(&d), [-0.01, 1.]).is_err());
        assert!(c.footprint(&Slice(&d), [63., 0.], 2.).is_err());
        let mut gap = d;
        gap[76..88].fill(0);
        assert_eq!(c.footprint(&Slice(&gap), [63., 30.], 2.), Ok(0));
    }
    #[test]
    fn sail_across_eviction_and_replan() {
        let (d, pin) = sample();
        let s = Slice(&d);
        let h = Header::open(&s, pin).unwrap();
        let p = Policy {
            reach: 1,
            reference: 1,
            start: 100,
            valid_to: 5000,
            draft: 0.5,
            motion: 0.1,
            clearance: 0.3,
            radius: 2.,
            uncertainty: 0.1,
            offline: Some(0.),
            fall: 0.3,
            duration: 900.,
            progress: 0.55,
            watts: 6.,
            turn_wh: 0.01,
            flow: [0., 0.],
            home_from: None,
        };
        let mut scratch = Search::EMPTY;
        let mut v = Passage::new(
            h,
            Voyage {
                origin: [10., 32.],
                target: [480., 0.],
                revision: 1,
            },
        );
        v.plan(&s, &mut scratch, p, 0.).unwrap();
        assert!(v.path().len() > 3);
        for x in 0..=480 {
            v.update(
                &s,
                &Belief {
                    x: x as f32,
                    vx: 1.,
                    ..Default::default()
                },
            )
            .unwrap();
        }
        assert_eq!(v.active().1, [480., 0.]);
        assert_eq!(v.cache.stats.crossings, 7);
        assert!(v.cache.stats.prefetched > 0);
        #[cfg(feature = "host")]
        {
            let pos = [152., 1.];
            v.redirect(&s, &mut scratch, p, 0., pos).unwrap();
            assert_eq!(v.active().0, pos);
            assert_eq!(v.path().first(), Some(&[0.; 2]));
            let (_, outbound, home) = v.cost(p, pos, 1.57).unwrap();
            assert!(home > outbound);
            v.mission.target = [0.; 2];
            v.redirect(&s, &mut scratch, p, 0., pos).unwrap();
            assert_eq!(v.path().last(), Some(&[0.; 2]));
            let (_, outbound, home) = v.cost(p, pos, 1.57).unwrap();
            assert!(outbound > 0. && home == 0.);
            v.mission.target = [480., 0.];
        }
        assert_eq!(v.plan(&s, &mut scratch, p, -1.5), Err(Error::NoRoute));
        assert!(v.path().is_empty());
        assert_eq!(
            v.plan(&s, &mut scratch, Policy { start: 4900, ..p }, 0.),
            Err(Error::Expired)
        );
    }
}
