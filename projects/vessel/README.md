# Science vessel

## Which complete boat?

| Configuration | Use it for | Limits |
| --- | --- | --- |
| [Compact](assembly/candidates/compact/README.md) | New hull packaging, recessed rudder, common drive cartridges and [matched steering trials](../../studies/steering/moments.md) | Apply SC-038 to every new boat. The swept length with tolerances, beam, rig, solar and access remain open. |
| [Reference](assembly/candidates/reference/cad/README.md) | Existing 1.32 m CAD, inertia, service checks and loading comparisons | Too long for a new SC-01 vessel. The 960 and 720 mm wing kits share the same installation. |

The [assembly analysis](assembly/analysis/README.md) integrates the [H1 hull](assembly/cad/H1), [C1 chassis](assembly/cad/C1), [F1 fairing](assembly/cad/F1), [K1 keel](assembly/cad/K1) and [deck solar](assembly/cad/PV2). The [PV1](assembly/cad/PV1) comparison still supplies a control for the solar study. Raw dimensions and fit checks belong with the parts. The [system contracts](../../models/science/requirements.sysml) define what the installation has to accomplish.

## Which subsystem?

| Subsystem | Design and analysis | Embedded target |
| --- | --- | --- |
| Controller | [Bench entry point](avionics/controller/bench), [integration checks](assembly/tests) | [VC1](avionics/controller/firmware/README.md) |
| Wing and helm | [S1 matched drawings](actuation/servo/cad/README.md), [drive analysis](actuation/servo/analysis), [tests](actuation/servo/tests) | [S1](actuation/servo/firmware/README.md) |
| Mast | [M1 structures](rig/mast/cad/README.md), [thin sheet](rig/mast/cad/light/README.md), [geometry](rig/mast/analysis) | Receiver and wind node below |
| Vessel traffic | [N1](sensors/ais/cad/n1/README.md), [dual-channel benchmark](sensors/ais/cad/dual), [analysis](sensors/ais/analysis/README.md) | [N1](sensors/ais/firmware/README.md) |
| Apparent wind | [Up and down installations](sensors/wind/analysis/README.md) | [Shared firmware](sensors/wind/firmware/README.md) |
| Power | [PD1 board](power/distribution/cad), [conversion and population studies](power/distribution/analysis/README.md), [PS1 bench](power/supervisor/cad/README.md) | [PS1 safety contracts](power/supervisor/tests) and [boot service](../../libraries/boot/README.md) |

## Candidate or revision?

Use sibling candidate folders for configurations still compared on the same engineering question. Keep interchangeable kits, board population options and software parameters with the common design. Describe which differences are controlled. A test fixture, a measured physical article and a design proposal have different evidence.

Edit pre-manufacturing work in place. Git holds earlier iterations. Once a particular article is built, tag the source and retain the actual bill of materials, assembly deviations, firmware and test identifiers with that article. Never reinterpret an old measurement as evidence for a modified design.
