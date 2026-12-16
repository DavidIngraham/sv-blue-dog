package BlueDogHABStudy {
    private import ScalarValues::*;
    part review20261210 {
        attribute question : String = "Which missing or insufficiently paired HAB observations could affordable contact sampling add to existing Columbia River science?";
        attribute studyDate : String = "2026-12-10";
        attribute configurationKind : String = "Literature and bounded dataset review; no selected vessel payload or executed field campaign.";
        attribute geographicScope : String = "Columbia River system; Gorge application is prospective. Oregon tributary evidence is regional; Klamath, Charles River, reservoir and Lake Erie studies are analogs.";
        attribute selection : String = "Targeted searches for Columbia/Oregon river cyanotoxins, benthic sources, satellite toxin inference, depth and temporal sampling; seven peer-reviewed sources plus three official inventories. Not a systematic or exhaustive review.";
        attribute observedDataset : String = "USGS P1WVUCGF CSV snapshot. Site 453321122201100 has a 2024-09-20 net-tow taxonomy row; no rows with that site ID in other supplied measurement tables. Site attributes flag taxonomy only. This is a release-specific pairing gap.";
        attribute locationCaution : String = "Retain site ID and original coordinates; site name and supplied longitude appear inconsistent. Reconcile with authoritative station metadata before spatial assignment; no coordinate repair or Gorge inclusion is inferred.";
        attribute datasetLimit : String = "P96VPGH7 catalog inspected, CSV retrieval failed with HTTP 502. Tri-Cities station time series not audited. Agency, tribal, utility and unpublished holdings remain outside this review.";
        attribute missingnessPolicy : String = "No matching row means missing from the inspected release, not no observation anywhere. Preserve censoring, detection limits, absent assays and zero separately; do not convert missing markers to zero.";
        attribute sourceProvenance : String = "models/evidence/hab-literature.sysml; evidence/research/hab/2026-12-10/P1WVUCGF/manifest.json; native model hash and runtime revision in review validation receipt.";
        attribute intendedUse : String = "Prioritize data-user consultation and a pilot sampling task; expose evidence and transfer limits.";
        attribute excludedUses : String = "No bloom forecast, hazard threshold, causal ecological finding, exhaustive absence claim, physical capability acceptance or new mandatory challenge rule.";
        attribute nextEvidence : String = "Choose data user and question; reconcile station identity; audit paired variables, matrices, time/depth and quality across local holdings; agree pilot protocol and cost comparator.";
    }
    dependency researchPurpose from review20261210 to BlueDogGoals::environmentalSampling;
    dependency scientificContext from review20261210 to BlueDogHABScience::questions;
    dependency inspectedRelease from review20261210 to BlueDogHABEvidence::regionalData2026;
}
