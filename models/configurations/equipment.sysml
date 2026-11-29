package BlueDogConfigurationEquipment {
    private import ScalarValues::*;
    doc /* Disjoint planning accounts shared by IC-01 and IC-03. An allowance
     * covers its named functions once; selected components replace their
     * parent allowance, not be added to it. These boundaries reconcile arithmetic,
     * not measured hardware capability; selected assemblies supply current estimates. */
    part def MassAllocation :> MarineEquipment::Allocation {
        attribute recoveryOnly : Boolean default = false;
        attribute basis : String = "2026-11-29 selected assemblies; revised allocations are limits, selected estimates drive sizing";
        attribute sizingMassKg : Real = if massEvaluable ? selected.estimatedMassKg else allocatedMassKg;
        attribute evidenceAccepted : Boolean = false;
        doc /* allocatedMassKg is a sizing limit, not achieved hardware mass.
         * The optional selected installation owns paired mass and mode-power
         * estimates, source and support coverage. Unknown estimates stay absent.
         * Replace an allowance in sizing only after an explicit configuration
         * revision; never add an installation estimate to its allowance.
         * Component locations remain unresolved: the current mass kernel places
         * fixed equipment at its common reference location, not a detailed CG. */
    }
    part def RecoveryAllocation :> MassAllocation {
        attribute :>> recoveryOnly = true;
    }
    part retained {
        part navigation : MassAllocation {
            attribute :>> allocatedMassKg = 0.25;
            ref part :>> selected = BlueDogConfigurationSharedInstallation::navigation;
            attribute :>> averageBusLimitW = 0.2;
            attribute :>> peakBusLimitW = 0.5;
            attribute :>> budgetMode = "sailing, lamps continuously on";
            doc /* Selected primary GNSS and dedicated antenna/mount; attitude/AIS are in primary. */
        }
        part telemetry : MassAllocation {
            attribute :>> allocatedMassKg = 0.15;
            ref part :>> selected = BlueDogConfigurationSharedInstallation::telemetry;
            attribute :>> averageBusLimitW = 0.6;
            attribute :>> peakBusLimitW = 12;
            attribute :>> budgetMode = "sailing, lamps continuously on";
            doc /* Shared radio and antennas; retained event storage has its own account.
             * Remains installed without powered recovery; recovery-only supply/fault isolation is in recoveryAvionics.installation. Primary processor storage is in primary, not here. */
        }
        part signals : MassAllocation {
            attribute :>> allocatedMassKg = 2.5;
            ref part :>> selected = BlueDogConfigurationSharedInstallation::signals;
            attribute :>> averageBusLimitW = 4;
            attribute :>> peakBusLimitW = 55;
            attribute :>> budgetMode = "sailing, lamps continuously on";
            doc /* Navigation/status lights and signaling hardware; no recovery-only credit. */
        }
        part housekeeping : MassAllocation {
            attribute :>> allocatedMassKg = 0.6;
            ref part :>> selected = BlueDogConfigurationSharedInstallation::housekeeping;
            attribute :>> averageBusLimitW = 0.5;
            attribute :>> peakBusLimitW = 1;
            attribute :>> budgetMode = "sailing, lamps continuously on";
            doc /* Common distribution/protection, ingress sensing, shared sealed
             * enclosure, connectors and harness. Excludes pack-integral protection,
             * primary-package installation, recovery-dedicated support, wind, PV,
             * sailing drives and generic structural attachments. */
        }
        part records : MassAllocation {
            attribute :>> allocatedMassKg = 0.05;
            attribute :>> averageBusLimitW = 0.15;
            attribute :>> peakBusLimitW = 1.5;
            attribute :>> budgetMode = "sailing, lamps continuously on";
            ref part :>> selected = BlueDogConfigurationSharedInstallation::records;
        }
        attribute allocatedMassKg : Real = navigation.allocatedMassKg+telemetry.allocatedMassKg+signals.allocatedMassKg+housekeeping.allocatedMassKg+records.allocatedMassKg;
        attribute busW : Real = BlueDogConfigurationServicePower::sizing.averagePower/(1 [SI::W]);
        doc /* Retained services. Power is a native component/mode rollup, not
         * another computer or a recovery-electronics allowance. Component mass,
         * installed demand and peak ratings still need independent evidence. */
    }
    part recoveryPropulsion {
        part motorAndPropeller : RecoveryAllocation {
            attribute :>> allocatedMassKg = 1.8;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::propulsion;
            attribute :>> averageBusLimitW = 100;
            attribute :>> peakBusLimitW = 120;
            attribute :>> budgetMode = "powered recovery";
            doc /* Four selected T200 thrusters: independent differential pairs for upright/inverted operation; immersion and thrust unqualified. */
        }
        part driveElectronics : RecoveryAllocation {
            attribute :>> allocatedMassKg = 0.2;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::drives;
            attribute :>> averageBusLimitW = 0.3;
            attribute :>> peakBusLimitW = 1;
            attribute :>> budgetMode = "powered recovery";
            doc /* Motor power stage/ESC, switching and dedicated power leads. */
        }
        part installation : RecoveryAllocation {
            attribute :>> allocatedMassKg = 0.7;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::mount;
            attribute :>> electricalDemandApplicable = false;
            doc /* Propulsor-specific mount, guard/duct, seals, connectors and
             * remaining dedicated harness. Excludes generic structural attachments. */
        }
        attribute allocatedMassKg : Real = motorAndPropeller.allocatedMassKg+driveElectronics.allocatedMassKg+installation.allocatedMassKg;
        attribute activeBusW : Real = BlueDogConfigurationIC01::integration.recoveryMotorW;
        doc /* Independent recovery-bank load when operating; no sailing-bus load
         * reduction follows from deleting this installation. No thrust or efficiency
         * capability follows from these mass and power allocations. */
    }
    part recoveryAvionics {
        part controller : RecoveryAllocation {
            attribute :>> allocatedMassKg = 0.25;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::controller;
            attribute :>> averageBusLimitW = 6;
            attribute :>> peakBusLimitW = 12;
            attribute :>> budgetMode = "powered recovery";
            doc /* Independent recovery processor, local storage and interfaces. */
        }
        part navigation : RecoveryAllocation {
            attribute :>> allocatedMassKg = 0.25;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::navigation;
            attribute :>> averageBusLimitW = 0.5;
            attribute :>> peakBusLimitW = 1;
            attribute :>> budgetMode = "powered recovery";
            doc /* Independent recovery GNSS/attitude and dedicated antenna. */
        }
        part observation : RecoveryAllocation {
            attribute :>> allocatedMassKg = 0.4;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::observation;
            attribute :>> averageBusLimitW = 6;
            attribute :>> peakBusLimitW = 7;
            attribute :>> budgetMode = "powered recovery";
            doc /* Independent IMX708 camera banks; coverage performance remains unqualified. */
        }
        part installation : RecoveryAllocation {
            attribute :>> allocatedMassKg = 0.4;
            ref part :>> selected = BlueDogConfigurationRecoveryInstallation::support;
            attribute :>> averageBusLimitW = 0.5;
            attribute :>> peakBusLimitW = 1;
            attribute :>> budgetMode = "powered recovery";
            doc /* Recovery-only conversion/protection, sealed electronics housing,
             * mounts, connectors and harness; excludes battery-integral hardware. */
        }
        attribute allocatedMassKg : Real = controller.allocatedMassKg+navigation.allocatedMassKg+observation.allocatedMassKg+installation.allocatedMassKg;
        attribute standbyBusW : Real = BlueDogConfigurationIC01::integration.recoveryStandbyW;
        doc /* Dedicated backup functions only. Shared telemetry, record access and
         * signaling remain in retained. The recovery essential-load power budget
         * also serves those shared functions: it is not all removable avionics load. Selected estimates drive current sizing. */
    }
    attribute recoveryHardwareKg : Real = fullFit.recoveryOnlyKg-recoveryStorage.sizingMassKg;
    part residual {
        attribute busW : Real = retained.busW;
        attribute allocatedMassKg : Real = retained.allocatedMassKg+recoveryPropulsion.allocatedMassKg+recoveryAvionics.allocatedMassKg;
        doc /* Compatibility subtotal of child allocations, not another installed
         * item or a residual calculated by subtracting components from a fixed cap.
         * Changes to a child propagate to this subtotal and current candidate mass. */
    }
    part primary : MassAllocation {
        attribute :>> averageBusLimitW = 13;
        attribute :>> peakBusLimitW = 22;
        attribute :>> budgetMode = "sailing, lamps continuously on";
        attribute :>> allocatedMassKg = 1;
        ref part :>> selected = BlueDogConfigurationSharedInstallation::primary;
        attribute busW : Real = selected.estimatedAverageBusW;
        doc /* One selected primary SOM/carrier, four active optical sectors,
         * opposite-orientation spare heads, AIS/attitude, cooling and local wiring. */
    }

    part wind {
        attribute busW : Real = BlueDogConfigurationWindEquipment::challenge.busPowerW;
        attribute massKg : Real = BlueDogConfigurationWindEquipment::challenge.installedMassKg;
        doc /* Separately located elevated installation; not in fixedEquipmentKg. */
    }
    part recoveryStorage : RecoveryAllocation {
        attribute :>> allocatedMassKg = 1.5;
        attribute :>> electricalDemandApplicable = false;
        ref part :>> selected = BlueDogConfigurationRecoveryInstallation::storage;
    }

    part sailingAttachments : MassAllocation {
        attribute :>> allocatedMassKg = 0.6;
        doc /* Hull/rig/foil joints, mast support/bearings and sailing-actuator
         * mounting. Recovery propulsor/backup electronics mounts, guards, seals
         * and wiring belong exclusively to their recovery installation accounts.
         * Main/recovery pack-integral hardware belongs to pack specific energy.
         * This clarifies the existing generic structural allowance, not its fit. */
    }
    part def EquipmentFit {
        ref part fixedItems : MassAllocation [1..*] ordered;
        attribute installationComplete : Boolean = fixedItems->ControlFunctions::forAll { in component : MassAllocation; component.complete };
        attribute installationClosed : Boolean = fixedItems->ControlFunctions::forAll { in component : MassAllocation; component.closed };
        attribute allocatedKg : Real = NumericalFunctions::sum(fixedItems.allocatedMassKg);
        attribute fixedKg : Real = NumericalFunctions::sum(fixedItems.sizingMassKg);
        attribute recoveryOnlyKg : Real = NumericalFunctions::sum(fixedItems->ControlFunctions::collect {
            in component : MassAllocation; if component.recoveryOnly ? component.sizingMassKg else 0 });
    }
    part fullFit : EquipmentFit {
        ref part :>> fixedItems = (retained.navigation,retained.telemetry,retained.signals,
            retained.housekeeping,retained.records,primary,recoveryPropulsion.motorAndPropeller,
            recoveryPropulsion.driveElectronics,recoveryPropulsion.installation,
            recoveryAvionics.controller,recoveryAvionics.navigation,recoveryAvionics.observation,
            recoveryAvionics.installation,recoveryStorage);
    }
    part noRecoveryFit : EquipmentFit {
        ref part :>> fixedItems = (retained.navigation,retained.telemetry,
            retained.signals,retained.housekeeping,retained.records,primary);
        assert constraint noRecoveryHardware { recoveryOnlyKg == 0 }
    }
    attribute electronicsW : Real = residual.busW+primary.busW+wind.busW;
    attribute fixedEquipmentKg : Real = fullFit.fixedKg;
    attribute noPoweredRecoveryFixedEquipmentKg : Real = noRecoveryFit.fixedKg;
    doc /* The team-retrieval fit omits propulsion, independent recovery avionics
     * and their battery together. Primary navigation/avoidance, shared telemetry,
     * signals and housekeeping remain. This fit is not a waiver on IC-01 and is
     * not appropriate for a motor-only omission that retains backup autonomy. */
    attribute installedCoverageAccepted : Boolean = false;
    dependency functions from primary to BlueDogArchitecturePhysical::IC01Candidate::primaryController;
    dependency recoveryThrust from recoveryPropulsion to BlueDogRequirements::recoveryPropulsion;
    dependency recoveryReserve from recoveryStorage to BlueDogRequirements::recoveryEnergy;
    dependency backupControl from recoveryAvionics::controller to BlueDogArchitecturePhysical::IC01Candidate::recoveryController;
    dependency backupNavigation from recoveryAvionics::navigation to BlueDogArchitecturePhysical::IC01Candidate::recoveryNavigation;
    dependency backupObservation from recoveryAvionics::observation to BlueDogArchitecturePhysical::IC01Candidate::recoveryObservation;
}
