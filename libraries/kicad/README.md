# Blue Dog PCB library

The S1 and PD1 generators share the [router](route.cpp),
[netlist helpers](netlist.py) and [board finishing tools](finish.py).
Board-specific layouts and electrical inputs stay with
[S1](../../projects/vessel/actuation/servo/analysis) and [PD1](../../projects/vessel/power/distribution/analysis).

## Identification

[BlueDog:BlueDog_18mm](BlueDog.pretty/BlueDog_18mm.kicad_mod) is the shared KiCad 10 silkscreen footprint. It includes the dog, star, horizon, waves, wordmark and identification line. Keep connector legends and other board-specific instructions separate.

## Place on a new board

1. In PCB Editor, open **Preferences → Manage Footprint Libraries**. In the project table, add the existing [BlueDog.pretty](BlueDog.pretty) directory with nickname `BlueDog`. From `projects/vessel/sensors/wind/cad/down` or `projects/vessel/sensors/ais/cad/n1`, use `${KIPRJMOD}/../../../../libraries/kicad/BlueDog.pretty`. From `projects/vessel/power/distribution/cad`, use `${KIPRJMOD}/../../../libraries/kicad/BlueDog.pretty`.
2. Place `BlueDog:BlueDog_18mm` directly on the PCB. Reserve about 19 × 22 mm plus the fabricator's clearances. The library artwork faces front. Flip the footprint for the rear and rotate until the wordmark reads upright from that side.
3. Open footprint properties and edit the two hidden fields below. Keep them hidden. The visible text reads their values and adds the slash and **REV** automatically. Replace the defaults `XX` and `A` before release.

| Board | PART_NUMBER | BOARD_REV | Printed line |
| --- | --- | --- | --- |
| [Wind sensor](../../projects/vessel/sensors/wind/cad/down/W1-Rear.png) | W1 | F | W1 / REV F |
| [AIS receiver](../../projects/vessel/sensors/ais/cad/n1/Back.png) | N1 | RF1 | N1 / REV RF1 |

The line has fixed side rules. Check longer identifiers visually for overlap. Review the silkscreen Gerber for orientation, field values and clearance to mask openings. Run DRC with schematic parity. The footprint has no pads and is marked board-only, excluded from the BOM and placement files.

## Maintain the artwork

Edit the library footprint once. Update individual boards from the library when they adopt the change, preserving their custom fields. Check the two values again after updating. KiCad embeds each placed copy in the board.

For standalone project ZIPs, include `BlueDog.pretty` next to the board and use `${KIPRJMOD}/BlueDog.pretty` in the packaged `fp-lib-table`. The N1 and W1F packagers do this automatically.

## Programming footprint

The same library supplies [SWD_Pogo_6](BlueDog.pretty/SWD_Pogo_6.kicad_mod). See the [probe pinout, key orientation and fixture instructions](../../projects/test_equipment/swd_jig/cad/SWD.md) before placing it.
