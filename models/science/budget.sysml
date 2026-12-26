package BlueDogScienceBudget {
    private import ScalarValues::*;
    private import BlueDogScience::*;
    private import DocumentQueries::*;
    doc /* SC-01 planning envelope for paired 14-day trials. No calibration,
     * hull feasibility, physical acceptance or mission authorization.
     * Provisional allocations at pack output include conversion unless
     * explicitly stated. Zero generation and zero dock credit. */
    part inputs {
        attribute days : Integer = 14;
        attribute windowsPerDay : Integer = 4;
        attribute secondsPerWindow : Real = 300;
        attribute usableFraction : Real = 0.70;
        attribute reserveFractionOfUsable : Real = 0.20;
        attribute conversion : Real = 0.90;
        attribute electronicsKg : Real = 0.50;
        attribute navigationKg : Real = 0.20;
        attribute telemetryKg : Real = 0.10;
        attribute journalKg : Real = 0.025;
        attribute instrumentKg : Real = 1;
        attribute driveKitKg : Real = 0.75;
        attribute controlW : Real = 0.40;
        attribute navigationW : Real = 0.20;
        attribute journalW : Real = 0.10;
        attribute windW : Real = 0.06;
        attribute radioActiveW : Real = 2;
        attribute radioIdleW : Real = 0.2;
        attribute radioDuty : Real = 0.10;
        attribute actuatorW : Real = 1;
        attribute payloadW : Real = 10;
        attribute propulsionW : Real = 40;
        attribute assistedHoursPerDay : Real = 0.5;
        attribute evidenceAccepted : Boolean = false;
        doc /* Candidate allowances only. Control includes PS1, enclosure
         * and harness. GNSS, radio, journal and control use the shared
         * installation estimates. AIS uses N1 allocation, wind and actuators
         * use the approximate sailing screen. Payload and optional drive
         * are sizing probes. Measure signaling, payload warmup, bulk data,
         * rotary interface, pack overhead and survival loads before use.
         * Missing mass includes hull, rig, ballast, steering, mounting and
         * signaling. Control power includes a provisional leak watch within
         * the existing allowance. Verify idle draw. No bilge pump fitted. */
    }
    attribute labAllowanceWhPerDay : Real = inputs.payloadW*inputs.windowsPerDay*inputs.secondsPerWindow/3600;
    part servoHardware {
        doc /* PD1 Rev D and S1 D.3, both fitted axes. Resistance in kOhm
         * except shunt and winding. Positive conducting shunt only.
         * Screening points from projects/simulation/analysis/servo_controller.md.
         * No V2 constants, motion permission or measured sleep credit. */
        attribute gate50Up : Real = 100;
        attribute gate50Down : Real = 47;
        attribute gate52Up : Real = 47;
        attribute gate52Down : Real = 22;
        attribute clampV : Real = 10;
        attribute bankTop : Real = 267;
        attribute bankBottom : Real = 10;
        attribute adcTop : Real = 300;
        attribute adcBottom : Real = 33;
        attribute logicPull : Real = 100;
        attribute drivePull : Real = 10;
        attribute buckTop : Real = 51;
        attribute buckBottom : Real = 22;
        attribute vmTop : Real = 330;
        attribute uvTop : Real = 100;
        attribute vmBottom : Real = 33;
        attribute uvBottom : Real = 2;
        attribute sense : Real = 3;
        attribute bias : Real = 100;
        attribute refTop : Real = 36;
        attribute refBottom : Real = 2;
        attribute shuntOhm : Real = 0.1;
        attribute v33 : Real = 1 + buckTop / buckBottom;
        attribute refV : Real = v33 * refBottom / (refTop + refBottom);
        attribute tripA : Real = (refV * (sense + bias) - v33 * sense) / (bias * shuntOhm);
        attribute uvV : Real = refV * (uvTop + uvBottom) / uvBottom;
        attribute gain : Real = 16;
        attribute offsetV : Real = gain * v33 * sense / (sense + bias);
        attribute voltsPerA : Real = gain * shuntOhm * bias / (sense + bias);
        attribute comparatorUA : Real = 100;
        attribute buckUA : Real = 80;
        attribute sleepEfficiency : Real = 0.75;
        attribute awakeEfficiency : Real = 0.85;
        attribute biasUA : Real = comparatorUA + 1000 * v33 * (3 / (sense + bias)
            + 1 / (refTop + refBottom) + 1 / (buckTop + buckBottom));
        doc /* WAKE, ENABLED and ENC_ON high. NTC at nominal 25 C.
         * PERMIT is sourced externally and ARM is momentary. */
        attribute localPull : Real = 10;
        attribute ntc : Real = 10;
        attribute awakeMA : Real = 6 + 6.5 + 3 + 3 * v33 / localPull + v33 / (localPull + ntc);
        attribute resistorFraction : Real = 0.01;
        attribute offsetTestV : Real = 0.007;
        attribute biasTestUA : Real = 0.25;
        attribute standbyGoalMW : Real = 5;
        attribute bridgeMA : Real = 1;
        attribute higherBridgeMA : Real = 5;
        attribute servicesOffUA : Real = 4;
        attribute servicesIdleUA : Real = 24;
        attribute localCapUF : Real = 10;
        attribute sharedCapUF : Real = 22;
        attribute suppressorV : Real = 18;
        doc /* PV2 S1 cartridge trials. REV-41-1603, -1602 and -1601 use the
         * actual tooth ratios in the REV UltraPlanetary cartridge table.
         * The mast needs a hollow spindle and slip ring, so drive its wheel
         * directly from the offset output flange. Stock steering uses a
         * coaxial arc yoke around the independent load sensor. Preserve
         * original I1 planetary and worm trials as matching controls only.
         * The 40 Nm catalogue failure test is not an allowable rating. */
        attribute wingSource : String = "projects/vessel/actuation/servo/cad/S1-Wing.sc";
        attribute helmSource : String = "projects/vessel/actuation/servo/cad/S1-Rudder.sc";
        attribute cartridgeFive : Real = 68 / 13;
        attribute cartridgeFour : Real = 76 / 21;
        attribute cartridgeThree : Real = 84 / 29;
        attribute wheelTeeth : Integer = 80;
        attribute pinionTeeth : Integer = 24;
        attribute moduleMm : Real = 1;
        attribute faceMm : Real = 8;
        attribute pressureDeg : Real = 20;
        attribute stageFailureNm : Real = 40;
        attribute centerMm : Real = (wheelTeeth + pinionTeeth) * moduleMm / 2;
        attribute wingRatio : Real = cartridgeFive * cartridgeFour * cartridgeThree * wheelTeeth / pinionTeeth;
        attribute controlWingRatio : Real = 180;
        attribute controlHelmRatio : Real = 60;
        attribute wingSealTrialNm : Real = 0.05;
        attribute helmSealTrialNm : Real = 0.05;
        attribute wingMountX : Real = 66;
        attribute wingMountEndX : Real = 185;
        attribute wingMountHalfY : Real = 39;
        attribute helmMountX : Real = -556;
        attribute helmMountEndX : Real = -444;
        attribute helmMountHalfY : Real = 36;
        attribute radioPassageMm : Real = 6.4;
        attribute radioOffsetMm : Real = 15.8;
        attribute encoderGapMm : Real = 1.2;
        attribute referenceRatio : Real = 120;
        attribute lowWingSpeed : Real = 0.8;
        attribute helmRatio : Real = cartridgeFive * cartridgeFive * cartridgeFour;
        attribute phaseLimitA : Real = 0.55;
        attribute polePairs : Real = 7;
        doc /* DFRobot FIT1034, product-3005, AS5600, delta. Vendor phase
         * entries are surrogates until terminal conventions are verified.
         * Selected direct 4S. Separate supplier range from commanded voltage. */
        attribute motorSku : String = "DFRobot FIT1034";
        attribute motorMinV : Real = 7.4;
        attribute motorMaxV : Real = 16;
        doc /* S1 D.3 firmware. Equivalent DC voltage = sqrt(3) times
         * phase vector magnitude. Minimum common duty zero for a low-side
         * sampling window. Instantaneous phase ceiling includes ripple.
         * Provisional sensor thresholds, not motor insulation ratings. */
        attribute voltageLimitV : Real = 16;
        attribute pwmHz : Real = 25000;
        attribute timerHz : Real = 80000000;
        attribute sampleWindowUS : Real = 2;
        attribute dutyMax : Real = 1 - sampleWindowUS * pwmHz / 1000000;
        attribute minInductanceRatio : Real = 0.8;
        attribute commandA : Real = 0.45;
        attribute sampleTripA : Real = 0.46;
        attribute currentGain : Real = 3;
        attribute speedRPM : Real = 2600;
        attribute minC : Real = 0;
        attribute derateC : Real = 50;
        attribute stopC : Real = 60;
        attribute thermoTestC : Real = 40;
        attribute copperPerK : Real = 0.00393;
        attribute hotFetOhm : Real = 0.39;
        attribute fetTestC : Real = 85;
        attribute bridgeTheta : Real = 31.6;
        attribute edgeNS : Real = 150;
        attribute rmsSeconds : Real = 1;
        attribute ratedA : Real = 0.4;
        attribute maxA : Real = 1;
        attribute kv : Real = 220;
        attribute kt : Real = 8.27 / kv;
        attribute brakeTop : Real = 200;
        attribute brakeBottom : Real = 31.6;
        attribute brakeFeedback : Real = 3900;
        attribute gateUp : Real = 1;
        attribute gateDown : Real = 2;
        attribute dumpOhm : Real = 180;
        attribute bankOhm : Real = dumpOhm / 4;
        attribute brakeRefV : Real = 2.5;
        attribute riseV : Real = brakeRefV * (1 + brakeTop / brakeBottom + brakeTop / brakeFeedback);
        attribute releaseV : Real = riseV / (1 + brakeTop / brakeFeedback);
        attribute brakePeakW : Real = riseV * riseV / bankOhm;
        attribute gateFraction : Real = gateUp / (gateUp + gateDown);
        attribute lineFactor : Real = 1.7320508075688772;
        attribute brakeTestUS : Real = 20;
        attribute capFraction : Real = 0.5;
        attribute dividerTolerance : Real = 0.001;
        attribute refLowV : Real = 2.487;
        attribute refHighV : Real = 2.512;
        attribute refBiasUA : Real = 0.4;
        attribute referenceDriftV : Real = 0.017;
        attribute standoffTestV : Real = 20;
        attribute phaseOhm : Real = 2.3;
        attribute fetOhm : Real = 0.24;
        attribute phaseH : Real = 0.00086;
        attribute frictionNm : Real = 0.02;
        attribute trialEfficiency : Real = 0.8;
        attribute lowerEfficiency : Real = 0.65;
        attribute wingSpeed : Real = 1.45;
        attribute helmSpeed : Real = 2;
        attribute wingChallengeNm : Real = 2.25;
        attribute helmChallengeNm : Real = BlueDogScienceHull::coupledTrial.rudderRatingNm;
    }
    part fitControl {
        ref part h = servoHardware;
        attribute vmMax : Real = trialPack.highVoltage;
        attribute vmMin : Real = trialPack.lowVoltage;
        attribute timerPeriod : Real = h.timerHz / (2 * h.pwmHz);
        attribute lowerH : Real = h.phaseH * h.minInductanceRatio;
        doc /* Symmetric common-carrier PWM with a floating neutral. Within
         * a half-period, the pole flux deviations span at most V*T/8.
         * A phase differs from their mean by at most 2/3 of this span.
         * Frozen EMF, equivalent phase L and balanced three-wire load. */
        attribute rippleA : Real = vmMax / (12 * lowerH * h.pwmHz);
        attribute nominalRippleA : Real = vmMax / (12 * h.phaseH * h.pwmHz);
        attribute sampleMarginA : Real = h.phaseLimitA - h.sampleTripA - rippleA;
        attribute fullDuty : Real = if h.voltageLimitV < vmMax * h.dutyMax ? h.voltageLimitV / vmMax else h.dutyMax;
        attribute fullEquivalentV : Real = vmMax * fullDuty;
        attribute lowEquivalentV : Real = vmMin * h.dutyMax;
        doc /* Upper ripple RMS screen for rotating balanced currents.
         * Copper hot estimate at the proposed NTC cutout, not an insulation
         * limit. Bridge loss combines conduction, edge overlap and bias.
         * Board thermal resistance is a datasheet comparison only. */
        attribute phaseMeanSquare : Real = h.commandA * h.commandA / 2 + rippleA * rippleA;
        attribute hotOhm : Real = h.phaseOhm * (1 + h.copperPerK * (h.stopC - 25));
        attribute copperW : Real = 3 * phaseMeanSquare * hotOhm;
        attribute requiredTheta : Real = (h.stopC - h.thermoTestC) / copperW;
        attribute bridgeW : Real = 3 * phaseMeanSquare * h.hotFetOhm + vmMax * h.higherBridgeMA / 1000
            + 3 * vmMax * h.phaseLimitA * h.edgeNS * h.pwmHz / 1000000000;
        attribute junctionC : Real = h.thermoTestC + h.bridgeTheta * bridgeW;
        attribute shuntW : Real = h.ratedA * h.ratedA * h.shuntOhm;
    }
    part def ShaftPoint {
        doc /* Component sizing only. Balanced sinusoidal phase peak at a
         * steady shaft speed. Compare squared voltages before wiring,
         * ripple, thermal and sampling margins. No torque grant. */
        ref part h = servoHardware;
        attribute ratio : Real;
        attribute speed : Real;
        attribute challengeNm : Real;
        attribute requestedA : Real = (challengeNm + h.frictionNm) / (ratio * h.trialEfficiency * h.kt);
        attribute lowerEfficiencyA : Real = (challengeNm + h.frictionNm) / (ratio * h.lowerEfficiency * h.kt);
        attribute torqueNm : Real = ratio * h.trialEfficiency * h.kt * h.commandA - h.frictionNm;
        attribute reducedNm : Real = ratio * h.lowerEfficiency * h.kt * h.commandA - h.frictionNm;
        attribute omega : Real = ratio * speed;
        attribute qV : Real = 2 * h.kt * omega / 3 + h.commandA * (h.phaseOhm + h.fetOhm + h.shuntOhm);
        attribute dV : Real = h.polePairs * omega * h.phaseH * h.commandA;
        attribute neededV2 : Real = 3 * (qV * qV + dV * dV);
        attribute inertia : Real;
        attribute linePeakV : Real = h.lineFactor * 2 * h.kt * omega / 3;
        attribute shaftW : Real = challengeNm * speed;
        attribute plateMJ : Real = 500 * inertia * speed * speed;
    }
    part wingPoint : ShaftPoint {
        attribute :>> ratio = vessel.wingDrive.s1.reduction;
        attribute :>> speed = servoHardware.wingSpeed;
        attribute :>> challengeNm = servoHardware.wingChallengeNm;
        attribute :>> inertia = BlueDogScienceHull::coupledTrial.wingInertiaKgM2;
    }
    part slowWing : ShaftPoint {
        attribute :>> ratio = wingPoint.ratio;
        attribute :>> speed = servoHardware.lowWingSpeed;
        attribute :>> challengeNm = wingPoint.challengeNm;
        attribute :>> inertia = wingPoint.inertia;
    }
    part referenceWing : ShaftPoint {
        attribute :>> ratio = servoHardware.referenceRatio;
        attribute :>> speed = wingPoint.speed;
        attribute :>> challengeNm = wingPoint.challengeNm;
        attribute :>> inertia = wingPoint.inertia;
    }
    part helmPoint : ShaftPoint {
        attribute :>> ratio = vessel.rudderDrive.s1.reduction;
        attribute :>> speed = servoHardware.helmSpeed;
        attribute :>> challengeNm = servoHardware.helmChallengeNm;
        attribute :>> inertia = BlueDogScienceHull::coupledTrial.rudderInertiaKgM2;
    }
    part def ServoState {
        doc /* Pack-side partial power in mW. Both axis feeds shared. VM open
         * assumes stationary zero bus. No MCU sleep, UART, leakage, winding
         * or switching loss characterization. Gate clamps are ideal.
         * Logic and enable pulldowns use the planning conversion allowance.
         * Bank monitoring belongs to control. Keep actuator draw inside
         * the existing allocation and expose remaining motion headroom. */
        ref part h = servoHardware;
        attribute volts : Real;
        attribute adcMA : Real = volts / (h.adcTop + h.adcBottom);
        attribute bankUA : Real = 1000 * (adcMA + volts / (h.bankTop + h.bankBottom));
        attribute logicMA : Real = if volts * h.gate50Up > h.clampV * (h.gate50Up + h.gate50Down)
            ? (volts - h.clampV) / h.gate50Down else volts / (h.gate50Up + h.gate50Down);
        attribute motorMA : Real = if volts * h.gate52Up > h.clampV * (h.gate52Up + h.gate52Down)
            ? (volts - h.clampV) / h.gate52Down else volts / (h.gate52Up + h.gate52Down);
        attribute gateWh : Real = (logicMA + motorMA) * volts * 24 * inputs.days / 1000;
        attribute sleepMW : Real = (h.biasUA * h.v33 / h.sleepEfficiency + h.buckUA * volts) / 1000;
        attribute logicMW : Real = (logicMA + adcMA) * volts + 3.3 * 3.3 / h.logicPull / inputs.conversion;
        attribute standbyPairMW : Real = logicMW + 2 * sleepMW;
        attribute feedMW : Real = logicMW + (motorMA + adcMA) * volts
            + 3.3 * 3.3 * (1 / h.drivePull + 1 / h.logicPull) / inputs.conversion;
        attribute direct4SEligible : Boolean = volts >= fitControl.vmMin and volts <= fitControl.vmMax;
        attribute motorVoltageListed : Boolean = volts >= h.motorMinV and volts <= h.motorMaxV;
        attribute brakeMA : Real = volts / (h.brakeTop + h.brakeBottom * h.brakeFeedback / (h.brakeBottom + h.brakeFeedback));
        attribute senseAndBrakeMA : Real = brakeMA + volts / (h.vmTop + h.vmBottom);
        attribute enabledMW : Real = (h.awakeMA + h.biasUA / 1000) * h.v33 / h.awakeEfficiency
            + volts * (h.bridgeMA + h.buckUA / 1000 + volts / (h.vmTop + h.vmBottom)
            + volts / (h.uvTop + h.uvBottom) + brakeMA);
        attribute higherMW : Real = enabledMW + volts * (h.higherBridgeMA - h.bridgeMA);
        attribute pairW : Real = (feedMW + 2 * enabledMW) / 1000;
        attribute remainingW : Real = inputs.actuatorW - pairW;
        attribute standbyWh : Real = standbyPairMW * 24 * inputs.days / 1000;
        attribute localHeadroomMJ : Real = h.localCapUF * (h.suppressorV * h.suppressorV - volts * volts) / 1000;
        attribute sharedHeadroomMJ : Real = (2 * h.localCapUF + h.sharedCapUF)
            * (h.suppressorV * h.suppressorV - volts * volts) / 1000;
    }
    part lowFeed : ServoState { attribute :>> volts = trialPack.lowVoltage; }
    part nominalFeed : ServoState { attribute :>> volts = trialPack.cellV * trialPack.series; }
    part fullFeed : ServoState { attribute :>> volts = trialPack.highVoltage; }
    part stoppingScreen {
        doc /* Simultaneous one-stop lower bound on total effective capacitance
         * for the plate-only, complete recovery scenario. The 18 V TVS standoff
         * is a comparison point. A separate sustained sink is still needed
         * for backdrive with no receptive pack. Never credit this as a brake. */
        attribute plateMJ : Real = wingPoint.plateMJ + helmPoint.plateMJ;
        attribute totalUF : Real = 2000 * plateMJ / (servoHardware.suppressorV * servoHardware.suppressorV
            - fullFeed.volts * fullFeed.volts);
        attribute deficitMJ : Real = plateMJ - fullFeed.sharedHeadroomMJ;
        doc /* Stress assumptions only. One event per minute, both plates,
         * all kinetic energy returned. Excludes external work and rotors.
         * A single connected brake must handle the source if it trips first.
         * No charging path is guaranteed and no campaign credit is taken. */
        attribute eventsPerHour : Real = 60;
        attribute idealWh : Real = plateMJ * eventsPerHour * 24 * inputs.days / 3600000;
        attribute shaftW : Real = wingPoint.shaftW + helmPoint.shaftW;
        attribute captureCreditWh : Real = 0;
        attribute creditedInBudget : Boolean = false;
    }
    part def Scenario {
        attribute label : String;
        attribute assist : Boolean;
        attribute windows : Integer = inputs.days*inputs.windowsPerDay;
        attribute packWh : Real = trialPack.nameplateWh;
        attribute usableWh : Real = packWh*inputs.usableFraction;
        attribute deployableWh : Real = usableWh*(1-inputs.reserveFractionOfUsable);
        attribute subtotalKg : Real = trialPack.massKg + inputs.electronicsKg + inputs.navigationKg
            + inputs.telemetryKg + inputs.journalKg + BlueDogAisConfiguration::n1.installationKg
            + inputs.instrumentKg + (if assist ? inputs.driveKitKg else 0);
        attribute chassisKg : Real = BlueDogChassis::allowance.installedKg;
        attribute beforeSkinKg : Real = subtotalKg + chassisKg + vessel.hull.rigKg + vessel.hull.ballastKg;
        attribute pumpReserveKg : Real = BlueDogChassis::allowance.pumpGrowthKg;
        attribute futureBeforeSkinKg : Real = beforeSkinKg + pumpReserveKg;
        attribute continuousW : Real = inputs.controlW + inputs.navigationW + inputs.journalW
            + inputs.windW + inputs.actuatorW + (BlueDogAisConfiguration::n1.allocatedRailW
            + inputs.radioActiveW*inputs.radioDuty + inputs.radioIdleW*(1-inputs.radioDuty))/inputs.conversion;
        attribute dailyWh : Real = 24*continuousW
            + labAllowanceWhPerDay
            + (if assist ? inputs.propulsionW*inputs.assistedHoursPerDay else 0);
        attribute campaignWh : Real = dailyWh*inputs.days;
        attribute marginWh : Real = deployableWh-campaignWh;
        attribute daysToReserve : Real = deployableWh/dailyWh;
        attribute sustainable : Boolean = inputs.evidenceAccepted and marginWh > 0;
    }
    part sail : Scenario {
        attribute :>> label = "SC-01 sail";
        attribute :>> assist = false;
    }
    part hybrid : Scenario {
        attribute :>> label = "SC-01 with optional assist";
        attribute :>> assist = true;
    }
    dependency application from inputs to vessel;
    dependency planning from sail to BlueDogScienceRequirements::protectedReturn;
    dependency assistance from hybrid to BlueDogScienceRequirements::propulsion;
    calc def Cases :> Query {
        Project(source = Named(qualifiedName = ("BlueDogScienceBudget::sail", "BlueDogScienceBudget::hybrid")), columns = (
            Column(name = "Case", path = "label"),
            Column(name = "Windows", path = "windows"),
            Column(name = "Partial mass (kg)", path = "subtotalKg"),
            Column(name = "Before skin (kg)", path = "beforeSkinKg"),
            Column(name = "Daily Wh", path = "dailyWh"),
            Column(name = "Campaign Wh", path = "campaignWh"),
            Column(name = "Margin Wh", path = "marginWh")))
    }
    calc def MissingRun {
        in previous : Integer;
        in credited : Boolean;
        return count : Integer = if previous < 0 ? -1 else if credited ? 0 else previous+1;
        doc /* Consume each planned window exactly once in chronological order,
         * including windows lost to service and downtime. A negative state is
         * invalid. Never reset at relaunch or on a duplicate observation. */
    }
    calc def PerAccepted {
        in resource : Real;
        in accepted : Integer;
        in scheduled : Integer;
        return unitValue : Real = if resource >= 0 and accepted > 0 and accepted <= scheduled
            ? resource/accepted else -1;
        doc /* Nonnegative campaign resource including failures. A negative
         * result means undefined, never a free observation. */
    }
}
