# A centered rudder that exits directly from the hull

**Try a 120 mm rotating disk in a 122 mm pocket.** Keep the stock at x −460 on the 1,200 × 530 trial hull. Move the entire swept blade forward 26 mm relative to the stock. At the root, 55 mm of chord now lies on each side of the axis. The disk, stock and blade are one rigid removable assembly. The hull forms the entire fixed surface around it. Delete the external guide, fixed shield and exposed neck.

![Underside, full-lock plan, aft hull run and recessed seal stack](stern.svg)

## Why move the blade?

The stock, disk and hull recess must share one axis for the clearance to stay constant. If I merely centered the disk on the old root, its center would sit 26 mm aft of the stock. At 0.52 rad helm it would move 13.37 mm from its neutral position, far beyond a 1 mm running gap.

| Geometry at the root | Ahead / astern of stock | Trial disk | Consequence |
|---|---:|---:|---|
| Existing R1 chord position, full coverage | 29 / 81 mm | Ø172 | Requires a much deeper and wider stern than the current loft |
| **Centered, same 110 mm chord and sweep** | **55 / 55 mm** | **Ø120** | Keeps the 0.022 m² area. Requires a new foil section around the stock |
| Center by trimming the trailing edge to the original leading radius | 29 / 29 mm | Ø70 | Restoring full chord linearly by the 110 mm knee loses 2,860 mm², or 13% of blade area |

The original Ø64 shield protected only the forward corner. With the centered chord, the conservative 110 × 12 root box reaches √(55² + 6²) = 55.33 mm at every steering angle. This leaves 4.67 mm to the disk rim before adding the fillet, finish and tolerances. Trial a 2 mm root fillet wholly inside the rotating face. The retained 19.8 and 54 mm setbacks at 110 and 200 mm depth put the aft tip 109 mm behind the stock. The blade box alone stays within radius 109.17, leaving 30.83 mm to the stern plane. Keep the existing 138.741 mm system allowance until the fitted sweep and hull have been checked together.

**Change the foil section before boring it.** Interpolating the [original thickness profile](../../analysis/rudder.py) at 55 mm gives only 10.16 mm total thickness. The existing Ø10.4 bonded socket would break through the sides. Extend the 12 mm thick region to at least 63 mm aft of the leading edge through the embedded length, then fair back to the trailing edge. This restores just 0.8 mm of material per side on center. Trial a reinforced continuous wrap across the disk and blade root, a locally thicker socket if needed, and a positive internal bond key. Prove the stock socket in bending and torsion. Keep the thin disk out of the main bending path.

## Horizontal disk comparison

The sketch shows a vertical stock and a horizontal disk. Retain the flush, centered exit as the design intent. The height, stock angle and aft hull lines are [open for comparison](#stern-performance-and-stock-angle).

* Carry a smooth, locally planar bottom across the whole Ø122 opening. Fair the bottom forward into the hull and sideways into both quarters. Run it out to the transom over the remaining 79 mm. Keep the entire circumference tangent and free of external screws, upstream steps and shelves. A flat circular patch stays flush as it turns.
* Use a 4 mm trial disk, with the face at z −105 and the back at −101. Recess the hull roof to −99.5. Relieve the center of the disk to Ø34 with a 1.5 mm floor. The Ø30 gland ends at −102, leaving 2 mm radial and 1.5 mm axial clearance there. Trial 1 mm radial clearance at the outer rim. These are separate gaps. The disk provides no water seal.
* Keep the Ø10 stock, journal centers at 0 and −82 and both shaft lips entirely inside the hull profile. Bond the tube into a reinforced Ø32 bore. Wrap the recess roof into a circumferential doubler and two deep knees up to the dry bearing socket and stern bulkhead. Keep the clamp, thrust keeper, shaft sensor and stops accessible from above. See the [installed sections](s1-mounts-cartridge.svg) and [dry service procedure](cartridges.md).
* With the hull and blade supported and drive isolated, release the dry retention and clamp. Lower the entire disk, stock and blade straight down with a lip protector. No captive flange behind a smaller opening. The wet recess opens for flushing and inspection. Keep all adhesive and paint off the running seam.

## How much does the hull change?

At the disk center the existing 530 mm beam loft is at z −47.0. At the aft and forward rim it is −25.0 and −60.7 respectively. The proposed face is therefore about 58 mm below the old center and 80 mm below the old aft edge. This is a new aft body. A shallow counterbore in the present shell cannot house it.

| 530 beam at x −460 | Added envelope inside disk footprint | Bearing pitch | Lower reaction at the same 82.1 N blade load |
|---|---:|---:|---:|
| Offset Ø172, face −105 | 1.469 L | 82 mm | 205 N |
| **Centered Ø120, face −105** | **0.684 L** | **82 mm** | **205 N** |
| Centered Ø120, face −85 | 0.458 L | 62 mm | 245 N |

The volume is the geometric difference inside a vertical circular footprint at full immersion. It omits the rest of the hull blend, wet recess and displaced hardware. No flotation or sailing credit follows. At 505 beam the centered values are 0.685 and 0.459 L. The shallower case raises the blade, lower bushing and two lips 20 mm while keeping the upper journal fixed. The point load uses the [existing support calculation](../../analysis/rudder_trade.py) at 3 m/s, full immersion, quarter chord and full helm. It omits disk loads and impact.

## Stern performance and stock angle

**Deferred decision.** How closely can the disk follow the natural rise of the stern while keeping the blade immersed and the bearings adequately supported? I would sketch the hull lines first, then fit the steering assembly to them. The following are first-principles expectations. The existing calculations above cover horizontal disks only.

**Resistance.** Only 79 mm remains between the aft edge of the horizontal pocket and the stern. Returning sharply to the original profile risks flow separation and poor pressure recovery. Carrying the deeper bottom all the way aft may leave more transom immersed. Either can increase drag even with the helm centered. Extra wetted area adds skin friction, and redistributing volume aft changes the stern wave. The net effect depends on speed and trim. A persistent drag penalty matters most in light air, sailing upwind and making headway against current. [Transom clearance experiments](https://research.chalmers.se/en/publication/214485) illustrate why resistance can change as the transom dries. Their high-speed hull does not establish a penalty for Blue Dog.

**Trim and waves.** Lowering the Ø120 patch from −85 to −105 adds π × 0.060² × 0.020 = 0.000226 m³ at fixed attitude if fully submerged. In fresh water that is about 2.22 N of extra upward force, or 1.02 N·m bow-down about midships at x −460. This is the difference between the two centered rows above, before fairing the rest of the stern. At equal boat mass the hull will rise and retrim. The stern may lift enough to give back some rudder immersion while reducing bow freeboard. A fuller stern may also help support the boat in following waves. Check pitch response, flooded trim and recovery before moving equipment to compensate.

**Steering.** A flush root can restrict flow around the upper end of the foil and make it harder for air to reach the suction side. The blade also works in the slower water behind the hull. At fixed lift coefficient and immersed area, side force varies with local speed squared. A 20% speed deficit across the blade would cost 36% of its force. That is a sensitivity, not a predicted wake. Separate this effect from the [change in hinge moment due to centering](#does-the-pivot-work-hydrodynamically).

| Geometry to revisit | What to compare |
|---|---|
| Horizontal at −105 and −85 mm | Use the deeper case as the 82 mm bearing-spacing reference. The shallower case changes less hull volume but shortens the support span and raises the blade. |
| **Inclined stock at 10°, 15° and 20° from vertical** | Sketch these first. Keep the disk perpendicular to the shaft and locally tangent to a planar hull landing rising aft. Check vertical rudder force, effective steering angle, immersion at heel and both locks, aligned bearing and seal seats, and removal along the inclined axis. |
| Stock slightly farther forward | Gain distance for a smooth stern exit at the cost of steering leverage. Recheck the saddle, hatch and full sweep within 1,200 mm overall. |

When this trade resumes, overlay the options on the same longitudinal hull section. Keep the centered root, rigid disk, smooth weed-resistant seam and direct structural support in every option. Compare at equal mass and center of gravity with the boat free to trim. Measure tow resistance and transom immersion across speed, then steering force, hinge torque and loss of immersion in waves. Keep stock inclination open until those tradeoffs and the service path are understood.

## Does the pivot work hydrodynamically?

At 1.5 m/s and +12° helm the [swept strip calculation](../../analysis/rudder_trade.py) gives these **signed hydraulic moments** about the stock in N·m. It assumes the same force law for both shapes. The pressure stations are sensitivities. Neither predicts the real pressure distribution on the modified foil.

| Immersion and pressure station from leading edge | Offset | Centered |
|---|---:|---:|
| Full, 25% chord | −0.414 | +0.110 |
| Full, 35% chord | −0.636 | −0.112 |
| Lower half, 25% chord | −0.339 | −0.077 |
| Lower half, 35% chord | −0.450 | −0.187 |

The full-wet signed lever now crosses zero near 30% chord. The smaller magnitudes are promising. A reversal may drive the blade toward a stop when the motor goes idle. Measure unpowered behavior, breakaway, backlash, angle error and powered recovery on both tacks. Include seal drag, disk friction, retained line, partial immersion and reverse flow before changing control assumptions. Preserve stall shutdown and local clearance rules.

Before CAD, gauge a full-size pocket through both locks with combined thrust float, bearing play, runout, disk warp, wet swelling and side load. Check the face for a proud edge in both thrust directions. Try fine line, weed stems, mats and grit under tow, including reverse and heel. Record jams, retained material, added torque and leaks. A moving seam can still catch line. See [SC-017 and its verification objective](../../../../../models/science/requirements.sysml).

### Reproduce the screen

Run `uv run python -m projects.vessel.assembly.candidates.compact.disk_fit`. The [calculation](disk_fit.py) uses the pinned OpenSysML client, the [compact dimensions](../../../../../models/configurations/gorge-waves.sysml), [R1 trial](../../../../../models/science/hull.sysml) and [loft](../../../../../tools/boat_analysis/geometry/science_hull.py). The report in `build/analysis/hull_dfm/disk-fit.json` records model and driver fingerprints, runtime, inputs and signed results. Refining both midpoint grids from 250 to 1,000 strips changed the centered footprint estimate by less than 0.00005 L. This checks numerical integration only. No new CAD, flow solution, trim solution or physical test.
