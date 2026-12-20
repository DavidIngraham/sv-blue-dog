//! Protected supervisor adapters. Do not expose these to either application.
//! The board owns interrupt teardown, vector relocation, privileges and jump.
use super::{REQUEST, Service, Storage, Supervisor, word};
#[cfg(feature = "u575")]
use embassy_stm32::{
    Peri,
    flash::{Blocking, Flash},
    pac,
    peripherals::{FLASH, IWDG},
};
use embassy_time::{Duration, with_timeout};
use embedded_io_async::{Read, Write};

#[cfg(all(feature = "u575", feature = "wl33"))]
compile_error!("select exactly one maintenance target");

#[derive(Clone, Copy)]
pub struct Layout {
    pub base: usize,
    pub offsets: [usize; 4],
    pub capacity: usize,
    pub page_size: usize,
    pub unit: usize,
    pub stack_top: u32,
}
#[cfg(feature = "u575")]
pub const LAYOUT: Layout = Layout {
    base: 0x0800_0000,
    offsets: [128 << 10, 1024 << 10, 2032 << 10, 2040 << 10],
    capacity: 896 << 10,
    page_size: 8192,
    unit: 16,
    stack_top: 0x2003_0000,
};
#[cfg(feature = "wl33")]
pub const LAYOUT: Layout = Layout {
    base: 0x1004_0000,
    offsets: [64 << 10, 158 << 10, 252 << 10, 254 << 10],
    capacity: 94 << 10,
    page_size: 2048,
    unit: 4,
    stack_top: 0x2000_8000,
};

const _: () = {
    let [a, b, p, q] = LAYOUT.offsets;
    assert!(a.is_multiple_of(LAYOUT.page_size) && b.is_multiple_of(LAYOUT.page_size));
    assert!(LAYOUT.capacity.is_multiple_of(LAYOUT.page_size));
    assert!(a + LAYOUT.capacity <= b && b + LAYOUT.capacity <= p && p + LAYOUT.page_size == q);
};

pub struct Partitions {
    #[cfg(feature = "wl33")]
    _private: (),
    #[cfg(feature = "u575")]
    flash: Flash<'static, Blocking>,
}
pub struct Watchdog {
    #[cfg(feature = "wl33")]
    _private: (),
    #[cfg(feature = "u575")]
    _iwdg: Peri<'static, IWDG>,
}

#[cfg(feature = "wl33")]
mod st {
    // No STM32WL33 PAC in embassy-stm32. Keep only the ST vendor driver ABI.
    #[repr(C)]
    pub struct Erase {
        pub kind: u32,
        pub page: u32,
        pub count: u32,
    }
    unsafe extern "C" {
        pub fn HAL_FLASHEx_Erase(config: *mut Erase, error: *mut u32) -> u32;
        pub fn HAL_FLASH_Program(kind: u32, address: u32, data: u32) -> u32;
    }
}

impl Partitions {
    /// The check must verify hardware write protection, mapping, and supervisor
    /// isolation against this exact layout. Refuse the wrong size or bank mode.
    ///
    /// # Safety
    /// Call only once after reset in the trusted supervisor. Reserve all four
    /// application/selector regions exclusively for this instance. No application,
    /// stale cache, DMA or interrupt may access them concurrently. On WL33 the
    /// board must grant exclusive ownership of FLASH, vendor HAL state and IWDG.
    pub unsafe fn acquire(
        #[cfg(feature = "u575")] flash: Peri<'static, FLASH>,
        #[cfg(feature = "u575")] iwdg: Peri<'static, IWDG>,
        protected: impl FnOnce(Layout) -> bool,
    ) -> Option<(Self, Watchdog)> {
        if !protected(LAYOUT) {
            return None;
        }
        #[cfg(feature = "u575")]
        {
            // SAFETY: U575 factory flash size register, KiB.
            let size = unsafe { core::ptr::read_volatile(0x0bfa_07a0 as *const u16) };
            let option = pac::FLASH.optr().read();
            if size != 2048
                || option.swap_bank()
                || !option.dualbank()
                || pac::ICACHE.cr().read().0 & 1 != 0
            {
                return None;
            }
            Some((
                Self {
                    flash: Flash::new_blocking(flash),
                },
                Watchdog { _iwdg: iwdg },
            ))
        }
        #[cfg(feature = "wl33")]
        {
            // SAFETY: WL33 flash size field stores the last word index.
            let size = unsafe { core::ptr::read_volatile(0x4000_1014 as *const u32) };
            if ((size & 0xffff) + 1) * 4 != 256 * 1024 {
                return None;
            }
            Some((Self { _private: () }, Watchdog { _private: () }))
        }
    }
    fn length(index: usize) -> usize {
        if index < 2 { LAYOUT.capacity } else { 64 }
    }
}

impl Storage for Partitions {
    const UNIT: usize = LAYOUT.unit;
    const CAPACITY: usize = LAYOUT.capacity;
    fn region(&self, index: usize) -> &[u8] {
        let Some(&start) = LAYOUT.offsets.get(index) else {
            return &[];
        };
        // SAFETY: acquire verifies mapping and exclusive ownership. Rust borrowing
        // prevents concurrent mutation while this slice can still be read.
        unsafe {
            core::slice::from_raw_parts((LAYOUT.base + start) as *const u8, Self::length(index))
        }
    }
    fn erase(&mut self, index: usize) -> bool {
        let Some(&offset) = LAYOUT.offsets.get(index) else {
            return false;
        };
        let len = if index < 2 {
            Self::CAPACITY
        } else {
            LAYOUT.page_size
        };
        #[cfg(feature = "u575")]
        {
            self.flash
                .blocking_erase(offset as u32, (offset + len) as u32)
                .is_ok()
        }
        #[cfg(feature = "wl33")]
        {
            let mut cfg = st::Erase {
                kind: 0,
                page: (offset / LAYOUT.page_size) as u32,
                count: (len / LAYOUT.page_size) as u32,
            };
            let mut error = u32::MAX;
            // SAFETY: ST page erase, in-bounds partition and live output parameters.
            unsafe { st::HAL_FLASHEx_Erase(&mut cfg, &mut error) == 0 }
        }
    }
    fn program(&mut self, index: usize, offset: usize, data: &[u8]) -> bool {
        let Some(&base) = LAYOUT.offsets.get(index) else {
            return false;
        };
        let n = data.len();
        if n == 0
            || !offset.is_multiple_of(Self::UNIT)
            || !n.is_multiple_of(Self::UNIT)
            || offset > Self::length(index)
            || n > Self::length(index) - offset
        {
            return false;
        }
        #[cfg(feature = "u575")]
        if self
            .flash
            .blocking_write((base + offset) as u32, data)
            .is_err()
        {
            return false;
        }
        #[cfg(feature = "wl33")]
        for (i, &bytes) in data.as_chunks::<4>().0.iter().enumerate() {
            let addr = LAYOUT.base + base + offset + 4 * i;
            // SAFETY: aligned bounded word ranges checked above. No input pointer cast.
            if unsafe { st::HAL_FLASH_Program(0, addr as u32, u32::from_le_bytes(bytes)) } != 0 {
                return false;
            }
        }
        self.region(index)[offset..offset + n] == *data
    }
}

impl Watchdog {
    /// Consume the sole watchdog handle. Reload is in LSI/256 ticks and must
    /// already include the board's worst-case oscillator and start-up margins.
    /// No trial refresh operation is provided, even after a failed arm attempt.
    pub fn start(self, reload: u32) -> bool {
        if !(1..=4095).contains(&reload) {
            return false;
        }
        let kr = 0x4000_3000 as *mut u32;
        // SAFETY: acquired IWDG, shared KR/PR/RLR/SR/WINR offsets on these MCUs.
        unsafe {
            kr.write_volatile(0xcccc);
            kr.write_volatile(0x5555);
            kr.add(1).write_volatile(6);
            kr.add(2).write_volatile(reload);
            for _ in 0..1_000_000 {
                if kr.add(3).read_volatile() == 0 {
                    kr.add(4).write_volatile(4095);
                    kr.write_volatile(0xaaaa);
                    return true;
                }
            }
        }
        false
    }
}

impl<G: Supervisor> Service<'_, Partitions, G> {
    /// Receive a full bounded frame and attempt a reply. A lost activation reply
    /// must not prevent the caller from starting an already-authorized trial.
    pub async fn poll(&mut self, uart: &mut (impl Read + Write), timeout_ms: u32) -> Option<usize> {
        if timeout_ms == 0 || timeout_ms == u32::MAX {
            return None;
        }
        let timeout = Duration::from_millis(timeout_ms.into());
        let mut req = [0; REQUEST];
        with_timeout(timeout, uart.read_exact(&mut req))
            .await
            .ok()?
            .ok()?;
        let (reply, trial) = self.request(&req);
        let _ = with_timeout(timeout, async {
            uart.write_all(&reply).await?;
            uart.flush().await
        })
        .await;
        trial
    }

    /// Verify slot, signed extent, Thumb entry point and initial stack range.
    /// Return the vector address only. No branch or privilege change is attempted.
    pub fn vector(&self) -> Option<usize> {
        let slot = self.verified_slot()?;
        let p = self.storage.region(slot);
        let base = LAYOUT.base + LAYOUT.offsets[slot];
        let n = word(p, 12) as usize;
        if n < 904 {
            return None;
        }
        let sp = word(p, 1024);
        let pc = word(p, 1028) as usize;
        (sp & 7 == 0
            && (0x2000_0001..=LAYOUT.stack_top).contains(&sp)
            && pc & 1 != 0
            && (base + 1032..base + 128 + n).contains(&pc))
        .then_some(base + 1024)
    }
}
