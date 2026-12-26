# E2 | Compact Ethernet AIS receiver

**Engineering prototype. Fabrication and sourcing remain on hold.** Compare against [E1](../README.md) in the [bonded harness installation](../RF/harness/README.md). This revision leaves the antenna carrier and RF tuning outside the receiver.

[Choke optimization and interactive far fields](Choke/README.md) · [Exterior FEM radiation pattern](FEM/README.md) · [KiCad 10](E2.kicad_pro) · [Schematic](schematic.pdf) · [Board STEP](E2.step) · [Hatch removed](Open.png) · [SolidCraft](Open.sc) · [Installed STEP](Left.step) · [Assembly process](Review/assembly.csv)

![E2 top view with four exposed mounting lands](board.png)

## Fit and retention

The four-layer board is 55 × 75.5 mm compared with 56 × 78 mm for E1. Area falls from 4,368 to 4,152.5 square mm, a 4.93% saving. The left edge moves in 1 mm and the upper edge moves down 2.5 mm. Power protection and Ethernet termination placement change. Both MTE mating positions, the 40 × 32 shield, exterior SMA and bonded cable path stay fixed. The internal RG-316 loop gains 2.5 mm of straight length. Its model clears the imported component envelopes in depth by 6.85 mm. Check cable bend allowance and connector engagement on hardware.

Four 3.2 mm plated through-holes have 6.4 mm ground lands. The matching 6 mm diameter insulating bosses have blind M3 thread envelopes and M3 × 6 screw proxies with 5.5 mm heads. The enclosure skin stays unpierced at all four mounts. Keep the screw threads and ground lands electrically isolated from the coated shell through the boss material. Check continuity before connecting the SMA. The screw socket and threads are simplified. Specify actual material, thread engagement, preload, vibration retention and pullout before release.

| Hole | Board x, y from top left (mm) | Hatch-facing case x, y from top left (mm) | CAD boss |
|---|---|---|---|
| H1 | 3.8, 21 | 26.8, 33.5 | Boss55 |
| H2 | 51, 39 | 74, 51.5 | Boss59 |
| H3 | 3.8, 71.5 | 26.8, 84 | Boss57 |
| H4 | 51, 71.5 | 74, 84 | Boss61 |

H2 and H3 correspond to Screw3 and Screw2 in SolidCraft. Remove the coax plug before lifting the board. The staggered upper fasteners leave an unsupported corner at the can. Test vibration and J1 loads. The board STEP is exported in installation coordinates with a 2.5 mm downward translation. Drill, copper and placement files share the original KiCad fabrication origin.

## Build review

- [ERC](erc.rpt) and [DRC with schematic parity](drc.rpt) passed in KiCad 10.0.8. All 107 named endpoint groups match E1. The [geometry check](validation.json) compares 45 RF segments on ten nets and checks screw axes and via drill centres against pads. Changes to ground fills, return currents, Ethernet and supply routing still require electrical evaluation.
- [Gerbers and drill](Review) include four copper layers, both masks, top paste, silk and outline. Check the proposed stack, 0.15 mm traces, 0.14 mm clearance and 0.50/0.30 mm vias with the chosen fabricator. Confirm impedance and loss using its dielectric geometry. Validate transformer isolation and the changed RX centre tap routing. Review the can feed opening, all custom lands and the actual connector drawings.
- Register the stencil with three optical fiducials. Check rotations against a first article. The [placement file](Review/placement.csv) covers 80 reflow positions. C4 and R2 are intentionally empty without paste. Inspect the exposed pad on U1 and fine-pitch joints, then fit J1 through J3 and U3 manually. Inspect and test before soldering SH1. Keep the six debug pads accessible.
- Compare E1 and E2 at equal conducted input on both AIS channels using the same firmware, packet set and supply. Sweep through the packet error threshold with Ethernet idle and loaded, then repeat with nearby transmitters active under the agreed test plan. Measure input match, filter loss, oscillator error, rail noise, link integrity and temperatures. Recheck over the air with the hatch closed and the real harness attached. Resolve any sensitivity or blocking loss outside measurement uncertainty before choosing E2.
- The [source register](source-register.csv) retains candidate status. Use the assembly process file for feature exclusions. The [acceptance plan](../Acceptance.md) still applies, including semiconductor origin, module internals, customer sourcing restrictions, firmware evidence and EMI qualification. No supplier, compliance status or dual-channel performance is accepted here.

## Rebuild

Compile the existing ethernet_route.cpp as router.exe in build/analysis/ais/ethernet. Run the following from the repository root with KiCad 10 Python for the first and last lines and the project environment for the middle lines. Preserve any reviewed sourcing records before regenerating.

    & 'C:/Program Files/KiCad/10.0/bin/python.exe' -m projects.ethernet_ais.analysis.ethernet --e2
    .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.e2_export
    .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.harness_cad --e2
    & 'C:/Program Files/KiCad/10.0/bin/python.exe' -m projects.ethernet_ais.analysis.e2_check
