package BlueDogWormAssembly {
    private import ScalarValues::*;
    private alias base for BlueDogWormDrive::Inputs;
    private alias prior for BlueDogWormDrive::Search;
    private alias report for BlueDogWingHealth::Inputs;
    doc /* Host-only V2 worm candidate on NR-01-W105. The public sailing
     * adapter binds motor columns, Hardware and Inputs. Use Search to
     * extend the existing grid. The physical article and the controller
     * clock remain unchanged. Component assumptions, margin calculations
     * and calibration plan in projects/sailing/analysis/worm_assembly.md. */

    part bench {
        ref part rig = BlueDogWingFeedback::trial105;
        ref part transport = BlueDogWingHealth::trial;
        attribute logicV : Real = 3.3;
        attribute gateV : Real = 6;
        attribute efficiency : Real = 0.85;
        attribute localClockMHz : Real = 26;
        attribute currentLoopHz : Real = 20000;
        attribute coreA : Real = 0.00285;
        attribute analogA : Real = 0.005;
        attribute peripheralA : Real = 0.0015;
        attribute transducerA : Real = 0.0034;
        attribute bridgeA : Real = 0.00125;
        attribute bootstrapA : Real = 0.00021;
        attribute reportW : Real = 0.0004;
        attribute housekeepingW : Real = 0.001;
        attribute shutdownW : Real = 0.0003;
        attribute retentionW : Real = 0.0006;
        doc /* Local G431 with timers, ADCs and built-in current amplifiers.
         * Scale active bridge and three bootstrap loads from TI DRV8300.
         * Switched gate rail required in sleep. Two angular channels on
         * the logic rail when active. Base standby includes periodic health
         * reporting, retained state, rail leakage and power distribution.
         * Add sparse wing monitor energy per sample. All are hypotheses. */
    }
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Job.worm.v2. SI except integer milliseconds. Effective per
         * phase series choke, sensing shunt and conducting switch. PWM
         * switching edge sum, diode conduction per dead interval, six
         * gates and effective switched capacitance per leg. Ripple fraction
         * scales V/(4Lf) peak-to-peak, conditional on unknown modulation.
         * Check the full envelope separately. */
        out attribute monitorMs : Integer = 20;
        out attribute breakawayMs : Integer = 100;
        out attribute monitorJ : Real = 0.000016;
        out attribute mosfetOhm : Real = 0.032;
        out attribute shuntOhm : Real = 0.010;
        out attribute switchHz : Real = 40000;
        out attribute edgeS : Real = 0.00000005;
        out attribute deadS : Real = 0.0000002;
        out attribute diodeV : Real = 0.85;
        out attribute gateChargeC : Real = 0.000000003;
        out attribute gateV : Real = bench.gateV;
        out attribute gateEfficiency : Real = bench.efficiency;
        out attribute parasiticF : Real = 0.0000000005;
        out attribute chokeH : Real = 0.00015;
        out attribute chokeOhm : Real = 0.06;
        out attribute rippleFraction : Real = 0.25;
    }
    analysis Hardware {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Apply these common replacements to the named motor preset.
         * Explicit switching and conduction losses replace aggregate
         * efficiency. No energy credit from changing the local observer.
         * Effective polished steel/bronze coefficients are optimistic. */
        out attribute frictionCoefficient : Real = 0.05;
        out attribute staticFrictionCoefficient : Real = 0.07;
        out attribute ratio : Real = 40*6;
        out attribute leadRad : Real = 0.029403288204005115;
        out attribute inverterEfficiency : Real = 1;
        out attribute activeW : Real = (bench.logicV*(bench.coreA + bench.analogA +
            bench.peripheralA + 2*bench.transducerA) + bench.gateV*(bench.bridgeA +
            3*bench.bootstrapA))/bench.efficiency + bench.reportW + bench.housekeepingW;
        out attribute standbyW : Real = bench.housekeepingW + bench.reportW +
            bench.shutdownW + bench.retentionW;
    }
    analysis LargerMotor {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* FAULHABER 3268G018BX4, nominal 18 V, driven below nominal at
         * the same bus as the 22 mm families. Catalogue mass 290 g excludes
         * any gear or enclosure. Same current and phase conventions as
         * BlueDogWormDrive::Motors. No claim of space or cooling. */
        attribute peakRatio : Real = 0.78*1.4142135623730951;
        out attribute motor : String = "3268G018BX4";
        out attribute torqueNmPerA : Real = 0.0343/peakRatio;
        out attribute resistanceOhm : Real = 0.92/2;
        out attribute inductanceH : Real = 0.0000676/2;
        out attribute currentLimitA : Real = 2.63*peakRatio;
        out attribute motorInertiaKgM2 : Real = 0.0000063;
        out attribute motorDragNm : Real = 0.0016;
        out attribute motorViscousNmPerRadS : Real = 0.0000011*60/(2*3.141592653589793);
        out attribute thermalKW : Real = 1.7+8.8;
        out attribute heatCapacityJK : Real = 16/1.7;
    }
    analysis Search {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Overlay on BlueDogWormDrive::Search. Keep independent
         * weather, calibration cases, health injection and development
         * challenges distinct. Do not use the reserved seeds for tuning.
         * The 32GPT diagnostic is exclusive to the larger motor with a
         * 30-tooth wheel. Catalogue 3.6 is rounded. Add upper-bound input
         * inertia including the pinion in g mm², separate from wing and
         * rotor inertias. The other pregear studies retain the original
         * inertia omission. Speed and position loop response times in s. */
        out attribute developmentFirst : Integer = prior.developmentFirst;
        out attribute developmentDraws : Integer = 3;
        out attribute validationFirst : Integer = 491723;
        out attribute validationDraws : Integer = 4;
        out attribute trainChallengeSeeds : Integer [2] ordered nonunique = (712151,712155);
        out attribute reservedFirst : Integer = 851640;
        out attribute reservedDraws : Integer = 16;
        out attribute stressDraws : Integer = 2;
        out attribute quotients : Integer [4] ordered nonunique = (30,32,34,36);
        out attribute preRatios : Integer [5] ordered nonunique = (4,5,6,7,8);
        out attribute matchedMotor : String = LargerMotor.motor;
        out attribute matchedPreRatio : Real = 3.6;
        out attribute matchedTeeth : Integer = 30;
        out attribute matchedRatio : Real = matchedPreRatio*matchedTeeth/prior.starts;
        out attribute pinionInertiaKgM2 : Real = 274*0.000000001;
        out attribute matchedInertiaKgM2 : Real = LargerMotor.motorInertiaKgM2 + pinionInertiaKgM2;
        out attribute wakeBandRad : Real [4] ordered nonunique = (0.004,0.005,0.007,0.012);
        out attribute sleepMs : Integer [3] ordered nonunique = (10,20,50);
        out attribute speedTauS : Real [3] ordered nonunique = (base.speedTauS,0.035,0.045);
        out attribute positionTauS : Real [9] ordered nonunique =
            (0.10,0.14,0.18,0.20,0.22,0.24,0.26,0.28,0.30);
        out attribute standardMu : Real = base.frictionCoefficient;
        out attribute standardStaticMu : Real = base.staticFrictionCoefficient;
        out attribute highActiveW : Real = 0.1;
        out attribute highFetOhm : Real = 0.05;
        out attribute highChokeOhm : Real = 0.08;
        out attribute lowChokeH : Real = 0.000108;
        out attribute adverseEdgeS : Real = 0.00000010;
        out attribute adverseDeadS : Real = 0.00000035;
        out attribute adverseChargeC : Real = 0.000000004;
        out attribute adverseF : Real = 0.000000001;
        out attribute lowGateEfficiency : Real = 0.75;
        out attribute maxRippleFraction : Real = 1;
        out attribute rateFraction : Real = 0.95;
        out attribute monitorMs : Integer = Inputs.monitorMs;
        out attribute lateJamS : Real = 20;
        out attribute healthFaultMs : Integer = 2000;
        out attribute healthRestoreMs : Integer = 5000;
        out attribute standbyBudgetW : Real = Hardware.standbyW + Inputs.monitorJ*1000/Inputs.monitorMs;
        out attribute gateW : Real = 6*Inputs.gateChargeC*Inputs.gateV*Inputs.switchHz/Inputs.gateEfficiency;
        out attribute cyclesPerControl : Real = bench.localClockMHz*1000000/bench.currentLoopHz;
        objective aligned {
            require constraint { monitorMs > 0 and monitorMs <= report.periodMs and
                report.periodMs + report.delayMs <= report.maxAgeMs and healthFaultMs < healthRestoreMs }
        }
    }

    requirement virtualHealth {
        doc /* Apply the W105 virtual energy and paired mission criteria.
         * Additionally require low-grip startup and moving lock, 95% of
         * target speed at 90% load under the existing effort limit, and
         * a report and a retrieval request on every jam challenge.
         * Require retrieval on loss of health. No field acceptance or
         * net shaft torque increase follows this diagnostic. */
    }
    verification def Screen {
        subject article = bench;
        metadata virtualAnalysis : VerificationCases::VerificationMethod {
            kind = VerificationCases::VerificationMethodKind::analyze;
        }
        doc /* Same paired denominators and bus boundary as the earlier
         * Screen. Use ungoverned dynamometer speed at full load, separately
         * record the governed shortfall. Count unique exposed jobs per
         * intervention, never repeat packets. Missing jobs or unverified
         * provenance prevent submission. */
        in attribute speedRadS : Real;
        in attribute standbyW : Real;
        in attribute lock : Boolean;
        in attribute meanW : Real;
        in attribute upwindW : Real;
        in attribute driveW : Real;
        in attribute upwindDriveW : Real;
        in attribute nUpwind : Integer;
        in attribute finishedUpwind : Integer;
        in attribute lostCells : Integer;
        in attribute lostFinishes : Integer;
        in attribute newHazards : Integer;
        in attribute lostRetrievals : Integer;
        in attribute trips : Integer;
        in attribute slipperyLock : Boolean;
        in attribute slipperyDynamicLock : Boolean;
        in attribute governedMarginSpeedRadS : Real;
        in attribute jamAttempts : Integer;
        in attribute jamReports : Integer;
        in attribute jamRetrievals : Integer;
        in attribute monitorFailures : Integer;
        in attribute monitorRetrievals : Integer;
        out attribute speedOK : Boolean = speedRadS >= prior.rate;
        out attribute marginOK : Boolean = governedMarginSpeedRadS >= prior.rate*Search.rateFraction;
        out attribute standbyOK : Boolean = standbyW >= 0 and standbyW < prior.standbyW;
        out attribute lockOK : Boolean = lock and slipperyLock and slipperyDynamicLock;
        out attribute meanOK : Boolean = meanW >= 0 and meanW < prior.targetW;
        out attribute upwindOK : Boolean = upwindW >= 0 and upwindW < prior.targetW;
        out attribute drivesOK : Boolean = driveW >= meanW and upwindDriveW >= upwindW and
            driveW < prior.driveW and upwindDriveW < prior.driveW;
        out attribute completionOK : Boolean = nUpwind > 0 and finishedUpwind <= nUpwind and
            finishedUpwind >= prior.completion*nUpwind and lostFinishes == 0;
        out attribute coverageOK : Boolean = lostCells == 0;
        out attribute hazardsOK : Boolean = newHazards == 0;
        out attribute recoveryOK : Boolean = lostRetrievals == 0;
        out attribute tripsOK : Boolean = trips == 0;
        out attribute jamsOK : Boolean = jamAttempts > 0 and jamReports == jamAttempts and jamRetrievals == jamAttempts;
        out attribute monitorOK : Boolean = monitorFailures > 0 and monitorFailures == monitorRetrievals;
        out attribute screenOK : Boolean = speedOK and marginOK and standbyOK and lockOK and meanOK and
            upwindOK and drivesOK and completionOK and coverageOK and hazardsOK and recoveryOK and
            tripsOK and jamsOK and monitorOK;
        objective comparison { verify virtualHealth; }
        return virtualVerdict : VerificationCases::VerdictKind =
            if nUpwind <= 0 or jamAttempts <= 0 or monitorFailures <= 0 ?
            VerificationCases::VerdictKind::inconclusive else VerificationCases::PassIf(screenOK);
    }
    dependency rationale from bench to BlueDogDecisions::Design::holdingDrive;
    dependency drive from bench to BlueDogWormDrive::experiment;
    dependency energy from virtualHealth to BlueDogWormDrive::virtualDuty;
    dependency operatingBasis from virtualHealth to BlueDogWingFeedback::virtualBlock;
    dependency mastControl from bench to BlueDogFirmwareArchitecture::VesselControlRust;
    dependency reports from virtualHealth to BlueDogWingHealth::HealthTransport;
    dependency authority from Inputs to BlueDogSimulationRequirements::configurationAuthority;
    dependency measurement from Screen to BlueDogSimulationInterfaces::EvidenceManifest;
    dependency scope from Screen to BlueDogRequirementsEnergy::energyEvidenceReadiness;
    dependency motors from Search to BlueDogWormDrive::Motors;
    dependency alternative from Search to LargerMotor;
    dependency electrical from Search to Hardware;
    dependency control from Search to Inputs;
}
