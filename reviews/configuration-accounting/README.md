# IC-01 / IC-03 configuration accounting

Question: can installed equipment, resource credit and scenario assumptions be
kept consistent without duplicating model equations in the simulation adapters?

- IC-01 is the no-solar reference, retaining 1450 Wh main and 60 Wh recovery.
- IC-03 shares its dimensions and storage, adding 0.20 m² PV plus provisional
  0.20 kg and 0.20 W charging-installation support allocations.
- IC-02 retains its distinct 1300 Wh / 0.05 m² geometry-screen configuration.
- Native mass uses current equations and fingerprinted external shape metrics.
  Geometry changes invalidate the projection; equipment changes recompute mass.
- Native 55-hour energy cases separate installed PV from illuminated/no-harvest
  conditions. Chronology includes storage limits/losses; the scenario is not a
  route, season, shadow or weather qualification, nor a battery-reduction decision.
- Disjoint residual, primary, wind and recovery-battery accounts replace ambiguous
  overlapping descriptions. Component mass, power peaks and installation coverage
  still need evidence. A parent allowance must be replaced when its components
  become known, rather than added to them.
- SYN-750-40 is explicitly hypothetical sensing and is carried in exported inputs
  and mission reports. It earns no current camera/class acceptance.
- MAIN-LEGACY-CONTINGENCY preserves the original main-bank floor independently
  of the recovery battery. No physical recovery or bank-transfer credit follows.

`geometry.py` produces external geometry inputs using the existing CAD integration
functions. The retained receipt is projected into
`models/evidence/accounting-geometry.sysml`; it contains geometry, not expected
mass. `run.py` executes native accounting and a geometry-only resistance-domain
preflight using an archived pose solely as a probe, without operating optimization.

After native preparation, use the pinned Python environment and GCC described in
the root instructions, then:

```text
python -m reviews.configuration-accounting.run
python -m tools.testing tests/model/test_configuration_accounting.py
```

For this review the receipt already executes the five native objectives; the
pytest file is their reusable orchestration entry point, not a second source of
expected numerical values. Focused adapter/configuration/credibility checks and
documentation checks supplement those native runs. Full acceptance, new coupled
sailing solves and chronological mission/casualty campaigns are separate work.

The OpenSysML MCP workspace and installed process revision matched the checkout.
The pinned native client was used for reproducible local execution and source
snapshots; the previously observed MCP workspace-edit path defect was not retried.

## Results and limits

The [retained receipt](../../evidence/runs/2026-11-29-configuration-accounting/results.json)
records current native mass estimates of 21.0322 kg (IC-01) and 21.6322 kg (IC-03).
All five conditional mass/energy objectives pass. The 55-hour minimum headrooms
above the declared contingency are 27.5715 Wh, 276.2264 Wh and 15.3493 Wh for
IC-01, IC-03 sun and IC-03 no harvest respectively. These are allocated conditions,
not accepted hardware or weather evidence.

The geometry-domain preflight passes IC-01 but rejects IC-03's current mass:
displacement/waterline-length domain margin is -0.0007262864. This is an empirical
resistance-model applicability limit, not proof the vessel cannot sail. No operating
optimization was spent on that unsupported geometry. Revisit hardware mass,
battery/resource evidence or geometry before a solar-candidate sailing search.
The existing strict keel aspect-ratio boundary remains unresolved for both.

The receipt's source ZIP preserves the dirty working-tree execution snapshot.
The original external geometry receipt predates final annotations; current CAD
integration was revalidated against its metrics in the recorded preflight. Final
validation separately records the later description-only metadata revision rather
than relabeling the execution receipt. This is not a Git-backed historical manifest.
