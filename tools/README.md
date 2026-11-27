# Working with Blue Dog tools

Start with `python -m tools.boat_analysis.cli --help`. The command dispatches
preparation, solving, replay, declarative studies and evidence operations without
loading every numerical dependency up front. See the repository README for the
pinned compiler/client bootstrap and [TESTING.md](../TESTING.md) for bounded checks.

| Area | Responsibility |
| --- | --- |
| `boat_analysis/model` | Native loading, generated-calculation adapters, preparation and semantic audits |
| `boat_analysis/geometry` | Meshes, section properties and numerical geometric integration |
| `boat_analysis/aerodynamics`, `hydrodynamics` | Bounded response tables, external solver studies and numerical diagnostics |
| `boat_analysis/environment` | Observations, chart geometry and explicit synthetic histories |
| `boat_analysis/optimization` | SciPy search and refined replay using model-owned equations and criteria |
| `boat_analysis/mission` | Time integration, observation delivery, navigation and recovery orchestration |
| `boat_analysis/studies` | Validated declarative intent resolved through native model identities |
| `boat_analysis/evidence` | Provenance checks, immutable run archives and generated evidence projections |
| `publishing` | Markdown, native views/reports, figures and browser exports |
| `failure_analysis` | Versioned library loading and companion fault-tree extraction/rendering |
| `testing.py`, `test_artifacts.py`, `test_collection.py` | Bounded test runs, verified shared publication output and collection categories |

SysML owns engineering equations, constraints and semantic relationships. Python
owns numerical search, geometry, integration and external-tool coordination. A
successful solver or test run does not establish physical qualification.

For the coupled solver, read `optimization/search.py:Problem` together with
`model/vessel.py:CoupledModel`. Generated record fields establish physical input
order. The search scales design/state variables into normalized coordinates;
equality residuals approach zero and inequality margins remain nonnegative.
Geometry and finite-difference caches belong to a particular solver instance.
Refined replay is distinct from coarse feasibility.

Prepared outputs and working analysis data carry source fingerprints. A Python
edit, including formatting, can invalidate them. Re-run preparation before model
use; do not edit generated modules or relax provenance checks. Archived evidence
remains tied to the original revision and its recorded scope.

Maintained scripts belong here; review-specific reproducible checks belong under
`reviews/<topic>/`. `build/` contains output, not hidden source. Public docstrings
should explain meaningful contracts, including units and side effects, while
inline comments explain non-obvious implementation decisions. Use the pinned Ruff
commands in TESTING.md for consistent formatting.
