package BlueDogScienceHull {
    private import ScalarValues::*;
    part def Parent {
        doc /* H1 is an SC-01 sail study, in metres, kilograms and seconds.
         * Origin at mid-length on construction plane, x forward, y port, z up.
         * Depth to keel shoulder. Span below shoulder. Sweep from vertical
         * between shoulder and toe, with a straight aft edge. Surface is
         * finished outside glass. Round plan sections converge on a flat sole.
         * Dry bench access from the deck with a separate F1 port-side wet head.
         * No approved offsets, laminate, speed, stability or fit evidence. */
        attribute length : Real = 1.32;
        attribute beam : Real = 0.38;
        attribute deck : Real = 0.125;
        attribute depth : Real = 0.105;
        attribute span : Real = 0.36;
        attribute aft : Real = -0.255;
        attribute rootChord : Real = 0.535;
        attribute rootWidth : Real = 0.118;
        attribute toeWidth : Real = 0.068;
        attribute sweepDeg : Real = 36;
        doc /* The central bay is a gross packaging envelope.
         * Below the C1 tray floor it includes the fixed F1 wet pocket.
         * The combined mass datum assumes transverse balance. The wet head exits to port via F1.
         * Reweigh each assembly, including its transverse offset. */
        attribute labX : Real = -0.055;
        attribute labBottom : Real = -0.165;
        attribute labLength : Real = 0.155;
        attribute labWidth : Real = 0.064;
        attribute clearance : Real = 0.006;
        attribute waterDensity : Real = 1000;
        attribute ballastDensity : Real = 7800;
        attribute ballastKg : Real = 8;
        attribute ballastHeight : Real = 0.095;
        attribute skinKgM2 : Real = 2.4;
        attribute structureKg : Real = BlueDogChassis::allowance.installedKg;
        attribute rigKg : Real = 1.25;
        attribute rigZ : Real = 0.65;
        attribute labZ : Real = -0.065;
        attribute machineryZ : Real = 0.015;
        attribute machineryTravel : Real = 0.35;
        attribute sail : Real = 0.40;
        attribute aspect : Real = 3.6;
        attribute mast : Real = 0.105;
        attribute rudder : Real = 0.022;
        attribute rudderSpan : Real = 0.20;
        attribute arm : Real = 0.52;
        attribute beamStep : Real = 0.025;
        attribute spanStep : Real = 0.04;
        attribute sweepStepDeg : Real = 4;
        doc /* Screening allowances. Total includes the SC-01 sail subtotal once.
         * Installed lab is separated from the rest of that subtotal. Trim by
         * solving the required centroid of the remaining equipment. C1 resolves
         * the two drives at their axes and other structure at midships.
         * Uniform skin includes deck, PET-G and glass. Dense ballast occupies a
         * fraction of the lower keel. Use the three steps for a local grid.
         * Rudder and wing are trial force surfaces, outside the loft. */
    }
    part study {
        ref part parent = BlueDogScience::vessel.hull;
        attribute equipmentKg : Real = BlueDogScienceBudget::sail.subtotalKg - labKg;
        attribute labKg : Real = BlueDogScienceBudget::inputs.instrumentKg;
        attribute usableWh : Real = BlueDogScienceBudget::sail.usableWh;
        attribute reserveWh : Real = usableWh - BlueDogScienceBudget::sail.deployableWh;
        attribute averageW : Real = BlueDogScienceBudget::sail.dailyWh / 24;
    }
    dependency loading from study to BlueDogScienceBudget::sail;
    part steeringTrial {
        doc /* SC-01 H1 sensitivity only. Fit the transverse economy pilot
         * to the parent foil at midchord with the sailing simulator's
         * thin-plate pressure arm. Borrow BlueDogDriveEnergy Inputs motor
         * constants and BlueDogUpwind Power hinge, friction and speed
         * threshold as explicit surrogates. Charge active holding and
         * braking on both axes. Disabled angles frozen by the simulation.
         * Driver input per enabled axis from the common 2804 component
         * screen, splitting shared feed overhead equally at nominal pack voltage. No installed motor,
         * mechanical fit, service interval or science credit inferred. */
        attribute allocationW : Real = BlueDogScienceBudget::inputs.actuatorW;
        attribute driverW : Real = BlueDogScienceBudget::nominalFeed.pairW / 2;
        attribute highBiasW : Real = (BlueDogScienceBudget::nominalFeed.feedMW
            + 2 * BlueDogScienceBudget::nominalFeed.higherMW) / 2000;
        attribute pressureScale : Real = 1;
        attribute pivot : Real = 0.5;
        attribute wingLocked : Boolean = false;
    }
    dependency trialLoading from steeringTrial to study;
    part coupledTrial {
        doc /* H1 development sensitivity. Re-solve the trial105 crescent
         * section on the parent planform. Borrow the 35 ms V2 worm bench
         * drive for both axes, retaining its inner controller gains and
         * testing the provisional rudder torque ceiling. For a first
         * inertia estimate treat the rig allowance and a 150 g portion
         * of the steering allowance as uniform midchord plates. No added
         * hardware mass or fit claim. Compare sectional appendage immersion
         * and local wave velocity against single-point loads. */
        attribute rudderPlateKg : Real = 0.15;
        attribute rudderRatingNm : Real = 0.75;
        attribute wingInertiaKgM2 : Real = study.parent.rigKg * study.parent.sail / study.parent.aspect / 12;
        attribute rudderChordM : Real = study.parent.rudder / study.parent.rudderSpan;
        attribute rudderInertiaKgM2 : Real = rudderPlateKg * rudderChordM * rudderChordM / 12;
        attribute spanStrips : Integer = 4;
    }
    dependency coupledLoading from coupledTrial to steeringTrial;
    part surveyTrial {
        doc /* H1 controller and aerodynamic sensitivities. Use the coupled
         * installation. Aim below the synthetic instantaneous tilt screen.
         * A settled opportunity additionally needs uninterrupted prior
         * time within the sampling envelope. Neither earns science credit.
         * The extra aerodynamic grid probes spanwise flow and low speed.
         * Preserve the original attached-flow applicability limits. */
        attribute heelTargetRad : Real = 0.10;
        attribute settleS : Real = 1;
        attribute minProgressMps : Real = 0.35;
        attribute headingOffsetRad : Real = 0.14;
        attribute unloadRad : Real = 0.28;
        attribute lowSpeedMps : Real = 1.8;
        attribute spanFlowDeg : Real = 30;
        attribute alphaStartDeg : Real = -20;
        attribute alphaEndDeg : Real = 24;
        attribute alphaStepDeg : Real = 4;
    }
    dependency surveyLoading from surveyTrial to coupledTrial;
    part passageTrial {
        doc /* SC-006 synthetic H1 pass and reciprocal return. Use the
         * longest course timeout for a 55 m return. The trial pack
         * envelope rounds up two 12 V drives at full current plus
         * retained loads. Neither headway nor a safe site is established.
         * The low-energy challenge matches the river reserve fixture. */
        attribute beatEaseRad : Real = 0.245;
        doc /* Endpoint trim is an H1 controller sensitivity. Require
         * every independent reciprocal forecast to finish. For this
         * screen derate the slowest ground progress by ten percent.
         * This is not a measured lower confidence bound. */
        attribute endpointEaseRad : Real = 0.255;
        attribute forecastCount : Integer = 4;
        attribute progressFactor : Real = 0.90;
        attribute challengeCurrentMps : Real = 1.0;
        attribute planningPackW : Real = 80;
        attribute homeLimitS : Integer = 360;
        attribute lowMarginWh : Real = 0.035;
        attribute assumedReady : Boolean = true;
    }
    dependency passageLoading from passageTrial to surveyTrial;
    part prebuildTrial {
        doc /* SC-006 H1 sensitivity probes. Use new weather draws.
         * Scale aerodynamic force and moment together. Apply unexpected
         * opposing current after the home decision. These are trial
         * perturbations, not measured tolerances or operating limits. */
        attribute draws : Integer = 12;
        attribute wingFraction : Real = 0.20;
        attribute currentErrorMps : Real = 0.15;
        attribute largerErrorMps : Real = 0.30;
    }
    dependency prebuildLoading from prebuildTrial to passageTrial;
    part integratedTrial {
        doc /* SC-01-I1 virtual equipment and environment probes for SC-002, SC-004, SC-006, SC-009 and SC-020. Use K1 joint increments and the F1 face in the H1 frame. Mechanical compatibility unverified. Timing, propagation, battery sag, solar shading, acoustic error, drag and normalized lab response are synthetic sensitivity inputs. Pump off unless explicitly fitted for comparison. No launch, charging forecast or product credit.*/
        attribute version : String = "SC-01-I1";
        attribute keelVariant : String = "K1";
        attribute windVariant : String = "W1F";
        attribute lab : String = "HAB-01A";
        attribute ais : String = "STM32WL33CCV6A";
        attribute motor : String = "DFRobot FIT1034";
        attribute fullV : Real = 16.8;
        attribute emptyV : Real = 12;
        attribute packOhm : Real = 0.12;
        attribute tripA : Real = 4;
        attribute radioDelayMs : Real = 250;
        attribute reportMs : Real = 2000;
        attribute staleMs : Real = 6500;
        attribute rangeM : Real = 1500;
        attribute loss : Real = 0.02;
        attribute nearFarDb : Real = 18;
        attribute fixErrorM : Real = 1.2;
        attribute driftMps : Real = 0.25;
        attribute windArmM : Real = windBlendM + windPlateM + acousticPathM / 2;
        attribute acousticPathM : Real = 0.029;
        attribute clockHz : Real = 1000000;
        attribute soundMps : Real = 343;
        attribute echoS : Real = 0.0000001;
        attribute magBiasUT : Real = 2;
        attribute pumpW : Real = 5;
        attribute pumpLpm : Real = 1;
        attribute pickupM : Real = 0.004;
        attribute primeM : Real = 0.008;
        attribute probeCd : Real = 0.9;
        attribute responseS : Real = 3;
        attribute warmupS : Real = 5;
        attribute sampleDepthM : Real = 0.03;
        attribute calibrationScale : Real = 1;
        attribute foulingPerHour : Real = 0.03;
        attribute queueDepth : Real = 16;
        attribute uploadMs : Real = 2000;
        attribute airC : Real = 20;
        attribute irradiance : Real = 600;
        attribute sunElevationRad : Real = 0.9;
        attribute sunBearingRad : Real = 0.4;
        attribute shadow : Real = 0.55;
        attribute seaDrag : Real = 0.3;
        attribute deckFraction : Real = 1;
        attribute receiverRecoveryMs : Real = 1000;
        attribute watchIntervalMs : Real = 500;
        attribute reportJ : Real = 0.002;
        attribute positionRateMps : Real = 0.08;
        attribute voltageHysteresisV : Real = 0.4;
        attribute statusMs : Real = 30000;
        attribute minimumTestW : Real = 1;
        attribute hostStartMs : Real = 500;
        attribute branchStartMs : Real = 500;
        attribute fixArmM : Real = 0.105;
        attribute fixHeightM : Real = 0.12;
        attribute windClockDivisions : Real = 16;
        attribute simulatedLoadProof : Boolean = true;
        attribute windCircleM : Real = 0.030 {
            doc /* Fixed W1F head on the rotating shaft. Can centres on chord and normal axes, adjacent paths at 45 degrees. acousticPathM is the vertical face gap. Dimensions in metres.*/
        }
        attribute windHeadM : Real = 0.043;
        attribute windMirrorM : Real = 0.042;
        attribute windPostM : Real = 0.003;
        attribute windCanM : Real = 0.010;
        attribute windLidM : Real = 0.0211;
        attribute windPlateM : Real = 0.002;
        attribute windBlendM : Real = 0.060 {
            doc /* Permanent tip transition from H1 crescent to underside of reflector. windArmM measures the acoustic midpoint above the wing tip.*/
        }
        attribute windShear : Real = 0.10 {
            doc /* Uncalibrated height exponent above the rig reference. Distortion inputs are sensitivity assumptions only. Zero disables each effect independently.*/
        }
        attribute windLayerM : Real = 0.002 {
            doc /* Trial exponential deficit length at both reflecting path boundaries.*/
        }
        attribute windTipGain : Real = 0.12 {
            doc /* Fractional attenuation of cross-chord flow at tip, decaying over one chord divided by two pi.*/
        }
        attribute windWakeGain : Real = 0.04 {
            doc /* Trial peak path deficit downstream of the central spacer.*/
        }
    }
    part beatTrade {
        doc /* SC-006 virtual transmission comparison only. FIT1034 stays installed. Compare one-start worms by diameter quotient, same overall ratio, retention and loss sensitivity. Maxon terminal data are surrogate electrical alternatives on the same limited bus and mass allowance, no installation or rating credit. See projects/hull/analysis/integrated.md for sources and limits.*/
        attribute wheelTeeth : Real = 60;
        attribute moduleMm : Real = 0.4;
        attribute compactQuotient : Real = 21;
        attribute marginQuotient : Real = 16;
        attribute wingBayMm : Real = 18;
        attribute phaseConvention : Real = 1.103086578651014;
        attribute reliefRad : Real = 0.135;
        attribute trimLeadS : Real = 0.28;
        attribute strokeRad : Real = 0.2;
        attribute holdPeriods : Real = 2;
        attribute rebuildPeriods : Real = 4;
        attribute releaseRangeM : Real = 25;
        attribute roughFactor : Real = 1.2;
        attribute wideSku : String = "Maxon EC45 251601";
        attribute wideTerminalOhm : Real = 1.03;
        attribute wideTerminalMH : Real = 0.572;
        attribute wideKt : Real = 0.0335;
        attribute widePairs : Real = 8;
        attribute wideInertia : Real = 1.35e-05;
        attribute wideFreeA : Real = 0.185;
        attribute wideG : Real = 110;
        attribute wideDiameterMm : Real = 42.8;
        attribute highSku : String = "Maxon EC32 339269";
        attribute highTerminalOhm : Real = 53.1;
        attribute highTerminalMH : Real = 27.7;
        attribute highKt : Real = 0.0928;
        attribute highPairs : Real = 4;
        attribute highInertia : Real = 3.5e-06;
        attribute highFreeA : Real = 0.0199;
        attribute highG : Real = 57;
        attribute highDiameterMm : Real = 32;
        attribute movingA : Real = 0.32;
        attribute fastQuotient : Real = 6;
        attribute ratioStage : Real = 3;
        attribute stageEta : Real = 0.94 {
            doc /* S1 wing gearbox trade assumptions only. Bidirectional planetary stages and offset transfer, spring brake release at bus, envelope allowances and holding fixture. See integrated.md. No measured or acceptance credit.*/
        }
        attribute transferEta : Real = 0.96;
        attribute planetStartFactor : Real = 0.94;
        attribute planetLashRad : Real = 0.005;
        attribute releaseW : Real = 1.5;
        attribute releaseMs : Real = 20;
        attribute brakeNm : Real = 2.5;
        attribute hybridQ : Real = 16;
        attribute hybridTeeth : Real = 30;
        attribute hybridModuleMm : Real = 0.6;
        attribute stageDepthMm : Real = 5;
        attribute transferDepthMm : Real = 4;
        attribute brakeDepthMm : Real = 5;
        attribute stageDiameterMm : Real = 28;
        attribute axisSpacingMm : Real = 27.5;
        attribute wallMm : Real = 1.5;
        attribute holdTestNm : Real = 0.75;
        attribute outputXMm : Real = 17;
        attribute bodyLengthMm : Real = 60;
        attribute bodyWidthMm : Real = 40;
        attribute transferPitchMm : Real = 18;
        attribute holdDurationS : Real = 10;
        attribute shortFraction : Real = 0.8 {
            doc /* Virtual S1 planetary only. Maximum back EMF divided by path resistance as a fraction of available current before selecting the three low sides. FOC resumes at the outer drift band. Shorting requires permission and an awake bridge. No retention credit on disable.*/
        }
        attribute tightWakeRad : Real = 0.008 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute wideWakeRad : Real = 0.018 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute correctionTauS : Real = 0.09 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute cutEarlyMs : Real = 10000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute cutLateMs : Real = 40000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute coastMs : Real = 10000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute coastTailMs : Real = 2000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
        attribute alignmentDeg : Real = 10 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/hull/analysis/integrated.md.*/
        }
    }
}
