//! Offline replay. Binary signed IQ from stdin, channel/sample/hex lines on stdout.
//! Same block, reset-sample and WL33-cut arguments as the C reference. The
//! fourth argument selects lean, legacy, adaptive or fixed. No radio is driven.
use blue_n1::{Decode, Lean, Wide};
use std::{
    io::{BufWriter, Read, Write, stdin, stdout},
    process::ExitCode,
};

fn replay<R: Decode>(block: usize, mut reset: u32, cut: u8) -> Result<(), u8> {
    if !(1..=512).contains(&block) {
        return Err(2);
    }
    let mut rx = R::default();
    let mut src = stdin().lock();
    let mut dst = BufWriter::new(stdout().lock());
    let mut bytes = [0; 2048];
    loop {
        let mut n = 0;
        while n < block * 4 {
            let count = src.read(&mut bytes[n..block * 4]).map_err(|_| 1)?;
            if count == 0 {
                break;
            }
            n += count;
        }
        if n == 0 {
            break;
        }
        if reset != 0 && rx.samples() == reset {
            reset = 0;
            rx = R::default()
        }
        let mut output = Ok(());
        rx.feed(cut, &bytes[..n], &mut |ch, sample, payload| {
            if output.is_err() {
                return;
            }
            output = (|| {
                write!(dst, "{ch} {sample} ")?;
                for b in payload {
                    write!(dst, "{b:02x}")?
                }
                writeln!(dst)
            })()
        })
        .map_err(|_| 3)?;
        output.map_err(|_| 1)?;
    }
    dst.flush().map_err(|_| 1)?;
    if reset == 0 { Ok(()) } else { Err(1) }
}

fn run() -> Result<(), u8> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let arg = |i: usize, fallback: &'static str| args.get(i).map_or(fallback, String::as_str);
    let block = arg(0, "512").parse().map_err(|_| 2)?;
    let reset = arg(1, "0").parse().map_err(|_| 2)?;
    let cut = arg(2, "2").parse().map_err(|_| 3)?;
    match arg(3, "lean") {
        "lean" => replay::<Lean<true>>(block, reset, cut),
        "legacy" => replay::<Lean<false>>(block, reset, cut),
        "adaptive" => replay::<Wide<false>>(block, reset, cut),
        "fixed" => replay::<Wide<true>>(block, reset, cut),
        _ => Err(2),
    }
}
fn main() -> ExitCode {
    run().map_or_else(ExitCode::from, |_| ExitCode::SUCCESS)
}
