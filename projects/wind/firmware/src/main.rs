//! Standalone G431CB bench image. First discharge all output enables.
//! Only USART receive and the idle executor run asynchronously. Trigger,
//! DMA ownership, calibration and shutdown form one non-yielding transaction.
#![no_std]
#![no_main]
mod board;
use blue_wind::{
    BAD_FRAME, Capture, DIAGNOSTIC, Observation, Reference, SAMPLES, SHOTS, Sequence,
    wire::{self, Command, Parser},
};
use embassy_executor::Spawner;
use static_cell::{ConstStaticCell, StaticCell};
static RAW: ConstStaticCell<Capture> = ConstStaticCell::new([[0; SAMPLES]; SHOTS]);
static CAL: StaticCell<Reference> = StaticCell::new();

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    board::halt()
}
#[cortex_m_rt::exception]
unsafe fn HardFault(_: &cortex_m_rt::ExceptionFrame) -> ! {
    board::halt()
}
#[cortex_m_rt::exception]
unsafe fn DefaultHandler(_: i16) {
    board::halt()
}

struct Head {
    serial: u32,
    r: &'static mut Reference,
    raw: &'static mut Capture,
}
impl Head {
    fn run(&mut self, cmd: Command) {
        self.serial = self.serial.wrapping_add(1);
        let mut seq = Sequence::new(self.serial, cmd.swapped());
        let start = board::now();
        board::on();
        for t in 0..SHOTS {
            let slot = wire::FIRST_SLOT_US + t as u32 * wire::SLOT_US;
            board::wait(start, slot);
            let bad = board::elapsed(start) > slot + 5
                || !board::fire(t, cmd.swapped(), cmd.op() != 5, &mut self.raw[t]);
            if !seq.complete(self.serial, t, SAMPLES, bad) {
                break;
            }
        }
        board::off();
        let tick = board::cycles();
        let mut out = if !seq.ready() {
            self.r.invalidate();
            Observation {
                status: BAD_FRAME,
                ..Observation::default()
            }
        } else if cmd.evaluation() <= 3 || cmd.raw() >= 128 {
            self.r.evaluate(self.raw, &seq, cmd.evaluation())
        } else {
            Observation {
                status: DIAGNOSTIC,
                ..Observation::default()
            }
        };
        let edges = (cmd.op() == 7)
            .then(|| self.r.edges(&out, cmd.swapped()))
            .flatten();
        let cycles = board::cycles().wrapping_sub(tick);
        if cmd.evaluation() == 2
            && (cycles > wire::MAX_CYCLES || cmd.op() == 7 && edges.is_none() && out.status == 0)
        {
            out.reject(BAD_FRAME)
        }
        board::send(&wire::header(cmd, self.serial, start, &out, cycles));
        match (cmd.op(), out.status) {
            (3, DIAGNOSTIC) => board::payload(&out.delay.map(f32::to_bits)),
            (4 | 5, DIAGNOSTIC) => board::payload(self.raw.as_flattened()),
            (7, 0) => {
                if let Some(e) = edges {
                    board::payload(&e.map(f32::to_bits))
                }
            }
            _ => (),
        }
    }
}
#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    board::init();
    let mut head = Head {
        serial: 0,
        r: CAL.init_with(Reference::default),
        raw: RAW.take(),
    };
    let mut parser = Parser::default();
    loop {
        let Some(b) = board::receive().await else {
            parser = Parser::default();
            continue;
        };
        if let Some(cmd) = parser.push(b, board::now()) {
            if cmd.op() != 6 {
                head.run(cmd);
                continue;
            }
            if !head.r.calibrated(cmd.swapped()) {
                continue;
            }
            let ticks = board::cadence();
            loop {
                head.run(cmd.measurement());
                if !head.r.calibrated(cmd.swapped()) || !board::sleep(ticks) {
                    board::flush_rx();
                    break;
                }
            }
        }
    }
}
