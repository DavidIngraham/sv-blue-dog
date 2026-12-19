# Geometry without powered shore recovery

29 November 2026. NR-01 is a team-kayak recovery candidate under the owner-approved
challenge rule requiring a recovery means, with onboard autonomous recovery optional.
Its [team plan](../../models/archive/gorge/team-recovery.sysml) allocates retrieval to
team members with a kayak; the [configuration allocation](../../models/archive/gorge/recovery-allocation.sysml)
retains primary safety and the provisional onboard hold reserve. Personnel, kayak
capacity, access, communications-loss search, conditions and response time need
evidence. IC-01 keeps its selected onboard recovery. Earlier optimization receipts
belong to their original counterfactual study; this policy change does not rerun
or qualify those results.

The native [study inputs](study.sysml) reference the complete [NR-01 seed](../../models/archive/gorge/nr01.sysml). Its selected shared assemblies total **3.917 kg**; recovery-only mass, storage, standby and powered-recovery reserve are absent. IC-01 adds **4.9902 kg** of independent propulsion, sensing, support and storage. Sailing attachments remain separate.

NR-01 uses the selected **2,004.48 Wh / 10.16 kg** main pack. The unchanged-geometry whole-vessel estimate is **20.62348 kg**. Its two-hour primary safety hold uses the complete restricted-visibility nighttime demand, actuator estimate, losses and 1.2 uncertainty. It does not use the backup path's power. These are selected engineering estimates, not physical qualification or a converged smaller geometry. Earlier receipts retain their original inputs.

The [driver](run.py) reuses the existing coupled geometry, native mass, sailing,
structure, route, no-harvest energy and righting calculations. The native model owns
all changed engineering inputs. Python selects optimizer steps. The battery search
upper bound accommodates IC-01's current storage instead of clipping it at the old
1,000 Wh bound. The local objective is hull length, with zero solar area.

The prior source snapshot retained all motor/control hardware mass: its fixed
equipment was 3.7 kg, rather than the current 3.917 kg. Its receipts retain their
original inputs and hashes and are not evidence for the revised fit.
Two 240-second bounded searches did not produce a coarse-feasible result. The best
saved repair checkpoint, independently reevaluated, has these approximate values:

| Property | Unconverged trial |
| --- | ---: |
| Hull length | 1.15144 m |
| Beam | 0.41583 m |
| Modeled bottom depth | 0.09625 m |
| Modeled deck height | 0.06012 m |
| Sail area | 0.39383 m² |
| Sail aspect ratio | 2.25910 |
| Keel span | 0.19998 m |
| Rudder span | 0.18857 m |
| Main battery | 1,251.19 Wh |
| Coarse native mass estimate | 18.47466 kg |

The largest normalized equilibrium residual is 0.004631; the worst inequality
margin is −0.000391, on the resistance calibration-domain search reserve. Native
`CoarseFeasible` is false. There is no refined free-pitch replay or physical
qualification. The mass change includes battery-headroom and structural changes;
it is not a causal estimate of the benefit of removing powered recovery. A paired
optimization under the original recovery requirements is also needed to establish
that benefit.

Temporary receipts and logs are under `build/analysis/no-powered-recovery` and
`build/analysis/no-powered-recovery-*.log`. `search-first.json` retains the first
bounded search, `checkpoint.json` the repair checkpoint, and `recovered.json` its
reevaluation with source hashes, native input values and runtime revision. The
original `profile.json` is an invalid setup diagnostic: the old bound clipped its
main battery, so it must not be treated as a candidate. The repair's original
summary writer failed on its nested build-input path; checkpoint recovery avoided
repeating the numerical search. These are working results, not accepted evidence.

Run with the pinned Python environment and GCC settings documented in the project.
Use `python -m reviews.no-powered-recovery.run --recover-checkpoint` to reevaluate
the saved checkpoint under current inputs without optimization; after an input
change this creates a new result, not a reproduction of its historical receipt.
A new bounded run uses
`--seconds 240 --iterations 8`; `--warm-start` accepts a prior review receipt and
`--repair-only` requests feasibility repair. Do not use the mass objective to claim
a mass optimum: the shared incumbent selector currently ranks feasible points by
length. The next useful work is to resolve physical packaging/CG and equilibrium/domain margins for the selected fit before
claiming a smaller candidate.

The study now requires native NR-01 installation admission before constructing the
coupled model. The selected fixed-equipment estimate passes admission. Use `--allocation-study` only for an explicitly conditional alternative with incomplete equipment. A different fixed mass or electronics input is
rejected even in that mode. Each new result carries the native installation
assessment and its model/runtime identity; numerical feasibility alone cannot
establish installed feasibility.
