package BlueDogAnalysisSizing {
    private import ScalarValues::*;
    public import MechanicsMassCalculations::*;
    private import BlueDogRequirementsStructure::material;
    doc /* CAD/mesh metrics supply geometry; native calculations own material mass,
     * center of gravity and engineering loads. All numerical process allocations
     * and aerodynamic discrepancy factors remain provisional evidence inputs. */
    analysis Inputs {
        out attribute designNames : String [*] ordered nonunique = ("length_m", "beam_m", "bottom_depth_m", "deck_height_m", "sail_m2", "sail_AR", "camber_scale", "wing_thickness_scale", "mast_fraction", "mast_x_fraction", "keel_m2", "keel_span_m", "rudder_m2", "rudder_span_m", "rudder_arm_fraction", "ballast_kg", "battery_Wh", "panel_m2", "wing_torque_Nm", "rudder_torque_Nm", "hull_glass_kg_m2", "wing_glass_kg_m2", "keel_glass_kg_m2", "rudder_glass_kg_m2", "hull_rib_pitch_m", "foil_rib_pitch_m", "battery_x_fraction", "battery_z_fraction", "hull_fullness_exponent");
        out attribute referenceDesign : Real [*] ordered nonunique = MarineDesign::DesignVector(BlueDogConfigurations::reference);
        out attribute parameterNames : String [*] ordered nonunique = ("resinGlassRatio", "gearboxEfficiency", "motorEfficiency", "wingNoLoadW", "wingControllerW", "wingMotorHoldingW", "wingMoveFraction", "wingHoldingFraction", "rudderHoldingWPerNm", "rudderMoveFraction", "electronicsW", "solarResourceFactor", "batteryWhKg", "laminateKnockdown", "profileCd", "wingClLimit", "wingLiftScale", "wingDragScale", "wingRateRadS", "rudderRateRadS", "driveKgPerNm", "wingDriveBaseKg", "fixedEquipmentKg", "attachmentKg", "residuaryResistanceFactor", "viscousFormFactor", "foilClLimit", "foilEfficiency", "foilCd", "airNu", "waterNu", "waterDensity", "airDensity", "ballastDensity", "gravity", "loadFactor", "assemblyLimitKg", "panelCoverage", "elevatedEquipmentKg", "elevatedEquipmentXFraction", "elevatedEquipmentAboveDeckM");
        out attribute parameterValues : Real [*] ordered nonunique = MarineDesign::ParametersVector(BlueDogConfigurations::assumptions);
        out attribute materialValues : Real [*] ordered nonunique = (material.tapeWidth, material.printTile, material.tapeDryMass, material.petgDensity, material.hullPrintWall, material.finishingMass, material.ribHeight, material.glassDensity, material.epoxyDensity, material.foilPrintWall);
        out attribute materialNames : ScalarValues::String [*] ordered nonunique = ("tapeWidth", "printTile", "tapeDryMass", "petgDensity", "hullPrintWall", "finishingMass", "ribHeight", "glassDensity", "epoxyDensity", "foilPrintWall") {
            doc /* Names in the materialValues export order, shared with browser and numerical boundary consumers.*/
        }
    }

    dependency manufacturing from MassProperties to BlueDogRequirementsStructure::hybridConstruction;
    dependency handling from MassProperties to BlueDogRequirementsHandling::liftMass;
    dependency geometryRecovery from MassProperties to BlueDogRequirementsEnvironment::selfRighting;

    package Credibility {
        private import ScalarValues::*;
        part policy {
            attribute minimumUnderwaterAspectRatio : Real = 2;
            attribute rudderStockChordFraction : Real = 0.5;
            attribute rudderLoadChordFraction : Real = 0.25;
            doc /* The geometry rotates about mid-chord. Use the attached-flow
             * symmetric-section quarter-chord force location for the provisional
             * torque arm, rather than an independent 2-percent balance credit.
             * https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/aerodynamic-center/
             * Measured hinge moments and stalled/reversed-flow loads remain open. */
            attribute appendageClearanceM : Real = 0.02;
            doc /* Provisional screening allocations, not universal hydrodynamic limits.
             * AR >= 2 excludes squat foils from the simple finite-wing correction;
             * it does not validate that correction at AR=2. Both keel and rudder
             * need section/finite-span evidence before design acceptance.
             * 20 mm is a provisional rigid-geometry separation, not a deflection
             * or debris allowance. The current architecture has no aft outrigger:
             * rudder stock must be at or forward of the transom. A bracket concept
             * must explicitly add its structure, mass and loads before relaxing this.
             * Theory context: https://ntrs.nasa.gov/citations/19930085047 .
             * That source motivates a domain screen; it does not prescribe AR=2. */
        }
        part passagePolicy {
            attribute durationMultiplier : Real = 1.25;
            attribute delayHours : Real = 6;
            attribute batteryInstalledWhM3 : Real = 200000;
            attribute equipmentInstalledKgM3 : Real = 500;
            attribute usableHullVolumeFraction : Real = 0.5;
            doc /* Provisional selected-window allowances: 25 percent sailing-time
             * allowance plus six hours for traffic/weather delay; no deadline.
             * Battery allocation 200 Wh/litre includes pack enclosure; equipment
             * density 0.5 kg/litre includes installation space. Only half the hull
             * void is credited to account for access, taper and segregation.
             * These are not catalog data or calibrated probabilities. Sensitivity
             * cases must test them; actual equipment and CAD fit remain open. */
        }
        analysis Inputs {
            out attribute values : Real [5] ordered nonunique = (passagePolicy.durationMultiplier,passagePolicy.delayHours,passagePolicy.batteryInstalledWhM3,passagePolicy.equipmentInstalledKgM3,passagePolicy.usableHullVolumeFraction);
        }
        analysis SensitivityInputs {
            doc /* One-at-a-time engineering probes, not probability distributions.
             * No probe changes the nominal search constraints. Recovery samples
             * are sparse diagnostics, never dynamic self-righting qualification. */
            out attribute durationMultiplier : Real [3] ordered nonunique = (1,1.25,1.5);
            out attribute delayHours : Real [3] ordered nonunique = (0,6,12);
            out attribute batteryInstalledWhM3 : Real [3] ordered nonunique = (150000,200000,250000);
            out attribute equipmentInstalledKgM3 : Real [3] ordered nonunique = (250,500,750);
            out attribute usableHullVolumeFraction : Real [3] ordered nonunique = (0.35,0.5,0.65);
            out attribute minimumUnderwaterAspectRatio : Real [3] ordered nonunique = (1.5,2,3);
            out attribute recoveryProbeHeels : Real [6] ordered nonunique = (-150,-90,-30,30,90,150);
        }
        dependency enduranceScope from passagePolicy to BlueDogRequirements::multiDayEndurance;
        dependency reserveScope from passagePolicy to BlueDogRequirements::lowEnergyRecovery;
        dependency packagingScope from passagePolicy to BlueDogRequirements::transportability;
        dependency steeringScope from policy to BlueDogRequirements::navigationAndControl;
        dependency handlingScope from policy to BlueDogRequirements::transportability;
        dependency structureScope from policy to BlueDogRequirementsStructure::structuralIntegrity;
        comment remainingAcceptanceGaps /* Geometry screening is necessary but insufficient.
         * Candidate voyage energy (including reserve and weather delays), component
         * volume/installation space, real foil polars and stall/ventilation,
         * rudder stock/bearings and joints, fatigue/slamming, dynamic recovery and
         * packaging of 250 mm printed segments remain acceptance work.
         * Do not promote coarseFeasible to a credible or mission-qualified design.
         * Report hull length separately from the complete operating envelope;
         * the owner-selected challenge limit is 1.2 m overall. */
    }

    package Evidence {
        private import ScalarValues::*;
        part def Scenario {
            attribute label : String;
            attribute numericallyBalanced : Boolean;
            attribute operatingMargins : Real [1..*] ordered nonunique;
            attribute structuralMargins : Real [1..*] ordered nonunique;
            attribute routeMargins : Real [1..*] ordered nonunique;
            attribute restoringMomentsNm : Real [1..*] ordered nonunique;
            attribute missingPitchRoots : Integer;
            attribute pitchUnstableSamples : Integer;
            attribute diagnosticControlCases : Integer;
            attribute easterlyHours : Real;
            attribute westerlyHours : Real;
            attribute massKg : Real;
            attribute evidenceAccepted : Boolean;
            attribute acceptanceRouteMargins : Real [1..*] ordered nonunique default = routeMargins;
            attribute operatingScreensPass : Boolean = numericallyBalanced and
                operatingMargins->ControlFunctions::forAll { in x : Real; x >= -0.0001 } and
                structuralMargins->ControlFunctions::forAll { in x : Real; x >= -0.0001 } and
                acceptanceRouteMargins->ControlFunctions::forAll { in x : Real; x >= -0.0001 };
            attribute sampledRollPositive : Boolean = missingPitchRoots == 0 and
                restoringMomentsNm->ControlFunctions::forAll { in x : Real; x > 0 };
            doc /* Recorded numerical evidence only. Route durations from diagnostic
             * energy-unconstrained controls are not sustained-operation claims.
             * sampledRollPositive does not assert pitch stability or dynamic recovery.
             * evidenceAccepted is an independent review disposition, never inferred
             * from numerical convergence or these screening predicates. */
        }
        analysis def Review {
            subject scenario : Scenario;
            out attribute operatingScreensPass : Boolean = scenario.operatingScreensPass;
            out attribute sampledRollPositive : Boolean = scenario.sampledRollPositive;
            out attribute evidenceAccepted : Boolean = scenario.evidenceAccepted;
            metadata rationale : ModelingMetadata::Rationale { text = "Recorded margins are inspected with explicit tolerances. The numerical model omits physical qualification evidence; this analysis is not a verification case."; }
        }
        dependency operatingEvidence from Review to BlueDogRequirementsPerformance::legProgress;
        dependency durationEvidence from Review to BlueDogRequirementsPerformance::passageDuration;
        dependency energyEvidence from Review to BlueDogRequirements::lowEnergyRecovery;
        dependency structureEvidence from Review to BlueDogRequirementsStructure::structuralIntegrity;
        dependency recoveryEvidence from Review to BlueDogRequirementsEnvironment::selfRighting;
    }

    package Uncertainty {
        private import ScalarValues::*;
        doc /* Explicit engineering sensitivity brackets, not calibrated probability
         * distributions or qualified tolerances. They expose dependence on missing
         * material/actuator/polar/environment evidence; they do not replace it. */
        analysis Inputs {
            out attribute nominal : Real [41] ordered nonunique = BlueDogAnalysisSizing::Inputs.parameterValues;
            out attribute construction : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect { in i : Integer; if i == 1 ? 1.2 else if i == 13 ? 120 else if i == 14 ? 0.7 else if i == 21 ? 0.225 else if i == 23 ? 3 else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
            out attribute aerodynamic : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect { in i : Integer; if i == 15 ? BlueDogAnalysisAerodynamicPolicy::stress.profileCd else if i == 16 ? BlueDogAnalysisAerodynamicPolicy::stress.clLimit else if i == 17 ? BlueDogAnalysisAerodynamicPolicy::stress.liftScale else if i == 18 ? BlueDogAnalysisAerodynamicPolicy::stress.dragScale else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
            out attribute hydrodynamic : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect { in i : Integer; if i == 25 ? 1.3 else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
            out attribute energy : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect { in i : Integer; if i == 2 ? 0.25 else if i == 3 ? 0.7 else if i == 5 ? 0.15 else if i == 7 ? 0.05 else if i == 8 ? 0.95 else if i == 10 ? 0.1 else if i == 11 ? 5.5 + BlueDogConfigurationWindEquipment::challenge.busPowerW else if i == 12 ? 0.45 else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
            out attribute combined : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect { in i : Integer; if i == 25 ? 1.3 else if i == 1 ? 1.2 else if i == 13 ? 120 else if i == 14 ? 0.7 else if i == 21 ? 0.225 else if i == 23 ? 3 else if i == 15 ? BlueDogAnalysisAerodynamicPolicy::stress.profileCd else if i == 16 ? BlueDogAnalysisAerodynamicPolicy::stress.clLimit else if i == 17 ? BlueDogAnalysisAerodynamicPolicy::stress.liftScale else if i == 18 ? BlueDogAnalysisAerodynamicPolicy::stress.dragScale else if i == 2 ? 0.25 else if i == 3 ? 0.7 else if i == 5 ? 0.15 else if i == 7 ? 0.05 else if i == 8 ? 0.95 else if i == 10 ? 0.1 else if i == 11 ? 5.5 + BlueDogConfigurationWindEquipment::challenge.busPowerW else if i == 12 ? 0.45 else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
            out attribute nominalRoute : Real [7] ordered nonunique = (0.95,0.5,1,BlueDogMission::Course::policy.referenceLegLengthM,0,0.5,1);
            out attribute adverseRoute : Real [7] ordered nonunique = (0.90,0.75,1.25,BlueDogMission::Course::policy.referenceLegLengthM,0,0.5,1);
        }
        dependency materialEvidence from Inputs to BlueDogRequirementsStructure::structuralIntegrity;
        dependency energyEvidence from Inputs to BlueDogRequirementsEnergy::sustainedEnergyFeasibility;
        dependency routeEvidence from Inputs to BlueDogRequirementsPerformance::cruiseEvidence;
    }
    package NumericalScreens {
        private import ScalarValues::*;
        doc /* Numerical screening only. Strict coarse-search inequalities preserve the existing optimizer convention; they are distinct from the inclusive recorded-replay margin screen and do not qualify a design. */
        calc def CoarseFeasible {
            in maximumResidual : Real;
            in minimumMargin : Real;
            in tolerance : Real default = 0.0001;
            return feasible : Boolean = tolerance > 0 and maximumResidual >= 0 and maximumResidual < tolerance and minimumMargin > -tolerance;
        }
        calc def ConvergenceScreen {
            in maximumDifferences : Real [1..*] ordered nonunique;
            in absoluteTolerances : Real [1..*] ordered nonunique;
            return passes : Boolean = SequenceFunctions::size(maximumDifferences) == SequenceFunctions::size(absoluteTolerances) and
                (1..SequenceFunctions::size(maximumDifferences))->ControlFunctions::forAll { in i : Integer;
                    maximumDifferences#(i) >= 0 and absoluteTolerances#(i) >= 0 and maximumDifferences#(i) <= absoluteTolerances#(i) };
        }
    }
}
