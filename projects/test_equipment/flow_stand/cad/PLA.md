# FlowStand • P1S PLA plate guide

Open [FlowStand-P1S-PLA.3mf](FlowStand-P1S-PLA.3mf) as a project. Use a 0.4 mm standard nozzle, textured PEI plate and Generic PLA. The project uses 0.20 mm layers with individual object overrides. Leave the saved orientations and settings in place. The single-part PETG files are separate alternatives.

**Start with 1 and 2.** Check the insert fit, flatness and cardboard guides. Plate 3 includes the shared beam. Plate 4 adds the Calypso Mini and all shim sizes. Fit only the shims needed. See [Roof.pdf](Roof.pdf) for assembly and retention.

**Select plates individually.** Use 5 for the integrated grid or 6 for an open mouth. Print both for comparisons. Keep 2 on the lane exit and 7 at the buffer. Add 8 with the 94 mm spacer for low speed. Plates 9 and 10 are both required for the fan assembly. Measure the motor hole spacing and print exactly one of 15–17.

Plates 1–15 with both inlets, both heads and the 16 × 16 bridge total **1148 g and 69 h 10 min** before retries. Have a second spool available.

**Fan parts are for unpowered fit checks in PLA.** Motor heat, retention under vibration, clamp creep and impact resistance have not been tested. Keep the propeller off for fitting. The printed grilles provide no demonstrated blade containment. See [fan precautions](README.md#assemble-the-cassette-on-a-rigid-fixture).

| Plate | Name | Contents | PLA g | Estimate |
|---|---|---|---:|---:|
| 1 | Fit first | 01-coupon, 13-backing x4 | 17.58 | 1h 14m 25s |
| 2 | Lane exit | 21-frame | 33.37 | 1h 55m 41s |
| 3 | W1F and beam | 14-roof-wheel, 15-roof-beam | 85.98 | 3h 50m 5s |
| 4 | Mini and shims | 17-mini-wheel, 18-tripod, 19-shim-1, 19-shim-2, 19-shim-4, 19-shim-8 | 81.29 | 3h 49m 39s |
| 5 | Inlet A - grid | 22-grid | 186.94 | 13h 42m 41s |
| 6 | Inlet B - open | 21-frame | 33.37 | 1h 55m 41s |
| 7 | Buffer entry | 21-frame | 33.37 | 1h 55m 41s |
| 8 | Low speed | 20-spreader | 76.31 | 2h 57m 47s |
| 9 | Front guard | 05-grille | 58.89 | 4h 9m 23s |
| 10 | Rear guard | 05-grille | 58.89 | 4h 9m 23s |
| 11 | Fan inlet | 06-inlet | 112.09 | 8h 22m 17s |
| 12 | Fan outlet | 07-outlet | 50.83 | 3h 46m 59s |
| 13 | Near clamp | 16-near | 115.20 | 6h 43m 14s |
| 14 | Far clamp | 16-far | 115.19 | 6h 43m 19s |
| 15 | Pick one 16x16 | 08-motor-16x16 | 88.83 | 3h 53m 52s |
| 16 | Pick one 16x19 | 08-motor-16x19 | 88.84 | 3h 54m 1s |
| 17 | Pick one 19x19 | 08-motor-19x19 | 88.84 | 3h 53m 57s |

Bambu Studio proof-sliced every plate. Inspect Preview before printing, especially first-layer brims, grid walls and bracket roofs. The CLI logged nozzle-volume and ZFiller diagnostics. Proof headers reported a Standard nozzle. The bounds and sampled honeycomb checks cannot verify every extrusion or physical strength.

Project SHA-256 `597bf720a3e67b992195b3bf83a2e600d64d707c63fdac9168e66099bddc4ac4`. Regenerate from the repository root with `python -m projects.test_equipment.flow_stand.analysis.stand_pla` using the existing P1S profiles and local Bambu Studio.
