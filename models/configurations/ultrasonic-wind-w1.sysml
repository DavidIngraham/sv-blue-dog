package BlueDogConfigurationUltrasonicWindW1 {
    private import ScalarValues::*;

    part def CostLine {
        attribute label : String;
        attribute partNumber : String;
        attribute quantity : Real;
        attribute unitUsd : Real;
        attribute basis : String;
        attribute source : String;
        attribute totalUsd : Real = quantity * unitUsd;
        doc /* Procurement planning record, not an installed physical part.
         * USD, quantity-one listings or explicit unquoted allowances, reviewed
         * 15 December 2026. Freight, tax, tariffs, assembly and tools excluded. */
    }

    part candidate {
        doc /* W1 masthead prototype candidate requested by the owner. Four
         * reciprocal transducers and one flat reflector. Not a replacement
         * allocated into IC-01/NR-01; no installed performance or power credit.
         * Distances, currents and durations use SI scalar conventions. */
        attribute status : String = "W1 Wind revision A bench design in projects/wind/cad/W1. Fabrication review, calibration and physical qualification remain open";
        attribute benchAccess : String = "Separate total 5 V, bridge VM and analog input links. Lift both series arms to disconnect a driver or a receive tap. Compare the two mux drains, first and second gain outputs and ADC against the burst marker and local ground.";
        attribute transducer : String = "Same Sky CUSA-TR65-065-2200-TH68";
        attribute controller : String = "STM32L432KCU6";
        attribute driver : String = "Four DRV8210PDSGR, individual nSLEEP, shared complementary PWM";
        attribute receiverMux : String = "TMUX1209PWR, continuously powered at 5 V";
        attribute receiverAmplifier : String = "TLV9064IDR: differential gain, band-limited gain, reference buffer and ADC buffer; switched 3.3 V rail";
        attribute regulator : String = "TPS7A0233PDBVR";
        attribute analogSwitch : String = "TPS22919DCKR";
        attribute timing : String = "32.768 kHz LSE crystal trims MSI; timer-synchronous transmit and ADC/DMA";
        attribute dataInterface : String = "Regulated 5 V, ground, 3.3 V UART TX/RX; 115200 baud; sealed pigtail, internal dry connector";
        attribute acousticPath : String = "Two orthogonal single-reflection paths; four elements canted inward 20 degrees";
        attribute separationM : Real = 0.036;
        attribute reflectorGapM : Real = 0.024;
        attribute inwardCantDeg : Real = 20;
        attribute headDiameterM : Real = 0.062;
        attribute headHeightM : Real = 0.050;
        attribute reflectorDiameterM : Real = 0.054;
        attribute pcbDiameterM : Real = 0.050;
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
        attribute repeatsPerDirection : Integer = 4;
        attribute shotSlotS : Real = 0.003;
        attribute frameStartupS : Real = 0.002;
        attribute driverWakeS : Real = 0.0001;
        attribute driverSleepS : Real = 0.000002;
        attribute inputV : Real = 5;
        attribute logicV : Real = 3.3;
        attribute acquisitionIncrementA : Real = 0.003;
        attribute processingIncrementA : Real = 0.008;
        attribute processingS : Real = 0.004;
        attribute analogIncrementA : Real = 0.0024;
        attribute driverIncrementA : Real = 0.0016;
        attribute idleInputA : Real = 0.00001;
        attribute uartIncrementA : Real = 0.001;
        attribute uartBytes : Integer = 32;
        attribute uartBitsPerByte : Integer = 10;
        attribute uartBaud : Real = 115200;
        attribute transmitLoadJPerShot : Real = 0.000004;
        attribute capacitanceF : Real = 0.0000000022;
        attribute seriesResistancePerLeadOhm : Real = 330;
        attribute rateHz : Real [3] ordered nonunique = (1, 5, 10);
        attribute headInputAllocationW : Real = 0.005;
        attribute inputPeakAllowanceA : Real = 0.05;
        attribute contingencyFraction : Real = 0.20;
        attribute partsLimitUsd : Real = BlueDogConfigurationUltrasonicWind::study.partsCostLimitUsd;
        attribute hardwareEvidenceAccepted : Boolean = false;
        metadata rationale : ModelingMetadata::Rationale {
            text = "Select smaller 14 mm IP68 catalog transducers for the first prototype. Canting improves beam margin; a parallel-face derivative remains possible after measured beam clocking. A 5 V bridge supplies nominal +/-5 V differential (10 V peak-to-peak); do not infer adequate signal from the 150 V maximum rating. The continuously powered 5 V mux receives both terminals; series resistance and rail clamps precede it. AC coupling, clamps and input current limiting protect the switched 3.3 V AFE. No boost converter or heater. Current and time inputs are planning assumptions, not device maxima or measured node consumption. Input-side currents include LDO dissipation; do not apply a further 90 percent regulator efficiency. Acquisition includes a 2 ms startup and sixteen 3 ms slots; driver and amplifier currents overlap acquisition as separate branches. Processing and UART follow acquisition. Values are increments above the continuously counted idle allowance.";
        }
        metadata issue : ModelingMetadata::Issue {
            text = "The roughly 60 mm reflected path has not been demonstrated with these ranging transducers. Establish usable acoustic arrival versus electrical/structural feedthrough, ringing, wet-face attenuation and timing offsets before PCB release. Check mux input excursions at all power states; sleep-mode output capacitance and leakage of the bridges may load reception. Determine differential and absolute analog/acoustic delays; correlation alone does not calibrate them. Qualify per-element polarity, beam orientation, temperature and frequency. Determine actual mounted mass/CG and harness flex; include PCB and metal cans in AIS tuning. A planar two-axis head does not recover unknown vertical wind.";
        }
    }

    part transducers : CostLine { attribute :>> label = "Sealed ultrasonic transducers"; attribute :>> partNumber = "CUSA-TR65-065-2200-TH68"; attribute :>> quantity = 4; attribute :>> unitUsd = 4.72; attribute :>> basis = "DigiKey quantity-one listing"; attribute :>> source = "https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/CUSA-TR65-065-2200-TH68/16579204"; }
    part controller : CostLine { attribute :>> label = "MCU"; attribute :>> partNumber = "STM32L432KCU6"; attribute :>> quantity = 1; attribute :>> unitUsd = 5.75; attribute :>> basis = "DigiKey quantity-one listing"; attribute :>> source = "https://www.digikey.com/en/products/detail/stmicroelectronics/STM32L432KCU6/6132749"; }
    part drivers : CostLine { attribute :>> label = "Transmit bridges"; attribute :>> partNumber = "DRV8210PDSGR"; attribute :>> quantity = 4; attribute :>> unitUsd = 0.77; attribute :>> basis = "DigiKey quantity-one cut-tape listing"; attribute :>> source = "https://www.digikey.com/en/products/detail/texas-instruments/DRV8210PDSGR/13627100"; }
    part mux : CostLine { attribute :>> label = "Differential receive mux"; attribute :>> partNumber = "TMUX1209PWR"; attribute :>> quantity = 1; attribute :>> unitUsd = 2.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "https://www.ti.com/product/TMUX1209"; }
    part amplifier : CostLine { attribute :>> label = "Quad linear receive amplifier"; attribute :>> partNumber = "TLV9064IDR"; attribute :>> quantity = 1; attribute :>> unitUsd = 1.73; attribute :>> basis = "Mouser quantity-one cut-tape listing"; attribute :>> source = "https://www.mouser.com/en/ProductDetail/Texas-Instruments/TLV9064IDR?qs=xhbEVWpZdWfXEBACdRh4AQ%3D%3D"; }
    part regulator : CostLine { attribute :>> label = "3.3 V LDO"; attribute :>> partNumber = "TPS7A0233PDBVR"; attribute :>> quantity = 1; attribute :>> unitUsd = 2.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "https://www.ti.com/product/TPS7A02"; }
    part analogSwitch : CostLine { attribute :>> label = "Analog rail load switch"; attribute :>> partNumber = "TPS22919DCKR"; attribute :>> quantity = 1; attribute :>> unitUsd = 1.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "https://www.ti.com/product/TPS22919"; }
    part clock : CostLine { attribute :>> label = "LSE crystal"; attribute :>> partNumber = "ABS07-32.768KHZ-7-T"; attribute :>> quantity = 1; attribute :>> unitUsd = 1.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "https://abracon.com/parametric/crystals/ABS07-32.768KHZ-7-T"; }
    part passives : CostLine { attribute :>> label = "Clamps, passives and test access"; attribute :>> partNumber = "BAS70-04 class low-leakage clamps; R/C, decoupling, SWD pads"; attribute :>> quantity = 1; attribute :>> unitUsd = 8.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "Receiver protection and PCB design allowance"; }
    part pcb : CostLine { attribute :>> label = "Four-layer PCB"; attribute :>> partNumber = "50 mm round, small batch"; attribute :>> quantity = 1; attribute :>> unitUsd = 8.00; attribute :>> basis = "Unquoted batch allocation"; attribute :>> source = "Fabricator quote needed"; }
    part mechanics : CostLine { attribute :>> label = "Housing, reflector and seals"; attribute :>> partNumber = "ASA cap, isolated transducer seats, flat aluminum reflector, diagonal supports and hardware"; attribute :>> quantity = 1; attribute :>> unitUsd = 15.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "Material and bought hardware allowance; labor excluded"; }
    part harness : CostLine { attribute :>> label = "Pigtail and connector"; attribute :>> partNumber = "Four-core cable, sealed gland, dry internal JST GH mate"; attribute :>> quantity = 1; attribute :>> unitUsd = 8.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "Harness and sealing quote needed"; }
    part mastMount : CostLine { attribute :>> label = "Short masthead standoff"; attribute :>> partNumber = "Tube, collar and fasteners"; attribute :>> quantity = 1; attribute :>> unitUsd = 5.00; attribute :>> basis = "Unquoted allowance"; attribute :>> source = "Final mast attachment remains unqualified"; }
    ref part bill : CostLine [13] ordered = (transducers, controller, drivers, mux, amplifier, regulator, analogSwitch, clock, passives, pcb, mechanics, harness, mastMount);

    dependency need from candidate to BlueDogRequirementsWind::windObservation;
    dependency cadence from candidate to BlueDogRequirementsWind::windSampleCadence;
    dependency endurance from candidate to BlueDogRequirementsWind::windSensingEndurance;
    dependency responsibility from candidate to BlueDogArchitecture::WindSensing;
    dependency integrationBoundary from candidate to BlueDogArchitecturePhysical::WindSensor;
    dependency qualificationPlan from candidate to BlueDogVerificationRequirements::WindObservationVerification;
}
