package BlueDogRegressionAisSelection {
    private alias watch for BlueDogAnalysisAis::continuousWatch;
    private alias installed for BlueDogConfigurationSharedInstallation::primary;
    analysis primaryWatch {
        metadata regression : BlueDogRegression::Case { purpose = "One N1 serves both frequencies. Keep the two-radio benchmark and charge the whole chain once."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { installed.ais.receiver.radioCount == 1 and SequenceFunctions::size(installed.ais.receiver.channelMHz) == 2 }
            require constraint { watch.installation.benchmark.radioCount == 2 and watch.pairW > 0.0904 and watch.pairW < 0.0905 }
            require constraint { watch.nodeTargetMA > 6.999 and watch.nodeTargetMA < 7.001 and watch.selectedRailW == 0.150 }
            require constraint { watch.hostRoomAtNodeBudgetW > 0.0999 and watch.hostRoomAtNodeBudgetW < 0.1001 }
        }
    }
}
