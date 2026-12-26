package BlueDogConfigurationUltrasonicWindW1C {
    private import ScalarValues::*;
    private alias baseline for BlueDogConfigurationUltrasonicWindW1;
    private alias CostLine for BlueDogConfigurationUltrasonicWindW1::CostLine;

    part candidate {
        doc /* Rev C bench configuration only. SI inputs. The center support
         * ends under the electronics deck. A,C,B,D clockwise from the top.
         * Positive X follows AC and DB, positive Y follows AD and CB. */
        attribute gainSetting : Integer = 8;
        attribute adcClockHz : Real = 40000000;
        attribute sampleCycles : Real = 12.5;
        attribute conversionCycles : Real = 12.5;
        attribute minSamplingS : Real = 0.0000002;
        attribute elementRatingW : Real = 0.0625;
        attribute supplyHighV : Real = 5.25;
        attribute resistanceTolerance : Real = 0.01;
        attribute expectedPlacements : Integer = 82;
        metadata rationale : ModelingMetadata::Rationale {
            text = "Hybrid hand assembly. Keep the external first stage to reduce input noise risk. Reserve both VINM0 pins for analog bias. Use 470 ohms per arm to screen a full reversal against 62.5 mW per array element. Verify transients, thermal derating and the resulting acoustic level. Analog increment includes the dual, internal PGAs and DAC as a provisional combined allowance distinct from MCU core and ADC.";
        }
        attribute status : String = "Concurrent receive experiment, no installed credit";
        attribute firingOrder : String [4] ordered = ("A", "C", "B", "D");
        attribute firstReceiver : String [4] ordered nonunique = ("C", "A", "D", "B");
        attribute secondReceiver : String [4] ordered nonunique = ("D", "B", "C", "A");
        attribute controller : String = "STM32G431CBT6";
        attribute capture : String = "PA1 OPAMP1 ADC1 IN13 and PB14 OPAMP2 ADC2 IN16 regular simultaneous, packed DMA";
        attribute transmit : String = "One DRV8210P through one two-pole TMUX1209";
        attribute receive : String = "Two TMUX1209 selectors, one TLV9062 dual differential stage, buffered DAC1 bias on PA4 to PA3/PA5 and two internal PGAs";
        attribute mountingCircleM : Real = 0.040;
        attribute separationM : Real = mountingCircleM / RealFunctions::sqrt(2.0);
        attribute postDiameterM : Real = 0.006;
        attribute beamRadiusAllowanceM : Real = 0.008;
        attribute assemblyToleranceM : Real = 0.001;
        attribute gapStepM : Real = 0.004;
        attribute reflectorGapM : Real = 0.025;
        attribute inwardCantDeg : Real = 0;
        attribute headDiameterM : Real = 0.066;
        attribute headHeightM : Real = 0.050;
        attribute reflectorDiameterM : Real = 0.058;
        attribute pcbDiameterM : Real = 0.060;
        attribute transducerDiameterM : Real = 0.014;
        attribute transducerMassKg : Real = 0.00292;
        attribute estimatedHeadMassKg : Real = 0.050;
        attribute estimatedMountAndCableKg : Real = 0.025;
        attribute carrierHz : Real = 40000;
        attribute soundSpeedMps : Real = 343;
        attribute checkWindMps : Real [5] ordered nonunique = (0, 1, -1, 20, -20);
        attribute sampleRateHz : Real = 1000000;
        attribute samplesPerShot : Integer = 1024;
        attribute burstCycles : Integer = 8;
        attribute directions : Integer = 4;
        attribute repeatsPerDirection : Integer = 1;
        attribute shotSlotS : Real = 0.003;
        attribute frameStartupS : Real = 0.002;
        attribute driverWakeS : Real = 0.0001;
        attribute driverSleepS : Real = 0.000002;
        attribute inputV : Real = 5;
        attribute logicV : Real = 3.3;
        attribute acquisitionIncrementA : Real = 0.009;
        attribute processingIncrementA : Real = 0.008;
        attribute processingS : Real = 0.006;
        attribute analogIncrementA : Real = 0.0032;
        attribute driverIncrementA : Real = 0.0016;
        attribute idleInputA : Real = 0.00003;
        attribute uartIncrementA : Real = 0.001;
        attribute uartBytes : Integer = 32;
        attribute uartBitsPerByte : Integer = 10;
        attribute uartBaud : Real = 115200;
        attribute transmitLoadJPerShot : Real = 0.000004;
        attribute capacitanceF : Real = 0.0000000022;
        attribute seriesResistancePerLeadOhm : Real = 470;
        attribute rateHz : Real [3] ordered nonunique = (1, 5, 10);
        attribute headInputAllocationW : Real = 0.005;
        attribute inputPeakAllowanceA : Real = 0.05;
        attribute contingencyFraction : Real = 0.20;
        attribute partsLimitUsd : Real = BlueDogConfigurationUltrasonicWind::study.partsCostLimitUsd;
        attribute hardwareEvidenceAccepted : Boolean = false;
        metadata issue : ModelingMetadata::Issue {
            text = "Beam allowance is a trial corridor, not a measured beam. Test post scattering, wake, wetting, interchannel delay, mux excursions and correlated errors. Current increments and mass are placeholders. Verify the internal clock against a reference.";
        }
    }
    part controller : CostLine { attribute :>> label = "Dual ADC MCU"; attribute :>> partNumber = "STM32G431CBT6"; attribute :>> quantity = 1; attribute :>> unitUsd = 7.10; attribute :>> basis = "DigiKey quantity-one planning price"; attribute :>> source = "https://www.digikey.com/en/products/detail/stmicroelectronics/STM32G431CBT6/10231567"; }
    part drivers : CostLine { attribute :>> label = "Transmit bridges"; attribute :>> partNumber = "DRV8210PDSGR"; attribute :>> quantity = 1; attribute :>> unitUsd = 0.77; attribute :>> basis = "DigiKey quantity-one cut-tape listing"; attribute :>> source = "https://www.digikey.com/en/products/detail/texas-instruments/DRV8210PDSGR/13627100"; }
    part mux : CostLine { attribute :>> label = "TX and two RX muxes"; attribute :>> partNumber = "TMUX1209PWR"; attribute :>> quantity = 3; attribute :>> unitUsd = 2.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "https://www.ti.com/product/TMUX1209"; }
    part amplifier : CostLine { attribute :>> label = "Dual external first stage"; attribute :>> partNumber = "TLV9062IDR"; attribute :>> quantity = 1; attribute :>> unitUsd = 1.10; attribute :>> basis = "DigiKey quantity-one planning price"; attribute :>> source = "https://www.digikey.com/en/products/detail/texas-instruments/TLV9062IDR/7364940"; }
    part passives : CostLine { attribute :>> label = "Clamps, passives and test access"; attribute :>> partNumber = "BAS70-04 class low-leakage clamps; seven isolated arrays, R/C, decoupling, SWD pads"; attribute :>> quantity = 1; attribute :>> unitUsd = 10.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "Receiver protection and PCB design allowance"; }
    part pcb : CostLine { attribute :>> label = "Four-layer PCB"; attribute :>> partNumber = "60 mm round, small batch"; attribute :>> quantity = 1; attribute :>> unitUsd = 8.00; attribute :>> basis = "Unquoted batch allocation"; attribute :>> source = "Fabricator quote needed"; }
    part mechanics : CostLine { attribute :>> label = "Housing, reflector and seals"; attribute :>> partNumber = "ASA cap, isolated transducer seats, flat aluminum reflector, single hollow center post and hardware"; attribute :>> quantity = 1; attribute :>> unitUsd = 15.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "Material and bought hardware allowance; labor excluded"; }
    ref part bill : CostLine [12] ordered = (baseline::transducers, controller, drivers, mux, amplifier, baseline::regulator, baseline::analogSwitch, passives, pcb, mechanics, baseline::harness, baseline::mastMount);
    dependency need from candidate to BlueDogRequirementsWind::windObservation;
    dependency cadence from candidate to BlueDogRequirementsWind::windSampleCadence;
    dependency endurance from candidate to BlueDogRequirementsWind::windSensingEndurance;
    dependency responsibility from candidate to BlueDogRequirementsWind::windObservation;
    dependency integrationBoundary from candidate to BlueDogScience::vessel::rotatingMast::wind;
    dependency qualificationPlan from candidate to BlueDogRequirementsWind::WindObservationVerification;
}
