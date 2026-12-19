package BlueDogDriveEnergy {
    private import ScalarValues::*;

    doc /* V2 equipment-bus experiment on virtual NR-01-W105 only.
     * No new actuator selection, change to vessel authority, deletion of
     * perception or installed budget credit. The gate in BlueDogActuatorEnergy
     * stays independent of any power consumed by the sensors and controller. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Effective torque constants at the output include gearing.
         * Winding resistance in ohms. Hypothetical regulated 12 V drives.
         * Free currents are provisional fits to about 1 W electrical
         * demand at 1.45 rad/s wing and 2 rad/s rudder. The wing uses
         * the current gearbox assumption. Other motor constants, limits,
         * disabled draw and rudder efficiency need bench identification.
         * The last four entries are retained equipment-bus allocations,
         * not claims of consumption or authorization for reduced sizing. */
        out attribute railV : Real = 12;
        out attribute driveEfficiency : Real = BlueDogUpwind::Power.railEfficiency;
        out attribute disabledW : Real = 0.005;
        out attribute wingLocked : Boolean = true;
        doc /* With a non-backdriving wing, the enabled driver remains
         * powered but no winding current is needed for static holding.
         * A sensitivity can instead request active holding and braking.
         * The disabled mechanical restraint remains an unverified
         * assumption in either case. */
        out attribute wingGear : Real = BlueDogConfigurations::assumptions.gearboxEfficiency;
        out attribute rudderGear : Real = 0.65;
        out attribute wingNmPerA : Real = 1.5;
        out attribute rudderNmPerA : Real = 0.55;
        out attribute wingOhm : Real = 2;
        out attribute rudderOhm : Real = 1.8;
        out attribute wingLimitA : Real = 2;
        out attribute rudderLimitA : Real = 2;
        out attribute wingFreeA : Real = 0.17;
        out attribute rudderFreeA : Real = 0.38;
        out attribute mcuAllocationW : Real = BlueDogConfigurationSharedInstallation::housekeeping.quiescentBusW;
        out attribute gnssAllocationW : Real = BlueDogConfigurationSharedInstallation::navigation.estimatedAverageBusW;
        out attribute windAllocationW : Real = BlueDogConfigurationWindEquipment::challenge.busPowerW;
        out attribute attitudeAllocationW : Real = BlueDogConfigurationSharedInstallation::primary.interfaceRailW / BlueDogUpwind::Power.railEfficiency;
    }

    calc def DriveBusW {
        doc /* Check one axis in SI units after limiting, with absorbed work
         * discarded. Motion and winding loss are on the regulated rail.
         * Controller quiescent and disabled loads are bus-side. */
        in outputW : Real;
        in currentA : Real;
        in resistanceOhm : Real;
        in gearEfficiency : Real;
        in supplyEfficiency : Real;
        in controllerW : Real;
        return : Real;
        controllerW + (outputW / gearEfficiency + currentA * currentA * resistanceOhm) / supplyEfficiency
    }
    calc def ComponentMarginW {
        doc /* Preserve each installed allocation as a floor on that
         * component in the full bus. Credit no overlap twice. */
        in allocationW : Real;
        in measuredModelW : Real;
        return : Real;
        if allocationW > measuredModelW ? allocationW - measuredModelW else 0.0
    }
    part trial {
        ref part control : BlueDogFirmwareArchitecture::VesselControlRust;
        attribute simulator : String = "projects/sailing/src/river/dynamic.rs";
        attribute procedure : String = "projects/sailing/analysis/drive_energy.md";
        attribute checks : String = "projects/sailing/tests/test_drive_energy.py";
        doc /* Compare state estimation, planning, control and both axes
         * independently of the complete bus. Charge activity on actual
         * dispatches, not on displayed frames. Include disabled and fault
         * intervals. Use midpoint motion, signed load, friction and holding
         * current. Flag unsupported demands rather than claiming calibrated
         * torque delivery or silently accepting infeasible motion. */
    }
    verification def CheckMeter {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Check bus and storage closure, signed load, coast, no load,
         * holding, jam, current and voltage limits, quiet and active control,
         * GNSS acquisition, blind and missing reports. Compare paired
         * outcomes with the original actuator criteria. Capture synchronized
         * rail current, voltage, speed, torque and temperature before
         * physical use. Synthetic short peaks cannot establish E-203. */
        objective acceptance {
            verify BlueDogActuatorEnergy::energyComparison;
            verify BlueDogRequirementsEnergy::energyEvidenceReadiness;
            verify BlueDogRequirementsEnergy::peakSupplyCapability;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency driveSettings from trial to Inputs;
    dependency motorCalculation from trial to DriveBusW;
    dependency floorCalculation from trial to ComponentMarginW;
    dependency driveSubject from trial to BlueDogWingFeedback::trial105;
    dependency driveReference from trial to BlueDogUpwind::Power;
    dependency driveEvidence from CheckMeter to trial;
}
