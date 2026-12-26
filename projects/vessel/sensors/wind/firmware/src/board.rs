//! STM32G431 timing and analogue front-end. Embassy owns startup, clocks,
//! singleton acquisition and UART wakeups. PAC access keeps the paired timer
//! and dual ADC hardware stop sequence together, including every error exit.
use blue_wind::{
    SAMPLES, receiver,
    wire::{self, checksum},
};
use core::{
    future::poll_fn,
    sync::atomic::{Ordering, compiler_fence},
    task::Poll,
};
use cortex_m::{
    asm,
    peripheral::{DWT, NVIC},
};
use embassy_stm32::{
    interrupt,
    pac::{gpio::Gpio, *},
    rcc,
};
use embassy_sync::waitqueue::AtomicWaker;

const RUN: u32 = 1 << 12;
const TEN: u32 = 1 << 11;
const MARK: u32 = 1;
const LISTEN: u32 = 1 << 5 | 1 << 9;
const ADDR: u32 = 1 << 3 | 1 << 4 | 1 << 6 | 1 << 7;
const ADCAL: u32 = 1 << 31;
const ADC_START: u32 = 1 << 2;
const ADC_STOP: u32 = 1 << 4;
const ADC_OVERRUN: u32 = 1 << 4;
const RXNE: u32 = 1 << 5;
const RX_FAULTS: u32 = 15;
const PLL_READY: u32 = 1 << 25;
const ARRM: u32 = 2;
const RX_EDGE: u32 = 1 << 10;

fn quiet() {
    GPIOA.bsrr().write(|w| w.0 = (RUN | TEN | MARK) << 16);
    GPIOB.bsrr().write(|w| w.0 = LISTEN << 16);
    GPIOC.bsrr().write(|w| w.0 = 1 << (13 + 16));
}
pub fn halt() -> ! {
    cortex_m::interrupt::disable();
    if RCC.ahb2enr().read().gpioaen() {
        quiet()
    }
    loop {
        asm::nop()
    }
}
pub fn now() -> u32 {
    TIM2.cnt().read()
}
pub fn elapsed(start: u32) -> u32 {
    now().wrapping_sub(start)
}
pub fn cycles() -> u32 {
    DWT::cycle_count()
}
pub fn wait(start: u32, us: u32) {
    while elapsed(start) < us {
        core::hint::spin_loop()
    }
}
fn until(deadline_us: u32, mut ready: impl FnMut() -> bool) {
    let start = now();
    while !ready() {
        if elapsed(start) > deadline_us {
            halt()
        }
    }
}
fn mode(p: Gpio, k: usize, m: u32) {
    let shift = k * 2;
    p.moder()
        .modify(|w| w.0 = (w.0 & !(3 << shift)) | m << shift)
}
fn alternate(bit: usize, af: u8) {
    GPIOA.afr(bit / 8).modify(|w| w.set_afr(bit % 8, af));
    mode(GPIOA, bit, 2);
}
pub fn init() {
    let mut config = embassy_stm32::Config::default();
    config.rcc.pll = Some(rcc::Pll {
        source: rcc::PllSource::HSI,
        prediv: rcc::PllPreDiv::DIV2,
        mul: rcc::PllMul::MUL20,
        divp: None,
        divq: None,
        divr: Some(rcc::PllRDiv::DIV2),
    });
    config.rcc.sys = rcc::Sysclk::PLL1_R;
    config.rcc.ls = rcc::LsConfig::off();
    let _peripherals = embassy_stm32::init(config);
    if rcc::frequency::<embassy_stm32::peripherals::TIM2>().0 != 80_000_000 {
        halt()
    }
    RCC.apb1enr1().modify(|w| {
        w.set_pwren(true);
        w.set_tim2en(true)
    });
    RCC.ahb2enr().modify(|w| {
        w.set_gpioaen(true);
        w.set_gpioben(true);
        w.set_gpiocen(true);
        w.set_gpiofen(true);
        w.set_adc12en(true);
        w.set_dac1en(true)
    });
    RCC.ahb1enr().modify(|w| {
        w.set_dma1en(true);
        w.set_dmamux1en(true)
    });
    RCC.apb2enr().modify(|w| {
        w.set_tim1en(true);
        w.set_tim8en(true);
        w.set_usart1en(true);
        w.set_syscfgen(true)
    });
    PWR.cr3().modify(|w| w.set_ucpd1_dbdis(true));
    quiet();
    for k in [12, 11, 0] {
        mode(GPIOA, k, 1)
    }
    mode(GPIOC, 13, 1);
    mode(GPIOF, 0, 1);
    mode(GPIOF, 1, 1);
    for k in [3, 4, 5, 6, 7, 9] {
        mode(GPIOB, k, 1)
    }
    for k in 1..=6 {
        mode(GPIOA, k, 3)
    }
    mode(GPIOB, 14, 3);
    TIM2.psc().write_value(79);
    TIM2.arr().write_value(u32::MAX);
    TIM2.egr().write(|w| w.set_ug(true));
    TIM2.cr1().write(|w| w.set_cen(true));
    alternate(9, 7);
    alternate(10, 7);
    USART1.brr().write(|w| w.0 = wire::UART_DIVISOR);
    USART1.cr1().write(|w| w.0 = 1 | 1 << 2 | 1 << 3);
    alternate(7, 6);
    alternate(8, 6);
    // TIM1 enable triggers TIM8 via ITR0. TIM8 generates ADC TRGO at
    // 1 MHz, with a hardware limit of 1024 conversions per receiver.
    TIM1.cr2().write(|w| w.0 = 16);
    TIM8.smcr().write(|w| w.0 = 6);
    for (t, period, repeat, pwm) in [
        (TIM1, 2000, 8, 6),
        (TIM8, wire::CLOCK_MHZ, SAMPLES as u32, 7),
    ] {
        t.arr().write(|w| w.0 = period - 1);
        t.ccr(0).write(|w| w.0 = period / 2);
        t.rcr().write(|w| w.0 = repeat - 1);
        t.ccmr_output(0).write(|w| w.0 = pwm << 4);
        t.bdtr().write(|w| w.set_moe(true));
    }
    TIM1.ccer().write(|w| w.0 = 5);
    TIM8.cr2().write(|w| w.0 = 4 << 4);
    TIM8.ccer().write(|w| w.0 = 1);
    // SAFETY: this image exclusively owns the core debug counter. No
    // other task accesses DCB/DWT or configures USART1 interrupts.
    unsafe {
        let mut cp = cortex_m::Peripherals::steal();
        cp.DCB.enable_trace();
        cp.DWT.set_cycle_count(0);
        cp.DWT.enable_cycle_counter();
        NVIC::unmask(Interrupt::USART1);
    }
    wait(now(), 5);
    if cycles() == 0 {
        halt()
    }
}
pub fn on() {
    GPIOC.bsrr().write(|w| w.set_bs(13, true));
    DAC1.mcr().write(|w| w.0 = 1 << 14);
    DAC1.cr().write(|w| w.0 = 1);
    DAC1.dhr12r(0).write(|w| w.0 = 2048);
    // Internal PGA x8 with VINM0 bias, PA1/PB14 non-inverting inputs.
    const PGA: u32 = 1 | 1 << 8 | 2 << 5 | 10 << 14;
    OPAMP1.csr().write(|w| w.0 = PGA);
    OPAMP2.csr().write(|w| w.0 = PGA | 1 << 2);
    for a in [ADC1, ADC2] {
        a.cr().write(|w| w.0 = 1 << 28)
    }
    ADC12_COMMON.ccr().write(|w| w.0 = 2 << 16);
    wait(now(), 50);
    for a in [ADC1, ADC2] {
        a.cr().modify(|w| w.0 |= ADCAL)
    }
    until(1000, || {
        (ADC1.cr().read().0 | ADC2.cr().read().0) & ADCAL == 0
    });
    wait(now(), 5);
    ADC12_COMMON.ccr().write(|w| w.0 = 2 << 16 | 2 << 14 | 6);
    for (a, channel) in [(ADC1, 13), (ADC2, 16)] {
        a.smpr2().write(|w| w.0 = 2 << (3 * (channel - 10)));
        a.sqr1().write(|w| w.0 = channel << 6);
        a.isr().write(|w| w.0 = 1);
    }
    ADC1.cfgr().write(|w| w.0 = 7 << 5 | 1 << 10);
    ADC2.cfgr().write(|w| w.0 = 0);
    for a in [ADC2, ADC1] {
        a.cr().modify(|w| w.0 |= 1)
    }
    until(500, || ADC1.isr().read().0 & ADC2.isr().read().0 & 1 != 0);
    DMAMUX1.ccr(0).write(|w| w.0 = 5);
    DMA1.ch(0)
        .par()
        .write_value(ADC12_COMMON.cdr().as_ptr() as u32);
}
pub fn off() {
    quiet();
    for a in [ADC1, ADC2] {
        a.cr().modify(|w| w.0 |= 2)
    }
    until(100, || (ADC1.cr().read().0 | ADC2.cr().read().0) & 1 == 0);
    for a in [ADC1, ADC2] {
        a.cr().write(|w| w.0 = 1 << 29)
    }
    OPAMP1.csr().write(|w| w.0 = 0);
    OPAMP2.csr().write(|w| w.0 = 0);
    DAC1.cr().write(|w| w.0 = 0);
}

/// Borrow exactly one static SRAM row until DMA is quiescent. Even when a
/// trigger is missed we stop both timers and disarm the ADC before returning.
pub fn fire(tx: usize, swap: bool, drive: bool, row: &mut [u32; SAMPLES]) -> bool {
    GPIOA.bsrr().write(|w| w.0 = (RUN | TEN | MARK) << 16);
    GPIOB.bsrr().write(|w| w.0 = LISTEN << 16);
    let ab = (receiver(tx, 0, swap) << 3 | receiver(tx, 1, swap) << 6) as u32;
    let tx = tx as u32;
    GPIOF.bsrr().write(|w| w.0 = tx | (3 ^ tx) << 16);
    GPIOB.bsrr().write(|w| w.0 = ab | (ADDR ^ ab) << 16);
    GPIOB.bsrr().write(|w| w.0 = LISTEN);
    GPIOA.bsrr().write(|w| w.0 = TEN);
    let start = now();
    TIM1.egr().write(|w| w.set_ug(true));
    TIM8.egr().write(|w| w.set_ug(true));
    let dma = DMA1.ch(0);
    dma.cr().write(|w| w.0 = 0);
    DMA1.ifcr().write(|w| w.0 = 1);
    dma.mar().write_value(row.as_mut_ptr() as u32);
    dma.ndtr().write(|w| w.0 = SAMPLES as u32);
    compiler_fence(Ordering::Release);
    dma.cr()
        .write(|w| w.0 = 1 << 7 | 2 << 10 | 2 << 8 | 2 << 12 | 1);
    for a in [ADC1, ADC2] {
        a.isr().write(|w| w.0 = ADC_OVERRUN | 4 | 8)
    }
    ADC1.cr().modify(|w| w.0 |= ADC_START);
    wait(start, wire::SETTLE_US);
    TIM8.cr1().write(|w| w.0 = 8);
    TIM8.sr().write(|w| w.0 = 0);
    TIM1.sr().write(|w| w.0 = 0);
    GPIOA
        .bsrr()
        .write(|w| w.0 = MARK | if drive { RUN } else { 0 });
    TIM1.cr1().write(|w| w.0 = 9);
    while TIM1.cr1().read().cen() && elapsed(start) < 330 {}
    GPIOA.bsrr().write(|w| w.0 = (RUN | MARK | TEN) << 16);
    let mut failed = TIM1.cr1().read().cen();
    while TIM8.cr1().read().cen() && elapsed(start) < 1300 {}
    wait(now(), 3);
    failed |= TIM8.cr1().read().cen() || TIM8.sr().read().0 & 1 == 0 || TIM1.sr().read().0 & 1 == 0;
    TIM8.cr1().write(|w| w.0 = 0);
    TIM1.cr1().write(|w| w.0 = 0);
    if ADC1.cr().read().0 & ADC_START != 0 {
        ADC1.cr().modify(|w| w.0 |= ADC_STOP)
    }
    until(200, || ADC1.cr().read().0 & ADC_STOP == 0);
    dma.cr().write(|w| w.0 = 0);
    until(20, || !dma.cr().read().en());
    asm::dmb();
    compiler_fence(Ordering::Acquire);
    GPIOB.bsrr().write(|w| w.0 = LISTEN << 16);
    !failed
        && dma.ndtr().read().0 == 0
        && DMA1.isr().read().0 & 10 == 2
        && (ADC1.isr().read().0 | ADC2.isr().read().0) & ADC_OVERRUN == 0
}

static RX: AtomicWaker = AtomicWaker::new();
#[interrupt]
fn USART1() {
    embassy_stm32::pac::USART1.cr1().modify(|w| w.0 &= !RXNE);
    RX.wake();
}
pub fn flush_rx() {
    USART1.rqr().write(|w| w.0 = 1 << 3)
}
pub async fn receive() -> Option<u8> {
    poll_fn(|cx| {
        RX.register(cx.waker());
        cortex_m::interrupt::free(|_| {
            let status = USART1.isr().read().0;
            if status & RX_FAULTS != 0 {
                USART1.icr().write(|w| w.0 = RX_FAULTS);
                flush_rx();
                Poll::Ready(None)
            } else if status & RXNE != 0 {
                Poll::Ready(Some(USART1.rdr().read().0 as u8))
            } else {
                USART1.cr1().modify(|w| w.0 |= RXNE);
                Poll::Pending
            }
        })
    })
    .await
}
pub fn send(bytes: &[u8]) {
    for &b in bytes {
        until(2000, || USART1.isr().read().0 & (1 << 7) != 0);
        USART1.tdr().write(|w| w.0 = u32::from(b));
    }
}
pub fn payload(words: &[u32]) {
    // SAFETY: target is LE and each initialized u32 has four bytes, no
    // padding. Borrow ends before the next acquisition can reuse the data.
    let data = unsafe {
        core::slice::from_raw_parts(words.as_ptr().cast::<u8>(), core::mem::size_of_val(words))
    };
    send(data);
    send(&checksum(data).to_le_bytes())
}
fn counter() -> u32 {
    let start = now();
    loop {
        let n = LPTIM1.cnt().read().0;
        if n == LPTIM1.cnt().read().0 {
            return n;
        }
        if elapsed(start) > 100 {
            halt()
        }
    }
}
fn reload(period: u32) {
    RCC.apb1rstr1().modify(|w| w.set_lptim1rst(true));
    RCC.apb1rstr1().modify(|w| w.set_lptim1rst(false));
    LPTIM1.ier().write(|w| w.0 = ARRM);
    LPTIM1.cr().write(|w| w.0 = 1);
    wait(now(), 2);
    LPTIM1.arr().write(|w| w.0 = period - 1);
    until(1000, || LPTIM1.isr().read().0 & 16 != 0);
    LPTIM1.icr().write(|w| w.0 = 16 | ARRM);
    LPTIM1.cr().modify(|w| w.0 |= 4);
}
pub fn cadence() -> u32 {
    RCC.csr().modify(|w| w.0 |= 1);
    until(5000, || RCC.csr().read().0 & 2 != 0);
    RCC.ccipr().modify(|w| w.0 = (w.0 & !(3 << 18)) | 1 << 18);
    RCC.apb1enr1().modify(|w| w.set_lptim1en(true));
    reload(65536);
    until(1000, || counter() >= 2);
    let start = now();
    until(50_000, || counter() >= 1026);
    let span = elapsed(start);
    if !(20000..=50000).contains(&span) {
        halt()
    }
    let ticks = (1_024_000_000 + span / 2) / span;
    reload(ticks);
    ticks
}
/// Stop 1 retains SRAM. LPTIM1 sets 1 Hz cadence, RX falling edge aborts.
/// Only enable these wake IRQs inside PRIMASK so WFI wakes without dispatch.
pub fn sleep(ticks: u32) -> bool {
    until(2000, || USART1.isr().read().0 & 64 != 0);
    cortex_m::interrupt::free(|_| {
        EXTI.pr(0).write(|w| w.0 = RX_EDGE);
        EXTI.ftsr(0).modify(|w| w.0 |= RX_EDGE);
        EXTI.imr(0).modify(|w| w.0 |= RX_EDGE);
        EXTI.imr(1).modify(|w| w.0 |= 1 << 5);
        let mut scb = unsafe { cortex_m::Peripherals::steal() }.SCB;
        for irq in [Interrupt::EXTI15_10, Interrupt::LPTIM1] {
            NVIC::unpend(irq);
            // SAFETY: both interrupts are masked again before leaving this section.
            unsafe { NVIC::unmask(irq) }
        }
        PWR.cr1().modify(|w| w.0 = (w.0 & !7) | 1);
        scb.set_sleepdeep();
        let before = counter();
        let start = now();
        let ready = LPTIM1.isr().read().0 & ARRM == 0
            && before <= ticks / 2
            && USART1.isr().read().0 & (RXNE | RX_FAULTS) == 0
            && EXTI.pr(0).read().0 & RX_EDGE == 0
            && GPIOA.idr().read().0 & RX_EDGE != 0;
        if ready {
            asm::dsb();
            asm::wfi();
            asm::isb()
        }
        scb.clear_sleepdeep();
        NVIC::mask(Interrupt::EXTI15_10);
        NVIC::mask(Interrupt::LPTIM1);
        RCC.cr().modify(|w| w.set_pllon(true));
        until(5000, || RCC.cr().read().0 & PLL_READY != 0);
        RCC.cfgr().modify(|w| w.set_sw(rcc::Sysclk::PLL1_R));
        until(2000, || RCC.cfgr().read().0 & 12 == 12);
        let slept = (counter() + ticks - before) % ticks;
        TIM2.cnt().write_value(
            start.wrapping_add((u64::from(slept) * 1_000_000 / u64::from(ticks)) as u32),
        );
        let ok = ready && LPTIM1.isr().read().0 & ARRM != 0 && EXTI.pr(0).read().0 & RX_EDGE == 0;
        LPTIM1.icr().write(|w| w.0 = ARRM);
        EXTI.ftsr(0).modify(|w| w.0 &= !RX_EDGE);
        EXTI.imr(0).modify(|w| w.0 &= !RX_EDGE);
        ok
    })
}
