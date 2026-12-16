# W1 prototype fabrication and assembly

I would order five bare boards and populate one first. The two most expensive items are the radios and the splitter. Prove both channels and tune the antenna before committing four more sets.

## Ordering from JLCPCB

| File | Use |
| --- | --- |
| [Bare-board ZIP](JLC-W1-bare.zip) | Upload this archive alone for PCB fabrication. It contains both copper, mask and legend layers, the routed outline and metric drill file |
| [Top paste ZIP](W1-stencil-top.zip) | Separate stencil order. Request a frameless local stencil centered on the apertures, for example 80 × 180 mm with the long dimension along the strip. Confirm the preview covers every aperture. Do not cut the PCB outline into the stencil |
| [Assembly map](placement.pdf) and [schematic](schematic.pdf) | Component side, tip upward. Pad 1 is marked on the map |
| [BOM](W1-BOM.csv) and [KiCad positions](positions.csv) | Buying list and reference coordinates in mm. Positions include J2 and both tuning sites. These are not a turnkey JLC placement order |
| [Board report](full.rpt) and [electrical report](full-erc.rpt) | KiCad 10.0.8. Recheck after any edit and regenerate this package |

Select a single rectangular **600 × 24 mm** two-layer FR-4 board, **0.8 mm** finished thickness, 1 oz copper, green solder mask, white legend, tented vias both sides, electrical test and no assembly. Prefer ENIG for the small leadless pads. Confirm the outline centerline dimensions and no added conductive markings or copper balancing on the antenna end. The [JLC bare-board limits](https://jlcpcb.com/capabilities/pcb-capabilities/) include this size. The **25:1** aspect ratio warrants [manual manufacturability review](https://jlcpcb.com/help/article/pcb-dimensions). Confirm flatness, panel handling and shipping support before paying.

Select [0.12 mm stencil thickness](https://jlcpcb.com/help/article/instructions-for-stencil-order), close to the receiver manufacturer's 0.125 mm recommendation. Ask for 1:1 reproduction of the provided paste apertures. Support the full strip flat during printing, heating and cooling. Only about 120 mm at the electronics end needs paste. Check that the reflow setup can accommodate the overhang without bending the board. Follow the paste supplier's profile with temperatures measured at the assembly.

## Build sequence

1. Inspect continuity, the QFN and WSON lands, the uninterrupted 400 × 2 mm covered copper radiator and the ground boundary at 410 mm from the tip. Check the connector fit before soldering. There are 60 plated 0.30 mm vias and 20 plated 1.00 mm header holes.
2. Place **36 top-side parts**. U2 and U3 have pad 1 toward the upper right. U1 and U4 have pad 1 toward the upper left. The [Si4362 layout](https://www.silabs.com/documents/public/data-sheets/Si4362-C.pdf#page=42) uses 0.25 × 0.70 mm lands, four 1.10 mm paste windows and a 2.6 mm exposed pad. The ground connection runs to pad 5 and an adjacent via outside the paste. D1 uses [TI's DPY package](https://www.ti.com/lit/ds/symlink/tpd1e01b04.pdf#page=22). U1 retains the [CD636 splitter](https://www.minicircuits.com/pdfs/ADP-2-1W%2B.pdf) copper pattern with five tented ground vias on the board.
3. Inspect alignment and bridges. Hidden joints cannot be cleared by visual inspection alone. Check rail resistance before applying power. Fit J2 by hand, then follow the [current-limited Nucleo bring-up](../README.md#bench-host-and-cable). Keep both receivers shut down until the supply is stable.
4. **L7 and L8 have no paste apertures.** An empty L7 disconnects the antenna. Measure the installed antenna with L7 open, then hand-fit the series and shunt match. The [wire study](../../../../reviews/ais_rf/mast.md) predicts +467 Ω series reactance and −12.49 mS shunt susceptance at 162 MHz for the straight proxy. Those correspond to about 459 nH series and 79 nH shunt. Treat these as search centers only. Check real component impedance and self-resonance, diode capacitance, the wet skin, spar and harness. Retune on both channels before repeating the interference tests.

## Price comparison in USD

These are planning amounts for five bare boards, with no order or design upload. The [BOM](W1-BOM.csv) distinguishes distributor prices from allowances. The live calculator was unavailable. Add the actual PCB price, stencil, paste, shipping, tax, minimum purchase quantities and spares. Labor, reflow equipment, Nucleo and RF test gear are excluded.

| Quantity populated | Catalog-priced parts | Other parts allowance | Total parts | Per populated unit |
| --- | ---: | ---: | ---: | ---: |
| One | $28.98 | $9.09 | $38.07 | $38.07 |
| Five | $134.69 | $45.45 | $180.14 | $36.03 |

The main reference prices are [Si4362](https://www.digikey.com/en/products/detail/silicon-labs/SI4362-C2A-GM/6165741) at $6.67 each or $5.778 at ten, [ADP-2-1W+](https://www.digikey.com/en/products/detail/mini-circuits/ADP-2-1W/13680589) at $11.81, [crystals](https://www.digikey.com/en/products/detail/abracon-llc/ABM8-30-000MHZ-10-1-U-T/1236997) at $1.01 or $0.881 at ten, [D1](https://www.digikey.com/en/products/detail/texas-instruments/TPD1E01B04DPYT/6615391) at $1.59 and [L6](https://www.digikey.com/en/products/detail/murata-electronics/DFE252012P-2R2M-P2/5272072) at $0.22. Verify capacitor DC bias, RF inductor Q and actual order codes before purchase.

**JLC assembly requires a design change.** Both [assembly services](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) stop at 500 mm on the long axis. The 24 mm width also falls below the standard service minimum. A separate 190 × 24 mm receiver with a removable 400 mm radiator could fit Economic assembly. It needs a new feed, RF validation and a new layout release. It gives up the single-board antenna.

For five such receivers, the [Economic fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) gives $8.18 setup, $1.53 stencil and approximately $1.00 placement for 125 logical SMT joints per unit. Add $3.07 per extended type. With eight extended types and 15 X-rayed packages at $0.82 each, the illustrative assembly charge is **$47.57**. Keeping exactly the same parts budget gives **$227.71** before PCBs, antenna changes, shipping and taxes. This is a comparison at equal component cost. Actual fees depend on the parts matched and inspection tier. J2 and final tuning stay manual. [JLC lists the splitter](https://jlcpcb.com/partdetail/MiniCircuits-ADP_2_1W/C879865) as extended. [LCSC lists the receiver](https://www.lcsc.com/product-detail/C3294395.html), but its package metadata needs reconciliation with the manufacturer's 4 × 4 mm drawing. Assembly stock for ten matching devices has not been confirmed.

## Release checks

The board passed filled-zone DRC with all track errors, schematic parity, all severities and no ignored board rules or exclusions. ERC passed under the project schematic settings. Its four default ignored checks are listed in the report. An independent netlist comparison preserved every electrical connection after renaming C6 to L8. The local KiCad library adapts KiCad's QFN-20, CD636 and 0603 footprints. Keep it with the project. The [hash manifest](SHA256.txt) identifies the source and output files. No impedance, reception, solder yield or environmental qualification is implied.
