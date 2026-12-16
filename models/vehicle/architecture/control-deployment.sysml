package BlueDogControlDeployment {
    private import ScalarValues::*;
    private import BlueDogArchitecturePhysical::*;
    doc /* Owner-approved functional allocation: capable MCU owns vessel control;
     * C6490 is an optional perception companion at product-family level, required
     * in current Gorge fits. The primary STM32 receives N1 reports and health over UART.
     * STM32U5 plus replaceable modem is the preferred
     * direction; SARA-R510S-01B selected for LTE-M. Exact MCU, RTOS and timing remain open.
     * nRF54H20 plus modem and nRF9151 integration remain alternatives, not fitted
     * equipment or accepted resource savings. */
    item def CompanionRequest {
        item context : BlueDogArchitectureInterfaces::CommandContext;
        attribute enable : Boolean;
        attribute expiresAt : ISQ::TimeValue;
        doc /* MCU-authorized start/stop request. Rail cutoff and reset are MCU
         * hardware responsibilities, not dependent on companion cooperation.
         * Expiry, shutdown grace and transport limits require allocation. */
    }
    item def CompanionStatus {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute observedAt : ISQ::TimeValue;
        attribute ready : Boolean;
        attribute healthy : Boolean;
        doc /* Power-on is not readiness. Startup/self-check, fresh tracks and
         * required coverage must be established before safety credit is restored.
         * Missing/expired status is not health; existing abort latches persist. */
    }
    port def CompanionManagement {
        out item request : CompanionRequest;
        in item status : CompanionStatus;
    }
    interface def CompanionControl {
        end controller : CompanionManagement;
        end companion : ~CompanionManagement;
        flow requests from controller.request to companion.request;
        flow status from companion.status to controller.status;
    }
    enum def PowerMode { maneuvering; economicalPassage; telemetryWindow; conservation; deepStandby; }
    part def OperatingProfile {
        attribute perceptionRequired : Boolean;
        attribute perceptionInstalled : Boolean;
        attribute economicalPassageAuthorized : Boolean;
        attribute deepStandbyUnderwayAuthorized : Boolean = false;
        attribute configurationConsistent : Boolean = not perceptionRequired or perceptionInstalled;
        attribute perceptionOffPermitted : Boolean = not perceptionRequired;
        doc /* Permissions, not an implemented state machine. Sleeping between
         * control deadlines differs from stopping vessel control. Entry/exit
         * guards must preserve required observations, control and signaling;
         * startup energy, sensor acquisition and estimator reconvergence count.
         * No control cadence, long sleep interval or power saving is assumed.
         * Deep standby requires storage or a separately demonstrated passive
         * vessel condition. Mission abort/reset policy remains authoritative. */
    }
    part gorge : OperatingProfile {
        attribute :>> perceptionRequired = true;
        attribute :>> perceptionInstalled = true;
        attribute :>> economicalPassageAuthorized = false;
        doc /* IC-01 and NR-01 retain required primary traffic observation; no primary camera or
         * companion shutdown credit during qualifying sailing. CPU idle between
         * deadlines is permitted without weakening observation/control duties.
         * IC-01 recovery electronics retain their separately declared standby
         * and activation behavior; startup/readiness remains unqualified. */
    }
    part futureOceanHypothesis : OperatingProfile {
        attribute :>> perceptionRequired = false;
        attribute :>> perceptionInstalled = false;
        attribute :>> economicalPassageAuthorized = true;
        doc /* Inactive no-avoidance architecture study assumption; no ocean mission is authorized. This hypothesis supplies no observation exemption or energy credit to Gorge sailing or Columbia River environmental sampling.*/
    }
    part def NR01Electronics {
        part primaryPS1 : BlueDogPowerSupervisor::BankSupervisor {
            ref part :>> source = BlueDogConfigurationInstalledStorage::main;
        }
        interface primaryPowerControl : BlueDogPowerSupervisor::PowerLink connect controller.powerManagement to primaryPS1.localHost;
        ref part configuration = BlueDogConfigurationNR01::design;
        ref part profile = gorge;
        part controller : Controller { ref part installation = BlueDogConfigurationSharedInstallation::housekeeping; }
        part perception : PerceptionComputer { ref part budget = BlueDogConfigurationAvoidanceBudget::singleNode; }
        part modem : TelemetryEquipment { ref part installation = BlueDogConfigurationSharedInstallation::telemetry; }
        part journal : RecordStorage { ref part installation = BlueDogConfigurationSharedInstallation::records; }
        interface companionControl : CompanionControl connect controller.companion to perception.management;
        flow tracks from perception.tracks.observation to controller.tracks.observation;
        flow navigation from controller.estimatedNavigation.estimate to perception.navigation.estimate;
        flow telemetry from controller.events.record to modem.events.record;
        flow linkState from modem.status.observation to controller.link.observation;
        flow recording from controller.events.record to journal.events.record;
        flow readback from journal.retained.record to controller.retained.record;
        doc /* Electronics deployment scope, not a second equipment/mass account
         * or complete vessel IBD. Primary sensors, power and actuators are the
         * shared NR-01 fit. No recovery controller, companion, motor or bank. */
    }
    part nr01 : NR01Electronics;
    part def OceanElectronicsConcept {
        ref part profile = futureOceanHypothesis;
        part controller : Controller;
        part modem : TelemetryEquipment;
        part journal : RecordStorage;
        flow telemetry from controller.events.record to modem.events.record;
        flow linkState from modem.status.observation to controller.link.observation;
        flow recording from controller.events.record to journal.events.record;
        flow readback from journal.retained.record to controller.retained.record;
        doc /* Unbudgeted future concept with no perception companion. Replaceable
         * communications adapter supports mission-selected cellular/satellite
         * hardware. Scheduled receive windows imply explicit command latency;
         * radio retries must be bounded. No ocean coverage or energy claim. */
    }
    part futureOcean : OceanElectronicsConcept;
    dependency oceanScope from futureOcean to BlueDogMission::Scope::retiredOcean;
    part applications : BlueDogFirmwareArchitecture::FirmwareApplicationRust;
    part recoveryApplication : BlueDogFirmwareArchitecture::RecoveryControlRust;
    doc /* Application usages identify reusable source/deployment responsibilities;
     * their allocations do not instantiate extra hardware or duplicate budgets. */
    allocate applications.control to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control to nr01.controller;
    allocate applications.control to futureOcean.controller;
    allocate applications.perception to BlueDogArchitecturePhysical::ic01.primaryPerception;
    allocate applications.perception to nr01.perception;
    allocate applications.perception to BlueDogArchitecturePhysical::ic01.recoveryPerception;
    allocate recoveryApplication to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate applications.control.aisProcessing to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.aisProcessing to nr01.controller;
    allocate applications.control.navigation to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.navigation to nr01.controller;
    allocate applications.control.navigation to futureOcean.controller;
    allocate applications.control.wind to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.wind to nr01.controller;
    allocate applications.control.wind to futureOcean.controller;
    allocate applications.control.collision to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.collision to nr01.controller;
    allocate applications.control.collision to futureOcean.controller;
    allocate applications.control.boundary to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.boundary to nr01.controller;
    allocate applications.control.boundary to futureOcean.controller;
    allocate applications.control.safety to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.safety to nr01.controller;
    allocate applications.control.safety to futureOcean.controller;
    allocate applications.control.energy to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.energy to nr01.controller;
    allocate applications.control.energy to futureOcean.controller;
    allocate applications.control.supervision to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.supervision to nr01.controller;
    allocate applications.control.supervision to futureOcean.controller;
    allocate applications.control.guidance to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.guidance to nr01.controller;
    allocate applications.control.guidance to futureOcean.controller;
    allocate applications.control.actuation to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.actuation to nr01.controller;
    allocate applications.control.actuation to futureOcean.controller;
    allocate applications.control.recording to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.recording to nr01.controller;
    allocate applications.control.recording to futureOcean.controller;
    allocate applications.control.communications to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.communications to nr01.controller;
    allocate applications.control.communications to futureOcean.controller;
    allocate applications.control.equipment to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate applications.control.equipment to nr01.controller;
    allocate applications.control.equipment to futureOcean.controller;
    allocate recoveryApplication.navigation to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.collision to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.boundary to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.safety to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.energy to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.supervision to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.recovery to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.actuation to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.recording to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.communications to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate recoveryApplication.equipment to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate applications.perception.observation to BlueDogArchitecturePhysical::ic01.primaryPerception;
    allocate applications.perception.observation to nr01.perception;
    allocate applications.perception.observation to BlueDogArchitecturePhysical::ic01.recoveryPerception;
    dependency gorgeProfile from BlueDogArchitecturePhysical::ic01 to gorge;
    dependency teamRecovery from nr01 to BlueDogConfigurationRecovery::nr01;
    allocation situationIC01 allocate applications.control.guidance.situation to BlueDogArchitecturePhysical::ic01.primaryController;
    allocation situationNR01 allocate applications.control.guidance.situation to nr01.controller;
    allocation situationConcept allocate applications.control.guidance.situation to futureOcean.controller;
    allocation reachPlannerIC01 allocate applications.control.guidance.reachPlanner to BlueDogArchitecturePhysical::ic01.primaryController;
    allocation reachPlannerNR01 allocate applications.control.guidance.reachPlanner to nr01.controller;
    allocation reachPlannerConcept allocate applications.control.guidance.reachPlanner to futureOcean.controller;
    allocation tacticalPlannerIC01 allocate applications.control.guidance.tacticalPlanner to BlueDogArchitecturePhysical::ic01.primaryController;
    allocation tacticalPlannerNR01 allocate applications.control.guidance.tacticalPlanner to nr01.controller;
    allocation tacticalPlannerConcept allocate applications.control.guidance.tacticalPlanner to futureOcean.controller;
    allocation controlIC01 allocate applications.control.guidance.control to BlueDogArchitecturePhysical::ic01.primaryController;
    allocation controlNR01 allocate applications.control.guidance.control to nr01.controller;
    allocation controlConcept allocate applications.control.guidance.control to futureOcean.controller;
}
