package BlueDogConfigurationUltrasonicWind {
    private import ScalarValues::*;

    part study {
        ref part reference = BlueDogConfigurationWindEquipment::comparison;
        doc /* Initial straight-path and energy sanity fixture, 15 December 2026.
         * The W1 reflected prototype is configured separately in
         * BlueDogConfigurationUltrasonicWindW1::candidate. These hypothetical
         * bench inputs are not its geometry or performance prediction.
         * All numerical attributes use the SI units in their names. */
        attribute pathM : Real = 0.1;
        attribute soundSpeedMps : Real = 343;
        attribute exampleWindMps : Real = 1;
        attribute carrierHz : Real [2] ordered = (40000, 200000);
        attribute frameRatesHz : Real [3] ordered = (1, 5, 10);
        attribute incrementalFrameEnergyJ : Real = 0.0005;
        attribute idleRailW : Real = 0.00002;
        attribute conversionEfficiency : Real = 0.9;
        attribute inputQuiescentW : Real = 0.00001;
        attribute proposedInputTargetW : Real = 0.005;
        attribute proposedInputStretchW : Real = 0.001;
        attribute partsCostLimitUsd : Real = 100;
        attribute costScope : String = "Owner target: under USD 100 in parts per head for a few units, including PCB, connector and sealing parts; labor, tools, development boards, shipping and tax excluded from the planning breakdown";
        attribute hardwareEvidenceAccepted : Boolean = false;
        metadata rationale : ModelingMetadata::Rationale {
            text = "A complete frame contains both directions on both axes and any repeats, acquisition, processing and UART transmission. The 0.5 mJ increment includes all switched activity above the continuously counted idle load; converter loss and input quiescent power are separate. The 5 mW target and 1 mW stretch are proposed investigation goals, not owner-approved requirements or measured capability. Owner selected an under-USD-100 parts target for a few units on 15 December 2026; the planning breakdown states its inclusions and exclusions.";
        }
        metadata issue : ModelingMetadata::Issue {
            text = "Measure received waveform and energy with actual transducers, including wet faces, start-up, boost storage, retries and communication. Establish whether sealed 40 kHz transducers or a supported 200 kHz integrated-USS design can meet installed errors. No transfer of TI gas-meter power or room-air demonstrations to marine qualification.";
        }
    }

    part integratedUss {
        attribute architecture : String = "MSP430FR6043/FR5043 integrated waveform acquisition/correlation; external axis mux; TI 200 kHz reference";
        attribute status : String = "Candidate for acoustic and energy bench comparison; outdoor transducer sourcing unresolved";
    }
    part stm32Waveform {
        attribute architecture : String = "Low-power STM32, switched transmit driver, protected linear receive amplifier/filter, ADC/DMA waveform correlation; sealed 40 kHz candidate";
        attribute status : String = "W1 reflected prototype configured in BlueDogConfigurationUltrasonicWindW1::candidate; physical evidence remains open";
    }
    part thresholdTiming {
        attribute architecture : String = "TDC1000 plus TDC7200 and low-power host; external axis switching and transducer drive as required";
        attribute status : String = "Comparator architecture; amplitude-dependent timing and cycle selection require evidence";
    }

    dependency observationBasis from study to BlueDogRequirementsWind::windObservation;
    dependency cadenceBasis from study to BlueDogRequirementsWind::windSampleCadence;
    dependency enduranceBasis from study to BlueDogRequirementsWind::windSensingEndurance;
    dependency responsibility from study to BlueDogRequirementsWind::windObservation;
    dependency installedBoundary from study to BlueDogScience::vessel::rotatingMast::wind;
    dependency qualificationPlan from study to BlueDogRequirementsWind::WindObservationVerification;
}
