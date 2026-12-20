//! TIM1 on S1 D.3. Call from the ADC apex interrupt with a fresh calibrated
//! frame. Serialize with the independent timeout (timeout has priority).
//! The board application owns the independent wake/arm handshake and reset.
//! Keep this path synchronous. A cooperative task cannot promise 20 us.
use crate::{Fault, Frame, Loop, Pwm, profile::*};
use embassy_stm32::{
    Peri,
    pac::{GPIOA, GPIOB, GPIOF, RCC, TIM1},
    peripherals,
};
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Motor {
    /// DFRobot 2804 with AS5600 and the exact exported FIT1034 profile.
    Fit1034,
    /// Frame dimensions alone establish neither winding nor rotor feedback.
    Unidentified2804,
    Unknown,
}
pub struct Driver<'d> {
    _timer: Peri<'d, peripherals::TIM1>,
    current: Loop,
}
const DIR: u32 = 1 << 4;
fn inhibit() {
    GPIOB.bsrr().write(|w| w.set_br(9, true));
    GPIOA.bsrr().write(|w| w.set_br(11, true));
    TIM1.bdtr().modify(|w| w.set_moe(false));
    for n in 0..3 {
        TIM1.ccr(n).write(|w| w.0 = 0)
    }
    TIM1.egr().write(|w| w.set_ug(true));
}
impl<'d> Driver<'d> {
    /// Requires initialized G431, PA8..10 AF6, PA11 and PB9 low outputs, PA12
    /// and PF0..1 external interlock inputs. Configure with isolated motor power.
    pub fn configure(timer: Peri<'d, peripherals::TIM1>, motor: Motor) -> Result<Self, Fault> {
        RCC.apb2enr().modify(|w| w.set_tim1en(true));
        let _ = RCC.apb2enr().read();
        inhibit();
        if motor != Motor::Fit1034 {
            return Err(Fault::Interlock);
        }
        if embassy_stm32::rcc::frequency::<peripherals::TIM1>().0 != CLOCK {
            return Err(Fault::Timer);
        }
        TIM1.cr1().write(|w| w.0 = (1 << 5) | (1 << 7)); // center aligned mode 1, ARR preload
        TIM1.psc().write_value(0);
        TIM1.rcr().write(|w| w.0 = 0);
        TIM1.arr().write(|w| w.0 = ARR);
        const PWM1_PRELOAD: u32 = 6 << 4 | 1 << 3;
        TIM1.ccmr_output(0)
            .write(|w| w.0 = PWM1_PRELOAD | PWM1_PRELOAD << 8);
        TIM1.ccmr_output(1).write(|w| w.0 = PWM1_PRELOAD);
        TIM1.ccer().write(|w| w.0 = 0x111);
        TIM1.bdtr().write(|w| w.0 = 0);
        TIM1.egr().write(|w| w.set_ug(true));
        TIM1.sr().write(|w| w.0 = 0);
        TIM1.cr1().modify(|w| w.set_cen(true));
        Ok(Self {
            _timer: timer,
            current: Loop::default(),
        })
    }
    pub fn timeout(&mut self) -> Fault {
        inhibit();
        self.current.trip(Fault::Timer)
    }
    pub fn fault(&self) -> Option<Fault> {
        self.current.fault()
    }
    pub fn cycle(&mut self, mut f: Frame) -> Result<Option<Pwm>, Fault> {
        let pf = GPIOF.idr().read().0;
        f.clear_n = pf & 1 != 0;
        f.permit = pf & 2 != 0;
        f.enabled = GPIOA.idr().read().0 & (1 << 12) != 0;
        let pwm = match self.current.step(Some(f)) {
            Ok(Some(p)) => p,
            other => {
                inhibit();
                return other;
            }
        };
        if TIM1.cr1().read().0 & DIR == 0
            || TIM1.arr().read().0 != ARR
            || TIM1.psc().read() != 0
            || TIM1.cnt().read().0 < 128
        {
            return Err(self.timeout());
        }
        TIM1.cr1().modify(|w| w.set_udis(true));
        for (n, duty) in pwm.ticks.into_iter().enumerate() {
            TIM1.ccr(n).write(|w| w.0 = duty.into())
        }
        TIM1.cr1().modify(|w| w.set_udis(false));
        if TIM1.cr1().read().0 & DIR == 0
            || GPIOA.idr().read().0 & (1 << 12) == 0
            || GPIOF.idr().read().0 & 3 != 3
        {
            return Err(self.timeout());
        }
        TIM1.bdtr().modify(|w| w.set_moe(true));
        Ok(Some(pwm))
    }
}
impl Drop for Driver<'_> {
    fn drop(&mut self) {
        inhibit()
    }
}
