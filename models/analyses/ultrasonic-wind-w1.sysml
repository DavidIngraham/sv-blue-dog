package BlueDogAnalysisUltrasonicWindW1 {
    private import ScalarValues::*;
    private import ControlFunctions::*;
    private alias configuration for BlueDogConfigurationUltrasonicWindW1;

    calc def ReflectedTime {
        in separationM : Real;
        in gapM : Real;
        in soundSpeedMps : Real;
        in axialWindMps : Real;
        return timeS : Real =
            (RealFunctions::sqrt((separationM * axialWindMps) ** 2 +
                (soundSpeedMps ** 2 - axialWindMps ** 2) * (separationM ** 2 + 4 * gapM ** 2)) -
                separationM * axialWindMps) / (soundSpeedMps ** 2 - axialWindMps ** 2);
        doc /* Ideal flat-reflector image construction with uniform axial flow
         * parallel to the reflector. Positive separation and gap, subsonic wind.
         * Excludes transducer/filter delays, support wakes and nonuniform flow. */
    }
    calc def ReflectedWind {
        in separationM : Real;
        in gapM : Real;
        in downstreamS : Real;
        in upstreamS : Real;
        return windMps : Real = (separationM ** 2 + 4 * gapM ** 2) /
            (2 * separationM) * (1 / downstreamS - 1 / upstreamS);
        doc /* Reciprocal inverse-time reconstruction for the same ideal
         * reflected geometry. Requires positive delay-corrected acoustic times.
         * Replacing the geometry factor with half the acoustic length is wrong. */
    }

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
        objective idealGeometry {
            require constraint dimensions { separationM > 0 and gapM > 0 }
            require constraint reconstruction { NumericalFunctions::sum(roundTripErrorMps) < 0.00000001 }
        }
        doc /* Analytical geometry consistency, not achieved timing resolution,
         * measured beam coupling or installed wind accuracy. */
    }

    analysis Cost {
        out attribute labels : String [13] ordered nonunique = configuration::bill.label;
        out attribute partNumbers : String [13] ordered nonunique = configuration::bill.partNumber;
        out attribute quantities : Real [13] ordered nonunique = configuration::bill.quantity;
        out attribute unitUsd : Real [13] ordered nonunique = configuration::bill.unitUsd;
        out attribute lineUsd : Real [13] ordered nonunique = configuration::bill.totalUsd;
        out attribute bases : String [13] ordered nonunique = configuration::bill.basis;
        out attribute sources : String [13] ordered nonunique = configuration::bill.source;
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
        objective estimateAccounting {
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
