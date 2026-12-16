package BlueDogConfigurationRecoveryInstallation {
    private import ScalarValues::*;
    private import BlueDogConfigurationSharedInstallation::*;
    private import SI::*;
    doc /* IC-01-only selected recovery fit. Differential thrust avoids reliance
     * on the primary rudder or dry rudder after inversion. Two opposed mounting
     * banks each contain a port/starboard pair; only the immersed pair operates.
     * This is an installation estimate, not proof of route thrust or immersion. */
    part propulsion : Assembly {
        attribute :>> identifier = "REC-THRUST: four Blue Robotics T200 thrusters, two active";
        attribute :>> mode = "powered recovery";
        part thrusters : Component subsets components {
            attribute :>> product = "Blue Robotics T200 with standard cable";
            attribute :>> quantity = 4;
            attribute :>> unitKg = 0.427;
            attribute :>> basis = "Manufacturer air mass, not submerged apparent weight";
        }
        attribute activePairBusW : Real = 100;
        attribute pairPeakBusW : Real = 120;
        attribute :>> estimatedAverageBusW = activePairBusW;
        attribute :>> estimatedPeakBusW = pairPeakBusW;
        doc /* Combined ESC-input budget for the active pair, including ESC loss;
         * current sensing and hardware inhibition must enforce the 120 W envelope.
         * This is intentionally below full-throttle rating; no full-throttle
         * thrust or the previous 1.5 m/s target is inferred at 100 W. Four T200s
         * at unrestricted throttle would exceed this pack and are not permitted.
         * Hull drag, waves, weeds and minimum immersion remain test obligations. */
    }
    part drives : Assembly {
        attribute :>> identifier = "REC-ESC: four Blue Robotics Basic ESC R3 plus inhibit/current monitoring";
        attribute :>> mode = "powered recovery";
        part escs : Component subsets components {
            attribute :>> product = "Blue Robotics Basic ESC R3";
            attribute :>> quantity = 4;
            attribute :>> unitKg = 0.0163;
            attribute :>> basis = "Manufacturer ESC mass, excludes added protection and leads";
        }
        part support : Component subsets components {
            attribute :>> product = "Independent series cutoff FETs, current sensors, branch fuses and leads";
            attribute :>> unitKg = 0.080;
            attribute :>> basis = "Custom installed electronics estimate; active ESC losses already in propulsion bus input";
        }
        attribute :>> estimatedAverageBusW = 0.2;
        attribute :>> estimatedPeakBusW = 0.5;
        doc /* This line counts supervisory demand only. ESC drive-through power
         * is counted in propulsion, not added a second time. Inactive bank off. */
    }
    part mount : Assembly {
        attribute :>> identifier = "REC-MOUNT: opposed differential-thruster brackets and guards";
        attribute :>> electricalDemandApplicable = false;
        part hardware : Component subsets components {
            attribute :>> product = "Custom four brackets, guards, sealed hull penetrations and mounting fasteners";
            attribute :>> unitKg = 0.600;
            attribute :>> basis = "Manufactured assembly estimate; 0.15 kg per thruster station, excludes generic sailing attachments";
        }
    }
    part controller : Assembly {
        attribute :>> identifier = "REC-C6490: independent perception companion and local storage";
        attribute :>> mode = "powered recovery";
        part compute : Component subsets components {
            attribute :>> product = "Thundercomm C6490 SOM, custom four-CSI carrier, TPS543620 rails and passive heat spreader";
            attribute :>> unitKg = primary.processor.massKg+primary.carrier.massKg+primary.thermal.massKg;
            attribute :>> basis = "Same component estimates as primary; a separate physical assembly and fault domain";
        }
        attribute :>> estimatedAverageBusW = primary.computeRailW/0.9;
        attribute :>> estimatedPeakBusW = primary.computePeakRailW/0.9;
        doc /* Backup perception companion is necessary for independent traffic
         * sensing/avoidance after primary failure; it is not a second primary
         * inference node. Cold standby, watchdog/arming circuit powered separately.
         * Boot and handover latency remain unproven; no instantaneous takeover claim. */
    }
    part navigation : Assembly {
        attribute :>> identifier = "REC-NAV: independent MAX-M10S, antenna and BMI088/IST8310 attitude";
        attribute :>> mode = "powered recovery";
        part hardware : Component subsets components {
            attribute :>> product = "Separate SparkFun MAX-M10S installation plus independent attitude board";
            attribute :>> unitKg = BlueDogConfigurationSharedInstallation::navigation.estimatedMassKg+0.015;
            attribute :>> basis = "Primary navigation assembly estimate plus 15 g attitude/interface; separate wiring and power";
        }
        attribute :>> estimatedAverageBusW = (BlueDogConfigurationSharedInstallation::navigation.railW+0.2)/0.9;
        attribute :>> estimatedPeakBusW = (BlueDogConfigurationSharedInstallation::navigation.peakRailW+0.3)/0.9;
    }
    part observation : Assembly {
        attribute :>> identifier = "REC-OPTICS: independent IMX708 Wide banks, four active heads";
        attribute :>> mode = "powered recovery";
        part hardware : Component subsets components {
            attribute :>> product = "Eight separate Camera Module 3 Wide heads, sealed pods and CSI harness";
            attribute :>> unitKg = primary.cameras.massKg+primary.optics.massKg+0.080;
            attribute :>> basis = "Same optical component estimates as primary plus 80 g dedicated flexes/mounts; no shared primary sensor credit";
        }
        attribute :>> estimatedAverageBusW = (primary.cameraCountActive*primary.cameraRailW+0.1)/0.9;
        attribute :>> estimatedPeakBusW = (primary.cameraCountActive*primary.cameraPeakRailW+0.1)/0.9;
        doc /* Optical-only backup; no backup AIS receiver or radio-navigation
         * dependence. Perception remains unqualified at night, spray and inversion. */
    }
    part support : Assembly {
        attribute :>> identifier = "REC-SUPPORT: independent rails, enclosure, watchdog and service-bank takeover";
        attribute :>> mode = "powered recovery";
        part hardware : Component subsets components {
            attribute :>> product = "Separate TPS543620/TPS55288 rails, capable recovery-control MCU (exact device TBD), independent watchdog/inhibits, isolated UART arbitration, TS3A27518E storage-bus ownership switch, backfeed-blocking service supply switches, enclosure and harness";
            attribute :>> unitKg = 0.350;
            attribute :>> basis = "PCB/isolation 0.10 kg, enclosure 0.15 kg, dedicated harness/connectors 0.10 kg";
        }
        attribute :>> estimatedAverageBusW = 0.4;
        attribute :>> estimatedPeakBusW = 0.8;
        attribute standbyBusW : Real = 0.05;
        doc /* Recovery MCU owns independent navigation, assessments, supervision and
         * recovery commands. Existing support mass and 0.4 W active / 0.8 W peak /
         * 0.05 W standby allocations are provisional for the expanded role; no
         * measured fit or new sleep saving is claimed. Shared telemetry and
         * signals are intended to survive primary-bank loss through
         * isolated takeover. They remain single installed loads and are charged
         * to the active bank only. Simultaneous physical failure of shared heads
         * remains a common cause; backup does not eliminate every failure. */
    }
    part storage : MarineEquipment::Installation {
        attribute :>> identifier = "REC-PACK: independent Molicel P45B 4S4P protected pack";
        attribute :>> source = "models/configurations/installation-storage.sysml; evidence/sensing/2026-11-29-installation/sources.json";
        attribute :>> electricalDemandApplicable = false;
        attribute :>> estimatedMassKg = BlueDogConfigurationInstalledStorage::recovery.massKg;
        attribute :>> supportIncluded = true;
        attribute :>> functionalCoverageComplete = true;
    }
    attribute essentialBusW : Real = controller.estimatedAverageBusW+navigation.estimatedAverageBusW+
        observation.estimatedAverageBusW+support.estimatedAverageBusW+drives.estimatedAverageBusW+
        BlueDogConfigurationServicePower::recoverySignals.averagePower/(1 [W]);
    attribute essentialPeakBusW : Real = controller.estimatedPeakBusW+navigation.estimatedPeakBusW+
        observation.estimatedPeakBusW+support.estimatedPeakBusW+drives.estimatedPeakBusW+
        BlueDogConfigurationSharedInstallation::telemetry.estimatedPeakBusW+
        BlueDogConfigurationSharedInstallation::signals.estimatedPeakBusW+
        BlueDogConfigurationSharedInstallation::records.estimatedPeakBusW;
    private alias storagePolicy for BlueDogConfigurationOperatingEnvironment::Inputs;
    attribute motorWithdrawalW : Real = BlueDogMissionEnergy::BatteryLoadW(
        propulsion.activePairBusW,storagePolicy.discharge_efficiency);
    attribute essentialWithdrawalW : Real = -BlueDogMissionEnergy::CandidateRateW(
        essentialBusW,0,0,true,storagePolicy.charge_efficiency,storagePolicy.discharge_efficiency,
        0,storagePolicy.self_discharge_W);
    attribute standbyWithdrawalW : Real = -BlueDogMissionEnergy::CandidateRateW(
        support.standbyBusW,0,0,true,storagePolicy.charge_efficiency,storagePolicy.discharge_efficiency,
        0,storagePolicy.self_discharge_W);
    doc /* Recovery planning consumes stored-energy withdrawal rates, not load-bus
     * demand. Apply the same provisional storage efficiency policy as the main
     * pack. Self-discharge belongs once to essentials or standby; never also to
     * motor demand. Terminal peak-current comparison still uses bus watts. */
    dependency recoveryFunction from propulsion to BlueDogRequirements::recoveryPropulsion;
    dependency independentFunction from controller to BlueDogArchitecturePhysical::IC01Candidate::recoveryController;
    dependency recoveryEnergy from storage to BlueDogRequirements::recoveryEnergy;
}
