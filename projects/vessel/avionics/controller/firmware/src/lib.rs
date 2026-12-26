#![no_std]
//! An output-inhibited VC1 integration bench. Only the portable sailing
//! engine can choose a heading. No board HAL, flash, pins or drive-enable
//! signal is exposed through this API.
#![forbid(unsafe_code)]

pub mod bus;
#[cfg(feature = "host")]
extern crate std;
#[cfg(feature = "host")]
pub mod bridge;
pub mod fixture;
mod integration;
pub mod power;
pub mod ps1;
pub mod route;
pub mod sensors;
pub mod state;
pub mod trial;
pub use integration::*;

/// The diagnostic bitmap is retained at first loss together with its boot
/// timestamp. Later faults accumulate without resetting that timestamp.
pub const RESET: u32 = 1;
pub const STORAGE: u32 = 1 << 1;
pub const AUTHORITY: u32 = 1 << 2;
pub const POWER: u32 = 1 << 3;
pub const WING: u32 = 1 << 4;
pub const HELM: u32 = 1 << 5;
pub const AIR: u32 = 1 << 6;
pub const RADIO: u32 = 1 << 7;
pub const WATCH: u32 = 1 << 8;
pub const FLOOD: u32 = 1 << 9;
pub const SENSOR: u32 = 1 << 10;
pub const DEADLINE: u32 = 1 << 11;
pub const CONTROL: u32 = 1 << 12;
pub const ROUTE: u32 = 1 << 13;
pub const EXTERNAL_STOP: u32 = 1 << 14;
