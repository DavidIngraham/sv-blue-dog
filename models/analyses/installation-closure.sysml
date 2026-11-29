package BlueDogAnalysisInstallationClosure {
    private import ScalarValues::*;
    analysis def FitClosure {
        subject fit : BlueDogConfigurationEquipment::EquipmentFit;
        out attribute statuses : String [*] ordered nonunique = fit.fixedItems.status;
        out attribute complete : Boolean = fit.installationComplete;
        out attribute closed : Boolean = fit.installationClosed;
        out attribute allocatedMassKg : Real = fit.allocatedKg;
        out attribute selectedMassKg : Real = fit.fixedKg;
        out attribute suppliedMassEstimatesKg : Real [*] ordered nonunique = fit.fixedItems.selected.estimatedMassKg;
        objective installedBudgetClosed { require constraint { closed } }
        doc /* Fixed-equipment scope only. A failed objective with incomplete
         * inputs is an open installation, not a proved overweight vessel.
         * Supplied component estimates are not a complete installed total.
         * Geometry, PV, wind, main storage and sailing drives remain separate. */
    }
    analysis IC01 : FitClosure { subject = BlueDogConfigurationEquipment::fullFit; }
    analysis NR01 : FitClosure { subject = BlueDogConfigurationEquipment::noRecoveryFit; }
    analysis def AccountClosure {
        subject account : MarineEquipment::Allocation;
        out attribute status : String = account.status;
        out attribute complete : Boolean = account.complete;
        out attribute massWithinAllocation : Boolean = account.massWithinAllocation;
        out attribute allocatedMassKg : Real = account.allocatedMassKg;
        out attribute suppliedMassKg : Real [*] ordered nonunique = account.selected.estimatedMassKg;
        objective installedBudgetClosed { require constraint { account.closed } }
    }
    analysis ReferenceLamp : AccountClosure {
        subject = BlueDogConfigurationSignalingReference::lampAgainstSignalAllocation;
    }
    dependency signaling from ReferenceLamp to BlueDogRequirementsSafety::navigationLightPresentation;
    dependency integrationContext from IC01 to BlueDogConfigurationIC01::design;
    dependency teamRetrievalContext from NR01 to BlueDogConfigurationNR01::design;
}
