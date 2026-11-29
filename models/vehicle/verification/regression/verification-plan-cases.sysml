package BlueDogRegressionVerificationPlans {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    private import DocumentQueries::*;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    calc def definedObjectives specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Every reviewed verification definition declares supported methods and a verification objective."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogVerificationQueries::PlanChecks() }
}
