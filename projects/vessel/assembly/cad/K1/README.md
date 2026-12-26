# K1 • A sealed keel with a transferable ballast shoe

**SC-01 · 17 December 2026 · Workshop design study**

[SysML configuration](../../../../../models/science/keels.sysml) · [CAD measurements, mass and hydrostatics](comparison.json) · [Planned physical tests](../../../../../docs/validation-plan.md#can-i-transfer-the-ballast)

![Separate hull, two sets of gold keys, blue keel, orange ballast shoe and green instrument tail](../../../../../docs/figures/k1-apart.png)

**Carry K1 forward for a joint trial.** It allows the hull, keel and ballast to travel separately. The same sealed shoe fits a second keel. The estimate misses the provisional 400 g target by 189 g. K0 remains the lighter reference. The steel-coloured and orange components in the models are envelopes for design and inspection. No print release, proof load or watertightness claim follows from a closed CAD solid.

## What separates?

| Configuration | SolidCraft | Exchange | Scope |
| --- | --- | --- | --- |
| K0 | [Integral](K0.sc) | [STEP](K0.step) | Permanent hull and blade meeting at the shoulder, captive internal ballast, removable aft lab. The two displacement bodies represent a bonded exterior. |
| K1 | [Modular](K1.sc) | [STEP](K1.step) | Closed hull, sealed blade, transferable closed shoe, removable lab, hollow keys and pin shafts. |
| K1 frame | [Joint detail](K1-frame.sc) | [STEP](K1-frame.step) | Dense insert, blind cups, transverse sleeves, pins, keys, frame ties and instrument. |
| K1 with C1 | [Chassis fit](K1-C1.sc) | [STEP](K1-C1.step) | 95 bodies including the partitioned end cells, direct-drive frame, mast faces, bond lines and keel joints. The [installed vessel](../../candidates/reference/cad/README.md) adds the [hollow shell](Skin.sc), removable lane covers, power and sensors. See the [installed damage cases](../../candidates/reference/cad/Service-checks.json) for the current mass and boundaries. |
| K2 | [Second blade](K2.sc) | [STEP](K2.step) | Wider middle sections with unchanged interfaces and the same shoe. Interchange check only. |

Open each assembly on its own. The external bodies are filled displacement envelopes. The internal view replaces those solids so the load hardware and ballast can be inspected. All five native assemblies have fully constrained sections, zero reported volumetric clashes and positive closed bodies after STEP import. Changing Kpin by 5% changed shaft area as expected in both split assemblies. The nominal K2 widening follows a squared sine with 6 mm amplitude at the intermediate loft stations. Both mating planes retain their H1 profiles. Use the existing shoe and keys with either blade. K2 still needs its own sleeve ends, weight and hydrodynamic checks.

![Webs and ring-shaped sockets above the transferable dense ballast with the four shafts removed](../../../../../docs/figures/k1-frame.png)

## Boundaries and load path

Coordinates in mm, x forward, y port, z up. The hull closes across the shoulder at z −105. A separate blade runs to −335. The sealed 130 mm shoe runs to −465. Keep the blade and shoe independently watertight with both sets of pins out. The free-flooding sockets need closed backs and continuous bonded cross tubes. A missing pin cover must never create an ingress path. The 1.5 mm closure skins are mass assumptions on the mating faces. Detail their scarf joints, cutbacks around the socket mouths and backing before tooling.

| Pair | x stations | Engagement | Pin centre z | Nominal withdrawal |
| --- | --- | ---: | ---: | ---: |
| Hull keys down into blade | −155, +45 | 64 | −137 | 90 |
| Shoe keys up into blade | −175, −80 | 36 | −317 | 90 |

The hollow 28 × 30 keys have 2 mm walls. The blind receivers allow 0.4 mm on each side and at the end. Each 6 mm pin crosses a 6.4 mm bore inside a 10 mm sleeve. Keep the pins with the blade. The CAD reserves 5 mm at each nominal end for access and covers. Design a captive head and independently locked opposite end, corrosion isolation and flush plugs before loading. A 0.2 mm radial bore allowance is smaller than the key clearance. Locate from hard seats, align or match-bush the sleeves and gauge under load. Avoid relying on interchangeable printed holes.

Glass the root backing into the two transverse floors. Tie the two upper socket walls into continuous blade shear webs leading to the lower sockets. Spread the shoe loads around the encapsulated insert. Only the short upper ties, cups and keys are drawn. The continuous internal reinforcement, pin locking, laminate, filler and end details are open. No credit for friction, the removable tail or cosmetic covers. The 8 kg insert at the trial density of 7,800 kg/m³ measures 7.9999 kg in CAD. Its centre is at x −115.8, z −395.9. The 6 mm end clearances and 7.6 mm minimum sampled lateral stock are preliminary axis checks. Survey cured thickness, restraint, movement and the centre of the complete weighted shoe.

At the same 3 g lateral ballast-only sensitivity as [F1](../F1/README.md#should-the-whole-keel-come-off), shear is 235 N at both joints. The lever changes at each split. Assume equal shares between the two keys and contact in 10 mm bands at both ends of each engagement. For each key take half the force couple from the moment, then add one quarter of the total direct shear at its higher-loaded band. One key taking all the load doubles these estimates.

| Joint | Bending | Band spacing | High reaction per key | Mean bearing demand |
| --- | ---: | ---: | ---: | ---: |
| Root | 68.5 N·m | 54 mm | 693 N | 2.47 MPa |
| Shoe | 14.3 N·m | 26 mm | 334 N | 1.19 MPa |

These are sensitivity loads. Determine actual contact, play, pin bending and sharing, local crushing, fatigue, grounding, torsion, lifting and slam cases separately. The insert centre is 15.9 mm higher than the original distributed fill. The smaller root moment reflects this change.

## Exchange in the workshop

1. Cradle the hull and separately support the blade and weighted shoe. Isolate lab power and disconnect the dry pigtail. Withdraw the lab aft and inspect the header. Lab-only service stops here with both structural joints locked.
2. For a keel change, remove covers and unlock the two lower pins. Lower the supported shoe clear of its keys. Check shoe identity and seals. Remove the upper pins and lower the blade. Leave all three pressure boundaries closed.
3. Gauge both replacement interfaces and inspect the cross tubes. Lock the replacement blade first and then refit the same shoe. Verify full engagement of both pairs independently before releasing the supports. Restore the smooth contour and test each boundary.
4. Restore the laboratory or fit a blank. Record the new wet mass, centre, sensor depth and configuration. Repeat commissioning after any interruption. A blank cannot earn an observation. [SC-015 through SC-019](../../../../../models/science/requirements.sysml) cover exchange, identity, weed shedding, service and flooding.

The aft flat at x −235 carries a tapered envelope for the [HAB trial](../F1/README.md#which-installation-deserves-a-prototype). The downward probe has 17 mm above the 140 mm envelope. No cable bend, tail fastener, seal, smooth upper or lower transition or optical clearance is proved. Route the lead outside both structural joints to an isolated hull header. Check the K0 lid termination at this flat before manufacture. The tail and cap seams need a sweep with real weed. Do not use the filled tail solid as printable stock.

## What does the separation cost?

Both cases start with H1 mass and transfer 190 g of the 1 kg lab allowance to the probe centroid. The residual lab remains at its original datum. No F1 hardware is charged or credited. The dry hull mass uses the original finish allowance. Differences in actual tail layup, electrical service and trapped water are unresolved.

| K1 minus K0 | g |
| --- | ---: |
| Two hull-to-blade faces | 227.7 |
| Two blade-to-shoe faces | 106.7 |
| Hollow keys and bridges | 97.7 |
| Socket walls and sleeves | 116.2 |
| Pins | 71.7 |
| Floor ties | 35.9 |
| Provisional backing, bonds, locks and plugs | 80.0 |
| Remove [C1 printed lid and straps](../C1/README.md) once | −146.6 |
| **Net** | **589.3** |

Use 1,700 kg/m³ for the composite proxy and 7,900 kg/m³ for the pins. The cap estimate counts gross plan area twice at each joint. Key, tube, pin and socket volumes come from the internal SolidCraft assembly. C1 mass was lumped, so the lid debit is at the original lumped datum. Charge part masses at their joint centres and the fittings reserve at the root. Weigh actual load spreaders and continuous webs. The 80 g residual is especially uncertain.

To hit 400 g by changing closures alone would require an equivalent solid thickness of 0.65 mm across all four faces. That is a mass calculation only. Compare cored closure panels with local dense bearing lands against the full sheet coupons. Keep the 8 kg insert constant.

## Does independent sealing help?

| Screen | K0 | K1 |
| --- | ---: | ---: |
| Installed mass | 19.986 kg | 20.575 kg |
| Vertical mass centre in H1 frame | −126.3 mm | −123.0 mm |
| Intact 90° moment | 31.84 N·m | 31.82 N·m |
| Main bay flooded, surplus at full immersion | 4.42 L | 6.06 L |
| Flooded upright bow / stern clearance | 31 / 40 mm | 45 / 55 mm |
| Flooded 90° moment | 11.45 N·m | 9.22 N·m |

The split protects volume up to the shoulder, 66 mm higher than the C1 lid. More dry displacement helps flooded freeboard, but its position also changes the restoring arm. With the main bay flooded and the shoe volume excluded K1 still has 3.88 L spare. Losing blade volume instead gives a 0.90 L deficit. Losing both gives a 3.08 L deficit. These remove buoyancy while retaining the installed mass, including the dense core. They represent boundary failures, not physical separation or a prediction of sinking with solid contents.

The [study](../../analysis/keel.py) checks closed mesh volumes against SolidCraft to 0.2%, balances displacement and pitch at fixed roll every 15° in fresh water and credits no wing, pump, exposed key, pin or lab buoyancy. It uses the existing end-space lofts. Keep the actual forward wall at +275. K1 conservatively starts bow credit at +280.1 to avoid overlap with the shoulder. K0 deducts the whole aft laboratory cut from the original lower-cell estimate. Positive restoring arms at sampled intermediate angles cannot establish continuous dynamic recovery. Repeat with measured seals, masses, trapped air, wing retention and fouling.

## Reproduce

After model preparation use a fresh output directory. The viewer embeds local meshes and review controls. Its service slider illustrates a sequence with the locks and wiring released. It does not verify tool access or continuous motion.

```sh
uv run python -m tools.boat_analysis.geometry.keel build/analysis/SC-01/K1
uv run python -m projects.vessel.assembly.analysis.keel build/analysis/SC-01/K1
uv run python -m projects.vessel.assembly.analysis.keel_view build/analysis/SC-01/K1
```

[Generator](../../../../../tools/boat_analysis/geometry/keel.py) · [Tests](../../tests/test_keel.py) · [Next checks](../../../../../docs/validation-plan.md#can-i-transfer-the-ballast)
