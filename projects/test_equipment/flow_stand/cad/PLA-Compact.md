# FlowStand • P1S PLA plate guide

Open [FlowStand-P1S-PLA-Compact.3mf](FlowStand-P1S-PLA-Compact.3mf) as a project. Use a 0.4 mm standard nozzle, textured PEI plate and Generic PLA. The project uses 0.20 mm layers with individual object overrides. Leave the saved orientations and settings in place. The single-part PETG files are separate alternatives.

**Compact layout • 12 plates, 10 runs for both inlets.** Keep the saved positions and print by layer. Auto-arrange can pull the nested parts out of the frames. Allow the plate to cool before lifting the separate pieces.

1. Print 1 first. Check the coupon, four blocks and frame fit. Use this frame at the lane exit. Keep the beam for both heads and the tripod stem for the Mini.
2. Use the frame on 2 at the buffer entrance. The W1F wheel sits inside the fan inlet sleeve. Plate 3 puts the Mini wheel inside the outlet sleeve with shims in the corners. Fit only the shims needed. See [Roof.pdf](Roof.pdf).
3. Print both brackets together on 4. Choose 5 for the integrated inlet or 6 for the open inlet. Print both for comparison. For low speed use 7 with the 94 mm spacer.
4. Include both guards on 8 and 9. Measure the motor and print exactly one of 10, 11 or 12 to match its bolt pattern.

Plates 1–10 with both inlets, both heads and the 16 × 16 bridge total **1148 g and 69 h 6 min** before retries. Have a second spool available.

**Fan parts are for unpowered fit checks in PLA.** Motor heat, retention under vibration, clamp creep and impact resistance have not been tested. Keep the propeller off for fitting. The printed grilles provide no demonstrated blade containment. See [fan precautions](README.md#assemble-the-cassette-on-a-rigid-fixture).

| Plate | Name | Contents | PLA g | Estimate |
|---|---|---|---:|---:|
| 1 | Fit and beam | 21-frame, 15-roof-beam, 01-coupon, 18-tripod, 13-backing x4 | 112.39 | 6h 23m 8s |
| 2 | W1F and inlet | 21-frame, 06-inlet, 14-roof-wheel | 198.69 | 12h 36m 46s |
| 3 | Mini and outlet | 07-outlet, 17-mini-wheel, 19-shim-1, 19-shim-2, 19-shim-4, 19-shim-8 | 103.28 | 5h 51m 15s |
| 4 | Both clamps | 16-near, 16-far | 230.32 | 13h 25m 30s |
| 5 | Inlet A - grid | 22-grid | 186.94 | 13h 42m 41s |
| 6 | Inlet B - open | 21-frame | 33.37 | 1h 55m 41s |
| 7 | Low speed | 20-spreader | 76.31 | 2h 57m 47s |
| 8 | Front guard | 05-grille | 58.89 | 4h 9m 42s |
| 9 | Rear guard | 05-grille | 58.89 | 4h 9m 47s |
| 10 | Pick one 16x16 | 08-motor-16x16 | 88.83 | 3h 53m 52s |
| 11 | Pick one 16x19 | 08-motor-16x19 | 88.84 | 3h 54m 1s |
| 12 | Pick one 19x19 | 08-motor-19x19 | 88.84 | 3h 53m 57s |

Bambu Studio proof-sliced every plate. Inspect Preview before printing, especially first-layer brims, grid walls and bracket roofs. The CLI logged nozzle-volume and ZFiller diagnostics. Proof headers reported a Standard nozzle. The bounds and sampled honeycomb checks cannot verify every extrusion or physical strength.

Project SHA-256 `073886167be91aa2872b4bbc4f926af4ca0d5e3033ac84bbd141cf80e817acc0`. Regenerate from the repository root with `python -m projects.test_equipment.flow_stand.analysis.stand_pla --compact` using the existing P1S profiles and local Bambu Studio.
