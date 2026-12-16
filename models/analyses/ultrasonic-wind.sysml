package BlueDogAnalysisUltrasonicWind {
    private import ScalarValues::*;
    private import ControlFunctions::*;
    private alias configuration for BlueDogConfigurationUltrasonicWind;

    calc def DownstreamTime {
        in pathM : Real;
        in soundSpeedMps : Real;
        in windMps : Real;
        return timeS : Real = pathM / (soundSpeedMps + windMps);
        doc /* Uniform, steady flow along one straight reciprocal acoustic path.
         * Requires pathM > 0 and abs(windMps) < soundSpeedMps. Excludes
         * electronic delays, wakes, transverse flow and reflector geometry. */
    }
    calc def RecoverAxialWind {
        in pathM : Real;
        in downstreamS : Real;
        in upstreamS : Real;
        return windMps : Real = pathM / 2 * (1 / downstreamS - 1 / upstreamS);
        doc /* Inverse-time difference for the same ideal straight path, with
         * positive, delay-corrected acoustic times. Not a reflected-path model. */
    }

    analysis Timing {
        out attribute pathM : Real = configuration::study.pathM;
        out attribute stillAirTransitS : Real = pathM / configuration::study.soundSpeedMps;
        out attribute downstreamS : Real = DownstreamTime(pathM, configuration::study.soundSpeedMps, configuration::study.exampleWindMps);
        out attribute upstreamS : Real = DownstreamTime(pathM, configuration::study.soundSpeedMps, -configuration::study.exampleWindMps);
        out attribute differentialS : Real = upstreamS - downstreamS;
        out attribute recoveredWindMps : Real = RecoverAxialWind(pathM, downstreamS, upstreamS);
        out attribute reversedWindMps : Real = RecoverAxialWind(pathM, upstreamS, downstreamS);
        out attribute zeroWindMps : Real = RecoverAxialWind(pathM, stillAirTransitS, stillAirTransitS);
        out attribute nearZeroSensitivitySecondsPerMps : Real = 2 * pathM / (configuration::study.soundSpeedMps ** 2);
        out attribute carrierPeriodsS : Real [2] ordered = configuration::study.carrierHz->collect { f : Real; 1 / f };
        objective arithmeticConsistency {
            require constraint positiveTransit { downstreamS > 0 and upstreamS > 0 }
            require constraint zeroSymmetry { zeroWindMps == 0 }
            require constraint reversedPolarity { reversedWindMps == -recoveredWindMps }
            require constraint roundTrip { RealFunctions::abs(recoveredWindMps - configuration::study.exampleWindMps) < 0.00000001 }
        }
        doc /* Arithmetic exploration only. No timing jitter, accuracy or
         * observation availability has been demonstrated in hardware. */
    }

    analysis Power {
        out attribute frameRatesHz : Real [3] ordered = configuration::study.frameRatesHz;
        out attribute hypotheticalInputW : Real [3] ordered = frameRatesHz->collect { f : Real;
            (configuration::study.idleRailW + configuration::study.incrementalFrameEnergyJ * f) /
                configuration::study.conversionEfficiency + configuration::study.inputQuiescentW
        };
        out attribute referenceSensorW : Real = configuration::study.reference.sensorSupplyW;
        out attribute referenceInterfaceAllowanceW : Real = configuration::study.reference.interfaceAllowanceW;
        out attribute referenceBudgetedBusW : Real = configuration::study.reference.busPowerW;
        out attribute allowableFrameEnergyAt1HzToMatchSensorJ : Real =
            (referenceSensorW - configuration::study.inputQuiescentW) *
                configuration::study.conversionEfficiency - configuration::study.idleRailW;
        out attribute physicalQualification : Boolean = configuration::study.hardwareEvidenceAccepted;
        objective accountingInputs {
            require constraint efficiency { configuration::study.conversionEfficiency > 0 and configuration::study.conversionEfficiency <= 1 }
            require constraint nonnegativeLoads { configuration::study.idleRailW >= 0 and configuration::study.incrementalFrameEnergyJ >= 0 and configuration::study.inputQuiescentW >= 0 }
        }
        doc /* Hypothetical input power includes regulator loss and quiescent
         * demand, but excludes vessel-side processing. No design margin is
         * applied here. Compare equal measurement cadence and accuracy; the
         * reference bus allowance includes its separate interface and margin.
         * A frame rate is a complete two-axis acquisition rate; publishing an
         * average at 1 Hz does not reduce the energy of faster acquisitions. */
    }
}
