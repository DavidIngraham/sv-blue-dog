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
