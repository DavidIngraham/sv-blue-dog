//! Debugger-fed external storage for the U575 memory and timing fixture.
//!
//! A request is offset, length, then serial. The producer writes the payload,
//! returned length and matching acknowledgement last. Never change the image
//! while mounted. Read errors are terminal. This exercises the same bounded
//! ReadAt interface a media driver must implement, without assuming an SD bus,
//! wired output or actual storage timings. No chart bytes are in the binary.
use super::{addr_of, addr_of_mut, read_volatile, write_volatile};
use blue_sailing::{
    columbia,
    geography::{Navigator, Policy},
    region::{Approval, Error, Header, Passage, ReadAt, Search, Voyage},
};
use core::cell::RefCell;

#[repr(C)]
struct Mailbox {
    config: [u32; 22],
    offset: u32,
    length: u32,
    serial: u32,
    data: [u8; 1024],
    received: u32,
    ack: u32,
    status: u32,
}
#[no_mangle]
static mut BLUE_CHART: Mailbox = unsafe { core::mem::zeroed() };

/// Clear authorization *before* accepting a fresh producer write. Even when
/// a debugger retains SRAM, old mailbox contents never start a voyage.
pub(super) fn reset() {
    // SAFETY: single writer during boot, prior to receiving a schedule.
    unsafe {
        write_volatile(addr_of_mut!(BLUE_CHART.config), [0; 22]);
        write_volatile(addr_of_mut!(BLUE_CHART.serial), 0);
        write_volatile(addr_of_mut!(BLUE_CHART.ack), 0);
        write_volatile(addr_of_mut!(BLUE_CHART.status), 0);
    }
    cortex_m::asm::dmb();
}

pub(super) struct Media(u32);
impl ReadAt for Media {
    fn bytes(&self) -> u32 {
        self.0
    }
    fn read(&self, offset: u32, to: &mut [u8]) -> Result<(), Error> {
        if to.len() > 1024 || self.0.saturating_sub(offset) < to.len() as u32 {
            return Err(Error::Read);
        }
        // SAFETY: only the foreground issues requests. No reference to the
        // mailbox escapes. The external producer owns data until ack.
        unsafe {
            let last = read_volatile(addr_of!(BLUE_CHART.serial));
            if read_volatile(addr_of!(BLUE_CHART.ack)) != last {
                return Err(Error::Read);
            }
            let serial = last.wrapping_add(1);
            write_volatile(addr_of_mut!(BLUE_CHART.offset), offset);
            write_volatile(addr_of_mut!(BLUE_CHART.length), to.len() as u32);
            cortex_m::asm::dmb();
            write_volatile(addr_of_mut!(BLUE_CHART.serial), serial);
            let start = super::MILLIS.low();
            while read_volatile(addr_of!(BLUE_CHART.ack)) != serial {
                if super::MILLIS.low().wrapping_sub(start) >= 10 {
                    return Err(Error::Read);
                }
            }
            cortex_m::asm::dmb();
            if read_volatile(addr_of!(BLUE_CHART.received)) != to.len() as u32 {
                return Err(Error::Read);
            }
            for (i, b) in to.iter_mut().enumerate() {
                *b = read_volatile(addr_of!(BLUE_CHART.data[i]));
            }
        }
        Ok(())
    }
}

pub(super) fn inhibit() -> ! {
    unsafe { write_volatile(addr_of_mut!(BLUE_CHART.status), u32::MAX) };
    loop {
        cortex_m::asm::wfi();
    }
}

/// Snapshot the scenario before motion. A V1 eastward goal remains mandatory.
/// Config words are BD02 length, reach, datum, UTC low/high, east/north,
/// draft, motion, clearance, radius, uncertainty, offline minimum, fall,
/// duration, progress, watts, turn Wh, flow east/north, revision and BD02.
/// UTC is seconds. Words 5 through 19 are IEEE single precision in Policy units.
#[inline(never)]
pub(super) fn load(
    end: f32,
    search: &mut Search,
    store: &'static mut core::mem::MaybeUninit<RefCell<Passage>>,
) -> Result<(Media, &'static RefCell<Passage>, Policy, Navigator), Error> {
    let w = unsafe { read_volatile(addr_of!(BLUE_CHART.config)) };
    // Consume once even if the read, identity or planning check fails.
    unsafe {
        write_volatile(addr_of_mut!(BLUE_CHART.config[21]), 0);
    }
    if w[21] != u32::from_le_bytes(*b"BD02") || w[20] != columbia::REVISION {
        return Err(Error::Policy);
    }
    let media = Media(w[0]);
    let h = Header::open(
        &media,
        Approval {
            revision: columbia::REVISION,
            sha256: columbia::SHA256,
            crc32: columbia::CRC32,
        },
    )?;
    let f = |i: usize| f32::from_bits(w[i]);
    let policy = Policy {
        reach: w[1],
        reference: w[2],
        start: u64::from(w[3]) | (u64::from(w[4]) << 32),
        valid_to: h.valid_to,
        draft: f(7),
        motion: f(8),
        clearance: f(9),
        radius: f(10),
        uncertainty: f(11),
        offline: Some(f(12)),
        fall: f(13),
        duration: f(14),
        progress: f(15),
        watts: f(16),
        turn_wh: f(17),
        flow: [f(18), f(19)],
        home_from: None,
    };
    let trip = store.write(RefCell::new(Passage::new(
        h,
        Voyage {
            origin: [f(5), f(6)],
            target: [end, 0.0],
            revision: w[20],
        },
    )));
    let nav = Navigator::default();
    trip.get_mut().plan(
        &media,
        search,
        policy,
        nav.floor(policy, 0).ok_or(Error::Policy)?,
    )?;
    unsafe { write_volatile(addr_of_mut!(BLUE_CHART.status), 1) };
    Ok((media, trip, policy, nav))
}
