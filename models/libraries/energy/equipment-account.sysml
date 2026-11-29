package MarineEquipment {
    private import ScalarValues::*;
    private import SequenceFunctions::*;
    doc /* A budget allocation and an installation estimate are different records.
     * Mass and bus demand travel together with one installation identity and
     * operating mode. Unknown quantities remain absent. Explicitly passive brackets and storage
     * accounts omit load fields; active loads cannot use passive applicability. */
    part def Installation {
        attribute electricalDemandApplicable : Boolean default = true;
        attribute identifier : String [0..1];
        attribute source : String [0..1];
        attribute mode : String [0..1];
        attribute estimatedMassKg : Real [0..1];
        attribute estimatedAverageBusW : Real [0..1];
        attribute estimatedPeakBusW : Real [0..1];
        attribute supportIncluded : Boolean default = false;
        attribute functionalCoverageComplete : Boolean default = false;
        attribute complete : Boolean = size(identifier) == 1 and size(source) == 1
            and identifier->ControlFunctions::forAll { in v : String; v != "" }
            and source->ControlFunctions::forAll { in v : String; v != "" }
            and size(estimatedMassKg) == 1 and supportIncluded and functionalCoverageComplete
            and (if electricalDemandApplicable ? size(mode) == 1
                and mode->ControlFunctions::forAll { in v : String; v != "" }
                and size(estimatedAverageBusW) == 1 and size(estimatedPeakBusW) == 1
                else size(estimatedAverageBusW) == 0 and size(estimatedPeakBusW) == 0);
        attribute valid : Boolean =
            estimatedMassKg->ControlFunctions::forAll { in v : Real; v >= 0 }
            and estimatedAverageBusW->ControlFunctions::forAll { in v : Real; v >= 0 }
            and estimatedPeakBusW->ControlFunctions::forAll { in v : Real; v >= 0 }
            and (if size(estimatedAverageBusW) == 1 and size(estimatedPeakBusW) == 1
                ? estimatedPeakBusW >= estimatedAverageBusW else true);
    }
    part def Allocation {
        attribute electricalDemandApplicable : Boolean default = true;
        attribute allocatedMassKg : Real;
        attribute averageBusLimitW : Real [0..1];
        attribute peakBusLimitW : Real [0..1];
        attribute budgetMode : String [0..1];
        ref part selected : Installation [0..1];
        attribute massEvaluable : Boolean = size(selected.estimatedMassKg) == 1;
        attribute powerEvaluable : Boolean = not electricalDemandApplicable or (size(selected.estimatedAverageBusW) == 1
            and size(averageBusLimitW) == 1 and size(selected.mode) == 1 and size(budgetMode) == 1);
        attribute peakEvaluable : Boolean = not electricalDemandApplicable or (size(selected.estimatedPeakBusW) == 1 and size(peakBusLimitW) == 1);
        attribute massWithinAllocation : Boolean = if massEvaluable ? selected.estimatedMassKg <= allocatedMassKg else false;
        attribute powerWithinAllocation : Boolean = if not electricalDemandApplicable ? true else if powerEvaluable
            ? selected.mode == budgetMode and selected.estimatedAverageBusW <= averageBusLimitW else false;
        attribute peakWithinAllocation : Boolean = if not electricalDemandApplicable ? true else if peakEvaluable ? selected.estimatedPeakBusW <= peakBusLimitW else false;
        attribute complete : Boolean = size(selected) == 1 and massEvaluable and powerEvaluable and peakEvaluable
            and selected->ControlFunctions::forAll { in v : Installation; v.complete and v.electricalDemandApplicable == electricalDemandApplicable };
        attribute withinAllocation : Boolean = massWithinAllocation and powerWithinAllocation and peakWithinAllocation;
        attribute closed : Boolean = complete and withinAllocation
            and selected->ControlFunctions::forAll { in v : Installation; v.valid };
        attribute status : String = if (massEvaluable and not massWithinAllocation)
            or (powerEvaluable and not powerWithinAllocation) or (peakEvaluable and not peakWithinAllocation)
            ? "outside allocation" else if not complete ? "incomplete" else if closed ? "closed" else "invalid estimate";
    }
}
