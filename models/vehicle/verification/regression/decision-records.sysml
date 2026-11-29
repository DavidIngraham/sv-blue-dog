package BlueDogRegressionDecisionRecords {
    private import DocumentQueries::*;
    private import ScalarValues::*;
    calc def workingContext :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Decision context, evidence applicability and record completeness do not establish hardware selection or evidence acceptance.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;

        BlueDogDecisionChecks::WorkingContext()
    }
    calc def openContext :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Decision context, evidence applicability and record completeness do not establish hardware selection or evidence acceptance.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;

        BlueDogDecisionChecks::OpenContext()
    }
    calc def acceptanceChecks :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Decision context, evidence applicability and record completeness do not establish hardware selection or evidence acceptance.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;

        BlueDogDecisionChecks::AcceptanceChecks()
    }
    calc def basisRecordChecks :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Decision context, evidence applicability and record completeness do not establish hardware selection or evidence acceptance.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;

        BlueDogDecisionChecks::BasisRecordChecks()
    }
    calc def stateChecks :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Decision context, evidence applicability and record completeness do not establish hardware selection or evidence acceptance.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;

        BlueDogDecisionChecks::StateChecks()
    }
    calc def criterionChecks :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Decision context, evidence applicability and record completeness do not establish hardware selection or evidence acceptance.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;

        BlueDogDecisionChecks::CriterionChecks()
    }
}
