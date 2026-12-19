# W1 Rev E • mechanical integration

This is the adjustable bench fixture. See the [fixed masthead variant](Masthead.md) for captured hardware. For a short-gap bench comparison use the [5 mm gauge](W1E-5mm-gauge.step) alone for 28 mm and with the original 4 mm fork for 24 mm.

Open [W1E-Head.sc](W1E-Head.sc) in SolidCraft. Select **29 mm** or **33 mm** in the configuration table. Each setting controls both the gap and the removable fork. Use the table for changes. Editing the gap alone could leave the fork inside the moving assembly. The [nominal STEP](W1E-29.step) and [extended STEP](W1E-33.step) are separate snapshots. Hide Service cover to view the electronics. Hide the PCB and package envelopes to see the isolators and wire entrance.

![Section and adjustment](W1E-Section.png)

## Assembly datums and materials for a first article

The exposed transducer faces share Z = 0. Looking down from the lid, A is +Y, C is +X, B is −Y and D is −X. The opposite elements in the [section](W1E-Section.pdf) illustrate packaging. Sound travels between neighbors as shown in the [acoustic plan](W1-Acoustics.png). Dimensions below are nominal millimetres in the installed state. The wall and bond interfaces need manufacturing tolerances before part release.

| Part | Qty | Trial construction and fit |
|---|---:|---|
| Carrier | 1 | Ø43 × 8.5 polymer plate with four Ø11.3 sockets on Ø30 and a Ø4.8 gland seat. Minimum outer web 0.85. |
| Isolation boots | 4 | Compliant silicone, 0.65 radial wall, Ø10 × 7 pocket and Ø5 rear lead port. Bond only at the sides and rear. Keep the acoustic face flush and free. |
| Center mast | 1 | Corrosion-resistant precision tube Ø3 × Ø2.2 × 61. It projects 1 above the deck. A bonded annular gland isolates and seals it. Verify stiffness and bond pullout under vibration. |
| Upper shell and feet | 1 + 4 | Ø43 shell with Ø40.6 bore, seated on the deck. Four Ø5 × 6 insulating feet centered at X and Y ±10. Bond feet to deck and retain board on feet with removable compliant adhesive. Keep clear of rear solder and protect copper. |
| Lid and seal | 1 each | Ø43 × 1.5 cover on a 0.4 cured seal bead over a 1.2 wide rim. Cut the bead for service and renew it on closure. |
| Reflector | 1 | Ø42 × 2 smooth flat disc with Ø3.2 hole. Trial hard coated aluminum with an insulating hub. Keep the upper surface flat and free of adhesive. |
| Sliding assembly | 1 | Bond the Ø9 × 5 guide, bore Ø3.1, concentrically below the disc. Bond the Ø9 × 1.5 compliant grip beneath it. Its modeled Ø3 bore represents installed contact. Determine the free bore on coupons for a wet sliding hold. |
| Lower stop | 1 | Ø10 × 10 ferrule bonded flush with the bottom of the tube. Upper shoulder at Z = −41.5. Clamp only the ferrule in the bench fixture. Leave the bottom wire exit open. |
| Setting fork | 1 | Rigid polymer Ø10 × 4, Ø3.6 bore with 3.6 side opening. Remove radially. This loose gauge has no positive latch. Tether or restrain it during bench handling. |

## Assembly sequence

1. Verify the actual can tolerances, rear leads and polarity first. Seat all four in their boots, feed the wires through the rear ports and seal the backs. Fit to a flat reference with the diaphragms exposed. Use a square fixture to center the tube and gland on the face carrier. Seal the wire feedthrough without filling the slide.
2. Before attaching the lower ferrule, slide the bonded disc assembly onto the tube from below with the mirror facing the cans. Jig the ferrule shoulder relative to the face datum and bond it. Keep adhesive off the sliding surface. Seat the grip gently on the shoulder for 33 mm. Lift the mirror by 4 mm and insert the fork for 29 mm. To remove it, unload the fork first. Verify the gap at all four quadrants at both settings. The grip can compress and the sliding clearance permits tilt.
3. Route four individually insulated wires up the center to J1, leaving a bend below the PCB. Four equal round wires in a square theoretically fit up to 0.91 mm OD each in the 2.2 bore. Start with ≤0.70 mm OD and verify current capacity, actual bend radius, solder tails and strain relief. Feed each piezo pair to its nearest connector from below. Follow [contact polarity](Pads.csv). Keep loops short and away from the board feet.
4. Set the PCB component side up at Z = 14.5 and solder from above. Dry-fit the shell before bonding. Test through the open top. Seal only after checking current, clipping, channel swaps, reflector displacement and cable strain. The support tube and lateral fork need access below the head.

## What the checks establish

[Fit records](W1E-Fit.json) cover 128 closed solids at 29 mm and 127 at 33 mm. SolidCraft reported zero intersections and zero unchecked pairs at both endpoints. The nominal span from the cover to the ferrule end is 72.6 mm. The cover to mirror underside is 52.1 or 56.1 mm. The 43 mm target applies to diameter.

The Ø40 PCB has 0.30 radial clearance. Its twelve 0.8 wire holes match the KiCad export. All 104 placed parts are represented by rectangular envelopes derived from KiCad library dimensions and rotated at their actual locations. The populated KiCad mesh measures 3.345 above the PCB underside, leaving 1.755 under the lid. The mast end has 5.0 to the PCB underside. The boots leave 6.0 above their lead ports. Confirm actual package heights, solder protrusion, isolation and board flex.

Physical harnesses, free-state elastomer squeezes, adhesive thickness, external mast bracket and any tether are outside the solids. There is no continuous-motion or tolerance qualification. The fork and friction grip are for static bench trials. Add positive retention before mast service. Test saltwater exposure, drainage, mirror flatness, wet friction, cable sealing, post wake and the expected 22.1 µs shift on both neighboring channels. The previous hardware allowance remains unquoted.
