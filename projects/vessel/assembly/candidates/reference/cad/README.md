# SC-01 · PV2 survey vessel

**Reference only.** The 1.32 m length exceeds SC-038 for a new vessel. Compare the [compact installation](../../compact/README.md) before reusing these loads or drawings.

[Open the editable assembly in SolidCraft](SC01.sc) · [Purchasing list](BOM.csv) · [Weight ledger](Weight.csv) · [Load cases](Checks.json) · [Service and damage checks](Service-checks.json) · [STEP exchange](SC01.step)

**Hold manufacturing release.** This is the 960 mm SC-01 design and a 720 mm exchange kit. All dimensions below are millimetres unless marked. No physical vessel, wet coupon, sealed housing, qualified battery or assembled load test exists.

Keep the whole checkout together and open `projects/vessel/assembly/candidates/reference/cad/SC01.sc` in SolidCraft. The 14 linked components use relative paths. Edit the native part or its maintained generator, then regenerate the assembly. The [component index](Assembly-index.json) records each part, transformation, density, finish and source identity for the viewer. STEP provides exchange solids. The K1 displacement bodies and numerical solver surfaces serve separate calculations and contribute no duplicate material to the assembly.

## Mass and trim

Axes are x forward, y port and z up. Positive roll lifts port and positive pitch lowers the bow. [Installation calculations](../../../analysis/production_evidence.py) charge each solid once, then reserve the positive gap to each [model allowance](../../../../../../models/science/chassis.sysml) at the group centroid. An overweight group gets no offset from another group. The simulation takes the resulting mass, centre of gravity, inertia radii, pitch and waterline together through [production_load](../../../analysis/production_load.py). The load ledger identifies its model and source digests.

| Configuration | Closed solids | Geometry kg | With provisions kg | Centre of gravity x, y, z | Waterline z | Pitch |
|---|---:|---:|---:|---|---:|---:|
| H1 comparison | — | — | 21.043 | −49.83, 0, −121.39 | −23.10 | +0.777° |
| 960 | 1,033 | 23.984 | 25.592 | −80.44, +0.56, −78.37 | −8.26 | −1.397° |
| 720 and shoulders | 1,043 | 24.003 | 25.618 | −82.34, +0.41, −92.91 | −8.31 | −1.502° |

The installed 960 is 4.548 kg above the comparison. Frame and deck hardware alone account for 4.049 kg against 1.750 kg. Mast and helm drives weigh 1.480 and 0.590 kg against 0.460 and 0.320 kg. Solar weighs 0.631 kg against 0.468 kg. The rig and head weigh 1.555 kg before 60 g finishing work. The radio gets 49.25 g of geometry plus 50.75 g of reserve. Other sizeable holds include 645 g instrument, 388 g controller, 292 g battery and 80 g keel fittings. Shims, unproved tapes, extra harness, repairs and build tolerances can still add mass. The [400 g K1 objective](../../../cad/K1/README.md) is local to the split joint. Prove one-adult handling of each wet lift, supporting the 8 kg ballast insert and shoe independently before unlocking.

With the same H1 K1 displacement and reference appendage mesh, the stern freeboard falls from 157.0 to 117.1. Low aft panel clearance changes from 155.0 to 120.8 upright, 122.9 to 87.8 at 15° heel and 92.4 to 55.4 at 30°. These imposed-heel still-water calculations omit breaking waves, shoulder buoyancy and the effects of a newly measured rudder. Principal inertia uses tessellated major groups and bounded smaller components. Read the local shape range in [Checks.json](Checks.json). The provisioned load is an estimate.

Moving the two 16-cell trays 100 forward to x +45 leaves the loaded 960 needing another **521 kg·mm forward** for level trim. The 720 needs 570 kg·mm. Moving a 2.84 kg pack alone another 184 would conflict with the forward web and the 190-long apertures. Weigh the aft lab and frame first. Relocating 0.50 kg of dry lab equipment from x −282 to +300 would recover 291 kg·mm. Check power losses, sky view, magnetic interference, penetrations and maintenance before changing that allocation. Keep optical sampling in the keel.

## From shell to bearing

The [hollow shell](../../../cad/K1/Skin.sc) follows [K1](../../../cad/K1/K1.sc). The [95-body frame](../../../cad/K1/K1-C1.sc) retains the separable ballast shoe and blade, blind sockets, 6 mm sleeved pins, dry lab trunk and aft optical tail. Fitted end partitions separate the afterpeak, steering and bow volumes. The navigation well sits inside the bow. Open rings, drainage paths and local box returns transfer load in the main bay without a full-length rail. Keep the limbers open. The independent seals must continue around all power leads, journal sleeves, deck penetrations and optical interfaces.

Both mast journals push against paired transverse crossheads and longitudinal box cheeks. A collector links the aft mast ring to the forward keel floor tie. The 960 survival case transmits a 95.8 N·m external moment, about 479 N as a pure couple across the 200 keel spacing. The bearing check includes internal pinion force locally. Adding that force to the hull reaction again would double count it. See [wing loads](rig.md), [finite-element results](structural.json) and [support calculations](../../../analysis/service_audit.py).

| Local screen | 960 | 720 |
|---|---:|---:|
| Service upper / lower reaction, N | 532 / 413 | 348 / 256 |
| Survival upper / lower reaction, N | 1,506 / 1,172 | 986 / 726 |
| Peak faced box shear resistance / demand | 3.54 | 5.41 |
| Corner bond resistance / mean demand | 3.43 | 5.24 |
| Maximum predicted service motion with paired shims | 0.146 | 0.119 |
| Available motion per bearing at 17 / 30 GPa spar | none / 0.249 | 0.439 / 1.051 |

The provisional [structural screen](../../../../../../models/science/hull.sysml) calls for 3.0 against hidden brittle failures on unfactored loads. On the 960 upper box, open-section bending is 53.87 MPa, the closed section 23.68 MPa and the faced section 21.56 MPa. The plain box still sees 9.41 MPa shear against the assumed 20 MPa conditioned resistance. Continuous faces reduce that to 5.65 MPa. This simple beam screen assumes full composite action. It cannot resolve shell compliance, corner peel, stress concentration, contact migration, latching shock or fatigue.

1. Fixture both cartridges on the bearing axes before closing the shell. Cut four **unspliced** 183.3 × 140 G10 rings from BD-63. Nest two across and two along with kerf and trim checked on the actual blank. Finish symmetrically to 2.00. Machine a 131.5 × 96.5 central opening, preserving the upper forward lead break. Gauge the 2.30 slots against the measured sheet and bond spacers. Slide each transverse half-web in from its centre split before closing outboard. Protect the thin remaining ligaments during cutting and assembly.
2. Bond the four cap planes at z −11, 21, 74 and 103 with 0.20 ±0.05 controlled film. At the nominal 1.18 g/cm³, net dry sheet and film add 201.45 g, or 187.69 g after web relief. Film thickness alone can vary this by ±3.02 g. Qualify the finished plies, bonding process, edge sealing, wet creep and peel. Use process coupons, measured stops, witness marks and an inspected bond map before closing. No strength credit for unqualified corner tapes.
3. At 45° the two reactions can load a common corner to 1,065 N. Each transfer needs two 21.75 × 42 lands in series with the transverse lands. Mean shear is 0.583 MPa against an assumed wet 2 MPa. The 3.0 screen needs at least 87.4% effective development. Losing 10% gives 3.09, losing 20% gives **2.74 and fails**. The half-face beam transfer estimate is 0.253 MPa. Do not add separate capacity credits for overlapping shear paths. Hold until combined loading, local peel and actual bonded area have been checked.
4. Blue-check opposed seats and verify equal forward contacts centred at y ±27.5 outside the wiring notch. One-sided contact can raise notch bending from 20.76 to 30.92 MPa, exceeding the 30 MPa provisional limit. Gauge the 0.15 nominal clearance hot, wet and under fastener preload. Where measured gaps allow it, trial captured 10 × 24 × 0.10 stationary stainless shims in opposed pairs. Sixteen add at most 3.07 g outside the ledger. Maintain 0.05 nominal running allowance and electrical isolation. Reject binding, a moved centreline or a loose shim.
5. Measure each journal relative to the hull during simultaneous fore/aft, lateral and oblique service loads. The unshimmed upper lateral prediction of 0.237 leaves little of 0.249 before diagonal travel, shell and joint compliance. With fitted shims the 960 has only 0.103 available for unmodelled movement at the stiffer spar limit. A 17 GPa 960 fails the stiffness check even on rigid supports. Instrument both exchange rigs and repeat after heat, immersion, impact and cycling. Recheck drive alignment, backlash, seals, shaft rub, tube straightness and the acoustic head.

## Service sequence

The [PV2 array](../../../cad/PV2/README.md) keeps all twelve sections. Bonding tiles across pressure covers would couple fragile silicon and wiring to every seal repair. Individual tile retainers would require six panel operations per side. Two 780-long, end-braced [lane cassettes](Access.sc) instead lift as rigid subassemblies. The extra hardware increases mass, and service still requires a cradle, shade and a second support fixture. No underway exchange is intended.

The [access check](../../../../../../studies/sailing/access.py) intersects the actual lid outlines with the rails and lift bridges. The counts include all captive deck screws necessary to expose one opening. The two lanes each contain six panels. Individual panels stay attached. Drive internals and electrical isolation are separate work.

| Opening | Clear width × length in deck axes x × y | Lanes lifted | Captive M3 operations |
|---|---:|---:|---:|
| One half pack | 190 × 54 | 1 | 9 + 6 |
| Future pump | 126 × 66 | 1 | 9 + 6 |
| Dry lab | 159 × 68 | 2 | 18 + 6 |
| Power electronics | 138 × 166 | 2 | 18 + 8 |
| Steering | 129.5 × 90 | 2 | 18 + 8 |
| Mast | 137 × 96 | 2 | 18 + 8 |
| Navigation | 106 × 106 | 0 | 6 |
| All eight | — | 2 | 18 + 54 |

1. Ashore, restrain the keel, mast and both actuators. De-energize, shade, isolate, check and protect every branch before opening a dry connector. Plan one disconnect per removed lane. Disconnect **both** before turning the mast. Keep the flexible tails supported. Open motor phases can generate voltage. Prove safe manual indexing, stop clearances and measured breakaway in a fixture first. The static 0.46 N·m estimate excludes gear and seal variation.
2. At neutral release the nine captive NBK M3 × 10 screws on the starboard cassette. Lift by the bridges on a support board. If the port cassette is needed, rotate the restrained wing 180° before releasing its screws. The wrap clears each indexed inside rail by **1.10** horizontally. The 131 wing root clears the 128.35 fixed bridge by 2.65 vertically. Remove each released lane fully before further indexing. Fixture-test lid, screw and cable travel at worst tolerance before relying on either gap.
3. Remove only the needed pressure cover on captive M3 × 8 screws. The battery halves lift independently after isolation of the pack interconnects, release of two textile buckles per half and connection of an insulated lifting support. Nominal 184 × 50 bodies clear 190 × 54 openings. The +90° position about +z gives the dry lab cover 18.07 clearance past the wing. Navigation has 17.58 at neutral. The 155 × 64 lab withdrawal, 120 × 37 expansion shelf and 120 × 60 pump path remain usable in the nominal service model.
4. For the [mast cartridge](../../../../actuation/servo/cad/README.md), support the entire rig and drive, disconnect the dry tails and release the service seam. The shaft is bonded to its socket. Keeping the gland and lid together, remove four M12 service plugs with a 5 mm key. Reach the four M4 mounts through Ø10 driver paths at x 66 and 185, y ±39. Work the starboard side at neutral and the port side at 180°. Use −90° for the aft centre lid screw and +90° for the forward one. The projection leaves at least 6.25 beside plug flanges. Keep the supported cassette under restraint until all fasteners and leads are free, then lift the mast, lid and drive together.
5. For [R1](Rudder/README.md), support the blade. Remove the steering cover and open the dry case. The split clamp has two M4 screws facing forward. Reach them from the forward bay with the 3 mm bit and right-angle tool in the drive procedure. Release the stock without side-loading its lips, then remove the four drive mounts for cartridge exchange. Physically check the bit path and wet breakaway before service.
6. Replace damaged seals and inspect thread capture, blind sockets and individual potted transits. Seat covers against their fixed stops, verify continuous compression and repeat the pressure test before supplying power. Refit supported cassettes in reverse order. Check shaded string isolation and keyed polarity before reconnection.

Native neutral checks found zero intersections among 3,648 candidate pairs on the 960 and 3,672 on the 720, without skipped or unresolved pairs. A separate 415-body tool fit and 228-body withdrawal check cover vertical access with interfering removable parts taken off. These are nominal solids and upper projections. Unrouted plugs, bend radii, clamp access, fixture loads, tolerances, wet strings and human handling remain unverified.

## Water boundaries and failure cases

The [pressure calculations](Service-checks.json) start at 20 °C and one atmosphere, then bound blocked equalization at 0 and 55 °C. Water alone contributes 2.45 kPa at 0.25 m service depth or 6.47 kPa at 0.66 m inverted. Combining cold and inversion gives 13.39 kPa inward. Hot dry expansion gives 12.10 kPa outward. The provisional 1.25 inspection factor gives **16.73 kPa inward and 15.12 kPa outward**. Apply loads independently across each end partition, deck joint, wet shaft gland, blind cup and optical feed with adjacent bays dry. Test the navigation well separately. Check for ingress, wet connector faults, transfer to a neighbour and permanent set during and after pressure, cycling and re-opening. Battery venting, cell failure, wave impact and thermal runaway require separate engineering.

Eight lids use a 1.00 nominal silicone gasket at 25% compression against fixed stops. The largest power lid sees about 375 N outward proof force plus up to 178 N estimated gasket force. Mean demand is 69 N per fastener. The 0.11 N·m supplier ceiling is **not an installation torque**. Establish torque, thread pull-out, retention, seal compression and reseal life on conditioned assemblies. Unfactored one-way bending of this lid reaches 30.6 MPa, a 2.94 ratio even if the 90 MPa wet laminate assumption applies. The [four-edge sensitivity](../../../../../../studies/sailing/access.py) instead gives 15.4 MPa central stress and 1.48 central flex for a simply supported isotropic 13 GPa plate. The 119- and 399-term cutoffs agree to 0.001 MPa. Demonstrate the actual edge support, laminate properties, deflection, cutouts and leak tightness.

For damage stability, the [native flooded-volume study](../../../analysis/service_audit.py) clips the real outer loft at pressure boundaries. Nominal isolated reserves are 1.224 L afterpeak, 7.902 L steering after the shaft cut, 7.953 L bow after removing the navigation well, 6.962 L blade and 2.179 L shoe. It deducts another 0.257 L for socket and sleeve envelopes. The dry lab, hardware, active pumping and trapped air receive no buoyancy credit. In the flooded main compartment only, separate port and starboard closed-cell inserts recover 3.247 L. Cast off-vessel at the trial 35 kg/m³ allowance. Bed each tower to the steering partition and bridge its toe to the main insert beneath the service path. Check wet adhesion, abrasion, positive retention, debris drainage and 5% uptake by volume.

| Static 960 case | Full-immersion surplus | Stern freeboard |
|---|---:|---:|
| Intact outer K1 without appendage credit | 42.80 L | 107.5 |
| Main lost, no insert credit | 0.35 L | stern submerged |
| Main lost, inserts retained | 3.60 L | 27.7 |
| Also 5% uptake | 3.43 L | 26.3 |
| Also 1 kg retained wing water | 2.43 L | 23.9 |
| Only starboard bank available, both uptake charges | 1.81 L | 6.5 |
| Main and steering lost with uptake | −4.46 L | no equilibrium |
| Main and bow lost with uptake | −4.51 L | no equilibrium |
| Main and blade lost with uptake | −3.27 L | no equilibrium |

The H1 intact table includes a reference appendage surface. This independent damage check uses the K1 displacement alone and solves trim and list freely. The single-cell cases find upright equilibria, but one remaining starboard insert bank produces 11.5° list and puts the low aft panel 16.3 below water. Port only gives 9.4° and 10.1 below. No stable inverted solution appeared in the sampled starts, including fully sealed wing bounds. That leaves dynamic self-recovery, breaking waves, retained water, progressive flooding and pickup after failure open.

At near-complete submersion the [mass and mesh sensitivity](../../../../../../studies/sailing/flood_boundary.py) predicts stern depths of 146, 137 and 124 below water for 0.37, 0.27 and 0.11 chord tolerances. The waterplane area at 0.27 shrinks from 0.0455 to 0.0275 m² as the continuous faces and their moments enter the load. Another 100 g at the same centre puts the stern 252 below. The pressure barriers, lid seams, steering seals and transits must remain watertight throughout. Treat these numbers as **loss of useful freeboard**. Exact equilibrium depth is poorly conditioned. The mesh on the smallest aft cell at 0.70 exceeded the volume tolerance and was excluded.

## Purchasing and integration work

Read [BOM.csv](BOM.csv) together with the [rig](RigBOM.csv), [R1](Rudder/BOM.csv), [direct drives](../../../../actuation/servo/cad/BOM.csv) and [wind head](../../../../sensors/wind/cad/up/DFM/README.md). Make and machine rows require fabrication. Candidate rows identify a source for evaluation. Unresolved rows require selection or interface definition. Order only one span, count populated board parts through their linked bills and share consumables where specified. Obtain quotes and material certificates. Nest the four faces on one sheet and verify tolerances before estimating final stock yield. Installed mass excludes cutting waste. Machined envelopes, nominal threads, adhesive lands and unrouted PCB packages still require shop drawings and inspection.

| Subassembly | Decisions and qualification still needed |
|---|---|
| [Pack](Pack.sc), [support](Service.sc), [power](Power.sc) | Two removable 16-cell Molicel P45B trays for 4S8P. Validate the 501.12 Wh model independently. Resolve BQ76922 control, secondary overcurrent protection, pack disconnects, collector heating, sensors, insulation, vent routing, wet retrieval and buckle pull strength. |
| [PV2](../../../cad/PV2/README.md) and PD1 | Keep twelve independently protected cut-cell strings and 36 bypass groups. Existing PD1 has eight input ways and includes one PS1 population. Qualify a protected combiner, guarded potted deck exits, keyed disconnects, fusing, thermal response, shaded reverse current and wet cable restraint. |
| [Wing](../../../../actuation/servo/cad/S1-Wing.sc), [helm](../../../../actuation/servo/cad/S1-Rudder.sc), [steering](Rudder/README.md) | Both axes use DFRobot FIT1034 2804 with AS5600 and different direct geared load paths. Qualify teeth, shafts, upper and lower sleeves, bearings, seals, release, torque, temperature and fouling. The Ø10 steering stock ends at z 17. Preserve stall protection. No passive restraint credit from dynamic braking or intermittent hold. |
| [Rotating radio](Radio.sc), [AIS](../../../../sensors/ais/cad/n1/README.md), [W1G](../../../../sensors/wind/cad/up/DFM/Stock.sc) | The 37 radio solids include N1, the SARA-R510S-01B and proposed RAK3172-T US915 carriers. Validate connector fit, ground planes, SIM, power pulses, heat, dipole continuity, antenna isolation, tuning through wet laminate and the two-wire allocation through the 12-circuit rotary feed. No extra hull mast. |
| [Station](Station.sc) and [shore](../../../../../shore/README.md) | Confirm VC1 STM32U575 pinout, power-loss-safe BD02 and journal media, chart rollback, MAX-M10S antenna sky view, IMU alignment and magnetic interference. The LoRa gateway needs its own power, antenna and local server. Keep routine telemetry and small signed updates on LoRa, full packages on Cat-M or dock. Optional ExpressLRS stop is separate and uninstalled. No RF approval from browser operation. |
| Local warning and water | WP7113ID and CMI-1295-85T need drivers, visibility, audibility and waterproof windows. Resolve navigation lights and required sound signals separately. Validate electrode corrosion, supervision and an independent leak alarm. The pump space is empty. No powered recovery credit. |
| [Laboratory](../../../cad/K1/README.md) | The aft optical tail carries the TriLux trial. The [F1 alternative](../../../cad/F1/README.md) is uninstalled. Confirm the optical window, ordered channels, downward view, sealing, weed transitions and calibration against reference samples. |

The navigation and steering lid decals use the [wide mark](../../../../../../brand/blue-dog-wide.svg) and [compact mark](../../../../../../brand/blue-dog.svg). The source part carries the appearance. Paint, seal, surface finish and UV resistance require physical coupons.

## Interchangeable Gorge trial

Use [Rig960.sc](Rig960.sc) for the normal comparison. Exchange the complete supported rig and pre-fitted socket for [Rig720.sc](Rig720.sc), lower the W1G head by 240, move the common rotating electronics from z 608 to 488 and install the [removable shoulders](Shoulders.sc). The last 65.75 of tube is charged in W1G only. The earlier [storm study](../../../../../../studies/sailing/storm.md) retains its own loading. At the current 720 loading the main loss leaves 3.57 L and 26.5 stern clearance without external float credit. With both shoulders effective this rises to 7.25 L and 48.8. Validate saddle loads, pickup, passive righting, drainage, fouling and impact before giving the exchange operational credit.

## Reproduce the checks

Prepare with `uv run python -m tools.boat_analysis.cli prepare` and the pinned OpenSysML runtime. Install the SolidCraft CLI version recorded in [Checks.json](Checks.json). Regenerate changed component inputs first. For a regenerated W1G source, run `uv run python -m projects.vessel.assembly.analysis.production --reconcile-drivers` to refresh its material fit. Run `uv run python -m projects.vessel.assembly.analysis.production` for both neutral fits, staged native and exchange checks, installed ledger and service checks. It updates the single current assembly. Keep the [generator](../../../analysis/production.py), [service design](../../../analysis/service_hull.py) and [regression tests](../../../tests/test_production.py) together. Then use `uv run python -m studies.sailing.access` and `uv run python -m studies.sailing.flood_boundary` for local diagnostics under `build/analysis/pv2-production`. The checks remain virtual evidence.
