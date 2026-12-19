# Common servo · S1 Rev D

[Exploded assembly and datums](S1-Integration.pdf) · [Electronics](S1/README.md) · [Mechanical checks](Mechanical-Checks.json) · [Mesh checks](Print-Checks.json)

The controller mounts to the bearing deck inside a printed housing. The rear lid comes off independently. Output loads pass through two bearings, the deck, the integrated walls and the removable front bridge. The lid screws compress the seal into the housing rim. The board carries its own components and the clamp loads of its three retaining screws. Attach the module to the boat through the housing. The boat-side attachment and output coupling remain open.

| Packaging dimension | Rev C | Rev D |
|---|---:|---:|
| S1 board | 58 × 38 | 50 × 30 |
| Body envelope | 58 × 38 | 60 × 40 |
| Wing depth through shaft tip | 65.6 | 69.1 |
| Rudder depth through shaft tip | 61.6 | 65.1 |
| Electronics cavity above PCB | 5.5 | 5.5 |
| Nominal magnet gap | 1.20 | 1.20 |

Dimensions in mm exclude protruding wires, mating hardware and sealant. Board area falls 31.9%. The complete rectangular envelope grows approximately 15% for either depth. Closing the perimeter consumes space and adds material. The earlier packages remain archived separately in the checkout.

## Parts for one fit article

| Part | Wing | Rudder |
|---|---|---|
| Native assembly | [SolidCraft](S1-Wing.sc) | [SolidCraft](S1-Rudder.sc) |
| Exchange assembly | [STEP](S1-Wing.step) | [STEP](S1-Rudder.step) |
| Printed motor housing | [Wing tub](S1D-Wing-Tub.stl) | [Rudder tub](S1D-Rudder-Tub.stl) |
| Gear bay allowance | 18 | 14 |
| Bearing centers from PCB face | 10 and 51 | 10 and 47 |

Both use the [front bridge](S1D-Bridge.stl), [rear lid](S1D-Lid.stl), and a cut gasket ([DXF](S1D-Gasket.dxf), [A4 template](S1D-Gasket.pdf)). The [board blank](S1D-FitBlank.stl) substitutes for the PCB only during fitting. It omits component bodies, wires and solder. Use mm and one copy of each shared part per unit. The gasket in CAD shows the compressed shape. Cut the trial seal from 0.8 mm compliant closed-cell sheet. Verify the 100 mm scale before marking.

Prefer a support-free powder process for the tub, or validate print orientation and removable supports before using extrusion. The motor deck separates two opposing cavities. Clear powder and support material from the keyed cable openings, pilot holes and thin shoulders. Print the lid flat face down and the bridge with its pocket open upward, checking screw recesses for support. Printed polymer porosity, creep and surface finish require evaluation. Check the 60 × 40 outside dimensions, 51 × 31 recess and flatness of all three seats. Finish bearing fits and threads for the actual material. No shrinkage allowance is built in.

## Fit sequence

1. Set XY zero at board center looking at the populated face, +Y up. Positive Z runs into the gearbox from the component surface. Check the [reference motor](https://www.dfrobot.com/product-3005.html) against the actual samples. The Ø34.5 × 19.5 envelope at X −10.5 has only 0.75 radial clearance at the nearest wall and bearing boss. Confirm rotating sweep, thread depth, available leads and rear encoder projection. The four Ø2.6 holes on a Ø24 bolt circle at 45° and Ø4.8 × 2 head pockets are trial features. Install the motor from the front and fasten through the electronics cavity before S1 goes in.
2. Fit two 8 × 16 × 5 bearings, the shaft and axial stops. Confirm outer-race retention, shaft endplay and the 0.05 nominal axial separation between the rear stop and magnet pocket end. The front bridge uses four recessed M2.5 screws with Ø2.05 × 8 pilots. Trial M2.5 × 10 socket screws leave about 6.2 mm nominal engagement. Check head fit and avoid bottoming. Sample the housing under load before relying on it. Gear teeth, intermediate supports, ratios, the final spindle coupling and a rotary seal have not been designed.
3. Pass supply leads through the left wall at Y +9 and host leads through the right wall at Y −7. Each 8 × 3 throat opens to a 10 × 4 key over 1.9 mm length. Dry-fit the jacket or conductors first. Fill around the jacket and through the key with compatible flexible potting compound, add an external bend-relief fillet and support the harness while curing. The cured key takes cable pull. Provide service slack so the board can lift out. Seal the 6 × 4.5 motor loom opening separately. Keep potting away from the seal land, bearings, rotating parts and board. Check wire pull and leakage on a sacrificial sample.
4. Trial the blank. Seat A (−22.85, +1.70) is flat with a Ø2.00 board hole. Seat B (+22.30, +10.60) locates through Ø2.45. Seat C (+16.80, −8.20) relieves through Ø2.60. B and C have Ø2.30 × 1 shoulders. Check the 0.15 diametral allowance at B and finish to fit before applying clamp force. Three low-profile M1.6 × 5 screws into Ø1.25 pilots are provisional. Keep heads within Ø3.2 × 1.05. Check pilot tapping and shoulder strength on a coupon. The heads clear the flat lid interior by 0.65. Verify assembled alignment without forcing the board.
5. With motor power isolated, fit S1, service SWD and verify the encoder. Check C21 at seat A. The closest nominal footprint boundary is 0.225 mm away from that seat. The lid inner surface is 1.7 below the PCB rear, reduced to 1.1 at three reinforcing ribs. Trim protruding wire tails and check absence of lid contact with witness film.
6. Install the rear seal over the six Ø3.4 hard stops. Use six flush 90° M2 × 6 screws in the Ø1.6 blind pilots, checking head dimensions and engagement first. Tighten evenly just to the stops. At the saved 0.6 stop height the 0.8 sheet compresses by 25% nominal. Check continuous compression around the narrow lands, especially beside the stop holes. Test for leakage with dummy electronics before powered operation. The front bridge, shaft and motor fasteners remain possible ingress paths. No ingress rating or thermal qualification is claimed.

## Output metrology

Use an Ø8 nonmagnetic spindle with a Ø6.10 × 2.10 blind pocket in its rear end. Center and bond an Ø6 × 2.5 diametrically magnetized cylinder so it projects 0.40. Verify bond retention and magnetic properties with the actual bearings and shaft. The magnet face is at Z 2.95 above U8's assumed 1.75 package envelope. The [manufacturer guide](https://look.ams-osram.com/m/b03a90ea3dea434a/original/AS5600L_UG000345_2-00.pdf#page=6) illustrates 0.5–2 mm. Aim for 1.20 and screen ±0.40 total axial variation including package, board bow, adhesive, bearing play and seating. Set the physical gap at assembly. The CAD gap parameter moves the pocket end and magnet for sensitivity checks.

Rotate the unpowered drive by hand with logic enabled. Log raw angle, magnetic field status and reference angle over a complete revolution. Repeat after remounting the cover, at both axial limits, and under motor current once drive protection is proven. Check for eccentricity, wrap errors and field distortion. No alignment accuracy or waterproofing has been demonstrated.

## Verification scope

SolidCraft checked the two 20-body assemblies with their respective bay depths. Calculated solid volumes and enclosing boxes matched. No body pairs were reported overlapping or unchecked. The 0.5 and 0.8 stop-height trials also cleared in the wing assembly. The modeled stops change with seal thickness in those trials. They do not simulate elastomer compression. The model includes the board, U8, selected package envelopes, board screw heads and motor envelope. Printed fits, wire paths, seal compliance, bearing preload and full component heights still require a physical article. Both fine tub mesh exports reported face point limits while achieving the requested 25° angle. All five STL files independently passed single-solid and watertight mesh checks. That test concerns mesh topology only.

The [S1 D.3 board](S1/README.md) has 308 checked pads and no unrouted connections. The new rear brake components are absent from the solid assembly study. Q1 and U9 sit between the wall and the first rib at board X −17.3 mm. Confirm soldered height, the resistor bank near the rib, hot surface clearance and seal compression before closing the lid. Keep powered motion inhibited until the electrical and thermal checks pass.
