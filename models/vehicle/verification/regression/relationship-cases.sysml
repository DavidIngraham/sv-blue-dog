package BlueDogRegressionRelationships {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    private import DocumentQueries::*;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    calc def governingCoverage specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Every governing requirement has a type, and every current obligation has a declared verification objective. These are plans, not executed evidence."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogAudit::CoverageChecks() }
    calc def derivationStructure specializes DocumentQueries::Query { metadata regression : BlueDogRegression::Case { purpose = "Each derivation has one original and nonempty distinct requirement ends; selected allocations are not inferred implications."; } metadata intendedUse : BlueDogRegression::IntendedUse; BlueDogAudit::DerivationChecks() }
    calc def challengeAdoption specializes DocumentQueries::Query {
    metadata regression : BlueDogRegression::Case { purpose = "Blue Dog requirements explicitly adopt the independently owned challenge."; }
    metadata intendedUse : BlueDogRegression::IntendedUse;
    Project(source = Named(qualifiedName = "BlueDog"), columns = (
    Column(name = "Explicit boat adoption", cell = { in row : KerML::Root::Element; BlueDogAudit::GoverningDependencies()->ControlFunctions::select { in link : KerML::Root::Dependency; (WhereFeature(source = link.client, 'feature' = "qualifiedName", operator = "matches", value = "^BlueDogRequirements")->SequenceFunctions::size() != 0) and (WhereFeature(source = link.supplier, 'feature' = "qualifiedName", operator = "matches", value = "^GorgeChallenge::")->SequenceFunctions::size() != 0) }->SequenceFunctions::size() != 0 })))
}
}
