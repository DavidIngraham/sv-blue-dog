# Recovery responsibility under the revised Gorge rules

Owner decision, 29 November 2026: every team must provide a means of recovery.
An onboard system is optional when a separate team plan is provided; autonomous
recovery is not mandatory. The [challenge](../../models/archive/gorge/gorge-challenge.sysml)
keeps C-013 as the team recovery-means obligation and updates capsize retrieval,
reserve protection, abort response and recovery indications consistently.

[Configuration allocations](../../models/archive/gorge/recovery-allocation.sysml)
retain IC-01's voluntary onboard recovery and assign NR-01 retrieval to
[team members with a kayak](../../models/archive/gorge/team-recovery.sysml). IC-02 and
IC-03 retain the onboard allocation without transferring physical qualification.
R-005 identifies the project-specific autonomous-recovery obligation; R-001/R-002
and propulsion-specific leaves apply to that allocation. Primary safety,
flotation, retention, signaling and persistent disqualification remain shared.

The native supervisor uses the selected allocation. The
[analysis](../../models/analyses/recovery-allocation.sysml) exercises NR-01 abort,
capsize with communications loss, restored observations after abort, and IC-01's
onboard response without contact. These are virtual policy checks, not recovery
demonstrations. Existing continuous recovery simulations model the onboard path;
they do not simulate team interception.

No vessel hardware or numerical budget is changed by this policy decision.
External kayak/crew resources are outside the vessel mass and power boundary;
their quantities and operational envelope remain unassessed. NR-01's two-hour
primary hold is provisional and needs comparison with demonstrated retrieval
time, including communications-loss localization. Physical verification remains
inconclusive for both recovery allocations.

Run `python -m reviews.recovery-policy.run` after native preparation. It saves
model hash, pinned runtime revision, outputs and verdicts to
`build/analysis/recovery-policy/results.json`. Focused test and preparation
receipts are kept beside that report and in `build/analysis/recovery-policy-prepare.log`.

Pinned preparation completed. The focused suite passed 43 checks, with 32
unrelated native cases deselected, in 21.64 seconds. Checks covered standalone
challenge loading, native validation and architecture/requirements/configuration/
verification consistency, configured recovery responses, resource accounting,
existing behavior adapters and Markdown links. The review's seven native analyses
all satisfied their declared objectives. Full acceptance and physical trials were
not run.

All 12 affected articles, including 46 native view/report blocks, rendered in one
shared batch. Review HTML is under `build/analysis/recovery-policy/pages/`;
rendered recovery-rule statements were checked against the changed model.
