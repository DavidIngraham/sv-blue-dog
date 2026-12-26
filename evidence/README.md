# Evidence by applicability

Use the [active study guide](../studies/README.md) before interpreting a run. The current pilot has no accepted deployment evidence. SC-01 source-stamped planning outputs belong under `build/analysis/SC-01/` until a run is deliberately retained with its input configuration, source hashes, runtime and limitations.

* [Research](research/) contains source material for measurement decisions.
* [Recorded runs](runs/) keep their original directory names and source manifests. The persistent, dock and wave monitoring runs describe synthetic trials with their own loads, schedules and wave inputs. They do not certify the SC-01 installation.
* Passage, Bingen, course, frontier, encounter and installation runs belong to their dated configurations. Preserve them and the [course](course/), [weather](weather/) and [traffic](traffic/) source records at the original paths. A historic station or route is not the selected pilot reach.
* [Sensing](sensing/) and [geometry](vsp-geometry/) results apply only to the identified article and conditions. Check applicability before using them for a new lab or hull.

Use `uv run python -m tools.boat_analysis.cli evidence-check` for recorded source hashes with the native run schema. A matching hash establishes provenance only. Read older audits at the revision recorded by each study. [Relocated installation inputs](relocation.json) pair the original and current digests. The source records for the physical articles and the steering trials retain their original identities.
