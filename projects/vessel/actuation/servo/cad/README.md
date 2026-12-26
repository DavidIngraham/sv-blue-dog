# S1 replaceable drive cartridges

The [wing](S1-Wing.sc) and [helm](S1-Rudder.sc) native assemblies use the same [electronics](S1/README.md) and motor interface. They have different outputs, mounting patterns, ratios and calibration. Exchange solids are [wing STEP](S1-Wing.step) and [helm STEP](S1-Rudder.step). Dimensions are millimetres in the hull frame, x forward and z up. Use the [purchasing list](BOM.csv) per boat with the [R1 list](../../../assembly/candidates/reference/cad/Rudder/BOM.csv) for the lower journal and shaft. These are instrumented fit articles. Keep torque inhibited.

## Why two different final drives?

| Arrangement | What it solves | Cost and disposition |
|---|---|---|
| Coaxial planetary and split clamp at the helm | Direct flange connection around a fixed, independent shaft sensor. Removes two pulleys, belt and tension adjustment. | Retain for a guarded trial. It needs a shorter bearing span and loses the control worm's assumed passive holding. |
| Same coaxial gearbox on the mast | No external gear mesh. | The unused 5 mm female hex and internal gears cannot pass a 22.2 mm spar and service loom. A solid shaft blocks rotation of the electrical interface. |
| Coaxial annular reducer | Potential continuous path through the drive. | The [CSD series](https://legacy.harmonicdrive.net/products/gearheads/csd-gearheads/) illustrates the size penalty. Even a 90 mm, 0.94 kg CSD20-160-2UF leaves no housing width. Its 20 mm register is already smaller than the spar. A 170 mm, 5.7 kg CSD40-160-2UF cannot fit. A pilot diameter alone gives no guaranteed cable clearance. |
| Offset flange, direct spur mesh and hollow mast | One pair supplies the last reduction with no free belt span. Both shafts have independent support. | Retain the enclosed 80/24 pair. The nose bearing, corrosion isolation, controlled center distance, grease and mesh inspection replace belt alignment, preload and periodic tension checks. This choice preserves the two cable passages. |

The [three catalog stages](https://docs.revrobotics.com/rev-crossover-products/ultraplanetary/cartridge-details) give 68/13 × 76/21 × 84/29 at the wing before the spur pair, and (68/13)² × 76/21 at the helm. The ratios are 182.776 and 99.021 from motor to shaft. See the [system parameters](../../../../../models/science/budget.sysml). The external mesh reverses wing direction. Direct flange drive preserves helm rotation when both angles use the same viewing direction. The motors face opposite ways. A signed map from motor angle to encoder and from vessel command to output must be measured on each assembled axis.

## Assembly datums and process

1. Machine the sealed PA12 tub bearing lands, external feet and cover after conditioning. Check powder removal and porosity. Leave the corner tool wells open. The four Ø4.5 wing holes are at x 66 and 185, y ±39, through z −48 to −43. Helm holes are at x −556 and −444, y ±36 through z −7 to −2. Set the bearing blocks against the full thickness reaction zones before bedding to the walls. The unloaded pockets have 1.8 mm wall. Verify the 3 mm rim, local wall buckling, sealing and bond creep before use. Keep installed loads out of the PCB and removable lid.
2. Compare [FIT1034](https://wiki.dfrobot.com/fit1034) against the [motor drawing](https://dfimg.dfrobot.com/wiki/24280/FIT1034_2804-three-phase-brushless-motor_dimension_V1.0.png). Check the 34.5 mm rotor, lead opening, magnet boss, actual tap depths, axial and radial runout. Use the Ø19 rotating and Ø16 stationary bolt circles, each at 45° increments from the principal axes and 90° spacing. Face and deburr the rear screws to 7 mm. The fixed plate and two bonded ribs react the stator. Turn the separate steel arbor in one setup, finish the 3.175 mm land to the measured 13T hub, press without loading a motor bearing and verify pinion mesh and runout before tightening the front screws. Press force, arbor fit and bearing life need proof.
3. Check the Ø13 plate pilot, [flange pattern](https://www.revrobotics.com/content/docs/REV-41-1615-DR.pdf), measured input stick-out, stage indexing and assembly bolt grip. Stack 1601, 1602, 1603 from wing output to motor, or 1602, 1603, 1603 for the helm. Fit the six M3 stack screws at radius 18.5. Leave the unused hex set screw out. Use all five M3 flange holes on the 16 mm pitch circle, omitting the 180° station. Check bottoming, tightening torque, retention and output runout on actual hardware. Drawings show the purchased envelopes with nominal holes, pilots and mounting faces. The internal transmission is supplier hardware.
4. Locate the 50 × 30 × 1.6 mm [S1 board](S1/Placement.csv) in the two edge guides. Populate, inspect and solder before fitting keepers. Trim the harness, prove J3 bend, leave slack for disconnection, check the three board holes and avoid loading pads. The CAD contains U1, U2, U8, Q1, U9 and selected resistor keep-outs. Check every remaining package, solder tail and hot part with a populated gauge. Face U8 toward the independent Ø6 diametric output target. Nominal gap is 1.2 mm with the board at z −51.05 on wing and 22.55 on helm. Verify field, wrap, polarity, axial play and runout through full travel with logic isolated from motor power. Repeat the field check under current only on a protected rig. The rotor AS5600 has its own board and rear seats.
5. Feed the wing power, data and rotary circuits separately at x 191, y −15, 0, +15, z 82. Helm exits at x −438, y ±10, z 65. Mask bearings and all rotating parts. Pot the gland tails and add external strain relief outside the shell. Confirm pinout, conductor size, bend radius and keyed dry disconnect with the as-built harness. The feedthroughs show reserved installed sections. Cable ends, bend and disconnect bodies need dry fitting. Apply the 0.4 mm perimeter seam after continuity and insulation tests. Keep leads clear of the seam and corner wells. Cut and replace the seam on opening. Pressure test the empty enclosure, after installation and after every service. No water or thermal rating follows from the fit.

### Wing shaft and service

The 40 mm spindle at x 105 uses two opposed bearing shoulders. Seat the 40 × 52 × 7 lower ring at z 8 and the 40 × 62 × 12 upper at z 94. Machine aligned H7 pockets, retain the loaded rotating races and allow the lower outer race to accommodate axial growth. Verify inner fits, contact with the correct races, axial load reversal, bearing clearance and bonding. Fit the Ø10 nose to the pinion support at x 157. Cut module 1, 20° pressure angle, 8 mm face at 52 mm centers with the 0.05 mm per-gear drawing allowance. Finish and gauge the mesh after coating. Check backlash, contact width, grease compatibility and pointing error after full load reversals. Nominal backlash is a machining input, not a measured motion tolerance.

The spar bonds through 130 mm in the 22.6 mm socket. The wheel bonds to the spindle in a 40.2 mm bore. Qualify both interfaces by torque and pull-off after thermal and water cycling. The Ø64 gland projects through the Ø64.6 deck opening. Two 40 × 55 × 7 lips at z 110 and 118 run on the finished shaft, with a 1 mm spacer. Inspect nonhelical finish, hardness, runout, pressure direction and lubricated interspace on the actual parts. The 6.4 mm cable bore at y +15.8 leaves only 1 mm radial metal to the outside. Inspect this ligament, the five blind lightening holes, bearing seats and stress concentration before proof. Isolate aluminum from steel and wet carbon-containing hardware.

Route W1G down the tube center to the hollow extension. The separate Ø5 radio loom enters at z 130. Bring individual insulated conductors, with abrasion protection, to the rotor wires below the spindle before the extension cutback. Do not force a jacket around a bend tighter than its permitted radius. Support the stationary slip-ring side against rotation without applying mast reactions. The [ATO candidate](https://www.ato.com/small-through-hole-slip-ring) has a 20 mm bore, 42 mm body and 12 circuits. Verify actual terminations, torque, leakage, voltage loss, contact noise and repeated rotation before allocating circuits. This arrangement gives no RF coax transfer credit.

Support the entire rig before isolating the drive. Restrain wind and disconnect all dry tails. Clear deck service parts, open the four mounting access paths and release the retained fasteners. Lift the mast, drive and hatch together with the bonded socket intact. There is no through-pin in the glass. If panel clearance requires manual indexing, first demonstrate low-speed safe backdriving with phase outputs inhibited, no trapped voltage and a restraining fixture. Estimated static resistance is 0.46 N·m before cogging or seal variation. An open motor can still generate voltage. A bare replacement spar requires a matching pre-fitted socket or a shop-level rebuild, fixture alignment and requalification.

### Helm shaft and service

Use the [R1 procedure](../../../assembly/candidates/reference/cad/Rudder/README.md) for the wet bearing at z −82 and seal pair. Finish the Ø12 H7 upper seat in the dry stack at z 0, press the H370 sleeve with a supported tool and gauge the installed wet bore. The 10 mm shaft ends at z 17 under the independent magnet. Assemble the two halves with a 0.4 mm split at the shaft center. The aft half carries the yoke. Verify both 0.21 mm nominal thrust gaps with the PTFE shims installed. Do not load the sensor, lips or gearbox bearings with stock thrust. At ±0.52 radians, the clamp corner reaches 20.84 mm laterally against a 21.5 mm stop plane. The moving yoke spine remains at least 1.81 mm aft of the board edge. Prove contact with the stops before damage to the encoder, wiring or board under deflection.

Support the blade, open the dry lid and prevent yoke motion. The M4 heads face forward at x −503, y ±9, z 11. The central corridor is open below the PCB. Use an independent 3 mm hex bit through the forward bay, then engage the opposite end with a compact right-angle tool. A 31 mm bit fits lengthwise between the board end and the inner wall before sliding aft. Limit the horizontal drive diameter below the board to 8 mm and the turning head to 18 mm across. Verify insertion, turn clearance and tightening torque with a physical tool. Loosen both retained screws before withdrawing the protected stock down through the wet bearings. Do not back a loaded clamp through the sensor or pry the blade against the seals.

At a 1.634 N·m jam moment and assumed wet friction of 0.10, roughly 3.27 kN total clamp normal force is needed before safety factors. Bolt preload cannot be equated directly with clamp normal force. Test grip, shaft retention, thread stripping, stop impact and repeated release, then repeat the dry-side leak and angle checks. The 205 N lower reaction and 6.16 MPa conditioned bearing requirement include the shorter span. A seizure, worn stock, trapped line or deformed thrust pad can defeat steering despite intact electronics.

## Load and loss screens

The [mechanical record](Mechanical-Checks.json) reports 85 wing and 78 helm bodies, no internally interfering or unchecked candidates and reimported STEP volumes within 0.01% or 0.01 mm³. Native construction and visualization meshes are separate. The OBJ tessellator can omit the stationary helm tub at some resolutions. Use the native solids for weight and fit. The [output inertia](Inertia.json) is a mesh integral of the moving subset with actual geometry and assigned material mass. It includes the wing pinion reflected through the square of the final gear ratio. Bearing internals, slip-ring rotor, excess adhesive and connectors are unresolved. The motor kit uses a [59 g listing](https://www.robotics.org.za/FIT1034) as an approximate basis.

| Modeled mass in g | Wing | Helm |
|---|---:|---:|
| Supplier stages, plate, output and rolling bearings | 363.5 | 206.0 |
| Fabricated case, spindle, supports, gears and bedding | 912.9 | 286.1 |
| Motor and rotor electronics proxy | 58.7 | 58.7 |
| Slip ring envelope proxy | 80.8 | — |
| Control electronics, tails and seal estimates | 35.8 | 5.9 |
| Screws, pinions and small parts | 28.1 | 33.4 |
| **Total** | **1479.8** | **590.1** |

The [analytical screen](Drive-Checks.json) adds full gear normal load to each mast support in its worst direction. In the 960 mm lower stiffness survival case the unfactored reactions rise to about 1.51 kN upper and 1.17 kN lower. Static catalog ratings divided by those reactions are 6.17 and 3.11. A pair of lighter lower bearings would leave only 2.42 at the upper station, below the project's factor of three screen. The proof still needs impact, thrust, preload, alignment, housing creep and fatigue.

At 10.56 N·m shaft torque the pinion sees about 3.17 N·m before loss. REV's [40 N·m failure test](https://docs.revrobotics.com/rev-crossover-products/ultraplanetary/load-ratings) supplies no working torque rating. Nominal contact ratio is 1.71. A constant-section cantilever and line-contact estimate gives about 144 MPa pinion root stress, 89 MPa wheel stress and 458 MPa ideal contact pressure. The factored uniform wheel joint shear is 1.58 MPa. These calculations omit surface finish, local root concentration, unequal load sharing and shock. Proof the assembled mesh, bond, nose bearing and housing on both sides before assigning any allowable. The 3.79 and 10.56 N·m moments are structural exposures, not normal trim requests.

### Electrical limits and choice

The [loaded comparison](../analysis/drive_margin.py) solves the voltage ellipse with hot bridge and shunt, rotor back EMF, inductance and rising copper resistance. It limits current at the 0.45 A command, 0.46 A sampled trip, 0.55 A absolute peak, 0.40 A phase RMS, 2600 rpm and temperature roll-off. Worst ripple allowance is 81.4 mA. After capping gross torque, subtract shaft loss, a 0.05 N·m seal trial and reflected dry and viscous drag. Dry drag, inertia and thermal capacity still use the [LargerMotor surrogate](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/verification-system/worm-assembly.sysml) from a different motor. Measure those and delta terminal conventions on FIT1034. Do not infer continuous duty from the native averaged-current replay.

| 25 °C net N·m | Static worst phase | Half rate | Requested rate | At requested rate and minimum bus |
|---|---:|---:|---:|---:|
| Wing 182.776 at 1.45 rad/s | 1.728 | 1.744 | 1.541 | 0 |
| Wing 228.367 at 1.45 rad/s | 1.906 | 1.572 | 0 | 0 |
| Rudder 99.021 at 2 rad/s | 0.556 | 0.463 | 0.377 | 0.201 |
| Rudder 68.51 at 2 rad/s | 0.594 | 0.548 | 0.507 | 0.507 |

The full bus allows 15.96 V line peak and the minimum bus 9.5 V. At 1.45 rad/s the 182.776 wing would need 0.540 A and 14.19 V for the full 2.25 N·m external load. At 2 rad/s the 99.021 helm would need 0.363 A and 10.38 V for 0.75 N·m but gross output is already capped at 0.75 N·m. Neither axis can meet its full challenge. With zero to double the proxy rotor losses, net full-speed wing torque spans 2.18 to 0.90 and helm torque 0.68 to 0.075 N·m. This uncertainty dominates small ratio differences.

Retain 182.776 for the wing fixture. The 228 alternative needs 3162 rpm and would require an explicit lower speed limit. At 25 °C and 1 N·m, schedule no more than the screened 1.015 rad/s on the low bus. At 55 °C this move cannot start. Retain 99.021 for steering because 0.4 N·m remains available at 1.09 rad/s at 55 °C in this model. At 25 °C a 68.51 reduction is quicker under that load but loses hot breakaway, falling to 0.297 N·m. Use only demonstrated duty with margin below these calculated boundaries. No controller gate was raised.

Light helm hold at 0.1875 N·m costs 0.153 W, versus 0.004 W on the reference self-locking worm. The direct drive trips and slips at 0.75 N·m. Its low average power after shutdown cannot count as savings. Wing hold at 0.75 N·m uses 0.151 W versus 0.163 W in the control. There is no mechanical brake. Both outputs move to fixture stops when unpowered in the 10 s test. The simulated ±1.57 rad fixture is not the ±0.52 rad physical helm travel. Resolve coast velocity, stop impact, bus rise and recovery before unsupervised use. Fit a guard and restraint for every bench release.

## What would the installed drive change at sea?

[Drive-Checks.json](Drive-Checks.json) holds the vehicle loading, weather and survey constant at the 21.043 kg reference. The 180∶1 wing and 60∶1 helm control returned 8/8, with 108 valid outward readings on completed passages for 3.009 net Wh. Adding 0.05 N·m of assumed shaft seal drag to both drives gave 7/8, 77 and 2.741 Wh. Changing to the two drawing ratios with this same seal load gave 8/8, 107 and 3.000 Wh. Gross drive energy on the single upwind legs increased from 0.0259 to 0.0296 Wh per attempt compared with the original control. Agreement on returns in eight trials cannot establish equivalent reliability.

[Installed-Checks.json](Installed-Checks.json) uses **the same 182.776∶1 wing and 99.021∶1 direct helm** with 0.05 N·m added to each output in both conditions. The loading changes from a reference balance and shaft inertia assumption to SC-01-PV2-960 with provisions. Its [checked hull ledger](../../../assembly/candidates/reference/cad/Checks.json) sets mass, CG, probe arm, trim and vessel inertia. [Inertia.json](Inertia.json) gives output inertia of 0.010500 and 0.0003743 kg·m² against reference values of 0.011574 and 0.0001513 respectively. It integrates the X frame, radio and W1G solids, the shaft assemblies including the reflected pinion and the moving R1 blade. Case, sleeve and guard are stationary. Unassigned finishing mass and slip-ring rotor inertia are outside that calculation.

| Aggregate of eight weather seeds, 4201–4208 | Reference | Provisioned |
|---|---:|---:|
| Load, kg | 21.043 | 25.592 |
| Safe returns | 8 | 8 |
| Outward seconds / tacks | 1,999 / 34 | 2,373 / 40 |
| Outward sample attempts / tilt vetoes | 1,004 / 758 | 1,190 / 1,014 |
| Eligible / valid | 213 / 107 | 138 / 72 |
| Sections with a valid record in 48 possible section-passes | 31 | 34 |
| Outward lab / drives, gross Wh | 5.553 / 0.237 | 6.591 / 0.272 |
| Outward solar input, Wh | 3.877 | 4.339 |
| Net battery withdrawal for outward and return legs, Wh | 3.000 | 3.729 |
| Valid readings per net mission Wh | 35.7 | 19.3 |

The boat reached a few more distinct areas while collecting fewer repeated readings. The resulting 84.7% increase in net Wh per valid reading is specific to these eight closed-loop paths. The lab dominates gross demand on the longer outward legs. Return reserve remains ample in this short scenario. Neither an energy pass nor a local sample flag establishes scientific acceptance.

[Steering-Checks.json](Steering-Checks.json) compares native steering on the same 55 m line, 5.5 m/s wind, 0.12 m swell, crossing traffic, 8 s in a 16 s survey cycle and the same leg and sample guards. The pilot selectors were verified in each input and each returned job. The two-part outward command hashes match on all eight seeds across economy, damped and adaptive. The [controller](../../../../../libraries/autonomy/src/lib.rs) requires an empty scan for optional damping or reuse of the planned course. Adaptive seed 4201 saw contacts on 562 of 563 valid scans. None of its 2,815 frames showed damping. Regularity, motion and tack conditions restrict the opportunities further. Results in empty water can differ. Lowering gust onset and trim from 9 m/s and 0.10 rad to 7.2 m/s and 0.05 rad gave 7/8 returns with 38 readings for 3.172 Wh. Seed 4202 requested recovery for a failed turn at 159.6 s.

The 25.618 kg SC-01-PV2-720 **with both shoulders** is a diagnostic only. The [storm guard](../../../../simulation/src/river/storm.rs) prohibits a routed leg with that installation. The one-way replay produced 524 valid readings on seven finishes at 2.525 net Wh for all attempts, versus 72 on eight finishes at 3.373 Wh for the installed 960. The tilt screen vetoed 242 of 1,125 attempts, with peak tilt 16.25°. Seed 4204 failed a turn at 26.1 s before completing a tack. The wing stayed healthy and the vessel drifted 72.575 m in the remaining 333.9 s while awaiting recovery. Exclude its four records. The kit includes different foil area, mass distribution and buoyancy. Do not compare one-way results to round trips or infer performance for an unevaluated 720 mm wing alone.

The 25 s Hatchery exposure illustrates the separate mechanical hazard. Every installed 960 crossed the knockdown threshold. Seed 4205 tripped on 500 ms of no progress at 2.6 s under 2.188 N·m. Its angle moved from −1.2842 rad to −1.5460 at 3.3 s and the first observation at the −1.57 stop occurred at 3.4 s. Contact therefore occurred within 0.7–0.8 s of the trip at 100 ms sampling. All 224 following frames had the drive disabled. Post-trip load still reached 1.93 N·m. Switching to a pre-feathered initial condition increased stall trips from one to five without preventing any knockdown. These post-limit histories diagnose loss of restraint. They do not qualify stop impact, recovery or safe launch.

## Reproduction

Run at repository root after model preparation. Promotion replaces both checked CAD assemblies. The first command without `--promote` is a dry build. Rerun the parent assembly checks after promotion. The scripts reject stale profiles or substituted geometry where noted.

```sh
uv run python -m projects.vessel.assembly.analysis.drives --promote
uv run python -m projects.vessel.assembly.analysis.rudder_trade
uv run python -m projects.vessel.actuation.servo.analysis.rotating
uv run python -m projects.vessel.actuation.servo.analysis.cartridges
uv run python -m projects.vessel.actuation.servo.analysis.drive_margin
uv run python -m projects.vessel.actuation.servo.analysis.installed
uv run python -m projects.vessel.actuation.servo.analysis.steering
```

Run the installed comparison after the hull and both rig ledgers are current. Repeat both analyses after a change to the loading or its source assets. The per-job reports are working files under `build/analysis/servo-gear`.
