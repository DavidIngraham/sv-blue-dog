package BlueDogConfigurationServicePower {
    private import ScalarValues::*;
    private import SI::*;
    doc /* Selected component/mode estimates replace the undivided services allowance.
     * Sources checked 2026-11-29 motivate scale, not installed performance.
     * Native ElectricalLoad owns duty weighting and conversion. No second host,
     * inference processor, primary storage rail or recovery controller is included.
     * Navigation lamps and sound signaling are separately visible from avionics. */
    part evidence {
        attribute gnssTrackingReferenceW : Real = 0.025;
        attribute cameraAddedSupplyLowA : Real = 0.200;
        attribute cameraAddedSupplyHighA : Real = 0.250;
        attribute triColourReferenceLimitW : Real = BlueDogConfigurationSignalingReference::lamp.estimatedAverageBusW;
        attribute referenceLampMassKg : Real = BlueDogConfigurationSignalingReference::lamp.estimatedMassKg;
        attribute installedEvidenceAccepted : Boolean = false;
        doc /* u-blox MAX-M10S: 25 mW continuous-tracking reference, not acquisition,
         * antenna, board or regulator maximum. https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf
         * Raspberry Pi states a camera adds 200-250 mA to host supply demand;
         * this is NOT a separately measured IMX708 rail or a 10 Hz workload result.
         * Host ISP/processing can be in that increment; measure shared boundaries.
         * https://www.raspberrypi.com/documentation/accessories/camera-software.html
         * Hella NaviLED Trio: sailing tri-colour <3.5 W, anchor <1.5 W, 0.4 kg.
         * Reference only: mode compliance, mast layout and inverted visibility
         * are unresolved. The earlier 0.1 kg signal allowance did not fit that lamp; selected separate heads now replace it.
         * https://www.hellamarine.com/shop/navigation-lights/tri-colour/naviled-trio-tri-colour-navigation-lamp/
         * Nordic nRF9160 current tables distinguish TX/RX/network conditions;
         * low sleep current cannot stand in for a 30-second telemetry installation.
         * https://docs.nordicsemi.com/r/bundle/ps_nrf9160/page/_tmp/alta.nrf9160/autodita/application.current/parameters.id_current_modem.html */
    }
    private alias selected for BlueDogConfigurationSharedInstallation;
    part def Services :> MarineEnergy::LoadBudget {
        attribute lampRailW : Real default = selected::signals.sailingLampW;
        attribute soundFraction : Real default = 0.01;
        attribute lightsFraction : Real;
        attribute radioActiveFraction : Real;
        part navigation : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Primary GNSS, antenna and board allocation";
            attribute :>> activePower = selected::navigation.railW*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = 0.9;
            attribute :>> uncertaintyFactor = 1;
        }
        part telemetry : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Telemetry modem: active and listening allocation";
            attribute :>> activePower = selected::telemetry.activeRailW*1 [W];
            attribute :>> idlePower = selected::telemetry.idleRailW*1 [W];
            attribute :>> activeFraction = radioActiveFraction;
            attribute :>> conversionEfficiency = 0.9;
            attribute :>> uncertaintyFactor = 1;
            doc /* 3 seconds active per 30-second report is a design hypothesis;
             * listening remains powered. Registration, retries, poor coverage and
             * backlog replay need measured airtime. No sleep/latency waiver and
             * no measured credit for the SARA-R510S-01B. 2 W is an estimate, not
             * a demonstrated maximum or complete radio-installation rating. */
        }
        part housekeeping : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Watchdog, ingress, bank monitoring and quiescent support";
            attribute :>> activePower = selected::housekeeping.quiescentBusW*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = 1;
            attribute :>> uncertaintyFactor = 1;
            doc /* Bus-level allocation. Includes board-level housekeeping but
             * excludes conversion losses already counted with each rail. No
             * duplicate mission computer or storage-controller allocation. */
        }
        part lights : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Sailing navigation lamps";
            attribute :>> activePower = lampRailW*1 [W];
            attribute :>> idlePower = 0 [W];
            attribute :>> activeFraction = lightsFraction;
            attribute :>> conversionEfficiency = 0.9;
            attribute :>> uncertaintyFactor = 1;
            doc /* Selected side/stern lamp rail estimate; conversion charged here.
             * Daylight credit requires suitable visibility. Recovery/casualty uses the separately selected heads; no S-004 acceptance. */
        }
        part sound : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Sound signaling and driver allocation";
            attribute :>> activePower = selected::signals.soundRailW*1 [W];
            attribute :>> idlePower = selected::signals.soundIdleRailW*1 [W];
            attribute :>> activeFraction = soundFraction;
            attribute :>> conversionEfficiency = 0.9;
            attribute :>> uncertaintyFactor = 1;
            doc /* Unmeasured duty/amplitude target, not acoustic-range compliance
             * or a bound on restricted-visibility signaling demand. */
        }
        part shapes : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Latching shape mechanism transition estimate";
            attribute :>> activePower = selected::signals.shapeAverageBusW*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = 1;
            attribute :>> uncertaintyFactor = 1;
        }
        part records : MarineEnergy::ElectricalLoad subsets loads {
            attribute :>> label = "Shared retained event journal";
            attribute :>> activePower = selected::records.estimatedAverageBusW*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = 1;
            attribute :>> uncertaintyFactor = 1;
        }
        attribute installedBudgetComplete : Boolean = BlueDogConfigurationEquipment::retained.navigation.closed
            and BlueDogConfigurationEquipment::retained.telemetry.closed
            and BlueDogConfigurationEquipment::retained.signals.closed
            and BlueDogConfigurationEquipment::retained.housekeeping.closed
            and BlueDogConfigurationEquipment::retained.records.closed
            and lightsFraction == sizing.lightsFraction and radioActiveFraction == sizing.radioActiveFraction;
        attribute coincidentPeakEstablished : Boolean = false;
        doc /* Passive optical pods are selected; no heater/cleaner is installed. Wet/night optical capability remains unqualified. Supply peak envelopes are estimates requiring inrush and thermal measurement. */
    }
    part sizing : Services {
        attribute :>> lightsFraction = 1;
        attribute :>> radioActiveFraction = 0.1;
    }
    part daylight : Services {
        attribute :>> lightsFraction = 0;
        attribute :>> radioActiveFraction = sizing.radioActiveFraction;
    }
    part radioBusy : Services {
        attribute :>> lightsFraction = 1;
        attribute :>> radioActiveFraction = 1;
    }
    part restrictedVisibility : Services {
        attribute :>> lightsFraction = 1;
        attribute :>> radioActiveFraction = sizing.radioActiveFraction;
        attribute :>> soundFraction = 10.0/120;
        doc /* Engineering exposure of ten seconds horn per two minutes; a
         * conservative signaling study, not a substituted navigation rule. */
    }
    part recoverySignals {
        part radio : MarineEnergy::ElectricalLoad {
            attribute :>> label = "Shared radio during recovery, no sleep credit";
            attribute :>> activePower = selected::telemetry.activeRailW*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = 0.9;
            attribute :>> uncertaintyFactor = 1;
        }
        part lamps : MarineEnergy::ElectricalLoad {
            attribute :>> label = "Casualty lamp envelope";
            attribute :>> activePower = selected::signals.casualtyLampW*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = 0.9;
            attribute :>> uncertaintyFactor = 1;
        }
        attribute averagePower : ISQ::PowerValue = radio.averagePower+lamps.averagePower+
            restrictedVisibility.sound.averagePower+(selected::signals.shapeAverageBusW+selected::records.estimatedAverageBusW)*1 [W];
    }
    dependency telemetryCadence from sizing to BlueDogRequirements::telemetryEquipment;
    dependency lighting from sizing to BlueDogRequirementsSafety::navigationLightPresentation;
    dependency sounding from sizing to BlueDogRequirementsSafety::navigationSoundPresentation;
}
