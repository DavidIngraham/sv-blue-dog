# N1 RF1 assembly comparison, 17 December 2026

Keep the [hand-reflow pilot](../cad/n1/production.md) for immediate work. If the radio becomes available, quote **Core**. It transfers both exposed-pad ICs, the tiny ESD diode and the transformer to JLC. The premium for five boards equals 28 minutes of work across the lot at $30/hour. A second parts shipment for the hand build can erase that premium. Core still needs local work on the 2 × 1.6 mm crystal, so plan for controlled local heating.

## Parts that determine feasibility

The [catalog snapshot](node_jlc.csv) records the exact part numbers, public Economy eligibility by selection, stock indicators, price inputs, URLs and page hashes. The public quantities are snapshots of overseas stock and presale counts. They do not reserve parts or guarantee checkout allocation.

- [STM32WL33CCV6A, C28247524](https://jlcpcb.com/partdetail/STM32WL33CCV6A/C28247524) showed one unit and zero available for presale. [DigiKey](https://www.digikey.com/en/products/detail/stmicroelectronics/STM32WL33CCV6A/22146718) showed 47 at $6.04 each in the first tier. Keep the A suffix.
- [Mini-Circuits ADT1-1+, C2683432](https://jlcpcb.com/partdetail/ADT1-1%2B/C2683432) showed 105 units and 103 available for presale. [DigiKey](https://www.digikey.com/en/products/detail/mini-circuits/ADT1-1/13928354) showed none. [LCSC](https://www.lcsc.com/product-detail/Balun_Mini-Circuits-ADT1-1_C2683432.html) showed ten at $7.1374. Keep the exact transformer.
- Use [TPD1E01B04DPYR](https://www.ti.com/product/TPD1E01B04/part-details/TPD1E01B04DPYR) for D1, the same DPY package in alternate reel packaging. C779389 showed 15 with no presale capacity. Confirm at least 11 usable for five builds including the modeled loss. The original DPYT listing showed two.
- Nine Basic codes cover 14 placements. Preserve resistance, capacitance, dielectric and package. Check effective capacitance under bias, especially C14 and C15. Confirm 0603 jumper R4 remains easy to lift for RF probing.
- I could not verify exact Economy matches for Y1, L1–L5 or C5. The [trial parts](node_parts.csv) remain local. Do not replace the RF inductors on nominal inductance alone. Check Q and self resonance, crystal load and drift, then repeat the [RF1 measurements](../cad/n1/README.md#rf1-probe-map-and-matching-procedure).

## Cost in USD

Five bare boards in every case. The four-build column matches the pilot quantity assumption. Confirm whether a fifth unassembled board can be retained on Economy orders. Keep the first-article decision separate from lot pricing.

| Plan | JLC / local SMT per board | Extended codes | Four built | Five built | Per board at five |
|---|---:|---:|---:|---:|---:|
| Hand | 0 / 31 | 0 | 116.68 | 134.46 | 26.89 |
| Hybrid, Basic plus U2, D1, T1 | 17 / 14 | 3 | 128.24 | 144.69 | 28.94 |
| Core, Hybrid plus U1 | 18 / 13 | 4 | 130.28 | 148.49 | 29.70 |
| Max, Core plus J2, C1–C3, L6 and L7 | 24 / 7 | 9 | 145.83 | 164.18 | 32.84 |

Hybrid leaves the hardest package for hand reflow. Its $8.07 stencil allowance assumes a workable local process. The full-board stencil cannot sit flush after partial assembly. Check access for a mini stencil or dispensing before choosing Hybrid. For Core and Max, allow for hand soldering and local paste application. All plans exclude labor, tooling, consumables, rework, freight, duty, tax, harness, antenna, shield and shared test leads.

The [existing hand estimate](N1-quote.html) supplies small-lot purchases and prices except U1 and T1 above. Its L5, C14 and C15 prices are proxies for trial parts. It supplies a common $24.80 five-board ENIG allowance and $8.07 local stencil. Reconcile via tenting with the calculator's plugged-via selection. The comparison uses [JLC's price schedule](https://jlcpcb.com/help/article/pcb-assembly-price) with $8.18 setup, $1.53 stencil, $0.45 preview, $3.07 per Extended code, $0.0016 per paste flash as a joint proxy, and $1.64 per U1 or U2 for X-ray. The latter costs $16.40 for five Core boards. Confirm actual inspection scope and tiers, including D1. Component buy quantities use the greater of minimum and placement count plus loss, at the low-volume price. No coupons. A 31-placement quote would require the six remaining codes and actual sourcing terms.

## Reproduce and inspect

Run `python -m projects.vessel.sensors.ais.analysis.node_economy` from the checkout root. Outputs in `build/analysis/n1` include N1-cost.csv, N1-lines.csv, source hashes and three quote ZIPs. The script checks the released file hashes, preserves all ten bare-board files, and selects paste flashes by reference while checking aperture and coordinate identity. The released layout and hand stencil remain unchanged.

Use only the matching inner Gerbers.zip, BOM.csv and CPL.csv together. Hand.csv identifies local placements. Check that JLC leaves those pads free of paste. Use a single 24 × 40 mm PCB, four layers, green 1.6 mm ENIG, top Economic. Keep probes, antenna holes and the optional shield free. Verify the preview against these pin 1 coordinates in mm from the top left with the antenna up, right and down positive.

| Part | X | Y |
|---|---:|---:|
| U1 | 14.875 | 21.900 |
| U2 | 3.500 | 32.950 |
| T1 | 3.710 | 10.440 |
| D1 | 12.050 | 8.800 |
| J2 | 15.625 | 34.930 |
| Y1 | 7.000 | 19.800 |

The CPL uses absolute KiCad coordinates with Y up. Confirm supplier zero angles, U1 and U2 thermal windows, pin 1, J2 cable exit and T1 winding orientation. No supplier submission or physical qualification has occurred.
