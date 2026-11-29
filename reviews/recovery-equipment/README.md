# Recovery equipment allocation

This records the initial allocation split. The subsequent
[avionics and NR-01 audit](../avionics-budget/README.md) owns the current component
power, explicit recovery-free fit and corrected primary safety-hold reserve.
The numerical receipts described below retain their original source identities.

29 November 2026. Question: which mass allocations disappear when a study omits
powered shore recovery and its independent control path, and which services must
remain? IC-01 retains its recovery obligations and full installation.

The source of truth is [equipment.sysml](../../models/configurations/equipment.sysml).
The existing 2.5 kg base allowance is partitioned into component planning
allocations. These are not supplier-derived estimates, installed measurements,
hardware selections or new evidence that the installation fits. Measured mass is
an optional unset property; component locations and acceptance remain open.

| Installed scope | Allocation | Recovery-exempt fit |
| --- | ---: | --- |
| Primary GNSS/navigation | 0.10 kg | Retain |
| Shared telemetry and retained records | 0.20 kg | Retain |
| Navigation/status signals | 0.10 kg | Retain |
| Common power/ingress/enclosure/harness | 0.60 kg | Retain |
| Complete recovery motor/propeller set | 0.45 kg | Omit |
| Recovery motor drive electronics | 0.10 kg | Omit |
| Propulsor-specific mounting/guard/seals/wiring | 0.35 kg | Omit |
| Independent controller | 0.15 kg | Omit |
| Independent navigation | 0.10 kg | Omit |
| Independent observation | 0.15 kg | Omit |
| Recovery-electronics installation | 0.20 kg | Omit |

The 1.2 kg primary perception/avoidance package remains separate. Recovery storage
remains capacity divided by the model's specific-energy allocation. Main storage,
wind equipment, sailing drives, PV and generic structural attachments are outside
this subtotal. Parents sum children; there is no additional 2.5 kg installed item
or fixed residual that absorbs component changes.

The physical recovery components reference the relevant allocation records. The
same scoped values feed common sizing parameters, IC-01/IC-03 fixed equipment,
native mass/register calculations and the no-powered-recovery study. A reporting
case in [equipment-accounting.sysml](../../models/analyses/equipment-accounting.sysml)
exposes both fits without treating successful arithmetic as feasibility.

The complete fixed-equipment allocation stays 4.12857 kg; the recovery-exempt fit
is 2.2 kg. Its difference is 1.5 kg recovery-only hardware plus 0.42857 kg recovery
storage. The review's existing main-battery reserve adjustment adds 0.29762 kg,
for a conditional total allocation reduction of 2.22619 kg at unchanged geometry.
The prior unconverged geometry trial used different equipment inputs and remains
historical working output; no new optimum is claimed.

Mass separation provides no sailing-power credit. Retained services still have
4.5 W, and the 8 W recovery-essential mode includes shared signaling/observation
functions. Installed peaks, independent power/data survivability, complete
upright/inverted propulsion and installed CG remain unresolved. Next obtain
selected-installation estimates, then weigh the installations and measure their
mode loads before replacing allocations and rerunning coupled geometry.

After preparation, `python -m reviews.recovery-equipment.run` records native
accounting, mass/energy cases and revised study inputs in
`build/analysis/recovery-equipment/results.json`, including source hashes and the
pinned runtime revision. Reporting-only cases do not assert an engineering
feasibility objective. Existing model accounting, architecture/configuration
consistency and documentation checks provide focused validation; full acceptance
and a sailing search remain separate work.

Validation on 29 November: native preparation completed; five mass/energy cases,
analysis-use coverage, architecture correspondence, configuration consistency and
repository links passed (9 focused pytest checks, 6.61 seconds). Native reporting
also executed the revised recovery-exempt inputs. Receipts, JUnit timings and
preparation/report/validation logs are under `build/analysis/recovery-equipment`
and `build/analysis/recovery-equipment-*.log`. IC-01 and IC-03 native mass estimates
remain 21.03220 kg and 21.63220 kg; sailing electronics remain 15.459375 W. No full
acceptance run or revised geometry optimization was performed.
