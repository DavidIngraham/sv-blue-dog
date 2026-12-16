# How much power does it take to know where the boat is and sail a transect?

The question is whether I can move the scientific payload through the right locations on a practical energy budget. A motor that saves energy by missing the sample is a poor bargain. I compare the energy of **all** attempts per finished strip with all six locations sampled, and per eligible reading. The measurements are simulated opportunities. I still need water samples paired to a fixed station to judge the scientific value.

## Accounting boundary

The [identified installation](../../models/verification-system/wing-feedback.sysml) is the experimental NR-01-W105 crescent wing with 1.45 rad/s loaded speed and a 2.25 Nm mechanical limit. Navigation uses the [V2 inertial and satellite filter](../../models/verification-system/mems-navigation.sysml). There is no charging dock, assist propulsion or solar credit. The published mission, recovery rules, battery reserve and equipment decisions stay in force.

The [state profile](../../models/verification-system/state-power.sysml) and [drive profile](../../models/verification-system/drive-energy.sysml) are optional inputs to the [dynamic meter](../../packages/sailing/src/river/dynamic.rs). I distinguish three electrical boundaries.

1. **State and control** includes the microcontroller, navigation receiver, inertial and magnetic sensors, wind sensor and its interface, the antenna and receiver carrier allowance, local regulator idle current and conversion losses. The processor includes all scheduled work, including ordinary health and safety checks. No additional control processor is charged.
2. **State and drives** adds the simultaneous wing and rudder bus loads. It excludes the instrument, radios, lamps, general installation overhead, the collision-sensing computer, AIS and cameras. I use this subtotal to compare motion and control options.
3. **Whole boat** retains the existing allowances, including collision sensing and the 10 W science load when enabled. It adds separately identified residuals, allocation margins, remaining services and any minimum safety draw. Battery energy includes modeled charge/discharge efficiency and self-discharge. The [prior budget](../../models/configurations/upwind.sysml) calls the *perception companion* `computeW`. The vessel microcontroller is in shared housekeeping. Removing `computeW` alone would not isolate the controller.

The [installed equipment](../../models/configurations/installation-shared.sysml), [service budget](../../models/configurations/service-power.sysml) and [perception budget](../../models/configurations/avoidance-budget.sysml) overlap with the detailed components. At each integration step I subtract each original allocation once and put back the larger of its allocation or the newly estimated group load. Here are the four groups at the equipment bus.

| Original allowance | W | Meter group |
| --- | ---: | --- |
| Shared housekeeping | 0.400 | MCU and new local regulator idle plus separately retained watchdog and distribution |
| Navigation | 0.167 | GNSS receiver, carrier and antenna |
| Wind | 0.0705 | Anemometer and wired interface |
| Perception attitude interface | 0.333 | Inertial and magnetic sensors plus separately retained interface rail |

The unassigned part of a larger prior allowance appears as `allocation_margin`. It is deliberately protected from assumed savings. The watchdog/distribution allowance is 0.380 W on the bus and the perception-shared interface allowance is 0.290 W on its rail before conversion. Both are uncertain portions of larger original estimates. I cannot attribute all of either one to estimating motion. The full-boat calculation also retains the remaining load separately, including visibility and safety equipment. It does not add these allowances a second time to the full service budget.

## Sensor and processor assumptions

The following are starting points for a bench test, with supplier conditions separated from assumptions about this installation.

| Component | Supplier basis | Trial use |
| --- | --- | --- |
| [STM32U575, DS13737 Tables 37 and 44](https://www.st.com/resource/en/datasheet/stm32u575zi.pdf#page=163) | At 4 MHz, range 4, 25°C, LDO, typical 0.49 mA running and 0.25 mA asleep. The characterization disables peripherals and uses specified flash and cache conditions. | Use 3 V and elapsed busy and sleep intervals. At 55°C try 0.82/0.58 mA. A separate 12 MHz sensitivity uses 1.05/0.43 mA typical at 25°C. No clock change is applied to the board. |
| [MAX-M10S Table 15](https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf#page=13) | GPS, Galileo and BeiDou B1I at 3 V. Acquisition 11.5 mA plus 2.3 mA on I/O, continuous tracking 9.5 plus 2.3 mA. Startup may draw 100 mA. | Nominally charge 27 s of acquisition power at every trial start, 90 s in stress. Maintain power through lost reports. The 2 Hz transport, time to first fix and carrier demand are independent assumptions. No 100 mA inrush waveform is modeled. |
| [Bosch BMI088 §1.1.1](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi088-ds001.pdf#page=8) | Normal operation, 150 µA accelerometer and 5 mA gyroscope. | Leave the sensor powered. Deliver processed measurements at 20 Hz. Decimating output does not make current proportional to packet count. |
| [IST8310 §4.3](https://prod-parts-data.s3.amazonaws.com/iST8310/datasheet/1_IST8310Datasheet3DMagneticSensors.pdf#page=9) | 72 µA at 8 measurements/s under the specified split-supply test conditions. | Use 72 µA at a nominal 3 V as a proxy for the 5 Hz service. Verify actual averaging, board rails and calibration. |
| [Calypso ULP Wired Mini](https://www.calypsoinstruments.com/web/content/62187?download=true) | UART at 38,400 baud, 5 V, 0.15 mA at **1 Hz**. The [existing choice](../../models/configurations/wind-equipment.sysml) allows 50 mW for its interface. | Simulation delivers wind at **5 Hz**. Assume five times the 1 Hz sensor draw, 3.75 mW, and test 12 mW. Verify supported rate, actual current, start threshold and noise before using this service. |

GNSS means satellite navigation. The meter uses acquisition power even though simulated fixes arrive from the start. It makes no claim that a cold receiver can navigate immediately. Short repeated runs charge more acquisition time than one continuous voyage. The data-sheet profile does not qualify a particular module firmware, antenna, tether, mounting location, converter or enclosure temperature.

Each 100 ms grant creates a bounded amount of modeled CPU work. At the provisional nominal setting the base cost is 8,000 cycles, with 35,000 per inertial propagation or replay after a delayed observation, 32,000 per GNSS correction and 24,000 per magnetic report. Each status, wind or scan packet adds 1,000 cycles. A plan adds 7,000 and active feedback 8,000, with 1,000 for an inactive grant. The [controller](../../packages/sailing/src/lib.rs) counts events. A count includes an arriving invalid packet even if a correction is rejected. The correction proxy cannot reproduce every branch of the covariance update. Uncounted device drivers, interrupt service, schedulers, bus contention and memory stalls need measurement.

The meter carries unfinished work forward, caps active time to each elapsed interval, and charges sleep for the rest. A grant with more work pending than its period is a **projected deadline overrun**. Since the simulator still executes the control step synchronously, these counts flag unsupported timing. They do not predict the effects of a late command. The final termination observation has no following integration interval. Processor increments by task use the run-minus-sleep current and estimated cycles. Their sum includes queued work, while the energy meter charges only the fraction actually elapsed. Host run times never supply board currents or deadlines.

## Hardware changes worth testing

I kept the low-overhead and high-demand profiles as component hypotheses so that each can be challenged on the bench. In a [shared installation](../../models/configurations/installation-shared.sysml), treating the entire housekeeping allowance as MCU consumption would overstate the return from scheduling changes.

| Quantity | Nominal | Lower losses | Adverse |
| --- | ---: | ---: | ---: |
| Working conversion efficiency for state electronics | 90% | 93% | 78% |
| Local regulator idle, equipment bus mW | 10 | 1 | 40 |
| Wind interface, regulated mW | 50 | 4 | 100 |
| GNSS antenna and carrier, regulated mW | 120 | 18 | 200 |
| Shared watchdog and distribution residual, bus mW | 380 | 80 | 550 |
| Attitude interface residual, regulated mW | 290 | 15 | 350 |
| Wing and rudder effective efficiencies | 40%, 65% | 62%, 78% | 30%, 50% |
| No-load current factor | 1 | 0.5 | 1.5 |
| Copper resistance factor | 1 | 0.75 | 1.4 |
| Driver conversion efficiency | 90% | 95% | 80% |

The [TPS543620](https://www.ti.com/lit/ds/symlink/tps543620.pdf#page=5) gives 1.2 mA typical non-switching VIN current in the specified 12 V test. The [TPS55288](https://www.ti.com/lit/ds/symlink/tps55288.pdf#page=6) gives 760 µA typical at its VIN pin in the enabled, non-switching test. A 12 V illustration sums to 23.5 mW before switching and other loads. These converters belong in the shared distribution residual. The 1 mW low-idle hypothesis applies only to a separate **local** regulator. For instance, a [TPS62840](https://www.ti.com/product/TPS62840) on a regulated 5 V input has a 60 nA typical quiescent benchmark. A datasheet idle value cannot determine the regulated power at the boat’s actual pulsed loads.

The [MAX-M10S integration manual](https://content.u-blox.com/sites/default/files/MAX-M10S_IntegrationManual_UBX-20053088.pdf#page=85) covers passive and powered antennas. Try a passive antenna and a short route to the antenna port, then compare satellite visibility, reacquisition and voltage at the receiver with the powered installation. For the UART link, try a low-current translator such as the [TXU0202](https://www.ti.com/product/TXU0202) and measure cable drive, idle and protection current at full mast length. A lower residual for the attitude interface needs evidence that an autonomous controller can use its own bus while the rest of the carrier stays within budget. No camera or perception sleep credit is taken here.

### A specific wing-drive alternative

The [Pololu 2829 specifications](https://www.pololu.com/product/2829/specs) report 67 rpm and 0.20 A unloaded at 12 V, and a peak-efficiency point at 58 rpm, 6.5 kgf cm and 0.72 A. The published 5.5 A stall current is extrapolated. The [native motor fit](../../models/verification-system/state-power.sysml) assumes an additional reduction of 4.189 to one at 85% efficiency. That places the catalog point at 1.45 rad/s and 2.270 Nm, slightly over the 2.25 Nm trial rating. It remains a calibration comparison. The trial keeps its original torque rating and 2 A current ceiling.

The effective output constant is 4.365 Nm/A after subtracting free current. Winding resistance is estimated at 2.182 Ω from voltage over extrapolated stall current. The no-load point gives a back-EMF constant of 6.904 V per rad/s at the loaded shaft reference. Their ratio gives a lumped transmission coefficient of 0.632. The fitted motor input at the catalog efficiency point is 8.34 W against 8.64 W published. That agreement uses the same data that supplied the fit. The simulated supply excludes inrush and winding heating transients.

A spur gearbox cannot be assumed to hold the wing without electrical power. The 37D profile charges active holding current and braking losses. It receives no free lock or regeneration credit. The nominal sensitivity assumes a self-holding wing and active rudder. For the higher and lower efficiency bounds I change the output torque constant with gearbox efficiency to hold the speed-voltage constant fixed. No simulated installation includes the extra mass, final reduction geometry, backlash, thermal limits or waterproofing of an actual motor. A voltage or current limit marks an unsupported part of the recorded motion. It does not make a trajectory dynamically achievable.

## Matched experiment

The [study driver](state_power.py) takes its configurations from native OpenSysML. It draws 12 previously unused weather seeds across six ordinary cases, mirrored headings and both aerodynamic brackets. These 288 attempts per arm include a straight reach, an upwind route, the same upwind route in crossed swell, departure from rest, a jibe and rough water. No actors or false returns are generated on those routes. The receiver and safety checks continue to run. An additional three draws across four faults and both mirrors and coefficient brackets give 48 fault attempts per arm. A separate unchanged traffic guard uses the original 20 encounters from one new draw, across the three policies only. That guard makes no power comparison or sensor claim.

For each pairing the controller still sees only its sensor inputs. The 10 ms integration step resolves a 100 ms command period. Energy is integrated through termination. Mean power divides total joules by total elapsed seconds, including failures and disabled intervals. The peak is the largest simultaneous power in an integration interval. It excludes switching ripple, short startup spikes and thermal constraints. Means are duration weighted. Headings and aerodynamic assumptions reuse the same weather draw and do not constitute additional independent samples.

The fixed-meter arm still runs today’s economy controller. It changes the power meter alone. In the V2 arms, the reference controller, disturbed-motion damping and adaptive alternative use the [same motion estimates](../../models/verification-system/low-power-control.sysml). Electrical sensitivities change neither control parameters nor shaft dynamics. I check that they preserve the entire motion and sampling result, independently of the energy record. All arms retain the reference service and allocation safeguards.

A strip counts as covered only if the route finished and each cell contains at least one eligible reading. The stricter electrical and timing check also withholds credit for whole attempts with any simulated overcurrent or voltage limit, excess shaft effort, excessive simulated mast torque or modeled deadline overrun. Its denominator can therefore be empty. In either calculation I charge all attempts. This is a sensitivity to unsupported motion and timing. Without a motor-coupled plant or measured target intervals it cannot predict the resulting route.

## Results on 288 traffic-free attempts per alternative

**I would keep the reference pilot and measure the interfaces and the drives first.** The two alternative controllers reduced the state-and-drive subtotal by only 11–12 mW. Both increased total battery withdrawal on every weather draw and lost previously sampled locations. The component sensitivities make a larger difference, but their assumed losses and operating modes need test data.

### What changed in the electrical estimate?

| Control and components | State W | Wing W | Rudder W | State + drives W | Peak state + drives W | Full bus W | Battery Wh total | Supported covered finishes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original meter | — | 0.515 | 0.465 | — | — | 28.01 | 285.08 | — |
| Reference | 0.263 | 0.262 | 0.304 | 0.829 | 8.26 | 27.61 | 281.02 | 270 |
| Damped | 0.263 | 0.263 | 0.292 | 0.817 | 8.04 | 27.59 | 281.42 | 268 |
| Adaptive | 0.263 | 0.262 | 0.294 | 0.818 | 8.03 | 27.60 | 281.42 | 269 |
| Adaptive, 75% cycles | 0.262 | 0.262 | 0.294 | 0.818 | 8.03 | 27.60 | 281.42 | 269 |
| Adaptive, 150% cycles | 0.263 | 0.262 | 0.294 | 0.818 | 8.03 | 27.60 | 281.42 | 0 |
| Adaptive, 12 MHz | 0.263 | 0.262 | 0.294 | 0.819 | 8.03 | 27.60 | 281.42 | 269 |
| Adaptive, lighter interfaces | 0.086 | 0.262 | 0.294 | 0.642 | 7.85 | 27.58 | 281.28 | 269 |
| Adaptive, lower drive losses | 0.263 | 0.168 | 0.161 | 0.592 | 4.16 | 27.37 | 279.11 | 269 |
| Adaptive, both changes | 0.086 | 0.168 | 0.161 | 0.415 | 3.99 | 27.35 | 278.97 | 269 |
| Adaptive, both at 12 MHz | 0.087 | 0.168 | 0.161 | 0.416 | 3.99 | 27.35 | 278.97 | 269 |
| Adaptive, adverse | 0.513 | 0.450 | 0.655 | 1.618 | 17.87 | 28.67 | 292.38 | 0 |
| Adaptive, 37D | 0.263 | 0.330 | 0.294 | 0.886 | 7.19 | 27.66 | 282.12 | 269 |
| Reference, both changes | 0.086 | 0.168 | 0.164 | 0.418 | 4.17 | 27.36 | 278.49 | 270 |
| Reference, 37D | 0.263 | 0.331 | 0.304 | 0.898 | 7.52 | 27.68 | 281.72 | 270 |

The original meter assigned 0.9803 W to the drives. The dynamic reference assigned 0.5664 W to the same motion. That is a change of model, with no demonstrated energy saving. The [drive note](drive_energy.md) details the old moving threshold, signed mechanical load and winding accounting in the new calculation. At 10 ms the reference simultaneous state-and-drive peak was 8.26 W and the whole-bus peak was 35.06 W. The peak of a sum comes from the same integration interval. Summing channel maxima from different times would overstate the coincident peak.

| Equipment bus component | Reference mean W | Lower interfaces and drives, same pilot W |
| --- | ---: | ---: |
| Satellite module, carrier and antenna | 0.17424 | 0.05894 |
| Inertial sensor | 0.01717 | 0.01661 |
| Magnetic sensor | 0.00024 | 0.00023 |
| Anemometer and interface | 0.05972 | 0.00833 |
| MCU | 0.00118 | 0.00115 |
| Regulator idle | 0.01000 | 0.00100 |
| **State and control** | **0.26255** | **0.08627** |
| Wing and rudder | 0.56645 | 0.33150 |
| **State and drives** | **0.82900** | **0.41777** |
| Shared support residual | 0.38000 | 0.08000 |
| Attitude and carrier residual | 0.32222 | 0.01613 |
| Protected allocation difference | 0.01958 | 0.78809 |
| Other installed services and perception | 16.07533 | 16.07533 |
| Science payload | 9.97039 | 9.97039 |
| Minimum safety allowance above the rest | 0.00963 | 0.00969 |
| **Complete bus** | **27.60615** | **27.35740** |
| **Battery** | **30.69350** | **30.41711** |

The state figures above include conversion. Before conversion the satellite module alone averaged 36.82 mW, compared with 120 mW assumed for its antenna and carrier. The wind instrument itself was assigned 3.75 mW against 50 mW of interface power. Converting the state rails accounts for 25.26 mW within the nominal group. This makes carrier, interface and converter measurements more valuable than further reductions in planning frequency.

| Contribution to the two drives | Mean mW |
| --- | ---: |
| Driver overhead | 199.4 |
| Copper heating | 184.9 |
| Gear loss | 74.7 |
| No-load motion | 53.7 |
| Converter losses | 36.7 |
| Work opposing external load | 14.8 |
| Additional friction | 2.3 |

The standing driver load and winding loss together account for 68% of the drive total. Rudder copper alone consumes 134 mW. The catalog fit raises the wing’s equivalent no-load work from 0.227 to 0.776 Wh over the same 32,960 seconds, while reducing the simultaneous state-and-drive peak from 8.26 to 7.52 W. There is no evidence here to buy that motor for lower average demand.

If this particular mix repeated for 24 hours, the reference state and drives would draw **19.90 Wh** at the equipment bus. Lower interfaces and drive losses together imply **10.03 Wh** on identical reference motion and the catalog gearmotor **21.55 Wh**. The corresponding battery equivalents with all services retained are 736.64, 730.01 and 738.48 Wh. This is a rate extrapolation from short trips, including repeated satellite startup. No continuous deployment was simulated. Capacity, weather persistence, idle and service periods need separate evidence.

### Does the saving survive the sampling objective?

| Controller | Finished | Upwind | Full strips at finish | Eligible readings | Lost / gained cells | Longer gaps | Strip Wh, state + drives | Strip Wh, battery | mWh per reading, battery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reference | 288 | 96 | 270 | 14566 / 16626 | 0 / 0 | 0 | 0.0281 | 1.0408 | 19.29 |
| Damped | 288 | 96 | 268 | 14597 / 16661 | 16 / 13 | 11 | 0.0280 | 1.0501 | 19.28 |
| Adaptive | 288 | 96 | 269 | 14601 / 16657 | 14 / 13 | 12 | 0.0279 | 1.0462 | 19.27 |

The upwind denominator is 96, half in crossed swell. All three pilots covered all 96, with 483 tacks per pilot in that set. All 288 navigation attempts finished in each arm. The representative mean of route root-mean-square cross-track error was 3.26 m for the reference and 3.28 m for the adaptive pilot. The minimum modeled reserve margin stayed above 1,386 Wh because each attempt starts afresh. There is no accumulating endurance credit. The published installation and equipment hypotheses still apply.

The [adaptive pilot](low_power_control.md) cut rough-water drive demand from 1.376 to 1.222 W. It recorded 903 eligible readings against 868, but full strips fell from 30 to 29 of 48 rough routes. Every lost cell in the paired comparisons occurred in rough water. The adaptive losses split seven each across the two wing coefficient assumptions. The extra readings were concentrated at other places or times. All six locations were retained in 135 of 144 ordinary-coefficient runs and 134 of 144 adverse-coefficient runs with the adaptive pilot, against 134 and 136 with the reference.

In the rough group the adaptive pilot increased elapsed time by 58.6 seconds and battery energy from 26.08 to 26.45 Wh. Across all cases it added 60.2 seconds. Within each of the 12 weather draws its state-and-drive mean decreased by 7.3–15.4 mW, while total battery demand increased by 0.012–0.060 Wh. Lower average drive demand alone would have hidden the extra time and service loads. With the lower-loss component assumptions **on the unchanged pilot**, energy per covered finish fell from 0.02811 to 0.01417 Wh for state and drives, yet only from 1.0408 to 1.0314 Wh at the battery. The entire 37D comparison raised battery use to 1.0434 Wh per covered finish.

### Is planning worth suppressing?

| Control and components | CPU busy | Planning calls | Deadline exceedances / grants | Worst modeled completion ms | Planner µW above sleep | Whole MCU mW |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reference | 43.7% | 287005 | 0 / 329600 | 90.25 | 12.19 | 1.183 |
| Damped | 43.7% | 287622 | 0 / 330217 | 90.25 | 12.19 | 1.183 |
| Adaptive | 43.4% | 231143 | 0 / 330202 | 90.25 | 9.80 | 1.181 |
| Adaptive, 75% cycles | 32.6% | 231143 | 0 / 330202 | 67.69 | 7.35 | 1.094 |
| Adaptive, 150% cycles | 65.2% | 231143 | 32953 / 330202 | 135.38 | 14.70 | 1.355 |
| Adaptive, 12 MHz | 14.5% | 231143 | 0 / 330202 | 30.08 | 8.44 | 1.733 |
| Adaptive, adverse | 65.2% | 231143 | 32953 / 330202 | 135.38 | 16.96 | 2.832 |

The reference encountered 658,624 inertial packets and repeated 592,084 propagations because of delayed corrections. The nominal active increments over sleep are about 302 µW for navigation, 16 for feedback, 12 for planning and 19 for other work. Reducing planner calls by 19% saved about **2.4 µW** of that planning estimate. Future measurements might change the absolute cycle or peripheral costs, but little rail energy is available to save here under these assumptions.

At 1.5 times the assumed cycles, every adaptive attempt had estimated deadline overruns even though mean occupancy was only 65%. These runs have zero supported covered finishes. In the high-load sensitivity, increased current draw is compounded by that same timing uncertainty. The separate 12 MHz experiment reduced projected peak work time to 30.08 ms at nominal cycles for 0.55 mW more MCU demand. It is a reason to measure simultaneous delayed updates at multiple operating points, with installed peripherals. It is not evidence that a faster clock is required or ready. The [STM32 check](low_power_control.md) reports linker results and the separate timing-instrumented build.

### Fault and traffic checks

The isolated seizure starts 12 seconds into a reach. In all 12 isolated cases the reference model estimated 3 Nm at the 2 A current cap against the 2.25 Nm shaft rating. Total time above the rating was 454.3 seconds. Seven attempts still finished and only five requested retrieval. Adaptive control requested retrieval in six and accumulated 447.7 seconds above rating. The separate [seed 21897 probe](drive_energy.md#what-does-a-jam-cost-before-detection) spent 39.1 s at stall and still finished. Changing the onset to 0.1 s led to a retrieval request. These results call for independent protection against persistent current and heating.

The 37D fit gives an even larger extrapolated 8.73 Nm at that same current cap during a jam. That is far outside the range established by the catalog point. The fit cannot establish available torque or safe operation there. I would require a load-qualified limit and an independent cutoff. During the isolated jams the nominal reference’s peak state-and-drive load rose to 11.20 W, and the catalog case to 12.01 W.

All 36 other fault attempts per pilot requested retrieval, including loss of satellite position, known scan loss and the combined injection. There is no demonstration of physical retrieval. In the unchanged traffic guard all pilots finished and covered all 20 routes with four near misses each, no collisions and no newly classified hazards. The adaptive pilot recorded one fewer eligible reading and one longer gap. This check cannot establish safety on the river.

### Run identity

On 13 December 2026 the study executed 5,100 voyages. Repeating one instance of every case and control or equipment profile on a different worker count gave 165 exact job, metric and trace matches. Each electrical-only alternative matched its parent motion and eligible readings on all 336 ordinary and fault routes. Raw SHA-256 for the host executable was `df4e1d95fe31979c71fdd34cb5a9415471d29eb2ff2ada68e41b1397ffea63b9`. The input batch hash was `22d4af30f43485cf009fd86c327cd0ee7584039a1f5254061a2cf70b0bbef29b`. The manifest hash was `4c6020d66e808b04d1a8fa79eceeed6008dd041a997e9aaae66048b9af065df5`. It records the active OpenSysML revision `df402e904b2d227aef4718b908adcf3630241706`, toolchain, parameter sets, 389 source fingerprints and five generated artifacts.

## Reproduce this comparison

Start in the existing checkout, use the [sailing prerequisites](../../packages/sailing/README.md), and choose unused output folders. The ordinary pilot and meter remain the defaults. The controls and dynamic meter can be selected independently.

```sh
uv run python -m tools.testing tests/tooling/runtime/test_state_power.py
uv run python -m tools.boat_analysis.cli sail rough --policy economy --drive-rate 1.45 --step-ms 10 --dynamic-power --low-power-control adaptive --browser --output build/analysis/sailing-loop/ship-control-live
uv run python -m reviews.sailing_loop.state_power --workers 6 --output build/analysis/sailing-loop/state-power
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/state-power/batch.json --browser --job-index 12 --output build/analysis/sailing-loop/ship-control-example
```

The output directory contains the full input batch, ordered results, an index of matched cases, a summary, the component chart and a provenance manifest. The raw `metrics.dynamic_power.watts` is instantaneous at the last integration step. Use `summary.json` for elapsed-time means. In that file, `ordinary.arms` holds the overall comparison, `ordinary.weather` keeps mirrored conditions together and `ordinary.coefficients` separates the aerodynamic assumptions. The `fault` and `traffic` blocks keep their distinct denominators. The traffic guard omits energy statistics.

Use the exact zero-based index for any recorded job from `index.json`. In the first paired set, index 12 is the catalog gearmotor on adaptive control. Repeating the saved batch without `--browser` checks complete native metric and trace identity against sibling results. Run the study with `--small` for separate development seeds. The [original estimator comparison](estimator_effects.md) remains a separate record with its own weather, traffic, power meter and source fingerprints.
