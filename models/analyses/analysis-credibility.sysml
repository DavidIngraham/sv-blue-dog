package BlueDogAnalysisAnalysisCredibility {
    private import ScalarValues::*;
    metadata def UseIntent {
        attribute category : String;
        attribute intendedUse : String;
        attribute domain : String;
        attribute excludedUses : String;
        attribute evidenceNeeded : String;
    }
    metadata def Inputs :> UseIntent {
        attribute :>> category = "Inputs";
        attribute :>> intendedUse = "Export declared parameters or provisional sensitivity assumptions for an identified caller.";
        attribute :>> domain = "The owning configuration and consumer units/vector ordering; these cases export inputs, not predicted performance.";
        attribute :>> excludedUses = "No feasibility, measured uncertainty distribution or physical capability follows from exporting values.";
        attribute :>> evidenceNeeded = "Trace each value to its owner, external-data pedigree and consuming analysis; verify conversions.";
    }
    metadata def HistoricalReview :> UseIntent {
        attribute :>> category = "HistoricalReview";
        attribute :>> intendedUse = "Inspect recorded operating screens and unaccepted evidence for the original archived candidate.";
        attribute :>> domain = "Only the original run configuration, policy, source revision and sampled scenarios.";
        attribute :>> excludedUses = "No current IC-01 design substitution, physical qualification or transfer of margins between configurations.";
        attribute :>> evidenceNeeded = "Preserve archive manifests and source hashes; assess new use separately against current configuration and policy.";
    }
    metadata def Rules :> UseIntent {
        attribute :>> category = "Rules";
        attribute :>> intendedUse = "Evaluate navigation-rule obligations or fixture consistency from supplied situation facts.";
        attribute :>> domain = "Declared rule edition, delivered tracks, vessel/status/visibility/channel facts and bounded encounter context.";
        attribute :>> excludedUses = "Supplied facts do not demonstrate perception, legal status or achieved safe maneuver; no universal compliance claim.";
        attribute :>> evidenceNeeded = "Validate actual fact acquisition, rule applicability and full encounter behavior against authoritative rules and observations.";
    }
    metadata def Readiness :> UseIntent {
        attribute :>> category = "Readiness";
        attribute :>> intendedUse = "Expose missing review/evidence preconditions in the named safety or configuration argument.";
        attribute :>> domain = "Declared review scope, configuration, contributors and supplied review assertions.";
        attribute :>> excludedUses = "A true review flag or complete register does not demonstrate control effectiveness, install hardware or accept risk.";
        attribute :>> evidenceNeeded = "Actual configuration, implementation/effectiveness records, coverage review and responsible disposition evidence.";
    }
    metadata def Trade :> UseIntent {
        attribute :>> category = "Trade";
        attribute :>> intendedUse = "Compare declared rig evidence gates or illustrate a supporting buoyancy calculation.";
        attribute :>> domain = "The named candidate and ordered evidence vector, or explicit synthetic buoyancy inputs.";
        attribute :>> excludedUses = "No invented scores, hardware downselect, accepted reliability estimate or physical qualification.";
        attribute :>> evidenceNeeded = "Comparable both-tack, energy, durability, construction, casualty and reliability-study evidence; separate mandatory criteria from studies.";
    }
    metadata def Recovery :> UseIntent {
        attribute :>> category = "Recovery";
        attribute :>> intendedUse = "Screen conditional recovery authority, exposure or energy for supplied capabilities and route.";
        attribute :>> domain = "Named configuration, current, orientation, usable reserve, approach and response assumptions.";
        attribute :>> excludedUses = "No demonstrated thrust, whole-river recoverability, physical independence, shore retention or pickup.";
        attribute :>> evidenceNeeded = "Measured installed propulsion/energy and casualty-response envelopes; route and approach evidence with uncertainty.";
    }
    metadata def Sailing :> UseIntent {
        attribute :>> category = "Sailing";
        attribute :>> intendedUse = "Estimate polar demand, conditional progress or hull/route screens under declared inputs.";
        attribute :>> domain = "Supplied polar/geometry, current, wind, leeway and bounded route assumptions.";
        attribute :>> excludedUses = "Demand ratios and solved states do not predict a measured voyage or establish performance outside the studied envelope.";
        attribute :>> evidenceNeeded = "Both-tack measured polar and mass/drag evidence; discretization, convergence and environment-domain sensitivity.";
    }
    metadata def Equipment :> UseIntent {
        attribute :>> category = "Equipment";
        attribute :>> intendedUse = "Account for candidate equipment allocations or illustrative actuator/energy loads.";
        attribute :>> domain = "Declared included/excluded components, duty assumptions, modes and accounting boundary.";
        attribute :>> excludedUses = "An allowance or arithmetic rollup is not a measured installed budget, peak capability or architecture downselect.";
        attribute :>> evidenceNeeded = "Identified component/BOM and synchronized mass, peak/average power, duty and environmental measurements.";
    }
    metadata def Encounter :> UseIntent {
        attribute :>> category = "Encounter";
        attribute :>> intendedUse = "Screen class detection, acquisition or response-distance/exposure from supplied bounds.";
        attribute :>> domain = "Specified target/class, timing, uncertainty, controller state and envelope assumptions.";
        attribute :>> excludedUses = "Allocated observation or response bounds are not demonstrated sensing coverage, maneuver completion or accepted safety margins.";
        attribute :>> evidenceNeeded = "Installed target-class detection/error/dropout and timing evidence including interacting faults and occupied maneuvers.";
    }
    metadata def Weather :> UseIntent {
        attribute :>> category = "Weather";
        attribute :>> intendedUse = "Explore environmental or passage-exposure sensitivity with declared scenario values.";
        attribute :>> domain = "Named wind/current/wave/weather assumptions, geometry and sampled domain.";
        attribute :>> excludedUses = "Scenario sweeps are not calibrated probability distributions, full-domain coverage or voyage reliability evidence.";
        attribute :>> evidenceNeeded = "Observed environmental basis, dependence and coverage review; uncertainty and sensitivity for the proposed use.";
    }
    metadata def EnergyReliability :> UseIntent {
        attribute :>> category = "EnergyReliability";
        attribute :>> intendedUse = "Evaluate conditional energy reconciliation or mission-reliability arithmetic for the named subject.";
        attribute :>> domain = "Declared load/exposure/storage boundaries or failure-rate partition, dependence and hazard assumptions.";
        attribute :>> excludedUses = "Numerical success does not establish measured load, accepted rates, independence or physical reliability/energy sufficiency.";
        attribute :>> evidenceNeeded = "Configuration-specific measurements, rate/profile justification, common-cause/dependence review and uncertainty assessment.";
    }
    metadata def Geometry :> UseIntent {
        attribute :>> category = "Geometry";
        attribute :>> intendedUse = "Inspect a geometric/course or analytic hydrostatic fixture.";
        attribute :>> domain = "Declared coordinate/geometry conventions and simplified analytic assumptions.";
        attribute :>> excludedUses = "A consistent fixture is not surveyed course truth, validated free-surface response or installed-vessel performance.";
        attribute :>> evidenceNeeded = "Independent coordinate/unit checks, geometry survey or hydrostatic comparison relevant to the proposed use.";
    }
    calc def UsePreconditions {
        doc /* Supplied review assertions for a proposed use, not an acceptance decision or a requirement that the design pass its screens. */
        in intendedUseReviewed : Boolean [1];
        in configurationApplicable : Boolean [1];
        in domainApplicable : Boolean [1];
        in inputPedigreeReviewed : Boolean [1];
        in implementationVerified : Boolean [1];
        in validationAdequateForUse : Boolean [1];
        in uncertaintyReported : Boolean [1];
        in sensitivityReviewed : Boolean [1];
        in defectsDispositioned : Boolean [1];
        in limitationsReported : Boolean [1];
        return eligible : Boolean = intendedUseReviewed and configurationApplicable and domainApplicable and inputPedigreeReviewed and implementationVerified and validationAdequateForUse and uncertaintyReported and sensitivityReviewed and defectsDispositioned and limitationsReported;
    }
}
