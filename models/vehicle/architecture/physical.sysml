package BlueDogArchitecturePhysical {
    private import BlueDogArchitecture::*;
    private import OOSEM::*;
    private import ScalarValues::*;
    private import BlueDogArchitectureLogical::*;
    doc /* IC-01 proposes primary sailing equipment and a separate recovery battery, navigation sensors, observation equipment, controller and propulsor. The design aims to preserve recovery after a primary failure. Hardware tests must establish which faults each path can survive, including flooding and capsize. Equipment choices, wiring, connectors, supply ratings and data rates remain open.*/
    #ioEntity item def ElectricalSupply {
        attribute availablePower : ISQ::PowerValue;
        attribute available : Boolean;
    }
    #ioEntity item def MonitoredBankState {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute usableEnergy : ISQ::EnergyValue;
        attribute valid : Boolean;
        attribute observedAt : ISQ::TimeValue;
        doc /* Reports estimated usable battery energy, observation time and validity. Energy management compares this estimate with the energy needed for the current recovery route.*/
    }
    port def SupplyOutput { out item electrical : ElectricalSupply; }
    port def SupplyInput { in item electrical : ElectricalSupply; }
    port def BankStateOutput { out item observation : MonitoredBankState; }
    port def BankStateInput { in item observation : MonitoredBankState; }
    #hardware part def Battery {
        attribute nameplateWh : Real;
        port charging : SupplyInput;
        port output : SupplyOutput;
        port monitor : BankStateOutput;
        doc /* Stores electrical energy and supplies the connected equipment. Its monitor must estimate usable energy and report observation time and validity. Sensing, calibration and installation still need to be selected.*/
    }
    #hardware part def NavigationSensors {
        port power : SupplyInput;
        port navigation : NavigationOutput;
    }
    #hardware part def WindSensor {
        ref part installation : BlueDogConfigurationWindEquipment::Installation = BlueDogConfigurationWindEquipment::challenge;
        port power : SupplyInput;
        port wind : WindOutput;
    }
    #ioEntity item def AisStream {
        doc /* One 3.3 V UART link carries channel-tagged decoded reports and
         * health even during radio silence. Preserve source status and node
         * burst-end time. Sequence gaps, reset and clock uncertainty must be
         * visible to the host. Framing and clock mapping await bench validation. */
    }
    port def AisOutput { out item data : AisStream; }
    port def AisInput { in item data : AisStream; }
    #hardware part def ObservationEquipment {
        port power : SupplyInput;
        port tracks : TracksOutput;
        doc /* Acquisition-side observations; the companion executes visual
         * detection/tracking/classification before delivering usable tracks. */
    }
    #hardware part def PerceptionComputer {
        port power : SupplyInput;
        port acquisition : TracksInput;
        port navigation : NavigationInput;
        port tracks : TracksOutput;
        port management : ~BlueDogControlDeployment::CompanionManagement;
        doc /* C6490 perception companion. Acquisition is an abstract observation
         * boundary, not a claim that cameras produce tracks or a selected CSI
         * wire schema. No actuator or mission-permission authority. */
    }
    #hardware part def Controller {
        port powerManagement : BlueDogPowerSupervisor::HostPort;
        attribute processorSelection : String default = "Capable low-power MCU; STM32U5 preferred, exact device and RTOS TBD";
        port power : SupplyInput;
        port link : LinkInput;
        port navigation : NavigationInput;
        port estimatedNavigation : NavigationOutput;
        port wind : WindInput;
        port tracks : TracksInput;
        port safety : SafetyInput;
        port assessedSafety : SafetyOutput;
        port mainBank : BankStateInput;
        port recoveryBank : BankStateInput;
        port commands : CommandOutput;
        port recovery : RecoveryOutput;
        port permissions : PermissionOutput;
        port peerPermissions : PermissionInput;
        port retained : RecordInput;
        port events : RecordOutput;
        port companion : BlueDogControlDeployment::CompanionManagement;
        doc /* Rust vessel controller owns navigation including heave, wind,
         * collision/boundary/safety/energy assessment, mission state, guidance,
         * actuator authority, records, communications and power sequencing.
         * Continues executing when a companion is absent or failed; whether
         * sailing remains permitted follows the configured sensing requirements.
         * Independent watchdog and output-inhibit circuitry remain required
         * design responsibilities; detailed circuitry and timing are unverified. */
    }
    #hardware part def SailingActuators {
        port power : SupplyInput;
        port commands : CommandInput;
        port permissions : PermissionInput;
    }
    #hardware part def RecoveryPropulsor {
        port power : SupplyInput;
        port recovery : RecoveryInput;
    }
    #hardware part def RecordStorage {
        port power : SupplyInput;
        port events : RecordInput;
        port retained : RecordOutput;
        doc /* Stores mission events and provides records for delayed telemetry. The design still needs a power supply, access rules and retention behavior that preserve the required records after a primary fault.*/
    }
    #hardware part def TelemetryEquipment {
        doc /* The LTE endpoint carries live reports, log batches to shore and firmware images from shore. BlueDogFirmwareService allocates separate incoming update sessions to the gateway and controlling MCU. Physical boot and recovery wiring remains to be demonstrated. */
        port power : SupplyInput;
        port events : RecordInput;
        port status : LinkOutput;
    }
    #hardware part def IC01Candidate {
        ref part designBudget : MarineDesign::Design default = BlueDogConfigurationIC01::design;
        doc /* The IC-01 equipment proposal combines hull and rig, primary sailing power and controls, a separate recovery power and control path, telemetry and record storage. Hardware selection and tests must establish mass, electrical demand, sealing, capsize performance and recovery after faults.*/
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata issue : ModelingMetadata::Issue {
            text = "Recovery still needs tests for shared faults, operation after capsize, sealing, installed loads and interfaces. Selected isolated service takeover supplies telemetry, signals and retained journal from the active bank. Selected hardware/load/pack estimates are in the configuration model; tests must establish usable capacity, takeover and retained-record integrity.";
        }
        part primaryPS1 : BlueDogPowerSupervisor::BankSupervisor {
            ref part :>> source = BlueDogConfigurationInstalledStorage::main;
        }
        part recoveryPS1 : BlueDogPowerSupervisor::BankSupervisor {
            ref part :>> source = BlueDogConfigurationInstalledStorage::recovery;
        }
        interface primaryPowerControl : BlueDogPowerSupervisor::PowerLink connect primaryController.powerManagement to primaryPS1.localHost;
        interface recoveryPowerControl : BlueDogPowerSupervisor::PowerLink connect recoveryController.powerManagement to recoveryPS1.localHost;
        part mainBattery : Battery { attribute :>> nameplateWh = designBudget.battery_Wh; }
        part recoveryBattery : Battery { attribute :>> nameplateWh = BlueDogConfigurationIC01::integration.recoveryBatteryWh; }
        part primaryNavigation : NavigationSensors {
            ref part massBudget = BlueDogConfigurationEquipment::retained.navigation;
        }
        part windSensor : WindSensor;
        part primaryObservation : ObservationEquipment {
            ref part installation = BlueDogConfigurationSharedInstallation::primary;
            ref part receiver = BlueDogAisConfiguration::n1;
            port aisSerial : AisOutput;
        }
        part primaryController : Controller {
            attribute :>> processorSelection = "STM32 with N1 UART reception and fusion, U5 preferred, U575 bench target, exact device and RTOS open";
            port aisSerial : AisInput;
            ref part installation = BlueDogConfigurationSharedInstallation::housekeeping;
        }
        part primaryPerception : PerceptionComputer {
            ref part budget = BlueDogConfigurationAvoidanceBudget::singleNode;
        }
        part sailingActuators : SailingActuators;
        part recoveryNavigation : NavigationSensors {
            ref part massBudget = BlueDogConfigurationEquipment::recoveryAvionics.navigation;
        }
        part recoveryObservation : ObservationEquipment {
            ref part massBudget = BlueDogConfigurationEquipment::recoveryAvionics.observation;
        }
        part recoveryController : Controller {
            ref part installation = BlueDogConfigurationRecoveryInstallation::support;
        }
        part recoveryPerception : PerceptionComputer {
            ref part installation = BlueDogConfigurationRecoveryInstallation::controller;
        }
        part recoveryPropulsor : RecoveryPropulsor {
            ref part installationBudget = BlueDogConfigurationEquipment::recoveryPropulsion;
        }
        part recordStorage : RecordStorage { ref part massBudget = BlueDogConfigurationEquipment::retained.records; }
        part telemetry : TelemetryEquipment { ref part massBudget = BlueDogConfigurationEquipment::retained.telemetry; }
        part signalEquipment {
            ref part massBudget = BlueDogConfigurationEquipment::retained.signals;
            port power : SupplyInput;
            doc /* Selected signal heads, horns, shapes and drivers. Mode commands
             * and fault-reporting firmware remain an unverified interface design. */
        }
        part serviceSupply {
            ref part massBudget = BlueDogConfigurationEquipment::recoveryAvionics.installation;
            port primary : SupplyInput;
            port recovery : SupplyInput;
            port output : SupplyOutput;
            doc /* IC-01-only backfeed-blocking takeover to the shared service rail.
             * Exclusive ownership prevents failed-primary drive-through. No bank
             * charging or energy transfer is credited; implementation unverified. */
        }
        flow mainServiceFeed from mainBattery.output.electrical to serviceSupply.primary.electrical;
        flow recoveryServiceFeed from recoveryBattery.output.electrical to serviceSupply.recovery.electrical;
        flow telemetryPower from serviceSupply.output.electrical to telemetry.power.electrical;
        flow journalPower from serviceSupply.output.electrical to recordStorage.power.electrical;
        flow signalPower from serviceSupply.output.electrical to signalEquipment.power.electrical;
        part hullAndRig : BlueDogArchitecture::HullAndRig;
        flow mainNavigationPower from mainBattery.output.electrical to primaryNavigation.power.electrical;
        flow windPower from mainBattery.output.electrical to windSensor.power.electrical;
        flow mainObservationPower from mainBattery.output.electrical to primaryObservation.power.electrical;
        flow mainControllerPower from mainBattery.output.electrical to primaryController.power.electrical;
        flow mainPerceptionPower from mainBattery.output.electrical to primaryPerception.power.electrical;
        flow sailingPower from mainBattery.output.electrical to sailingActuators.power.electrical;
        flow recoveryNavigationPower from recoveryBattery.output.electrical to recoveryNavigation.power.electrical;
        flow recoveryObservationPower from recoveryBattery.output.electrical to recoveryObservation.power.electrical;
        flow recoveryControllerPower from recoveryBattery.output.electrical to recoveryController.power.electrical;
        flow recoveryPerceptionPower from recoveryBattery.output.electrical to recoveryPerception.power.electrical;
        flow recoveryPropulsionPower from recoveryBattery.output.electrical to recoveryPropulsor.power.electrical;
        flow mainBankToPrimary from mainBattery.monitor.observation to primaryController.mainBank.observation;
        flow recoveryBankToPrimary from recoveryBattery.monitor.observation to primaryController.recoveryBank.observation;
        flow recoveryBankToRecovery from recoveryBattery.monitor.observation to recoveryController.recoveryBank.observation;
        flow mainBankToRecovery from mainBattery.monitor.observation to recoveryController.mainBank.observation;
        flow primaryNavigationData from primaryNavigation.navigation.estimate to primaryController.navigation.estimate;
        flow windData from windSensor.wind.estimate to primaryController.wind.estimate;
        flow primaryAcquisition from primaryObservation.tracks.observation to primaryPerception.acquisition.observation;
        flow aisReports from primaryObservation.aisSerial.data to primaryController.aisSerial.data;
        flow primaryPerceptionNavigation from primaryController.estimatedNavigation.estimate to primaryPerception.navigation.estimate;
        flow primaryTrafficData from primaryPerception.tracks.observation to primaryController.tracks.observation;
        interface primaryCompanionManagement : BlueDogControlDeployment::CompanionControl connect primaryController.companion to primaryPerception.management;
        flow primarySafetyToRecovery from primaryController.assessedSafety.observation to recoveryController.safety.observation;
        flow recoverySafetyToPrimary from recoveryController.assessedSafety.observation to primaryController.safety.observation;
        flow sailingPermissions from primaryController.permissions.permission to sailingActuators.permissions.permission;
        flow primaryPermissionsToRecovery from primaryController.permissions.permission to recoveryController.peerPermissions.permission;
        flow recoveryPermissionsToPrimary from recoveryController.permissions.permission to primaryController.peerPermissions.permission;
        flow sailingCommandData from primaryController.commands.command to sailingActuators.commands.command;
        flow recoveryNavigationData from recoveryNavigation.navigation.estimate to recoveryController.navigation.estimate;
        flow recoveryAcquisition from recoveryObservation.tracks.observation to recoveryPerception.acquisition.observation;
        flow recoveryPerceptionNavigation from recoveryController.estimatedNavigation.estimate to recoveryPerception.navigation.estimate;
        flow recoveryTrafficData from recoveryPerception.tracks.observation to recoveryController.tracks.observation;
        interface recoveryCompanionManagement : BlueDogControlDeployment::CompanionControl connect recoveryController.companion to recoveryPerception.management;
        flow recoveryCommandData from recoveryController.recovery.command to recoveryPropulsor.recovery.command;
        flow primaryRecords from primaryController.events.record to recordStorage.events.record;
        flow recoveryRecords from recoveryController.events.record to recordStorage.events.record;
        flow primaryTelemetry from primaryController.events.record to telemetry.events.record;
        flow recoveryTelemetry from recoveryController.events.record to telemetry.events.record;
        flow primaryLinkStatus from telemetry.status.observation to primaryController.link.observation;
        flow recoveryLinkStatus from telemetry.status.observation to recoveryController.link.observation;
        flow primaryRecordReadback from recordStorage.retained.record to primaryController.retained.record;
        flow recoveryRecordReadback from recordStorage.retained.record to recoveryController.retained.record;
    }
    part ic01 : IC01Candidate {
        ref part configuration : MarineDesign::Design = BlueDogConfigurationIC01::design;
        ref part integration = BlueDogConfigurationIC01::integration;
        doc /* Candidate assembly for this named geometry and capability hypothesis.
         * Configuration references do not qualify installed hardware. */
    }
}
