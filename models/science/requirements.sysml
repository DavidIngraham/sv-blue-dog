package BlueDogScienceRequirements {
    private import BlueDogScience::*;
    private import DocumentQueries::*;
    requirement def <'SC-001'> CampaignPlan {
        doc /* Before release the investigator shall identify the reach, product, schedule, depth, tolerances, reference method and acceptance criteria. */
    }
    requirement campaignPlan : CampaignPlan;
    dependency campaignPlanNeed from campaignPlan to mission;
    satisfy campaignPlan by operations.investigator;
    verification def <'V-SC-001'> VerifyCampaignPlan {
        metadata plannedInspect : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::inspect; }
        doc /* Reject absent user agreement, unmatched reference support and incomplete limits before scheduling. */
        objective acceptance { verify BlueDogScienceRequirements::campaignPlan; }
    }

    requirement def <'SC-002'> ReachAdmission {
        doc /* The operator shall withhold launch or suspend sampling when the reviewed operating envelope, non-AIS hazard coverage or retrieval support is unavailable. */
    }
    requirement reachAdmission : ReachAdmission;
    dependency reachAdmissionNeed from reachAdmission to mission;
    satisfy reachAdmission by operations.dutyOperator;
    verification def <'V-SC-002'> VerifyReachAdmission {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Inject unseen traffic, lost watch, weather exceedance and link loss together. Demonstrate the site-specific abort and interception within energy and exposure bounds. */
        objective acceptance { verify BlueDogScienceRequirements::reachAdmission; }
    }

    requirement def <'SC-003'> ScheduledCoverage {
        doc /* The scheduler shall retain each planned window, including late, missed and rejected visits, across resets and service. */
    }
    requirement scheduledCoverage : ScheduledCoverage;
    dependency scheduledCoverageNeed from scheduledCoverage to mission;
    satisfy scheduledCoverage by vessel.core.vc1;
    verification def <'V-SC-003'> VerifyScheduledCoverage {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Replay duplicate visits, outage, abort and relaunch. Compare scheduled coverage and longest gap including both campaign ends with an independent timeline. */
        objective acceptance { verify BlueDogScienceRequirements::scheduledCoverage; }
    }

    requirement def <'SC-004'> ObservationIntegrity {
        doc /* The observing system shall bind each observation to time, position, depth, instrument, calibration, product, reference and quality disposition. */
    }
    requirement observationIntegrity : ObservationIntegrity;
    dependency observationIntegrityNeed from observationIntegrity to mission;
    satisfy observationIntegrity by vessel.instrument;
    verification def <'V-SC-004'> VerifyObservationIntegrity {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Remove each field, inject stale position and interrupt storage. Reconcile with independent records. Reject unmatched data from matched-window counts. */
        objective acceptance { verify BlueDogScienceRequirements::observationIntegrity; }
    }

    requirement def <'SC-005'> ScientificYield {
        doc /* Shore review shall count each accepted matched window once per product and report campaign energy, labour, full cost and gaps alongside yield. */
    }
    requirement scientificYield : ScientificYield;
    dependency scientificYieldNeed from scientificYield to mission;
    satisfy scientificYield by operations.shoreReview;
    verification def <'V-SC-005'> VerifyScientificYield {
        metadata plannedAnalyze : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::analyze; }
        doc /* Compare equal products and reference support. Include failed sorties. For zero accepted windows report undefined unit cost and energy. */
        objective acceptance { verify BlueDogScienceRequirements::scientificYield; }
    }

    requirement def <'SC-006'> ProtectedReturn {
        doc /* The controller shall preserve a conservative return and recovery reserve before releasing each optional leg. */
    }
    requirement protectedReturn : ProtectedReturn;
    dependency protectedReturnNeed from protectedReturn to mission;
    satisfy protectedReturn by vessel.core.vc1;
    verification def <'V-SC-006'> VerifyProtectedReturn {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Challenge equality, stale estimates, lost charging and increased current. Replay the full interval history including dock waits and restart. For self-deployment check both transit directions, headway lost on the return leg, missed windows and independent retrieval. */
        objective acceptance { verify BlueDogScienceRequirements::protectedReturn; }
    }

    requirement def <'SC-007'> Propulsion {
        doc /* The core shall support an optional ESC and inhibit motor drive without a fitted, authorized and healthy propulsion path. */
    }
    requirement propulsion : Propulsion;
    dependency propulsionNeed from propulsion to mission;
    satisfy propulsion by vessel.core.pd1;
    verification def <'V-SC-007'> VerifyPropulsion {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Exercise sail, assist and recovery, a frozen controller and an absent ESC. Demonstrate independent local isolation within one second and deliberate local reset before restart. */
        objective acceptance { verify BlueDogScienceRequirements::propulsion; }
    }

    requirement def <'SC-008'> ServiceIsolation {
        doc /* The vessel shall permit one operator to exchange a protected battery in 30 minutes with hand tools while preserving isolation, retention and sealing. */
    }
    requirement serviceIsolation : ServiceIsolation;
    dependency serviceIsolationNeed from serviceIsolation to mission;
    satisfy serviceIsolation by vessel;
    verification def <'V-SC-008'> VerifyServiceIsolation {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Verify storage, isolated exchange, charge only, powered diagnosis, recommissioning and operation. Inject backfeed and reset during service. Test the seal and controlled travel after replacement. */
        objective acceptance { verify BlueDogScienceRequirements::serviceIsolation; }
    }

    requirement def <'SC-009'> SupplyRecovery {
        doc /* Each affected rail shall stay inhibited after a trip until higher release limits hold continuously under load and the retry budget permits staged restart. */
    }
    requirement supplyRecovery : SupplyRecovery;
    dependency supplyRecoveryNeed from supplyRecovery to mission;
    satisfy supplyRecovery by vessel.core.pd1.ps1;
    verification def <'V-SC-009'> VerifySupplyRecovery {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Test weakest cell, rebound, stalled host, lost state and exhausted retries. Verify the local isolation latch survives reset. */
        objective acceptance { verify BlueDogScienceRequirements::supplyRecovery; }
    }

    requirement def <'SC-010'> DataService {
        doc /* The vessel shall report status every 30 seconds on a working link, preempt log batches for current traffic and resume retained transfers after outage. */
    }
    requirement dataService : DataService;
    dependency dataServiceNeed from dataService to mission;
    satisfy dataService by vessel.rotatingMast.gateway;
    verification def <'V-SC-010'> VerifyDataService {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Test low-power reporting and log retrieval over the rotating joint with intermittent contacts, backlog and storage resets. Verify sequence completeness. */
        objective acceptance { verify BlueDogScienceRequirements::dataService; }
    }

    requirement def <'SC-011'> FirmwareService {
        doc /* The vessel shall support signed over-the-air replacement and local rollback of every project image and each vendor image supporting field updates. */
    }
    requirement firmwareService : FirmwareService;
    dependency firmwareServiceNeed from firmwareService to mission;
    satisfy firmwareService by vessel.core;
    verification def <'V-SC-011'> VerifyFirmwareService {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Reconcile per-device revisions including boot stages and fitted options. Only documented unsupported vendor images are exempt. Interrupt each stage, lose LTE, force a failed trial and confirm independent recovery before reauthorization. */
        objective acceptance { verify BlueDogScienceRequirements::firmwareService; }
    }

    requirement def <'SC-012'> DockCharging {
        doc /* When dock charging is fitted the system shall accept charge only with confirmed capture, healthy supply, permissible dry pack conditions and inhibited motion. */
    }
    requirement dockCharging : DockCharging;
    dependency dockChargingNeed from dockCharging to mission;
    satisfy dockCharging by options.dock;
    verification def <'V-SC-012'> VerifyDockCharging {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Break capture, interrupt supply and vary temperature. Verify no fictitious recharge and no release into an unsafe leg. */
        objective acceptance { verify BlueDogScienceRequirements::dockCharging; }
    }

    requirement def <'SC-013'> Retrieval {
        doc /* Each campaign shall have a demonstrated retrieval method for loss of control, link, drive or orientation without reliance on optional self-recovery. */
    }
    requirement retrieval : Retrieval;
    dependency retrievalNeed from retrieval to mission;
    satisfy retrieval by operations.retrievalTeam;
    verification def <'V-SC-013'> VerifyRetrieval {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Demonstrate retrieval after inversion, failed steering and unpowered drift. Show the agreed response effort, access, personnel, interception and energy bounds. */
        objective acceptance { verify BlueDogScienceRequirements::retrieval; }
    }

    requirement def <'SC-014'> Packaging {
        doc /* One adult shall be able to transport, assemble, launch and retrieve the vessel and service the central sealed enclosure without damaging bonded structure. */
    }
    requirement packaging : Packaging;
    dependency packagingNeed from packaging to mission;
    satisfy packaging by vessel;
    verification def <'V-SC-014'> VerifyPackaging {
        metadata plannedInspect : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::inspect; }
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Inspect the complete loaded article, hatch and battery access. Print structural segments within the 250 mm cube and demonstrate handling and sealing with the payload fitted. */
        objective acceptance { verify BlueDogScienceRequirements::packaging; }
    }

    requirement def <'SC-015'> LabExchange {
        doc /* The vessel shall support workshop exchange of the isolated wet laboratory without disturbing the sealed electronics core. Exchange the nonstructural fairing without releasing the ballast, opening its cell or interrupting the permanent load path. Preserve specimens and records and verify watertightness before redeployment. */
    }
    requirement labExchange : LabExchange;
    dependency labExchangeNeed from labExchange to mission;
    satisfy labExchange by vessel;
    verification def <'V-SC-015'> VerifyLabExchange {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Exchange two unlike labs on a bench. Withdraw the F1 fixture to port or a tail aft without releasing the keel or ballast. Leak test the empty recess and header. Proof load the supported keel with the face removed. Test lost clamp, blank inhibition, repeat fit and cable clearance. Verify isolation, dry mating, keying, retention, contamination control, post-service leak tightness and data continuity. Test maximum wet load, leak, drag, trim and righting with each fit. */
        objective acceptance { verify BlueDogScienceRequirements::labExchange; }
    }

    requirement def <'SC-016'> LabIdentity {
        doc /* The controller shall require fresh commissioning after a change, reset or disconnect. It shall exclude unqualified records from live science credit and preserve their original identity for review. */
    }
    requirement labIdentity : LabIdentity;
    dependency labIdentityNeed from labIdentity to observationIntegrity;
    satisfy labIdentity by vessel.core.vc1;
    verification def <'V-SC-016'> VerifyLabIdentity {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Exchange, reconnect and restart mid-window. Inject a wrong module, expired calibration, missing manifest, duplicate and delayed old records. Require fresh checks, preserve gaps and prevent credit under a new installation. */
        objective acceptance { verify BlueDogScienceRequirements::labIdentity; }
    }

    requirement def <'SC-017'> WeedShedding {
        doc /* Provide a continuous swept path from the forebody down the assembled keel to the toe, including any removable seams. Keep ballast enclosed and fitted lab faces and blanks flush. Avoid weed traps at steering and any fitted propulsion interface. */
    }
    requirement weedShedding : WeedShedding;
    dependency weedNeed from weedShedding to mission;
    satisfy weedShedding by vessel;
    verification def <'V-SC-017'> VerifyWeedShedding {
        metadata plannedInspect : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::inspect; }
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Inspect each installed profile, seams, recessed fastener covers, blanks and steering sweep. Tow through representative vegetation at agreed speeds and heel, including turns. Record retained weed, control loss and obstructed sampling for each fit. Agree pass limits with the operator before testing. */
        objective acceptance { verify BlueDogScienceRequirements::weedShedding; }
    }

    requirement def <'SC-018'> ModularService {
        doc /* Remove and refit each service module from the bonded chassis without piercing the outer skin, opening unrelated sealed enclosures or disturbing the permanent glass structure. For a modular keel, keep hull, keel and reusable ballast shoe independently sealed throughout workshop transfer. Provide positive retention independent of the laboratory. */
    }
    requirement modularService : ModularService;
    dependency serviceNeed from modularService to packaging;
    satisfy modularService by vessel.chassis;
    dependency modularServiceTrial from modularService to BlueDogScience::options::modularKeel;
    verification def <'V-SC-018'> VerifyModularService {
        metadata plannedInspect : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::inspect; }
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Transfer the same identified ballast shoe between two compatible sealed keels on a cradle. Check independent leak tightness while apart. Challenge incompatible keys, partially retained pins, wear, power loss and interrupted service. Require fresh wet load and commissioning checks. Demonstrate access, disconnect and withdrawal for each installed module. Inspect blind seats and metal load paths. Refit, load test and leak test each affected boundary. Gauge the reserved pump space and withdrawal path with the pump absent and no discharge hole. */
        objective acceptance { verify BlueDogScienceRequirements::modularService; }
    }

    requirement def <'SC-019'> PassiveFlotation {
        doc /* With the main equipment compartment flooded, retain positive flotation without electrical power or pumping and keep the independent buoyancy, steering, lab and ballast boundaries isolated. */
    }
    requirement passiveFlotation : PassiveFlotation;
    dependency flotationNeed from passiveFlotation to retrieval;
    satisfy passiveFlotation by vessel.compartments;
    verification def <'V-SC-019'> VerifyPassiveFlotation {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        metadata screening : BlueDogScience::VirtualProbes {
            cases = "Passive Barrier";
        }
        doc /* Check leakage at seams and penetrations. With each declared load and power removed, flood the main compartment on a tether. Measure freeboard and trim, inspect adjacent volumes and demonstrate retrieval. Check free heel and trim with the lower keel sealed, then with a failed closure or steering barrier. For a split keel repeat with flooded socket clearances and independent keel or shoe failure. Evaluate inversion separately with declared wing buoyancy, water retention and load. Record stable attitudes and observe unpowered return from both sides without presuming self-righting. */
        objective acceptance { verify BlueDogScienceRequirements::passiveFlotation; }
    }

    requirement def <'SC-020'> IngressResponse {
        doc /* While powered, confirmed main bay ingress shall suspend sampling, retain the gap and request retrieval without relying on a pump. */
    }
    requirement ingressResponse : IngressResponse;
    dependency alarmNeed from ingressResponse to retrieval;
    dependency alarmProcedure from BlueDogScience::ingressResponse to ingressResponse;
    satisfy ingressResponse by vessel.core.vc1;
    verification def <'V-SC-020'> VerifyIngressResponse {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        metadata screening : BlueDogScience::VirtualProbes {
            cases = "Dry Leak Disconnected Link Restart StuckDry StuckWet";
        }
        doc /* Inject water during a sample, loss of the detector, loss of the reporting link and power cycling while wet. Observe alarm delivery or local recording, retrieval requests, inhibited sampling and the retained uncredited interval. */
        objective acceptance { verify BlueDogScienceRequirements::ingressResponse; }
    }

    requirement def <'SC-021'> ReachPackage {
        doc /* Shore review shall issue a versioned offline reach with survey provenance, frame, datum and validity. VC1 shall reject corrupt or incompatible packages. */
    }
    requirement reachPackage : ReachPackage;
    dependency reachPackageNeed from reachPackage to reachAdmission;
    satisfy reachPackage by operations.shoreReview;
    verification def <'V-SC-021'> VerifyReachPackage {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Alter bytes, exchange reaches, remove coverage and disconnect the network. */
        objective acceptance { verify BlueDogScienceRequirements::reachPackage; }
    }

    requirement def <'SC-022'> LevelService {
        doc /* The backend shall relay qualified USGS or USACE level observations with station, time, reference conversion and uncertainty. VC1 shall revert to a reviewed lower bound on expiry or inhibit if none remains. */
    }
    requirement levelService : LevelService;
    dependency levelServiceNeed from levelService to reachAdmission;
    satisfy levelService by operations.shoreReview;
    verification def <'V-SC-022'> VerifyLevelService {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Inject mismatched datum, stale, future, missing and reordered updates during falling stage and restart. */
        objective acceptance { verify BlueDogScienceRequirements::levelService; }
    }

    requirement def <'SC-023'> GeographicContainment {
        doc /* VC1 shall constrain manual, autonomous and avoidance maneuvers to reviewed water excluding land, structures, unknown coverage and prohibited vegetation over the swept footprint. */
    }
    requirement geographicContainment : GeographicContainment;
    dependency geographicContainmentNeed from geographicContainment to reachAdmission;
    satisfy geographicContainment by vessel.core.vc1;
    verification def <'V-SC-023'> VerifyGeographicContainment {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Challenge irregular banks, islands, vegetation, position error and conflicting traffic against independent truth. */
        objective acceptance { verify BlueDogScienceRequirements::geographicContainment; }
    }

    requirement def <'SC-024'> BottomClearance {
        doc /* VC1 shall preserve bottom clearance accounting for loading, motion, stage and survey uncertainty without requiring a sounder. */
    }
    requirement bottomClearance : BottomClearance;
    dependency bottomClearanceNeed from bottomClearance to reachAdmission;
    satisfy bottomClearance by vessel.core.vc1;
    verification def <'V-SC-024'> VerifyBottomClearance {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Sweep stage, load and swell through the clearance boundary and inject unseen chart errors. */
        objective acceptance { verify BlueDogScienceRequirements::bottomClearance; }
    }

    requirement def <'SC-025'> NavigableReturn {
        doc /* VC1 shall verify geographic feasibility and protected energy for outward and recovery routes before each optional leg and reassess during passage. */
    }
    requirement navigableReturn : NavigableReturn;
    dependency navigableReturnNeed from navigableReturn to protectedReturn;
    satisfy navigableReturn by vessel.core.vc1;
    verification def <'V-SC-025'> VerifyNavigableReturn {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Block the return corridor, increase adverse current and bracket reserve equality. */
        objective acceptance { verify BlueDogScienceRequirements::navigableReturn; }
    }

    requirement def <'SC-026'> GeographicRecovery {
        doc /* When no reviewed maneuver remains VC1 shall suspend sampling and request retrieval. Retain package, level basis, clearance and decision. */
    }
    requirement geographicRecovery : GeographicRecovery;
    dependency geographicRecoveryNeed from geographicRecovery to reachAdmission;
    satisfy geographicRecovery by vessel.core.vc1;
    verification def <'V-SC-026'> VerifyGeographicRecovery {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Replay GNSS outages and missing tiles. Check retained decisions and retrieval after restart. */
        objective acceptance { verify BlueDogScienceRequirements::geographicRecovery; }
    }

    requirement def <'SC-027'> NavigationResources {
        doc /* Geographic planning shall fit the allocated VC1 storage, RAM, control deadline and energy limits. */
    }
    requirement navigationResources : NavigationResources;
    dependency navigationResourcesNeed from navigationResources to reachAdmission;
    satisfy navigationResources by vessel.core.vc1;
    verification def <'V-SC-027'> VerifyNavigationResources {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Measure cold cache, replanning time and incremental energy on target hardware. */
        objective acceptance { verify BlueDogScienceRequirements::navigationResources; }
    }

    calc def Requirements :> Query {
        WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogScienceRequirements")), type = "RequirementUsage", exact = true)
    }
    calc def Coverage :> Query {
        Project(source = Requirements(), columns = (
            Column(name = "Requirement", path = "qualifiedName"),
            Column(name = "Verification", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1) }),
            Column(name = "Satisfaction", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1) })))
    }
    calc def Register :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogScienceRequirements")), type = "RequirementDefinition", exact = true), columns = (
            Column(name = "ID", path = "shortName"), Column(name = "Statement", path = "documentation")))
    }
    calc def Procedures :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogScienceRequirements")), type = "VerificationCaseDefinition", exact = true), columns = (
            Column(name = "ID", path = "shortName"), Column(name = "Planned check", path = "documentation")))
    }
    part def Obligations :> Document {
        attribute redefines title = "SC-01 system requirements";
        part entries : Table { calc rows : Register; }
    }
    part def Checks :> Document {
        attribute redefines title = "SC-01 verification plan";
        part entries : Table { calc rows : Procedures; }
    }
}
