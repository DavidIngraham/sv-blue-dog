package BlueDogAisConfiguration {
    private import ScalarValues::*;
    part n1 {
        doc /* Owner selection, 14 December 2026. Shared primary watch only.
         * The mast node shortens the board and reduces the moving harness to
         * four conductors. One shared gain path risks losing the weaker burst.
         * Reopen if concurrent tracking, power or control deadlines fail.
         * No installed performance credit. Retain chain allocation including
         * J2 input and incremental vessel processing until measured. */
        attribute device : String = "STM32WL33CCV6A";
        attribute antenna : String = "Internal 1 mm phosphor bronze wire dipole";
        attribute connector : String = "JST GH SM04B-GHS-TB to GHR-04V-S";
        attribute pinout : String = "1 regulated 5 V, 2 ground, 3 node TX, 4 node RX, 3.3 V UART";
        attribute channelMHz : Real [2] ordered = (161.975, 162.025);
        attribute radioCount : Integer = 1;
        attribute nodeTargetW : Real = 0.035;
        attribute nodeBudgetW : Real = 0.050;
        attribute allocatedRailW : Real = 0.150;
        attribute peakAllowanceW : Real = 2.5;
        attribute installationKg : Real = 0.200;
    }
    part dualReceiver {
        doc /* Performance benchmark only. One Si4362-C2A-GM per channel,
         * split antenna feed, independent clocks and vessel STM32 decode. */
        attribute channelMHz : Real [2] ordered = n1.channelMHz;
        attribute radioCount : Integer = SequenceFunctions::size(channelMHz);
    }
    part primaryStudy {
        doc /* IC-01 continuous receive screen, 2026-12-13. USD single-unit
         * listings excluding shipping, tax and shared antenna. Component values
         * are partial. No measured installation or approved cost or power limit.
         * Source links and test conditions in docs/reference/sensing-configurations.md. */
        ref part selected = n1;
        ref part benchmark = dualReceiver;
        attribute referenceProduct : String = "Quark QK-A024";
        attribute referenceW : Real = 0.6;
        attribute efficiency : Real = BlueDogConfigurationPerceptionArchitecture::loadStudy.conversionEfficiency;
        attribute usbV : Real = 5;
        attribute studyLogicV : Real = 3.3;
        attribute referenceUsd : Real = 132.15;
        attribute miniUsd : Real = 85;
        attribute miniOffMA : Real = 36;
        attribute miniOnMA : Real = 70;
        attribute miniOffDbm : Real = -103;
        attribute miniOnDbm : Real = -113;
        attribute cmx7042Usd : Real = 23.25;
        attribute cmxTypicalMA : Real = 20;
        attribute si4362Usd : Real = 6.67;
        attribute siReceiveMA : Real = 13.7;
        attribute cmx994aLowMA : Real = 42; // Datasheet 9.1.3, note 5c, phase correction off.
        attribute rtlV4LaunchUsd : Real = 29.95;
        attribute rtlTypicalLowMA : Real = 250;
        attribute rtlTypicalHighMA : Real = 270;
    }
}
