# Methane observation concept review

Review date: 11 December 2026. The [configuration](../../models/configurations/methane-study.sysml)
defines the question, common cases, qualitative criteria, cost boundary and reopening conditions.
The [comparison](../../models/analyses/methane-monitoring.sysml) traces three scoped gaps,
three observation concepts and three proposed responses to scientific products,
peer-reviewed sources and allocated responsibilities.

The [source register](../../models/evidence/methane-literature.sysml) records inspected
sections and transfer limits for Ballenger and Harrison (2026), Xiao et al. (2020)
and Bastviken et al. (2020). The main methane paper was inspected; its supplement
and public data archive have not been audited. No methane dataset was downloaded,
no emissions were recalculated and no basin-wide absence claim is made.

The recommendation is a paired pilot, not a hardware decision: fixed flux/context
references for event timing, repeated mobile dissolved-gas maps for spatial support,
and conventional reference collection. Fixed-only monitoring remains a viable
outcome if mobile coverage adds insufficient value. Concentration, diffusive flux
and bubble flux have separate validation needs. CO2 is optional and separately
calibrated. Existing Gorge qualification is unchanged.

## Validation scope

The OpenSysML MCP workspace matched this checkout's `models` folder, and the
running executable matched the pin: v0.13.0, commit
`df402e904b2d227aef4718b908adcf3630241706`, Go 1.27.4.

`BlueDogMethaneQueries::GapTraceChecks`, `RecommendationChecks` and `ConceptChecks`
use native dependency endpoints, types and allocations. Isolated negative controls
remove a mapper's source or substitute a non-datum endpoint; they do not mutate
the working model or introduce another relationship engine.

Preparation, focused model tests, documentation checks and article rendering are
recorded below. These establish model/document consistency only;
no numerical ecological simulation, physical trial or scientific acceptance was executed.

```powershell
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.testing tests/model/test_structure.py "tests/model/test_execution.py::test_model_regression[BlueDogMethaneQueries::GapTraceChecks]" "tests/model/test_execution.py::test_model_regression[BlueDogMethaneQueries::RecommendationChecks]" "tests/model/test_execution.py::test_model_regression[BlueDogMethaneQueries::ConceptChecks]" tests/tooling/runtime/test_methane_research.py tests/tooling/publishing/test_documentation.py::test_repository_markdown_links_resolve --keep-going
```

## Results

- Required preparation completed; the generated manifest's source fingerprints
  match every saved input. Ruff formatting/checks passed for the new test.
- Focused run `build/test-results/20261211-102821-rd0p_k3b`: **15 passed, 1 failed**.
  All three methane queries, both retained HAB queries, both new negative controls,
  source organization, whole-model parsing, standalone library/challenge checks
  and documentation links passed.
- The existing failure is
  `BlueDogSimulationVerification::FirmwareInterfaceVerification`: the simulator
  subject is unbound, returning `error` instead of declared `inconclusive`.
  Direct native execution confirmed the same error previously recorded in the
  [HAB review](../hab_data_gaps/README.md). This study changes no simulator definition.
- [Native provenance](native-provenance.json) retains the test runner's model hash,
  runtime revision, model-source fingerprints and driver fingerprints.
  [Test summary](test-summary.json) retains module results and timings.
- This was focused validation, not full acceptance or scientific validation.
  No commit, push or deployment was performed.
- The seven affected articles built successfully at `build/analysis/methane-preview`
  using `uv run python -m tools.publishing.build --source build/analysis/methane-preview-source --output build/analysis/methane-preview`.
  Browser review confirmed the comparison and feasibility tables are readable,
  the assessment link works, and all seven pages contain the reconciled explanations.
  This article-only preview omits the full site's numerical assets and unmodified
  pages; it is not a full publishing build or deployment acceptance.
