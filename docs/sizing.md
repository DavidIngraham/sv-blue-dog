# How much boat does the lab need?

[Series guide](index.md) · Previous · [What goes aboard?](results.md)

## What should set the size of the boat?

Start with the scheduled product, instrument mass and mounting position. Include water retained by the payload, power during warmup, access for exchange and the changing loading state. Size the usable battery for the longest unsupported leg with a conservative return and recovery reserve. Then close displacement, trim, righting, steering and structural margins with the actual mass distribution.

In the [SC-01 mass budget](results.md) the lab weighs just 1 kg. Keeping that kilogram immersed, accessible and clear of the ballast puts tight limits on the shape of the keel. A dock or battery exchange changes unsupported duration. Each can change hull size even with the same two-week science schedule.

## Would a wider boat handle swell better?

SC-038 limits all new SC-01 vessels to 1.20 m overall through the complete rudder sweep. In the [compact study](../studies/steering/compact.md) I compared beams from 380 to 530 mm. The 1.32 m installation provides a comparison only. Moving the stock 60 mm forward keeps the swept rudder inside the shorter hull and reduces steering leverage. The wider beam increases the restoring lever at 20 degrees of heel from 11.6 to 33.4 mm. It also adds about 0.57 kg under the shell mass assumption. A 380 mm beam cannot fit the full panel layout with the required study clearance.

The 505 mm beam with a 200 mm rudder span and the 530 mm beam with a 280 mm span gave different results. The former finished at two sites. The latter made the most eastward progress but finished only once in twelve departures. The [power comparison](energy.md#how-much-extra-power-can-the-lab-use) still leaves a winter deficit. Neither result warrants cutting a new hull.

I then [varied the rig](../studies/steering/reach.md) on the 430, 505 and 530 mm beams. Shortening a constant-chord wing reduces both its area and its heeling lever. Moving the shaft changes the turning moment from the same side force. I tested 0.24, 0.28 and 0.32 square metres at 45, 105 and 165 mm forward of midships. These positions move the reference point for aerodynamic loads. The actual center of pressure also depends on wing angle and flow.

## How much keel can I remove?

The [H1 screen](simulation-studies.md#what-does-the-hull-change) holds the science load and ballast constant. I vary beam, span below the shoulder and sweep together. More sweep shortens the sole and reduces ballast space. For each shape I solve the waterline from weight and volume, then ask where the remaining equipment must sit to balance the longitudinal moment. A solution outside the available travel rules out the layout.

In the [interactive comparison](restarting-sv-blue-dog.md#try-fitting-the-lab-into-the-boat), hold the width at 380 mm and the keel span at 360 mm. Increasing sweep from 36° to 40° turns 0.55 kg of spare ballast capacity into a 0.49 kg shortfall. Reduce the span to 320 mm and about 0.61 kg of room returns. The shorter keel moves ballast closer to the hull. I’d want a new righting curve before choosing it.

## What does the structure weigh?

The [C1 account](../models/science/chassis.sysml) assigns 2.63 kg to the frame, drives and related fittings. I count each printed bearing housing within its drive kit. The mass of the printed parts below consumes the allowances in the middle column.

| Group | Allocation | Solid PET-G geometry so far |
| --- | ---: | ---: |
| Partitions, frames, rails, pump shelf, keel closure and other prints | 1,100 g | 996 g |
| Mast drive including bridge and sleeve | 460 g | 193 g |
| Steering including bridge and sleeve | 320 g | 82 g |
| Bonding material inside the shell | 250 g | Pending |
| Inserts, retention and backing hardware | 220 g | Pending |
| Hatches, seals and glands | 180 g | Pending |
| Signaling and leak monitor | 100 g | Pending |

The [sail subtotal](results.md) includes the battery support, core enclosure, harness and 1 kg installed lab. Add 1.25 kg for the rig, 8 kg for ballast and 2.4 kg per square metre of finished shell including deck and glass. Before adding F1 I have about 104 g left for printed parts including the cradle and hatch surrounds. The [keel lid and backing straps](structures-and-recovery.md#what-stays-bonded) account for 147 g of the 996 g already counted. Their glass and adhesive draw on the separate bonding allowance. That is a constraint to test with weighed parts. The solid material estimate uses 1.27 g/cm³ and excludes slicer effects, adhesive and fasteners.

### Can I afford a removable panel?

**The fixed [F1 receiver](../projects/vessel/assembly/cad/F1/README.md) would exceed that allowance by about 106 g if printed solid.** Even excluding its entire shaped rim leaves about 100 g for the pocket, flange, insert supports and ties. I want to use the rim as a pattern for a lightweight glass return and weigh a section before changing the hull budget. I need the net change after subtracting the skin it replaces. The removable panel, instrument, cable and retained water draw on the lab allowance.

## How heavy are two keel joints?

The [K1 estimate](../projects/vessel/assembly/cad/K1/README.md#what-does-the-separation-cost) adds **589 g** to the 19.99 kg integral reference, keeping 8 kg of ballast. The assembled boat would weigh about **20.58 kg**. This alternative replaces the C1 keel lid and uses an aft lab instead of F1. I subtract the 147 g lid and straps once.

Four new closing faces account for 334 g. Keys, sockets, pins and floor ties add another 322 g. I allowed 80 g for the remaining fittings and bonds. That leaves a 189 g gap to the provisional 400 g target. I would weigh a cored panel with reinforced bearing lands before reducing the thickness of a loaded joint.

For the first trim calculation I put the two drives at their axes, the rest of the chassis at mid-length and the equipment group on the centreline. A real installation needs a new roll and pitch balance from the complete module positions.

---

Continue with [Building and sealing the boat](structures-and-recovery.md).
