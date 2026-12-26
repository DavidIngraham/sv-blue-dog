# H1 direct battery drive and service rails

18 December 2026 · SC-01 · Parts selection for the next prototype. PD1 Rev C and S1 Rev D remain 12 V bench designs. Do not jumper U50.

## Which rail needs regulation?

I would remove U50. The 12 V assumption came from the [drive study](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/sailing/analysis/worm_assembly.md). The [H1 pack](../../../../../models/science/mission.sysml) spans 10–16.8 V. S1 already converts VIN to 3.3 V with a [4–36 V TPS560430X](https://www.ti.com/lit/ds/symlink/tps560430.pdf). Its [DRV8313](https://www.ti.com/lit/ds/symlink/drv8313.pdf) takes 8–60 V on VM. The bridge applies pulse-width modulation to the phases. Firmware still has to sense the bus and regulate current. A higher supply increases current slew and ripple at a given switching frequency. At low charge the motor can run out of voltage for speed or torque. Check both ends under load.

Keep F50 and the logic switch upstream of both axes. Feed J51 and J52 pin 1 with switched protected pack voltage. Take pin 3 through the additional F52, hardware-controlled Q52 and physical J50 stop. Keep separate returns on pins 2 and 4. Verify logic before granting motion. Maintain the PS1 latch, local inhibit, fresh arm edge and loss-of-permission response. Never connect a motor winding directly to the battery.

* Rev C D59 is SMBJ13A and both S1 D1s are SMBJ16A. Their [working standoffs](https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smbj) are below 16.8 V. Recoordinate protection on both boards, including PD1 D40, the 30 V switches and 25 V capacitors. An 18 V standoff alone does not guarantee a safe clamp. S1 R8/R9 produce 2.56 V at 16.8 V but reach 3.3 V at 21.63 V. Protect the ADC during surges and loss of logic power. Verify the nominal 8.91 V local inhibit with harness drop at 10 V.
* Measure simultaneous braking and backdrive with a sinking emulator, then with charge refused, BMS open and the physical stop open. Account for single-FET body diodes and downstream stored energy. Size local capacitance and a brake dissipation path from measured energy and repetition rate. Do not rely on a TVS or battery acceptance for sustained braking. Confirm interruption and branch protection with both axes starting and stalled.
* The [H1 virtual drive](../../../assembly/analysis/README.md) uses the 3268G018BX4 on both axes. The S1 bench design targets 2804 motors with a nominal +0.794 A shunt trip. The V2 study uses 2.90 A peak phase. These are different configurations. Neither the 8.40 W simulated 10 ms peak nor the input voltage check qualifies S1 for V2. Confirm the actual winding and bridge before applying load.

## Five-board sourcing screen

| Function | Candidate | USD per PD1 before support parts |
| --- | --- | ---: |
| U40 and U41 | Two [TPS62932DRLR](https://www.digikey.com/en/products/detail/texas-instruments/TPS62932DRLR/16186271) with separate 5 V and 3.3 V feedback and inductors | 1.95 |
| U50 | Remove conversion, retain protection | 0 |
| U51 | [REC15E-2412SZ](https://www.digikey.com/en/products/detail/recom-power/REC15E-2412SZ/9598229), isolated 9–36 V to 12 V, 1.25 A | 27.12 |

The [RECOM module](https://recom-power.com/pdf/Econoline/REC15E-Z.pdf) matches the nominal one-inch body. Redraw the symbol and verify the land pattern. Pins 1–6 are input positive, input return, control, isolated return, trim and output positive. Retain Q51 and F53. The [lab allocation](../../../../../models/science/budget.sysml) is 10 W at the pack. Peak and warmup are unknown. At 15 W out, 85% assumed efficiency and 10 V in, 1.76 A approaches F51's 2 A. Test inrush, thermal derating and the actual peak before downsizing. Keep the lab return isolated.

| PD1 assembled, USD each | 8S4P | 12S8P |
| --- | ---: | ---: |
| Rev C | 353.90 | 373.31 |
| Direct 4S with new service and lab rails | **230.94** | **250.35** |
| Same service and lab changes with [TPS552892](https://www.digikey.com/en/products/detail/texas-instruments/TPS552892RYQR/21298684) regulated drive | 243.81 | 263.22 |
| Same with [LTC3119](https://www.digikey.com/en/products/detail/analog-devices-inc/LTC3119EFE-PBF/6419500) regulated drive | 261.37 | 280.78 |

The [Rev C base](rev-c/Assembly-cost.csv) retains PCB and labour assumptions. Replace $169.78 in modules with $29.07 in parts, $8 support components, $6 provisional PD1 protection and $3.75 incremental assembly and reserve. Varying only these additions gives $223–247 paired and $242–267 independent. Excludes S1 changes, any separate braking assembly, pack, deck, freight, tax and qualification. No board shrink or labour saving assumed. Regulated alternatives retain 12 V if required. [TI](https://www.ti.com/lit/ds/symlink/tps552892.pdf) offers greater input margin while [ADI](https://www.analog.com/en/products/ltc3119.html) advertises 35 µA burst idle with only 1.2 V operating headroom at full charge.

## Standby priorities

At 14.4 V over 336 hours each continuous milliamp costs 4.84 Wh. These are separate sensitivities. Never add no-load current to a loss already accounted for by loaded efficiency.

* The [THN module](https://www.tracopower.com/products/thn30.pdf) specifies 12 mA typical unloaded at nominal input. Q50 already cuts that draw when off. Removing U50 avoids its enabled losses. Compare at actual idle, hold and motion duty. S1 logic still draws an estimated 3.86 mW per axis at 14.4 V and 4.06 mW at 16.8 V before MCU, leakage and communications. Test against 5 mW per axis with VM physically off.
* Each [TSR 2](https://www.tracopower.com/products/tsr2.pdf) uses 1 mA typical unloaded per the electrical table. The [TPS62932](https://www.ti.com/lit/ds/symlink/tps62932.pdf) specifies 12 µA typical non-switching and 2 µA shutdown per chip. Enable 5 V for HOST_EN or RADIO_EN and 3.3 V for NAV_EN. Keep branch gates, avoid GPIO backfeed and test cold start, watchdog timing and simultaneous host/radio overload. Keep PS1 on U1. Verify switching and divider current on actual boards.
* At 14.4 V direct, R501 sinks about 0.94 mA with ideal D50 clamping and R521 about 0.28 mA without a clamp. Together that is 5.88 Wh if held for 14 days. Q52 has no gate clamp in Rev C. Check gate stress at full charge and during transients. Evaluate lower static gate current while preserving turnoff speed and fail-safe operation. R2/R3 consume another 52 µA continuously. Preserve brownout thresholds.
* Use Q51 between lab windows. RECOM specifies 7 mA unloaded and 2 mA disabled at 24 V. Measure at 4S. Four five-minute windows daily total only 4.67 hours in 14 days. Confirm no telemetry backfeed.

Run `uv run python -m projects.vessel.power.distribution.analysis.converters` to regenerate `build/analysis/pd1/converter-screen.json` with source hashes and runtime revision. This is a component screen. No current savings enter mission predictions.
