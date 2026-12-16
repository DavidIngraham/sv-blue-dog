package BlueDogMethaneStudy {
    private import ScalarValues::*;
    part review20261211 {
        attribute question : String = "Which observation concept best closes local methane gaps, and what useful role could Blue Dog and the Gorge Challenge have?";
        attribute studyDate : String = "2026-12-11";
        attribute scope : String = "Targeted qualitative extension of the HAB study; three peer-reviewed sources. Columbia reservoir application, not a basin-wide absence inventory or emissions estimate.";
        attribute evidence : String = "Source access recorded in BlueDogMethaneEvidence; no methane data tables downloaded or reanalyzed. Published archive DOI 10.5281/zenodo.17179085 remains to audit with local holdings.";
        attribute configuration : String = "Conceptual observation system; no installed payload, numeric resource allocation, validated schedule or accepted science performance.";
        attribute commonCases : String = "Paired repeated spatial transects; baseline and falling-level event windows; seasonal repeats. Compare matching locations, time support, quality criteria and full campaign boundary.";
        attribute criteria : String = "Scientific product validity first; then spatial representativeness, event/season coverage, accepted-data yield, total cost/staff effort, installation feasibility, maintainability and access.";
        attribute scale : String = "Qualitative capability and explicit unknowns; no weighted score, cost estimate or hardware winner. Product-specific thresholds must be agreed with the scientific user.";
        attribute costBoundary : String = "Analyzer, calibration/reference work, energy, payload, launch/recovery, operators, station mooring/permissions, maintenance, lost deployments, processing and analysis.";
        attribute responsibility : String = "Owner chooses project direction; prospective reservoir researchers define useful observations and acceptance criteria. No partner commitment or actual science-design decision recorded.";
        attribute consequence : String = "Choosing the wrong product risks paying for concentration maps when the unresolved question needs event flux; requiring sailing too early could bias coverage or exclude a cheaper useful method.";
        attribute policy : String = "Existing Gorge qualification governs the passage. Comparative science trial proposals create no anchoring, motor, intervention or payload permission.";
        attribute reopening : String = "Reassess after researcher consultation, archive audit, paired pilot, measured instrument mass/power/cost, and demonstrated weather/event access. Prefer fixed-only or conventional work if mobile observations add insufficient value.";
    }
    dependency goal from review20261211 to BlueDogGoals::environmentalSampling;
    dependency science from review20261211 to BlueDogMethaneScience::questions;
    dependency baseline from review20261211 to BlueDogHABStudy::review20261210;
    dependency localPaper from review20261211 to BlueDogMethaneEvidence::ballenger2026;
    dependency persistentMissionExtension from BlueDogMonitoringConfiguration::study to review20261211;
}
