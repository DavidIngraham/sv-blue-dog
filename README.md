# SV Blue Dog

<a href="#web-artwork"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="brand/ink/blue-dog-white.svg">
  <img src="brand/blue-dog.svg" width="132" alt="Ozzy looking up at the North Star above the Columbia.">
</picture></a>

I named this boat after my late blue heeler, Ozzy. [How Blue Dog found a job on the Columbia](docs/restarting-sv-blue-dog.md) explains why I want a small vessel to return to the same stretch of the river for weeks.

**SC-01** is a system for making repeated, reference-supported observations. The first question is about harmful algal blooms. The boat, lab, shore station, operator and retrieval plan all have to work for a visit to count.

[Read the science mission](docs/index.md) · [Check the evidence and open decisions](docs/current-assessment.md) · [Find a project](projects/README.md)

## Where work belongs

| I want to… | Start here |
| --- | --- |
| Change a mission rule, interface, allocation or acceptance test | [Model guide](models/README.md) and [SC-01 requirements](models/science/requirements.sysml) |
| Compare new vessel geometry with the longer reference | [Vessel projects and candidates](projects/vessel/README.md) |
| Work on the control law, run a virtual trial or change a shore service | [Shared controller](libraries/autonomy/README.md), [simulator](projects/simulation/README.md), [shore](projects/shore/README.md) |
| Reproduce a comparison, including the latest paired steering trial | [Studies](studies/README.md) |
| Check retained inputs, original observations, manifests or run provenance | [Evidence](evidence/README.md) |
| Change a common library or try the thermal example | [Libraries](libraries/README.md) and [the example](libraries/sysml-python/examples/thermal) |
| Prepare the model, run checks or build the site | [Tools](tools/README.md), [testing](TESTING.md), [authoring](docs/reference/authoring.md) |

A study owns its question, procedure, comparisons and interpretation. A component owns its maintained design, analysis, firmware and component tests. Keep reusable code with its consumers or in a shared library. Keep one checked copy of retained evidence and link to it from the study. Write scratch outputs under `build/analysis/`.

## Work locally

Use Python 3.12 or 3.13 and uv. The [installer pin](tools/boat_analysis/model/opensysml.json) identifies OpenSysML v0.13.0 at `df402e904b2d227aef4718b908adcf3630241706`. Install with Go 1.27.4 before syncing the pinned client. The installer also accepts `--source` with a local upstream checkout containing exactly that commit.

```sh
python tools/boat_analysis/model/install.py
uv sync --locked
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.boat_analysis.cli passage
uv run python -m tools.testing
```

Prepare [numerical exports](libraries/sysml-python/README.md) with `uv run python -m tools.boat_analysis.cli numerics` before compiled studies or full regression. A GNU-compatible C compiler is required to execute them. For the site, install the [simulation](projects/simulation/README.md) and [shore](projects/shore/README.md) dependencies, then run `uv run python -m tools.publishing.build`.

The matching MCP executable lives under `.tools/stock-v0.13.0-df402e904/`. Check the revision and model root before relying on the service. The native loader adds the pinned [failure analysis library](libraries/failure-analysis) to the source set.

Use the [original mission tag](docs/archive.md) for course studies. For later mixed-workspace runs use their recorded revision. The last combined checkout before this layout was `c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c`.

## Web artwork
The [primary mark](brand/blue-dog.svg) and [wide drawing](brand/blue-dog-wide.svg) show Ozzy above the Columbia. Use the [white mark](brand/ink/blue-dog-white.svg), [white wordmark](brand/ink/blue-dog-wide-white.svg) or [small white icon](brand/ink/blue-dog-small-white.svg) on a dark background. The [site icon](brand/blue-dog-small-on-blue.svg) includes its own blue field. The white drawings preserve Ozzy’s markings when the background changes.
