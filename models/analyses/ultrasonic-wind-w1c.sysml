package BlueDogAnalysisUltrasonicWindW1C {
    private import ScalarValues::*;
    private import ControlFunctions::*;
    private alias configuration for BlueDogConfigurationUltrasonicWindW1C;

    private import BlueDogAnalysisUltrasonicWindW1::ReflectedWind;
    private import BlueDogAnalysisUltrasonicWindW1::ReflectedTime;
    analysis Timing {
        out attribute separationM : Real = configuration::candidate.separationM;
        out attribute gapM : Real = configuration::candidate.reflectorGapM;
        out attribute inwardCantDeg : Real = configuration::candidate.inwardCantDeg;
        out attribute headDiameterM : Real = configuration::candidate.headDiameterM;
        out attribute pcbDiameterM : Real = configuration::candidate.pcbDiameterM;
        out attribute driveResistanceOhm : Real = configuration::candidate.seriesResistancePerLeadOhm;
        out attribute carrierHz : Real = configuration::candidate.carrierHz;
        out attribute nominalLoadF : Real = configuration::candidate.capacitanceF;
        out attribute headHeightM : Real = configuration::candidate.headHeightM;
        out attribute reflectorDiameterM : Real = configuration::candidate.reflectorDiameterM;
        out attribute transducerDiameterM : Real = configuration::candidate.transducerDiameterM;
        out attribute pathM : Real = RealFunctions::sqrt(separationM ** 2 + 4 * gapM ** 2);
        out attribute stillAirTransitS : Real = pathM / configuration::candidate.soundSpeedMps;
        out attribute raySlope : Real = separationM / (2 * gapM);
        out attribute nearZeroSensitivitySecondsPerMps : Real = 2 * separationM / configuration::candidate.soundSpeedMps ** 2;
        out attribute correctionLengthM : Real = pathM ** 2 / (2 * separationM);
        out attribute checkWindMps : Real [5] ordered nonunique = configuration::candidate.checkWindMps;
        out attribute roundTripErrorMps : Real [5] ordered nonunique = checkWindMps->collect { u : Real;
            RealFunctions::abs(ReflectedWind(separationM, gapM,
                ReflectedTime(separationM, gapM, configuration::candidate.soundSpeedMps, u),
                ReflectedTime(separationM, gapM, configuration::candidate.soundSpeedMps, -u)) - u)
        };
        out attribute wrongStraightPathScale : Real = separationM / pathM;
        out attribute tx : String [4] ordered = configuration::candidate.firingOrder;
        out attribute rx1 : String [4] ordered nonunique = configuration::candidate.firstReceiver;
        out attribute rx2 : String [4] ordered nonunique = configuration::candidate.secondReceiver;
        out attribute postRadiusM : Real = configuration::candidate.postDiameterM / 2;
        out attribute corridorM : Real = configuration::candidate.beamRadiusAllowanceM;
        out attribute clearanceM : Real = separationM / 2 - postRadiusM - corridorM - configuration::candidate.assemblyToleranceM;
        out attribute movedGapM : Real = gapM + configuration::candidate.gapStepM;
        out attribute delayStepS : Real = RealFunctions::sqrt(separationM ** 2 + 4 * movedGapM ** 2) / configuration::candidate.soundSpeedMps - stillAirTransitS;
        out attribute placements : Integer = configuration::candidate.expectedPlacements;
        out attribute gainSetting : Integer = configuration::candidate.gainSetting;
        out attribute apertureS : Real = configuration::candidate.sampleCycles / configuration::candidate.adcClockHz;
        out attribute conversionS : Real = (configuration::candidate.sampleCycles + configuration::candidate.conversionCycles) / configuration::candidate.adcClockHz;
        out attribute reversalPowerW : Real = configuration::candidate.supplyHighV ** 2 / (driveResistanceOhm * (1 - configuration::candidate.resistanceTolerance));
        objective idealGeometry {
            require constraint aperture { apertureS >= configuration::candidate.minSamplingS and conversionS * configuration::candidate.sampleRateHz <= 1 }
            require constraint resistiveScreen { reversalPowerW <= configuration::candidate.elementRatingW }
            require constraint trialClearance { clearanceM > 0 and delayStepS > 0 }
            require constraint dimensions { separationM > 0 and gapM > 0 }
            require constraint reconstruction { NumericalFunctions::sum(roundTripErrorMps) < 0.00000001 }
        }
        doc /* Analytical geometry consistency, not achieved timing resolution,
         * measured beam coupling or installed wind accuracy. */
    }

    analysis Cost {
        out attribute labels : String [12] ordered nonunique = configuration::bill.label;
        out attribute partNumbers : String [12] ordered nonunique = configuration::bill.partNumber;
        out attribute quantities : Real [12] ordered nonunique = configuration::bill.quantity;
        out attribute unitUsd : Real [12] ordered nonunique = configuration::bill.unitUsd;
        out attribute lineUsd : Real [12] ordered nonunique = configuration::bill.totalUsd;
        out attribute bases : String [12] ordered nonunique = configuration::bill.basis;
        out attribute sources : String [12] ordered nonunique = configuration::bill.source;
        out attribute subtotalUsd : Real = NumericalFunctions::sum(lineUsd);
        out attribute contingencyUsd : Real = subtotalUsd * configuration::candidate.contingencyFraction;
        out attribute planningTotalUsd : Real = subtotalUsd + contingencyUsd;
        out attribute headroomUsd : Real = configuration::candidate.partsLimitUsd - planningTotalUsd;
        objective planningBudget { require constraint underLimit { planningTotalUsd < configuration::candidate.partsLimitUsd } }
        doc /* Checks listings plus unquoted allowances against the owner's
         * parts limit. Not a completed supplier quote or a purchased BOM. */
    }

    analysis Power {
        out attribute shotsPerFrame : Integer = configuration::candidate.directions * configuration::candidate.repeatsPerDirection;
        out attribute burstS : Real = configuration::candidate.burstCycles / configuration::candidate.carrierHz;
        out attribute acquisitionS : Real = configuration::candidate.frameStartupS + shotsPerFrame * configuration::candidate.shotSlotS;
        out attribute uartS : Real = configuration::candidate.uartBytes * configuration::candidate.uartBitsPerByte / configuration::candidate.uartBaud;
        out attribute frameWallS : Real = acquisitionS + configuration::candidate.processingS + uartS;
        out attribute componentLabels : String [6] ordered nonunique = ("MCU acquisition", "MCU processing", "Linear AFE", "Bridge overhead", "Transducer load", "UART");
        out attribute componentEnergyJ : Real [6] ordered nonunique = (
            configuration::candidate.inputV * configuration::candidate.acquisitionIncrementA * acquisitionS,
            configuration::candidate.inputV * configuration::candidate.processingIncrementA * configuration::candidate.processingS,
            configuration::candidate.inputV * configuration::candidate.analogIncrementA * acquisitionS,
            configuration::candidate.inputV * configuration::candidate.driverIncrementA * shotsPerFrame *
                (configuration::candidate.driverWakeS + burstS + configuration::candidate.driverSleepS),
            configuration::candidate.transmitLoadJPerShot * shotsPerFrame,
            configuration::candidate.inputV * configuration::candidate.uartIncrementA * uartS
        );
        out attribute incrementalFrameEnergyJ : Real = NumericalFunctions::sum(componentEnergyJ);
        out attribute idleInputW : Real = configuration::candidate.inputV * configuration::candidate.idleInputA;
        out attribute ratesHz : Real [3] ordered nonunique = configuration::candidate.rateHz;
        out attribute estimatedInputW : Real [3] ordered nonunique = ratesHz->collect { f : Real; idleInputW + f * incrementalFrameEnergyJ };
        out attribute twoAttemptsAt1HzW : Real = idleInputW + 2 * incrementalFrameEnergyJ;
        out attribute modeledCapacitiveEnergyPerShotJ : Real = configuration::candidate.capacitanceF *
            (2 * configuration::candidate.inputV) ** 2 * configuration::candidate.burstCycles;
        out attribute inputPeakAllowanceW : Real = configuration::candidate.inputV * configuration::candidate.inputPeakAllowanceA;
        out attribute directedRecords : Integer = shotsPerFrame * 2;
        out attribute bytesPerShot : Integer = configuration::candidate.samplesPerShot * 4;
        out attribute recordS : Real = configuration::candidate.samplesPerShot / configuration::candidate.sampleRateHz;
        out attribute sequentialAt1HzW : Real = estimatedInputW#(1) + shotsPerFrame *
            (configuration::candidate.inputV * ((configuration::candidate.acquisitionIncrementA + configuration::candidate.analogIncrementA) * configuration::candidate.shotSlotS +
            configuration::candidate.driverIncrementA * (configuration::candidate.driverWakeS + burstS + configuration::candidate.driverSleepS)) + configuration::candidate.transmitLoadJPerShot);
        objective estimateAccounting {
            require constraint recordFits { recordS >= burstS and recordS + configuration::candidate.driverWakeS <= configuration::candidate.shotSlotS }
            require constraint fitsRate { frameWallS * NumericalFunctions::max(ratesHz#(1), NumericalFunctions::max(ratesHz#(2), ratesHz#(3))) <= 1 }
            require constraint coversCapacitiveCharge { configuration::candidate.transmitLoadJPerShot >= modeledCapacitiveEnergyPerShotJ }
            require constraint oneRetryWithinAllocation { twoAttemptsAt1HzW <= configuration::candidate.headInputAllocationW }
        }
        doc /* Conditional energy planning at the 5 V head connector, including
         * 3.3 V LDO loss through input-referred current. No host or boat regulator
         * power credit. Additional leakage, temperature, gain settling, driver
         * loading, ringing, code cost and retries remain to measure. A passed
         * allocation comparison is not measured worst-case power. */
    }
}
