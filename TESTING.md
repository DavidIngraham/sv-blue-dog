# Local checks

Bootstrap the [pinned toolchain](README.md#work-locally). Run shared preparation and builds serially. Use `uv run python -m tools.boat_analysis.cli prepare` after changing model inputs. Run `uv run python -m tools.boat_analysis.cli numerics` before the monitoring, compiled geometry or numerical parity checks. The generated package is local to this checkout.

| Scope | Command |
| --- | --- |
| Bounded fast suite | `uv run python -m tools.testing` |
| Model-owned objectives | `uv run python -m tools.testing --suite model` |
| Science and command integration | `uv run python -m tools.testing tests/tooling/runtime/test_science.py tests/tooling/runtime/test_command_boundary.py` |
| Steering scores | `uv run python -m tools.testing tests/tooling/analysis/test_swell_moments.py tests/tooling/analysis/test_swell_progress.py tests/tooling/analysis/test_swell_assist.py` |
| Hardware fit and servo checks | `uv run python -m tools.testing projects/vessel/assembly/tests/test_production.py projects/vessel/actuation/servo/tests/test_cartridges.py` |
| Publishing | `uv run python -m tools.publishing.build` then `uv run python -m tools.testing --suite publication` |
| Explicit full regression | `uv run python -m tools.testing --suite acceptance --keep-going` |

The simulator and publication builds require the [Rust, Node and browser setup](projects/simulation/README.md) plus [shore dependencies](projects/shore/README.md). On Windows, the host runner uses Ubuntu 24.04 through WSL. Keep workstation CAD, electromagnetic solvers and physical acceptance work separate from software checks. The [workflow](.github/workflows/model-pages.yml) defines release checks. An interrupted suite does not count as acceptance.
