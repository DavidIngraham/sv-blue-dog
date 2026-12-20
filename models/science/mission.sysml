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
    action compileReach;
    action relayLevel;
    action planRoute;
    action guardManeuver;
    allocate compileReach to operations.shoreReview;
    allocate relayLevel to operations.shoreReview;
    allocate planRoute to vessel.core.vc1;
    allocate guardManeuver to vessel.core.vc1;
    dependency chartInput from planRoute to compileReach;
    dependency stageInput from planRoute to relayLevel;
    dependency routeCheck from guardManeuver to planRoute;
    dependency traverseGuard from Survey::traverseOrHold to guardManeuver;
    part bridgeToLyle {
        doc /* Offline SC-01 simulation fixture along the Columbia from the
         * Hood River bridge to the Klickitat mouth at Lyle. Locations are
         * trial origins on charted water. Resolve their WGS84 longitude and
         * latitude through the named source manifest. Motion uses metres
         * east, north and up about the selected origin. The regional terrain
         * and imagery are for the operator's view. The complete navigation
         * package stays onboard, with bounded indexing and working tiles.
         * A chart route alone never releases a leg. Neither
         * photographic water color nor terrain height establishes clearance.
         * No campaign admission or continuous transit authority. */
        attribute sourceManifest : String = "evidence/course/hood-lyle/sources.json";
        attribute initialScene : String = "Hood River Bridge";
        attribute reachId : Integer = 20261219;
        attribute chartReference : Integer = 77;
        attribute revision : Integer = 1;
        attribute validFromUtcS : Integer = 1800000000;
        attribute validToUtcS : Integer = 1800086400;
        doc /* Reference 77 denotes this trial's lower-bound ENC depths
         * only. The validity interval exercises a synthetic UTC clock.
         * It does not certify a survey date or establish a gauge transfer. */
    }
    dependency localChart from bridgeToLyle to compileReach;
    dependency localGuard from bridgeToLyle to guardManeuver;
    dependency localMargins from bridgeToLyle to geographicTrial;
    part geographicTrial {
        doc /* Synthetic ENU sensitivity only. Fall bounds stage loss through return.
         * Motion includes swell and loading. No sounder or live gauge assumed. */
        attribute motionM : Real = 0.18;
        attribute clearanceM : Real = 0.2;
        attribute horizontalM : Real = 2;
        attribute surveyErrorM : Real = 0.1;
        attribute offlineStageM : Real = -0.35;
        attribute fallMPerHour : Real = 0.3;
        attribute durationS : Real = 900;
        attribute progressMps : Real = 0.55;
        attribute sailingW : Real = 6;
        attribute maneuverWh : Real = 0.01;
    }
    part operations {
        part investigator;
        part dutyOperator;
        part scheduler;
        part acquisition;
        part shoreReview {
            part station {
                part recordStore;
                part accessService;
                part localGateway;
                part chartPreparation;
                part approval;
                part publication;
                doc /* The same service can operate locally with no remote server.
                 * The local LoRa gateway and the vessel's independent LoRa
                 * endpoint are proposed equipment. Hardware, range, timing,
                 * power and installed coverage remain to be demonstrated. */
            }
            part administrator;
            part publicReader;
        }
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
    port def Rail {
        doc /* A supply and its return. Connections describe conductors,
         * not proof of current capability or one-way energy transfer. */
    }
    port def Protected4S :> Rail;
    port def SwitchedVM :> Rail;
    port def Service5V :> Rail;
    port def Navigation3V3 :> Rail;
    port def AlwaysOn3V3 :> Rail;
    port def Permit;
    part def ServoInput {
        attribute motor : String = BlueDogScienceBudget::servoHardware.motorSku;
        attribute pwmFrequencyHz : Real = BlueDogScienceBudget::servoHardware.pwmHz;
        attribute vectorLimitV : Real = BlueDogScienceBudget::servoHardware.voltageLimitV;
        attribute commandLimitA : Real = BlueDogScienceBudget::servoHardware.commandA;
        attribute peakLimitA : Real = BlueDogScienceBudget::servoHardware.phaseLimitA;
        attribute positiveTripA : Real = BlueDogScienceBudget::servoHardware.tripA;
        attribute reduction : Real;
        doc /* J2 TX to host RX, RX from host TX, active-high PERMIT and
         * common return. No UART or PERMIT drive while VIN is absent.
         * Both J1 feeds are shared. Never infer stop closure from VM. */
        port logic4S : ~Protected4S;
        port motorVM : ~SwitchedVM;
        part localBuck {
            port vin : ~Protected4S;
            port logic : AlwaysOn3V3;
        }
        part localLatch {
            port vdd : ~AlwaysOn3V3;
            port enable : Permit;
        }
        part bridge {
            port vm : ~SwitchedVM;
            port inhibitChain : ~Permit;
        }
        connect logic4S to localBuck.vin;
        connect localBuck.logic to localLatch.vdd;
        part localBrake {
            doc /* S1 D.3 U9 senses the interrupted rail independently of
             * logic power. Q1 connects R38 through R41 to the common return.
             * This branch dissipates returned energy even with J50 open.
             * No qualified thermal capacity or charger function. */
            port vm : ~SwitchedVM;
            attribute thresholdV : Real = BlueDogScienceBudget::servoHardware.riseV;
            attribute loadOhm : Real = BlueDogScienceBudget::servoHardware.bankOhm;
        }
        connect motorVM to localBrake.vm;
        connect motorVM to bridge.vm;
        connect localLatch.enable to bridge.inhibitChain;
        doc /* S1 direct 4S candidate. J1.1 feeds TPS560430X and J1.3
         * feeds DRV8313. Common return. VM may rise on backdrive. Require
         * local PERMIT, WAKE and fresh ARM. No V2 motor qualification. */
    }
    part def Core :> BlueDogChassis::DryPod {
        part vc1 {
            port host5V : ~Service5V;
            metadata twin : SimulationBinding {
                key = "controller";
                signals = "command.mode command.fault supervisor.enabled";
                units = "enum enum bool";
            }
            port payload : Recorder;
            port labService : BlueDogWetLabs::Service;
            port supply : BlueDogPowerSupervisor::HostPort;
            attribute processor : String = "STM32U575 candidate. Local journal and industrial removable storage.";
        }
        part pd1 {
            port portJ10 : ~BlueDogScienceSolar::Lane;
            port starboardJ11 : ~BlueDogScienceSolar::Lane;
            port packJ1 : ~Protected4S;
            port hostJ42 : Service5V;
            port navJ43 : Navigation3V3;
            port mastJ44 : Service5V;
            port escJ41 : Protected4S;
            port wingLogic : Protected4S;
            port helmLogic : Protected4S;
            port wingVM : SwitchedVM;
            port helmVM : SwitchedVM;
            part solarCharger : BlueDogScienceSolar::DeckCharger;
            part bank {
                port battery : ~Protected4S;
                port solar : ~Protected4S;
                port bus4S : Protected4S;
                attribute lowV : Real = trialPack.lowVoltage;
                attribute highV : Real = trialPack.highVoltage;
                doc /* BANK may be live from F20 after J1 opens. Isolate both
                 * sources for service. BQ76922 pack protection stays external. */
            }
            part alwaysOnU1 {
                port vin : ~Protected4S;
                port aon : AlwaysOn3V3;
            }
            part buck5V {
                port vin : ~Protected4S;
                port shared5V : Service5V;
                doc /* TPS62932 U40. HOST_EN or RADIO_EN. 2 A combined. */
            }
            part hostGate { port vin : ~Service5V; port host : Service5V; }
            part mastGate { port vin : ~Service5V; port rotary : Service5V; }
            part navBuckAndGate {
                port vin : ~Protected4S;
                port nav : Navigation3V3;
                doc /* U41 and Q43 follow NAV_EN. */
            }
            part axisFeed {
                port vin : ~Protected4S;
                port logic4S : Protected4S;
                doc /* F50 and Q50 supply AXIS_4S when LOGIC_EN is asserted. */
            }
            part driveLatch {
                port vin : ~Protected4S;
                port permit : ~Permit;
                port switched : SwitchedVM;
                doc /* PS1 U6, F52 and Q52. Reset dominant, fresh ARM required. */
            }
            part stopJ50 {
                port loopOut : ~SwitchedVM;
                port vm : SwitchedVM;
                doc /* External physical interruption. Releasing the stop does
                 * not grant authority. Check regenerative voltage at both S1s. */
            }
            part escGateAndStop {
                port vin : ~Protected4S;
                port interrupted : Protected4S;
                doc /* F41, Q41 and independent J40 external interruption.
                 * ESC_EN is separate from DRIVE_EN. */
            }
            part isolatedLab {
                port vin : ~Protected4S;
                port floating12V : BlueDogWetLabs::Feed;
                doc /* F51, Q51, REC15E-2412SZ U51 and F53. LAB_EN gates
                 * the primary. Keep LAB_RTN isolated through telemetry. */
            }
            connect portJ10 to solarCharger.portInput;
            connect starboardJ11 to solarCharger.starboardInput;
            connect packJ1 to bank.battery;
            connect solarCharger.chargeF20 to bank.solar;
            connect bank.bus4S to alwaysOnU1.vin;
            connect alwaysOnU1.aon to ps1.supply3V3;
            connect bank.bus4S to buck5V.vin;
            connect buck5V.shared5V to hostGate.vin;
            connect buck5V.shared5V to mastGate.vin;
            connect hostGate.host to hostJ42;
            connect mastGate.rotary to mastJ44;
            connect bank.bus4S to navBuckAndGate.vin;
            connect navBuckAndGate.nav to navJ43;
            connect bank.bus4S to axisFeed.vin;
            connect axisFeed.logic4S to wingLogic;
            connect axisFeed.logic4S to helmLogic;
            connect axisFeed.logic4S to driveLatch.vin;
            connect ps1.drivePermission to driveLatch.permit;
            connect driveLatch.switched to stopJ50.loopOut;
            connect stopJ50.vm to wingVM;
            connect stopJ50.vm to helmVM;
            connect bank.bus4S to escGateAndStop.vin;
            connect escGateAndStop.interrupted to escJ41;
            connect bank.bus4S to isolatedLab.vin;
            connect isolatedLab.floating12V to labSupply;
            port labSupply : BlueDogWetLabs::Feed;
            part ps1 : BlueDogPowerSupervisor::BankSupervisor {
                port supply3V3 : ~AlwaysOn3V3;
                port drivePermission : Permit;
                ref part :>> source = BlueDogScience::trialPack;
            }
            attribute interfaces : String = "Isolated switched payload supply, monitored drive branch and rotary coupler. Direct local power inhibit independent of command wiring.";
        }
        connect pd1.hostJ42 to vc1.host5V;
        interface supervisor : BlueDogPowerSupervisor::PowerLink connect vc1.supply to pd1.ps1.localHost;
        doc /* One sealed serviceable core. Keep magnetic sensing away from
         * motor currents. Compare CAN with differential serial at equal load
         * before fixing connectors. No installed communication savings. */
    }
    part trialPack : Pack {
        port protectedBus : Protected4S;
        attribute :>> parallelCount = 8;
        attribute :>> supportKg = 0.60;
        attribute :>> currentLimitA = 10;
        doc /* Removable 4S8P mass and energy probe only. Support and current
         * are trial assumptions. No installed pack, ESC or thermal rating. */
    }
    metadata def SimulationBinding {
        attribute key : String;
        attribute signals : String;
        attribute units : String;
        doc /* Ordered minimum telemetry contract for the H1 simulation.
         * Each signal path has a corresponding unit or value kind. */
    }
    metadata def VirtualProbes {
        attribute cases : String;
    }
    part vessel {
        part core : Core;
        part deckSolar : BlueDogScienceSolar::DeckArray;
        connect deckSolar.portLane to core.pd1.portJ10;
        connect deckSolar.starboardLane to core.pd1.starboardJ11;
        ref part battery = trialPack {
            metadata twin : SimulationBinding {
                key = "battery";
                signals = "energy_j dynamic_power.watts.battery";
                units = "J W";
            }
        }
        part hull : BlueDogScienceHull::Parent {
            metadata twin : SimulationBinding {
                key = "hull";
                signals = "p.2 roll forces_flu.flotation.force.2";
                units = "m rad N";
            }
        }
        part chassis : BlueDogChassis::Backbone;
        part compartments : BlueDogChassis::Boundaries {
            metadata twin : SimulationBinding {
                key = "compartments";
                signals = "ingress.main_m3 ingress.steering_m3 ingress.inflow_m3_s ingress.freeboard_m";
                units = "m³ m³ m³/s m";
            }
        }
        part leakMonitor {
            metadata twin : SimulationBinding {
                key = "monitor";
                signals = "ingress.contact ingress.depth_m ingress.watch_wh";
                units = "bool m Wh";
            }
        }
        part wingDrive : BlueDogChassis::DryPod {
            part s1 : ServoInput { attribute :>> reduction = BlueDogScienceBudget::servoHardware.wingRatio; }
            metadata twin : SimulationBinding {
                key = "wing";
                signals = "worm.busW encoder";
                units = "W rad";
            }
        }
        part rudderDrive : BlueDogChassis::DryPod {
            part s1 : ServoInput { attribute :>> reduction = BlueDogScienceBudget::servoHardware.helmRatio; }
            metadata twin : SimulationBinding {
                key = "helm";
                signals = "helm_drive.busW rudder";
                units = "W rad";
            }
        }
        part navigation : BlueDogChassis::DryPod {
            port nav3V3 : ~Navigation3V3;
            metadata twin : SimulationBinding {
                key = "navigation";
                signals = "estimate.yaw estimate.nav_valid";
                units = "rad bool";
            }
            attribute selection : String = "MAX-M10S GNSS and attitude sensing. Verify compass placement away from drive currents.";
        }
        part rotatingMast {
            port rotary5V : ~Service5V;
            ref part ais = BlueDogAisConfiguration::n1;
            part wind {
                metadata twin : SimulationBinding {
                    key = "wind";
                    signals = "wind.0 wind.1";
                    units = "m/s m/s";
                }
            }
            part gateway {
                part cellular;
                part localRadio;
                doc /* The local LoRa endpoint is separate from AIS and the
                 * optional ExpressLRS receiver. Neither an outage nor a change
                 * of transport transfers ownership of the vessel. The LoRa
                 * radio, antenna, harness and energy have no installation credit. */
            }
            attribute radio : String = "SARA-R510S-01B LTE-M, independent local LoRa fallback, optional switched ExpressLRS, two-wire rotary link candidate";
        }
        part labCarrier : BlueDogWetLabs::Carrier;
        part instrument : BlueDogWetLabs::WetLab;
        connect labCarrier.seat to instrument.foot;
        connect core.pd1.labSupply to instrument.supply;
        interface service : BlueDogWetLabs::LabService connect core.vc1.labService to instrument.service;
        flow observation from instrument.data.record to core.vc1.payload.record;
        part propulsionInterface { port escSupply : ~Protected4S; }
        connect battery.protectedBus to core.pd1.packJ1;
        connect core.pd1.wingLogic to wingDrive.s1.logic4S;
        connect core.pd1.wingVM to wingDrive.s1.motorVM;
        connect core.pd1.helmLogic to rudderDrive.s1.logic4S;
        connect core.pd1.helmVM to rudderDrive.s1.motorVM;
        connect core.pd1.navJ43 to navigation.nav3V3;
        connect core.pd1.mastJ44 to rotatingMast.rotary5V;
        connect core.pd1.escJ41 to propulsionInterface.escSupply;
        attribute onboardTrafficSource : String = "AIS only. No cameras, inference computer or independent recovery stack.";
        attribute mode : String = "Sail by default. Optional ESC for permitted hybrid or recovery use. No propulsion credit until installed and tested.";
    }
    part options {
        part modularKeel : BlueDogKeels::Modular;
        ref part integralTail = BlueDogKeels::integral;
        part motorAndESC : BlueDogChassis::DryPod;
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
    dependency instrumentSeat from vessel::instrument::sealedShoe to vessel::labCarrier::fairing::closedCup;
    dependency profile from vessel::instrument::conformalFace to vessel::hull;
    dependency fixedBoundary from vessel::labCarrier::fairing::sealedHeader to vessel::labCarrier::sealedFeedthrough;
    dependency labTrunk from vessel::labCarrier to vessel::compartments::labTrunk;
    dependency massProvision from BlueDogChassis::allowance to vessel::chassis;
    action ingressResponse {
        metadata twin : SimulationBinding {
            key = "ingress";
            signals = "ingress.missed_slots ingress.powered ingress.requested_ms";
            units = "count bool ms";
        }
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
    part ingressTrial {
        doc /* H1 virtual sensitivity inputs only. No installed detector
         * rating or departure rule. Vented equivalent rectangular spaces.
         * Exercise a discontinuous detector as an independent fault and
         * evaluate conservative retrieval on loss of monitoring. Watch
         * consumption is a share of controlW, never an extra load.
         * A sample in progress at confirmation is an uncredited gap.
         * Restart wet retains the request and gap for this trial. */
        attribute openingMm2 : Real = 350;
        attribute transferMm2 : Real = 150;
        attribute discharge : Real = 0.62;
        attribute thresholdM : Real = 0.002;
        attribute releaseM : Real = 0.001;
        attribute confirmationMs : Integer = 300;
        attribute watchW : Real = 0.015;
        attribute durationS : Integer = 24;
        attribute launchMps : Real = 0.30;
        attribute onsetSlot : Integer = 2;
        attribute interruptSlot : Integer = 5;
        attribute cycleMs : Integer = 1000;
        attribute detectorX : Real = -0.05;
        attribute detectorY : Real = 0.0;
    }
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
    view PowerDistribution : StandardViewDefinitions::InterconnectionView {
        expose Core::pd1;
        filter @SysML::PartUsage or @SysML::PortUsage or @SysML::ConnectionUsage;
    }
    view ServoPower : StandardViewDefinitions::InterconnectionView {
        expose ServoInput;
    }
}
