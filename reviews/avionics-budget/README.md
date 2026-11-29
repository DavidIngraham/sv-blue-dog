# Selected equipment and native budget evaluation

This review executes current SysML estimates for the shared NR-01 installation,
IC-01's additional independent recovery hardware, packs, power modes and energy.
The [shared](../../models/configurations/installation-shared.sysml),
[recovery](../../models/configurations/installation-recovery.sysml) and
[storage](../../models/configurations/installation-storage.sysml) sources own all
engineering inputs. The [source register](../../evidence/sensing/2026-11-29-installation/sources.json)
distinguishes supplier data from project estimates and qualification gaps.

NR-01 has 3.917 kg fixed equipment and a 2,004.48 Wh / 10.16 kg main pack.
IC-01 adds 4.9902 kg recovery equipment including its 250.56 Wh / 1.42 kg pack.
Native whole-vessel estimates are 20.62348 / 25.61368 kg at unchanged geometry.
Both fixed-equipment accounting objectives pass; structure, rig/drive selections,
physical placement/CG, thrust, optical performance and hardware evidence remain
separate. The selected primary uses one C6490, with four active camera sectors
and opposite-orientation camera banks. Sailing electronics are 13.71 W daylight
and 17.05 W nighttime; actual workload power remains unmeasured.

Run `python -m reviews.avionics-budget.run` after pinned native preparation.
It writes native outputs, verdicts, runtime revision, source hashes and compiled/
native mass parity to `build/analysis/avionics-budget/results.json`. No expected
vessel totals or engineering equations are duplicated in Python. The restricted-
visibility case keeps lights on and increases horn exposure; the current primary
hold reserve uses that complete load. Backup storage uses its own selected load, with native conversion from load-bus watts to stored-energy withdrawal and one self-discharge contribution. The independent event journal is counted in both candidate fits; takeover hardware belongs only to IC-01.

Passive brackets and storage have explicit non-consumer applicability. Active
loads cannot use it to avoid paired power estimates. Synthetic native cases
exercise this boundary; current configuration objectives assess actual selections.
Native search admission sees the selected fixed-equipment estimates but still
cannot establish physical installation or whole-vessel feasibility.

Validation receipts for this revision are recorded under
`build/analysis/avionics-budget/selected-installation-validation.xml` and
`build/analysis/selected-installation-prepare.log`. Pinned preparation completed;
the focused suite passed 56 checks (22 deselected) in 20.79 seconds. Native
architecture, configuration and credibility audits reported no errors or
diagnostics. The native model and compiled adapters agree exactly on NR-01's
20.623483598427292 kg and IC-01's 25.613683598427293 kg totals. The unselected
reference lamp remains an intentionally unclosed comparison in the report;
both current candidate installation objectives pass. All eight affected method,
assessment and reference articles rendered successfully, including their native
model blocks; review HTML is in
`build/analysis/avionics-budget/selected-installation-pages/`. Full acceptance, procurement,
physical testing, geometry optimization and deployment are outside this review.
