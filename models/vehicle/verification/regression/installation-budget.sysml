package BlueDogRegressionInstallationBudget {
    doc /* Synthetic admission boundaries, not expected vessel totals. Execute
     * production closure against absent inputs, exact limits, an over-limit
     * estimate and a different operating mode. These do not select hardware. */
    part def Example :> MarineEquipment::Installation {
        attribute :>> identifier = "Synthetic installation";
        attribute :>> source = "Synthetic closure boundary, no physical evidence";
        attribute :>> mode default = "continuous";
        attribute :>> estimatedMassKg default = 1;
        attribute :>> estimatedAverageBusW default = 2;
        attribute :>> estimatedPeakBusW default = 3;
        attribute :>> supportIncluded default = true;
        attribute :>> functionalCoverageComplete = true;
    }
    part def Limit :> MarineEquipment::Allocation {
        attribute :>> allocatedMassKg = 1;
        attribute :>> averageBusLimitW = 2;
        attribute :>> peakBusLimitW = 3;
        attribute :>> budgetMode = "continuous";
    }
    part exact : Example;
    part heavier : Example { attribute :>> estimatedMassKg = 1.01; }
    part higherAverage : Example { attribute :>> estimatedAverageBusW = 2.01; }
    part higherPeak : Example { attribute :>> estimatedPeakBusW = 3.01; }
    part differentMode : Example { attribute :>> mode = "intermittent"; }
    part missingSupport : Example { attribute :>> supportIncluded = false; }
    part partial : MarineEquipment::Installation {
        attribute :>> identifier = "Mass-only reference";
        attribute :>> estimatedMassKg = 1;
    }
    part boundary : Limit { ref part :>> selected = exact; }
    part overMass : Limit { ref part :>> selected = heavier; }
    part overAverage : Limit { ref part :>> selected = higherAverage; }
    part overPeak : Limit { ref part :>> selected = higherPeak; }
    part wrongMode : Limit { ref part :>> selected = differentMode; }
    part unsupported : Limit { ref part :>> selected = missingSupport; }
    part massOnly : Limit { ref part :>> selected = partial; }
    part unselected : Limit;
    part passiveHardware : MarineEquipment::Installation {
        attribute :>> identifier = "Synthetic passive mounting bracket";
        attribute :>> source = "Synthetic applicability boundary";
        attribute :>> electricalDemandApplicable = false;
        attribute :>> estimatedMassKg = 0.5;
        attribute :>> supportIncluded = true;
        attribute :>> functionalCoverageComplete = true;
    }
    part passiveAccount : MarineEquipment::Allocation {
        attribute :>> electricalDemandApplicable = false;
        attribute :>> allocatedMassKg = 1;
        ref part :>> selected = passiveHardware;
    }
    part disguisedLoad : MarineEquipment::Allocation {
        attribute :>> electricalDemandApplicable = false;
        attribute :>> allocatedMassKg = 1;
        ref part :>> selected = exact;
    }
    analysis PassiveApplicability {
        objective distinguishesPassiveHardware {
            require constraint passiveNeedsNoLoad { passiveAccount.closed }
            require constraint cannotHideElectricalLoad { not disguisedLoad.closed }
        }
        metadata regression : BlueDogRegression::Case { purpose = "Passive brackets and storage do not need fictitious load estimates; active hardware cannot use a passive account to evade power checks."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis def Rejection {
        subject account : MarineEquipment::Allocation;
        objective rejectUnclosedInstallation { require constraint { not account.closed } }
        metadata definitionIntent : BlueDogRegression::IntendedUse;
    }
    analysis ExactLimit : BlueDogAnalysisInstallationClosure::AccountClosure {
        subject = boundary;
        metadata regression : BlueDogRegression::Case { purpose = "A complete paired installation may meet mass, average and peak limits exactly."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis OverMass : Rejection {
        subject = overMass;
        metadata regression : BlueDogRegression::Case { purpose = "An identified complete installation exceeding its mass limit must fail closure."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis WrongMode : Rejection {
        subject = wrongMode;
        metadata regression : BlueDogRegression::Case { purpose = "Power evidence for a different mode cannot close the account."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis OverAverage : Rejection {
        subject = overAverage;
        metadata regression : BlueDogRegression::Case { purpose = "An installation exceeding average demand cannot close its energy allocation."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis OverPeak : Rejection {
        subject = overPeak;
        metadata regression : BlueDogRegression::Case { purpose = "Average demand within allocation does not excuse an over-limit electrical peak."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis MissingSupport : Rejection {
        subject = unsupported;
        metadata regression : BlueDogRegression::Case { purpose = "A bare component with unresolved installation support cannot close the account."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis MassOnly : Rejection {
        subject = massOnly;
        metadata regression : BlueDogRegression::Case { purpose = "Mass without paired power and source coverage must remain incomplete."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis Unselected : Rejection {
        subject = unselected;
        metadata regression : BlueDogRegression::Case { purpose = "An allocation without any selected installation cannot close a budget."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
}
