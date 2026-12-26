# FlowStand • P1S PLA plate guide

Open [FlowStand-P1S-PLA-Light.3mf](FlowStand-P1S-PLA-Light.3mf) as a project. Use a 0.4 mm standard nozzle, textured PEI plate and Generic PLA. The project uses 0.28 mm draft layers and 0.20 mm on fit parts with individual object overrides. Leave the saved orientations and settings in place. The single-part PETG files are separate alternatives.

**Start with plates 1, 3 and 6 for still air (206 g / 9 h 59 min).** Keep the saved positions. Print by layer. Use the two frames on the ends of the 400 mm cardboard lane, thin rail down. Tape card caps over both. Fit the shared beam, W1F wheel or Mini wheel and stem as shown in [Roof.pdf](Roof.pdf). Keep the four backing blocks from 1 for later. Check insert grip, tab flex, capture and secondary slings before suspending a sensor.

**Add only what you need**

- For open-inlet checks with an existing independently guarded air source, reuse the buffer design and print 6 again for its entrance. Add 7 for the 94 mm low-speed spacer. This route totals 282 g / 13 h 0 min without the custom fan. If the second 6 is already printed, the frame on 2 is a spare. Air speed and uniformity with another source require measurement.
- Add 5 to compare the integrated grid with the open inlet. The grid is 22 mm deep instead of 36 mm, still on 16 mm centres. Expect different straightening and pressure loss. Compare them at the same measured speed. The original [compact project](FlowStand-P1S-PLA-Compact.3mf) retains the deeper option.
- For the complete unpowered assembly add 2, 4, 5, 7 and 8 to the still-air plates, then exactly one of 9–11 for the measured motor pattern. Skip 5 to bring the full open-inlet build to 769 g / 35 h 44 min with 9.

**What changed from the [original assembly guide](Workshop.pdf)**

The grilles now grow directly into the sleeves. Bed faces point out. No separate 05 grilles, grille screws or grille-end inserts. Use only the four insert pilots at the bridge end of each shell. The long front shell uses the diagonal bridge holes and the short rear shell the cardinal holes. The entire shell comes off for access. Dry-fit the driver through the opposite side before inserting hardware. Check the narrower front rim seals around the 174 mm opening. Keep the original four 13 blocks, both 16 brackets and independent restraint. Leave the prop off.

The 0.76 mm spreader face has three layers. Keep the two raised ribs, 40 mm ports and 94 mm spacer clear of tape. Side guides are interrupted to save material. Tape all seams. The brackets use four walls and 20% fill, and the bridge retains six walls and 40%. The wider 0.53 mm shell lines apply only to 06 and 07. Check for open seams, curled tabs, loose ribs and sag at the bracket holes.

To reproduce the light meshes run `python -m projects.test_equipment.flow_stand.analysis.stand_light` with the stand CAD dependencies before rebuilding the project.

Plates 1–9 with both inlets, both heads and the 16 × 16 bridge total **884 g and 42 h 0 min** before retries. Allow about 116 g for loading, purge and retries on a fresh 1 kg spool. Do not print all three motor plates.

**Fan parts are for unpowered fit checks in PLA.** Motor heat, retention under vibration, clamp creep and impact resistance have not been tested. Keep the propeller off for fitting. The printed grilles provide no demonstrated blade containment. See [fan precautions](README.md#assemble-the-cassette-on-a-rigid-fixture).

| Plate | Name | Contents | PLA g | Estimate |
|---|---|---|---:|---:|
| 1 | Fit and beam | 21-frame, 15-roof-beam, 01-coupon, 18-tripod, 13-backing x4 | 93.21 | 5h 2m 9s |
| 2 | Front and buffer | 21-frame, 06-front | 176.78 | 8h 32m 35s |
| 3 | Wheels and shims | 14-roof-wheel, 17-mini-wheel, 19-shim-1, 19-shim-2, 19-shim-4, 19-shim-8 | 86.99 | 3h 44m 17s |
| 4 | Both clamps | 16-near, 16-far | 156.07 | 6h 46m 55s |
| 5 | Inlet A - grid | 22-grid | 115.93 | 6h 15m 32s |
| 6 | Inlet B - open | 21-frame | 26.07 | 1h 12m 48s |
| 7 | Low speed | 20-spreader | 49.76 | 1h 48m 21s |
| 8 | Rear with grille | 07-rear | 90.84 | 4h 43m 59s |
| 9 | Pick one 16x16 | 08-motor-16x16 | 88.83 | 3h 53m 53s |
| 10 | Pick one 16x19 | 08-motor-16x19 | 88.84 | 3h 54m 1s |
| 11 | Pick one 19x19 | 08-motor-19x19 | 88.84 | 3h 53m 57s |

Bambu Studio proof-sliced every plate. Inspect Preview before printing, especially first-layer brims, grid walls and bracket roofs. The CLI logged nozzle-volume diagnostics. Proof headers reported a Standard nozzle. The bounds and sampled honeycomb checks cannot verify every extrusion or physical strength.

Project SHA-256 `8c65b89f3498c65c66cd8fb18ad724480be23af2033a9cf3bdafdf01ea1e6301`. Regenerate from the repository root with `python -m projects.test_equipment.flow_stand.analysis.stand_pla --light` using the existing P1S profiles and local Bambu Studio.
