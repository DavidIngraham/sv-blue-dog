package BlueDogConfigurationSharedInstallation {
    private import ScalarValues::*;
    private import SI::*;
    doc /* Revision 2026-12-14-n1-ais. Selected engineering design,
     * not a purchased or qualified article. Quantities and installation estimates
     * are model inputs; manufacturer references are recorded in the source register.
     * Mass estimates explicitly include custom hardware. No catalog specification
     * is inferred from a project estimate. Unqualified capability remains separate
     * from completeness of the resource account. */
    part def Component {
        attribute product : String;
        attribute quantity : Real default = 1;
        attribute unitKg : Real;
        attribute basis : String;
        attribute massKg : Real = quantity*unitKg;
    }
    part def Assembly :> MarineEquipment::Installation {
        part components : Component [1..*];
        attribute :>> source = "evidence/sensing/2026-11-29-installation/sources.json; component basis distinguishes supplier data and design estimates";
        attribute :>> estimatedMassKg = NumericalFunctions::sum(components.massKg);
        attribute :>> supportIncluded = true;
        attribute :>> functionalCoverageComplete default = true;
        attribute :>> mode default = "sailing, lamps continuously on";
        attribute physicallyVerified : Boolean = false;
        doc /* functionalCoverageComplete records assigned hardware for the stated
         * account, not demonstrated performance or accepted deployment coverage.
         * Custom PCB, firmware, optics, sealing and mounting still need development. */
    }
    part navigation : Assembly {
        attribute :>> identifier = "NAV-M10S: SparkFun MAX-M10S + SparkFun GPS-14986 antenna pair";
        part board : Component subsets components {
            attribute :>> product = "SparkFun MAX-M10S Qwiic breakout";
            attribute :>> unitKg = 0.010;
            attribute :>> basis = "Project board/connector estimate; MAX-M10S supplier tracking reference is 25 mW, not complete board power";
        }
        part antenna : Component subsets components {
            attribute :>> product = "SparkFun GPS-14986 active antennas, opposite orientations";
            attribute :>> quantity = 2;
            attribute :>> unitKg = 0.075;
            attribute :>> basis = "Supplier mass including 3 m cable per antenna; no cable-shortening mass credit";
        }
        part support : Component subsets components {
            attribute :>> product = "3.3 V local regulator, RF switch, ground plates, mount and dedicated wiring";
            attribute :>> unitKg = 0.040;
            attribute :>> basis = "Custom assembly estimate, excludes shared enclosure";
        }
        attribute railW : Real = 0.15;
        attribute peakRailW : Real = 0.30;
        attribute :>> estimatedAverageBusW = BlueDogConfigurationServicePower::sizing.navigation.averagePower/(1 [W]);
        attribute :>> estimatedPeakBusW = peakRailW/0.9;
        doc /* Rail estimates cover antenna, acquisition, board and regulator.
         * The selected AIS has no GPS; modem GNSS is unused and earns no navigation credit.
         * A second independent M10S installation belongs only to IC-01 recovery. */
    }
    part telemetry : Assembly {
        attribute :>> identifier = "TEL-R510: SARA-R510S-01B LTE-M communications board";
        doc /* LTE-M reference for low-power reporting, shore log download and onboard firmware update. Owner selection 15 December 2026. Target module revision SARA-R510S-01B-01, verify delivered lot. LEXI-R520 compact alternate and SIM7080G benchmark only. Account separately for bulk-transfer energy, storage and host processing. The sizing duty fraction represents routine telemetry only. */
        part board : Component subsets components {
            attribute :>> product = "u-blox / Trasna SARA-R510S-01B, gateway and local conversion on custom carrier";
            attribute :>> unitKg = 0.035;
            attribute :>> basis = "Retained carrier allowance pending layout and weighing. 3.8 V nominal modem design rail and 1.8 V UART. Optional ELRS and rotary hardware require separate reconciliation.";
        }
        part antenna : Component subsets components {
            attribute :>> product = "Taoglas FXUB63 LTE flexible antenna and U.FL cable";
            attribute :>> unitKg = 0.020;
            attribute :>> basis = "Installed antenna/cable estimate; qualify antenna in enclosure on water";
        }
        part support : Component subsets components {
            attribute :>> product = "SIM, mount, UART isolation/multiplexing and wiring";
            attribute :>> unitKg = 0.045;
            attribute :>> basis = "Custom assembly estimate, excludes shared rail and enclosure";
        }
        attribute activeRailW : Real = 2;
        attribute idleRailW : Real = 0.2;
        attribute peakRailW : Real = 10;
        attribute :>> estimatedAverageBusW = BlueDogConfigurationServicePower::sizing.telemetry.averagePower/(1 [W]);
        attribute :>> estimatedPeakBusW = peakRailW/0.9;
        doc /* Legacy installation envelopes retained pending measurements on the selected modem. 2 W active/0.2 W listening and 10 percent airtime
         * remain engineering estimates. 10 W is a supply design envelope, not a
         * measured modem peak. No PSM sleep credit; maintain receive availability.
         * Service ownership transfers from primary to recovery with hardware isolation on IC-01. The gateway owns the modem UART.
         * Coverage, 5-second fault reporting, outage storage and reconnect require
         * testing. Cellular service is not assumed available everywhere. */
    }
    part records : Assembly {
        attribute :>> identifier = "LOG-S56U: Swissbit S-56u 8 GB industrial microSD retained event journal";
        part hardware : Component subsets components {
            attribute :>> product = "Swissbit S-56u 8 GB microSD, socket, local 3.3 V supply, mount and wiring";
            attribute :>> unitKg = 0.025;
            attribute :>> basis = "Installed assembly estimate; retention/logging demand is separate from host boot storage";
        }
        attribute :>> estimatedAverageBusW = 0.1;
        attribute :>> estimatedPeakBusW = 1;
        doc /* Continuous event-journal service in sailing and recovery. Power is
         * a project logging-duty estimate, not supplier maximum. NR-01 connects
         * directly to the primary controller. IC-01 adds exclusive bus ownership
         * through a TS3A27518E switch in recovery support. No simultaneous writers.
         * Atomic commit, bounded record size, outage retention and failed-host
         * takeover remain firmware/bench work; no primary eMMC survival credit. */
    }
    part primary : Assembly {
        attribute :>> identifier = "PER-C6490: one TurboX C6490 SOM, custom four-CSI carrier, IMX708 Wide camera banks";
        part processor : Component subsets components {
            attribute :>> product = "Thundercomm TurboX C6490 SOM, QCS6490, memory/storage included";
            attribute :>> unitKg = 0.025;
            attribute :>> basis = "Module mass engineering estimate; supplier specifies five MIPI CSI interfaces, not this workload's power";
        }
        part carrier : Component subsets components {
            attribute :>> product = "Custom four-CSI carrier, four TI TS5MP646 bank switches, TPS543620 rails";
            attribute :>> unitKg = 0.095;
            attribute :>> basis = "PCB/connectors estimate; eight fitted camera heads, four active in the exposed orientation bank";
        }
        part cameras : Component subsets components {
            attribute :>> product = "Raspberry Pi Camera Module 3 Wide, IMX708, 102 degree horizontal field";
            attribute :>> quantity = 8;
            attribute :>> unitKg = BlueDogConfigurationPerceptionArchitecture::wide.sensorMassKg;
            attribute :>> basis = "Manufacturer bare module mass; four azimuths in each of two orientation banks";
        }
        part optics : Component subsets components {
            attribute :>> product = "Eight sealed optical pods, windows, passive hoods and mounting feet";
            attribute :>> quantity = 8;
            attribute :>> unitKg = 0.030;
            attribute :>> basis = "Custom passive pod estimate; no heater, wiper or illuminator installed; wet-window/night detection unqualified";
        }
        part ais : Component subsets components {
            ref part receiver = BlueDogAisConfiguration::n1;
            attribute :>> product = "N1 STM32WL33CCV6A, mast wire dipole, local two-channel decode and JST GH UART";
            attribute :>> unitKg = receiver.installationKg;
            attribute :>> basis = "Retained allowance for N1 board, antenna, cable and mounts. No GPS. See docs/reference/sensing-configurations.md for chip data and open power assumptions.";
        }
        part thermal : Component subsets components {
            attribute :>> product = "Passive aluminium heat spreader, enclosure thermal feedthrough";
            attribute :>> unitKg = 0.080;
            attribute :>> basis = "Custom thermal hardware estimate; no fan power credited";
        }
        part harness : Component subsets components {
            attribute :>> product = "Short CSI flexes, BMI088/IST8310 attitude board, mounts and local harness";
            attribute :>> unitKg = 0.120;
            attribute :>> basis = "Custom estimate; carrier sits centrally between optical heads to avoid unbudgeted long CSI bridges";
        }
        attribute computeRailW : Real = 5;
        attribute computePeakRailW : Real = 10;
        attribute cameraRailW : Real = 1.25;
        attribute cameraPeakRailW : Real = 1.5;
        attribute cameraCountActive : Real = 4;
        attribute interfaceRailW : Real = 0.3;
        attribute aisRailW : Real = ais.receiver.allocatedRailW;
        attribute aisPeakRailW : Real = ais.receiver.peakAllowanceW;
        attribute :>> estimatedAverageBusW = BlueDogConfigurationAvoidanceBudget::singleNode.busW;
        attribute :>> estimatedPeakBusW = (computePeakRailW+cameraCountActive*cameraPeakRailW+aisPeakRailW+interfaceRailW)/0.9;
        doc /* One primary perception companion for detection, tracking and selective
         * classification; vessel control resides on the separately budgeted MCU. Four active cameras remain continuously available; the
         * second physical bank addresses inversion, not temporal sector scanning.
         * 5 W host is an estimate, not a vendor benchmark. Four-stream IMX708
         * Wide driver/ISP, thermal operation and bank transition are unverified.
         * The SOM has interfaces that a two-port development board does not expose.
         * Module/carrier quote and development effort remain cost uncertainties. */
    }
    part signals : Assembly {
        attribute :>> identifier = "SIG-DUAL: Hella NaviLED Compact/360, Marinco 10035 and custom shape mechanism";
        part navigationHeads : Component subsets components {
            attribute :>> product = "Hella NaviLED Compact port, starboard and stern heads; one set per orientation";
            attribute :>> quantity = 6;
            attribute :>> unitKg = 0.060;
            attribute :>> basis = "Hella Compact 60 g per head with short cable";
        }
        part allRoundHeads : Component subsets components {
            attribute :>> product = "Hella NaviLED 360 PRO 2LT 980 910-121 white and 2LT 980 910-521 red: one white and two red per orientation";
            attribute :>> quantity = 6;
            attribute :>> unitKg = 0.150;
            attribute :>> basis = "Manufacturer 150 g with 1.4 m cable; additional mounting is in support";
        }
        part horns : Component subsets components {
            attribute :>> product = "Marinco 10035 12 V horn, opposite-orientation pair";
            attribute :>> quantity = 2;
            attribute :>> unitKg = 0.300;
            attribute :>> basis = "Project installed mass estimate; supplier gives 3 A maximum at 12 V and 106 dBA at 1 m";
        }
        part shapes : Component subsets components {
            attribute :>> product = "Custom retractable black ball/cone pair, Hitec HS-5086WP actuator, linkage";
            attribute :>> unitKg = 0.200;
            attribute :>> basis = "Mechanism estimate including deployment actuator; geometry and deployment-specific applicability remain unqualified";
        }
        part support : Component subsets components {
            attribute :>> product = "Fused MOSFET drivers, current sensing, mounts and signal harness";
            attribute :>> unitKg = 0.240;
            attribute :>> basis = "Custom assembly estimate; branch current feedback supports fault detection";
        }
        attribute sailingLampW : Real = 3;
        attribute casualtyLampW : Real = 6;
        attribute soundRailW : Real = 36;
        attribute soundIdleRailW : Real = 0.02;
        attribute shapeAverageBusW : Real = 0.02;
        attribute shapePeakBusW : Real = 6;
        attribute :>> estimatedAverageBusW = BlueDogConfigurationServicePower::sizing.lights.averagePower/(1 [W])+
            BlueDogConfigurationServicePower::sizing.sound.averagePower/(1 [W])+shapeAverageBusW;
        attribute :>> estimatedPeakBusW = (casualtyLampW+soundRailW)/0.9+shapePeakBusW;
        doc /* Upright and inverted heads are retained safety equipment in both
         * candidates. Only the exposed bank operates. Sailing: side/stern heads;
         * powered recovery: side heads plus all-round white, stern off;
         * stationary: white; casualty: red pair with required running heads.
         * This is a proposed hardware/mode matrix, not acceptance of S-004/S-005.
         * Sightlines, spacing, arcs, shapes and acoustic performance on a 1.2 m
         * vessel need layout/authority review. Horn immersion survival is unproven.
         * Shapes are latching; the 20 mW average is an explicit transition estimate. */
    }
    part housekeeping : Assembly {
        attribute :>> identifier = "CTRL-SHARED: capable low-power vessel MCU, independent watchdog and protected distribution";
        part distribution : Component subsets components {
            attribute :>> product = "Custom TPS543620 5 V rail, TPS55288 12 V rail, eFuses, current shunts, STM32 (U5 preferred, exact device TBD), independent watchdog/inhibits, ingress probes";
            attribute :>> unitKg = 0.100;
            attribute :>> basis = "PCB/inductor/connector estimate; 5 V 6 A and 12 V 5 A design targets, subject to thermal verification";
        }
        part enclosure : Component subsets components {
            attribute :>> product = "Custom sealed electronics enclosure, glands, vent and bulkhead connectors";
            attribute :>> unitKg = 0.220;
            attribute :>> basis = "Project manufactured enclosure estimate; separate from optical pods and battery boxes";
        }
        part harness : Component subsets components {
            attribute :>> product = "Shared main-bank wiring, fuses and grounding";
            attribute :>> unitKg = 0.180;
            attribute :>> basis = "Project cut-length/hardware estimate; excludes component-local and recovery-only harnesses";
        }
        attribute quiescentBusW : Real = 0.4;
        attribute :>> estimatedAverageBusW = quiescentBusW;
        attribute :>> estimatedPeakBusW = 0.6;
        doc /* Rail conversion losses are charged to each consumer at 90 percent,
         * not duplicated here. MCU owns vessel control, health and power sequencing. The retained 0.4 W
         * average / 0.6 W peak and PCB mass are provisional allocations for this
         * expanded role, not proof of fit or measured consumption. No savings are
         * credited. Select MCU/peripherals and measure all control modes. NR-01 has only main supply. Recovery-bank isolation, takeover
         * switches and dedicated supply hardware are IC-01-only equipment. */
    }
    dependency primaryFunctions from primary to BlueDogArchitecturePhysical::IC01Candidate::primaryPerception;
    dependency controlFunctions from housekeeping to BlueDogArchitecturePhysical::IC01Candidate::primaryController;
    dependency navigationFunction from navigation to BlueDogRequirements::telemetryEquipment;
    dependency signalFunctions from signals to BlueDogRequirements::navigationConspicuity;
    dependency telemetryFunction from telemetry to BlueDogRequirements::telemetryEquipment;
}
