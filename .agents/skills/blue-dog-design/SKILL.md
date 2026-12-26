---
name: blue-dog-design
description: Place and change SV Blue Dog hardware or software. Use for new projects, CAD or KiCad edits, firmware, backend or simulator work, competing designs, manufacturing releases and file moves.
---

# Change a Blue Dog design

Read [AGENTS.md](../../../AGENTS.md) and the [project map](../../../projects/README.md).
Identify the product, the component that owns the change, and the configurations
affected. Check the existing directory and its README before creating another.

## Choose the narrowest owner

- Put component drawings and board files in `cad/`, reusable calculations and
  generators in `analysis/`, embedded code in `firmware/` and component checks
  in `tests/`. Follow the [vessel map](../../../projects/vessel/README.md).
  Use the [shared KiCad library](../../../libraries/kicad/README.md) for common
  footprints and artwork. Resolve board paths from the actual board directory.
- Keep a common S1 drive change with the [servo](../../../projects/vessel/actuation/servo).
  Put a pocket or seal fit unique to the compact hull with the
  [compact installation](../../../projects/vessel/assembly/candidates/compact/README.md).
  Keep calculations shared by boat configurations in [assembly analysis](../../../projects/vessel/assembly/analysis/README.md).
- Separate onboard [AIS](../../../projects/vessel/sensors/ais) from the
  [Ethernet receiver](../../../projects/ethernet_ais/README.md). Put workshop
  fixtures in [test equipment](../../../projects/test_equipment).
- Keep shared control in [autonomy](../../../libraries/autonomy/README.md),
  plant and replay code in [simulation](../../../projects/simulation/README.md),
  and station, gateway, backend and web code in the respective
  [shore](../../../projects/shore/README.md) packages. Share a library when
  there are actual shared consumers.

## Decide whether a new directory is justified

1. Ask what decision requires both designs to remain available. For a genuine
   alternative, use a descriptive sibling under the owning project's
   `candidates/<name>/`. Record what differs, what is common, applicability,
   and a link to the comparison. Share inputs instead of copying a project.
2. Edit iterations in place. Keep configuration options with the common design.
   The reference boat is a comparator. Its interchangeable wing kits do not
   require separate complete boats. Preserve the compact proposal independently.
3. For a built article, retain the release tag, as-built BOM, deviations,
   firmware identity and test records. Preserve original measurements. Retire
   superseded sketches through Git only after checking dependents and WIP.

## Check moves and integration

Search for the old path and module name. Inspect Cargo and Python imports,
KiCad tables, CAD links, [bindings](../../../tools/boat_analysis/implementations.json),
[CI selection](../../../tools/ci.py), tests and guides. Limit substitutions to
paths. Preserve the [shore API](../../../projects/shore/API.md), including
`reviews` in station snapshots.

For installed assembly or loading changes, run `uv run python -m studies.fleet.pose`.
If the displays are stale, verify the indexed inputs, then regenerate both with
`--write`, inspect the changed geometry and fingerprints, and rerun the check.
Never edit a hash to force agreement. Run the [affected tests](../../../TESTING.md).
