package BlueDogScience {
    private import ScalarValues::*;
    private import BlueDogConfigurationInstalledStorage::*;
    doc /* Active project baseline SC-01. Mission selection 16 December 2026.
     * All numerical campaign inputs are sensitivity cases. The operating site,
     * payload, performance limits and acceptance evidence remain open. */
    part mission {
        attribute identifier : String = "SC-01";
        attribute outcome : String = "Repeat reference-supported observations in a Columbia River reach for weeks. Preserve usable observations and report gaps, uncertainty, service effort and cost.";
        attribute priority : String = "Harmful algal bloom ecology. Methane concentration and flux are separate optional products.";
        attribute success : String = "Compare like products by accepted matched windows, longest gap, campaign cost and energy per accepted window. Retain failed sorties in the denominator of coverage and the numerator of cost.";
        attribute limits : String = "Identify users, site and product before fixing depth, position, timing, accuracy, allowable gaps, affordability or duration. No water trial or unattended operation is authorized.";
        ref part campaign = BlueDogPersistentMonitoring::mission;
    }
    dependency purpose from mission to BlueDogGoals::environmentalSampling;
    dependency science from mission to BlueDogHABScience::questions;
    dependency alternatives from mission to BlueDogMethaneScience::questions;
    action def Survey {
        action agreeProductAndReference;
        then action admitReachAndRecovery;
        then action traverseOrHold;
        then action recordWindow;
        then action returnOrService;
        then action reconcileReferencesAndCosts;
        doc /* Repeat the traverse and observation for remaining windows while
         * authority holds. Record rejected windows and unserved intervals even
         * after recovery. A lost reference never becomes a successful sample. */
    }
    action pilot : Survey;
    dependency campaignScenario from Survey to mission;
    part operations {
        part investigator;
        part dutyOperator;
        part scheduler;
        part acquisition;
        part shoreReview;
        part retrievalTeam;
        part workshopTechnician;
    }
    allocate pilot.agreeProductAndReference to operations.investigator;
    allocate pilot.admitReachAndRecovery to operations.dutyOperator;
    allocate pilot.traverseOrHold to operations.scheduler;
    allocate pilot.recordWindow to operations.acquisition;
    allocate pilot.returnOrService to operations.retrievalTeam;
    allocate pilot.reconcileReferencesAndCosts to operations.shoreReview;
    dependency pilotNeed from pilot to mission;

    item def WindowRecord {
        attribute campaignId : String;
        attribute windowId : String;
        attribute productId : String;
        attribute moduleSerial : String;
        attribute installation : Integer;
        attribute sequenceNumber : Integer;
        attribute manifestId : String;
        attribute rawRecordId : String;
        attribute channelId : String;
        attribute rawValue : Real[0..1];
        attribute unitCode : String;
        attribute specimenId : String[0..1];
        attribute deviceSerial : String;
        attribute calibrationId : String;
        attribute timeUtc : String;
        attribute latitudeDeg : Real;
        attribute longitudeDeg : Real;
        attribute depthM : Real;
        attribute referenceId : String;
        attribute qualityDisposition : String;
        attribute missingReason : String;
        doc /* WGS84, depth positive down from the local water surface.
         * Unknown observations carry an explicit missing reason, never a zero
         * substitute. One row per channel with a monotonically increasing
         * sequence per installation. VC1 joins acquisition UTC to navigation
         * and depth before shore review adds the reference and disposition.
         * Preserve original timestamps, provenance and raw data. */
    }
    port def Recorder { in item record : WindowRecord; }
    part def Core :> BlueDogChassis::DryPod {
        part vc1 {
            port payload : Recorder;
            port labService : BlueDogWetLabs::Service;
            port supply : BlueDogPowerSupervisor::HostPort;
            attribute processor : String = "STM32U575 candidate. Local journal and industrial removable storage.";
        }
        part pd1 {
            port labSupply : BlueDogWetLabs::Feed;
            part ps1 : BlueDogPowerSupervisor::BankSupervisor {
                ref part :>> source = BlueDogScience::trialPack;
            }
            attribute interfaces : String = "Isolated switched payload supply, monitored drive branch and rotary coupler. Direct local power inhibit independent of command wiring.";
        }
        interface supervisor : BlueDogPowerSupervisor::PowerLink connect vc1.supply to pd1.ps1.localHost;
        doc /* One sealed serviceable core. Keep magnetic sensing away from
         * motor currents. Compare CAN with differential serial at equal load
         * before fixing connectors. No installed communication savings. */
    }
    part trialPack : Pack {
        attribute :>> parallelCount = 8;
        attribute :>> supportKg = 0.60;
        attribute :>> currentLimitA = 10;
        doc /* Removable 4S8P mass and energy probe only. Support and current
         * are trial assumptions. No installed pack, ESC or thermal rating. */
    }
    part vessel {
        part core : Core;
        ref part battery = trialPack;
        part hull : BlueDogScienceHull::Parent;
        part chassis : BlueDogChassis::Backbone;
        part compartments : BlueDogChassis::Boundaries;
        part leakMonitor;
        part wingDrive : BlueDogChassis::DryPod;
        part rudderDrive : BlueDogChassis::DryPod;
        part navigation : BlueDogChassis::DryPod {
            attribute selection : String = "MAX-M10S GNSS and attitude sensing. Verify compass placement away from drive currents.";
        }
        part rotatingMast {
            ref part ais = BlueDogAisConfiguration::n1;
            part wind;
            part gateway;
            attribute radio : String = "SARA-R510S-01B LTE-M, optional switched ExpressLRS, two-wire rotary link candidate";
        }
        part labCarrier : BlueDogWetLabs::Carrier;
        part instrument : BlueDogWetLabs::WetLab;
        connect labCarrier.seat to instrument.foot;
        connect core.pd1.labSupply to instrument.supply;
        interface service : BlueDogWetLabs::LabService connect core.vc1.labService to instrument.service;
        flow observation from instrument.data.record to core.vc1.payload.record;
        part propulsionInterface;
        attribute onboardTrafficSource : String = "AIS only. No cameras, inference computer or independent recovery stack.";
        attribute mode : String = "Sail by default. Optional ESC for permitted hybrid or recovery use. No propulsion credit until installed and tested.";
    }
    part options {
        part motorAndESC : BlueDogChassis::DryPod;
        part solar;
        part dock;
        doc /* Alternatives. Dock capture, shore supply and harvested energy
         * require separate installed evidence. No default generation credit. */
    }
    dependency pilotCoverage from operations::scheduler to BlueDogPersistentMonitoring::scheduleObservations;
    dependency shoreEvidence from operations::shoreReview to BlueDogPersistentMonitoring::assessData;
    dependency acquisitionMethod from vessel::instrument to BlueDogWetLabs::Commissionable;
    dependency workshopConfiguration from pilot to BlueDogWetLabs::exchange;
    dependency bondedFrame from vessel::chassis to vessel::hull;
    dependency keelSupport from vessel::chassis::keelBox to vessel::compartments::ballastCell;
    dependency removablePower from vessel::battery to vessel::chassis::batteryCradle;
    dependency mastSupport from vessel::wingDrive to vessel::chassis::mastTube;
    dependency steeringSupport from vessel::rudderDrive to vessel::chassis::stockTube;
    dependency coreSeat from vessel::core to vessel::chassis::portRail;
    dependency navigationSeat from vessel::navigation to vessel::chassis::sensorBay;
    dependency futureDrive from options::motorAndESC to vessel::chassis::auxiliaryDriveMount;
    dependency waterAlarm from vessel::leakMonitor to vessel::core::vc1;
    dependency monitoredSpace from vessel::leakMonitor to vessel::chassis::sump;
    dependency isolation from vessel::compartments to vessel::chassis;
    dependency labTrunk from vessel::labCarrier to vessel::compartments::labTrunk;
    dependency massProvision from BlueDogChassis::allowance to vessel::chassis;
    action ingressResponse {
        action detectWater;
        then action suspendAndReport;
        then action arrangeRecovery;
        doc /* Detect water in the equipment bay. Suspend sampling and
         * request retrieval on confirmed ingress. Preserve gaps. Do not
         * assume a pump or a powered response after loss of supply. */
    }
    allocate ingressResponse.detectWater to vessel.leakMonitor;
    allocate ingressResponse.suspendAndReport to vessel.core.vc1;
    allocate ingressResponse.arrangeRecovery to operations.retrievalTeam;
    dependency ingressScenario from ingressResponse to pilot;
    dependency deployment from vessel to mission;
    dependency docking from options to BlueDogDockMission::operatingConcept;
    allocate operations.scheduler to vessel.core.vc1;
    allocate operations.acquisition to vessel.instrument;
    dependency powerService from vessel to BlueDogConfigurationInstalledStorage::ExchangePermitted;
    dependency restart from vessel to BlueDogConfigurationInstalledStorage::SupplyQualified;

    calc def AdmitSortie {
        in reviewedReach : Boolean;
        in nonAisWatch : Boolean;
        in recoveryReady : Boolean;
        in healthy : Boolean;
        in operatorReady : Boolean;
        in finiteBound : Boolean;
        in usableWh : Real;
        in nextSegmentWh : Real;
        in returnWh : Real;
        in reserveWh : Real;
        return permitted : Boolean = reviewedReach and nonAisWatch and recoveryReady
            and healthy and operatorReady and finiteBound and nextSegmentWh >= 0
            and returnWh >= 0 and reserveWh > 0
            and usableWh > nextSegmentWh + returnWh + reserveWh;
        doc /* Recheck before launch and each segment. Lost or stale inputs
         * revoke discretionary progression. Execute the reviewed local
         * contingency for the reach and preserve retrieval capability.
         * No credit for an unconfirmed dock, future sun or unfitted motor. */
    }
    calc def AcceptWindow {
        in scheduled : Boolean;
        in firstCredit : Boolean;
        in positionAndDepth : Boolean;
        in dwellAndTime : Boolean;
        in instrumentValid : Boolean;
        in traceable : Boolean;
        in matchedReference : Boolean;
        in qualityAccepted : Boolean;
        return accepted : Boolean = scheduled and firstCredit and positionAndDepth
            and dwellAndTime and instrumentValid and traceable and matchedReference and qualityAccepted;
        doc /* Count at most one matched observation per product and scheduled
         * window in this pilot. Unknown, stale or disputed evidence is false.
         * Live wet-lab traceability requires BlueDogWetLabs::EligibleRecord.
         * A vial collection is not a completed laboratory analysis. */
    }
    calc def EnableAssist {
        in permittedMode : Boolean;
        in fitted : Boolean;
        in driveEligible : Boolean;
        in freshAuthority : Boolean;
        in withinEnergyPlan : Boolean;
        return enabled : Boolean = permittedMode and fitted and driveEligible and
            freshAuthority and withinEnergyPlan;
        doc /* Hybrid or powered recovery mode only. Require PS1 interlocks,
         * valid command ownership and a mode-specific return energy plan.
         * An abort does not automatically arm the motor. */
    }
    calc def AcceptCharge {
        in captureConfirmed : Boolean;
        in chargerHealthy : Boolean;
        in packAllowsCharge : Boolean;
        in dry : Boolean;
        in motionIsolated : Boolean;
        return ready : Boolean = captureConfirmed and chargerHealthy and
            packAllowsCharge and dry and motionIsolated;
        doc /* Dock mode only. Record delivered energy independently. A
         * connection or power restoration cannot reset stored energy. */
    }
}
