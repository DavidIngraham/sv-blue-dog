# S1 • How do the cartridges seat, seal and come out?

**Yes. Print both cartridge lids in PA12 nylon.** The [reference assembly](../../../actuation/servo/cad/README.md) already models both lids in PA12. Its G10 glass-epoxy parts carry concentrated loads, locate bearings or support seals. Keep those functions independent of closing the case. The separate deck pressure covers stay with the hull installation.

![Wing with removable lower cup and helm with removable top](s1-iso-cartridge.svg)

| Dry drive | Reference PA12 bodies | Proposed PA12 prints | What changes |
|---|---:|---:|---|
| Wing | 15 | 3 | Continuous tub with integral slip-ring restraint, thin annular lid and removable board cup |
| Rudder | 16 | 2 | Tapered tub with integral board guides and a lift-off lid |

The [assembly index](../reference/cad/Assembly-index.json) lists two case parts, ten or twelve board support bodies, two rotor sensor seats and one wing-only fork. These are modeled bodies. The number of separate jobs on a printer is unknown. The five-print target excludes the outer deck covers, wet R1 parts, metal components, machined inserts, wiring, seals and fasteners. No reduction in finished mass is claimed.

## Carry the drive loads into the hull

![Saddle, stern bearing socket and flanged insert section](s1-mounts-cartridge.svg)

Replace the four isolated ears with a continuous 8 mm deep perimeter return in each tub. Keep the middle open under the wing cup. Use two splayed webs per corner with a trial 4 mm root radius, deepening into the loaded walls. Solid material under every seat. The fixed mating ledges merge into the wrapped saddle or stern knees. Keep a vertical lift path with no undercut or projecting foot beneath a narrower shoulder.

* **Retention.** Keep four Ø10 driver corridors with Ø4.5 clearance bores. At the wing use local u = −39 and +80, y = ±39. At the helm use −36 and +76, y = ±36. Here u runs from the shaft toward the drive bay, aft on the wing and forward on the helm. Trial a flush Ø8 metal sleeve, captive washer and M4 screw into a blind flanged threaded insert captured from the back of a solid hardpoint. Carry pullout through the flange. Provide access to exchange the insert from the dry side. Recalculate grip from the 8 mm stack, washer and usable thread before selecting screw length. The 6 mm edge offset leaves just 2 mm beyond an Ø8 sleeve. Check breakout, local bending, pull-through and tool reach. Keep fasteners out of the skin and cell walls.
* **Wing.** Upper and lower bridges at z +94 and +8 bear through solid, backed contact faces into two closed bands in the saddle. Fit opposing fore, aft and side stops at both levels, with split contacts where necessary. Gauge the loaded contact on reversal. A single 24 × 10 effective contact under 1,506 N averages 6.28 MPa. At 1,172 N it averages 4.88 MPa. Those are demands from the [960 reference](../reference/cad/README.md#from-shell-to-bearing). Do not halve them for a pair of opposed faces. Continue the glass around the lab to both keel roots and into broad tapered skin tabs. Apply the external rig moment once. Keep drains, pump pickup, battery access and independent flotation closures clear.
* **Helm.** Locate the removable upper carrier in a hard concentric seat tied to the bonded tube. Use a round pilot for lateral registration and a single tangential stop for clocking, with relieved opposite keys for load sharing after fit. Keep stator torque, stop impacts and thrust restraint on rigid supports. Tie the socket to the stern bulkhead and the reinforced pocket roof with two broad glassed knees. Finish the pilot, seat plane and tube in one fixture. Verify that tightening the feet does not bow the upper carrier. The [centered, flush rotor](stern.md) replaces the external fairing.

## Cable entry and service seals

![Section through a recessed potted header, blind insert and three static seal details](s1-seals-cartridge.svg)

**First trial · cast a keyed pin feedthrough in the side of each tub.** Use a removable pin jig, a 10 mm resin path around solid pins, transverse retaining keys, a low fill and a high vent. Separate the four [J1 power contacts and four J2 data contacts](../../../actuation/servo/cad/S1/README.md) and provide an independent rotary group at the wing. Confirm rotary contact count, conductor size, insulation and required spacing before laying out the jig. Terminate both sides separately to interrupt strand wicking. Strain-relieve the loom to the saddle with a service loop. Use a keyed dry plug recessed within the shroud when mated. Release the latch and withdraw the plug laterally before lifting. No cable crosses the lid. A damaged potted block costs a tub.

| Trial keep-out | Wing | Helm |
|---|---:|---:|
| Pocket length × height × depth into wall | 44 × 42 × 16 | 32 × 42 × 16 |
| Local u and z | 22…66, 25…67 | 16…48, 25…67 |
| From centerline on the selected side | 29…45 | 24…40 |
| Plug projection plus withdrawal beyond face | 9 + 10 | 9 + 10 |

The wing needs clear space to y = 64 and the helm to y = 59, before any bend or hand access. The reference side inspection slots only span z 25…63. Extend the open window locally, leave the reaction bands intact and bring the latch to a reachable opening. A reference battery rim starts at y = 62 at deck level. Check three-dimensional reach from the service hatch, not just overlap in plan. The dry plug and its 10 mm stroke are gauge targets. No connector has been selected. Keep the internal tails tangential to the wall, clear of the motor, sliding board and tool. Verify all of this with the hatch still around the wing.

If the lateral release or potting coupon fails, compare a potted flexible tail with a remote disconnect and a compression penetrator for each measured round jacket. For scale, the [Blue Robotics WetLink data sheet](https://bluerobotics.com/wp-content/uploads/2025/03/WLP-DATASHEET-v1.3-MAR2025.pdf) pairs seal options with jacket and conductor dimensions. The drawn Ø8/7/6 and Ø8/7 wire envelopes cannot select a gland. Include nut, wrench, bend and withdrawal space. A rated bulkhead connector needs the actual mated or capped rating, installation torque, panel thickness and depth/time conditions. No proposed case has an IP rating.

**Sealing details for the gauge**

* On both lid perimeters and the cup, try one-piece closed O-rings in continuous axial grooves, hard face stops and radiused corners. Use Ø1.78 section, 2.70 ±0.10 wide by 1.35 ±0.05 deep, nominal 0.3 groove root radius. This follows [Trelleborg table 23](https://www.trelleborg.com/seals/-/media/tss-media-repository/tss_website/pdf-and-other-literature/catalogs/o_ring_gb_en.pdf). With ±0.08 assumed section and no joint opening the compression range is 17.6–30.1%, nominal 24.2%. Check actual compound, stretch, groove fill, pressure reversal, lid flex, swelling and machining tolerances. Size for external pressure against the inner groove wall and test both directions. Finish the conditioned and sealed print. No groove in a thin unsupported skin.
* Use captive M3 fasteners into blind inserts at the repeated service joints. Trial the [5.7 mm insert envelope](https://www.ruthex.de/en/products/ruthex-gewindeeinsatz-m3-100-stuck-rx-m3x5-7-messing-gewindebuchsen) in Ø10 local solid pads with 7 mm bore depth and 2 mm closed floor, using the [insert manufacturer's fit and boss guidance](https://www.spirol.com/resources/white-papers/how-to-design-the-proper-hole-for-heat-ultrasonic-inserts/). Confirm actual knurl, corrosion compatibility, pullout and torque on wet PA12 coupons. Keep screws outside the seal where possible. On the crowded wing lid, trial blind threaded ferrules in the four existing bridge pockets and two nose pads, with independent stops and bonded sealing washers at every inboard penetration. Check bearing displacement under lid preload. Neither fastener pattern is released.
* Seat the wing lid skirt on a static radial O-ring around the fixed Ø64 gland below its two Ø40 lips. Trial a groove centered at z +106.5, width 2.5, base Ø61.6 against a finished Ø64.3 skirt bore. The radial housing depth is 1.35. Add a smooth lead-in and check eccentricity. The helm uses a separate face groove on Ø25 pitch in the underside of SR-01 against the Ø30/20 tube end at −7. The 5 mm annulus leaves just 1.1 mm per edge at maximum groove width. Finish and seal the carrier-to-floor bedding separately. Preserve the rotating seals and the independent deck pressure covers.
* Test the cast joint after flexing the clamped cable, pulling the connector, thermal cycling and wet soak. Inspect adhesion, voids, leakage along pins, insulation and contact resistance. Reopen the lids repeatedly and repeat the isolation and differential pressure checks on each boundary. The [SC-01 inspection pressures](../reference/cad/README.md) are comparison inputs pending a compact configuration check. Do not infer pressure capacity from the geometry.

## Which parts still need G10?

No feature requires G10 by name. The constraint is how far a loaded bearing, gear or seal can move relative to its mate. I would build a comparison fixture with the current bearing supports before eliminating them. The [960 mm structural calculation](../../../actuation/servo/cad/README.md#load-and-loss-screens) estimates upper and lower mast reactions of about 1.51 and 1.17 kN in one survival case. Those figures belong to the reference rig. Recalculate the loads for the compact hull.

| Function | What to try first | Route to eliminating G10 |
|---|---|---|
| Lids, wiring guides, board seats, seal stops | Print within the shell, cup or cover. Finish sealing lands after conditioning. | No G10 in these features. Keep gasket compression independent of encoder position. |
| Two mast journals, pinion nose and gland | Retain independent machined supports beneath the lid. Keep the lower outer bearing free to move axially. | Test short, machined metal bearing carriers located directly against the saddle's reaction faces, with broad filleted webs in the print. Check galvanic isolation, wet creep, bore alignment, gear contact and seal drag. A rigid ring alone cannot stiffen a flexible wall. |
| Motor reaction, rotor encoder | Form two insulated seating lands on the existing fixed stator plate, 2.45 mm nominal rise including insulation. This removes four loose printed sensor saddles across the pair. | Trial integral webs with metal load spreaders in place of bonded stator ribs. Check torque reversal, rotor clearance, isolation, heating and access to the rear fasteners. |
| Rudder stops and thrust keeper | Keep positive mechanical restraint and replaceable contact surfaces. | Try isolated metal stops and a machined keeper. Prove clamp retention and stop impact without loading the board. Keep the wet seal carrier a separate trial. |

### Wing • access from below

![Wing drive section, housing footprint and board cup](s1-wing-cartridge.svg)

* Keep the 52 mm shaft spacing, 80/24 mesh, 86 mm bearing pitch, hollow spindle, both seal lips and cable paths. Clock the drive motor-aft at +165 in the [compact mock-up](compact-fit.md). Keep the 131 × 90 base and four open mounting paths.
* Raise the sealing rim to +111 with a 2.6 lid to +113.6. Keep the gland at +125 and spindle at +130. Install the lid before closing the bonded rig stack. Flare the top land above the saddle to a trial 135 × 94 within the 137 × 96 reference hatch. This leaves only 1 mm per edge when centered. A 4.5 mm sealing land around the 84 mm bridge already needs 93 mm across. Check the bridge corners, driver scallops, Ø82 wheel insertion, sealed washers and upward lift. No inward ledge may trap a bridge.
* Keep the 66 × 46 cup body and 60 × 40 clear pocket. Flare the rim to 76 × 56 around the 66 × 46 groove centerline with local insert ears. Keep the seat at −43, floor inner face at −55.5 and board location fixed. Check access to all ears past the saddle opening. Keep the slip ring floating on its pilot. Verify the 1.85 clearance to Q1 with the real board and wires.
* On the bench, with the rig supported and the drive isolated, release the dry leads and four mounts per the [hull service sequence](../reference/cad/README.md#service-sequence). Lift the rig, hatch and cartridge together. Support the cup while lowering it to expose the internal disconnects. Exchange the board without disturbing the gear mesh. Prove service-loop slack, resealing and shaft angle after refit. A two-print wing with a closed floor would bury the board beneath the rotor stack.

### Rudder • keep the tool lane open

![Helm drive section, screw access and sliding board](s1-helm-cartridge.svg)

* Preserve the 124 × 84 mounting base. Neck the forward tool bay to 50 mm locally. Allow a sealing flare above the stator to 88 across within the 90 opening. Prove installation of the 78 mm stator lugs. Keep the underside of the lid at +117.4 with 1.2 mm above the rotor plugs. Recess head pads locally or provide clearance in the separate deck cover before fixing a +120 roof.
* Build the short guide lips into overhanging side cheeks above the moving clamp, with supports forward of its sweep. Two full-height posts through the board pattern would cross the clamp envelope. Restrict lips to confirmed bare board edge. Use accessible removable end retainers at the forward corners. Check the populated board, particularly J2, J3 and J6, throughout the slide. Do not assume an empty rectangle proves access.
* For stock removal, support the blade and restrain the drive at neutral. Remove the outer cover and PA12 lid. With the board in place, lower a loose 31 mm bit into the forward bay. Slide it aft, engage the compact right-angle tool and release each M4 separately. At y ±9 the Ø8 tool passes the central keeper with 1 mm nominal lateral clearance. Keep the 18 mm turning head in the open bay. Withdraw the protected stock downward using the [R1 sequence](../reference/cad/Rudder/README.md#assembly-and-inspection). Preserve the independent stops, positive retention, nominal 0.21 mm thrust gaps and wet seals.
* For board removal, first free the leads and retainers. With the stock axis at zero, the board extends from −8 to +42. Slide 33 mm forward to +25 through +75. That clears the +21.94 gearbox limit by 3.06 mm and leaves 4 mm to the +79 inner wall. Lift vertically. Test using the actual connectors and a fully populated board. Remove the stock first if the magnet obstructs the leads.

**Sensor discrepancy to resolve.** The [model](../../../../../models/science/budget.sysml) calls for a 1.20 mm output gap. The wing package face at −47.70 and magnet at −46.50 agree. The helm package face at +20.80 and magnet at +19.50 give **1.30 mm**. Confirm the actual magnetic datum, thrust float and tolerance range before cutting seats. A 0.10 mm lower board seat is a candidate correction only. Repeat the keeper and tool checks if it moves.

## First checks before committing the interfaces

1. Make unpowered fit gauges of the wing cup and the helm clamp bay. Use the real board, mating plugs, solder tails, driver and rotor sensor. Measure the smallest gaps during removal and at both travel limits. Keep the stock and spar independently supported.
2. Prove the side release, closed pressure boundaries, deck and driver access, withdrawal of each assembled drive, resealing after service and shaft alignment after tightening. Use the gauge dimensions above.
3. Compare support alternatives under combined journal and gear loading, reversal and wet cycling. Record displacement, backlash, strain, shaft drag and leakage. Reweigh both completed drives and update the compact installation before taking a mass or energy credit.

These are dimensioned sketches and nominal checks only. The earlier core envelope left roughly 3 mm at the bridge ends and 4 mm from the wheel tip to the outside. A 3 mm wall leaves about 1 mm radial clearance at the wheel. The new rims, pockets, corner webs and mating hardware need a fresh fit check. No 3D fit, load, watertightness or powered test has been run on these proposals.

Reference inputs are [S1 Rev D.3](../../../actuation/servo/cad/S1/README.md#internal-board), [the drive construction dimensions](../../analysis/drives.py) and the SC-01-PV2-960 assembly index, SHA-256 `fbb81ec1e72801f04949060f799686e0fb3c37a44c5fc92120d5e199fa5fe313`. The pinned OpenSysML client at `df402e904b2d227aef4718b908adcf3630241706` returned 52 mm centres, 1.2 mm gap and ratios of 182.776 and 99.021. Preserve the reference drives for comparison.
