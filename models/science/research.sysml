package BlueDogMethaneDocuments {
    private import DocumentQueries::*;
    part def Comparison :> Document {
        attribute redefines title = "Methane observation approaches";
        part entries : Table { calc rows : BlueDogMethaneQueries::ConceptRegister; }
    }
    part def Feasibility :> Document {
        attribute redefines title = "Contribution, resources and validation";
        part entries : Table { calc rows : BlueDogMethaneQueries::FeasibilityRegister; }
    }
    part def Measurements :> Document {
        attribute redefines title = "Distinct gas and flux products";
        part entries : Table { calc rows : BlueDogMethaneQueries::AcquisitionRegister; }
    }
    part def Gaps :> Document {
        attribute redefines title = "Scoped methane gaps";
        part entries : Table { calc rows : BlueDogMethaneQueries::GapRegister; }
    }
    part def Sources :> Document {
        attribute redefines title = "Methane literature access";
        part entries : Table { calc rows : BlueDogMethaneQueries::SourceRegister; }
    }
}

package BlueDogHABDocuments {
    private import DocumentQueries::*;
    part def Measurements :> Document {
        attribute redefines title = "Observation products and acquisition methods";
        part entries : Table { calc rows : BlueDogHABQueries::AcquisitionRegister; }
    }
    part def Gaps :> Document {
        attribute redefines title = "Scoped research data gaps";
        part entries : Table { calc rows : BlueDogHABQueries::GapRegister; }
    }
    part def Recommendations :> Document {
        attribute redefines title = "Candidate observations for the Columbia River pilot";
        part entries : Table { calc rows : BlueDogHABQueries::RecommendationRegister; }
    }
    part def Sources :> Document {
        attribute redefines title = "Literature and dataset access register";
        part entries : Table { calc rows : BlueDogHABQueries::SourceRegister; }
    }
}
