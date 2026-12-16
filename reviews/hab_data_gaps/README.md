# HAB research data-gap review

Study configuration: `BlueDogHABStudy::review20261210`. Engineering conclusions
live in [the SysML study](../../models/analyses/hab-data-gaps.sysml), explained in
[the article](../../docs/ecological-sampling.md). Seven papers support the scientific
synthesis; the separate USGS records establish only the inspected data holdings.

## Reproduce the bounded dataset inspection

Run from the repository root:

```powershell
.venv/Scripts/python.exe reviews/hab_data_gaps/sources.py
.venv/Scripts/python.exe reviews/hab_data_gaps/inspect_release.py
```

The first command verifies existing SHA-256 digests without network access. An
explicit `--refresh` downloads a replacement snapshot. `--catalog P96VPGH7`
attempts the older release separately; that download returned HTTP 502 during
this review, so no older-table analysis is claimed. Source archives are public
USGS data, not accepted vessel verification evidence.

The second command checks exact `SITE_NO` membership (`SITE NO` in Table 4) across
every CSV containing a site field. In P1WVUCGF, Table 2 has one site record for `453321122201100`; Table 3
has its `9/20/24` taxonomy/net-tow row. Other measurement tables have no matching
site-ID row. Table 2 independently flags taxonomy as 1 and the listed other
measurements as 0. This establishes an unpaired record **within this release**.
It does not assert that no external toxin measurement exists. Taxonomy codes
are not toxin concentrations. Original blanks, dots and censoring remain intact.

The station name says west of Reed Island near Washougal, while the supplied
longitude is -121.63636111. The review does not repair or geospatially classify
that record; station reconciliation is required before a Gorge coverage audit.

## Native validation

The pinned OpenSysML server workspace and executable revision matched this
checkout: v0.13.0, commit `df402e904b2d227aef4718b908adcf3630241706`.
`BlueDogHABQueries::GapTraceChecks` and `RecommendationChecks` use native typed
elements, dependency endpoints and allocations. Negative controls remove a
source link or misbind a data link in an isolated model snapshot. They do not
edit the working model or implement a second relationship engine.

```powershell
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.testing tests/model/test_structure.py "tests/model/test_execution.py::test_model_regression[BlueDogHABQueries::GapTraceChecks]" "tests/model/test_execution.py::test_model_regression[BlueDogHABQueries::RecommendationChecks]" tests/tooling/runtime/test_hab_research.py
```

Model-validation success establishes that the reasoning structure is connected,
not that a sampler is accurate, affordable, safe or accepted. No field campaign
or new quantitative ecological simulation was executed.

## Validation result, 10 December 2026

- Required model preparation completed successfully.
- Focused run `build/test-results/20261210-122741-4kiclogu`: **12 passed, 1 failed**.
  Both HAB queries, both negative controls, whole-model validation, source
  organization, standalone library/challenge checks and Markdown-link checks
  passed. This was not full acceptance.
- The failure is `BlueDogSimulationVerification::FirmwareInterfaceVerification`:
  its `simulator` subject is unbound, yielding `error` instead of the declared
  `inconclusive` verdict. Native execution on an isolated snapshot excluding all
  five new HAB model files reproduced the identical error. No simulator policy
  or verification definition was changed for this study.
- [Native provenance](native-provenance.json) is extracted from the test runner's
  JUnit properties, retaining its model hash, pinned revision, driver hashes and
  model source fingerprints.
- The full publishing command rendered native views/reports but failed during
  unrelated concept-geometry asset compilation: MSVC ignores `-include` for the
  Windows compatibility header and compilation fails. No deployment occurred.
- A separate seven-page article preview built successfully at
  `build/analysis/hab-preview`. The HAB page's diagram, gap table and challenge
  recommendations were visually inspected in the browser. This preview omits
  the full build's numerical assets and is not full publication acceptance.
- Ruff formatting/checks passed for the new review scripts and negative-control
  test. The downloaded release's 15 archived source files passed SHA-256 checks.
