# Coupled sizing method

[Science mission](index.md) · [Gorge archive](archive.md)

## What should set the size of the boat?

Start with the scheduled product, instrument mass and mounting position. Include water retained by the payload, power during warmup, access for exchange and the changing loading state. Size the usable battery for the longest unsupported leg with a conservative return and recovery reserve. Then close displacement, trim, righting, steering and structural margins with the actual mass distribution.

The [partial SC-01 account](results.md) deliberately leaves those closure checks open. A dock or battery exchange changes unsupported duration. Each can change hull size even with the same two-week science schedule.

## How much keel can I remove?

The [H1 screen](simulation-studies.md#what-does-the-hull-change) holds the science load and ballast constant. I vary beam, span below the shoulder and sweep together. More sweep shortens the sole and reduces ballast space. For each shape I solve the waterline from weight and volume, then ask where the remaining equipment must sit to balance the longitudinal moment. A solution outside the available travel rules out the layout.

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

The [sail subtotal](results.md) includes the battery support, core enclosure, harness and 1 kg installed lab. Add 1.25 kg for the rig, 8 kg for ballast and 2.4 kg per square metre of finished shell including deck and glass. I still have to fit a cradle, coamings and trunk within about 104 g of printed structure. The [keel lid and backing straps](structures-and-recovery.md#what-stays-bonded) account for 147 g of the 996 g already counted. Their glass and adhesive draw on the separate bonding allowance. That is a constraint to test with weighed parts. The solid material estimate uses 1.27 g/cm³ and excludes slicer effects, adhesive and fasteners.

For the first trim calculation I put the two drives at their axes, the rest of the chassis at mid-length and the equipment group on the centreline. A real installation needs a new roll and pitch balance from the complete module positions.
