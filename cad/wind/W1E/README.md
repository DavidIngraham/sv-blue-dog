# W1 Rev E • 43 mm wind head

16 December 2026 · Bench candidate · No fabrication release

The 43 mm diameter fits the layout and a nominal reflected ray. I would test the acoustic fixture before ordering a batch. The center tube intersects the broader sound field, and the economics depend on buying the right sealed element.

For masthead trials use the [fixed assembly and seal plan](Masthead.md), [editable SolidCraft model](W1E-Masthead.sc) and [section](W1E-Mast-Section.pdf). The two fixed lengths are alternative builds. The cost figures below predate this hardware.

For adjustable bench tests open the [SolidCraft assembly](W1E-Head.sc), [mechanical integration notes](Mechanical.md) and [axial section](W1E-Section.pdf). The [29 mm](W1E-29.step) and [33 mm](W1E-33.step) STEP files include the populated board envelopes.

![Plan and section](W1-Acoustics.png)

## Choosing the element and spacing

The [Manorshi MSW-A1040H07TR](https://www.manorshi.com/40khz-Wire-Type-Waterproof-Ultrasonic-Sensor-Transmitter-And-Receiver-pd43054376.html) is a wired 10 × 7 mm bidirectional IP67 element. Its 40 ± 1.5 kHz resonance, 2 nF nominal capacitance at 1 kHz and 60 ± 15° full beam width make it a sample candidate. Confirm lead exit, sealing, polarity, impedance at 40 kHz, transmitting level under our drive and receive sensitivity. The [50-piece listing](https://www.alibaba.com/product-introduction/MANORSHI-10mm-40khz-small-Mini-waterproof_1600237485555.html) describes a similar 10 mm part. Its $1.50 price is provisional pending written confirmation of the exact part and suffix.

The [Same Sky CUSA-TR60-02-2000-TH67](https://www.sameskydevices.com/product/resource/cusa-tr60-02-2000-th67.pdf) offers a 10 × 7 mm pinned comparison in the same frequency and beam class. Allow space for insulation and lead forming. The ranging specification and response time cannot establish receiver recovery in this short, separate-transducer geometry. [Distributor pricing](https://www.mouser.com/en/ProductDetail/Same-Sky/CUSA-TR60-02-2000-TH67?qs=tlsG%2FOw5FFhEUVllUUuefQ%3D%3D) makes this a useful control for samples. The [11 mm, 400 kHz alternative](https://www.sameskydevices.com/catalog/sensors/ultrasonic-sensors/ultrasonic-transceivers) has a 7° beam and would require a different drive and pointing arrangement.

* Place A, C, B and D clockwise at the cardinal points of a 30 mm circle with parallel vertical axes. Each pair of neighbors is 21.21 mm apart. A 0.65 mm radial isolation seat leaves only 0.85 mm to the outer edge. At PCB height a 1.2 mm wall would leave 0.30 mm radial board clearance. Keep the two levels separate. The 43 mm target applies to diameter only.
* The [gap sweep](Geometry.csv) allows 1 mm extra chord length and 1 mm less gap. At 27 mm the stressed ray lies outside the narrowest specified half-angle. At 29 mm the angle is 20.09° nominal and 21.64° stressed, leaving only 0.86° before tilt and pattern variation. Two off-axis transducers compound loss. A beam-width limit alone cannot predict received signal strength.
* Use a 42 mm flat reflector. The closest ray passes 10.61 mm from the center. With a 3 mm OD tube and 1 mm position allowance, 8.11 mm remains. The trial 8 mm radius has 0.11 mm margin to the tube and 1.39 mm at the rim. A 6 mm post fails that screen. The nominal cone radius at the mirror is 16.74 mm about the vertical axis of each element. At the bounce the first Fresnel radius transverse to the path is about 11.51 mm. Both estimates flag scattering and edge diffraction. A clear center ray does not establish a clear beam.
* The 2.2 mm bore is for individual insulated wires. Check tube strength, wire bends, rear cavity, mechanical isolation, seals, strain relief, drainage and reflector alignment on a physical mock-up. The older enclosure is incompatible. IP67 on a component gives no assembled-head rating.

At 343 m/s the one-bounce distance is 61.76 mm and the return starts around 180 µs into the 200 µs burst. The reciprocal timing slope falls to 0.361 µs per m/s along a chord, 75% of Rev D. A 0.1 m/s timing contribution is about 36 ns. Sampling at 1 MS/s requires validated subsample estimation, channel calibration and repeatability. Redundant paths can share errors.

## Cost per head in USD

The [initial screen](Before-layout.csv) used Rev D pricing. The [revised calculation](After-layout.csv) uses the [actual population](Cost-lines.csv) and [catalog snapshot](Catalog.csv). These are planning estimates.

| Heads | Populated PCB before import | Manorshi before reserve | Manorshi with 20% reserve | Same Sky with reserve |
|---:|---:|---:|---:|---:|
| 5 | 26.26 | 91.70 | 110.04 | 124.27 |
| 10 | 22.22 | 72.12 | 86.54 | 110.97 |

The board includes $9.64 indexed parts, $0.53 for 333 joints, an $8 unquoted bare board allowance and $40.41 per batch for setup, stencil and ten paid codes. See [JLC assembly charges](https://jlcpcb.com/help/article/pcb-assembly-price) and the [calculation inputs](Estimate.json). The smaller passives save about $0.16 per board over Rev D. Their primary benefit is fitting 56% less board area.

I counted all 50 Manorshi elements even when 30 or 10 remain unused. The estimate includes $28 other hardware per head, $40 combined lot freight and a 35% board allowance based on the [JLC US policy](https://jlcpcb.com/help/article/us-tariff-policy-faq) and [published table](https://rs.jlcpcb.com/static/image/news/Tariff-us.png). Separate element imports use hypothetical 35% and 20% allowances for the two sources. Verify actual classification, duties already included, freight, tax, panel handling, small-quantity overage, stock and setup at quotation. Labor and tooling are excluded.

At five the populated board must come in below $20.06 before import with the full minimum purchase. That leaves about $1.80 per bare PCB at the assumed assembly rates. Alternatively, 20 elements for $44 total before import would barely meet the limit at current PCB cost. I would ask for 20 plus a spare allowance within that same dollar cap. At ten the PCB ceiling is $30.52. No quote, upload or order has been made.

## Board and assembly

Open the [KiCad project](W1E_Wind.kicad_pro), [schematic](W1-Schematic.pdf), [board view](W1-Front.png), [probe map](W1-Bench.pdf) and [full parts list](W1-BOM.csv). The 40 mm layout keeps Rev D's net assignments, STM32G431, SN74AHCT126 buffer, three TMUX1209 selectors and two receive paths through TLV9062 and the internal gain stages. Retain the precision and filter grades. Check effective ceramic capacitance under bias, especially C3. There are 57 placements in 0402, three accessible 0603 supply links and 47 paste-free 0.60 mm probes. Use fine tips or a jig.

The [routing inventory](Routing.csv) totals 388 vias and 2,624 mm of trace, including branches. The layout uses 0.10 mm tracks and spaces and 0.45 mm vias with 0.20 mm drills to avoid the small-via surcharge in the [published fabrication limits](https://jlcpcb.com/capabilities/Capabilities). G1 and G12 total 54.6 and 49.5 mm respectively. MINUS2 alone has ten vias. Check gain stability, crosstalk and recovery before relying on either channel. The minimum via drill to paste bounding box separation is 0.125 mm. Verify tenting and process tolerances with the assembler.

Use the [Gerbers and drills](JLC-Gerbers.zip), [supplier BOM](JLC-BOM.csv) and [placement data](JLC-CPL.csv) separately for quote review. Request a single 1.6 mm four-layer FR-4 design with green mask, lead-free HASL and [Economic assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) on top only. The center is (120, −95) mm in supplier coordinates. The [placement map](Placement.csv) and [contact table](Pads.csv) use the upper left of the bounding square with Y down. Check [pin-one offsets](Pin-one.csv) against the supplier preview. Confirm routing clearances, drill charges, round-board handling, breakaways and edge access. Hand-wire the 12 holes after assembly. Keep solder away from the sensing faces.

## First bench decision

1. Supply regulated 5 V and ground on J1 pins 1 and 2. UART uses 3.3 V levels. Keep RUN and PWM low on startup. Never drive U6 while R2 is open. Check bias, switched supply, PA4 reference and gain before capture.
2. Record quiet, PWM with RUN low, then driven 2 nF dummies. Scope both sides of R26 and R27 and both receive channels. Never ground a floating terminal. Check current, rail excursions and recovery with the real cables.
3. Mount the four elements without a mirror. Compare the 29 and 33 mm gaps with the tube removed and installed. Keep a full 1,024-sample record through the burst. Follow the [four-shot schedule](W1-Frame.csv) with both ADCs synchronized. Look for a repeatable 22.1 µs shift on both neighbors, distinct from stationary feedthrough, for every transmitter.
4. Swap receivers and repeat sequentially. Compare skew, clipping, wake, wet and reversed-flow behavior. Measure energy at R1 over complete 1 Hz frames against the provisional 5 mW allocation. Firmware, acoustic accuracy, power, environmental qualification and installation remain open.

[Electrical checks](erc.rpt) · [Layout and parity](drc.rpt) · [Pin and paste audit](Checks.json)
