package BlueDogPersistentMonitoring {
    private import ScalarValues::*;
    part mission {
        attribute purpose : String = "Persist within a river reach for weeks, holding an observation area or repeating transects with useful time/depth/location coverage.";
        attribute ownerDirection : String = "Owner direction, 11 December 2026: compare persistent river monitoring, including dock-supported electric and simultaneous motor-sailing with waves and charging cycles.";
        attribute distinction : String = "Report deployment survival, measurement opportunity and accepted scientific data separately.";
        attribute openCriteria : String = "Researchers must specify station radius, revisit and maximum-gap limits, depth, dwell, analytes, flux method and quality acceptance. Weeks do not imply unattended or maintenance-free operation.";
        attribute policy : String = "SC-01 is the primary mission. Motor assistance, charging and servicing may be planned subject to site and safety constraints. No inherited passage score.";
    }
    part observingSystem {
        part scientificUser;
        part scheduler;
        part mobileController;
        part stationInstallation;
        part gasAndFluxPayload;
        part dataQuality;
        part shoreService;
    }
    action defineCoverage;
    action scheduleObservations;
    action traverseAndLoiter;
    action retainStation;
    action acquireMeasurements;
    action assessData;
    action serviceAndRecover;
    allocate defineCoverage to observingSystem.scientificUser;
    allocate scheduleObservations to observingSystem.scheduler;
    allocate traverseAndLoiter to observingSystem.mobileController;
    allocate retainStation to observingSystem.stationInstallation;
    allocate acquireMeasurements to observingSystem.gasAndFluxPayload;
    allocate assessData to observingSystem.dataQuality;
    allocate serviceAndRecover to observingSystem.shoreService;
    dependency purpose from mission to BlueDogGoals::environmentalSampling;
    dependency products from acquireMeasurements to BlueDogMethaneScience::dissolvedMethane;
    dependency fluxProduct from acquireMeasurements to BlueDogMethaneScience::bubbleFlux;
    dependency temporalNeed from scheduleObservations to BlueDogMethaneMonitoring::eventCoverage;
    dependency spatialNeed from traverseAndLoiter to BlueDogMethaneMonitoring::spatialCoverage;
    dependency scienceQuality from assessData to BlueDogMethaneMonitoring::productValidity;
}
