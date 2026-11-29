package BlueDogConfigurationPerceptionArchitecture {
    private import ScalarValues::*;
    private import SI::*;
    doc /* Current primary perception candidates, 29 November 2026. Owner excludes
     * Luxonis from further candidate development: explicit camera/pipeline control
     * and cost are priorities. SC-01/02/03 remain historical comparisons only.
     * Study configurations extend IC-01; no installed equipment or sizing adoption. */
    part intent {
        attribute luxonisEligible : Boolean = false;
        attribute preferredBenchCandidate : String = "PER-C6490 selected installation";
        attribute hardwareSelected : Boolean = true;
        attribute scope : String = "Primary traffic observation; no independent recovery credit";
        doc /* Control means sensor mode, exposure/gain limits, focus, frame timing,
         * crop/ISP tuning, model weights/precision, scheduling, raw evidence and
         * timestamps are inspectable/configurable. Hailo/QNN compilation and
         * firmware remain vendor-dependent: this is not an all-open-source claim.
         * All bearings remain in scope. AIS is complementary, not a substitute
         * for non-cooperative detection. Metric range/closing speed remain open. */
    }
    part def Camera {
        attribute widthPx : Real;
        attribute heightPx : Real;
        attribute horizontalFovDeg : Real;
        attribute priceBasisUsd : Real;
        attribute sensorMassKg : Real;
    }
    part wide : Camera {
        attribute :>> widthPx = 4608;
        attribute :>> heightPx = 2592;
        attribute :>> horizontalFovDeg = 102;
        attribute :>> priceBasisUsd = 35;
        attribute :>> sensorMassKg = 0.004;
        doc /* Raspberry Pi Camera Module 3 Wide IMX708, visible-light IR-cut version.
         * 120 degrees is DIAGONAL, 102 horizontal. Rolling shutter, RAW10, manual
         * exposure/gain/focus through libcamera/Picamera2; calibrate installed optics.
         * Published sensor modes: full 4608x2592 at 14.35 fps; full-FOV binned
         * 2304x1296 at 56.03 fps. Not a dual-camera sustained-throughput guarantee.
         * $35 manufacturer price basis, not a delivered installation quote.
         * Sources: https://www.raspberrypi.com/documentation/accessories/camera.html
         * https://www.raspberrypi.com/documentation/computers/compute-module.html
         * https://www.raspberrypi.com/news/new-autofocus-camera-modules/ */
    }
    part standardCamera : Camera {
        attribute :>> widthPx = wide.widthPx;
        attribute :>> heightPx = wide.heightPx;
        attribute :>> horizontalFovDeg = 66;
        attribute :>> priceBasisUsd = 25;
        attribute :>> sensorMassKg = wide.sensorMassKg;
        doc /* Standard Camera Module 3 SC0872; manufacturer compatibility list for
         * RUBIK Pi supports this 75-degree DIAGONAL version, not Wide/NoIR.
         * https://www.thundercomm.com/rubik-pi-3/en/docs/peripheral-compatibility-list/ */
    }
    part economics {
        attribute pi5TwoGbUsd : Real = 77.5;
        attribute hailo13TopsHatUsd : Real = 70;
        attribute rubikPiLaunchUsd : Real = 179;
        attribute rubikCurrentPriceBasisConfirmed : Boolean = false;
        doc /* Pi5 2GB: manufacturer 2026-10-01 price notice; 2GB sufficiency under
         * simultaneous camera buffering, inference and logging must be measured.
         * HAT+: current manufacturer starting price, 13 TOPS Hailo-8L.
         * RUBIK: manufacturer 2025-01-07 launch reference only; current store quote
         * unavailable during review. Compare partial hardware subtotals, excluding
         * storage, coolers, cables, DC conversion, AIS, IMU, enclosures/windows,
         * mounts, recovery, tax/shipping and engineering effort.
         * https://www.raspberrypi.com/news/price-increases-for-2gb-raspberry-pi-4-and-raspberry-pi-5/
         * https://www.raspberrypi.com/products/ai-hat/
         * https://www.thundercomm.com/rubik-pi-3-ces-2025/ */
    }
    part loadStudy {
        attribute cameraRailW : Real = 1;
        attribute cameraPowerSweepW : Real [3] ordered = (0.5,1,1.5);
        attribute attitudeInterfaceW : Real = 0.2;
        attribute aisRailW : Real = BlueDogConfigurationSensingEquipment::budgetBasis.aisSupplierMaxW;
        attribute conversionEfficiency : Real = BlueDogConfigurationSensingEquipment::supportAllowances.conversionEfficiency;
        doc /* UNMEASURED power targets, not manufacturer limits. Pi+Hailo node
         * complete compute rail 5/8 W; QCS6490 node 3/6 W. Each includes host,
         * NPU, memory/storage, Ethernet and cooling; camera rails are separate.
         * Camera 0.5/1/1.5 W sweep is sensitivity, not a bound. 0.2 W is an
         * added attitude/timestamp interface target. No OAK streaming, encoder,
         * USB hub or extra Pi host is retained. Existing base/wind loads remain.
         * Heating/washing, lighting, installation leakage, switch for three nodes
         * and recovery loads are unresolved; not assigned zero installed demand. */
    }
    part def Candidate {
        attribute id : String;
        ref part camera : Camera;
        attribute cameras : Real;
        attribute nodes : Real;
        attribute exposedCsiPortsPerNode : Real = 2;
        attribute nodePriceBasisUsd : Real;
        attribute nodeRailLowW : Real;
        attribute nodeRailHighW : Real;
        attribute documentedCameraSupport : Boolean;
        attribute currentPublishedNodePriceBasis : Boolean;
        attribute installedBudgetComplete : Boolean = false;
        attribute evidenceAccepted : Boolean = false;
        part lowLoad : MarineEnergy::ElectricalLoad {
            attribute :>> label = id;
            attribute :>> activePower = (nodes*nodeRailLowW+
                cameras*loadStudy.cameraRailW+loadStudy.aisRailW+
                loadStudy.attitudeInterfaceW)*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = loadStudy.conversionEfficiency;
            attribute :>> uncertaintyFactor = 1;
        }
        part highLoad : MarineEnergy::ElectricalLoad {
            attribute :>> label = id;
            attribute :>> activePower = (nodes*nodeRailHighW+
                cameras*loadStudy.cameraRailW+loadStudy.aisRailW+
                loadStudy.attitudeInterfaceW)*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = loadStudy.conversionEfficiency;
            attribute :>> uncertaintyFactor = 1;
        }
        ref part geometry : MarineDesign::Design = BlueDogConfigurationIC01::design;
    }
    part sc04 : Candidate {
        attribute :>> id = "SC-04";
        ref part :>> camera = wide;
        attribute :>> cameras = 4;
        attribute :>> nodes = 2;
        attribute :>> nodePriceBasisUsd = economics.pi5TwoGbUsd+economics.hailo13TopsHatUsd;
        attribute :>> nodeRailLowW = 5;
        attribute :>> nodeRailHighW = 8;
        attribute :>> documentedCameraSupport = true;
        attribute :>> currentPublishedNodePriceBasis = true;
        doc /* Two-node comparison architecture: two Pi5 2GB + AI HAT+13 nodes, each
         * with two directly connected CSI cameras at 90-degree ring spacing.
         * Each node owns local ISP, detection and timestamped tracklets; direct
         * Ethernet carries tracks/health, not continuous raw video. One primary
         * node fuses AIS/attitude and sends observations to the primary controller.
         * Save selected raw images locally. No CSI multiplexer or inferred four-port
         * carrier. Dual streams, memory, cooling and bounded queues need measurement.
         * Two nodes are primary partitioning, NOT independent recovery redundancy. */
    }
    part sc05 : Candidate {
        attribute :>> id = "SC-05";
        ref part :>> camera = wide;
        attribute :>> cameras = 4;
        attribute :>> nodes = 2;
        attribute :>> nodePriceBasisUsd = economics.rubikPiLaunchUsd;
        attribute :>> nodeRailLowW = 3;
        attribute :>> nodeRailHighW = 6;
        attribute :>> documentedCameraSupport = false;
        attribute :>> currentPublishedNodePriceBasis = economics.rubikCurrentPriceBasisConfirmed;
        doc /* Development contender: two RUBIK Pi3 QCS6490 nodes, two wide cameras
         * each, same partition/track interfaces as SC-04. Wide sensor/lens ISP
         * tuning and driver/runtime control are unverified; official compatibility
         * explicitly excludes Wide. Not a supported plug-in camera combination.
         * QNN/IMSDK deployment must preserve supplied timestamps and model versions.
         * DFI board power is NOT substituted for RUBIK consumption. */
    }
    part sc06 : Candidate {
        attribute :>> id = "SC-06";
        ref part :>> camera = standardCamera;
        attribute :>> cameras = 6;
        attribute :>> nodes = 3;
        attribute :>> nodePriceBasisUsd = economics.rubikPiLaunchUsd;
        attribute :>> nodeRailLowW = 3;
        attribute :>> nodeRailHighW = 6;
        attribute :>> documentedCameraSupport = true;
        attribute :>> currentPublishedNodePriceBasis = economics.rubikCurrentPriceBasisConfirmed;
        doc /* Qualcomm comparison using documented camera SKUs: three RUBIK Pi3
         * nodes, two standard cameras each, 60-degree spacing. Better angular
         * sampling than wide lenses; six-degree nominal overlap, more hardware.
         * Three-node Ethernet needs a switch or another verified interface; switch
         * SKU, power/cost/mass remain open beyond the subtotal. Standard camera
         * support does not prove dual-stream NPU pipeline performance. */
    }
    part integrationPlan {
        doc /* Short protected CSI ribbons inside a sealed optical/electronics
         * assembly; external long links use Ethernet. Cable length, EMI, windows,
         * occlusion through rig/heel, condensation and conductive heat rejection
         * require actual layout and tests. Sensor exposure timestamps, calibration,
         * camera ID, attitude time alignment, uncertainty and health accompany
         * detections. Bounded latest-frame queues prevent stale backlog.
         * Unknown range/class stays unknown; camera overlap alone gives no
         * qualified stereo. A node loss reports blind sectors and invalidity to
         * existing traffic policy. No empty detection list may mean confirmed clear.
         * Daylight optical candidates do not close darkness/glare/immersion duties.
         * Independent recovery sensing/control and reserved supply stay separate. */
    }
    dependency physicalAllocation from integrationPlan to BlueDogArchitecturePhysical::IC01Candidate::primaryObservation;
    dependency logicalResponsibility from integrationPlan to BlueDogArchitectureLogical::vessel::trafficObservation;
    dependency verificationNeed from integrationPlan to BlueDogVerificationRequirements::TrafficSafetyVerification;
    dependency missionNeed from intent to BlueDogRequirements::trafficSafety;
}
