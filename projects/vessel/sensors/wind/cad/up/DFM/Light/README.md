# W1G • glass post and lighter blend

[Assembled STEP](Glass.step) · [SolidCraft](Glass.sc) · [Cap STEP](Cap.step) · [Calculation and slicing record](Study.json)

For the first lightweight head, use [Core](Core.3mf), [Tip](Tip.3mf) and [Cap](Cap.3mf) with the **unchanged** deck, plug, ring, reflector, electronics and gauges from the [stock tube build](../README.md). The 22.2 mm main spar is unchanged. This substitution applies only to the small reflector post. The steel build remains the comparison article.

![Section showing an orange rod seated inside a red bonded cap above the teal reflector](Joint.png)

## Cut stock and capture the reflector

Order solid 4 mm pultruded fiberglass. [Jones Airfoils](https://jonesairfoils.com/products/fiberglass-rods) lists a 4 mm × 1 m option with a page price of $4.99. Check the variant price and availability. [BenchCraft BCT5052-006](https://motionrc.com/products/benchcraft-4mm-solid-fiberglass-rod-1-meter-bct5052-006) listed $4.19 per metre but showed out of stock. Ten 94 mm blanks leave 60 mm for kerfs and trimming. Allow about $0.50 per blank at the first price before shipping if all ten are usable. A bending sample will consume some of that yield. No steel quote is assumed.

1. Measure both axes along the rod, weigh a known length and roll it on glass. Reject bowed or frayed stock. Dry-fit the coupon, hub, guide and socket. Nominal radial epoxy clearance is 0.10 and PCB clearance is 0.60. Keep the 4 mm diameter through the full length. Control glass dust when cutting and finishing. Cut square to 94.0 ±0.1 mm. Use the same surface preparation trials and G/flex 650 as the [assembly guide](../README.md). Seal cut fibres with the joint adhesive.
2. Print the cap closed end down. The cap is Ø7.6 × 5.8, bore Ø4.2 × 4.9 blind and roof 0.9. Check bore depth with a stop. Reject split walls or a loose fit. The shank projects 4.7 above the 8 mm hub land with 0.2 nominal end relief. Mark 4.7 from the rod end, wet both surfaces lightly and seat the cap to the mark with a slow twist. Let air and excess epoxy escape through the annulus. The side gap holds about 0.006 mL and the end relief another 0.003 mL. Wipe the bearing face clean. Cure and check engagement before bonding into the reflector from above.
3. Bond the full 6.8 hub bore with the cap bearing squarely on the land. Leave the 29 mm flat face datum and 33 mm lower engagement unchanged. Follow steps 7 and 8 of the stock build. The extra 4.6 mm of height above the old button adds about 35 mm² to the level projected area. Recheck wake, impact and snagging.

The cap is a **bonded stop**. Its adhesive transfers uplift over about 59 mm² of shank. The hub bond is still essential. A common preparation defect could defeat both joints. Never count the cap as an independent mechanical lock. Before committing a head, bond spare caps to offcuts. Load the shoulder axially through a washer that clears the shank. Record pull-off force, failure location and slip after wet and thermal cycling. Check the hub separately. No allowable retention load has been established.

## How much does it move?

The screen uses [RBJ typical unidirectional glass properties](https://rbjplastics.com/images/Typical%20Properties%20of%20GRP%20unidirectional%20rods.pdf) of 30 GPa in bending and [24 g/m for the 4 mm rod](https://rbjplastics.com/standard-profiles/glass-fibre-solid-rod.html). Those are proxies for retail stock. The [316L comparison](https://www.azom.com/article.aspx?ArticleID=2868) uses 193 GPa and 8 g/cm³. Equal bending stiffness in glass alone would require about 6.37 mm diameter, larger than the board opening.

For a 1 N lateral bench pull at the **reflecting face height**, fix the rod at the insert top 20.5 below the deck datum. Represent the deck by lateral restraint at face level with free rotation. The 100 N/mm spring is an illustrative intermediate case. The force is a comparison load. There is no measured design gust or impact load in this screen.

| Rod and guide | Centre travel (mm) | Tilt (mrad) | Gap change at one 28 mm rim (mm) |
|---|---:|---:|---:|
| Steel, rigid guide | 0.005 | 0.235 | 0.0066 |
| Glass, rigid guide | 0.033 | 1.510 | 0.0423 |
| Glass, 100 N/mm guide | 0.075 | 2.497 | 0.0699 |
| Glass, lost guide | 0.107 | 3.250 | 0.0910 |
| Glass, 20 GPa sensitivity case, rigid guide | 0.049 | 2.265 | 0.0634 |

The difference between opposite edges is twice the rim value. A rigid guide reacts at 3.12 times the applied load. Initial tilt, hub and reflector bending, bond creep, root movement and vibration are additional uncertainties. The ±0.10 assembly target is a setup tolerance. It does not establish permissible wind error.

First check a long offcut over a 200 mm simple span. A 100 g centre mass should add about 0.43 mm sag at 30 GPa. Measure unloaded and loaded in two orientations. On the assembled head pull at the hub in both axes at 0.25, 0.5 and 1 N. Support the spar and measure both gaps relative to the deck at each step. Record the zero after unloading, inspect the three bonds and compare timing while loaded. Repeat wet. A moving deck, residual shift, PCB contact or cap slip warrants investigation before wind testing.

## Where the grams went

| P1S blend | Walls | Top and bottom layers each | Gyroid | Core + tip (g) | Printed parts and post (g) |
|---|---:|---:|---:|---:|---:|
| Existing steel version | 4 | 6 | 15% | 91.56 | 118.41 |
| Glass trial | 3 | 4 | 7% | 61.28 | 81.17 |
| Thin glass comparison | 2 | 3 | 5% | 44.12 | 64.01 |

The 94 mm glass rod and printed cap combine to 2.45 g against 9.41 g for steel. The balanced print saves another 30.28 g, about $0.90 in ASA at $30/kg. The subtotal covers both blend pieces, plug, deck, ring, reflector, post and applicable cap. Excludes the continuous spar, adhesive, harness, PCB, sensors, consumables and tools. These estimates sum moving model extrusion in the P1S toolpaths at 1.05 g/cm³, excluding brim and custom priming. Weigh the cleaned parts before bonding.

I would start with three walls because the pocket and spar interface rely on the printed skins. Inspect the first upper skin over sparse fill, seam, pocket, and the bond around the spar. Reject sag, light leaks, crushed skins or joint peel. Check the actual bending and water ingress before considering the two-wall comparison. Reducing small-part infill from 85% to 35% saves 0.97 g in the deck, 0.35 g in the reflector and essentially nothing in the plug. Keep the guide, mirror and insert dense during stiffness tests.

The native assembly checked 33 candidate pairs with no detected interference. All three selected projects were independently sliced as P1S Standard 0.4 mm ASA without supports. Studio logged the same nozzle metadata warning as the stock trial. The exported paths confirmed the intended nozzle. To regenerate after the [stock projects](../README.md), run `uv run python -m projects.vessel.sensors.wind.analysis.up.light`. The other recipes remain comparison outputs under build.

