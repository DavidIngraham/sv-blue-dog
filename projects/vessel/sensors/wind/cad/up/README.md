# W1G • upward-facing wing tip

[Latest lightweight trial](DFM/Ribs/README.md) · [Ribbed assembly STEP](DFM/Ribs/W1G-Ribbed.step) · [One-piece reflector](DFM/Ribs/Mirror.3mf)

**For a home build start with the [stock-tube DFM set, locating fixtures and P1S guide](DFM/README.md).** That trial has a 22.2 × 16.6 tube, smaller plug, thinner seat with adhesive allowance and a split transition. The 22 × 19.5 reference assembly below remains a separate fit study.

19 December 2026 · SC-01 H1 fit candidate · [SolidCraft](W1G-Tip.sc) · [Assembly STEP](W1G-Tip.step) · [Reflector STEP](W1G-Reflector.step) · [Fit and size sweep](W1G-Tip.json)

![Wing transition with recessed electronics and an overhead reflector](Blend.png)

I want to find out whether a spar-mounted reflector can hold its alignment above four exposed faces that drain reliably. Keep the [downward W1F](../down/README.md) as the control. The [installed simulator](../../../../../../docs/simulation-studies.md#what-wind-does-the-wing-tip-see) uses W1G geometry and provisional airflow parameters.

## What holds the reflector square?

![Section showing the orange headed post seated in the blue spar insert through the board clearance hole](Load-path.png)

The [headed post](W1G-Post.step) passes through the reflector, a bonded guide in the drain deck and a clearance hole in the circuit board. Its lower 33 mm sits in the [insert](W1G-Insert.step) bonded inside the continuous glass spar. The board carries no reflector load. At the top a 7.6 mm head bears on the 8 mm land of a flared 12 mm hub. Bond the entire 6.8 mm hub bore. The head resists upward separation. The bond still has to resist tilt, rotation and downward motion.

The [wing study](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/configurations/wing-search.sysml) uses an 11 mm shaft radius. I used the [M1 spar section](../../../../rig/mast/cad/README.md) as a provisional tube size only. I assume 22 mm outside diameter and 19.5 mm bore. H1 needs a tube that extends 41.75 mm above the wing section into the transition. The assembly shows only the last 24 mm below that section. A spar terminating under a closed tip would require a different termination. Measure the actual tube, ovality, laminate and bond gaps before making the insert.

* The transition has a 22.4 mm pocket. The 19.2 × 36 mm insert has a 4.2 mm socket and a 1.2 mm vent at its bottom. Keep adhesive out of the four separate 2.2 mm wire passages. Seal the vent after assembly.
* The post is 4 mm solid through the measurement gap. The PCB has a 5.2 mm routed opening, leaving 0.6 mm nominal radial clearance. Check runout and flex through the complete assembly. Keep the opening clear of solder, resin and lead insulation.
* Use a jig to hold the post coaxial with the tube and the underside of the reflector parallel to the can faces. Dry-fit the tube, insert, leads, board and deck before bonding. Feed individual cores through the insert, terminate J1 and test the electronics before closing the bay. Trial-fit the headed post and reflector from above. Provide an adhesive application and vent path at each joint without bridging the board.

**The deck guide matters.** A [static beam calculation](W1G-Tip.json) compares equal solid-rod materials under the same sideways force at the reflector plane. The reference is a 3 mm rod perfectly fixed at face height. With the 4 mm post fixed at the insert 20.5 mm lower, ideal lateral restraint at face height gives 0.48 times the reference deflection. Losing that restraint gives 1.57 times the reference deflection. The ideal guide reaction is 3.12 times the applied force. I therefore need a stiff deck and a bonded guide, including a sound deck-to-blend joint.

This calculation omits joint flexibility, reflector bending, impact, fatigue and vibration. On a representative bonded tube, apply a measured lateral force in both axes, record deck motion and the gap at opposite edges, unload and check residual tilt. Repeat after vibration and wet cycling. Check that the post never contacts the PCB. Compare echoes and flow bias with W1F because the larger post also increases the central obstruction.

## How quickly should the wing narrow?

I kept the H1 section, acoustic height and 46 mm deck joint fixed. The deck already has to carry four sockets across a 41.2 mm span, with material for the rim and seal. A 40 mm round board fits inside the joint. Shrinking it would leave the same exposed rim.

I screened five tapers by averaging projected width at −45°, −20°, 0°, 20° and 45° to the chord. I gave each direction equal weight and limited the peak rate of change of the blend fraction to 20% above the starting curve. This keeps the search from collapsing the transition into an abrupt step. The selected curve brings the wide ends of the crescent in sooner. Its eleven stations keep the neck close to round around the electronics.

| Horizontal flow | Starting blend (mm²) | Selected blend (mm²) |
|---|---:|---:|
| Along the chord | 3,049 | 2,960 |
| 20° either side | 4,478 | 4,157 |
| 45° either side | 6,675 | 6,007 |

The [loft sections](Sections.json) give a mean projected width of 84.2 mm against 91.7 mm for the starting shape. That is about 8% less exposed area for the **transition alone**. The smallest sampled radial wall around the pocket is 2.18 mm. The steeper lower shoulder could still induce separation. Check the velocity and reciprocal time bias on both tacks before using this as a wind correction.

## Where do the wires land?

[KiCad project](W1G_Wind.kicad_pro) · [Layout](W1G_Wind.kicad_pcb) · [Schematic](W1G_Wind.kicad_sch) · [Component and probe locator](W1-Locator.pdf) · [Pad map](Pads.csv)

![Component side of W1G](W1-Front.png)

The layout keeps the [W1F circuit and population options](../down/README.md), including the shared differential drive, two receive chains and optional unpasted compass. Use the W1G locator for placement and probing. The four-layer board keeps the inner ground and 3.3 V planes. No boosted drive is fitted.

| Connector | Centre relative to shaft, X and Y (mm) | Connection |
|---|---|---|
| J1 | 0, 0 | Component side with A up. Upper row 5 V and ground, lower row board TX and board RX, each from left |
| J2 | 0, +15 | A |
| J3 | +15, 0 | C |
| J4 | 0, −15 | B |
| J5 | −15, 0 | D |

Each P/M pair straddles the corresponding can axis at 2.6 mm pitch. Square is P. Confirm lead spacing and polarity on the purchased parts. Use compliant leads to avoid mechanically coupling the cases to the board. The four J1 lands form a 6.4 mm square around the post. Anchor the cable jacket in the spar below the insert. The square J1 pad is 5 V.

![Rear wiring and programming contacts](W1-Rear.png)

The rear programming array is centred at X = +10, Y = +10 mm. The W1F fixture alignment no longer applies. Program and test before bonding. The assembly has no rear probe access once installed. The central cable interrupts the original logo, so this board uses a split [local variant](Wind.pretty/BlueDog_W1G.kicad_mod) with the harness key between the picture and wordmark.

## What needs a bench check?

All 423 numbered pads match W1F electrically. The [schematic check](erc.rpt), [board rules and schematic parity](drc.rpt) and [fabrication geometry screen](JLC-layout.json) pass. The W1G layout uses 476 vias against 448 on W1F. Check return paths around the post opening and harness before fabrication.

The length of selected receiver traces within 0.5 mm of transmit traces on the same layer rises from [10.99 mm](../down/Proximity.csv) to [14.76 mm](Proximity.csv). Rear traces CA and MUX_B2 account for 13.58 mm. Review those runs first. Compare both receive chains with the driver disabled and then with matched dummy loads. Trace spacing alone cannot establish electrical isolation.

The [bypass paths](Bypass.csv) are a trade. U7 to C32 is down from 5.68 to 2.46 mm, while U2 to C14 rises from 1.69 to 3.52 mm and U8 to C74 from 4.46 to 8.26 mm. Measure supply movement at both receiver selectors during transmit. Keep W1F as the electrical reference until the timing, noise and power checks pass.

## How much shelter is worth the obstruction?

![Four exposed faces on the sloping deck](Head.png)

I chose **56 mm** for the first comparison. The outermost point on each face is 20 mm from the shaft. A straight rain trajectory at angle θ from the shaft moves sideways by 29 tan θ mm across the gap. To cover every face at every azimuth at a trial 15° takes a radius of 27.77 mm. That leaves just 0.23 mm nominal margin on this part. Heel and wind combine to set incidence. The 15° target is a sizing assumption, not a measured rain distribution.

The [generator](../../analysis/up/masthead.py) checks even diameters from 42 to 72 mm. It projects the same crowned shape at each diameter onto a plane normal to the wind. I minimized projected area subject to that shelter target. The two wind columns give the silhouette of the reflector, hub and retaining head for flow parallel to the deck datum and inclined 15° to it. They exclude the exposed shaft below the reflector. The 42 mm row uses the new crown, unlike W1F's lower mirror.

| Diameter (mm) | Full face shelter from axis | Level (mm²) | Inclined (mm²) |
|---:|---:|---:|---:|
| 42 | 2.0° | 135 | 416 |
| 50 | 9.8° | 157 | 565 |
| 54 | 13.6° | 169 | 649 |
| **56** | **15.4°** | **176** | **694** |
| 58 | 17.2° | 183 | 741 |
| 62 | 20.8° | 197 | 841 |
| 72 | 28.9° | 235 | 1,123 |

Going to 62 mm adds about 21% inclined area for another 5.4° of shelter. Measure path bias before paying that penalty. The projection cannot predict wake, drag, droplet trajectories around the rim or drops falling back from the underside.

## Assembly and drainage

![Section through the bonded stem, two cans, the board and the open cable path](Section.png)

Dimensions are in mm. X follows the chord, A faces up at +Y and C is at +X. The H1 interface is at Z = −62, the can faces at 0 and the flat reflector at +29. The acoustic midpoint stays 76.5 above H1. The [W1F fit](../down/W1F-Tip.json) supplies the wing section and acoustic dimensions. The transition ends at −6.7, leaving a 0.2 bond line beneath the deck. Use a light core and skin. The solid transition represents an envelope, not a mass estimate.

* Seat the 40 mm board on the insulating ring with parts facing the cans. There is 6.16 nominal clearance from the [W1G component envelope](Envelope.json) to the can backs. Check lead bends, solder, support contact, strain relief and the cable seal on hardware. The envelopes omit pins, wires and adhesives.
* Jig the four 10 × 7 cans on the 30 circle at a common height. Cast the 0.6 radial flexible collars flush with the deck, keeping sealant off the faces. The deck falls 3.2 over 21.5 to a 48 diameter edge with a 1 radial undercut. Faces stand about 0.92 to 2.40 above the adjacent slope. Leave open paths between the cans. Test for water pinned against the uphill side of each can, especially near 8.5° heel where one slope can become level.
* The reflector has a flat acoustic face, a 1 thick perimeter and a 1 in 10 crown outside the hub. Its rim projects 4 beyond the deck and 8 beyond the outer can edge. Check stiffness, flutter, edge runoff, stem retention and loaded flatness before use.

Compare W1F and W1G at matched speed and yaw, dry first, then with individual drops, spray and salt residue through both directions of heel. Track transfer to the next face, drainage time, reciprocal timing, rejected frames and accepted wind errors against a reference. Compare 50 and 62 mm crowns if shielding and wake compete. No active cleaning is assumed.

The [rebuild procedure](../../analysis/up/README.md) starts with the W1F circuit and uses the W1G board export for the fit. The native and STEP assemblies contain 17 bodies including two electronics envelopes with the twelve terminal holes and the central clearance opening. Check physical fit on a first article before committing to the bonded assembly.
