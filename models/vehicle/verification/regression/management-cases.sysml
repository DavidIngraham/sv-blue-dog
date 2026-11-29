package BlueDogRegressionManagement {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    private import DocumentQueries::*;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    calc def contextChecks specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Native context, configuration and relationship completeness; these checks do not accept a physical article or hazard disposition."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogConfigurationDocuments::ContextChecks() }
    calc def scopeChecks specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Native context, configuration and relationship completeness; these checks do not accept a physical article or hazard disposition."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogConfigurationDocuments::ScopeChecks() }
    calc def hazardChecks specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Native context, configuration and relationship completeness; these checks do not accept a physical article or hazard disposition."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogSafetyDocuments::HazardChecks() }
    calc def supportChecks specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Native context, configuration and relationship completeness; these checks do not accept a physical article or hazard disposition."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogSafetyDocuments::SupportChecks() }
    calc def criticalCoverageChecks specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Native context, configuration and relationship completeness; these checks do not accept a physical article or hazard disposition."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogSafetyDocuments::CriticalCoverageChecks() }
}
