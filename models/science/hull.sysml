package BlueDogScienceHull {
    private import ScalarValues::*;
    part def Parent {
        doc /* H1 is the existing 1.32 m reference in metres, kilograms and seconds.
         * Comparison only. It exceeds SC-038 for new vessels.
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
        attribute windVariant : String = "W1G";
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
            doc /* Upward W1G head on the rotating shaft. Can centres on chord and normal axes, adjacent paths at 45 degrees. acousticPathM is the vertical face gap. Dimensions in metres.*/
        }
        attribute windHeadM : Real = 0.048;
        attribute windMirrorM : Real = 0.056;
        attribute windPostM : Real = 0.004;
        attribute windCanM : Real = 0.010;
        attribute windLidM : Real = 0.008;
        attribute windPlateM : Real = 0.002;
        attribute windBlendM : Real = 0.060 {
            doc /* Permanent tip transition from H1 crescent to upward can faces. windArmM measures the acoustic midpoint above the wing tip.*/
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
    part gorgeTrial {
        doc /* Unreleased SC-01 K1 PV2 W1G virtual study. Use the assembled
         * displacement exterior, never add enclosed chassis volume. Head mass
         * is a redistribution inside rigKg from rigZ. Wing sealing, wet loads,
         * weather and contamination coefficients are sensitivity assumptions.
         * Trial targets do not relax admission, retrieval or reserve. */
        attribute installedSpanM : Real = 1.20;
        attribute intermediateSpanM : Real = 0.96;
        attribute shortSpanM : Real = 0.72;
        attribute rigMassKg : Real = BlueDogScience::vessel.hull.rigKg;
        doc /* Constant chord, K1 and PV2. Compare interchangeable shorter
         * spars and skins with the same W1G interface. Keep total rig mass,
         * shorten its distributed lever and move the tip. No build release. */
        attribute sealedFraction : Real = 0.5;
        attribute tipKg : Real = 0.08;
        attribute rigDatumM : Real = BlueDogScience::vessel.hull.rigZ;
        attribute drainS : Real = 2;
        attribute deckCapacityKg : Real = 0.45;
        attribute retainedKg : Real = 0.12;
        attribute ventilationS : Real = 0.7;
        attribute impactCd : Real = 0.8;
        attribute shearPerS : Real = 0.12;
        attribute turbulence : Real = 0.08;
        attribute rampS : Real = 4;
        attribute wakeM : Real = 0.035;
        attribute rain : Real = 0.15;
        attribute sprayPerS : Real = 0.4;
        attribute shedS : Real = 90;
        attribute weedAreaM2 : Real = 0.012;
        attribute filmHours : Real = 18;
        attribute dryS : Real = 6;
        attribute pathGainUncertainty : Real = 0.08 {
            doc /* Per-installation gain perturbation about the coarse flow
             * table, motivated by the two axial mesh checks. Sensitivity
             * range only. Controller sees the nominal table. */
        }
        attribute encoderBiasRad : Real = 0.01;
        attribute lashRad : Real = 0.005;
        attribute attemptJ : Real = 0.001267;
        attribute gustMps : Real = 9;
        attribute gustTrimRad : Real = 0.10;
        attribute targetAngleDeg : Real = 5;
        attribute targetSpeedMps : Real = 0.5;
        attribute targetSpeedFraction : Real = 0.05;
        attribute targetResponseS : Real = 1;
        attribute recoveryDeg : Real = 20;
        doc /* Test installed wind at 2, 5, 10, 15 and 20 m/s, 30 degree
         * headings and heel -20, 0, 20 degrees against independent reference.
         * Apply the larger speed tolerance. Missing or stale samples do not
         * pass. Verify no renewed authority during degraded sensing, knockdown,
         * loss of supply or restart. Record time to sustained upright attitude
         * separately from loss of control and passive flooded flotation. */
    }
    part gorgeCandidate {
        doc /* Preferred for the next upwind instrumented prototype comparison.
         * The 960 mm comparison uses K1, PV2, S1 and the W1G reference interface.
         * Use corrected edge telemetry and adaptive acquisition with gust
         * relief. Preserve the full height assembly for the reference and
         * earlier evidence. No acceptance of the substituted polar, firmware,
         * calibration or operation in the Hatchery stress conditions. */
        attribute configurationId : String = "SC-01-PV2-960";
        attribute spanM : Real = BlueDogScienceHull::gorgeTrial.intermediateSpanM;
        attribute chordM : Real = BlueDogScience::vessel.hull.sail / BlueDogScienceHull::gorgeTrial.installedSpanM;
        attribute sailM2 : Real = spanM * chordM;
        attribute aspect : Real = spanM / chordM;
        attribute acousticHeightM : Real = BlueDogScience::vessel.hull.deck + spanM + BlueDogScienceHull::integratedTrial.windArmM;
        attribute holdS : Real = 8;
        attribute cycleS : Real = 16;
    }
    dependency candidateTrial from gorgeCandidate to gorgeTrial;
    dependency candidateFit from gorgeCandidate to integratedTrial;
    part stormTrial {
        doc /* Unreleased SC-01 service and survivability experiment.
         * Compare the same 960 mm and 720 mm interchangeable wings with
         * and without a removable closed-cell collar on each shoulder.
         * Capsules run fore and aft with rounded ends. Compare round
         * sections and elliptical profiles with a fixed small vertical
         * radius, including the caps. Axes in
         * construction metres. Toe is bottom elevation above hull datum.
         * Keep the crown below the PV2 deck. Keep the split keel and
         * sealed ballast unchanged. Mass includes both sides and a pair
         * of two-piece saddle allowances. No credit for saddle displacement.
         * Weather, incoming acceleration, drag, mass, retention and
         * performance are uncalibrated sensitivity assumptions.
         * Compare equal exposure lengths, inversion from both sides,
         * flooding and asymmetric flotation loss. No self-righting credit,
         * automatic restart, storm release, retrieval or power waiver. */
        attribute referenceSpanM : Real = BlueDogScienceHull::gorgeCandidate.spanM;
        attribute reefSpanM : Real = BlueDogScienceHull::gorgeTrial.shortSpanM;
        attribute straightM : Real = 0.64;
        attribute centerXM : Real = -0.06;
        attribute toeM : Real = -0.007;
        attribute shellGapM : Real = 0.004;
        attribute inboardM : Real = 0.14;
        attribute spacingM : Real = 0.34;
        attribute padLengthM : Real = 0.070;
        attribute padHeightM : Real = 0.042;
        attribute radiusNarrowM : Real = 0.025;
        attribute radiusSmallM : Real = 0.035;
        attribute radiusMediumM : Real = 0.050;
        attribute radiusLargeM : Real = 0.065;
        attribute foamDensity : Real = 35;
        attribute mountKg : Real = 0.24;
        attribute normalCd : Real = 1.15;
        attribute axialCd : Real = 0.24;
        attribute airCd : Real = 1.1;
        attribute exposureS : Real = 25;
        attribute extendedS : Real = 60;
        attribute invertedDeg : Real = 170;
    }
    dependency stormBase from stormTrial to gorgeCandidate;
    part stormCandidate {
        doc /* Conditional rough-water comparison only. A separate shortened
         * rig and two removable foam rails on the same K1, PV2 and W1G
         * assembly. Four contoured saddles reserve the attachment surfaces.
         * Wider foam rails can trap an inverted hull when the wing
         * floods. Screen the narrow profile against this loss case.
         * Attachment, seams, foam and stowage require physical evidence.
         * Retain the 960 mm upwind control and all retrieval obligations. */
        attribute configurationId : String = "SC-01-PV2-Storm";
        attribute spanM : Real = BlueDogScienceHull::stormTrial.reefSpanM;
        attribute sailM2 : Real = spanM * BlueDogScienceHull::gorgeCandidate.chordM;
        attribute radiusM : Real = BlueDogScienceHull::stormTrial.radiusNarrowM;
        attribute verticalM : Real = BlueDogScienceHull::stormTrial.radiusSmallM;
        attribute deployedBeamM : Real = BlueDogScience::vessel.hull.beam
            + 2 * BlueDogScienceHull::stormTrial.shellGapM + 4 * radiusM;
        attribute acousticHeightM : Real = BlueDogScience::vessel.hull.deck + spanM
            + BlueDogScienceHull::integratedTrial.windArmM;
    }
    dependency stormFit from stormCandidate to stormTrial;
    part structuralScreen {
        doc /* Provisional internal criteria for SC-01. Ratios use conditioned
         * lower-bound resistance over unfactored maximum demand. Allow 1.25
         * for load uncertainty times 1.2 for first yield, 1.6 for ductile
         * rupture or imperfection-reduced buckling, 2.4 for difficult-to-see
         * fracture in laminates, print layers, bonds, pull-through, pull-out
         * or bearing crush. Do not factor demand a second time. Require all
         * applicable modes, including multiaxial interaction. Function and
         * sealing use worst service deflection at full load. Limit lifetime
         * cumulative fatigue damage to a quarter for uncertain cycles and
         * wet ageing. Include creep and direction-specific wet, hot, UV and
         * fabrication effects in resistance. These are proposed design
         * screens, not standards or measured scatter. Revisit with proof data. */
        attribute loadRatio : Real = 1.25;
        attribute serviceRatio : Real = 1;
        attribute yieldRatio : Real = loadRatio * 1.2;
        attribute ultimateRatio : Real = loadRatio * 1.6;
        attribute instabilityRatio : Real = loadRatio * 1.6;
        attribute brittleRatio : Real = loadRatio * 2.4;
        attribute lifeRatio : Real = 4;
        attribute damageLimit : Real = 1 / lifeRatio;
        doc /* Screening loads only. Broadside uniform resultant at two
         * apparent speeds brackets an observed model excursion. Combine
         * simultaneous transverse acceleration of head, rig and ballast.
         * Require measured slamming, inversion, towing and joint restraint
         * loads before closing any article. SI except explicit g ratios. */
        attribute gravity : Real = 9.80665;
        attribute airDensity : Real = 1.225;
        attribute broadsideCn : Real = 1.4;
        attribute serviceWindMps : Real = 12;
        attribute stormWindMps : Real = 20;
        attribute serviceG : Real = 1;
        attribute survivalG : Real = 3;
        attribute chordOffset : Real = 0.25;
        attribute contactBandM : Real = 0.010;
        attribute bearingPitchM : Real = BlueDogScienceHull::productionFit.bearingPitchM;
        attribute lowerModulusPa : Real = 17000000000;
        attribute upperModulusPa : Real = 30000000000;
        attribute shearModulusPa : Real = 3500000000;
        attribute deflectionFraction : Real = 0.05;
        doc /* Inner CG-TEC 16 x 14 stock sensitivity in the 960 mm rig.
         * Ideal full-length shear transfer bounded against no transfer.
         * Do not credit bond, cable clearance, radio performance or wet
         * stiffness from supplier geometry and nominal modulus alone. */
        attribute sleeveOuterM : Real = 0.016;
        attribute sleeveInnerM : Real = 0.014;
        attribute sleeveLengthM : Real = 1;
        attribute sleeveStartM : Real = 0;
        attribute sleeveModulusPa : Real = 75000000000;
        attribute sleeveKgM3 : Real = 1600;
        doc /* Moduli and 5 percent span limit are sensitivities to
         * stiffness and angular alignment, pending measured flexure,
         * bearing locations and the acoustic alignment allocation. */
    }
    calc def StructuralMode {
        in demand : Real;
        in resistance : Real;
        in ratio : Real;
        in qualified : Boolean;
        return supported : Boolean = qualified and demand > 0 and ratio >= 1
            and resistance >= demand * ratio;
    }
    part buildRig {
        doc /* Production design trial. Distinct from the fixed-mass
         * W1G aerodynamic comparison. Choose one wing, with the matching
         * stock-tube W1G kit and continuous unspliced spar. The join in
         * the CAD file divides drawing ownership only. SI units. */
        attribute source : String = "projects/vessel/assembly/candidates/reference/cad";
        attribute head : String = "projects/vessel/sensors/wind/cad/up/DFM/Stock.sc";
        attribute tube : String = "RBJ cross-ply 7/8 inch";
        attribute outerM : Real = 0.0222;
        attribute innerM : Real = 0.0166;
        attribute linearKgM : Real = 0.294;
        attribute bondGapM : Real = 0.0002;
        attribute rootGapM : Real = 0.006;
        attribute overlapM : Real = 0.024;
        attribute projectionM : Real = 0.04175;
        attribute latticeSource : String = "projects/vessel/rig/mast/cad/light/design.json" {
            doc /* M1-L solid X sheets and board clearances adapted to SC-01.
             * Thickness across a horizontal cut. The closed PETG substrate
             * and the overwrap have separate material accounts. */
        }
        attribute printedWallM : Real = 0.0004;
        attribute sleeveWallM : Real = 0.00084;
        attribute sheetWidthM : Real = 0.00044;
        attribute sheetPitchM : Real = 0.050;
        attribute sheetRiseM : Real = 0.076;
        attribute substrateKgM3 : Real = 1270;
        attribute boardGapM : Real = 0.00045;
        attribute wireGapM : Real = 0.0006;
        attribute armDiameterM : Real = 0.001;
        attribute armCutM : Real = 0.465;
        attribute armRadiusM : Real = 0.006;
        attribute bronzeKgM3 : Real = 8800;
        attribute glassKgM2 : Real = 0.1356;
        attribute plies : Integer = 2;
        attribute resinRatio : Real = 1;
        attribute skinGaugeM : Real = 0.00032;
        attribute stockM : Real = 0.010;
        attribute stockEmbedM : Real = 0.100;
        attribute stockTopM : Real = 0.017;
        attribute bladeBlindM : Real = stockEmbedM + 0.001;
        attribute birchKgM3 : Real = 680;
        attribute bladeGaugeM : Real = 0.012;
        attribute stockKgM3 : Real = 8000;
        attribute adhesiveKgM3 : Real = 1100;
        attribute extrasKg : Real = 0.06;
        attribute radioKg : Real = 0.100 {
            doc /* Provisional moving electronics allowance, including mounting.
             * N1-RF1 J1 aligned halfway between the root and tip. Positions
             * relative to that feed plane except x and y in vessel coordinates.
             * The SARA and independent LoRa trial have separate RF paths.
             * Navigation stays with the hull. No installed RF or link credit.
             * The shorter kit requires formed tips and independent retuning. */
        }
        attribute n1XM : Real = -0.004;
        attribute n1YM : Real = 0.018;
        attribute lteXM : Real = 0.149;
        attribute lteYM : Real = 0.012;
        attribute lteZM : Real = -0.184;
        attribute loraXM : Real = 0.155;
        attribute loraYM : Real = 0.010;
        attribute loraZM : Real = 0.095;
        attribute n1Board : String = "projects/vessel/sensors/ais/cad/n1/Node_AIS.kicad_pcb";
        attribute radioSource : String = "projects/vessel/assembly/candidates/reference/cad/Radio.sc";
        attribute mastRadio : String = BlueDogScience::vessel.rotatingMast.radio;
    }
    dependency proofPolicy from StructuralMode to structuralScreen;
    dependency prototypePlan from buildRig to gorgeCandidate;
    dependency buildLoad from buildRig to structuralScreen;
    part productionFit {
        doc /* SC-01-PV2-960 manufacturing feasibility study. Dimensions
         * use SI units. Arm and mast stations retain H1 vessel coordinates.
         * Keep K1 and its removable aft tail. F1 port access is an alternate.
         * Split the protected P45B 4S8P assembly between outboard trays.
         * Preserve overhead removal of the central dry lab and the unused
         * pump reserve. Keep the pump absent. No pressure or flotation
         * credit for a removable equipment box or a service lid.
         * Removable drive cartridges use a toothed direct mast sleeve and
          * coaxial steering yoke. Transfer lateral bearing reactions into
          * glass webs at the shaft seats. The drive and power
          * electronics do not establish sailing performance. PD1 and PS1
         * require solar fan-in and protection reconciliation before power.
         * Unresolved devices and mechanical tolerances appear in the BOM. */
        attribute configurationId : String = "SC-01-PV2-960";
        attribute source : String = BlueDogScienceHull::buildRig.source;
        attribute cellOD : Real = 0.02155;
        attribute cellHeight : Real = 0.07015;
        attribute cellPitch : Real = 0.0225;
        attribute trayX : Real = 0.045;
        attribute trayY : Real = 0.101;
        attribute trayFloor : Real = 0.010;
        attribute mastApertureM : Real = 0.0646;
        attribute lowerBearingZ : Real = 0.008;
        attribute upperBearingZ : Real = 0.094;
        attribute bearingPitchM : Real = upperBearingZ - lowerBearingZ;
        attribute mastJournalM : Real = 0.040;
        attribute pressureSkinM : Real = 0.0015;
        attribute deckGaugeM : Real = 0.003;
    }
    dependency serviceConstruction from productionFit to BlueDogChassis::serviceHull;
    dependency serviceAccess from BlueDogChassis::serviceHull to BlueDogScienceRequirements::modularService;
    dependency serviceFlotation from BlueDogChassis::serviceHull to BlueDogScienceRequirements::passiveFlotation;
    dependency serviceReactions from BlueDogChassis::serviceHull to structuralScreen;
    dependency manufacturedRig from productionFit to buildRig;
    dependency fittedBattery from productionFit to BlueDogScience::trialPack;
    dependency productionLoads from productionFit to BlueDogScienceRequirements::structuralMargins;
    part installedLoad {
         doc /* Current K1 mass and displacement trial. Resolve the native
          * material body ledger and its positive remaining allowances at the
          * component centroids once for each complete installation. Use the
          * volume-matched external K1 Gorge surface. Book independent ballast,
          * fittings and the wing finish once. An independent collar is present
          * only with the 720 mm kit. Derive inertia at the installed CG and
          * launch trim from that configuration. No additional point-mass
          * substitution for span, duplicate shoulder mass or departure credit.
          * Keep the 21.0434 kg reference and its original policy separate. */
         attribute serviceId : String = BlueDogScienceHull::productionFit.configurationId;
         attribute reserveId : String = "SC-01-PV2-720";
         attribute serviceSpanM : Real = BlueDogScienceHull::gorgeCandidate.spanM;
         attribute reserveSpanM : Real = BlueDogScienceHull::stormCandidate.spanM;
         attribute loading : String = "withProvision";
         attribute ledger : String = "projects/vessel/assembly/candidates/reference/cad/Checks.json";
         attribute geometry : String = "projects/vessel/assembly/candidates/reference/cad/Assembly-index.json";
     }
     dependency shipsetProperties from installedLoad to productionFit;
     dependency floodGeometry from installedLoad to BlueDogChassis::serviceHull;
     dependency shortRigProperties from installedLoad to stormCandidate;
     part rudderTrial {
        doc /* R1 manufacturability and vegetation trial. Compare the
         * original blade, swept blade and guarded stock through both helm
         * limits including clearance to K1 and the steering boundary.
         * Dimensions in mm except helm travel in radians. Use study.parent
         * area, span, pivot arm, depth and water density. Torque remains a
         * screen. No credit for shedding, life or restored control. */
        attribute source : String = "projects/vessel/assembly/candidates/reference/cad/Rudder/R1.sc";
        attribute stockDiameterMm : Real = BlueDogScienceHull::buildRig.stockM * 1000;
        attribute stockTopMm : Real = BlueDogScienceHull::buildRig.stockTopM * 1000;
        attribute embedMm : Real = BlueDogScienceHull::buildRig.stockEmbedM * 1000;
        attribute stockBoreMm : Real = stockDiameterMm + 2000 * BlueDogScienceHull::buildRig.bondGapM;
        attribute stockPocketMm : Real = BlueDogScienceHull::buildRig.bladeBlindM * 1000;
        attribute bladeThicknessMm : Real = BlueDogScienceHull::buildRig.bladeGaugeM * 1000;
        attribute rootLeadMm : Real = 29;
        attribute kneeDepthMm : Real = 110;
        attribute kneeSetbackMm : Real = 19.8;
        attribute tipSetbackMm : Real = 54;
        attribute guardDiameterMm : Real = 64;
        attribute guardGapMm : Real = 1.5;
        attribute sleeveTopMm : Real = -7;
        attribute lowerJournalMm : Real = -82;
        attribute upperJournalMm : Real = 0;
        attribute housingDiameterMm : Real = 30;
        attribute hullHoleMm : Real = 32;
        attribute helmRad : Real = 0.52;
    }
    dependency steeringCases from rudderTrial to steeringTrial;
    dependency bladeLoads from rudderTrial to coupledTrial;
    dependency wettedProfile from rudderTrial to study::parent;
    dependency glandBoundary from rudderTrial to BlueDogScience::vessel::chassis::rudderBarrier;
    dependency stockFit from rudderTrial to productionFit;
    dependency retainedWeed from rudderTrial to BlueDogScienceRequirements::weedShedding;
    dependency bladeProof from rudderTrial to BlueDogScienceRequirements::structuralMargins;
    part beatTrade {
        doc /* SC-006 virtual transmission comparison only. FIT1034 stays installed. Compare one-start worms by diameter quotient, same overall ratio, retention and loss sensitivity. Maxon terminal data are surrogate electrical alternatives on the same limited bus and mass allowance, no installation or rating credit. See projects/vessel/assembly/analysis/integrated.md for sources and limits.*/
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
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute wideWakeRad : Real = 0.018 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute correctionTauS : Real = 0.09 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute cutEarlyMs : Real = 10000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute cutLateMs : Real = 40000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute coastMs : Real = 10000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute coastTailMs : Real = 2000 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
        attribute alignmentDeg : Real = 10 {
            doc /* S1 virtual hold tuning and drive loss study. Keep the inner hold band and stall timer fixed. Alignment is a diagnostic for both chord directions, not an acceptance rule. See projects/vessel/assembly/analysis/integrated.md.*/
        }
    }
}
