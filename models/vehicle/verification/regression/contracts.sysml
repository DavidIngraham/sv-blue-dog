package BlueDogRegression {
    private import ScalarValues::*;
    doc /* Executable model-validation examples, not vessel verification evidence.
     * Each case needs a justified engineering objective; copied values, formulas and
     * predicate truth tables are not independent evidence.
     * Engineering failures remain failures; tooling cases may explicitly probe
     * an unevaluated execution error without accepting a vessel configuration.
     * Cases are discovered natively; each case must evaluate a nonempty objective. */
    metadata def Fixture {
        doc /* Input variants for adapter parity only. No expected engineering outputs or acceptance verdicts. */
        attribute purpose : String;
    }
    metadata def Case {
        attribute suite : String default = "model";
        attribute purpose : String;
        attribute expectedEvaluated : ScalarValues::Boolean default = true;
        attribute expectedHolds : ScalarValues::Boolean default = true;
        attribute expectedError : ScalarValues::String default = "";
        attribute requiresExecutionContext : ScalarValues::Boolean default = false;
    }
    metadata def IntendedUse :> BlueDogAnalysisAnalysisCredibility::UseIntent {
        attribute :>> category = "Native checks and adapter fixtures";
        attribute :>> intendedUse = "Execute model objectives, external implementation benchmarks, or input-only adapter fixtures under their declared suite and purpose.";
        attribute :>> domain = "Declared synthetic cases and explicit boundaries only.";
        attribute :>> excludedUses = "No vessel feasibility, evidence acceptance, physical qualification or exhaustive proof.";
        attribute :>> evidenceNeeded = "Scenario purpose, authoritative requirement bindings and execution provenance; external numerical implementations need independent verification. Physical validation remains separate.";
    }
    calc def Cases specializes DocumentQueries::Query {
        in attribute packageNames : ScalarValues::String [1..*];
        DocumentQueries::Project(source = DocumentQueries::WhereMetadata(source = DocumentQueries::Descendants(source = DocumentQueries::Named(qualifiedName = packageNames)), 'metadata' = "BlueDogRegression::Case"), columns = (DocumentQueries::Column(name = "Expected evaluated", path = "BlueDogRegression::Case::expectedEvaluated"),DocumentQueries::Column(name = "Expected holds", path = "BlueDogRegression::Case::expectedHolds"),DocumentQueries::Column(name = "Expected error", path = "BlueDogRegression::Case::expectedError"),DocumentQueries::Column(name = "Purpose", path = "BlueDogRegression::Case::purpose"),DocumentQueries::Column(name = "Execution context", path = "BlueDogRegression::Case::requiresExecutionContext"),DocumentQueries::Column(name = "Suite", path = "BlueDogRegression::Case::suite")))
    }
    calc def Fixtures specializes DocumentQueries::Query {
        in attribute fixturePackages : ScalarValues::String [1..*];
        DocumentQueries::Project(source = DocumentQueries::WhereMetadata(source = DocumentQueries::Descendants(source = DocumentQueries::Named(qualifiedName = fixturePackages)), 'metadata' = "BlueDogRegression::Fixture"), columns = (DocumentQueries::Column(name = "Purpose", path = "BlueDogRegression::Fixture::purpose")))
    }
}
