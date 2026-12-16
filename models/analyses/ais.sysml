package BlueDogAnalysisAis {
    private import ScalarValues::*;
    private alias inputCase for BlueDogAisConfiguration::primaryStudy;
    part continuousWatch {
        ref part installation = BlueDogAisConfiguration::primaryStudy;
        doc /* Compare receive rails before incremental host and conversion.
         * Headroom is the additional rail load at parity with the bare Mini
         * amplifier-off point, assuming equal conversion. Negative values lose
         * on power at that point. Selection does not establish reception. */
        attribute miniOffW : Real = inputCase.usbV * inputCase.miniOffMA / 1000;
        attribute miniOnW : Real = inputCase.usbV * inputCase.miniOnMA / 1000;
        attribute miniOffSavingWhPerDay : Real = 24 * (inputCase.referenceW - miniOffW) / inputCase.efficiency;
        attribute miniOnSavingWhPerDay : Real = 24 * (inputCase.referenceW - miniOnW) / inputCase.efficiency;
        attribute basebandW : Real = inputCase.studyLogicV * inputCase.cmxTypicalMA / 1000;
        attribute pairW : Real = inputCase.benchmark.radioCount * inputCase.studyLogicV * inputCase.siReceiveMA / 1000;
        attribute pairUsd : Real = inputCase.benchmark.radioCount * inputCase.si4362Usd;
        attribute selectedRailW : Real = BlueDogConfigurationSharedInstallation::primary.aisRailW;
        attribute hostRoomAtNodeBudgetW : Real = selectedRailW - inputCase.selected.nodeBudgetW;
        attribute nodeTargetMA : Real = 1000 * inputCase.selected.nodeTargetW / inputCase.usbV;
        attribute selectedBusW : Real = selectedRailW / inputCase.efficiency;
        attribute selectedWhPerDay : Real = 24 * selectedBusW;
        attribute savingWhPerDay : Real = 24 * (inputCase.referenceW - selectedRailW) / inputCase.efficiency;
        attribute basebandRoomW : Real = miniOffW - basebandW;
        attribute pairRoomW : Real = miniOffW - pairW;
        attribute embeddedFrontEndW : Real = inputCase.studyLogicV * inputCase.cmx994aLowMA / 1000;
        attribute embeddedRoomW : Real = miniOffW - embeddedFrontEndW;
        attribute pairRoomUsd : Real = inputCase.miniUsd - pairUsd;
        attribute basebandRoomUsd : Real = inputCase.miniUsd - inputCase.cmx7042Usd;
        attribute rtlLowW : Real = inputCase.usbV * inputCase.rtlTypicalLowMA / 1000;
        attribute rtlHighW : Real = inputCase.usbV * inputCase.rtlTypicalHighMA / 1000;
        attribute comparison : Real [9] ordered nonunique =
            (miniOffSavingWhPerDay, miniOnSavingWhPerDay, basebandRoomW,
             pairRoomW, embeddedRoomW, pairRoomUsd, basebandRoomUsd, rtlLowW, rtlHighW);
    }
}
