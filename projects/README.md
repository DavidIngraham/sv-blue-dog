# Blue Dog projects

Start with the hardware you are building or the experiment you are running.
Run commands from the repository root unless a guide changes directory.
A board release, a simulation and a physical test record each answer different questions.

| Project | Design and fabrication | Analysis and test | Source |
| --- | --- | --- | --- |
| H1 survey vessel | [Current SC-01 assembly, parts and integration](hull/cad/SC01/README.md), [H1 hull](hull/cad/H1/README.md), [C1 chassis](hull/cad/C1/README.md), [F1 fairing](hull/cad/F1/README.md), [K1 keel](hull/cad/K1/README.md) | [Hydrostatics, solar and mission studies](hull/analysis/README.md), [tests](hull/tests) | [Lab assembly](hull/analysis/studio.py), [twin coverage](hull/analysis/twin.py) |
| Sailing simulator and controls | [Architecture studies](sailing/architecture) | [Experiments](sailing/analysis), [Rust and Python tests](sailing/tests) | [Rust core](sailing/README.md), [browser](sailing/replay) |
| AIS receiver | [Antennas and receivers](ais/cad/README.md), [N1](ais/cad/node/README.md) | [RF studies](ais/analysis/README.md), [bench](ais/analysis/bench.md) | [N1 firmware and host tests](ais/firmware/README.md) |
| Ultrasonic wind sensor | [W1 through W1F](wind/cad), [W1F board](wind/cad/W1F/README.md) | [Transducer and electronics studies](wind/analysis/README.md), [Rev F](wind/analysis/rev_f/README.md) | [W1F firmware and tests](wind/firmware/README.md) |
| Flow stand | [Workshop and fixture](flow_stand/cad/README.md) | [Airflow](flow_stand/cad/Airflow.md), [geometry and flow calculations](flow_stand/analysis) | [ESP32 controller and panel](flow_stand/firmware/README.md) |
| S1 servo | [Actuator assemblies](servo/cad/README.md), [board](servo/cad/S1/README.md) | [Routing and electrical analysis](servo/analysis), [electrical contract](servo/tests), [shared PD1 power study](power_distribution/analysis) | [Motor control and host test](servo/firmware/README.md) |
| PD1 power distribution | [Board and assembly](power_distribution/cad) | [Power, converter and layout studies](power_distribution/analysis/README.md) | [Board generator](power_distribution/analysis/board.py) |
| PS1 power supervisor | [Schematic and parts](power_supervisor/cad/README.md) | [Supervisor tests](power_supervisor/tests) | [Model contracts](../models) |
| SWD programming jig | [Probe and adapters](swd/cad/SWD.md) | [Mesh and pad checks](swd/analysis/check.py) | [Common footprint](../libraries/kicad/BlueDog.pretty/SWD_Pogo_6.kicad_mod) |
| Earlier boat assembly | [SolidWorks assembly, companion parts and print trials](boat_assembly/cad) | Keep the original assembly and its referenced parts together. | |

## Where new work goes

Name each project for its domain in lowercase with underscores between words.
Keep part numbers and revisions inside that domain, as in `hull/cad/H1`
and `servo/cad/S1`. Put editable
designs and their release files under `cad/`, calculations and supporting
inputs under `analysis/`, embedded code under `firmware/` and project checks
under `tests/`. Keep board revisions with their own fabrication outputs.
The simulator is a Cargo package so its source stays in `src/`.

A fixture with its own design, analysis and controller gets a project, as
the flow stand does. Link to the equipment it exercises. Shared code and
components belong in [libraries](../libraries/README.md). The authoritative
[system model](../models/README.md), [analysis tools](../tools/README.md),
cross-project [reviews](../reviews/README.md) and [recorded evidence](../evidence)
remain common. Historical files retain the paths and hashes from their recording
revision. Regenerate working outputs under `build/analysis/` when inputs move.

Register a new project test directory in [pyproject.toml](../pyproject.toml)
and check the [CI routing](../tools/ci.py). See [test commands](../TESTING.md).
